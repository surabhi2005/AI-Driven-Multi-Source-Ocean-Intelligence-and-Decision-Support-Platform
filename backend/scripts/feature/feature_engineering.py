import os
import duckdb


# ============================================================
# PROJECT PATHS
# ============================================================

# feature_engineering.py
# location:
# project/backend/scripts/feature/feature_engineering.py

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Move:
# feature -> scripts -> backend -> project root
PROJECT_ROOT = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "..", "..")
)

PROCESSED_DIR = os.path.join(
    PROJECT_ROOT,
    "processed"
)

INPUT_FILE = os.path.join(
    PROCESSED_DIR,
    "ocean_fusion_duckdb.parquet"
)

OUTPUT_FILE = os.path.join(
    PROCESSED_DIR,
    "ocean_features.parquet"
)


# ============================================================
# CONFIGURATION
# ============================================================

MEMORY_LIMIT = "2GB"
THREADS = 4


# ============================================================
# START
# ============================================================

print("=" * 70)
print("OCEAN DIGITAL TWIN - FEATURE ENGINEERING")
print("=" * 70)

print("\nProject root:")
print(PROJECT_ROOT)

print("\nProcessed directory:")
print(PROCESSED_DIR)

print("\nInput:")
print(INPUT_FILE)

print("\nOutput:")
print(OUTPUT_FILE)


# ============================================================
# CHECK PROCESSED DIRECTORY
# ============================================================

if not os.path.exists(PROCESSED_DIR):

    print("\nERROR: Processed directory does not exist.")

    print("\nExpected:")
    print(PROCESSED_DIR)

    print("\nProject folders:")

    if os.path.exists(PROJECT_ROOT):

        for item in os.listdir(PROJECT_ROOT):
            print("  ", item)

    raise FileNotFoundError(PROCESSED_DIR)


# ============================================================
# CHECK INPUT DATASET
# ============================================================

if not os.path.isfile(INPUT_FILE):

    print("\nERROR: Fusion dataset was not found.")

    print("\nExpected:")
    print(INPUT_FILE)

    print("\nFiles available in processed folder:")

    for file in os.listdir(PROCESSED_DIR):
        print("  ", file)

    raise FileNotFoundError(INPUT_FILE)


print("\n✓ Fusion dataset found")


# ============================================================
# DUCKDB
# ============================================================

con = duckdb.connect()

con.execute(
    f"SET memory_limit='{MEMORY_LIMIT}'"
)

con.execute(
    f"SET threads={THREADS}"
)

print("\nDuckDB configuration")
print("Memory:", MEMORY_LIMIT)
print("Threads:", THREADS)


# ============================================================
# INPUT INFORMATION
# ============================================================

print("\nChecking input dataset...")

