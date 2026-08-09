"""
LSTM SST prediction model (future stage).
Requires: prepare_sequences.py to have been run first.
Requires: tensorflow or torch. Falls back with a clear error if unavailable.

Usage:
    python prepare_sequences.py   # build sequences first
    python lstm_model.py          # train LSTM
"""
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]
PROCESSED_DIR = PROJECT_ROOT / "processed"
SEQ_FILE = PROCESSED_DIR / "predictions" / "lstm_sequences.npz"
OUTPUT_DIR = PROCESSED_DIR / "predictions"
METRICS_FILE = OUTPUT_DIR / "lstm_metrics.csv"

HORIZONS = [1, 2, 3]
EPOCHS = 20
BATCH_SIZE = 256
VALIDATION_SPLIT = 0.2
RANDOM_STATE = 42


def _load_sequences() -> tuple[np.ndarray, np.ndarray]:
    if not SEQ_FILE.exists():
        raise FileNotFoundError(
            f"Sequence file not found: {SEQ_FILE}\n"
            "Run prepare_sequences.py first."
        )
    data = np.load(SEQ_FILE)
    return data["X"].astype(np.float32), data["y"].astype(np.float32)


def train_with_keras(X: np.ndarray, y: np.ndarray) -> pd.DataFrame:
    import tensorflow as tf
    from tensorflow import keras

    tf.random.set_seed(RANDOM_STATE)
    n, seq_len, n_features = X.shape
    n_outputs = y.shape[1]

    model = keras.Sequential([
        keras.layers.Input(shape=(seq_len, n_features)),
        keras.layers.LSTM(64, return_sequences=False),
        keras.layers.Dropout(0.2),
        keras.layers.Dense(32, activation="relu"),
        keras.layers.Dense(n_outputs),
    ])
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    model.summary()

    history = model.fit(
        X, y,
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        validation_split=VALIDATION_SPLIT,
        verbose=1,
    )

    val_mae = history.history["val_mae"][-1]
    val_loss = history.history["val_loss"][-1]
    print(f"\nFinal val_mae={val_mae:.4f}  val_loss={val_loss:.4f}")

    rows = []
    for i, h in enumerate(HORIZONS):
        # Per-horizon MAE on validation portion
        split = int(len(X) * (1 - VALIDATION_SPLIT))
        preds = model.predict(X[split:], verbose=0)
        mae = float(np.mean(np.abs(preds[:, i] - y[split:, i])))
        rmse = float(np.sqrt(np.mean((preds[:, i] - y[split:, i]) ** 2)))
        rows.append({"model_name": f"lstm_sst_h{h}", "horizon": h, "mae": mae, "rmse": rmse})
        print(f"  horizon={h}  MAE={mae:.4f}  RMSE={rmse:.4f}")

    return pd.DataFrame(rows)


def main() -> None:
    print("=" * 60)
    print("LSTM SST PREDICTION MODEL")
    print("=" * 60)
    print("NOTE: LSTM is a future-stage model.")
    print("Use run_prediction.py (XGBoost) as the primary model.\n")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    X, y = _load_sequences()
    print(f"Sequences loaded: X={X.shape}  y={y.shape}")

    try:
        metrics = train_with_keras(X, y)
    except ImportError:
        raise ImportError(
            "TensorFlow is required for LSTM training.\n"
            "Install with: pip install tensorflow\n"
            "Or use run_prediction.py for XGBoost-based prediction."
        )

    metrics.to_csv(METRICS_FILE, index=False)
    print(f"\nMetrics saved → {METRICS_FILE}")


if __name__ == "__main__":
    main()
