import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, root_mean_squared_error
from sklearn.model_selection import train_test_split

try:
    from xgboost import XGBRegressor
    MODEL_NAME = "xgboost_sst"
except ImportError:
    from sklearn.ensemble import RandomForestRegressor
    XGBRegressor = RandomForestRegressor
    MODEL_NAME = "random_forest_sst"


# ============================================================
# PATHS
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]
PROCESSED_DIR = PROJECT_ROOT / "processed"
PREDICTION_DIR = PROCESSED_DIR / "predictions"
INPUT_FILE = PROCESSED_DIR / "ocean_features.parquet"
OUTPUT_FILE = PREDICTION_DIR / "ocean_predictions.parquet"
METRICS_FILE = PREDICTION_DIR / "prediction_metrics.csv"


# ============================================================
# CONFIGURATION
# ============================================================

TARGET_COLUMN = "sst"
HORIZONS = [1, 2, 3]
MAX_TRAIN_ROWS = 80_000
RANDOM_STATE = 42
TEST_SIZE = 0.2


# ============================================================
# FEATURE SELECTION
# ============================================================

# latitude/longitude are kept as index columns, NOT model features
BASE_FEATURE_COLUMNS = [
    "ocean_temperature",
    "eastward_current",
    "sea_surface_height",
    "u_wind",
    "v_wind",
    "wind_speed",
    "total_precipitation",
    "sst",
    "sst_anomaly",
    "wave_height",
    "wave_direction",
    "wave_period",
    "pressure",
    "argo_temperature",
    "salinity",
    "argo_observations",
    "year",
    "month",
    "day",
    "day_of_year",
    "day_of_year_sin",
    "day_of_year_cos",
    "month_sin",
    "month_cos",
    "absolute_latitude",
    "northern_hemisphere",
    "eastern_region",
    "calculated_wind_speed",
    "wind_direction",
    "wind_intensity_class",
    "current_speed",
    "current_intensity_class",
    "strong_current_indicator",
    "sea_surface_height_abs",
    "sst_ocean_temperature_difference",
    "temperature_difference_abs",
    "sst_anomaly_abs",
    "warm_sst_anomaly_flag",
    "cold_sst_anomaly_flag",
    "extreme_sst_anomaly_flag",
    "marine_heatwave_candidate",
    "wave_height_class",
    "high_wave_indicator",
    "long_wave_period_indicator",
    "wave_energy_proxy",
    "precipitation_filled",
    "heavy_precipitation_indicator",
    "salinity_deviation",
    "abnormal_salinity_indicator",
    "argo_observations_filled",
    "argo_available",
    "climate_available",
    "sst_available",
    "wave_available",
    "argo_available_flag",
    "available_source_count",
    "data_completeness_score",
]


# How many rows to load for training (keeps memory low on large datasets)
MAX_LOAD_ROWS = 150_000


