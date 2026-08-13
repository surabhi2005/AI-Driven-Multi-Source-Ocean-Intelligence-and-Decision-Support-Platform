from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from models import ValidatedAnomaly


anomalies_bp = Blueprint(
    "anomalies",
    __name__
)


# ============================================================
# COMMON FILTERS
# ============================================================

def _base_filters(query, args):

    severity = args.get(
        "severity",
        type=str
    )

    anomaly_type = args.get(
        "anomaly_type",
        type=str
    )

    confidence = args.get(
        "confidence",
        type=str
    )

    date = args.get(
        "date",
        type=str
    )

    lat_min = args.get(
        "lat_min",
        type=float
    )

    lat_max = args.get(
        "lat_max",
        type=float
    )

    lon_min = args.get(
        "lon_min",
        type=float
    )

    lon_max = args.get(
        "lon_max",
        type=float
    )


    # --------------------------------------------------------
    # Severity
    # --------------------------------------------------------

    if severity:

        query = query.filter(
            ValidatedAnomaly.validated_anomaly_severity
            == severity.upper()
        )


    # --------------------------------------------------------
    # Anomaly type
    # --------------------------------------------------------

    if anomaly_type:

        query = query.filter(
            ValidatedAnomaly.validated_anomaly_type.ilike(
                f"%{anomaly_type}%"
            )
        )


    # --------------------------------------------------------
    # Confidence
    # --------------------------------------------------------

    if confidence:

        query = query.filter(
            ValidatedAnomaly.validated_anomaly_confidence
            == confidence.upper()
        )


    # --------------------------------------------------------
    # Date
    # --------------------------------------------------------

    if date:

        query = query.filter(
            func.date(
                ValidatedAnomaly.time
            ) == date
        )


    # --------------------------------------------------------
    # Latitude
    # --------------------------------------------------------

    if lat_min is not None:

        query = query.filter(
            ValidatedAnomaly.latitude >= lat_min
        )


    if lat_max is not None:

        query = query.filter(
            ValidatedAnomaly.latitude <= lat_max
        )


    # --------------------------------------------------------
    # Longitude
    # --------------------------------------------------------

    if lon_min is not None:

        query = query.filter(
            ValidatedAnomaly.longitude >= lon_min
        )


    if lon_max is not None:

        query = query.filter(
            ValidatedAnomaly.longitude <= lon_max
        )


    return query


# ============================================================
# GET /api/anomalies/
# ============================================================

@anomalies_bp.route(
    "/",
    methods=["GET"]
)
@jwt_required()
def get_anomalies():

    try:

        limit = request.args.get(
            "limit",
            type=int,
            default=500
        )

        validated_only = request.args.get(
            "validated_only",
            type=str,
            default="true"
        )


        # Keep API safe

        limit = max(
            1,
            min(limit, 5000)
        )


        # ----------------------------------------------------
        # Base query
        # ----------------------------------------------------

        query = ValidatedAnomaly.query


        # ----------------------------------------------------
        # Only validated anomalies
        # ----------------------------------------------------

        if validated_only.lower() != "false":

            query = query.filter(
                ValidatedAnomaly.validated_anomaly == 1
            )


        # ----------------------------------------------------
        # Apply filters
        # ----------------------------------------------------

        query = _base_filters(
            query,
            request.args
        )


        # ----------------------------------------------------
        # Get latest records
        # ----------------------------------------------------

        rows = (
            query
            .order_by(
                ValidatedAnomaly.time.desc()
            )
            .limit(limit)
            .all()
        )


        # ----------------------------------------------------
        # Response
        # ----------------------------------------------------

        anomalies = [

            {
                "id": row.id,

                "time":
                    row.time.isoformat()
                    if row.time
                    else None,

                "latitude":
                    row.latitude,

                "longitude":
                    row.longitude,

                "validated_anomaly":
                    row.validated_anomaly,

                "validated_anomaly_confidence":
                    row.validated_anomaly_confidence,

                "validated_anomaly_severity":
                    row.validated_anomaly_severity,

                "validated_anomaly_type":
                    row.validated_anomaly_type,

                "validation_score":
                    row.validation_score,

                "model_agreement":
                    row.model_agreement,

                "data_quality_level":
                    row.data_quality_level
            }

            for row in rows

        ]


        return jsonify({

            "success": True,

            "count": len(anomalies),

            "anomalies": anomalies

        }), 200


    except Exception as e:

        import traceback

        traceback.print_exc()

        return jsonify({

            "success": False,

            "message": "Failed to load anomaly data",

            "error": str(e),

            "anomalies": []

        }), 500


