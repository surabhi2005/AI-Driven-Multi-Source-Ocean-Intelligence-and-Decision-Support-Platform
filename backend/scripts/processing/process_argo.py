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

ARGO_DIR = os.path.join(
    BASE_DIR,
    "datasets",
    "ArgoData"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR,
    "processed"
)

os.makedirs(
    OUTPUT_DIR,
    exist_ok=True
)

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR,
    "argo.parquet"
)

TEMP_DIR = os.path.join(
    OUTPUT_DIR,
    "argo_temp"
)


# ============================================================
# FIND FILES
# ============================================================

files = glob.glob(
    os.path.join(ARGO_DIR, "*.nc")
)

print("=" * 60)
print("MEMORY-EFFICIENT ARGO PROCESSING")
print("=" * 60)

print(f"Found {len(files)} ARGO files")

if not files:
    raise FileNotFoundError(
        "No ARGO NetCDF files found."
    )


# ============================================================
# CLEAN OLD OUTPUT
# ============================================================

if os.path.exists(OUTPUT_FILE):
    os.remove(OUTPUT_FILE)
    print("Removed previous argo.parquet")

if os.path.exists(TEMP_DIR):
    shutil.rmtree(TEMP_DIR)

os.makedirs(
    TEMP_DIR,
    exist_ok=True
)


# ============================================================
# PROCESS FILES
# ============================================================

total_rows = 0
total_duplicates = 0
successful_files = 0

temp_files = []


