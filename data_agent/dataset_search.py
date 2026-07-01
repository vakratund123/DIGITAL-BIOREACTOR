"""
Dataset Search Module - Discover Public Bioreactor Datasets

Searches multiple open APIs:
- GitHub (repository search, no key required)
- Zenodo (record search, no key required)
- Kaggle (dataset search, optional key)

Returns a list of dataset candidates with metadata.
"""

import requests
import json
import time
import os


# ================================================================
# SEARCH KEYWORDS
# ================================================================
SEARCH_QUERIES = [
    "bioreactor dataset",
    "fermentation dataset",
    "fed batch fermentation",
    "cell culture time series",
    "bioprocess dataset",
    "bioreactor CSV",
    "CHO cell culture data",
    "yeast fermentation data",
]


def search_github(queries=None, max_results_per_query=10):
    """
    Search GitHub for repositories containing bioreactor data.

    Uses GitHub Search API (unauthenticated: 10 requests/min).

    Returns:
        list of dicts: {url, source, title, description, stars}
    """
    if queries is None:
        queries = SEARCH_QUERIES

    results = []
    seen_urls = set()

    print("[GitHub] Searching repositories...")

    for query in queries:
        try:
            url = "https://api.github.com/search/repositories"
            params = {
                'q': query,
                'sort': 'stars',
                'order': 'desc',
                'per_page': max_results_per_query,
            }
            headers = {'Accept': 'application/vnd.github.v3+json'}

            # Use token if available
            token = os.environ.get('GITHUB_TOKEN')
            if token:
                headers['Authorization'] = f'token {token}'

            resp = requests.get(url, params=params, headers=headers, timeout=15)

            if resp.status_code == 200:
                data = resp.json()
                for item in data.get('items', []):
                    repo_url = item['html_url']
                    if repo_url not in seen_urls:
                        seen_urls.add(repo_url)
                        results.append({
                            'url': repo_url,
                            'source': 'github',
                            'title': item['full_name'],
                            'description': (item.get('description') or '')[:200],
                            'stars': item.get('stargazers_count', 0),
                            'query': query,
                        })
            elif resp.status_code == 403:
                print(f"  [GitHub] Rate limited. Pausing...")
                time.sleep(60)
            else:
                print(f"  [GitHub] HTTP {resp.status_code} for '{query}'")

            time.sleep(2)  # Rate limit courtesy

        except Exception as e:
            print(f"  [GitHub] Error searching '{query}': {e}")

    print(f"[GitHub] Found {len(results)} repositories")
    return results


def search_zenodo(queries=None, max_results_per_query=10):
    """
    Search Zenodo for open-access bioreactor datasets.

    Zenodo API is fully open, no key required.

    Returns:
        list of dicts: {url, source, title, description, doi}
    """
    if queries is None:
        queries = SEARCH_QUERIES

    results = []
    seen_ids = set()

    print("[Zenodo] Searching records...")

    for query in queries:
        try:
            url = "https://zenodo.org/api/records"
            params = {
                'q': query,
                'type': 'dataset',
                'size': max_results_per_query,
                'sort': 'mostrecent',
                'access_right': 'open',
            }

            resp = requests.get(url, params=params, timeout=15)

            if resp.status_code == 200:
                data = resp.json()
                for hit in data.get('hits', {}).get('hits', []):
                    rec_id = hit['id']
                    if rec_id not in seen_ids:
                        seen_ids.add(rec_id)
                        # Get file URLs
                        files = hit.get('files', [])
                        file_urls = [f.get('links', {}).get('self', '') for f in files]
                        csv_files = [u for u in file_urls if u.endswith('.csv')]

                        results.append({
                            'url': f"https://zenodo.org/records/{rec_id}",
                            'source': 'zenodo',
                            'title': hit.get('metadata', {}).get('title', f'Record {rec_id}'),
                            'description': (hit.get('metadata', {}).get('description', '') or '')[:200],
                            'doi': hit.get('doi', ''),
                            'file_urls': file_urls[:5],
                            'csv_files': csv_files,
                            'query': query,
                        })

            time.sleep(1)

        except Exception as e:
            print(f"  [Zenodo] Error searching '{query}': {e}")

    print(f"[Zenodo] Found {len(results)} records")
    return results


def search_kaggle(queries=None, max_results_per_query=5):
    """
    Search Kaggle for bioreactor/fermentation datasets.

    Requires ~/.kaggle/kaggle.json or KAGGLE_USERNAME + KAGGLE_KEY env vars.
    Returns empty list if Kaggle API is not available.

    Returns:
        list of dicts: {url, source, title, description, size}
    """
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
        api = KaggleApi()
        api.authenticate()
    except Exception:
        print("[Kaggle] API not available (no credentials). Skipping.")
        return []

    if queries is None:
        queries = SEARCH_QUERIES[:4]

    results = []
    seen = set()

    print("[Kaggle] Searching datasets...")

    for query in queries:
        try:
            datasets = api.dataset_list(search=query, max_size=500000000)

            for ds in datasets[:max_results_per_query]:
                ref = ds.ref
                if ref not in seen:
                    seen.add(ref)
                    results.append({
                        'url': f"https://www.kaggle.com/datasets/{ref}",
                        'source': 'kaggle',
                        'title': ds.title,
                        'description': (ds.subtitle or '')[:200],
                        'size': ds.totalBytes,
                        'ref': ref,
                        'query': query,
                    })
        except Exception as e:
            print(f"  [Kaggle] Error: {e}")

    print(f"[Kaggle] Found {len(results)} datasets")
    return results


def search_all(max_per_source=30):
    """
    Run all searches and combine results.

    Returns:
        list of dicts: All dataset candidates
    """
    print("=" * 60)
    print("DATASET DISCOVERY")
    print("=" * 60)
    print()

    all_results = []

    # GitHub
    gh = search_github(max_results_per_query=5)
    all_results.extend(gh)

    # Zenodo
    zen = search_zenodo(max_results_per_query=5)
    all_results.extend(zen)

    # Kaggle (optional)
    kg = search_kaggle(max_results_per_query=3)
    all_results.extend(kg)

    print(f"\nTotal candidates: {len(all_results)}")
    print(f"  GitHub: {len(gh)}")
    print(f"  Zenodo: {len(zen)}")
    print(f"  Kaggle: {len(kg)}")

    return all_results


def save_search_results(results, filepath='data/search_results.json'):
    """Save search results to JSON."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSearch results saved to {filepath}")


if __name__ == "__main__":
    results = search_all()
    save_search_results(results)

    print("\nTop 10 results:")
    for i, r in enumerate(results[:10]):
        print(f"  {i+1}. [{r['source']}] {r['title']}")
        print(f"     {r['url']}")