# ============================================================
# GET /api/anomalies/summary
# ============================================================

@anomalies_bp.route(
    "/summary",
    methods=["GET"]
)
@jwt_required()
def anomaly_summary():

    try:

        total = (
            ValidatedAnomaly.query
            .count()
        )


        validated = (
            ValidatedAnomaly.query
            .filter(
                ValidatedAnomaly.validated_anomaly == 1
            )
            .count()
        )


        # ----------------------------------------------------
        # Severity
        # ----------------------------------------------------

        severity_rows = (

            ValidatedAnomaly.query

            .filter(
                ValidatedAnomaly.validated_anomaly == 1
            )

            .with_entities(

                ValidatedAnomaly
                .validated_anomaly_severity,

                func.count(
                    ValidatedAnomaly.id
                )

            )

            .group_by(
                ValidatedAnomaly
                .validated_anomaly_severity
            )

            .all()

        )


        severity_counts = dict(
            severity_rows
        )


        # ----------------------------------------------------
        # Type
        # ----------------------------------------------------

        type_rows = (

            ValidatedAnomaly.query

            .filter(
                ValidatedAnomaly.validated_anomaly == 1
            )

            .with_entities(

                ValidatedAnomaly
                .validated_anomaly_type,

                func.count(
                    ValidatedAnomaly.id
                )

            )

            .group_by(
                ValidatedAnomaly
                .validated_anomaly_type
            )

            .all()

        )


        type_counts = dict(
            type_rows
        )


        # ----------------------------------------------------
        # Confidence
        # ----------------------------------------------------

        confidence_rows = (

            ValidatedAnomaly.query

            .filter(
                ValidatedAnomaly.validated_anomaly == 1
            )

            .with_entities(

                ValidatedAnomaly
                .validated_anomaly_confidence,

                func.count(
                    ValidatedAnomaly.id
                )

            )

            .group_by(
                ValidatedAnomaly
                .validated_anomaly_confidence
            )

            .all()

        )


        confidence_counts = dict(
            confidence_rows
        )


        # ----------------------------------------------------
        # Response
        # ----------------------------------------------------

        return jsonify({

            "success": True,

            "total_observations":
                total,

            "total_anomalies":
                validated,

            "normal_count":
                total - validated,

            "anomaly_percentage":
                round(
                    validated / total * 100,
                    2
                )
                if total
                else 0,

            "severity": {

                "medium":
                    severity_counts.get(
                        "MEDIUM",
                        0
                    ),

                "high":
                    severity_counts.get(
                        "HIGH",
                        0
                    ),

                "extreme":
                    severity_counts.get(
                        "EXTREME",
                        0
                    )
            },

            "anomaly_type_counts":
                type_counts,

            "confidence_distribution":
                confidence_counts

        }), 200


    except Exception as e:

        import traceback

        traceback.print_exc()

        return jsonify({

            "success": False,

            "message":
                "Failed to load anomaly summary",

            "error":
                str(e)

        }), 500


# ============================================================
# GET /api/anomalies/isolation-forest
# ============================================================

