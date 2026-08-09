import os
import glob
import gc
import shutil

import xarray as xr
import pandas as pd
import numpy as np
import pyarrow.parquet as pq


# ============================================================
# PATHS
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "..", "..")
)

BASE_DIR = PROJECT_ROOT

SST_DIR = os.path.join(
    BASE_DIR,
    "datasets",
    "SST"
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
    "sst.parquet"
)

TEMP_DIR = os.path.join(
    OUTPUT_DIR,
    "sst_temp"
)


# ============================================================
# FIND SST FILES
# ============================================================

files = glob.glob(
    os.path.join(SST_DIR, "*.nc")
)

print("=" * 60)
print("MEMORY-EFFICIENT SST PROCESSING")
print("=" * 60)

print(f"Found {len(files)} SST files")

if not files:

    raise FileNotFoundError(
        "No SST NetCDF files found."
    )


# ============================================================
# REMOVE PREVIOUS OUTPUT
# ============================================================

if os.path.exists(OUTPUT_FILE):

    os.remove(
        OUTPUT_FILE
    )

    print(
        "Removed previous sst.parquet"
    )


if os.path.exists(TEMP_DIR):

    shutil.rmtree(
        TEMP_DIR
    )


os.makedirs(
    TEMP_DIR,
    exist_ok=True
)


# ============================================================
# GLOBAL STATISTICS
# ============================================================

total_rows = 0
total_invalid = 0
total_duplicates = 0
successful_files = 0

temp_files = []


# ============================================================
# PROCESS EACH FILE
# ============================================================

