import os
import shutil
import numpy as np
import pandas as pd
import xarray as xr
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

CLIMATE_DIR = os.path.join(
    BASE_DIR,
    "datasets",
    "ClimateData"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR,
    "processed"
)

TEMP_DIR = os.path.join(
    OUTPUT_DIR,
    "climate_temp"
)

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR,
    "climate.parquet"
)


# ============================================================
# INPUT FILES
# ============================================================

U_FILE = os.path.join(
    CLIMATE_DIR,
    "10m_u_component_of_wind_stream-oper_daily-mean.nc"
)

V_FILE = os.path.join(
    CLIMATE_DIR,
    "10m_v_component_of_wind_0_daily-mean.nc"
)

TP_FILE = os.path.join(
    CLIMATE_DIR,
    "total_precipitation_0_daily-mean.nc"
)


# ============================================================
# REGION
# Same region as current.parquet
# ============================================================

MIN_LAT = -10.0
MAX_LAT = 10.0

MIN_LON = 60.0
MAX_LON = 80.0


# ============================================================
# START
# ============================================================

print("=" * 60)
print("MEMORY-EFFICIENT CLIMATE PROCESSING")
print("=" * 60)


# ============================================================
# CHECK FILES
# ============================================================

print("\nChecking input files...")

for file_path in [U_FILE, V_FILE, TP_FILE]:

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"File not found:\n{file_path}"
        )

    print(
        f"✓ Found: {os.path.basename(file_path)}"
    )


# ============================================================
# CREATE OUTPUT DIRECTORIES
# ============================================================

os.makedirs(OUTPUT_DIR, exist_ok=True)

if os.path.exists(TEMP_DIR):
    shutil.rmtree(TEMP_DIR)

os.makedirs(TEMP_DIR, exist_ok=True)


# ============================================================
# OPEN NETCDF FILES
# ============================================================

print("\nOpening NetCDF files...")

ds_u = xr.open_dataset(U_FILE)

ds_v = xr.open_dataset(V_FILE)

ds_tp = xr.open_dataset(TP_FILE)


# ============================================================
# CHECK VARIABLES
# ============================================================

if "u10" not in ds_u:
    raise ValueError("u10 variable not found")

if "v10" not in ds_v:
    raise ValueError("v10 variable not found")

if "tp" not in ds_tp:
    raise ValueError("tp variable not found")


# ============================================================
# TIME
# ============================================================

times = ds_u["valid_time"].values

print(f"\nTime points: {len(times)}")

print(
    f"Start: {pd.Timestamp(times[0])}"
)

print(
    f"End:   {pd.Timestamp(times[-1])}"
)


# ============================================================
# REGION
#
# Latitude is decreasing:
# 90 -> -90
#
# Therefore:
# slice(10, -10)
# ============================================================

lat_slice = slice(
    MAX_LAT,
    MIN_LAT
)

lon_slice = slice(
    MIN_LON,
    MAX_LON
)


# ============================================================
# CHECK REGION SIZE
# ============================================================

sample = (
    ds_u["u10"]
    .isel(valid_time=0)
    .sel(
        latitude=lat_slice,
        longitude=lon_slice
    )
)

latitudes = sample["latitude"].values
longitudes = sample["longitude"].values

print(
    f"\nLatitude points: {len(latitudes)}"
)

print(
    f"Longitude points: {len(longitudes)}"
)

print(
    f"Rows per time step: "
    f"{len(latitudes) * len(longitudes):,}"
)


# ============================================================
# PROCESS EACH TIME STEP
# ============================================================

print("\n" + "=" * 60)
print("PROCESSING")
print("=" * 60)


part_files = []


