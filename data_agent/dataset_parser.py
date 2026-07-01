"""
Dataset Parser - Auto-detect Columns via Fuzzy Matching

Reads CSV/Excel files and maps column names to standard bioreactor variables
using keyword dictionaries and fuzzy string matching.
"""

import os
import pandas as pd
import re


# ================================================================
# COLUMN MATCHING DICTIONARIES
# ================================================================
# Each key is a standard variable name.
# Values are keywords that might appear in column headers.

COLUMN_KEYWORDS = {
    'timestamp': [
        'time', 'timestamp', 'hour', 'hours', 'minutes', 'min',
        't_h', 't_min', 'elapsed', 'sample_time', 'timepoint',
    ],
    'biomass': [
        'biomass', 'cell_density', 'cell density', 'VCD', 'viable',
        'OD', 'OD600', 'optical density', 'X_offline', 'X:', 'cells', 'DCW',
    ],
    'glucose': [
        'glucose', 'substrate', 'glc', 'dextrose',
        'S_conc', 'S:', 'S_offline',
    ],
    'product': [
        'product', 'titer', 'penicillin', 'mAb', 'protein',
        'ethanol', 'P:', 'P_offline',
    ],
    'DO': [
        'dissolved_oxygen', 'dissolved oxygen', 'DO', 'dO2',
        'pO2', 'oxygen', 'DO%', 'DO_percent',
    ],
    'pH': [
        'pH', 'ph', 'acidity',
    ],
    'temperature': [
        'temperature', 'temp', 'T:', 'T_K', 'celsius', 'degC',
    ],
    'lactate': [
        'lactate', 'lactic_acid', 'lactic acid', 'lac',
    ],
    'feed_rate': [
        'feed_rate', 'feed rate', 'feeding', 'feed',
        'F_s', 'Fs', 'sugar_feed', 'sugar_rate', 'sugar feed',
    ],
    'agitation': [
        'agitation', 'RPM', 'stirrer', 'stir_speed',
        'impeller', 'mixing', 'N',
    ],
    'airflow': [
        'airflow', 'air_flow', 'aeration', 'vvm', 'Fg:',
    ],
    'batch_id': [
        'batch', 'batch_id', 'batchid', 'run', 'run_id',
        'experiment', 'lot', 'serial',
    ],
}


def fuzzy_match_column(col_name, keywords):
    """
    Check if a column name matches any keyword.
    Uses multi-tier scoring: 1.0 (Exact), 0.9 (Word Match), 0.7 (Substring).
    """
    col_lower = col_name.lower().strip()
    col_clean = re.sub(r'[^a-z0-9]', '', col_lower)

    best_score = 0.0

    for kw in keywords:
        kw_lower = kw.lower().strip()
        kw_clean = re.sub(r'[^a-z0-9]', '', kw_lower)

        # 1. Exact match (compared to cleaned string)
        if col_clean == kw_clean:
            return 1.0

        # 2. Word boundary match
        # Use regex to find kw as a distinct word in the original col_name
        pattern = r'\b' + re.escape(kw_lower) + r'\b'
        if re.search(pattern, col_lower):
            best_score = max(best_score, 0.9)
            continue

        # 3. Substring match (only for keywords of length >= 3)
        if len(kw_clean) >= 3:
            if kw_clean in col_clean:
                best_score = max(best_score, 0.7)
                
    return best_score


def detect_columns(df):
    """
    Auto-detect columns with a multi-pass strategy to prevent mis-mapping.
    Pass 1: High-confidence matches (Exact/Word) for all variables.
    Pass 2: Remaining substring matches for unmapped variables.
    """
    mapping = {}
    used_cols = set()
    
    # Tier 1: Exact matches for all variables
    for std_name, keywords in COLUMN_KEYWORDS.items():
        if std_name in mapping: continue
        for col in df.columns:
            if col in used_cols: continue
            if fuzzy_match_column(str(col), keywords) == 1.0:
                print(f"  [Tier 1] Mapping {std_name} -> '{col}'")
                mapping[std_name] = col
                used_cols.add(col)
                break

    # Tier 2: Word boundary matches
    for std_name, keywords in COLUMN_KEYWORDS.items():
        if std_name in mapping: continue
        for col in df.columns:
            if col in used_cols: continue
            if fuzzy_match_column(str(col), keywords) >= 0.9:
                print(f"  [Tier 2] Mapping {std_name} -> '{col}'")
                mapping[std_name] = col
                used_cols.add(col)
                break

    # Tier 3: Substring matches (guarded by length >= 3)
    for std_name, keywords in COLUMN_KEYWORDS.items():
        if std_name in mapping: continue
        for col in df.columns:
            if col in used_cols: continue
            if fuzzy_match_column(str(col), keywords) >= 0.7:
                print(f"  [Tier 3] Mapping {std_name} -> '{col}'")
                mapping[std_name] = col
                used_cols.add(col)
                break

    return mapping


