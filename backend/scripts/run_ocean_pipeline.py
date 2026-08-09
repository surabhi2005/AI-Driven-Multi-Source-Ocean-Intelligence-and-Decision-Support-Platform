import sys
import subprocess
from pathlib import Path


# ============================================================
# PROJECT PATHS
# ============================================================

# run_ocean_pipeline.py
# Location:
# PROJECT_ROOT/backend/scripts/run_ocean_pipeline.py

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BACKEND_DIR = PROJECT_ROOT / "backend"

SCRIPTS_DIR = BACKEND_DIR / "scripts"

PROCESSING_DIR = SCRIPTS_DIR / "processing"
FUSION_DIR = SCRIPTS_DIR / "fusion"
FEATURE_DIR = SCRIPTS_DIR / "feature"
ANOMALY_DIR = SCRIPTS_DIR / "anomaly"
PREDICTION_DIR = SCRIPTS_DIR / "prediction"
RISK_DIR = SCRIPTS_DIR / "risk"
DIGITAL_TWIN_DIR = SCRIPTS_DIR / "digital_twin"

PROCESSED_DIR = PROJECT_ROOT / "processed"


# ============================================================
# PIPELINE CONFIGURATION
# ============================================================

PIPELINE = [

    # --------------------------------------------------------
    # 1. ARGO
    # --------------------------------------------------------
    {
        "name": "ARGO processing",
        "script": PROCESSING_DIR / "process_argo.py",
        "output": PROCESSED_DIR / "argo.parquet",
    },

    # --------------------------------------------------------
    # 2. SST
    # --------------------------------------------------------
    {
        "name": "SST processing",
        "script": PROCESSING_DIR / "process_sst.py",
        "output": PROCESSED_DIR / "sst.parquet",
    },

    # --------------------------------------------------------
    # 3. WAVE
    # --------------------------------------------------------
    {
        "name": "Wave processing",
        "script": PROCESSING_DIR / "process_wave.py",
        "output": PROCESSED_DIR / "wave.parquet",
    },

    # --------------------------------------------------------
    # 4. CURRENT
    # --------------------------------------------------------
    {
        "name": "Current processing",
        "script": PROCESSING_DIR / "process_current.py",
        "output": PROCESSED_DIR / "current.parquet",
    },

    # --------------------------------------------------------
    # 5. CLIMATE / WEATHER
    # --------------------------------------------------------
    {
        "name": "Climate processing",
        "script": PROCESSING_DIR / "process_climate.py",
        "output": PROCESSED_DIR / "climate.parquet",
    },

    # --------------------------------------------------------
    # 6. MULTI-SOURCE FUSION
    # --------------------------------------------------------
    {
        "name": "Ocean data fusion",
        "script": FUSION_DIR / "create_fused_dataset.py",
        "output": PROCESSED_DIR / "ocean_fusion_duckdb.parquet",
    },

    # --------------------------------------------------------
    # 7. FEATURE ENGINEERING
    # --------------------------------------------------------
    {
        "name": "Feature engineering",
        "script": FEATURE_DIR / "feature_engineering.py",
        "output": PROCESSED_DIR / "ocean_features.parquet",
    },

    # --------------------------------------------------------
    # 8. ISOLATION FOREST
    # --------------------------------------------------------
    {
        "name": "Isolation Forest",
        "script": ANOMALY_DIR / "isolation_forest.py",
        "output": PROCESSED_DIR / "anomaly_isolation_forest.parquet",
    },

    # --------------------------------------------------------
    # 9. DBSCAN
    # --------------------------------------------------------
    {
        "name": "DBSCAN",
        "script": ANOMALY_DIR / "dbscan_detection.py",
        "output": PROCESSED_DIR / "anomaly_dbscan.parquet",
    },

    # --------------------------------------------------------
    # 10. ANOMALY VALIDATION
    # --------------------------------------------------------
    {
        "name": "Anomaly validation",
        "script": ANOMALY_DIR / "anomaly_validation.py",
        "output": PROCESSED_DIR / "validated_anomalies.parquet",
    },

    # --------------------------------------------------------
    # 11. PREDICTION
    # --------------------------------------------------------
    {
        "name": "Prediction",
        "script": PREDICTION_DIR / "run_prediction.py",
        "output": PROCESSED_DIR / "predictions" / "ocean_predictions.parquet",
    },
]


