"""
Dataset Cleaner - Preprocess Raw Bioreactor Data

Performs:
- Sort by time
- Handle missing values (interpolate)
- Remove impossible values (negative concentrations)
- Resample to uniform timestep
- Remove duplicates
"""

import pandas as pd
import numpy as np


# Physical limits for bioreactor variables
PHYSICAL_LIMITS = {
    'biomass':     (0, 100),      # g/L or OD
    'glucose':     (0, 200),      # g/L
    'product':     (0, 200),      # g/L
    'DO':          (0, 100),      # % saturation
    'pH':          (2, 12),       # pH units
    'temperature': (15, 50),      # Celsius
    'lactate':     (0, 50),       # g/L
    'feed_rate':   (0, 100),      # various units
    'agitation':   (0, 2000),     # RPM
}


def detect_batches_from_time(df, time_col):
    """
    Detect batch IDs by looking for time resets (t[i] < t[i-1]).
    Returns a series of batch IDs.
    """
    times = df[time_col].values
    # Find indices where time decreases
    resets = np.where(np.diff(times) < 0)[0]
    
    batch_ids = np.zeros(len(df), dtype=int)
    for i, reset_idx in enumerate(resets):
        batch_ids[reset_idx + 1:] = i + 1
    
    return batch_ids


def sort_by_time(df, time_col, batch_col=None):
    """Sort DataFrame by batch (if any) and time, then reset index."""
    if batch_col and batch_col in df.columns:
        df = df.sort_values([batch_col, time_col]).reset_index(drop=True)
    else:
        df = df.sort_values(time_col).reset_index(drop=True)
    return df


def remove_duplicates(df, time_col, batch_col=None):
    """Remove duplicate time entries (keep first)."""
    before = len(df)
    subset = [time_col]
    if batch_col and batch_col in df.columns:
        subset = [batch_col, time_col]
    
    df = df.drop_duplicates(subset=subset, keep='first')
    removed = before - len(df)
    if removed > 0:
        print(f"  Removed {removed} duplicate entries")
    return df


def clamp_to_limits(df, column_mapping):
    """Clamp values to physical limits."""
    clamped = 0
    for std_name, col in column_mapping.items():
        if std_name in PHYSICAL_LIMITS and col in df.columns:
            lo, hi = PHYSICAL_LIMITS[std_name]
            mask = (df[col] < lo) | (df[col] > hi)
            if mask.any():
                count = mask.sum()
                df.loc[mask, col] = np.nan  # Mark as missing, interpolate later
                clamped += count

    if clamped > 0:
        print(f"  Clamped {clamped} out-of-range values")
    return df


def interpolate_missing(df, column_mapping):
    """Fill missing values using linear interpolation."""
    filled = 0
    for std_name, col in column_mapping.items():
        if col in df.columns:
            missing_before = df[col].isna().sum()
            if missing_before > 0:
                df[col] = df[col].interpolate(method='linear', limit_direction='both')
                filled += missing_before
                # Fill any remaining NaN at edges
                df[col] = df[col].ffill().bfill()

    if filled > 0:
        print(f"  Interpolated {filled} missing values")
    return df


def normalize_time(df, time_col):
    """
    Normalize time column to hours.

    Handles:
    - Already in hours
    - Minutes -> hours
    - Datetime strings -> hours from start
    """
    time_data = df[time_col].copy()

    # Check if datetime
    if pd.api.types.is_datetime64_any_dtype(time_data):
        # Convert to hours from start
        start = time_data.min()
        df[time_col] = (time_data - start).dt.total_seconds() / 3600.0
        print("  Converted datetime to hours")
        return df

    # Try parsing as datetime string
    try:
        parsed = pd.to_datetime(time_data)
        start = parsed.min()
        df[time_col] = (parsed - start).dt.total_seconds() / 3600.0
        print("  Parsed datetime strings to hours")
        return df
    except Exception:
        pass

    # Assume numeric - check if minutes or hours
    numeric = pd.to_numeric(time_data, errors='coerce')
    if numeric.isna().all():
        print("  WARNING: Could not parse time column")
        return df

    df[time_col] = numeric

    # Heuristic: if max > 500, probably minutes
    if numeric.max() > 500:
        df[time_col] = numeric / 60.0
        print("  Converted minutes to hours")

    return df


def resample_uniform(df, time_col, step_minutes=5, batch_col=None):
    """
    Resample to uniform timestep using interpolation.
    Supports multi-batch DataFrames if batch_col is provided.
    """
    print(f"  Resampling to {step_minutes} minutes...")
    if batch_col and batch_col in df.columns:
        # Process each batch separately
        batches = []
        for bid, group in df.groupby(batch_col):
            if len(group) < 2:
                batches.append(group)
                continue
            resampled = _resample_single_series(group, time_col, step_minutes)
            resampled[batch_col] = bid
            batches.append(resampled)
        
        new_df = pd.concat(batches, ignore_index=True)
        print(f"  Resampled (multi-batch): {len(df)} -> {len(new_df)} rows")
        return new_df
    else:
        return _resample_single_series(df, time_col, step_minutes)


def _resample_single_series(df, time_col, step_minutes=5):
    """Internal helper for single time-series resampling."""
    step_hours = step_minutes / 60.0
    t_min = df[time_col].min()
    t_max = df[time_col].max()

    new_times = np.arange(t_min, t_max, step_hours)

    if len(new_times) < 2:
        return df

    # Interpolate each numeric column
    new_df = pd.DataFrame({time_col: new_times})

    for col in df.columns:
        if col == time_col:
            continue
        # Check if column is numeric
        if pd.api.types.is_numeric_dtype(df[col]):
            # Use linear interpolation
            new_df[col] = np.interp(new_times, df[time_col].values,
                                     df[col].values)
        else:
            # Non-numeric: forward fill (keep first value)
            new_df[col] = df[col].iloc[0]

    return new_df


