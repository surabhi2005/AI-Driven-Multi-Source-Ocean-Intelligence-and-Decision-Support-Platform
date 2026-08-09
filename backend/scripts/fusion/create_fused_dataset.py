import duckdb
import os
import shutil
import time

# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "..", "..")
)

PROCESSED = os.path.join(
    PROJECT_ROOT,
    "processed"
)

OUTPUT = os.path.join(
    PROCESSED,
    "ocean_fusion_duckdb.parquet"
)

DEFAULT_TEMP_DRIVE_CANDIDATES = [
    "D:\\",
    "F:\\",
    os.path.splitdrive(PROJECT_ROOT)[0] + "\\"
]

MIN_TEMP_FREE_GB = 20
MAX_TEMP_GB = 40


def choose_temp_dir(candidates, min_free_gb):
    best_drive = None
    best_free = -1

    for root in candidates:
        try:
            root = os.path.abspath(root)
            print(f"Checking temp drive candidate: {root}")
            print(f"  exists: {os.path.isdir(root)}")

            if not os.path.isdir(root):
                continue

            free = shutil.disk_usage(root).free
            print(f"  free bytes: {free}")

            if free > best_free:
                best_free = free
                best_drive = root
        except OSError as exc:
            print(f"  candidate error: {exc}")
            continue

    if best_drive is None or best_free < min_free_gb * 1024**3:
        return None

    return os.path.join(best_drive, "duckdb_temp")

TEMP_DIR = choose_temp_dir(DEFAULT_TEMP_DRIVE_CANDIDATES, MIN_TEMP_FREE_GB)

if TEMP_DIR is None:
    TEMP_DIR = os.path.join(PROCESSED, "duckdb_temp")

print(f"Selected DuckDB TEMP_DIR: {TEMP_DIR}")
GRID_SIZE = 0.25

# ============================================================
# START
# ============================================================

print("=" * 70)
print("DUCKDB GRID-BASED OCEAN DATA FUSION")
print("=" * 70)

start_time = time.time()

# ============================================================
# CREATE DUCKDB CONNECTION
# ============================================================

con = duckdb.connect()

# Use limited memory so the laptop does not get overloaded
con.execute("SET memory_limit='2GB'")

# Use a few threads instead of all CPU cores
con.execute("SET threads=2")

# Avoid high memory overhead due to insertion-order preservation
con.execute("SET preserve_insertion_order=false")

# Enable temporary disk storage if DuckDB needs it
os.makedirs(TEMP_DIR, exist_ok=True)
con.execute(f"""
    SET temp_directory='{TEMP_DIR.replace('\\', '/')}'
""")
con.execute("PRAGMA max_temp_directory_size='10GB'")

print("\nDuckDB configured")
print("Memory limit: 2 GB")
print("Threads: 2")
print("Grid size:", GRID_SIZE)


# ============================================================
# FILE PATHS
# ============================================================

current_path = os.path.join(PROCESSED, "current.parquet")
climate_path = os.path.join(PROCESSED, "climate.parquet")
sst_path = os.path.join(PROCESSED, "sst.parquet")
wave_path = os.path.join(PROCESSED, "wave.parquet")
argo_path = os.path.join(PROCESSED, "argo.parquet")


# ============================================================
# CHECK FILES
# ============================================================

print("\nChecking input files...")

files = {
    "current": current_path,
    "climate": climate_path,
    "sst": sst_path,
    "wave": wave_path,
    "argo": argo_path
}

for name, path in files.items():

    if os.path.exists(path):
        print("✓", name, "found")
    else:
        raise FileNotFoundError(
            f"Missing file: {path}"
        )


# ============================================================
# CREATE BASE GRID FROM CURRENT DATA
# ============================================================

print("\nCreating current grid...")

con.execute(f"""
CREATE OR REPLACE TABLE current_grid AS

SELECT
    CAST(time AS DATE) AS time,

    CAST(
        ROUND(latitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS latitude,

    CAST(
        ROUND(longitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS longitude,

    AVG(ocean_temperature) AS ocean_temperature,

    AVG(eastward_current) AS eastward_current,

    AVG(sea_surface_height) AS sea_surface_height

FROM read_parquet('{current_path}')

GROUP BY
    CAST(time AS DATE),
    ROUND(latitude / {GRID_SIZE}),
    ROUND(longitude / {GRID_SIZE})
""")

current_count = con.execute("""
SELECT COUNT(*)
FROM current_grid
""").fetchone()[0]

print(
    "Current grid rows:",
    f"{current_count:,}"
)


# ============================================================
# CLIMATE
# ============================================================

print("\nProcessing climate...")

con.execute(f"""
CREATE OR REPLACE TABLE climate_grid AS

SELECT
    CAST(time AS DATE) AS time,

    CAST(
        ROUND(latitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS latitude,

    CAST(
        ROUND(longitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS longitude,

    AVG(u_wind) AS u_wind,

    AVG(v_wind) AS v_wind,

    AVG(wind_speed) AS wind_speed,

    AVG(total_precipitation)
        AS total_precipitation

FROM read_parquet('{climate_path}')

GROUP BY
    CAST(time AS DATE),
    ROUND(latitude / {GRID_SIZE}),
    ROUND(longitude / {GRID_SIZE})
""")

print("✓ Climate processed")


# ============================================================
# SST
# ============================================================

print("\nProcessing SST...")

