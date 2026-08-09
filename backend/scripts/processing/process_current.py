import os
import glob
import gc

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

CURRENT_DIR = os.path.join(
    BASE_DIR,
    "datasets",
    "Current"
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
    "current.parquet"
)

PARTS_DIR = os.path.join(
    OUTPUT_DIR,
    "current_parts"
)


# ============================================================
# FIND CURRENT FILES
# ============================================================

files = glob.glob(
    os.path.join(
        CURRENT_DIR,
        "*.nc"
    )
)

print("=" * 60)
print("MEMORY-EFFICIENT CURRENT PROCESSING")
print("=" * 60)

print(f"Found {len(files)} current files")

if not files:
    raise FileNotFoundError(
        f"No NetCDF files found in: {CURRENT_DIR}"
    )


# ============================================================
# CLEAN PREVIOUS OUTPUT
# ============================================================

if os.path.exists(OUTPUT_FILE):
    os.remove(OUTPUT_FILE)

    print(
        f"Removed previous: {OUTPUT_FILE}"
    )


if os.path.exists(PARTS_DIR):

    old_parts = glob.glob(
        os.path.join(
            PARTS_DIR,
            "*.parquet"
        )
    )

    for part in old_parts:

        try:
            os.remove(part)

        except Exception:
            pass

else:

    os.makedirs(
        PARTS_DIR,
        exist_ok=True
    )


# ============================================================
# STATISTICS
# ============================================================

total_rows = 0
total_duplicates = 0
part_number = 0


# ============================================================
# PROCESS FILES
# ============================================================