def coerce_to_numeric(df, column_mapping):
    """Force mapped columns to be numeric, dropping garbage strings."""
    coerced = 0
    for std_name, col in column_mapping.items():
        if col in df.columns and std_name != 'timestamp':
            if not pd.api.types.is_numeric_dtype(df[col]):
                df[col] = pd.to_numeric(df[col], errors='coerce')
                coerced += 1
    if coerced > 0:
        print(f"  Coerced {coerced} columns to numeric")
    return df


def clean_dataset(parsed_result, resample_step=5):
    """
    Full cleaning pipeline for a parsed dataset.
    Updated to be batch-aware.
    """
    # Don't copy the whole DF yet (save memory)
    df = parsed_result['dataframe']
    mapping = parsed_result['column_mapping']
    batch_col = mapping.get('batch_id')

    print(f"\nCleaning: {parsed_result['filepath']}")
    print(f"  Input: {len(df)} rows")
    if batch_col:
        print(f"  Detected batch column: '{batch_col}'")

    # 1. Check we have a time column
    time_col = mapping.get('timestamp')
    if not time_col:
        print("  WARNING: No time column detected. Skipping cleaning.")
        return parsed_result

    # 1.2 Validate or detect batch strategy
    if batch_col:
        unique_batches = df[batch_col].nunique()
        # If batch_id has too many unique values (e.g. > 10% of rows), it's probably wrong
        if unique_batches > 0.1 * len(df):
            print(f"  WARNING: '{batch_col}' has {unique_batches} unique values. Using time resets instead.")
            df['detected_batch_id'] = detect_batches_from_time(df, time_col)
            batch_col = 'detected_batch_id'
    else:
        df['detected_batch_id'] = detect_batches_from_time(df, time_col)
        batch_col = 'detected_batch_id'
        print("  Detected batches from time resets")
    
    # CRITICAL: Ensure the mapping points to the actual batch column we used
    mapping['batch_id'] = batch_col

    # 1.5 Subset columns early
    keep_cols = list(mapping.values())
    if batch_col and batch_col not in keep_cols:
        keep_cols.append(batch_col)
    
    # Ensure columns exist before subsetting
    keep_cols = [c for c in keep_cols if c in df.columns]
    before_cols = df.shape[1]
    # SUBSET AND COPY HERE (much smaller)
    df = df[keep_cols].copy()
    if before_cols > len(keep_cols):
        print(f"  Subset: {before_cols} -> {len(keep_cols)} columns")

    # 2. Coerce target variables to numeric
    df = coerce_to_numeric(df, mapping)

    # 3. Normalize time to hours
    if batch_col:
        # Normalize per batch
        batches = []
        for bid, group in df.groupby(batch_col):
            normalized = normalize_time(group.copy(), time_col)
            normalized[batch_col] = bid
            batches.append(normalized)
        df = pd.concat(batches, ignore_index=True)
    else:
        df = normalize_time(df, time_col)

    # Drop rows where time couldn't be parsed
    df = df.dropna(subset=[time_col])

    if df.empty:
        print("  WARNING: Dataset empty after filtering")
        return parsed_result

    # 4. Sort by batch + time
    df = sort_by_time(df, time_col, batch_col)

    # 5. Remove duplicates
    df = remove_duplicates(df, time_col, batch_col)

    # 6. Clamp impossible values
    df = clamp_to_limits(df, mapping)

    # 7. Interpolate missing values
    if batch_col:
        batches = []
        for bid, group in df.groupby(batch_col):
            filled = interpolate_missing(group.copy(), mapping)
            filled[batch_col] = bid
            batches.append(filled)
        df = pd.concat(batches, ignore_index=True)
    else:
        df = interpolate_missing(df, mapping)

    # 8. Resample to uniform timestep
    if len(df) > 10:
        df = resample_uniform(df, time_col, resample_step, batch_col)

    print(f"  Output: {len(df)} rows (cleaned)")

    result = parsed_result.copy()
    result['dataframe'] = df
    result['cleaned'] = True
    result['rows'] = len(df)

    return result


if __name__ == "__main__":
    print("Testing cleaner...")

    # Simulate messy data
    df = pd.DataFrame({
        'Time (min)': [0, 5, 10, 15, 20, 25, 30, 60, 120, 180],
        'biomass': [0.5, 0.6, np.nan, 0.9, 1.1, -0.2, 1.5, 2.0, 3.5, 5.0],
        'glucose': [10, 9.5, 9.0, 8.5, 8.0, 7.5, 7.0, 5.0, 2.0, 0.5],
        'DO': [90, 85, 80, 75, 70, 65, 60, 40, 20, 10],
    })

    mapping = {
        'timestamp': 'Time (min)',
        'biomass': 'biomass',
        'glucose': 'glucose',
        'DO': 'DO',
    }

    parsed = {
        'dataframe': df,
        'column_mapping': mapping,
        'filepath': 'test_data.csv',
    }

    cleaned = clean_dataset(parsed, resample_step=5)
    print(f"\nCleaned shape: {cleaned['dataframe'].shape}")
    print(cleaned['dataframe'].head())
