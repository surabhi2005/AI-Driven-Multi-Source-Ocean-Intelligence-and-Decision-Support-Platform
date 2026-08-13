from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from models import OceanPrediction

predictions_bp = Blueprint("predictions", __name__)


# ============================================================
# GET /api/predictions/
# Get prediction records
# ============================================================

@predictions_bp.route("/", methods=["GET"])
@jwt_required()
def get_predictions():

    horizon = request.args.get("horizon", type=int)
    source = request.args.get("source", type=str)

    lat_min = request.args.get("lat_min", type=float)
    lat_max = request.args.get("lat_max", type=float)

    lon_min = request.args.get("lon_min", type=float)
    lon_max = request.args.get("lon_max", type=float)

    limit = request.args.get("limit", type=int, default=500)

    # Safety limit
    limit = min(max(limit, 1), 5000)

    query = OceanPrediction.query

    # --------------------------------------------------------
    # Filters
    # --------------------------------------------------------

    if horizon is not None:
        query = query.filter(
            OceanPrediction.prediction_horizon == horizon
        )

    if source:
        query = query.filter(
            OceanPrediction.source == source
        )

    if lat_min is not None:
        query = query.filter(
            OceanPrediction.latitude >= lat_min
        )

    if lat_max is not None:
        query = query.filter(
            OceanPrediction.latitude <= lat_max
        )

    if lon_min is not None:
        query = query.filter(
            OceanPrediction.longitude >= lon_min
        )

    if lon_max is not None:
        query = query.filter(
            OceanPrediction.longitude <= lon_max
        )

    # --------------------------------------------------------
    # Query
    # --------------------------------------------------------

    rows = (
        query
        .order_by(OceanPrediction.time.desc())
        .limit(limit)
        .all()
    )

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    predictions = []

    for r in rows:

        predictions.append({

            "id": r.id,

            "origin_time":
                r.origin_time.isoformat()
                if r.origin_time else None,

            "time":
                r.time.isoformat()
                if r.time else None,

            "latitude": r.latitude,
            "longitude": r.longitude,

            "sst_current": r.sst_current,
            "sst_actual": r.sst_actual,
            "sst_predicted": r.sst_predicted,

            "prediction_horizon":
                r.prediction_horizon,

            "prediction_error":
                r.prediction_error,

            "model_name":
                r.model_name,

            "confidence":
                r.confidence,

            "source":
                r.source
        })

    return jsonify({
        "success": True,
        "count": len(predictions),
        "predictions": predictions
    })


# ============================================================
# GET /api/predictions/summary
# Prediction dashboard statistics
# ============================================================

@predictions_bp.route("/summary", methods=["GET"])
@jwt_required()
def prediction_summary():

    rows = (
        OceanPrediction.query
        .order_by(OceanPrediction.time.desc())
        .all()
    )

    total = len(rows)

    # --------------------------------------------------------
    # Empty database
    # --------------------------------------------------------

    if total == 0:

        return jsonify({

            "success": True,

            "total_predictions": 0,

            "average_confidence": 0,

            "forecast_horizon": None,

            "model_accuracy": 0,

            "mae": 0,

            "rmse": 0,

            "r2_score": 0,

            "predictions": []

        })


    # ========================================================
    # CONFIDENCE
    # ========================================================

    confidence_values = []

    for r in rows:

        if r.confidence is None:
            continue

        try:

            value = float(r.confidence)

            # If confidence is stored as 0-1
            if 0 <= value <= 1:
                value = value * 100

            confidence_values.append(value)

        except (ValueError, TypeError):

            continue


    if confidence_values:

        average_confidence = (
            sum(confidence_values)
            / len(confidence_values)
        )

    else:

        average_confidence = 0


    # ========================================================
    # FORECAST HORIZON
    # ========================================================

    horizons = []

    for r in rows:

        if r.prediction_horizon is not None:

            try:
                horizons.append(
                    int(r.prediction_horizon)
                )
            except (ValueError, TypeError):
                pass


    if horizons:

        min_horizon = min(horizons)
        max_horizon = max(horizons)

        if min_horizon == max_horizon:

            forecast_horizon = f"{min_horizon} hours"

        else:

            forecast_horizon = (
                f"{min_horizon}-{max_horizon} hours"
            )

    else:

        forecast_horizon = None


    # ========================================================
    # ERROR METRICS
    # ========================================================

    errors = []

    actual_values = []
    predicted_values = []

    for r in rows:

        # --------------------------------------------
        # prediction error
        # --------------------------------------------

        if r.prediction_error is not None:

            try:

                error = float(r.prediction_error)

                if error == error:  # NaN check
                    errors.append(error)

            except (ValueError, TypeError):

                pass


        # --------------------------------------------
        # actual / predicted
        # --------------------------------------------

        if (
            r.sst_actual is not None
            and r.sst_predicted is not None
        ):

            try:

                actual = float(r.sst_actual)
                predicted = float(r.sst_predicted)

                if (
                    actual == actual
                    and predicted == predicted
                ):

                    actual_values.append(actual)
                    predicted_values.append(predicted)

            except (ValueError, TypeError):

                pass


    # ========================================================
    # MAE / RMSE
    # ========================================================

    if actual_values:

        absolute_errors = []

        squared_errors = []

        for actual, predicted in zip(
            actual_values,
            predicted_values
        ):

            error = predicted - actual

            absolute_errors.append(
                abs(error)
            )

            squared_errors.append(
                error ** 2
            )

        mae = (
            sum(absolute_errors)
            / len(absolute_errors)
        )

        rmse = (
            sum(squared_errors)
            / len(squared_errors)
        ) ** 0.5

    elif errors:

        mae = (
            sum(abs(e) for e in errors)
            / len(errors)
        )

        rmse = (
            sum(e ** 2 for e in errors)
            / len(errors)
        ) ** 0.5

    else:

        mae = 0
        rmse = 0


    # ========================================================
    # R2 SCORE
    # ========================================================

    if len(actual_values) >= 2:

        actual_mean = (
            sum(actual_values)
            / len(actual_values)
        )

        ss_res = sum(
            (actual - predicted) ** 2
            for actual, predicted
            in zip(
                actual_values,
                predicted_values
            )
        )

        ss_tot = sum(
            (actual - actual_mean) ** 2
            for actual in actual_values
        )

        if ss_tot != 0:

            r2_score = 1 - (
                ss_res / ss_tot
            )

        else:

            r2_score = 0

    else:

        r2_score = 0


    # ========================================================
    # MODEL ACCURACY
    # ========================================================

    if actual_values:

        # Convert error into a simple
        # percentage accuracy measure.
        mean_actual = (
            sum(abs(x) for x in actual_values)
            / len(actual_values)
        )

        if mean_actual > 0:

            model_accuracy = (
                1 -
                (
                    mae / mean_actual
                )
            ) * 100

            model_accuracy = max(
                0,
                min(100, model_accuracy)
            )

        else:

            model_accuracy = 0

    else:

        model_accuracy = 0


    # ========================================================
    # RESPONSE
    # ========================================================

    return jsonify({

        "success": True,

        "total_predictions": total,

        "average_confidence":
            round(
                average_confidence,
                2
            ),

        "forecast_horizon":
            forecast_horizon,

        "model_accuracy":
            round(
                model_accuracy,
                2
            ),

        "mae":
            round(mae, 4),

        "rmse":
            round(rmse, 4),

        "r2_score":
            round(r2_score, 4)

    })