input_rows = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{INPUT_FILE}')
    """
).fetchone()[0]

print("Rows:", f"{input_rows:,}")


columns = con.execute(
    f"""
    DESCRIBE
    SELECT *
    FROM read_parquet('{INPUT_FILE}')
    """
).fetchall()

column_names = [row[0] for row in columns]

print("Columns:", len(column_names))


# ============================================================
# REQUIRED INPUT COLUMNS
# ============================================================

required_columns = [
    "time",
    "latitude",
    "longitude",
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
    "argo_observations"
]


missing = [
    column
    for column in required_columns
    if column not in column_names
]


if missing:

    print("\nERROR: Required columns are missing:")

    for column in missing:
        print("  ", column)

    con.close()

    raise ValueError(
        "Input dataset does not contain required columns."
    )


print("✓ Required columns verified")


# ============================================================
# FEATURE ENGINEERING
# ============================================================

print("\nCreating engineered features...")
print("Please wait...")


query = f"""
COPY
(
    SELECT

        time,
        latitude,
        longitude,

        ocean_temperature,
        eastward_current,
        sea_surface_height,

        u_wind,
        v_wind,
        wind_speed,
        total_precipitation,

        sst,
        sst_anomaly,

        wave_height,
        wave_direction,
        wave_period,

        pressure,
        argo_temperature,
        salinity,
        argo_observations,


        --------------------------------------------------------
        -- TIME FEATURES
        --------------------------------------------------------

        EXTRACT(YEAR FROM time) AS year,

        EXTRACT(MONTH FROM time) AS month,

        EXTRACT(DAY FROM time) AS day,

        EXTRACT(DOY FROM time) AS day_of_year,


        SIN(
            2.0 * PI()
            * EXTRACT(DOY FROM time)
            / 365.25
        ) AS day_of_year_sin,


        COS(
            2.0 * PI()
            * EXTRACT(DOY FROM time)
            / 365.25
        ) AS day_of_year_cos,


        SIN(
            2.0 * PI()
            * EXTRACT(MONTH FROM time)
            / 12.0
        ) AS month_sin,


        COS(
            2.0 * PI()
            * EXTRACT(MONTH FROM time)
            / 12.0
        ) AS month_cos,


        --------------------------------------------------------
        -- SPATIAL FEATURES
        --------------------------------------------------------

        ABS(latitude) AS absolute_latitude,


        CASE
            WHEN latitude >= 0 THEN 1
            ELSE 0
        END AS northern_hemisphere,


        CASE
            WHEN longitude >= 70 THEN 1
            ELSE 0
        END AS eastern_region,


        --------------------------------------------------------
        -- WIND FEATURES
        --------------------------------------------------------

        CASE
            WHEN u_wind IS NOT NULL
             AND v_wind IS NOT NULL

            THEN SQRT(
                POWER(u_wind, 2)
                +
                POWER(v_wind, 2)
            )

            ELSE NULL
        END AS calculated_wind_speed,


        CASE
            WHEN u_wind IS NOT NULL
             AND v_wind IS NOT NULL

            THEN
                (
                    DEGREES(
                        ATAN2(
                            v_wind,
                            u_wind
                        )
                    )
                    + 360.0
                ) % 360.0

            ELSE NULL
        END AS wind_direction,


        CASE

            WHEN u_wind IS NULL
              OR v_wind IS NULL
                THEN NULL

            WHEN SQRT(
                POWER(u_wind, 2)
                +
                POWER(v_wind, 2)
            ) >= 10
                THEN 3

            WHEN SQRT(
                POWER(u_wind, 2)
                +
                POWER(v_wind, 2)
            ) >= 5
                THEN 2

            ELSE 1

        END AS wind_intensity_class,


        --------------------------------------------------------
        -- CURRENT FEATURES
        --------------------------------------------------------

        CASE
            WHEN eastward_current IS NOT NULL
                THEN ABS(eastward_current)
            ELSE NULL
        END AS current_speed,


        CASE

            WHEN eastward_current IS NULL
                THEN NULL

            WHEN ABS(eastward_current) >= 1.0
                THEN 2

            WHEN ABS(eastward_current) >= 0.5
                THEN 1

            ELSE 0

        END AS current_intensity_class,


        CASE

            WHEN eastward_current IS NULL
                THEN NULL

            WHEN ABS(eastward_current) >= 1.0
                THEN 1

            ELSE 0

        END AS strong_current_indicator,


        --------------------------------------------------------
        -- SEA SURFACE HEIGHT
        --------------------------------------------------------

        CASE

            WHEN sea_surface_height IS NOT NULL
                THEN ABS(sea_surface_height)

            ELSE NULL

        END AS sea_surface_height_abs,


        --------------------------------------------------------
        -- TEMPERATURE RELATIONSHIP
        --------------------------------------------------------

        CASE

            WHEN sst IS NOT NULL
             AND ocean_temperature IS NOT NULL

            THEN sst - ocean_temperature

            ELSE NULL

        END AS sst_ocean_temperature_difference,


        CASE

            WHEN sst IS NOT NULL
             AND ocean_temperature IS NOT NULL

            THEN ABS(
                sst - ocean_temperature
            )

            ELSE NULL

        END AS temperature_difference_abs,


        --------------------------------------------------------
        -- SST ANOMALY FEATURES
        --------------------------------------------------------

        CASE

            WHEN sst_anomaly IS NOT NULL
                THEN ABS(sst_anomaly)

            ELSE NULL

        END AS sst_anomaly_abs,


        CASE

            WHEN sst_anomaly IS NULL
                THEN NULL

            WHEN sst_anomaly >= 1.0
                THEN 1

            ELSE 0

        END AS warm_sst_anomaly_flag,


        CASE

            WHEN sst_anomaly IS NULL
                THEN NULL

            WHEN sst_anomaly <= -1.0
                THEN 1

            ELSE 0

        END AS cold_sst_anomaly_flag,


        CASE

            WHEN sst_anomaly IS NULL
                THEN NULL

            WHEN ABS(sst_anomaly) >= 2.0
                THEN 1

            ELSE 0

        END AS extreme_sst_anomaly_flag,


        --------------------------------------------------------
        -- MHW CANDIDATE
        --
        -- This is NOT final MHW detection.
        --------------------------------------------------------

        CASE

            WHEN sst_anomaly IS NULL
                THEN NULL

            WHEN sst_anomaly >= 1.0
                THEN 1

            ELSE 0

        END AS marine_heatwave_candidate,


        --------------------------------------------------------
        -- WAVE FEATURES
        --------------------------------------------------------

        CASE

            WHEN wave_height IS NULL
                THEN NULL

            WHEN wave_height >= 2.0
                THEN 3

            WHEN wave_height >= 1.0
                THEN 2

            ELSE 1

        END AS wave_height_class,


        CASE

            WHEN wave_height IS NULL
                THEN NULL

            WHEN wave_height >= 2.0
                THEN 1

            ELSE 0

        END AS high_wave_indicator,


        CASE

            WHEN wave_period IS NULL
                THEN NULL

            WHEN wave_period >= 8.0
                THEN 1

            ELSE 0

        END AS long_wave_period_indicator,


        CASE

            WHEN wave_height IS NOT NULL
             AND wave_period IS NOT NULL

            THEN POWER(wave_height, 2)
                 * wave_period

            ELSE NULL

        END AS wave_energy_proxy,


        --------------------------------------------------------
        -- PRECIPITATION
        --------------------------------------------------------

        COALESCE(
            total_precipitation,
            0
        ) AS precipitation_filled,


        CASE

            WHEN total_precipitation IS NULL
                THEN NULL

            WHEN total_precipitation >= 0.001
                THEN 1

            ELSE 0

        END AS heavy_precipitation_indicator,


        --------------------------------------------------------
        -- SALINITY
        --------------------------------------------------------

        CASE

            WHEN salinity IS NOT NULL

            THEN ABS(
                salinity - 35.0
            )

            ELSE NULL

        END AS salinity_deviation,


        CASE

            WHEN salinity IS NULL
                THEN NULL

            WHEN salinity < 34.5
                THEN 1

            WHEN salinity > 36.0
                THEN 1

            ELSE 0

        END AS abnormal_salinity_indicator,


        --------------------------------------------------------
        -- ARGO
        --------------------------------------------------------

        COALESCE(
            argo_observations,
            0
        ) AS argo_observations_filled,


        CASE

            WHEN argo_observations IS NOT NULL
             AND argo_observations > 0

            THEN 1

            ELSE 0

        END AS argo_available,


        --------------------------------------------------------
        -- SOURCE AVAILABILITY
        --------------------------------------------------------

        CASE

            WHEN u_wind IS NOT NULL
             AND v_wind IS NOT NULL

            THEN 1

            ELSE 0

        END AS climate_available,


        CASE

            WHEN sst IS NOT NULL
                THEN 1

            ELSE 0

        END AS sst_available,


        CASE

            WHEN wave_height IS NOT NULL
                THEN 1

            ELSE 0

        END AS wave_available,


        CASE

            WHEN pressure IS NOT NULL
              OR argo_temperature IS NOT NULL
              OR salinity IS NOT NULL

            THEN 1

            ELSE 0

        END AS argo_available_flag,


        --------------------------------------------------------
        -- SOURCE COUNT
        --------------------------------------------------------

        (
            CASE
                WHEN u_wind IS NOT NULL
                 AND v_wind IS NOT NULL
                    THEN 1
                ELSE 0
            END

            +

            CASE
                WHEN sst IS NOT NULL
                    THEN 1
                ELSE 0
            END

            +

            CASE
                WHEN wave_height IS NOT NULL
                    THEN 1
                ELSE 0
            END

            +

            CASE
                WHEN pressure IS NOT NULL
                  OR argo_temperature IS NOT NULL
                  OR salinity IS NOT NULL
                    THEN 1
                ELSE 0
            END
        ) AS available_source_count,


        --------------------------------------------------------
        -- COMPLETENESS
        --------------------------------------------------------

        (
            (
                CASE
                    WHEN u_wind IS NOT NULL
                     AND v_wind IS NOT NULL
                        THEN 1
                    ELSE 0
                END

                +

                CASE
                    WHEN sst IS NOT NULL
                        THEN 1
                    ELSE 0
                END

                +

                CASE
                    WHEN wave_height IS NOT NULL
                        THEN 1
                    ELSE 0
                END

                +

                CASE
                    WHEN pressure IS NOT NULL
                      OR argo_temperature IS NOT NULL
                      OR salinity IS NOT NULL
                        THEN 1
                    ELSE 0
                END
            )
            / 4.0
        ) AS data_completeness_score,


        --------------------------------------------------------
        -- DATA QUALITY
        --------------------------------------------------------

        CASE

            WHEN
                (
                    (
                        CASE
                            WHEN u_wind IS NOT NULL
                             AND v_wind IS NOT NULL
                                THEN 1
                            ELSE 0
                        END

                        +

                        CASE
                            WHEN sst IS NOT NULL
                                THEN 1
                            ELSE 0
                        END

                        +

                        CASE
                            WHEN wave_height IS NOT NULL
                                THEN 1
                            ELSE 0
                        END

                        +

                        CASE
                            WHEN pressure IS NOT NULL
                              OR argo_temperature IS NOT NULL
                              OR salinity IS NOT NULL
                                THEN 1
                            ELSE 0
                        END
                    )
                    / 4.0
                ) >= 0.75

            THEN 'GOOD'


            WHEN
                (
                    (
                        CASE
                            WHEN u_wind IS NOT NULL
                             AND v_wind IS NOT NULL
                                THEN 1
                            ELSE 0
                        END

                        +

                        CASE
                            WHEN sst IS NOT NULL
                                THEN 1
                            ELSE 0
                        END

                        +

                        CASE
                            WHEN wave_height IS NOT NULL
                                THEN 1
                            ELSE 0
                        END

                        +

                        CASE
                            WHEN pressure IS NOT NULL
                              OR argo_temperature IS NOT NULL
                              OR salinity IS NOT NULL
                                THEN 1
                            ELSE 0
                        END
                    )
                    / 4.0
                ) >= 0.50

            THEN 'MODERATE'

            ELSE 'LOW'

        END AS data_quality_level


    FROM read_parquet('{INPUT_FILE}')
)
TO '{OUTPUT_FILE}'
(
    FORMAT PARQUET,
    COMPRESSION ZSTD
)
"""


try:

    con.execute(query)

except Exception as e:

    print("\nERROR during feature engineering:")
    print(e)

    con.close()

    raise


print("\n✓ Feature engineering completed")


# ============================================================
# VALIDATION
# ============================================================

output_rows = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{OUTPUT_FILE}')
    """
).fetchone()[0]


