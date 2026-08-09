"""
XGBoost SST prediction model.
Produces ocean_predictions.parquet in processed/predictions/.
This is the primary prediction model used by run_prediction.py.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import train_test_split

try:
    from xgboost import XGBRegressor
except ImportError:
    raise ImportError("xgboost is required: pip install xgboost")

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]
PROCESSED_DIR = PROJECT_ROOT / "processed"
INPUT_FILE = PROCESSED_DIR / "ocean_features.parquet"
OUTPUT_DIR = PROCESSED_DIR / "predictions"
OUTPUT_FILE = OUTPUT_DIR / "ocean_predictions.parquet"
METRICS_FILE = OUTPUT_DIR / "xgboost_metrics.csv"

HORIZONS = [1, 2, 3]
MAX_ROWS = 200_000
RANDOM_STATE = 42
TEST_SIZE = 0.2
MODEL_NAME = "xgboost_sst"

FEATURE_COLS = [
    "latitude", "longitude", "ocean_temperature", "eastward_current",
    "sea_surface_height", "u_wind", "v_wind", "wind_speed",
    "total_precipitation", "sst_anomaly", "wave_height", "wave_direction",
    "wave_period", "pressure", "argo_temperature", "argo_observations",
    "year", "month", "day_of_year", "day_of_year_sin", "day_of_year_cos",
    "month_sin", "month_cos", "absolute_latitude", "northern_hemisphere",
    "eastern_region", "calculated_wind_speed", "wind_direction",
    "wind_intensity_class", "current_speed", "current_intensity_class",
    "strong_current_indicator", "sea_surface_height_abs",
    "sst_ocean_temperature_difference", "temperature_difference_abs",
    "sst_anomaly_abs", "warm_sst_anomaly_flag", "cold_sst_anomaly_flag",
    "extreme_sst_anomaly_flag", "marine_heatwave_candidate",
    "wave_height_class", "high_wave_indicator", "long_wave_period_indicator",
    "wave_energy_proxy", "precipitation_filled", "heavy_precipitation_indicator",
    "argo_observations_filled", "argo_available", "climate_available",
    "sst_available", "wave_available", "available_source_count",
    "data_completeness_score",
]


def _make_model() -> XGBRegressor:
    return XGBRegressor(
        objective="reg:squarederror",
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=RANDOM_STATE,
        n_jobs=4,
        verbosity=0,
    )


def run_xgboost_prediction() -> tuple[pd.DataFrame, pd.DataFrame]:
    print(f"Loading {INPUT_FILE}")
    df = pd.read_parquet(INPUT_FILE)
    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values(["latitude", "longitude", "time"]).reset_index(drop=True)

    features = [c for c in FEATURE_COLS if c in df.columns and df[c].notna().any()]
    print(f"Features: {len(features)}")

    for h in HORIZONS:
        df[f"sst_target_h{h}"] = df.groupby(["latitude", "longitude"])["sst"].shift(-h)

    all_predictions = []
    metrics_rows = []

    for horizon in HORIZONS:
        target = f"sst_target_h{horizon}"
        subset = df[df[target].notna()][features + [target, "time", "latitude", "longitude", "sst"]]
        subset = subset.sample(n=min(len(subset), MAX_ROWS), random_state=RANDOM_STATE)

        X = subset[features].astype(np.float32)
        y = subset[target].astype(np.float32)

        imputer = SimpleImputer(strategy="median")
        X_imp = imputer.fit_transform(X)

        X_tr, X_val, y_tr, y_val, idx_tr, idx_val = train_test_split(
            X_imp, y, subset.index, test_size=TEST_SIZE, random_state=RANDOM_STATE
        )

        model = _make_model()
        model.fit(X_tr, y_tr)

        preds = model.predict(X_val)
        mae = mean_absolute_error(y_val, preds)
        rmse = root_mean_squared_error(y_val, preds)
        print(f"  horizon={horizon}  MAE={mae:.4f}  RMSE={rmse:.4f}")

        val_rows = subset.loc[idx_val].copy()
        val_rows["sst_predicted"] = preds
        val_rows["sst_actual"] = y_val.values
        val_rows["prediction_horizon"] = horizon
        val_rows["prediction_error"] = np.abs(preds - y_val.values)
        val_rows["model_name"] = f"{MODEL_NAME}_h{horizon}"
        val_rows["source"] = "historical"
        val_rows["origin_time"] = val_rows["time"]
        val_rows["time"] = val_rows["time"] + pd.to_timedelta(horizon, unit="D")
        val_rows["confidence"] = 1.0 / (1.0 + val_rows["prediction_error"] / (np.abs(y_val.values) + 0.1))
        all_predictions.append(val_rows)

        # Future predictions from latest observations
        latest = (
            df.sort_values(["latitude", "longitude", "time"])
            .groupby(["latitude", "longitude"], as_index=False)
            .last()
        )
        X_fut = imputer.transform(latest[features].astype(np.float32))
        fut_preds = model.predict(X_fut)
        base_conf = float(max(0.0, min(1.0, 1.0 - mae / (float(np.mean(np.abs(y_val))) + 1e-6))))

        fut_rows = latest[["time", "latitude", "longitude", "sst"]].copy()
        fut_rows["origin_time"] = fut_rows["time"]
        fut_rows["time"] = fut_rows["time"] + pd.to_timedelta(horizon, unit="D")
        fut_rows["sst_predicted"] = fut_preds
        fut_rows["sst_actual"] = np.nan
        fut_rows["prediction_horizon"] = horizon
        fut_rows["prediction_error"] = np.nan
        fut_rows["model_name"] = f"{MODEL_NAME}_h{horizon}"
        fut_rows["source"] = "future"
        fut_rows["confidence"] = base_conf
        all_predictions.append(fut_rows)

        metrics_rows.append({
            "model_name": f"{MODEL_NAME}_h{horizon}",
            "horizon": horizon,
            "mae": mae,
            "rmse": rmse,
            "train_rows": len(X_tr),
            "val_rows": len(X_val),
        })

    output_cols = [
        "origin_time", "time", "latitude", "longitude",
        "sst", "sst_actual", "sst_predicted",
        "prediction_horizon", "prediction_error",
        "model_name", "confidence", "source",
    ]
    result = pd.concat(all_predictions, ignore_index=True)
    result = result[[c for c in output_cols if c in result.columns]]
    result = result.rename(columns={"sst": "sst_current"})
    result = result.sort_values(["time", "latitude", "longitude", "prediction_horizon"]).reset_index(drop=True)

    return result, pd.DataFrame(metrics_rows)


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    predictions, metrics = run_xgboost_prediction()
    predictions.to_parquet(OUTPUT_FILE, index=False)
    metrics.to_csv(METRICS_FILE, index=False)
    print(f"\nPredictions saved → {OUTPUT_FILE}  ({len(predictions):,} rows)")
    print(f"Metrics saved     → {METRICS_FILE}")
