"""CSV validation, normalization, duplicate handling and basic PII scrubbing."""

import io
import logging
import re
from datetime import date
from typing import Any

import pandas as pd
from fastapi import HTTPException, UploadFile

logger = logging.getLogger(__name__)
REQUIRED = [
    "review_id",
    "location",
    "review_date",
    "rating",
    "service_type",
    "review_text",
]
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d .()\-]{7,}\d)(?!\w)")
NAME = re.compile(
    r"\b(?:my name is|i am|i'm)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?", re.IGNORECASE
)


def redact_pii(value: str) -> tuple[str, int]:
    """Replace common email, phone, and explicitly self-identified names."""
    count = 0
    for pattern, replacement in [
        (EMAIL, "[REDACTED_EMAIL]"),
        (PHONE, "[REDACTED_PHONE]"),
        (NAME, "[REDACTED_NAME]"),
    ]:
        value, n = pattern.subn(replacement, value)
        count += n
    return value, count


def validate_csv(data: bytes) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Validate uploaded CSV and return accepted rows with a quality report."""
    try:
        frame = pd.read_csv(io.BytesIO(data), dtype={"review_id": "string"})
    except Exception as exc:
        raise HTTPException(
            422, detail={"message": "Could not read CSV", "reason": str(exc)}
        ) from exc
    frame.columns = [str(c).strip().lower() for c in frame.columns]
    missing_cols = sorted(set(REQUIRED) - set(frame.columns))
    if missing_cols:
        raise HTTPException(
            422,
            detail={"message": "Required columns are missing", "columns": missing_cols},
        )
    frame = frame[REQUIRED].copy()
    frame["review_id"] = frame.review_id.astype("string").str.strip()
    frame["location"] = frame.location.astype("string").str.strip()
    frame["service_type"] = frame.service_type.astype("string").str.strip()
    frame["review_text"] = (
        frame.review_text.astype("string")
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )
    frame["rating"] = pd.to_numeric(frame.rating, errors="coerce")
    frame["review_date"] = pd.to_datetime(frame.review_date, errors="coerce").dt.date
    missing_mask = frame.isna().any(axis=1) | (frame["review_text"] == "")
    rating_mask = frame.rating.between(1, 5) & (frame.rating % 1 == 0)
    invalid_mask = missing_mask | ~rating_mask
    invalid = int(invalid_mask.sum())
    frame = frame.loc[~invalid_mask].copy()
    dup_mask = frame.review_id.duplicated(keep="first")
    duplicate_count = int(dup_mask.sum())
    frame = frame.loc[~dup_mask]
    pii_count = 0
    records = []
    for item in frame.to_dict(orient="records"):
        clean, count = redact_pii(str(item["review_text"]))
        pii_count += count
        item["review_text"] = clean
        item["review_date"] = (
            item["review_date"].isoformat()
            if isinstance(item["review_date"], date)
            else str(item["review_date"])
        )
        item["rating"] = int(item["rating"])
        records.append(item)
    report = {
        "input_rows": len(pd.read_csv(io.BytesIO(data))),
        "valid_rows": len(records),
        "rejected_rows": invalid,
        "duplicate_count": duplicate_count,
        "pii_redaction_count": pii_count,
        "missing_values": int(missing_mask.sum()),
        "missing_columns": [],
    }
    logger.info("CSV validation complete: %s", report)
    return records, report


async def read_upload(
    upload: UploadFile,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not upload.filename or not upload.filename.lower().endswith(".csv"):
        raise HTTPException(415, detail={"message": "Upload a .csv file"})
    content = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            413, detail={"message": "CSV file must be 10 MB or smaller"}
        )
    return validate_csv(content)