con.execute(f"""
CREATE OR REPLACE TABLE sst_grid AS

SELECT
    CAST(time AS DATE) AS time,

    CAST(
        ROUND(latitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS latitude,

    CAST(
        ROUND(longitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS longitude,

    AVG(sst) AS sst,

    AVG(sst_anomaly) AS sst_anomaly

FROM read_parquet('{sst_path}')

GROUP BY
    CAST(time AS DATE),
    ROUND(latitude / {GRID_SIZE}),
    ROUND(longitude / {GRID_SIZE})
""")

print("✓ SST processed")


# ============================================================
# WAVE
# ============================================================

print("\nProcessing wave...")

con.execute(f"""
CREATE OR REPLACE TABLE wave_grid AS

SELECT
    CAST(time AS DATE) AS time,

    CAST(
        ROUND(latitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS latitude,

    CAST(
        ROUND(longitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS longitude,

    AVG(wave_height) AS wave_height,

    AVG(wave_direction) AS wave_direction,

    AVG(wave_period) AS wave_period

FROM read_parquet('{wave_path}')

GROUP BY
    CAST(time AS DATE),
    ROUND(latitude / {GRID_SIZE}),
    ROUND(longitude / {GRID_SIZE})
""")

print("✓ Wave processed")


# ============================================================
# ARGO
# ============================================================

print("\nProcessing ARGO...")

con.execute(f"""
CREATE OR REPLACE TABLE argo_grid AS

SELECT
    CAST(time AS DATE) AS time,

    CAST(
        ROUND(latitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS latitude,

    CAST(
        ROUND(longitude / {GRID_SIZE}) * {GRID_SIZE}
        AS FLOAT
    ) AS longitude,

    AVG(pressure) AS pressure,

    AVG(temperature) AS argo_temperature,

    AVG(salinity) AS salinity,

    COUNT(*) AS argo_observations

FROM read_parquet('{argo_path}')

GROUP BY
    CAST(time AS DATE),
    ROUND(latitude / {GRID_SIZE}),
    ROUND(longitude / {GRID_SIZE})
""")

print("✓ ARGO processed")


# ============================================================
# FUSION
# ============================================================

print("\n" + "=" * 70)
print("JOINING DATASETS")
print("=" * 70)

con.execute("""
CREATE OR REPLACE TABLE ocean_fusion AS

SELECT

    c.time,

    c.latitude,

    c.longitude,

    c.ocean_temperature,

    c.eastward_current,

    c.sea_surface_height,

    cl.u_wind,

    cl.v_wind,

    cl.wind_speed,

    cl.total_precipitation,

    s.sst,

    s.sst_anomaly,

    w.wave_height,

    w.wave_direction,

    w.wave_period,

    a.pressure,

    a.argo_temperature,

    a.salinity,

    a.argo_observations

FROM current_grid c

LEFT JOIN climate_grid cl

    ON c.time = cl.time

    AND c.latitude = cl.latitude

    AND c.longitude = cl.longitude

LEFT JOIN sst_grid s

    ON c.time = s.time

    AND c.latitude = s.latitude

    AND c.longitude = s.longitude

LEFT JOIN wave_grid w

    ON c.time = w.time

    AND c.latitude = w.latitude

    AND c.longitude = w.longitude

LEFT JOIN argo_grid a

    ON c.time = a.time

    AND c.latitude = a.latitude

    AND c.longitude = a.longitude
""")


# ============================================================
# ROW COUNT
# ============================================================

row_count = con.execute("""
SELECT COUNT(*)
FROM ocean_fusion
""").fetchone()[0]

print("\nFusion rows:")
print(f"{row_count:,}")


# ============================================================
# SAVE PARQUET
# ============================================================

print("\nSaving fused dataset...")

con.execute(f"""
COPY ocean_fusion
TO '{OUTPUT}'
WITH (
    FORMAT PARQUET,
    COMPRESSION ZSTD
)
""")


# ============================================================
# INSPECTION
# ============================================================

print("\nChecking output...")

result = con.execute("""
SELECT *
FROM ocean_fusion
LIMIT 5
""").df()

print(result)


# ============================================================
# STATISTICS
# ============================================================

print("\nDataset information:")

stats = con.execute("""
SELECT
    COUNT(*) AS rows,
    MIN(time) AS start_date,
    MAX(time) AS end_date,
    MIN(latitude) AS min_latitude,
    MAX(latitude) AS max_latitude,
    MIN(longitude) AS min_longitude,
    MAX(longitude) AS max_longitude
FROM ocean_fusion
""").fetchone()

print("Rows:", f"{stats[0]:,}")
print("Start:", stats[1])
print("End:", stats[2])
print("Latitude:", stats[3], "to", stats[4])
print("Longitude:", stats[5], "to", stats[6])


# ============================================================
# FINISH
# ============================================================

con.close()

elapsed = time.time() - start_time

print("\n" + "=" * 70)
print("OCEAN FUSION COMPLETE")
print("=" * 70)

print("Output:")
print(OUTPUT)

print("Rows:")
print(f"{row_count:,}")

print("Processing time:")
print(f"{elapsed / 60:.2f} minutes")

print("\n✓ DuckDB used")
print("✓ Grid-based fusion")
print("✓ Daily temporal alignment")
print("✓ 0.25° spatial grid")
print("✓ Chunked/streamed Parquet reading")
print("✓ Limited RAM usage")
print("✓ ZSTD Parquet compression")
print("✓ No BallTree")
print("✓ No huge pandas merge")
print("\nDone.")