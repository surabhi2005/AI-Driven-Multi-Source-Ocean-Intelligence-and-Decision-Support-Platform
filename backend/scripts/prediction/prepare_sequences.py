"""
Prepares fixed-length time sequences from ocean_features.parquet for LSTM training.
Output: processed/predictions/lstm_sequences.npz
  X shape: (N, SEQ_LEN, n_features)
  y shape: (N, n_horizons)
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]
PROCESSED_DIR = PROJECT_ROOT / "processed"
INPUT_FILE = PROCESSED_DIR / "ocean_features.parquet"
OUTPUT_DIR = PROCESSED_DIR / "predictions"
OUTPUT_FILE = OUTPUT_DIR / "lstm_sequences.npz"

SEQ_LEN = 10        # look-back window (time steps)
HORIZONS = [1, 2, 3]
MAX_LOCATIONS = 500  # cap number of lat/lon groups to limit memory
RANDOM_STATE = 42

FEATURE_COLS = [
    "sst", "ocean_temperature", "eastward_current", "sea_surface_height",
    "u_wind", "v_wind", "wave_height", "wave_period",
    "sst_anomaly", "current_speed", "wave_energy_proxy",
    "day_of_year_sin", "day_of_year_cos", "month_sin", "month_cos",
    "absolute_latitude", "northern_hemisphere",
]


def build_sequences(group: pd.DataFrame, features: list[str]) -> tuple[np.ndarray, np.ndarray]:
    arr = group[features].values.astype(np.float32)
    targets = group[[f"sst_h{h}" for h in HORIZONS]].values.astype(np.float32)

    X_seqs, y_seqs = [], []
    for i in range(SEQ_LEN, len(arr)):
        if not np.any(np.isnan(targets[i])):
            X_seqs.append(arr[i - SEQ_LEN: i])
            y_seqs.append(targets[i])

    if not X_seqs:
        return np.empty((0, SEQ_LEN, len(features))), np.empty((0, len(HORIZONS)))

    return np.stack(X_seqs), np.stack(y_seqs)


def main() -> None:
    print("=" * 60)
    print("PREPARE LSTM SEQUENCES")
    print("=" * 60)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loading {INPUT_FILE}")
    df = pd.read_parquet(INPUT_FILE)
    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values(["latitude", "longitude", "time"]).reset_index(drop=True)

    features = [c for c in FEATURE_COLS if c in df.columns]
    print(f"Sequence features: {len(features)}")

    # Impute missing values globally before sequencing
    imputer = SimpleImputer(strategy="median")
    df[features] = imputer.fit_transform(df[features])

    # Create horizon targets
    for h in HORIZONS:
        df[f"sst_h{h}"] = df.groupby(["latitude", "longitude"])["sst"].shift(-h)

    # Sample locations to keep memory manageable
    locations = df[["latitude", "longitude"]].drop_duplicates()
    if len(locations) > MAX_LOCATIONS:
        locations = locations.sample(n=MAX_LOCATIONS, random_state=RANDOM_STATE)
        df = df.merge(locations, on=["latitude", "longitude"])

    print(f"Building sequences from {len(locations)} locations...")

    all_X, all_y = [], []
    for _, group in df.groupby(["latitude", "longitude"]):
        X_seq, y_seq = build_sequences(group, features)
        if len(X_seq):
            all_X.append(X_seq)
            all_y.append(y_seq)

    if not all_X:
        raise ValueError("No sequences could be built. Check SEQ_LEN vs data length.")

    X = np.concatenate(all_X, axis=0)
    y = np.concatenate(all_y, axis=0)

    # Normalise features across the sequence dimension
    n, t, f = X.shape
    scaler = StandardScaler()
    X_flat = X.reshape(-1, f)
    X_scaled = scaler.fit_transform(X_flat).reshape(n, t, f).astype(np.float32)

    print(f"X shape: {X_scaled.shape}  y shape: {y.shape}")

    np.savez_compressed(OUTPUT_FILE, X=X_scaled, y=y, feature_names=np.array(features))
    print(f"Sequences saved → {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