output_columns = con.execute(
    f"""
    DESCRIBE
    SELECT *
    FROM read_parquet('{OUTPUT_FILE}')
    """
).fetchall()


output_column_names = [
    row[0]
    for row in output_columns
]


print("\n" + "=" * 70)
print("VALIDATION")
print("=" * 70)

print(
    "\nInput rows :",
    f"{input_rows:,}"
)

print(
    "Output rows:",
    f"{output_rows:,}"
)


if input_rows == output_rows:
    print("✓ Row count preserved")
else:
    print("✗ Row count changed")


print(
    "\nOutput columns:",
    len(output_column_names)
)


# ============================================================
# FEATURE COUNT
# ============================================================

engineered_features = [
    column
    for column in output_column_names
    if column not in required_columns
]


print(
    "\nOriginal features:",
    len(required_columns)
)

print(
    "Engineered features:",
    len(engineered_features)
)


# ============================================================
# FEATURE LIST
# ============================================================

print("\nEngineered features:")

for feature in engineered_features:
    print("  ✓", feature)


# ============================================================
# RISK SEPARATION CHECK
# ============================================================

print("\n" + "=" * 70)
print("PIPELINE SEPARATION CHECK")
print("=" * 70)


if "ocean_risk_score" not in output_column_names:

    print(
        "✓ ocean_risk_score not present"
    )

