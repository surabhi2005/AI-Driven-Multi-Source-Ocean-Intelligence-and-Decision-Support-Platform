import pandas as pd
import numpy as np
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
FEATURES_FILE = PROJECT_ROOT / "processed" / "ocean_features.parquet"
ANOMALY_FILE  = PROJECT_ROOT / "processed" / "validated_anomalies.parquet"


# ============================================================
# THRESHOLDS
# ============================================================

THRESHOLDS = {
    "wave_height":   {"medium": 2.0,  "high": 3.5,  "extreme": 5.0},
    "wind_speed":    {"medium": 10.0, "high": 17.0, "extreme": 24.0},
    "sst_anomaly":   {"medium": 1.5,  "high": 3.0,  "extreme": 5.0},
    "current_speed": {"medium": 0.5,  "high": 1.0,  "extreme": 1.5},
}

SEVERITY_WEIGHTS = {"NORMAL": 0, "MEDIUM": 25, "HIGH": 60, "EXTREME": 100}


# ============================================================
# SCORE A SINGLE ROW
# ============================================================

def _score_row(row: dict) -> dict:
    scores = []

    for field, levels in THRESHOLDS.items():
        val = row.get(field)
        if val is None or (isinstance(val, float) and np.isnan(val)):
            continue
        val = abs(float(val))
        if val >= levels["extreme"]:
            scores.append(100)
        elif val >= levels["high"]:
            scores.append(60)
        elif val >= levels["medium"]:
            scores.append(25)
        else:
            scores.append(0)

    # Boost from validated anomaly severity
    severity = (row.get("validated_anomaly_severity") or "NORMAL").upper()
    scores.append(SEVERITY_WEIGHTS.get(severity, 0))

    # Boost from validation score (0-1 → 0-20)
    vs = row.get("validation_score")
    if vs is not None:
        try:
            scores.append(float(vs) * 20)
        except (ValueError, TypeError):
            pass

    if not scores:
        risk_score = 0.0
    else:
        risk_score = min(100.0, sum(scores) / len(scores))

    if risk_score >= 75:
        risk_level = "EXTREME"
    elif risk_score >= 50:
        risk_level = "HIGH"
    elif risk_score >= 25:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return {
        "risk_score": round(risk_score, 2),
        "risk_level": risk_level,
    }


# ============================================================
# LOAD & MERGE DATA
# ============================================================

def _load_data(limit: int = 1000) -> pd.DataFrame:
    if not FEATURES_FILE.exists():
        raise FileNotFoundError(f"Features file not found: {FEATURES_FILE}")

    cols = [
        "time", "latitude", "longitude",
        "sst", "sst_anomaly", "wave_height",
        "wind_speed", "current_speed",
    ]
    df = pd.read_parquet(FEATURES_FILE)
    existing = [c for c in cols if c in df.columns]
    df = df[existing].copy()

    if "time" in df.columns:
        df["time"] = pd.to_datetime(df["time"], errors="coerce")

    if ANOMALY_FILE.exists():
        anom_cols = [
            "time", "latitude", "longitude",
            "validated_anomaly", "validated_anomaly_severity",
            "validated_anomaly_type", "validation_score",
        ]
        anom = pd.read_parquet(ANOMALY_FILE)
        anom_existing = [c for c in anom_cols if c in anom.columns]
        anom = anom[anom_existing].copy()
        anom["time"] = pd.to_datetime(anom["time"], errors="coerce")

        df = df.merge(anom, on=["time", "latitude", "longitude"], how="left")
        df["validated_anomaly"] = (
            pd.to_numeric(df.get("validated_anomaly", 0), errors="coerce")
            .fillna(0).astype(int)
        )
        df["validated_anomaly_severity"] = (
            df.get("validated_anomaly_severity", pd.Series(dtype=str))
            .fillna("NORMAL")
        )
    else:
        df["validated_anomaly"] = 0
        df["validated_anomaly_severity"] = "NORMAL"

    df = df.replace([np.inf, -np.inf], np.nan)

    if "time" in df.columns:
        df = df.sort_values("time", ascending=False)

    return df.head(limit)


# ============================================================
# PUBLIC: ASSESS RISK
# ============================================================

def assess_risk(
    lat: float = None,
    lon: float = None,
    start_time: str = None,
    end_time: str = None,
    limit: int = 500,
) -> list:
    df = _load_data(limit=min(limit * 2, 5000))

    if lat is not None:
        df = df[df["latitude"] == lat]
    if lon is not None:
        df = df[df["longitude"] == lon]
    if start_time:
        df = df[df["time"] >= pd.to_datetime(start_time)]
    if end_time:
        df = df[df["time"] <= pd.to_datetime(end_time)]

    df = df.head(limit)

    # Convert datetime for JSON
    if "time" in df.columns:
        df["time"] = df["time"].dt.strftime("%Y-%m-%d %H:%M:%S")

    df = df.astype(object).where(pd.notna(df), None)
    records = df.to_dict(orient="records")

    results = []
    for row in records:
        risk = _score_row(row)
        results.append({**row, **risk})

    return results


# ============================================================
# PUBLIC: RISK SUMMARY
# ============================================================

def risk_summary(limit: int = 2000) -> dict:
    df = _load_data(limit=limit)
    df_dict = df.astype(object).where(pd.notna(df), None).to_dict(orient="records")

    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "EXTREME": 0}
    scores = []

    for row in df_dict:
        risk = _score_row(row)
        counts[risk["risk_level"]] += 1
        scores.append(risk["risk_score"])

    total = len(scores)
    avg_score = round(sum(scores) / total, 2) if total else 0

    # Overall platform risk level
    if counts["EXTREME"] > 0:
        overall = "EXTREME"
    elif counts["HIGH"] > total * 0.1:
        overall = "HIGH"
    elif counts["MEDIUM"] > total * 0.2:
        overall = "MEDIUM"
    else:
        overall = "LOW"

    return {
        "total_assessed": total,
        "average_risk_score": avg_score,
        "overall_risk_level": overall,
        "distribution": counts,
    }
