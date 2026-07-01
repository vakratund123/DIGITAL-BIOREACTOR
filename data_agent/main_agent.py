"""
Main Agent - Bioreactor Dataset Collection Pipeline

This is the entry point that runs the full pipeline:
1. Search public APIs for bioreactor datasets
2. Download candidate datasets
3. Parse and auto-detect columns
4. Clean and preprocess
5. Map to standard simulator variables
6. Generate catalog and quality report

Usage:
    python data_agent/main_agent.py
"""

import os
import sys
import time

# Add parent dir to path
sys.path.insert(0, os.path.dirname(__file__))

from dataset_search import search_all, save_search_results
from dataset_downloader import download_from_search_results, list_raw_files
from dataset_parser import parse_dataset, parse_all_raw_files
from dataset_cleaner import clean_dataset
from dataset_mapper import map_dataset, save_processed, estimate_kinetics
from dataset_catalog import (load_catalog, save_catalog, add_to_catalog,
                             from_mapped_result, list_catalog)
from dataset_quality import score_dataset, generate_quality_report


def run_pipeline(max_downloads=20, resample_step=5, skip_search=False,
                 skip_download=False):
    """
    Run the full dataset collection pipeline.

    Args:
        max_downloads: Max files to download per run
        resample_step: Target timestep in minutes
        skip_search: Skip API search (use existing raw files)
        skip_download: Skip downloading (use existing raw files)
    """
    print("=" * 70)
    print("BIOREACTOR DATASET COLLECTION AGENT")
    print("=" * 70)
    print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    catalog = load_catalog()

    # ============================================================
    # STEP 1: SEARCH
    # ============================================================
    if not skip_search:
        print("\n[1/6] SEARCHING PUBLIC DATABASES...")
        print("-" * 50)

        search_results = search_all(max_per_source=30)
        save_search_results(search_results)

        print(f"\nFound {len(search_results)} dataset candidates")
    else:
        print("\n[1/6] Skipping search (using existing files)")
        search_results = []

    # ============================================================
    # STEP 2: DOWNLOAD
    # ============================================================
    if not skip_download and search_results:
        print("\n[2/6] DOWNLOADING DATASETS...")
        print("-" * 50)

        downloads = download_from_search_results(
            search_results, max_downloads=max_downloads)

        successful = sum(1 for d in downloads if d['success'])
        print(f"\nDownloaded {successful} files")
    else:
        print("\n[2/6] Skipping download")

    # ============================================================
    # STEP 3: PARSE
    # ============================================================
    print("\n[3/6] PARSING RAW FILES...")
    print("-" * 50)

    raw_files = list_raw_files()
    print(f"Found {len(raw_files)} raw data files")

    parsed_datasets = []
    for f in raw_files:
        result = parse_dataset(f['path'])
        if result and len(result.get('column_mapping', {})) >= 2:
            parsed_datasets.append(result)

    print(f"\nSuccessfully parsed: {len(parsed_datasets)} datasets")

    # ============================================================
    # STEP 4: CLEAN
    # ============================================================
    print("\n[4/6] CLEANING DATASETS...")
    print("-" * 50)

    cleaned_datasets = []
    for parsed in parsed_datasets:
        try:
            cleaned = clean_dataset(parsed, resample_step=resample_step)
            cleaned_datasets.append(cleaned)
        except Exception as e:
            print(f"  Error cleaning: {e}")

    print(f"\nCleaned: {len(cleaned_datasets)} datasets")

    # ============================================================
    # STEP 5: MAP & SAVE
    # ============================================================
    print("\n[5/6] MAPPING TO STANDARD FORMAT...")
    print("-" * 50)

    mapped_datasets = []
    for cleaned in cleaned_datasets:
        try:
            mapped = map_dataset(cleaned)
            save_processed(mapped)
            mapped_datasets.append(mapped)

            # Estimate kinetics
            kinetics = estimate_kinetics(mapped['dataframe'])

            # Add to catalog
            entry = from_mapped_result(mapped)
            catalog = add_to_catalog(catalog, entry)

        except Exception as e:
            print(f"  Error mapping: {e}")

    print(f"\nMapped: {len(mapped_datasets)} datasets")

    # ============================================================
    # STEP 6: QUALITY & CATALOG
    # ============================================================
    print("\n[6/6] SCORING & CATALOGING...")
    print("-" * 50)

    scores = []
    for mapped in mapped_datasets:
        try:
            score = score_dataset(mapped)
            scores.append(score)

            # Update catalog with quality score
            for ds in catalog['datasets']:
                if ds['name'] == mapped['dataset_name']:
                    ds['quality_score'] = score['total_score']

            print(f"  {score['dataset_name']}: "
                  f"{score['total_score']}/100 ({score['grade']})")
        except Exception as e:
            print(f"  Error scoring: {e}")

    # Generate reports
    if scores:
        generate_quality_report(scores)

    save_catalog(catalog)
    list_catalog(catalog)

    # ============================================================
    # SUMMARY
    # ============================================================
    print(f"\n{'='*70}")
    print("PIPELINE COMPLETE")
    print(f"{'='*70}")
    print(f"Raw files found:     {len(raw_files)}")
    print(f"Parsed successfully: {len(parsed_datasets)}")
    print(f"Cleaned:             {len(cleaned_datasets)}")
    print(f"Mapped & saved:      {len(mapped_datasets)}")
    print(f"Quality scored:      {len(scores)}")

    if scores:
        best = max(scores, key=lambda s: s['total_score'])
        print(f"\nBest dataset: {best['dataset_name']} "
              f"({best['total_score']}/100, Grade {best['grade']})")

    print(f"\nOutput files:")
    print(f"  datasets_catalog.json")
    print(f"  dataset_quality_report.csv")
    print(f"  data/processed/*.csv")

    return {
        'raw_files': len(raw_files),
        'parsed': len(parsed_datasets),
        'cleaned': len(cleaned_datasets),
        'mapped': len(mapped_datasets),
        'scores': scores,
        'catalog': catalog,
    }


def run_local_only(resample_step=5):
    """
    Run pipeline on existing local files only (no API calls).
    Useful for processing manually downloaded datasets.
    """
    return run_pipeline(skip_search=True, skip_download=True, 
                        resample_step=resample_step)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Bioreactor Dataset Agent')
    parser.add_argument('--local', action='store_true',
                       help='Process local files only (no API search)')
    parser.add_argument('--max-downloads', type=int, default=20,
                       help='Max files to download')
    parser.add_argument('--resample', type=int, default=5,
                       help='Resample timestep (minutes)')

    args = parser.parse_args()

    if args.local:
        run_local_only(resample_step=args.resample)
    else:
        run_pipeline(
            max_downloads=args.max_downloads,
            resample_step=args.resample,
        )
