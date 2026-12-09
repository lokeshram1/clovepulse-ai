"""Train the baseline classifier from the bundled synthetic CSV."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.nlp import train_model


def main() -> None:
    """Train and persist the local model and evaluation metrics."""
    path = Path(__file__).resolve().parents[2] / "data" / "synthetic_reviews.csv"
    if not path.exists():
        raise SystemExit(
            "Generate the dataset first: python backend/scripts/generate_synthetic_data.py"
        )
    with path.open(encoding="utf-8", newline="") as handle:
        metrics = train_model(list(csv.DictReader(handle)))
    print(f"Trained model; test accuracy: {metrics['accuracy']:.3f}")


if __name__ == "__main__":
    main()
