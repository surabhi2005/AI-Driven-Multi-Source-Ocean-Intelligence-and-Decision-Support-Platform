import duckdb
import os

# ============================================================
# CONFIGURATION
# ============================================================

PROCESSED = "../processed"

INPUT = os.path.join(
    PROCESSED,
    "ocean_fusion_duckdb.parquet"
)

# ============================================================
# START
# ============================================================

print("=" * 70)
print("OCEAN DIGITAL TWIN FUSED DATASET INSPECTION")
print("=" * 70)

if not os.path.exists(INPUT):
    raise FileNotFoundError(
        f"File not found: {INPUT}"
    )

con = duckdb.connect()

# ============================================================
# BASIC INFORMATION
# ============================================================

print("\nFile:")
print(INPUT)

file_size = os.path.getsize(INPUT) / (1024 * 1024)

print(
    f"Size: {file_size:.2f} MB"
)

# ============================================================
# ROW COUNT
# ============================================================

row_count = con.execute(f"""
SELECT COUNT(*)
FROM read_parquet('{INPUT}')
""").fetchone()[0]

print("\nRows:")
print(f"{row_count:,}")

# ============================================================
# COLUMNS
# ============================================================

print("\nColumns:")

columns = con.execute(f"""
DESCRIBE
SELECT *
FROM read_parquet('{INPUT}')
""").fetchall()

for column in columns:
    print(
        f"  {column[0]:25} {column[1]}"
    )

# ============================================================
# FIRST 10 ROWS
# ============================================================

print("\n" + "=" * 70)
print("FIRST 10 ROWS")
print("=" * 70)

first_rows = con.execute(f"""
SELECT *
FROM read_parquet('{INPUT}')
LIMIT 10
""").df()

print(first_rows.to_string(index=False))

# ============================================================
# TIME RANGE
# ============================================================

print("\n" + "=" * 70)
print("TIME RANGE")
print("=" * 70)

time_info = con.execute(f"""
SELECT
    MIN(time),
    MAX(time),
    COUNT(DISTINCT time)
FROM read_parquet('{INPUT}')
""").fetchone()

print("Start:", time_info[0])
print("End:", time_info[1])
print(
    "Unique days:",
    time_info[2]
)

# ============================================================
# SPATIAL COVERAGE
# ============================================================

print("\n" + "=" * 70)
print("SPATIAL COVERAGE")
print("=" * 70)

spatial = con.execute(f"""
SELECT
    MIN(latitude),
    MAX(latitude),
    MIN(longitude),
    MAX(longitude),
    COUNT(DISTINCT latitude),
    COUNT(DISTINCT longitude)
FROM read_parquet('{INPUT}')
""").fetchone()

print(
    "Latitude:",
    spatial[0],
    "to",
    spatial[1]
)

print(
    "Longitude:",
    spatial[2],
    "to",
    spatial[3]
)

print(
    "Latitude grid points:",
    spatial[4]
)

print(
    "Longitude grid points:",
    spatial[5]
)

# ============================================================
# MISSING VALUE ANALYSIS
# ============================================================

print("\n" + "=" * 70)
print("MISSING VALUE ANALYSIS")
print("=" * 70)

missing = con.execute(f"""
SELECT

    COUNT(*) AS total,

    COUNT(*) FILTER (
        WHERE ocean_temperature IS NULL
    ) AS ocean_temperature_missing,

    COUNT(*) FILTER (
        WHERE eastward_current IS NULL
    ) AS current_missing,

    COUNT(*) FILTER (
        WHERE sea_surface_height IS NULL
    ) AS ssh_missing,

    COUNT(*) FILTER (
        WHERE u_wind IS NULL
    ) AS wind_u_missing,

    COUNT(*) FILTER (
        WHERE v_wind IS NULL
    ) AS wind_v_missing,

    COUNT(*) FILTER (
        WHERE wind_speed IS NULL
    ) AS wind_speed_missing,

    COUNT(*) FILTER (
        WHERE total_precipitation IS NULL
    ) AS precipitation_missing,

    COUNT(*) FILTER (
        WHERE sst IS NULL
    ) AS sst_missing,

    COUNT(*) FILTER (
        WHERE sst_anomaly IS NULL
    ) AS sst_anomaly_missing,

    COUNT(*) FILTER (
        WHERE wave_height IS NULL
    ) AS wave_height_missing,

    COUNT(*) FILTER (
        WHERE wave_direction IS NULL
    ) AS wave_direction_missing,

    COUNT(*) FILTER (
        WHERE wave_period IS NULL
    ) AS wave_period_missing,

    COUNT(*) FILTER (
        WHERE pressure IS NULL
    ) AS pressure_missing,

    COUNT(*) FILTER (
        WHERE argo_temperature IS NULL
    ) AS argo_temperature_missing,

    COUNT(*) FILTER (
        WHERE salinity IS NULL
    ) AS salinity_missing,

    COUNT(*) FILTER (
        WHERE argo_observations IS NULL
    ) AS argo_missing

FROM read_parquet('{INPUT}')
""").fetchone()

