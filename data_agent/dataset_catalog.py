"""
Dataset Catalog - Registry of All Discovered and Processed Datasets

Maintains a JSON catalog with metadata for each dataset:
- Name, source, organism, reactor type
- Variables available
- Sampling rate, data quality
- File paths
"""

import os
import json
from datetime import datetime


CATALOG_PATH = os.path.join(os.path.dirname(__file__), '..', 'datasets_catalog.json')


def create_entry(dataset_name, source='unknown', source_url='',
                 organism='unknown', reactor_type='unknown',
                 available_variables=None, num_rows=0,
                 sampling_rate_min=5, raw_path='', processed_path='',
                 quality_score=0.0, notes=''):
    """Create a catalog entry dict."""
    return {
        'name': dataset_name,
        'source': source,
        'source_url': source_url,
        'organism': organism,
        'reactor_type': reactor_type,
        'variables': available_variables or [],
        'num_rows': num_rows,
        'sampling_rate_min': sampling_rate_min,
        'raw_path': raw_path,
        'processed_path': processed_path,
        'quality_score': quality_score,
        'notes': notes,
        'added_date': datetime.now().isoformat(),
    }


def load_catalog(path=None):
    """Load existing catalog or create empty one."""
    if path is None:
        path = CATALOG_PATH

    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'datasets': [], 'metadata': {'version': '1.0', 'count': 0}}


def save_catalog(catalog, path=None):
    """Save catalog to JSON."""
    if path is None:
        path = CATALOG_PATH

    catalog['metadata']['count'] = len(catalog['datasets'])
    catalog['metadata']['last_updated'] = datetime.now().isoformat()

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)

    print(f"Catalog saved: {path} ({catalog['metadata']['count']} datasets)")


def add_to_catalog(catalog, entry):
    """Add or update a dataset entry in the catalog."""
    # Check if already exists
    for i, existing in enumerate(catalog['datasets']):
        if existing['name'] == entry['name']:
            catalog['datasets'][i] = entry
            return catalog

    catalog['datasets'].append(entry)
    return catalog


def list_catalog(catalog):
    """Print catalog summary."""
    print(f"\n{'='*60}")
    print(f"DATASET CATALOG ({len(catalog['datasets'])} datasets)")
    print(f"{'='*60}")

    for ds in catalog['datasets']:
        vars_str = ', '.join(ds.get('variables', [])[:5])
        print(f"\n  {ds['name']}")
        print(f"    Source: {ds['source']} | "
              f"Organism: {ds.get('organism', '?')}")
        print(f"    Rows: {ds['num_rows']} | "
              f"Variables: {vars_str}")
        print(f"    Quality: {ds.get('quality_score', 0):.1f}/100")


def from_mapped_result(mapped_result, source_info=None):
    """Create catalog entry from a mapped dataset result."""
    info = source_info or {}
    return create_entry(
        dataset_name=mapped_result['dataset_name'],
        source=info.get('source', 'local'),
        source_url=info.get('url', ''),
        available_variables=mapped_result.get('available_variables', []),
        num_rows=mapped_result.get('num_rows', 0),
    )


if __name__ == "__main__":
    print("Testing catalog...")

    catalog = load_catalog()

    entry = create_entry(
        'test_fermentation',
        source='zenodo', source_url='https://zenodo.org/records/12345',
        organism='E. coli', reactor_type='fed-batch',
        available_variables=['biomass', 'glucose', 'DO', 'pH'],
        num_rows=500, quality_score=72.5,
    )

    catalog = add_to_catalog(catalog, entry)
    list_catalog(catalog)
    save_catalog(catalog)