for file_number, file in enumerate(
    files,
    start=1
):

    print("\n" + "=" * 60)

    print(
        f"[{file_number}/{len(files)}] "
        f"Processing: {os.path.basename(file)}"
    )

    print("=" * 60)

    ds = None

    try:

        # ----------------------------------------------------
        # OPEN DATASET
        # ----------------------------------------------------

        ds = xr.open_dataset(
            file
        )

        # ----------------------------------------------------
        # CHECK REQUIRED VARIABLES
        # ----------------------------------------------------

        required_variables = [
            "thetao",
            "uo",
            "zos"
        ]

        missing = [
            variable
            for variable in required_variables
            if variable not in ds
        ]

        if missing:

            raise ValueError(
                f"Missing variables: {missing}"
            )

        # ----------------------------------------------------
        # DIMENSIONS
        # ----------------------------------------------------

        time_count = ds.sizes["time"]

        lat_count = ds.sizes["latitude"]

        lon_count = ds.sizes["longitude"]

        print(
            f"Time points: {time_count}"
        )

        print(
            f"Latitude points: {lat_count}"
        )

        print(
            f"Longitude points: {lon_count}"
        )

        # ----------------------------------------------------
        # PROCESS ONE TIME STEP AT A TIME
        # ----------------------------------------------------

        for time_index in range(
            time_count
        ):

            # ------------------------------------------------
            # SELECT ONE TIME STEP
            # ------------------------------------------------

            current_time = ds["time"].isel(
                time=time_index
            ).values

            date_string = pd.Timestamp(
                current_time
            ).strftime(
                "%Y-%m-%d"
            )

            print(
                f"\rProcessing "
                f"{time_index + 1:,}/"
                f"{time_count:,} "
                f"{date_string}",
                end=""
            )

            # ------------------------------------------------
            # EXTRACT ONLY ONE TIME SLICE
            # ------------------------------------------------

            thetao = ds["thetao"].isel(
                time=time_index,
                depth=0
            ).values

            uo = ds["uo"].isel(
                time=time_index,
                depth=0
            ).values

            zos = ds["zos"].isel(
                time=time_index
            ).values

            latitude = ds[
                "latitude"
            ].values

            longitude = ds[
                "longitude"
            ].values

            # ------------------------------------------------
            # CREATE GRID
            # ------------------------------------------------

            lat_grid, lon_grid = np.meshgrid(
                latitude,
                longitude,
                indexing="ij"
            )

            # ------------------------------------------------
            # FLATTEN ARRAYS
            # ------------------------------------------------

            thetao_flat = np.asarray(
                thetao,
                dtype=np.float32
            ).reshape(-1)

            uo_flat = np.asarray(
                uo,
                dtype=np.float32
            ).reshape(-1)

            zos_flat = np.asarray(
                zos,
                dtype=np.float32
            ).reshape(-1)

            lat_flat = np.asarray(
                lat_grid,
                dtype=np.float32
            ).reshape(-1)

            lon_flat = np.asarray(
                lon_grid,
                dtype=np.float32
            ).reshape(-1)

            # ------------------------------------------------
            # CREATE DATAFRAME
            # ------------------------------------------------

            df = pd.DataFrame(
                {
                    "time": pd.Timestamp(
                        current_time
                    ),

                    "latitude": lat_flat,

                    "longitude": lon_flat,

                    "ocean_temperature": thetao_flat,

                    "eastward_current": uo_flat,

                    "sea_surface_height": zos_flat
                }
            )

            # ------------------------------------------------
            # REMOVE INVALID VALUES
            # ------------------------------------------------

            df.loc[
                (
                    (df["ocean_temperature"] < -5)
                    |
                    (df["ocean_temperature"] > 45)
                ),
                "ocean_temperature"
            ] = np.nan

            df.loc[
                (
                    (df["eastward_current"] < -5)
                    |
                    (df["eastward_current"] > 5)
                ),
                "eastward_current"
            ] = np.nan

            df.loc[
                (
                    (df["sea_surface_height"] < -5)
                    |
                    (df["sea_surface_height"] > 5)
                ),
                "sea_surface_height"
            ] = np.nan

            # ------------------------------------------------
            # REMOVE COMPLETELY EMPTY ROWS
            # ------------------------------------------------

            df.dropna(
                subset=[
                    "ocean_temperature",
                    "eastward_current",
                    "sea_surface_height"
                ],
                how="all",
                inplace=True
            )

            # ------------------------------------------------
            # REMOVE DUPLICATES
            # ------------------------------------------------

            rows_before = len(df)

            df.drop_duplicates(
                subset=[
                    "time",
                    "latitude",
                    "longitude"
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

            # ------------------------------------------------
            # WRITE TEMPORARY PARQUET PART
            # ------------------------------------------------

            if not df.empty:

                part_file = os.path.join(
                    PARTS_DIR,
                    f"part_{part_number:05d}.parquet"
                )

                df.to_parquet(
                    part_file,
                    engine="pyarrow",
                    index=False,
                    compression="snappy"
                )

                part_number += 1

                total_rows += len(df)

            # ------------------------------------------------
            # FREE MEMORY
            # ------------------------------------------------

            del df

            del thetao
            del uo
            del zos

            del thetao_flat
            del uo_flat
            del zos_flat

            del lat_grid
            del lon_grid

            del lat_flat
            del lon_flat

            gc.collect()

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
print("COMBINING CURRENT PARQUET PARTS")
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
    f"Parquet parts created: "
    f"{len(parts):,}"
)

if not parts:

    raise RuntimeError(
        "No current parquet parts were created."
    )


# ============================================================
# STREAM PARTS INTO ONE PARQUET FILE
# ============================================================

writer = None

try:

    for index, part in enumerate(
        parts,
        start=1
    ):

        table = pq.read_table(
            part
        )

        if writer is None:

            writer = pq.ParquetWriter(
                OUTPUT_FILE,
                table.schema,
                compression="snappy"
            )

        writer.write_table(
            table
        )

        del table

        gc.collect()

        if (
            index % 50 == 0
            or index == len(parts)
        ):

            print(
                f"Combined "
                f"{index:,}/"
                f"{len(parts):,} parts"
            )

finally:

    if writer is not None:

        writer.close()


# ============================================================
# DELETE TEMPORARY PARTS
# ============================================================

print(
    "\nRemoving temporary current files..."
)

for part in parts:

    try:

        os.remove(part)

    except Exception as e:

        print(
            f"Could not remove "
            f"{part}: {e}"
        )


try:

    os.rmdir(
        PARTS_DIR
    )

except OSError:

    pass


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("CURRENT PROCESSING COMPLETE")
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
    "\nVariables:"
)

print(
    "time"
)

print(
    "latitude"
)

print(
    "longitude"
)

print(
    "ocean_temperature"
)

print(
    "eastward_current"
)

print(
    "sea_surface_height"
)

print("\n✓ One time step processed at a time")
print("✓ No full Dataset → DataFrame conversion")
print("✓ float32 measurements")
print("✓ Duplicate removal per time slice")
print("✓ Temporary Parquet parts")
print("✓ Snappy compression")
print("✓ Temporary parts deleted")
print("✓ Low RAM processing")