total = missing[0]

names = [
    "ocean_temperature",
    "current",
    "sea_surface_height",
    "u_wind",
    "v_wind",
    "wind_speed",
    "precipitation",
    "sst",
    "sst_anomaly",
    "wave_height",
    "wave_direction",
    "wave_period",
    "pressure",
    "argo_temperature",
    "salinity",
    "argo_observations"
]

for i, name in enumerate(names, start=1):

    count = missing[i]

    percentage = (
        count / total * 100
        if total > 0
        else 0
    )

    available = total - count

    print(
        f"{name:25} "
        f"Missing: {count:10,} "
        f"({percentage:6.2f}%) "
        f"Available: {available:10,}"
    )

# ============================================================
# DATA AVAILABILITY
# ============================================================

print("\n" + "=" * 70)
print("SOURCE AVAILABILITY")
print("=" * 70)

availability = con.execute(f"""
SELECT

    COUNT(*) AS total,

    COUNT(*) FILTER (
        WHERE sst IS NOT NULL
    ) AS sst_available,

    COUNT(*) FILTER (
        WHERE wave_height IS NOT NULL
    ) AS wave_available,

    COUNT(*) FILTER (
        WHERE u_wind IS NOT NULL
    ) AS climate_available,

    COUNT(*) FILTER (
        WHERE argo_temperature IS NOT NULL
    ) AS argo_available

FROM read_parquet('{INPUT}')
""").fetchone()

print(
    f"Climate: {availability[2 if False else 3]:,}"
)

print(
    f"SST:     {availability[1]:,}"
)

print(
    f"Wave:    {availability[2]:,}"
)

print(
    f"ARGO:    {availability[4]:,}"
)

# ============================================================
# DAILY COVERAGE
# ============================================================

print("\n" + "=" * 70)
print("DAILY COVERAGE")
print("=" * 70)

daily = con.execute(f"""
SELECT
    time,
    COUNT(*) AS grid_cells,

    COUNT(*) FILTER (
        WHERE sst IS NOT NULL
    ) AS sst_cells,

    COUNT(*) FILTER (
        WHERE wave_height IS NOT NULL
    ) AS wave_cells,

    COUNT(*) FILTER (
        WHERE argo_temperature IS NOT NULL
    ) AS argo_cells

FROM read_parquet('{INPUT}')

GROUP BY time

ORDER BY time

LIMIT 20
""").df()

print(daily.to_string(index=False))

# ============================================================
# VALUE RANGES
# ============================================================

print("\n" + "=" * 70)
print("VALUE RANGES")
print("=" * 70)

ranges = con.execute(f"""
SELECT

    MIN(ocean_temperature),
    MAX(ocean_temperature),

    MIN(eastward_current),
    MAX(eastward_current),

    MIN(sst),
    MAX(sst),

    MIN(sst_anomaly),
    MAX(sst_anomaly),

    MIN(wave_height),
    MAX(wave_height),

    MIN(wave_period),
    MAX(wave_period),

    MIN(u_wind),
    MAX(u_wind),

    MIN(v_wind),
    MAX(v_wind),

    MIN(salinity),
    MAX(salinity)

FROM read_parquet('{INPUT}')
""").fetchone()

print(
    "Ocean temperature:",
    ranges[0],
    "to",
    ranges[1]
)

print(
    "Eastward current:",
    ranges[2],
    "to",
    ranges[3]
)

print(
    "SST:",
    ranges[4],
    "to",
    ranges[5]
)

print(
    "SST anomaly:",
    ranges[6],
    "to",
    ranges[7]
)

print(
    "Wave height:",
    ranges[8],
    "to",
    ranges[9]
)

print(
    "Wave period:",
    ranges[10],
    "to",
    ranges[11]
)

print(
    "U wind:",
    ranges[12],
    "to",
    ranges[13]
)

print(
    "V wind:",
    ranges[14],
    "to",
    ranges[15]
)

print(
    "Salinity:",
    ranges[16],
    "to",
    ranges[17]
)

# ============================================================
# DUPLICATES
# ============================================================

print("\n" + "=" * 70)
print("DUPLICATE CHECK")
print("=" * 70)

duplicates = con.execute(f"""
SELECT
    COUNT(*) -
    COUNT(DISTINCT (
        time,
        latitude,
        longitude
    ))
FROM read_parquet('{INPUT}')
""").fetchone()[0]

print(
    "Duplicate grid records:",
    duplicates
)

# ============================================================
# FINAL
# ============================================================

con.close()

print("\n" + "=" * 70)
print("INSPECTION COMPLETE")
print("=" * 70)

print("\n✓ Dataset inspected")
print("✓ Time coverage checked")
print("✓ Spatial coverage checked")
print("✓ Missing values checked")
print("✓ Source availability checked")
print("✓ Daily coverage checked")
print("✓ Value ranges checked")
print("✓ Duplicate records checked")

print("\nDone.")