for i, current_time in enumerate(times):

    date_string = pd.Timestamp(
        current_time
    ).strftime("%Y-%m-%d")

    print(
        f"Processing {i + 1}/{len(times)} "
        f"{date_string}"
    )


    # --------------------------------------------------------
    # U WIND
    # --------------------------------------------------------

    u = (
        ds_u["u10"]
        .isel(valid_time=i)
        .sel(
            latitude=lat_slice,
            longitude=lon_slice
        )
        .values
    )


    # --------------------------------------------------------
    # V WIND
    # --------------------------------------------------------

    v = (
        ds_v["v10"]
        .isel(valid_time=i)
        .sel(
            latitude=lat_slice,
            longitude=lon_slice
        )
        .values
    )


    # --------------------------------------------------------
    # PRECIPITATION
    # --------------------------------------------------------

    tp = (
        ds_tp["tp"]
        .isel(valid_time=i)
        .sel(
            latitude=lat_slice,
            longitude=lon_slice
        )
        .values
    )


    # --------------------------------------------------------
    # CREATE GRID
    # --------------------------------------------------------

    latitude_grid, longitude_grid = np.meshgrid(
        latitudes,
        longitudes,
        indexing="ij"
    )


    # --------------------------------------------------------
    # FLATTEN
    # --------------------------------------------------------

    latitude_flat = (
        latitude_grid
        .ravel()
        .astype(np.float32)
    )

    longitude_flat = (
        longitude_grid
        .ravel()
        .astype(np.float32)
    )

    u_flat = (
        u.ravel()
        .astype(np.float32)
    )

    v_flat = (
        v.ravel()
        .astype(np.float32)
    )

    tp_flat = (
        tp.ravel()
        .astype(np.float32)
    )


    # --------------------------------------------------------
    # WIND SPEED
    # sqrt(u² + v²)
    # --------------------------------------------------------

    wind_speed = np.sqrt(
        u_flat ** 2 +
        v_flat ** 2
    ).astype(np.float32)


    # --------------------------------------------------------
    # CREATE DATAFRAME
    # --------------------------------------------------------

    df = pd.DataFrame({

        "time": pd.Timestamp(
            current_time
        ),

        "latitude": latitude_flat,

        "longitude": longitude_flat,

        "u_wind": u_flat,

        "v_wind": v_flat,

        "total_precipitation": tp_flat,

        "wind_speed": wind_speed
    })


    # --------------------------------------------------------
    # REMOVE NaN VALUES
    # --------------------------------------------------------

    df.dropna(
        subset=[
            "u_wind",
            "v_wind",
            "total_precipitation"
        ],
        inplace=True
    )


    # --------------------------------------------------------
    # REMOVE DUPLICATES
    # --------------------------------------------------------

    df.drop_duplicates(
        subset=[
            "time",
            "latitude",
            "longitude"
        ],
        inplace=True
    )


    # --------------------------------------------------------
    # TEMPORARY PARQUET
    # --------------------------------------------------------

    part_file = os.path.join(
        TEMP_DIR,
        f"part_{i:04d}.parquet"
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

    part_files.append(part_file)


    # --------------------------------------------------------
    # FREE MEMORY
    # --------------------------------------------------------

    del u
    del v
    del tp

    del u_flat
    del v_flat
    del tp_flat

    del wind_speed

    del latitude_grid
    del longitude_grid

    del df
    del table


# ============================================================
# CLOSE NETCDF
# ============================================================

ds_u.close()
ds_v.close()
ds_tp.close()


# ============================================================
# COMBINE PARQUET FILES
# ============================================================

print("\n" + "=" * 60)
print("COMBINING CLIMATE PARQUET PARTS")
print("=" * 60)

print(
    f"Parquet parts created: "
    f"{len(part_files)}"
)


# Remove old output
if os.path.exists(OUTPUT_FILE):
    os.remove(OUTPUT_FILE)


writer = None

total_rows = 0


for i, part_file in enumerate(part_files):

    table = pq.read_table(
        part_file
    )

    total_rows += table.num_rows


    if writer is None:

        writer = pq.ParquetWriter(
            OUTPUT_FILE,
            table.schema,
            compression="snappy"
        )


    writer.write_table(table)


    print(
        f"Combined "
        f"{i + 1}/{len(part_files)} parts"
    )


    del table


# ============================================================
# CLOSE WRITER
# ============================================================

if writer is not None:
    writer.close()


# ============================================================
# DELETE TEMPORARY FILES
# ============================================================

print("\nRemoving temporary climate files...")

shutil.rmtree(TEMP_DIR)


# ============================================================
# VERIFY OUTPUT
# ============================================================

print("\n" + "=" * 60)
print("CLIMATE PROCESSING COMPLETE")
print("=" * 60)

print(
    f"Output: {OUTPUT_FILE}"
)

print(
    f"Rows: {total_rows:,}"
)


# ============================================================
# PARQUET METADATA
# ============================================================

parquet_file = pq.ParquetFile(
    OUTPUT_FILE
)

print(
    f"Row groups: "
    f"{parquet_file.num_row_groups}"
)

print(
    f"Columns: "
    f"{parquet_file.schema.names}"
)


# ============================================================
# FINAL MESSAGE
# ============================================================

print("\nVariables:")

for column in parquet_file.schema.names:
    print(f"  {column}")


print("\n✓ One time step processed at a time")
print("✓ Only latitude -10 to 10 extracted")
print("✓ Only longitude 60 to 80 extracted")
print("✓ Full NetCDF files NOT loaded into DataFrame")
print("✓ float32 measurements")
print("✓ Wind speed calculated")
print("✓ Duplicate removal per time slice")
print("✓ Temporary Parquet parts created")
print("✓ Snappy compression")
print("✓ Temporary parts deleted")
print("✓ Low RAM processing")

print("\nDone.")