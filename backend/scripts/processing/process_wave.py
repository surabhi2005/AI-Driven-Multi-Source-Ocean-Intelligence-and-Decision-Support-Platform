import os
import glob
import gc
import shutil

import xarray as xr
import pandas as pd
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq


# ============================================================
# PATHS
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "..", "..")
)

BASE_DIR = PROJECT_ROOT

WAVE_DIR = os.path.join(
    BASE_DIR,
    "datasets",
    "Waves"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR,
    "processed"
)

PARTS_DIR = os.path.join(
    OUTPUT_DIR,
    "wave_parts"
)

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR,
    "wave.parquet"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ============================================================
# FIND WAVE FILES
# ============================================================

files = glob.glob(
    os.path.join(WAVE_DIR, "*.nc")
)

print("=" * 60)
print("MEMORY-EFFICIENT WAVE PROCESSING")
print("=" * 60)

print(f"Found {len(files)} wave files")

if not files:
    raise FileNotFoundError(
        f"No NetCDF files found in:\n{WAVE_DIR}"
    )


# ============================================================
# CLEAN PREVIOUS OUTPUT
# ============================================================

if os.path.exists(PARTS_DIR):
    shutil.rmtree(PARTS_DIR)

os.makedirs(PARTS_DIR, exist_ok=True)

if os.path.exists(OUTPUT_FILE):
    os.remove(OUTPUT_FILE)

print(f"Output directory: {PARTS_DIR}")


# ============================================================
# PROCESS FILES
# ============================================================

total_rows = 0
total_duplicates = 0
part_number = 0


for file_number, file in enumerate(files, start=1):

    print("\n" + "=" * 60)
    print(
        f"[{file_number}/{len(files)}] "
        f"{os.path.basename(file)}"
    )
    print("=" * 60)

    ds = None

    try:

        # ----------------------------------------------------
        # OPEN NETCDF
        # ----------------------------------------------------

        ds = xr.open_dataset(
            file
        )

        # ----------------------------------------------------
        # CHECK VARIABLES
        # ----------------------------------------------------

        required_variables = [
            "VHM0",
            "VMDR",
            "VTM02"
        ]

        missing = [
            v for v in required_variables
            if v not in ds
        ]

        if missing:
            raise ValueError(
                f"Missing variables: {missing}"
            )

        # ----------------------------------------------------
        # GET DIMENSIONS
        # ----------------------------------------------------

        times = ds["time"].values
        latitudes = ds["latitude"].values
        longitudes = ds["longitude"].values

        print(f"Time points: {len(times):,}")
        print(f"Latitude points: {len(latitudes):,}")
        print(f"Longitude points: {len(longitudes):,}")

        # ----------------------------------------------------
        # PROCESS ONE TIME STEP AT A TIME
        # ----------------------------------------------------

        for time_index in range(len(times)):

            try:

                # ------------------------------------------------
                # SELECT ONE TIME SLICE
                # ------------------------------------------------

                timestamp = pd.Timestamp(
                    times[time_index]
                )

                print(
                    f"\rProcessing "
                    f"{time_index + 1:,}/{len(times):,} "
                    f"{timestamp.date()}",
                    end=""
                )

                wave_slice = ds.isel(
                    time=time_index
                )

                # ------------------------------------------------
                # CONVERT ONLY ONE TIME SLICE
                # ------------------------------------------------

                df = wave_slice[
                    [
                        "VHM0",
                        "VMDR",
                        "VTM02"
                    ]
                ].to_dataframe(
                    dim_order=[
                        "latitude",
                        "longitude"
                    ]
                ).reset_index()

                # ------------------------------------------------
                # RENAME VARIABLES
                # ------------------------------------------------

                df.rename(
                    columns={
                        "VHM0": "wave_height",
                        "VMDR": "wave_direction",
                        "VTM02": "wave_period"
                    },
                    inplace=True
                )

                # ------------------------------------------------
                # ADD TIME
                # ------------------------------------------------

                df["time"] = timestamp

                # ------------------------------------------------
                # SELECT FINAL COLUMN ORDER
                # ------------------------------------------------

                df = df[
                    [
                        "time",
                        "latitude",
                        "longitude",
                        "wave_height",
                        "wave_direction",
                        "wave_period"
                    ]
                ]

                # ------------------------------------------------
                # CONVERT TO FLOAT32
                # ------------------------------------------------

                df["latitude"] = (
                    df["latitude"]
                    .astype("float32")
                )

                df["longitude"] = (
                    df["longitude"]
                    .astype("float32")
                )

                df["wave_height"] = (
                    df["wave_height"]
                    .astype("float32")
                )

                df["wave_direction"] = (
                    df["wave_direction"]
                    .astype("float32")
                )

                df["wave_period"] = (
                    df["wave_period"]
                    .astype("float32")
                )

                # ------------------------------------------------
                # REMOVE INVALID COORDINATES
                # ------------------------------------------------

                df = df[
                    df["latitude"].between(-90, 90)
                    &
                    df["longitude"].between(-180, 180)
                ]

                # ------------------------------------------------
                # VALIDATE WAVE HEIGHT
                # ------------------------------------------------

                # Wave height cannot be negative.

                df.loc[
                    df["wave_height"] < 0,
                    "wave_height"
                ] = np.nan

                # ------------------------------------------------
                # VALIDATE WAVE PERIOD
                # ------------------------------------------------

                df.loc[
                    df["wave_period"] < 0,
                    "wave_period"
                ] = np.nan

                # ------------------------------------------------
                # VALIDATE WAVE DIRECTION
                # ------------------------------------------------

                df.loc[
                    (df["wave_direction"] < 0)
                    |
                    (df["wave_direction"] > 360),
                    "wave_direction"
                ] = np.nan

                # ------------------------------------------------
                # REMOVE COMPLETELY EMPTY MEASUREMENTS
                # ------------------------------------------------

                df.dropna(
                    subset=[
                        "wave_height",
                        "wave_direction",
                        "wave_period"
                    ],
                    how="all",
                    inplace=True
                )

                # ------------------------------------------------
                # REMOVE DUPLICATES
                # ------------------------------------------------

                before = len(df)

                df.drop_duplicates(
                    subset=[
                        "time",
                        "latitude",
                        "longitude"
                    ],
                    keep="first",
                    inplace=True
                )

                duplicates = (
                    before - len(df)
                )

                total_duplicates += duplicates

                # ------------------------------------------------
                # WRITE PARQUET PART
                # ------------------------------------------------

                if len(df) > 0:

                    part_number += 1

                    part_file = os.path.join(
                        PARTS_DIR,
                        f"part_{part_number:05d}.parquet"
                    )

                    table = pa.Table.from_pandas(
                        df,
                        preserve_index=False
                    )

                    pq.write_table(
                        table,
                        part_file,
                        compression="snappy"
                    )

                    total_rows += len(df)

                # ------------------------------------------------
                # FREE MEMORY
                # ------------------------------------------------

                del df
                del wave_slice

                gc.collect()

            except Exception as e:

                print(
                    f"\nERROR at time index "
                    f"{time_index}: {e}"
                )

        print()

    except Exception as e:

        print(
            f"\nERROR processing "
            f"{os.path.basename(file)}:"
        )

        print(e)

    finally:

        if ds is not None:
            ds.close()

        gc.collect()