def read_data_file(filepath):
    """
    Read a data file (CSV, Excel, TSV, JSON) into DataFrame.

    Args:
        filepath: Path to data file

    Returns:
        pd.DataFrame or None
    """
    ext = os.path.splitext(filepath)[1].lower()

    try:
        if ext == '.csv':
            # Try common delimiters
            for sep in [',', ';', '\t', '|']:
                try:
                    df = pd.read_csv(filepath, sep=sep, encoding='utf-8')
                    if len(df.columns) > 1:
                        return df
                except Exception:
                    continue
            # Last resort
            return pd.read_csv(filepath, encoding='latin-1')

        elif ext in ['.xlsx', '.xls']:
            return pd.read_excel(filepath)

        elif ext == '.tsv':
            return pd.read_csv(filepath, sep='\t')

        elif ext == '.json':
            return pd.read_json(filepath)

        elif ext == '.txt':
            # Try as CSV
            return pd.read_csv(filepath, sep=None, engine='python')

        else:
            print(f"  Unsupported format: {ext}")
            return None

    except Exception as e:
        print(f"  Error reading {os.path.basename(filepath)}: {e}")
        return None


def parse_dataset(filepath):
    """
    Parse a dataset file: read + auto-detect columns.

    Args:
        filepath: Path to data file

    Returns:
        dict: {dataframe, column_mapping, unmapped_columns, filepath}
              or None if parsing fails
    """
    print(f"\nParsing: {os.path.basename(filepath)}")

    df = read_data_file(filepath)
    if df is None or df.empty:
        print("  Empty or unreadable file")
        return None

    print(f"  Shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"  Columns: {list(df.columns)[:10]}...")

    # Detect column mapping
    mapping = detect_columns(df)

    mapped = list(mapping.keys())
    unmapped = [c for c in df.columns if c not in mapping.values()]

    print(f"  Mapped: {mapped}")
    if unmapped:
        print(f"  Unmapped: {unmapped[:5]}...")

    return {
        'dataframe': df,
        'column_mapping': mapping,
        'mapped_variables': mapped,
        'unmapped_columns': unmapped,
        'filepath': filepath,
        'rows': df.shape[0],
        'cols': df.shape[1],
    }


def parse_all_raw_files(raw_dir=None):
    """Parse all data files in raw directory."""
    if raw_dir is None:
        raw_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')

    if not os.path.exists(raw_dir):
        print(f"No raw data directory: {raw_dir}")
        return []

    results = []
    data_extensions = {'.csv', '.xlsx', '.xls', '.json', '.tsv', '.txt'}

    for root, dirs, files in os.walk(raw_dir):
        for fn in files:
            ext = os.path.splitext(fn)[1].lower()
            if ext in data_extensions:
                filepath = os.path.join(root, fn)
                result = parse_dataset(filepath)
                if result:
                    results.append(result)

    print(f"\nParsed {len(results)} files successfully")
    return results


if __name__ == "__main__":
    print("Testing parser...")

    # Test with a sample DataFrame
    test_df = pd.DataFrame({
        'Time (hours)': [0, 1, 2, 3],
        'Cell Density (OD600)': [0.1, 0.3, 0.8, 1.5],
        'Glucose (g/L)': [10, 8, 5, 2],
        'dissolved oxygen %': [90, 80, 60, 40],
        'pH_value': [7.0, 6.9, 6.8, 6.7],
        'Notes': ['start', '', '', 'end'],
    })

    mapping = detect_columns(test_df)
    print("\nDetected mapping:")
    for k, v in mapping.items():
        print(f"  {k} -> '{v}'")
