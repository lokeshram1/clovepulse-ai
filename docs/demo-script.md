# ClovePulse AI: five-minute demo

## 0:00–0:25 — Problem and boundaries

“ClovePulse AI is a portfolio prototype for helping review teams organize operational feedback. It is an independent project, not affiliated with Clove Dental. All bundled reviews and locations are synthetic. I do not upload or use real patient information, and this tool does not give medical advice.”

## 0:25–0:50 — Overview

Open **Overview**. Point to total stored reviews, average rating, positive and negative sentiment, open anomaly count, latest saved report, latest evaluation status, and recent CSV processing activity. Explain that each measure is computed from local stored data; report and evaluation cards display “Not generated” or “Not run” until artifacts exist. Mention that an anomaly count is a workflow signal rather than a root-cause finding.

## 0:50–1:15 — Inspect/upload synthetic reviews

Open **Review Analysis** to show location, service, sentiment, and date filters. If the environment needs data, open **Data Upload** and use `data/synthetic_reviews.csv`. Call out validation, duplicate counts, and basic PII-pattern redaction; it is a prototype safeguard, not a reason to upload real records.

## 1:15–1:35 — Sentiment and aspects

Open **Model Insights**. Show the active model/version, comparison with the rule baseline, confusion matrix, confidence, and evaluation summary. Explain that the classifier uses text features with rating-derived training labels, while aspects use a keyword dictionary. The synthetic score does not establish real-world accuracy.

## 1:35–1:55 — Human review

Open **Human Review Queue**. Show a low-confidence item, original model output, confidence, and detected aspects. If demonstrating a correction, use the local example review token configured in `.env`, change the label/aspects, and show the reviewed badge and timestamp. The original output remains available for comparison. Do not type or display a real token in a recording.

## 1:55–2:20 — Anomaly alerts

Open **Anomaly Alerts**. Filter a fictional location or month, inspect its comparison period, method, severity, and supporting excerpts. Explain the minimum review gate and z-score/IQR fallback. Statistical unusualness is not proof of a cause.

## 2:20–3:00 — Evidence-grounded assistant

Ask: “What are the main synthetic wait-time complaints?” Open retrieval details and supporting evidence. Trace a source ID to its review excerpt. Show the confidence and limitation text. Then ask a medical diagnosis or treatment question to demonstrate the fixed safety redirect. Local mode is the default; no external LLM key is needed.

## 3:00–3:35 — Monthly report

Open **Monthly Reports**, choose an available month, and generate in local mode. Review KPIs, comparison period, themes, anomaly context, and supporting review IDs. Download the JSON or printable HTML report. Explain that a low sample size can mark a report insufficient.

## 3:35–4:15 — Evaluation

Open **Evaluation** and show the latest run status and date. Point out classification, anomaly, retrieval, report, safety, and latency measurements. Run all groups if time permits; otherwise select one group. Export the summary JSON. Explain that evaluation uses a temporary database seeded only from synthetic fixtures and records prototype regression results, not production monitoring.

## 4:15–5:00 — Limitations and next steps

Summarize the safeguards: synthetic-only usage, uncertainty queue, human corrections, source citations, safety refusal, and insufficient-data states. State that authentication/roles are intentionally omitted, no deployment has occurred, and production readiness would require authorized data governance, independent security/privacy/accessibility review, human-labeled evaluation, monitoring, and authentication before any shared use.
