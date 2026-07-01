"""
Dataset Quality Scoring - Rate Datasets by Usefulness

Scores based on:
- Variable coverage (how many standard vars are present)
- Missing value ratio
- Time resolution (sampling frequency)
- Data length (number of timesteps)
- Replay compatibility (can it drive the simulator?)
"""

import os
import pandas as pd
import numpy as np


STANDARD_VARIABLES = [
    'biomass', 'glucose', 'product', 'DO', 'pH',
    'temperature', 'lactate', 'feed_rate', 'agitation',
]

# Weights for scoring
WEIGHTS = {
    'coverage':    30,   # Variable coverage (0-30 points)
    'completeness': 25,  # Missing value ratio (0-25 points)
    'resolution':   15,  # Time resolution (0-15 points)
    'length':       15,  # Data length (0-15 points)
    'replay':       15,  # Replay compatibility (0-15 points)
}


def score_coverage(available_variables):
    """Score: What fraction of standard variables are available?"""
    if not available_variables:
        return 0.0

    present = sum(1 for v in STANDARD_VARIABLES if v in available_variables)
    fraction = present / len(STANDARD_VARIABLES)
    return fraction * WEIGHTS['coverage']


def score_completeness(df, available_variables):
    """Score: How complete is the data (low missing ratio)?"""
    if df.empty:
        return 0.0

    missing_ratios = []
    for var in available_variables:
        if var in df.columns:
            ratio = df[var].isna().mean()
            missing_ratios.append(ratio)

    if not missing_ratios:
        return 0.0

    avg_missing = np.mean(missing_ratios)
    completeness = 1.0 - avg_missing
    return completeness * WEIGHTS['completeness']


def score_resolution(df, time_col='timestamp'):
    """Score: How fine-grained is the time resolution?"""
    if time_col not in df.columns or len(df) < 2:
        return 0.0

    # Median time step in minutes
    dt = df[time_col].diff().dropna()
    if dt.empty:
        return 0.0

    median_dt_min = dt.median() * 60  # hours -> minutes

    # Scoring: 1 min resolution = perfect, >60 min = poor
    if median_dt_min <= 1:
        score = 1.0
    elif median_dt_min <= 5:
        score = 0.9
    elif median_dt_min <= 15:
        score = 0.7
    elif median_dt_min <= 30:
        score = 0.5
    elif median_dt_min <= 60:
        score = 0.3
    else:
        score = 0.1

    return score * WEIGHTS['resolution']


def score_length(df):
    """Score: Does the dataset cover enough time?"""
    n = len(df)

    if n >= 1000:
        score = 1.0
    elif n >= 500:
        score = 0.8
    elif n >= 100:
        score = 0.5
    elif n >= 50:
        score = 0.3
    else:
        score = 0.1

    return score * WEIGHTS['length']


def score_replay(available_variables):
    """Score: Can this dataset drive the V3 simulator?"""
    # Minimum requirements for replay
    essential = ['biomass', 'glucose']
    useful = ['DO', 'pH', 'temperature']

    essential_count = sum(1 for v in essential if v in available_variables)
    useful_count = sum(1 for v in useful if v in available_variables)

    if essential_count == 0:
        return 0.0

    score = (essential_count / len(essential)) * 0.6
    score += (useful_count / len(useful)) * 0.4

    return score * WEIGHTS['replay']


def score_dataset(mapped_result):
    """
    Compute overall quality score for a dataset.

    Args:
        mapped_result: Output from dataset_mapper.map_dataset()

    Returns:
        dict: {total_score, breakdown, grade}
    """
    df = mapped_result['dataframe']
    available = mapped_result.get('available_variables', [])
    name = mapped_result.get('dataset_name', 'unknown')

    coverage = score_coverage(available)
    completeness = score_completeness(df, available)
    resolution = score_resolution(df)
    length = score_length(df)
    replay = score_replay(available)

    total = coverage + completeness + resolution + length + replay

    # Grade
    if total >= 80:
        grade = 'A'
    elif total >= 60:
        grade = 'B'
    elif total >= 40:
        grade = 'C'
    elif total >= 20:
        grade = 'D'
    else:
        grade = 'F'

    return {
        'dataset_name': name,
        'total_score': round(total, 1),
        'grade': grade,
        'breakdown': {
            'coverage': round(coverage, 1),
            'completeness': round(completeness, 1),
            'resolution': round(resolution, 1),
            'length': round(length, 1),
            'replay': round(replay, 1),
        },
        'variables_found': available,
        'num_rows': len(df),
    }


def generate_quality_report(scores, output_path=None):
    """
    Generate quality report as CSV.

    Args:
        scores: List of score dicts from score_dataset()
        output_path: Where to save the CSV
    """
    if output_path is None:
        output_path = os.path.join(
            os.path.dirname(__file__), '..', 'dataset_quality_report.csv')

    rows = []
    for s in scores:
        row = {
            'dataset': s['dataset_name'],
            'total_score': s['total_score'],
            'grade': s['grade'],
            'rows': s['num_rows'],
            'variables': ', '.join(s['variables_found']),
        }
        row.update(s['breakdown'])
        rows.append(row)

    df = pd.DataFrame(rows)
    df = df.sort_values('total_score', ascending=False)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)

    print(f"\nQuality report saved: {output_path}")
    print(df.to_string(index=False))

    return df


if __name__ == "__main__":
    print("Testing quality scorer...")

    # Mock a mapped result
    mock_df = pd.DataFrame({
        'timestamp': np.arange(0, 50, 0.5),
        'biomass': np.random.rand(100) * 10,
        'glucose': np.random.rand(100) * 10,
        'DO': np.random.rand(100) * 100,
        'pH': 7.0 + np.random.randn(100) * 0.2,
    })

    mock_result = {
        'dataframe': mock_df,
        'available_variables': ['biomass', 'glucose', 'DO', 'pH'],
        'dataset_name': 'test_data',
    }

    score = score_dataset(mock_result)
    print(f"\nScore: {score['total_score']}/100 (Grade: {score['grade']})")
    for k, v in score['breakdown'].items():
        print(f"  {k}: {v}")
