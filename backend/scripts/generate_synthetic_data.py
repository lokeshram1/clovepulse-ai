"""Generate deterministic, explicitly synthetic patient review examples."""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "data" / "synthetic_reviews.csv"
LOCATIONS = [
    "ClovePulse North Park (fictional)",
    "ClovePulse Lakeside (fictional)",
    "ClovePulse Midtown (fictional)",
    "ClovePulse Westside (fictional)",
]
SERVICES = [
    "Cleaning",
    "Consultation",
    "Filling",
    "Orthodontics",
    "Whitening",
    "Root canal",
]
POS = [
    "The staff were friendly and welcoming",
    "The dentist explained everything clearly",
    "The clinic was clean and tidy",
    "Scheduling was easy and the appointment started on time",
    "They were gentle and made me comfortable",
    "Insurance coverage was explained clearly",
    "A great visit, helpful team and excellent communication",
]
NEU = [
    "The visit was fine and everything was as expected",
    "The appointment was ordinary with no major issues",
    "I had a routine checkup and received basic information",
    "The service was acceptable, though the visit felt standard",
]
NEG = [
    "I waited a long time before being seen",
    "Scheduling was confusing and I had to reschedule",
    "The staff seemed rude and communication was poor",
    "Insurance billing was unclear and the claim took time",
    "The room did not look clean and I felt uncomfortable",
    "The dentist did not explain the process and it was painful",
]


def main() -> None:
    """Write the bundled 300 row synthetic CSV reproducibly."""
    random.seed(20261209)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "review_id",
                "location",
                "review_date",
                "rating",
                "service_type",
                "review_text",
            ]
        )
        for index in range(300):
            rating = random.choices([1, 2, 3, 4, 5], weights=[5, 10, 20, 35, 30])[0]
            text = random.choice(POS if rating >= 4 else NEU if rating == 3 else NEG)
            if index % 7 == 0:
                text += ". The appointment was " + random.choice(
                    ["clean", "helpful", "a little delayed", "clearly explained"]
                )
            writer.writerow(
                [
                    f"SYN-{index + 1:04d}",
                    random.choice(LOCATIONS),
                    (
                        date(2025, 1, 1) + timedelta(days=random.randrange(600))
                    ).isoformat(),
                    rating,
                    random.choice(SERVICES),
                    text,
                ]
            )
    print(f"Wrote 300 synthetic reviews to {OUT}")


if __name__ == "__main__":
    main()
