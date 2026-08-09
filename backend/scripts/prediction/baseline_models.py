"""
Baseline SST prediction models (Random Forest / Gradient Boosting).
Run standalone or import train_baseline() for comparison.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import root_mean_squared_error
from sklearn.model_selection import train_test_split

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]
PROCESSED_DIR = PROJECT_ROOT / "processed"
INPUT_FILE = PROCESSED_DIR / "ocean_features.parquet"
OUTPUT_DIR = PROCESSED_DIR / "predictions"

HORIZONS = [1, 2, 3]
MAX_ROWS = 100_000
RANDOM_STATE = 42
TEST_SIZE = 0.2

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

MODELS = {
    "random_forest": RandomForestRegressor(
        n_estimators=100, max_depth=10, n_jobs=4, random_state=RANDOM_STATE
    ),
    "gradient_boosting": GradientBoostingRegressor(
        n_estimators=80, max_depth=5, learning_rate=0.1, random_state=RANDOM_STATE
    ),
}


def train_baseline(model_name: str = "random_forest") -> dict:
    print(f"Loading {INPUT_FILE}")
    df = pd.read_parquet(INPUT_FILE)
    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values(["latitude", "longitude", "time"]).reset_index(drop=True)

    features = [c for c in FEATURE_COLS if c in df.columns and df[c].notna().any()]
    print(f"Features: {len(features)}")

    results = []
    for horizon in HORIZONS:
        target = f"sst_h{horizon}"
        df[target] = df.groupby(["latitude", "longitude"])["sst"].shift(-horizon)

        subset = df[df[target].notna()][features + [target]].dropna(subset=[target])
        subset = subset.sample(n=min(len(subset), MAX_ROWS), random_state=RANDOM_STATE)

        X = subset[features].astype(np.float32)
        y = subset[target].astype(np.float32)

        imputer = SimpleImputer(strategy="median")
        X_imp = imputer.fit_transform(X)

        X_tr, X_val, y_tr, y_val = train_test_split(
            X_imp, y, test_size=TEST_SIZE, random_state=RANDOM_STATE
        )

        model = MODELS[model_name]
        model.fit(X_tr, y_tr)
        preds = model.predict(X_val)

        mae = mean_absolute_error(y_val, preds)
        rmse = root_mean_squared_error(y_val, preds)
        print(f"  horizon={horizon}  MAE={mae:.4f}  RMSE={rmse:.4f}")
        results.append({"model": model_name, "horizon": horizon, "mae": mae, "rmse": rmse})

    return results


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in MODELS:
        print(f"\n{'='*60}\nBaseline: {name}\n{'='*60}")
        res = train_baseline(name)
        pd.DataFrame(res).to_csv(
            OUTPUT_DIR / f"baseline_{name}_metrics.csv", index=False
        )
        print(f"Saved metrics → {OUTPUT_DIR / f'baseline_{name}_metrics.csv'}")