for file_number, file in enumerate(
    files,
    start=1
):

    print("\n" + "-" * 60)

    print(
        f"[{file_number}/{len(files)}] "
        f"Processing: {os.path.basename(file)}"
    )

    print("-" * 60)

    try:

        # ----------------------------------------------------
        # OPEN NETCDF
        # ----------------------------------------------------

        ds = xr.open_dataset(
            file
        )

        print(
            f"Time points: "
            f"{len(ds.time):,}"
        )

        print(
            f"Latitude points: "
            f"{len(ds.latitude):,}"
        )

        print(
            f"Longitude points: "
            f"{len(ds.longitude):,}"
        )


        # ----------------------------------------------------
        # CHECK VARIABLES
        # ----------------------------------------------------

        if "sst" not in ds:

            raise ValueError(
                "SST variable not found."
            )

        if "anom" not in ds:

            raise ValueError(
                "SST anomaly variable not found."
            )


        # ----------------------------------------------------
        # REMOVE ZLEV DIMENSION
        # ----------------------------------------------------

        sst = ds["sst"]

        anomaly = ds["anom"]

        if "zlev" in sst.dims:

            sst = sst.isel(
                zlev=0
            )

        if "zlev" in anomaly.dims:

            anomaly = anomaly.isel(
                zlev=0
            )


        # ----------------------------------------------------
        # PROCESS ONE TIME STEP AT A TIME
        # ----------------------------------------------------

        for time_index in range(
            len(ds.time)
        ):

            current_time = ds.time.values[
                time_index
            ]

            print(
                f"\rProcessing time "
                f"{time_index + 1}/"
                f"{len(ds.time)} "
                f"{str(current_time)[:10]}",
                end=""
            )


            # ------------------------------------------------
            # SELECT ONE SST GRID
            # ------------------------------------------------

            sst_slice = (
                sst
                .isel(
                    time=time_index
                )
                .values
            )

            anomaly_slice = (
                anomaly
                .isel(
                    time=time_index
                )
                .values
            )


            # ------------------------------------------------
            # CONVERT TO FLOAT32
            # ------------------------------------------------

            sst_slice = np.asarray(
                sst_slice,
                dtype=np.float32
            )

            anomaly_slice = np.asarray(
                anomaly_slice,
                dtype=np.float32
            )


            # ------------------------------------------------
            # CREATE GRID
            # ------------------------------------------------

            latitudes = (
                ds.latitude.values
                .astype(
                    np.float32
                )
            )

            longitudes = (
                ds.longitude.values
                .astype(
                    np.float32
                )
            )


            # ------------------------------------------------
            # FLATTEN GRID
            # ------------------------------------------------

            lat_grid, lon_grid = np.meshgrid(
                latitudes,
                longitudes,
                indexing="ij"
            )


            sst_flat = (
                sst_slice
                .reshape(-1)
            )

            anomaly_flat = (
                anomaly_slice
                .reshape(-1)
            )

            lat_flat = (
                lat_grid
                .reshape(-1)
            )

            lon_flat = (
                lon_grid
                .reshape(-1)
            )


            # ------------------------------------------------
            # VALID SST MASK
            # ------------------------------------------------

            valid_mask = (

                np.isfinite(
                    sst_flat
                )

                &

                (sst_flat >= -3)

                &

                (sst_flat <= 45)
            )


            # ------------------------------------------------
            # COUNT INVALID
            # ------------------------------------------------

            invalid_count = (
                len(sst_flat)
                -
                np.count_nonzero(
                    valid_mask
                )
            )

            total_invalid += (
                invalid_count
            )


            # ------------------------------------------------
            # SKIP EMPTY GRID
            # ------------------------------------------------

            if not np.any(
                valid_mask
            ):

                del sst_slice
                del anomaly_slice

                continue


            # ------------------------------------------------
            # CREATE DATAFRAME
            # ------------------------------------------------

            df = pd.DataFrame(
                {
                    "time": current_time,

                    "latitude":
                        lat_flat[
                            valid_mask
                        ],

                    "longitude":
                        lon_flat[
                            valid_mask
                        ],

                    "sst":
                        sst_flat[
                            valid_mask
                        ],

                    "sst_anomaly":
                        anomaly_flat[
                            valid_mask
                        ]
                }
            )


            # ------------------------------------------------
            # REMOVE INVALID ANOMALIES
            # ------------------------------------------------

            df.loc[
                ~np.isfinite(
                    df["sst_anomaly"]
                ),
                "sst_anomaly"
            ] = np.nan


            # ------------------------------------------------
            # FLOAT32
            # ------------------------------------------------

            df["latitude"] = (
                df["latitude"]
                .astype(
                    "float32"
                )
            )

            df["longitude"] = (
                df["longitude"]
                .astype(
                    "float32"
                )
            )

            df["sst"] = (
                df["sst"]
                .astype(
                    "float32"
                )
            )

            df["sst_anomaly"] = (
                df["sst_anomaly"]
                .astype(
                    "float32"
                )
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
                rows_before
                -
                len(df)
            )

            total_duplicates += (
                duplicates_removed
            )


            # ------------------------------------------------
            # TEMPORARY FILE
            # ------------------------------------------------

            temp_file = os.path.join(
                TEMP_DIR,
                f"sst_{file_number:03d}_"
                f"{time_index:05d}.parquet"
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


            total_rows += len(df)


            # ------------------------------------------------
            # FREE MEMORY
            # ------------------------------------------------

            del df

            del sst_slice
            del anomaly_slice

            del sst_flat
            del anomaly_flat

            del lat_grid
            del lon_grid

            del lat_flat
            del lon_flat

            del valid_mask

            gc.collect()


        print()


        ds.close()

        del ds
        del sst
        del anomaly

        gc.collect()


        successful_files += 1


    except Exception as e:

        print(
            f"\nERROR processing "
            f"{os.path.basename(file)}:"
        )

        print(
            str(e)
        )


# ============================================================
# CREATE FINAL PARQUET
# ============================================================

print("\n" + "=" * 60)

print(
    "CREATING FINAL SST DATASET"
)

print("=" * 60)


if not temp_files:

    raise RuntimeError(
        "No SST data was successfully processed."
    )


writer = None

final_rows = 0


try:

    for index, temp_file in enumerate(
        temp_files,
        start=1
    ):

        table = pq.read_table(
            temp_file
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


        final_rows += (
            table.num_rows
        )


        del table

        gc.collect()


        if index % 50 == 0:

            print(
                f"Combined "
                f"{index:,}/"
                f"{len(temp_files):,} "
                f"temporary files"
            )


finally:

    if writer is not None:

        writer.close()


# ============================================================
# DELETE TEMPORARY FILES
# ============================================================

print(
    "\nRemoving temporary SST files..."
)

shutil.rmtree(
    TEMP_DIR
)


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 60)

print(
    "SST PROCESSING COMPLETE"
)

print("=" * 60)

print(
    f"Files found: "
    f"{len(files)}"
)

print(
    f"Files processed: "
    f"{successful_files}"
)

print(
    f"Total rows: "
    f"{final_rows:,}"
)

print(
    f"Invalid SST values removed: "
    f"{total_invalid:,}"
)

print(
    f"Duplicates removed: "
    f"{total_duplicates:,}"
)

print(
    f"Output: "
    f"{OUTPUT_FILE}"
)


# ============================================================
# FILE SIZE
# ============================================================

if os.path.exists(
    OUTPUT_FILE
):

    size_mb = (
        os.path.getsize(
            OUTPUT_FILE
        )
        /
        (1024 ** 2)
    )

    print(
        f"Final file size: "
        f"{size_mb:.2f} MB"
    )


print("=" * 60)