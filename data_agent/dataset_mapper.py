"""
Dataset Mapper - Map to Simulator State Variables + Derived Features

Maps cleaned datasets to the standard V3 simulator format.
Computes derived features: growth rate, stress index, OUR estimate.
Outputs standardized CSVs to data/processed/.
"""

import os
import numpy as np
import pandas as pd


# Standard output columns in order
STANDARD_COLUMNS = [
    'timestamp',      # hours
    'biomass',        # g/L or OD
    'glucose',        # g/L
    'product',        # g/L
    'DO',             # % saturation
    'pH',             # pH units
    'temperature',    # Celsius
    'lactate',        # g/L
    'feed_rate',      # g/L/h
    'agitation',      # RPM
    'airflow',        # vvm
    'growth_rate',    # 1/h (derived)
    'stress',         # index (derived)
    'process_phase',  # 0=growth, 1=prod, 2=decline
    'batch_id',       # for multi-batch datasets
]

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')


def map_to_standard(df, column_mapping):
    """
    Map DataFrame columns to standard variable names.

    Args:
        df: Cleaned DataFrame
        column_mapping: {standard_name: original_col_name}

    Returns:
        DataFrame with standard column names
    """
    new_df = pd.DataFrame()

    for std_name in STANDARD_COLUMNS:
        if std_name in ['growth_rate', 'stress', 'process_phase']:
            # These are derived, computed later
            continue

        if std_name in column_mapping:
            orig_col = column_mapping[std_name]
            if orig_col in df.columns:
                new_df[std_name] = df[orig_col].values
            else:
                new_df[std_name] = np.nan
        else:
            new_df[std_name] = np.nan

    return new_df


def compute_growth_rate(df):
    """
    Compute specific growth rate: mu = (dX/dt) / X

    Uses central differences for smoothness.
    """
    if 'biomass' not in df.columns or 'timestamp' not in df.columns:
        df['growth_rate'] = np.nan
        return df

    X = df['biomass'].values
    t = df['timestamp'].values

    mu = np.zeros(len(X))

    for i in range(1, len(X) - 1):
        dt = t[i + 1] - t[i - 1]
        if dt > 0 and X[i] > 0.01:
            dX = X[i + 1] - X[i - 1]
            mu[i] = (dX / dt) / X[i]

    # Edge cases
    if len(X) > 1:
        mu[0] = mu[1]
        mu[-1] = mu[-2]

    # Clamp to reasonable range
    mu = np.clip(mu, -0.1, 0.2)

    df['growth_rate'] = mu
    return df


def compute_stress_index(df, pH_opt=7.0, T_opt=37.0):
    """
    Compute stress index based on deviations from optimal conditions.

    stress = w_pH * |pH - pH_opt| + w_T * |T - T_opt|
    """
    stress = np.zeros(len(df))

    if 'pH' in df.columns and df['pH'].notna().any():
        pH_dev = np.abs(df['pH'].fillna(pH_opt).values - pH_opt)
        stress += 15.0 * pH_dev

    if 'temperature' in df.columns and df['temperature'].notna().any():
        T_dev = np.abs(df['temperature'].fillna(T_opt).values - T_opt)
        stress += 10.0 * T_dev

    stress = np.clip(stress, 0, 100)
    df['stress'] = stress
    return df


def compute_OUR_estimate(df):
    """
    Estimate oxygen uptake rate from DO slope.

    OUR ~ -dDO/dt (when aeration is constant)
    """
    if 'DO' not in df.columns or 'timestamp' not in df.columns:
        df['OUR_estimate'] = np.nan
        return df

    DO = df['DO'].values
    t = df['timestamp'].values

    our = np.zeros(len(DO))

    for i in range(1, len(DO)):
        dt = t[i] - t[i - 1]
        if dt > 0:
            our[i] = -(DO[i] - DO[i - 1]) / dt

    our = np.clip(our, 0, 50)  # OUR is positive
    df['OUR_estimate'] = our
    return df