# ============================================================
# COMBINE PARQUET PARTS
# ============================================================

print("\n" + "=" * 60)
print("COMBINING PARQUET PARTS")
print("=" * 60)

parts = sorted(
    glob.glob(
        os.path.join(
            PARTS_DIR,
            "*.parquet"
        )
    )
)

print(
    f"Parquet parts created: {len(parts):,}"
)


if not parts:

    raise RuntimeError(
        "No wave data was successfully processed."
    )


# ============================================================
# CREATE FINAL PARQUET
# ============================================================

writer = None

try:

    for index, part in enumerate(parts, start=1):

        table = pq.read_table(part)

        if writer is None:

            writer = pq.ParquetWriter(
                OUTPUT_FILE,
                table.schema,
                compression="snappy"
            )

        writer.write_table(table)

        del table

        gc.collect()

        if index % 50 == 0:

            print(
                f"Combined "
                f"{index:,}/{len(parts):,} parts"
            )

finally:

    if writer is not None:
        writer.close()


# ============================================================
# REMOVE TEMPORARY PARTS
# ============================================================

print("\nRemoving temporary wave files...")

shutil.rmtree(
    PARTS_DIR
)


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("WAVE PROCESSING COMPLETE")
print("=" * 60)

print(
    f"Output: {OUTPUT_FILE}"
)

print(
    f"Rows: {total_rows:,}"
)

print(
    f"Duplicates removed: "
    f"{total_duplicates:,}"
)

print(
    "Variables:"
)

print(
    "  time"
)

print(
    "  latitude"
)

print(
    "  longitude"
)

print(
    "  wave_height"
)

print(
    "  wave_direction"
)

print(
    "  wave_period"
)

print("\n" + "=" * 60)
print("MEMORY OPTIMIZATION")
print("=" * 60)

print(
    "✓ One time step processed at a time"
)

print(
    "✓ No full Dataset → DataFrame conversion"
)

print(
    "✓ float32 measurements"
)

print(
    "✓ Duplicate removal per time slice"
)

print(
    "✓ Temporary Parquet parts"
)

print(
    "✓ Snappy compression"
)

print(
    "✓ Temporary parts deleted after merging"
)