# ============================================================
# HEADER
# ============================================================

print()
print("=" * 80)
print("OCEAN DIGITAL TWIN - SMART DATA PIPELINE")
print("=" * 80)

print()
print("Project root:")
print(PROJECT_ROOT)

print()
print("Backend:")
print(BACKEND_DIR)

print()
print("Scripts:")
print(SCRIPTS_DIR)

print()
print("Processed:")
print(PROCESSED_DIR)

print()
print("Python:")
print(sys.executable)


# ============================================================
# CHECK PROJECT STRUCTURE
# ============================================================

if not PROJECT_ROOT.exists():
    print()
    print("ERROR: Project root does not exist.")
    print(PROJECT_ROOT)
    sys.exit(1)


if not BACKEND_DIR.exists():
    print()
    print("ERROR: Backend directory does not exist.")
    print(BACKEND_DIR)
    sys.exit(1)


if not SCRIPTS_DIR.exists():
    print()
    print("ERROR: Scripts directory does not exist.")
    print(SCRIPTS_DIR)
    sys.exit(1)


PROCESSED_DIR.mkdir(
    parents=True,
    exist_ok=True
)

print()
print("✓ Project structure verified")
print("✓ Processed directory ready")


# ============================================================
# CHECK ALL PIPELINE SCRIPTS
# ============================================================

print()
print("=" * 80)
print("CHECKING PIPELINE SCRIPTS")
print("=" * 80)

missing_scripts = []

for stage in PIPELINE:

    script = stage["script"]

    if script.exists():

        print(
            f"✓ {stage['name']:<30} "
            f"{script.relative_to(PROJECT_ROOT)}"
        )

    else:

        print(
            f"✗ {stage['name']:<30} "
            f"{script}"
        )

        missing_scripts.append(script)


if missing_scripts:

    print()
    print("=" * 80)
    print("ERROR: MISSING PIPELINE SCRIPTS")
    print("=" * 80)

    for script in missing_scripts:
        print()
        print(script)

    print()
    print("Fix the missing script paths before running.")
    sys.exit(1)


print()
print("✓ All required pipeline scripts found")


# ============================================================
# CURRENT DATASET STATUS
# ============================================================

print()
print("=" * 80)
print("CURRENT DATASET STATUS")
print("=" * 80)

for stage in PIPELINE:

    output = stage["output"]

    if output.exists():

        size_mb = (
            output.stat().st_size
            / (1024 * 1024)
        )

        print(
            f"✓ READY     "
            f"{stage['name']:<30} "
            f"{size_mb:>10.2f} MB"
        )

    else:

        print(
            f"○ MISSING   "
            f"{stage['name']}"
        )


# ============================================================
# RUN PIPELINE
# ============================================================

executed = []
skipped = []

for number, stage in enumerate(
    PIPELINE,
    start=1
):

    name = stage["name"]
    script = stage["script"]
    output = stage["output"]

    print()
    print("=" * 80)
    print(
        f"STAGE {number}/{len(PIPELINE)}"
    )
    print("=" * 80)

    print()
    print("Stage:")
    print(name)

    print()
    print("Script:")
    print(script)

    print()
    print("Expected output:")
    print(output)


    # ========================================================
    # SKIP IF OUTPUT ALREADY EXISTS
    # ========================================================

    if output.exists():

        size_mb = (
            output.stat().st_size
            / (1024 * 1024)
        )

        print()
        print("STATUS: SKIPPED")

        print(
            f"✓ Output already exists "
            f"({size_mb:.2f} MB)"
        )

        skipped.append(name)

        continue


    # ========================================================
    # RUN MISSING STAGE
    # ========================================================

    print()
    print("STATUS: RUNNING")

    print()

    try:

        subprocess.run(
            [
                sys.executable,
                str(script)
            ],
            cwd=str(PROJECT_ROOT),
            check=True
        )

    except subprocess.CalledProcessError as error:

        print()
        print("=" * 80)
        print("PIPELINE FAILED")
        print("=" * 80)

        print()
        print("Failed stage:")
        print(name)

        print()
        print("Script:")
        print(script)

        print()
        print("Exit code:")
        print(error.returncode)

        sys.exit(error.returncode)


    # ========================================================
    # VERIFY OUTPUT
    # ========================================================

    if not output.exists():

        print()
        print("=" * 80)
        print("PIPELINE FAILED")
        print("=" * 80)

        print()
        print(
            "The script completed, but the expected "
            "Parquet output was not created:"
        )

        print()
        print(output)

        print()
        print(
            "Check the output filename inside:"
        )

        print(script)

        sys.exit(1)


    size_mb = (
        output.stat().st_size
        / (1024 * 1024)
    )

    print()
    print(
        f"✓ {name} completed successfully"
    )

    print(
        f"✓ Output created "
        f"({size_mb:.2f} MB)"
    )

    executed.append(name)


