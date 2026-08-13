from extensions import db

from models.ocean_summary import OceanSummary
from models.validated_anomaly import ValidatedAnomaly

from sqlalchemy import func


# ============================================================
# MARINE USER DASHBOARD SUMMARY
# ============================================================

def get_dashboard_summary():

    # --------------------------------------------------------
    # TOTAL OBSERVATIONS
    # --------------------------------------------------------
    total_observations = (
        db.session.query(
            func.coalesce(
                func.sum(OceanSummary.record_count),
                0
            )
        ).scalar()
    )

    total_observations = int(
        total_observations or 0
    )


    # --------------------------------------------------------
    # TOTAL VALIDATED ANOMALIES
    # --------------------------------------------------------
    total_anomalies = (
        db.session.query(
            func.count(ValidatedAnomaly.id)
        )
        .filter(
            ValidatedAnomaly.validated_anomaly == 1
        )
        .scalar()
    )

    total_anomalies = int(
        total_anomalies or 0
    )


    # --------------------------------------------------------
    # HIGH SEVERITY ANOMALIES
    # --------------------------------------------------------
    high_severity = (
        db.session.query(
            func.count(ValidatedAnomaly.id)
        )
        .filter(
            ValidatedAnomaly.validated_anomaly == 1,
            func.upper(
                ValidatedAnomaly.validated_anomaly_severity
            ) == "HIGH"
        )
        .scalar()
    )

    high_severity = int(
        high_severity or 0
    )


    # --------------------------------------------------------
    # EXTREME SEVERITY ANOMALIES
    # --------------------------------------------------------
    extreme_severity = (
        db.session.query(
            func.count(ValidatedAnomaly.id)
        )
        .filter(
            ValidatedAnomaly.validated_anomaly == 1,
            func.upper(
                ValidatedAnomaly.validated_anomaly_severity
            ) == "EXTREME"
        )
        .scalar()
    )

    extreme_severity = int(
        extreme_severity or 0
    )


    # --------------------------------------------------------
    # MEDIUM SEVERITY
    # --------------------------------------------------------
    medium_severity = (
        db.session.query(
            func.count(ValidatedAnomaly.id)
        )
        .filter(
            ValidatedAnomaly.validated_anomaly == 1,
            func.upper(
                ValidatedAnomaly.validated_anomaly_severity
            ) == "MEDIUM"
        )
        .scalar()
    )

    medium_severity = int(
        medium_severity or 0
    )


    # --------------------------------------------------------
    # ANOMALY PERCENTAGE
    # --------------------------------------------------------
    if total_observations > 0:

        anomaly_percentage = (
            total_anomalies /
            total_observations
        ) * 100

    else:

        anomaly_percentage = 0


    # --------------------------------------------------------
    # DATA QUALITY
    # --------------------------------------------------------
    total_quality_records = (
        db.session.query(
            func.count(OceanSummary.id)
        )
        .scalar()
    )

    total_quality_records = int(
        total_quality_records or 0
    )


    high_quality_records = (
        db.session.query(
            func.count(OceanSummary.id)
        )
        .filter(
            func.upper(
                OceanSummary.data_quality_level
            ) == "HIGH"
        )
        .scalar()
    )

    high_quality_records = int(
        high_quality_records or 0
    )


    if total_quality_records > 0:

        data_completeness = (
            high_quality_records /
            total_quality_records
        ) * 100

    else:

        data_completeness = 0


    # --------------------------------------------------------
    # RETURN
    # --------------------------------------------------------

    return {

        "total_observations":
            total_observations,

        # The project currently has four ingestion
        # sources represented by the ingestion modules.
        "available_sources": 4,

        "total_anomalies":
            total_anomalies,

        "anomaly_percentage":
            round(anomaly_percentage, 2),

        "medium_severity":
            medium_severity,

        "high_severity":
            high_severity,

        "extreme_severity":
            extreme_severity,

        "data_completeness":
            round(data_completeness, 2)
    }


# ============================================================
# ANOMALY DISTRIBUTION
# ============================================================

def get_anomaly_distribution():

    medium = (
        db.session.query(
            func.count(ValidatedAnomaly.id)
        )
        .filter(
            ValidatedAnomaly.validated_anomaly == 1,
            func.upper(
                ValidatedAnomaly.validated_anomaly_severity
            ) == "MEDIUM"
        )
        .scalar()
    ) or 0


    high = (
        db.session.query(
            func.count(ValidatedAnomaly.id)
        )
        .filter(
            ValidatedAnomaly.validated_anomaly == 1,
            func.upper(
                ValidatedAnomaly.validated_anomaly_severity
            ) == "HIGH"
        )
        .scalar()
    ) or 0


    extreme = (
        db.session.query(
            func.count(ValidatedAnomaly.id)
        )
        .filter(
            ValidatedAnomaly.validated_anomaly == 1,
            func.upper(
                ValidatedAnomaly.validated_anomaly_severity
            ) == "EXTREME"
        )
        .scalar()
    ) or 0


    total = (
        int(medium) +
        int(high) +
        int(extreme)
    )


    def percentage(value):

        if total == 0:
            return 0

        return round(
            (int(value) / total) * 100,
            2
        )


    return {

        "total": total,

        "medium": {
            "count": int(medium),
            "percentage": percentage(medium)
        },

        "high": {
            "count": int(high),
            "percentage": percentage(high)
        },

        "extreme": {
            "count": int(extreme),
            "percentage": percentage(extreme)
        }
    }


# ============================================================
# OCEAN TRENDS
# ============================================================

def get_ocean_trends():

    rows = (
        db.session.query(
            OceanSummary.date,
            func.avg(
                OceanSummary.avg_sst
            ).label("sst"),

            func.avg(
                OceanSummary.avg_wave_height
            ).label("wave_height"),

            func.avg(
                OceanSummary.avg_wind_speed
            ).label("wind_speed")
        )
        .filter(
            OceanSummary.date.isnot(None)
        )
        .group_by(
            OceanSummary.date
        )
        .order_by(
            OceanSummary.date.asc()
        )
        .limit(30)
        .all()
    )


    sst = []
    wave_height = []
    wind_speed = []


    for row in rows:

        date_value = (
            row.date.isoformat()
            if row.date
            else None
        )


        sst.append({
            "date": date_value,
            "value": (
                round(float(row.sst), 2)
                if row.sst is not None
                else None
            )
        })


        wave_height.append({
            "date": date_value,
            "value": (
                round(
                    float(row.wave_height),
                    2
                )
                if row.wave_height is not None
                else None
            )
        })


        wind_speed.append({
            "date": date_value,
            "value": (
                round(
                    float(row.wind_speed),
                    2
                )
                if row.wind_speed is not None
                else None
            )
        })


    return {

        "sst": sst,

        "wave_height": wave_height,

        "wind_speed": wind_speed
    }