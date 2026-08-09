"""
Model evaluation: loads saved metrics CSVs and prints a comparison table.
Run after baseline_models.py and xgboost_model.py (or run_prediction.py).
"""
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]
OUTPUT_DIR = PROJECT_ROOT / "processed" / "predictions"

METRIC_FILES = {
    "xgboost": OUTPUT_DIR / "xgboost_metrics.csv",
    "random_forest": OUTPUT_DIR / "baseline_random_forest_metrics.csv",
    "gradient_boosting": OUTPUT_DIR / "baseline_gradient_boosting_metrics.csv",
    "run_prediction": OUTPUT_DIR / "prediction_metrics.csv",
}


def load_metrics() -> pd.DataFrame:
    frames = []
    for label, path in METRIC_FILES.items():
        if path.exists():
            df = pd.read_csv(path)
            if "model" not in df.columns and "model_name" not in df.columns:
                df["model"] = label
            frames.append(df)
        else:
            print(f"  [skip] {path.name} not found")

    if not frames:
        raise FileNotFoundError(
            f"No metric files found in {OUTPUT_DIR}. "
            "Run baseline_models.py and/or xgboost_model.py first."
        )
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    print("=" * 60)
    print("MODEL EVALUATION COMPARISON")
    print("=" * 60)

    df = load_metrics()

    name_col = "model_name" if "model_name" in df.columns else "model"
    horizon_col = "horizon" if "horizon" in df.columns else None

    display_cols = [c for c in [name_col, horizon_col, "mae", "rmse"] if c and c in df.columns]
    df_display = df[display_cols].copy()

    if horizon_col:
        df_display = df_display.sort_values([horizon_col, "mae"])

    pd.set_option("display.float_format", "{:.4f}".format)
    pd.set_option("display.max_rows", 50)
    print(df_display.to_string(index=False))

    summary_path = OUTPUT_DIR / "model_comparison.csv"
    df_display.to_csv(summary_path, index=False)
    print(f"\nComparison saved → {summary_path}")

    if "mae" in df_display.columns:
        best = df_display.loc[df_display["mae"].idxmin()]
        print(f"\nBest model by MAE: {best[name_col]}  MAE={best['mae']:.4f}")


if __name__ == "__main__":
    main()