# ============================================================
# FINAL OUTPUT VERIFICATION
# ============================================================

print()
print("=" * 80)
print("FINAL OUTPUT VERIFICATION")
print("=" * 80)

missing_outputs = []

for stage in PIPELINE:

    output = stage["output"]

    if output.exists():

        size_mb = (
            output.stat().st_size
            / (1024 * 1024)
        )

        print(
            f"✓ {output.name:<40}"
            f"{size_mb:>10.2f} MB"
        )

    else:

        print(
            f"✗ {output.name:<40}"
            f"MISSING"
        )

        missing_outputs.append(output)


if missing_outputs:

    print()
    print("ERROR: Some outputs are missing.")

    for output in missing_outputs:
        print(
            "  ",
            output
        )

    sys.exit(1)


# ============================================================
# SUMMARY
# ============================================================

print()
print("=" * 80)
print("PIPELINE SUMMARY")
print("=" * 80)

print()

print(
    "Total stages :",
    len(PIPELINE)
)

print(
    "Executed     :",
    len(executed)
)

print(
    "Skipped      :",
    len(skipped)
)


if executed:

    print()
    print("Executed stages:")

    for name in executed:

        print(
            "  ✓",
            name
        )


if skipped:

    print()
    print("Skipped stages:")

    for name in skipped:

        print(
            "  →",
            name
        )


# ============================================================
# DATA PIPELINE FLOW
# ============================================================

print()
print("=" * 80)
print("OCEAN DATA PIPELINE")
print("=" * 80)

print()

print(
    "ARGO + SST + WAVE + CURRENT + CLIMATE"
)

print(
    "                  ↓"
)

print(
    "          DATA PROCESSING"
)

print(
    "                  ↓"
)

print(
    "        MULTI-SOURCE FUSION"
)

print(
    "                  ↓"
)

print(
    "        FEATURE ENGINEERING"
)

print(
    "                  ↓"
)

print(
    "        ISOLATION FOREST"
)

print(
    "                  ↓"
)

print(
    "              DBSCAN"
)

print(
    "                  ↓"
)

print(
    "         ANOMALY VALIDATION"
)

print(
    "                  ↓"
)

print(
    "             PREDICTION"
)

print(
    "                  ↓"
)

print(
    "             RISK ENGINE"
)

print(
    "                  ↓"
)

print(
    "         HISTORICAL DIGITAL TWIN"
)

print(
    "                  ↓"
)

print(
    "             BACKEND APIs"
)

print(
    "                  ↓"
)

print(
    "          REACT FRONTEND"
)


# ============================================================
# FINAL
# ============================================================

print()
print("=" * 80)
print("OCEAN DIGITAL TWIN PIPELINE READY")
print("=" * 80)

print()

print(
    "✓ Existing Parquet files were skipped."
)

print(
    "✓ Missing stages were processed."
)

print(
    "✓ Outputs were verified."
)

print()

print(
    "Important:"
)

print(
    "Existing datasets will NOT be reprocessed "
    "unless their corresponding Parquet file "
    "is deleted."
)

print()
print("Done.")