for file_number, file in enumerate(files, start=1):

    print("\n" + "-" * 60)

    print(
        f"[{file_number}/{len(files)}] "
        f"{os.path.basename(file)}"
    )

    print("-" * 60)

    try:

        # ----------------------------------------------------
        # OPEN NETCDF
        # ----------------------------------------------------

        ds = xr.open_dataset(
            file
        )


        # ----------------------------------------------------
        # SELECT VARIABLES
        # ----------------------------------------------------

        temp = (
            ds["TEMP_ADJUSTED"]
            if "TEMP_ADJUSTED" in ds
            else ds["TEMP"]
        )

        salinity = (
            ds["PSAL_ADJUSTED"]
            if "PSAL_ADJUSTED" in ds
            else ds["PSAL"]
        )

        pressure = (
            ds["PRES_ADJUSTED"]
            if "PRES_ADJUSTED" in ds
            else ds["PRES"]
        )


        # ----------------------------------------------------
        # PLATFORM ID
        # ----------------------------------------------------

        platform_id = ds.attrs.get(
            "platform_code",
            ds.attrs.get(
                "wmo_platform_code",
                "unknown"
            )
        )

        platform_id = str(
            platform_id
        )


        # ----------------------------------------------------
        # CREATE REQUIRED DATASET ONLY
        # ----------------------------------------------------

        data = xr.Dataset(
            {
                "time": ds["TIME"],
                "latitude": ds["LATITUDE"],
                "longitude": ds["LONGITUDE"],
                "pressure": pressure,
                "temperature": temp,
                "salinity": salinity
            }
        )


        # ----------------------------------------------------
        # CONVERT TO DATAFRAME
        # ----------------------------------------------------

        df = (
            data
            .to_dataframe(
                dim_order=[
                    "TIME",
                    "DEPTH"
                ]
            )
            .reset_index()
        )


        # ----------------------------------------------------
        # KEEP ONLY REQUIRED COLUMNS
        # ----------------------------------------------------

        df = df[
            [
                "time",
                "latitude",
                "longitude",
                "pressure",
                "temperature",
                "salinity"
            ]
        ]


        # ----------------------------------------------------
        # PLATFORM
        # ----------------------------------------------------

        df["platform_id"] = platform_id


        # ----------------------------------------------------
        # REMOVE INVALID COORDINATES
        # ----------------------------------------------------

        df = df[
            df["latitude"].between(
                -90,
                90
            )
            &
            df["longitude"].between(
                -180,
                180
            )
        ]


        # ----------------------------------------------------
        # VALIDATE PRESSURE
        # ----------------------------------------------------

        df.loc[
            (df["pressure"] < 0),
            "pressure"
        ] = np.nan


        # ----------------------------------------------------
        # VALIDATE TEMPERATURE
        # ----------------------------------------------------

        df.loc[
            (df["temperature"] < -5)
            |
            (df["temperature"] > 50),
            "temperature"
        ] = np.nan


        # ----------------------------------------------------
        # VALIDATE SALINITY
        # ----------------------------------------------------

        df.loc[
            (df["salinity"] < 0)
            |
            (df["salinity"] > 50),
            "salinity"
        ] = np.nan


        # ----------------------------------------------------
        # REMOVE EMPTY MEASUREMENTS
        # ----------------------------------------------------

        df.dropna(
            subset=[
                "pressure",
                "temperature",
                "salinity"
            ],
            how="all",
            inplace=True
        )


        # ----------------------------------------------------
        # REMOVE DUPLICATES
        # ----------------------------------------------------

        rows_before = len(df)

        df.drop_duplicates(
            subset=[
                "time",
                "latitude",
                "longitude",
                "pressure",
                "platform_id"
            ],
            keep="first",
            inplace=True
        )

        duplicates_removed = (
            rows_before - len(df)
        )

        total_duplicates += (
            duplicates_removed
        )


        # ----------------------------------------------------
        # MEMORY OPTIMIZATION
        # ----------------------------------------------------

        df["latitude"] = (
            df["latitude"]
            .astype("float32")
        )

        df["longitude"] = (
            df["longitude"]
            .astype("float32")
        )

        df["pressure"] = (
            df["pressure"]
            .astype("float32")
        )

        df["temperature"] = (
            df["temperature"]
            .astype("float32")
        )

        df["salinity"] = (
            df["salinity"]
            .astype("float32")
        )


        # ----------------------------------------------------
        # SAVE TEMPORARY PARQUET
        # ----------------------------------------------------

        temp_file = os.path.join(
            TEMP_DIR,
            f"part_{file_number:05d}.parquet"
        )

        df.to_parquet(
            temp_file,
            engine="pyarrow",
            compression="zstd",
            index=False
        )

        temp_files.append(
            temp_file
        )


        # ----------------------------------------------------
        # STATISTICS
        # ----------------------------------------------------

        total_rows += len(df)

        successful_files += 1

        print(
            f"Rows: {len(df):,}"
        )

        print(
            f"Duplicates removed: "
            f"{duplicates_removed:,}"
        )

        print(
            f"Saved temporary part: "
            f"{os.path.basename(temp_file)}"
        )


        # ----------------------------------------------------
        # FREE MEMORY
        # ----------------------------------------------------

        del df
        del data
        del temp
        del salinity
        del pressure

        ds.close()

        del ds

        gc.collect()


    except Exception as e:

        print(
            f"ERROR: {e}"
        )


# ============================================================
# COMBINE TEMPORARY PARQUET FILES
# ============================================================

print("\n" + "=" * 60)
print("CREATING FINAL ARGO DATASET")
print("=" * 60)

if not temp_files:

    raise RuntimeError(
        "No ARGO files were processed successfully."
    )


writer = None

final_rows = 0

try:

    for temp_file in temp_files:

        table = (
            pq.read_table(
                temp_file
            )
        )

        if writer is None:

            writer = pq.ParquetWriter(
                OUTPUT_FILE,
                table.schema,
                compression="zstd"
            )

        writer.write_table(
            table
        )

        final_rows += table.num_rows

        del table

        gc.collect()

finally:

    if writer is not None:
        writer.close()


# ============================================================
# REMOVE TEMPORARY FILES
# ============================================================

shutil.rmtree(
    TEMP_DIR
)


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("ARGO PROCESSING COMPLETE")
print("=" * 60)

print(
    f"Files found: {len(files)}"
)

print(
    f"Files processed: {successful_files}"
)

print(
    f"Rows written: {final_rows:,}"
)

print(
    f"Duplicates removed within files: "
    f"{total_duplicates:,}"
)

print(
    f"Output: {OUTPUT_FILE}"
)

print(
    f"File size: "
    f"{os.path.getsize(OUTPUT_FILE) / (1024 ** 2):.2f} MB"
)

print("=" * 60)