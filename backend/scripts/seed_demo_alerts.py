"""Seed five realistic Marine Authority alerts for demonstrations.

The script is idempotent: running it repeatedly does not create duplicate
alerts with the same title.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app
from extensions import db
from models.marine_alert import MarineAlert


DEMO_ALERTS = [
    {
        "title": "Extreme Wave Warning - Bay of Bengal",
        "severity": "EXTREME",
        "status": "ACTIVE",
        "latitude": 12.50,
        "longitude": 82.00,
        "description": (
            "Wave heights are expected to exceed 5 metres. Suspend small-vessel "
            "operations and move vessels to sheltered waters immediately."
        ),
        "risk_score": 94.0,
        "created_by": "demo_marine_authority",
    },
    {
        "title": "High Wind Advisory - Chennai Offshore Zone",
        "severity": "HIGH",
        "status": "ACTIVE",
        "latitude": 13.10,
        "longitude": 80.70,
        "description": (
            "Strong winds and rough sea conditions are affecting the offshore "
            "shipping corridor. Operators should reduce speed and monitor updates."
        ),
        "risk_score": 78.0,
        "created_by": "demo_marine_authority",
    },
    {
        "title": "Elevated Sea Surface Temperature - Andhra Coast",
        "severity": "MEDIUM",
        "status": "ACTIVE",
        "latitude": 15.20,
        "longitude": 81.40,
        "description": (
            "Persistent positive sea-surface-temperature anomalies detected. "
            "Review fisheries and ecosystem monitoring guidance."
        ),
        "risk_score": 56.0,
        "created_by": "demo_marine_authority",
    },
    {
        "title": "Strong Current Advisory - Palk Strait",
        "severity": "HIGH",
        "status": "ACTIVE",
        "latitude": 9.20,
        "longitude": 79.20,
        "description": (
            "Current speeds are elevated near the navigation route. Small boats "
            "should avoid the area and larger vessels should maintain caution."
        ),
        "risk_score": 71.0,
        "created_by": "demo_marine_authority",
    },
    {
        "title": "Routine Marine Conditions Notice - Odisha Coast",
        "severity": "LOW",
        "status": "ACTIVE",
        "latitude": 19.00,
        "longitude": 86.50,
        "description": (
            "Conditions remain suitable for normal operations. Continue routine "
            "monitoring of wave, wind, and current forecasts."
        ),
        "risk_score": 18.0,
        "created_by": "demo_marine_authority",
    },
]


def seed_demo_alerts():
    created = 0

    for values in DEMO_ALERTS:
        existing = MarineAlert.query.filter_by(title=values["title"]).first()

        if existing:
            continue

        db.session.add(MarineAlert(**values))
        created += 1

    db.session.commit()
    return created


if __name__ == "__main__":
    with app.app_context():
        created = seed_demo_alerts()
        total = MarineAlert.query.count()
        print(f"Created {created} demo alerts. Total alerts: {total}.")