def load_data(path: Path) -> pd.DataFrame:
    print(f"Loading feature dataset from: {path}")

    if not path.exists():
        raise FileNotFoundError(f"Feature dataset not found: {path}")

    pf = pq.ParquetFile(path)
    schema_names = pf.schema.names

    # Build deduplicated column list
    index_cols = ["time", "latitude", "longitude", TARGET_COLUMN]
    seen: set[str] = set(index_cols)
    feature_cols_present = [
        col for col in BASE_FEATURE_COLUMNS
        if col not in seen and col in schema_names and not seen.add(col)  # type: ignore[func-returns-value]
    ]
    required_columns = [c for c in index_cols if c in schema_names] + feature_cols_present

    missing = [c for c in index_cols if c not in schema_names]
    if missing:
        raise ValueError(f"Missing required columns in feature dataset: {missing}")

    total_rows = pf.metadata.num_rows
    print(f"Dataset has {total_rows:,} rows — reading {MAX_LOAD_ROWS:,} via row-group sampling")

    # Sample row groups instead of reading everything then sampling
    # This keeps peak RAM to ~MAX_LOAD_ROWS rows only
    rng = np.random.default_rng(RANDOM_STATE)
    num_groups = pf.num_row_groups
    rows_per_group = max(1, MAX_LOAD_ROWS // num_groups)

    batches = []
    collected = 0
    group_order = rng.permutation(num_groups)
    for g in group_order:
        if collected >= MAX_LOAD_ROWS:
            break
        table = pf.read_row_group(g, columns=required_columns)
        n = min(rows_per_group, MAX_LOAD_ROWS - collected, table.num_rows)
        idx = rng.choice(table.num_rows, size=n, replace=False)
        batches.append(table.take(idx).to_pandas())
        collected += n

    df = pd.concat(batches, ignore_index=True)

    # Drop any duplicate columns
    df = df.loc[:, ~df.columns.duplicated()]

    # Stratified resample by latitude band so all climate zones are represented.
    # Replaces the random row-group sample with a geographically balanced one,
    # which directly improves R2 by including polar and tropical SST extremes.
    df['_lat_band'] = pd.cut(df['latitude'], bins=10, labels=False)
    rows_per_band = MAX_LOAD_ROWS // 10
    sampled = (
        df.groupby('_lat_band', group_keys=False)
        .apply(lambda g: g.sample(n=min(len(g), rows_per_band), random_state=RANDOM_STATE))
    )
    remaining = MAX_LOAD_ROWS - len(sampled)
    if remaining > 0:
        leftover = df.drop(sampled.index)
        if len(leftover) > 0:
            sampled = pd.concat([
                sampled,
                leftover.sample(n=min(remaining, len(leftover)), random_state=RANDOM_STATE),
            ])
    df = sampled.drop(columns=['_lat_band']).reset_index(drop=True)

    df["time"] = pd.to_datetime(df["time"])

    if df.empty:
        raise ValueError("Loaded feature dataset is empty.")

    # Cast column-by-column to avoid large contiguous allocation
    for col in df.columns:
        if col == "time":
            continue
        if pd.api.types.is_float_dtype(df[col]):
            df[col] = df[col].astype(np.float32)
        elif pd.api.types.is_integer_dtype(df[col]):
            df[col] = pd.to_numeric(df[col], downcast="integer")

    df = df.sort_values(["latitude", "longitude", "time"]).reset_index(drop=True)

    print(f"Loaded {len(df):,} rows, {len(df.columns)} columns")
    return df


def build_feature_matrix(df: pd.DataFrame) -> list[str]:
    # lat/lon are valid predictors — add them explicitly here (not in BASE_FEATURE_COLUMNS
    # to avoid the duplicate-column issue in load_data)
    candidate = ["latitude", "longitude"] + BASE_FEATURE_COLUMNS
    features = [name for name in candidate if name in df.columns]
    features = [name for name in features if pd.api.types.is_numeric_dtype(df[name].dtype)]
    features = [name for name in features if df[name].notna().any()]
    # Remove duplicates while preserving order
    seen: set[str] = set()
    features = [f for f in features if not (f in seen or seen.add(f))]

    if TARGET_COLUMN not in df.columns or df[TARGET_COLUMN].isna().all():
        raise ValueError("Feature dataset does not contain usable SST values.")

    if "sst" in features:
        features.remove("sst")

    print(f"Using {len(features)} model features")
    return features


def create_horizon_targets(df: pd.DataFrame, horizons: list[int]) -> pd.DataFrame:
    for horizon in horizons:
        target_name = f"sst_target_h{horizon}"
        df[target_name] = df.groupby(["latitude", "longitude"])[TARGET_COLUMN].shift(-horizon)

    return df


def create_model() -> object:
    if MODEL_NAME.startswith("xgboost"):
        return XGBRegressor(
            objective="reg:squarederror",
            n_estimators=80,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=RANDOM_STATE,
            n_jobs=4,
            verbosity=0,
        )

    return XGBRegressor(random_state=RANDOM_STATE, n_jobs=4)


def train_and_evaluate(
    df: pd.DataFrame,
    features: list[str],
    horizon: int,
) -> tuple[object, SimpleImputer, dict]:
    target_name = f"sst_target_h{horizon}"
    relevant_columns = features + [target_name]
    training_df = df.loc[df[target_name].notna(), relevant_columns]

    if training_df.empty:
        raise ValueError(f"No training rows available for horizon {horizon}.")

    training_df = training_df.sample(
        n=min(len(training_df), MAX_TRAIN_ROWS),
        random_state=RANDOM_STATE,
    )

    # Pass numpy array to imputer to avoid narwhals duplicate-column check
    X = training_df[features].to_numpy(dtype=np.float32)
    y = training_df[target_name].to_numpy(dtype=np.float32)

    imputer = SimpleImputer(strategy="mean")
    X_imputed = imputer.fit_transform(X)

    X_train, X_val, y_train, y_val = train_test_split(
        X_imputed,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
    )

    model = create_model()
    model.fit(X_train, y_train)

    predictions = model.predict(X_val)
    mae = mean_absolute_error(y_val, predictions)
    rmse = root_mean_squared_error(y_val, predictions)

    summary = {
        "horizon": horizon,
        "model_name": f"{MODEL_NAME}_h{horizon}",
        "train_rows": len(training_df),
        "validation_rows": len(y_val),
        "mae": float(mae),
        "rmse": float(rmse),
        "mean_actual": float(np.mean(np.abs(y_val))),
    }

    print(
        f"Horizon {horizon}: {summary['train_rows']} rows, "
        f"MAE={summary['mae']:.4f}, RMSE={summary['rmse']:.4f}"
    )

    return model, imputer, summary


def score_predictions(actual: pd.Series, predicted: np.ndarray) -> np.ndarray:
    error = np.abs(predicted - actual.values.astype(float))
    return 1.0 / (1.0 + error / (np.abs(actual.values.astype(float)) + 0.1))


def assemble_prediction_frame(
    rows: pd.DataFrame,
    features: list[str],
    model: object,
    imputer: SimpleImputer,
    horizon: int,
    model_name: str,
    historical: bool,
    default_confidence: float | None = None,
) -> pd.DataFrame:
    rows = rows.copy()
    rows["origin_time"] = rows["time"]
    rows["time"] = rows["time"] + pd.to_timedelta(horizon, unit="D")

    X = rows[features].to_numpy(dtype=np.float32)
    X = imputer.transform(X)
    rows["sst_predicted"] = model.predict(X)
    rows["prediction_horizon"] = horizon
    rows["model_name"] = model_name

    if historical:
        rows["sst_actual"] = rows[f"sst_target_h{horizon}"]
        rows["prediction_error"] = np.abs(rows["sst_predicted"] - rows["sst_actual"])
        rows["confidence"] = score_predictions(rows["sst_actual"], rows["sst_predicted"])
    else:
        rows["sst_actual"] = np.nan
        rows["prediction_error"] = np.nan
        rows["confidence"] = default_confidence if default_confidence is not None else np.nan

    return rows[
        [
            "origin_time",
            "time",
            "latitude",
            "longitude",
            "sst",
            "sst_actual",
            "sst_predicted",
            "prediction_horizon",
            "prediction_error",
            "model_name",
            "confidence",
        ]
    ].rename(columns={"sst": "sst_current"})


def build_predictions(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    print("Preparing horizon targets...")
    df = create_horizon_targets(df, HORIZONS)

    required_columns = ["time", "latitude", "longitude", "sst"] + features + [f"sst_target_h{h}" for h in HORIZONS]
    # Deduplicate while preserving order
    seen_cols: set[str] = set()
    available_columns = [
        col for col in required_columns
        if col in df.columns and not (col in seen_cols or seen_cols.add(col))  # type: ignore[func-returns-value]
    ]
    df = df[available_columns]

    models = {}
    imputers = {}
    metrics = []
    predictions = []

    for horizon in HORIZONS:
        model, imputer, summary = train_and_evaluate(df, features, horizon)
        models[horizon] = model
        imputers[horizon] = imputer
        metrics.append(summary)

        historical_rows = df[df[f"sst_target_h{horizon}"].notna()].copy()
        print(f"Creating historical prediction records for horizon {horizon}...")
        predictions.append(
            assemble_prediction_frame(
                historical_rows,
                features,
                model,
                imputer,
                horizon,
                summary["model_name"],
                historical=True,
            )
        )

    historical_df = pd.concat(predictions, ignore_index=True)
    historical_df["source"] = "historical"

    print("Generating future predictions for the latest available observations...")
    latest_rows = (
        df.sort_values(["latitude", "longitude", "time"])
        .groupby(["latitude", "longitude"], as_index=False)
        .last()
    )

    future_predictions = []
    for horizon in HORIZONS:
        summary = next(item for item in metrics if item["horizon"] == horizon)
        base_confidence = float(
            max(0.0, min(1.0, 1.0 - summary["mae"] / (summary["mean_actual"] + 1e-6)))
        )
        future_predictions.append(
            assemble_prediction_frame(
                latest_rows,
                features,
                models[horizon],
                imputers[horizon],
                horizon,
                summary["model_name"],
                historical=False,
                default_confidence=base_confidence,
            )
        )

    future_df = pd.concat(future_predictions, ignore_index=True)
    future_df["source"] = "future"

    result = pd.concat([historical_df, future_df], ignore_index=True)
    result = result.sort_values(["time", "latitude", "longitude", "prediction_horizon"]).reset_index(drop=True)

    return result, pd.DataFrame(metrics)


def main() -> None:
    print("=" * 70)
    print("OCEAN SST PREDICTION")
    print("=" * 70)

    os.makedirs(PREDICTION_DIR, exist_ok=True)

    df = load_data(INPUT_FILE)
    features = build_feature_matrix(df)
    predictions, metrics = build_predictions(df, features)

    print(f"Saving predictions to: {OUTPUT_FILE}")
    predictions.to_parquet(OUTPUT_FILE, index=False)

    print(f"Saving prediction metrics to: {METRICS_FILE}")
    metrics.to_csv(METRICS_FILE, index=False)

    print("Prediction dataset created")
    print(f"Rows: {len(predictions):,}")
    print(f"Output file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
