from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from models import OceanPrediction, ValidatedAnomaly


dashboard_bp = Blueprint(
    "dashboard",
    __name__
)


@dashboard_bp.route("/marine-summary", methods=["GET"])
@jwt_required()
def marine_summary():

    try:

        # =====================================================
        # TOTAL OBSERVATIONS
        # =====================================================

        total_observations = (
            OceanPrediction.query.count()
        )


        # =====================================================
        # DATA SOURCES
        # =====================================================

        source_rows = (
            OceanPrediction.query
            .with_entities(
                OceanPrediction.source
            )
            .distinct()
            .all()
        )

        data_sources = len([
            row[0]
            for row in source_rows
            if row[0]
        ])


        # =====================================================
        # VALIDATED ANOMALIES
        # =====================================================

        total_anomalies = (
            ValidatedAnomaly.query
            .filter(
                ValidatedAnomaly.validated_anomaly == 1
            )
            .count()
        )


        # =====================================================
        # SEVERITY
        # =====================================================

        medium = (
            ValidatedAnomaly.query
            .filter(
                ValidatedAnomaly.validated_anomaly == 1,
                func.upper(
                    ValidatedAnomaly.validated_anomaly_severity
                ) == "MEDIUM"
            )
            .count()
        )


        high = (
            ValidatedAnomaly.query
            .filter(
                ValidatedAnomaly.validated_anomaly == 1,
                func.upper(
                    ValidatedAnomaly.validated_anomaly_severity
                ) == "HIGH"
            )
            .count()
        )


        extreme = (
            ValidatedAnomaly.query
            .filter(
                ValidatedAnomaly.validated_anomaly == 1,
                func.upper(
                    ValidatedAnomaly.validated_anomaly_severity
                ) == "EXTREME"
            )
            .count()
        )


        # =====================================================
        # ANOMALY %
        # =====================================================

        anomaly_percentage = (
            round(
                total_anomalies /
                total_observations * 100,
                2
            )
            if total_observations
            else 0
        )


        # =====================================================
        # DATA COMPLETENESS
        # =====================================================

        if total_observations:

            complete = (
                OceanPrediction.query
                .filter(
                    OceanPrediction.time.isnot(None),
                    OceanPrediction.latitude.isnot(None),
                    OceanPrediction.longitude.isnot(None),
                    OceanPrediction.sst_current.isnot(None),
                    OceanPrediction.sst_predicted.isnot(None)
                )
                .count()
            )

            completeness = round(
                complete /
                total_observations *
                100,
                2
            )

        else:

            completeness = 0


        # =====================================================
        # LATEST SST
        # =====================================================

        latest_prediction = (
            OceanPrediction.query
            .filter(
                OceanPrediction.sst_current.isnot(None)
            )
            .order_by(
                OceanPrediction.time.desc()
            )
            .first()
        )


        latest_sst = (
            float(
                latest_prediction.sst_current
            )
            if latest_prediction
            and latest_prediction.sst_current is not None
            else None
        )


        # =====================================================
        # LAST UPDATED
        # =====================================================

        updated_at = None

        if latest_prediction:

            if latest_prediction.time:

                updated_at = (
                    latest_prediction.time.isoformat()
                )


        # =====================================================
        # RESPONSE
        # =====================================================

        return jsonify({

            "success": True,

            "data": {

                "total_observations":
                    total_observations,

                "data_sources":
                    data_sources,

                "total_anomalies":
                    total_anomalies,

                "high_severity":
                    high,

                "extreme":
                    extreme,

                "anomaly_percentage":
                    anomaly_percentage,

                "data_completeness":
                    completeness,

                "latest_sst":
                    latest_sst,

                "updated_at":
                    updated_at,

                "severity": {

                    "medium":
                        medium,

                    "high":
                        high,

                    "extreme":
                        extreme
                }
            }

        }), 200


    except Exception as e:

        print(
            "❌ Marine summary error:",
            str(e)
        )

        return jsonify({

            "success": False,

            "message":
                "Unable to load marine dashboard data",

            "error":
                str(e)

        }), 500