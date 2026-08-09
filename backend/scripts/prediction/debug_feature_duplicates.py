import pandas as pd
from pathlib import Path
from collections import Counter

path = Path(__file__).resolve().parents[3] / 'processed' / 'ocean_features.parquet'
print('path:', path)
df = pd.read_parquet(path)
required = ['time', 'latitude', 'longitude', 'sst']
feature_cols = [
    'latitude', 'longitude', 'ocean_temperature', 'eastward_current', 'sea_surface_height',
    'u_wind', 'v_wind', 'wind_speed', 'total_precipitation', 'sst', 'sst_anomaly', 'wave_height',
    'wave_direction', 'wave_period', 'pressure', 'argo_temperature', 'salinity',
    'argo_observations', 'year', 'month', 'day', 'day_of_year', 'day_of_year_sin',
    'day_of_year_cos', 'month_sin', 'month_cos', 'absolute_latitude', 'northern_hemisphere',
    'eastern_region', 'calculated_wind_speed', 'wind_direction', 'wind_intensity_class',
    'current_speed', 'current_intensity_class', 'strong_current_indicator',
    'sea_surface_height_abs', 'sst_ocean_temperature_difference', 'temperature_difference_abs',
    'sst_anomaly_abs', 'warm_sst_anomaly_flag', 'cold_sst_anomaly_flag',
    'extreme_sst_anomaly_flag', 'marine_heatwave_candidate', 'wave_height_class',
    'high_wave_indicator', 'long_wave_period_indicator', 'wave_energy_proxy',
    'precipitation_filled', 'heavy_precipitation_indicator', 'salinity_deviation',
    'abnormal_salinity_indicator', 'argo_observations_filled', 'argo_available',
    'climate_available', 'sst_available', 'wave_available', 'argo_available_flag',
    'available_source_count', 'data_completeness_score',
]
feature_cols = [c for c in feature_cols if c in df.columns]
print('feature cols count:', len(feature_cols))
print('feature cols dup:', [c for c, count in Counter(feature_cols).items() if count > 1])
for h in [1, 2, 3]:
    df[f'sst_target_h{h}'] = df.groupby(['latitude', 'longitude'])['sst'].shift(-h)

for h in [1, 2, 3]:
    target = f'sst_target_h{h}'
    training_df = df.loc[df[target].notna(), feature_cols + [target]]
    dups = [c for c, count in Counter(training_df.columns).items() if count > 1]
    print(f'horizon {h}: training cols len {len(training_df.columns)}, dup cols {dups}')
    if dups:
        print('training cols sample', list(training_df.columns[:40]))
        break