else:

    print(
        "✗ ocean_risk_score found"
    )


if "ocean_risk_level" not in output_column_names:

    print(
        "✓ ocean_risk_level not present"
    )

else:

    print(
        "✗ ocean_risk_level found"
    )


# ============================================================
# SOURCE AVAILABILITY
# ============================================================

availability = con.execute(
    f"""
    SELECT

        AVG(climate_available),

        AVG(sst_available),

        AVG(wave_available),

        AVG(argo_available_flag),

        AVG(data_completeness_score)

    FROM read_parquet('{OUTPUT_FILE}')
    """
).fetchone()


print("\n" + "=" * 70)
print("SOURCE AVAILABILITY")
print("=" * 70)

print(
    f"\nClimate: "
    f"{availability[0] * 100:.2f}%"
)

print(
    f"SST:     "
    f"{availability[1] * 100:.2f}%"
)

print(
    f"Wave:    "
    f"{availability[2] * 100:.2f}%"
)

print(
    f"ARGO:    "
    f"{availability[3] * 100:.2f}%"
)

print(
    f"Average completeness: "
    f"{availability[4] * 100:.2f}%"
)


# ============================================================
# DATA QUALITY
# ============================================================

quality = con.execute(
    f"""
    SELECT
        data_quality_level,
        COUNT(*)
    FROM read_parquet('{OUTPUT_FILE}')
    GROUP BY data_quality_level
    ORDER BY data_quality_level
    """
).fetchall()


print("\nData quality:")

for level, count in quality:

    print(
        f"  {level}: {count:,}"
    )


# ============================================================
# FINAL
# ============================================================

con.close()


print("\n" + "=" * 70)
print("FEATURE ENGINEERING COMPLETE")
print("=" * 70)

print("\nOutput:")
print(OUTPUT_FILE)

print("\nRows:")
print(f"{output_rows:,}")

print("\nNext stage:")
print("Anomaly Detection")

print("\nRecommended pipeline:")

print(
    "Fusion"
    " → Feature Engineering"
    " → Isolation Forest"
    " → DBSCAN"
    " → Anomaly Validation"
    " → Prediction"
    " → Risk Engine"
    " → Digital Twin"
)

print("\nDone.")