def add_process_phase(df):
    """
    Detect process phase based on biomass trajectory.

    Phase 0: Growth (biomass increasing)
    Phase 1: Production (biomass stable/plateau)
    Phase 2: Decline (biomass decreasing)
    """
    if 'biomass' not in df.columns or df['biomass'].isna().all():
        df['process_phase'] = 0
        return df

    X = df['biomass'].values
    n = len(X)
    phase = np.zeros(n, dtype=int)

    # Use rolling window to detect trend
    window = max(5, n // 20)

    for i in range(n):
        start = max(0, i - window)
        end = min(n, i + window)
        segment = X[start:end]

        if len(segment) < 3:
            continue

        # Linear trend
        slope = np.polyfit(range(len(segment)), segment, 1)[0]

        if slope > 0.01:
            phase[i] = 0  # Growth
        elif slope < -0.01:
            phase[i] = 2  # Decline
        else:
            phase[i] = 1  # Production/stable

    df['process_phase'] = phase
    return df


def map_dataset(cleaned_result, dataset_name=None):
    """
    Full mapping pipeline: standardize + derive features.

    Args:
        cleaned_result: Output from dataset_cleaner.clean_dataset()
        dataset_name: Name for the output file

    Returns:
        dict with standardized DataFrame and metadata
    """
    df = cleaned_result['dataframe']
    mapping = cleaned_result['column_mapping']

    if dataset_name is None:
        basename = os.path.basename(cleaned_result.get('filepath', 'unknown'))
        dataset_name = os.path.splitext(basename)[0]

    print(f"\nMapping: {dataset_name}")

    # 1. Map to standard columns
    std_df = map_to_standard(df, mapping)

    # 2. Compute derived features
    std_df = compute_growth_rate(std_df)
    std_df = compute_stress_index(std_df)
    std_df = compute_OUR_estimate(std_df)
    std_df = add_process_phase(std_df)

    # 3. Count available variables
    available = []
    for col in STANDARD_COLUMNS:
        if col in std_df.columns and std_df[col].notna().any():
            available.append(col)

    print(f"  Available variables: {available}")
    print(f"  Missing variables: {[c for c in STANDARD_COLUMNS if c not in available]}")

    return {
        'dataframe': std_df,
        'dataset_name': dataset_name,
        'available_variables': available,
        'num_rows': len(std_df),
        'source_mapping': mapping,
    }


def save_processed(mapped_result, output_dir=None):
    """Save standardized dataset to CSV."""
    if output_dir is None:
        output_dir = PROCESSED_DIR

    os.makedirs(output_dir, exist_ok=True)

    name = mapped_result['dataset_name']
    filepath = os.path.join(output_dir, f"{name}_standardized.csv")

    mapped_result['dataframe'].to_csv(filepath, index=False)
    print(f"  Saved: {filepath}")

    return filepath


# ================================================================
# REPLAY HELPERS
# ================================================================

def load_dataset(name_or_path):
    """Load a standardized dataset for simulation replay."""
    if os.path.exists(name_or_path):
        path = name_or_path
    else:
        path = os.path.join(PROCESSED_DIR, f"{name_or_path}_standardized.csv")

    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset not found: {path}")

    return pd.read_csv(path)


def replay_dataset(df, simulator=None):
    """
    Replay a dataset through the simulator to compare real vs simulated.

    Returns list of (real_state, sim_state) pairs.
    """
    if simulator is None:
        print("No simulator provided. Returning raw data.")
        return df

    # This would feed real actions into the simulator
    # and compare outputs. Placeholder for now.
    print(f"Replay: {len(df)} timesteps")
    return df


def estimate_kinetics(df):
    """
    Estimate kinetic parameters from dataset.

    Returns estimated: mu_max, K_s, Y_xs
    """
    estimates = {}

    if 'growth_rate' in df.columns:
        mu_vals = df['growth_rate'].dropna()
        if len(mu_vals) > 0:
            estimates['mu_max'] = float(mu_vals.max())

    if 'biomass' in df.columns and 'glucose' in df.columns:
        X = df['biomass'].dropna()
        S = df['glucose'].dropna()
        if len(X) > 2 and len(S) > 2:
            dX = X.iloc[-1] - X.iloc[0]
            dS = S.iloc[0] - S.iloc[-1]
            if dS > 0:
                estimates['Y_xs'] = float(abs(dX / dS))

    print(f"  Estimated kinetics: {estimates}")
    return estimates


if __name__ == "__main__":
    print("Testing mapper...")

    df = pd.DataFrame({
        'timestamp': np.arange(0, 10, 0.5),  # hours
        'biomass': 0.5 * np.exp(0.05 * np.arange(0, 10, 0.5)),
        'glucose': 10 - 0.5 * np.arange(20),
        'DO': 50 + 10 * np.sin(np.arange(20) * 0.3),
        'pH': 7.0 + 0.1 * np.random.randn(20),
    })

    cleaned = {
        'dataframe': df,
        'column_mapping': {
            'timestamp': 'timestamp',
            'biomass': 'biomass',
            'glucose': 'glucose',
            'DO': 'DO',
            'pH': 'pH',
        },
        'filepath': 'test.csv',
    }

    result = map_dataset(cleaned, 'test_dataset')
    print(f"\nMapped shape: {result['dataframe'].shape}")
    print(result['dataframe'].head())

    kinetics = estimate_kinetics(result['dataframe'])