@anomalies_bp.route(
    "/isolation-forest",
    methods=["GET"]
)
@jwt_required()
def isolation_forest():

    try:

        limit = request.args.get(
            "limit",
            type=int,
            default=500
        )

        only_anomalies = request.args.get(
            "anomalies_only",
            type=str,
            default="false"
        )

        lat_min = request.args.get(
            "lat_min",
            type=float
        )

        lat_max = request.args.get(
            "lat_max",
            type=float
        )

        lon_min = request.args.get(
            "lon_min",
            type=float
        )

        lon_max = request.args.get(
            "lon_max",
            type=float
        )


        limit = max(
            1,
            min(limit, 5000)
        )


        query = ValidatedAnomaly.query


        if only_anomalies.lower() == "true":

            query = query.filter(
                ValidatedAnomaly
                .isolation_forest_anomaly
                == 1
            )


        if lat_min is not None:

            query = query.filter(
                ValidatedAnomaly.latitude >= lat_min
            )


        if lat_max is not None:

            query = query.filter(
                ValidatedAnomaly.latitude <= lat_max
            )


        if lon_min is not None:

            query = query.filter(
                ValidatedAnomaly.longitude >= lon_min
            )


        if lon_max is not None:

            query = query.filter(
                ValidatedAnomaly.longitude <= lon_max
            )


        rows = (

            query

            .order_by(
                ValidatedAnomaly.time.desc()
            )

            .limit(limit)

            .all()

        )


        data = [

            {

                "id":
                    row.id,

                "time":
                    row.time.isoformat()
                    if row.time
                    else None,

                "latitude":
                    row.latitude,

                "longitude":
                    row.longitude,

                "isolation_forest_score":
                    row.isolation_forest_score,

                "isolation_forest_anomaly":
                    row.isolation_forest_anomaly,

                "isolation_forest_strength":
                    row.isolation_forest_strength,

                "isolation_forest_severity":
                    row.isolation_forest_severity,

                "isolation_forest_type":
                    row.isolation_forest_type,

                "isolation_forest_confidence":
                    row.isolation_forest_confidence

            }

            for row in rows

        ]


        return jsonify({

            "success": True,

            "count": len(data),

            "data": data

        }), 200


    except Exception as e:

        import traceback

        traceback.print_exc()

        return jsonify({

            "success": False,

            "message":
                "Failed to load Isolation Forest data",

            "error":
                str(e),

            "data": []

        }), 500


# ============================================================
# GET /api/anomalies/dbscan
# ============================================================

@anomalies_bp.route(
    "/dbscan",
    methods=["GET"]
)
@jwt_required()
def dbscan():

    try:

        limit = request.args.get(
            "limit",
            type=int,
            default=500
        )

        only_anomalies = request.args.get(
            "anomalies_only",
            type=str,
            default="false"
        )

        lat_min = request.args.get(
            "lat_min",
            type=float
        )

        lat_max = request.args.get(
            "lat_max",
            type=float
        )

        lon_min = request.args.get(
            "lon_min",
            type=float
        )

        lon_max = request.args.get(
            "lon_max",
            type=float
        )


        limit = max(
            1,
            min(limit, 5000)
        )


        query = ValidatedAnomaly.query


        if only_anomalies.lower() == "true":

            query = query.filter(
                ValidatedAnomaly.dbscan_anomaly
                == 1
            )


        if lat_min is not None:

            query = query.filter(
                ValidatedAnomaly.latitude >= lat_min
            )


        if lat_max is not None:

            query = query.filter(
                ValidatedAnomaly.latitude <= lat_max
            )


        if lon_min is not None:

            query = query.filter(
                ValidatedAnomaly.longitude >= lon_min
            )


        if lon_max is not None:

            query = query.filter(
                ValidatedAnomaly.longitude <= lon_max
            )


        rows = (

            query

            .order_by(
                ValidatedAnomaly.time.desc()
            )

            .limit(limit)

            .all()

        )


        data = [

            {

                "id":
                    row.id,

                "time":
                    row.time.isoformat()
                    if row.time
                    else None,

                "latitude":
                    row.latitude,

                "longitude":
                    row.longitude,

                "dbscan_cluster":
                    row.dbscan_cluster,

                "dbscan_anomaly":
                    row.dbscan_anomaly,

                "dbscan_distance":
                    row.dbscan_distance,

                "dbscan_severity":
                    row.dbscan_severity,

                "dbscan_anomaly_type":
                    row.dbscan_anomaly_type

            }

            for row in rows

        ]


        return jsonify({

            "success": True,

            "count": len(data),

            "data": data

        }), 200


    except Exception as e:

        import traceback

        traceback.print_exc()

        return jsonify({

            "success": False,

            "message":
                "Failed to load DBSCAN data",

            "error":
                str(e),

            "data": []

        }), 500