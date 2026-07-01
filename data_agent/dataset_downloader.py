"""
Dataset Downloader - Download and Extract Bioreactor Data

Features:
- Download CSV, Excel, JSON, ZIP files
- Auto-extract ZIP archives
- Resume interrupted downloads
- Progress logging
"""

import os
import requests
import zipfile
import shutil
import time
import json
import hashlib


RAW_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def download_file(url, dest_path, resume=True, timeout=60):
    """
    Download a file with optional resume support.

    Args:
        url: Source URL
        dest_path: Local destination path
        resume: Try to resume partial downloads
        timeout: Request timeout in seconds

    Returns:
        bool: True if download succeeded
    """
    ensure_dir(os.path.dirname(dest_path))

    headers = {}
    mode = 'wb'
    existing_size = 0

    if resume and os.path.exists(dest_path):
        existing_size = os.path.getsize(dest_path)
        headers['Range'] = f'bytes={existing_size}-'
        mode = 'ab'

    try:
        resp = requests.get(url, headers=headers, stream=True, timeout=timeout)

        if resp.status_code == 416:
            # Range not satisfiable = file already complete
            print(f"  Already downloaded: {os.path.basename(dest_path)}")
            return True

        if resp.status_code not in (200, 206):
            print(f"  HTTP {resp.status_code}: {url}")
            return False

        total = int(resp.headers.get('content-length', 0)) + existing_size

        with open(dest_path, mode) as f:
            downloaded = existing_size
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)

        print(f"  Downloaded: {os.path.basename(dest_path)} "
              f"({downloaded / 1024:.0f} KB)")
        return True

    except Exception as e:
        print(f"  Download error: {e}")
        return False


def extract_zip(zip_path, extract_to=None):
    """
    Extract ZIP archive.

    Returns:
        list: Paths of extracted files
    """
    if extract_to is None:
        extract_to = os.path.dirname(zip_path)

    extracted = []
    try:
        with zipfile.ZipFile(zip_path, 'r') as z:
            z.extractall(extract_to)
            extracted = [os.path.join(extract_to, name)
                        for name in z.namelist()]
            print(f"  Extracted {len(extracted)} files from {os.path.basename(zip_path)}")
    except Exception as e:
        print(f"  Extract error: {e}")

    return extracted


def url_to_filename(url):
    """Generate a safe filename from URL."""
    # Use hash for uniqueness + original extension
    ext = ''
    for e in ['.csv', '.xlsx', '.xls', '.json', '.zip', '.tsv']:
        if e in url.lower():
            ext = e
            break
    if not ext:
        ext = '.dat'

    url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
    base = url.split('/')[-1].split('?')[0][:50]
    # Clean filename
    base = ''.join(c if c.isalnum() or c in '._-' else '_' for c in base)
    if not base:
        base = 'dataset'

    return f"{base}_{url_hash}{ext}" if ext not in base else f"{base}_{url_hash}"


def download_dataset(url, dataset_name=None, source='unknown'):
    """
    Download a single dataset (file or set of files).

    Args:
        url: Download URL
        dataset_name: Name for organizing files
        source: Source platform name

    Returns:
        dict: {success, local_path, files}
    """
    if dataset_name is None:
        dataset_name = url_to_filename(url)

    dest_dir = os.path.join(RAW_DIR, source)
    ensure_dir(dest_dir)

    filename = url_to_filename(url)
    local_path = os.path.join(dest_dir, filename)

    success = download_file(url, local_path)

    files = [local_path]

    # Auto-extract ZIP
    if success and local_path.endswith('.zip'):
        extracted = extract_zip(local_path, dest_dir)
        files.extend(extracted)

    return {
        'success': success,
        'local_path': local_path,
        'files': files,
        'source': source,
        'url': url,
    }


def download_zenodo_record(record_info):
    """
    Download files from a Zenodo record.
    Fetches file list via API and downloads data files.
    """
    results = []
    title = record_info.get('title', 'unknown')

    # Always fetch fresh file list from API
    rec_url = record_info.get('url', '')
    rec_id = rec_url.split('/')[-1] if rec_url else ''
    if not rec_id:
        return results

    file_entries = []
    try:
        api_url = f"https://zenodo.org/api/records/{rec_id}"
        resp = requests.get(api_url, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            for f in data.get('files', []):
                fname = f.get('key', '')
                link = f.get('links', {}).get('self', '')
                if link:
                    file_entries.append({'name': fname, 'url': link})
    except Exception as e:
        print(f"  Error fetching Zenodo record {rec_id}: {e}")
        return results

    # Filter for data files by filename (not URL path)
    DATA_EXTS = {'.csv', '.xlsx', '.xls', '.json', '.zip', '.tsv', '.txt',
                 '.dat', '.mat', '.h5', '.hdf5', '.parquet'}

    for entry in file_entries:
        fname_lower = entry['name'].lower()
        ext = os.path.splitext(fname_lower)[1]
        if ext in DATA_EXTS:
            print(f"  [Zenodo] Downloading: {entry['name']}")
            result = download_dataset(entry['url'],
                                       dataset_name=title, source='zenodo')
            results.append(result)
            time.sleep(1)

    return results


def search_github_repo_files(repo_full_name, max_files=5):
    """
    Search a GitHub repo for CSV/data files via API.
    Returns list of raw download URLs.
    """
    urls = []
    try:
        # Search repo contents for data files
        api_url = f"https://api.github.com/search/code"
        headers = {'Accept': 'application/vnd.github.v3+json'}
        token = os.environ.get('GITHUB_TOKEN')
        if token:
            headers['Authorization'] = f'token {token}'

        params = {
            'q': f'extension:csv repo:{repo_full_name}',
            'per_page': max_files,
        }
        resp = requests.get(api_url, params=params, headers=headers, timeout=15)

        if resp.status_code == 200:
            for item in resp.json().get('items', []):
                path = item.get('path', '')
                # Construct raw download URL
                raw_url = (f"https://raw.githubusercontent.com/"
                          f"{repo_full_name}/main/{path}")
                urls.append({'name': os.path.basename(path), 'url': raw_url})
        time.sleep(2)  # Rate limit

    except Exception as e:
        print(f"  [GitHub] Error searching {repo_full_name}: {e}")

    return urls


def download_from_search_results(search_results, max_downloads=20):
    """
    Download datasets from search results.
    Handles both Zenodo records and GitHub repos.
    """
    print("=" * 60)
    print("DOWNLOADING DATASETS")
    print("=" * 60)

    all_downloads = []
    count = 0

    for result in search_results:
        if count >= max_downloads:
            break

        source = result.get('source', 'unknown')

        if source == 'zenodo':
            downloads = download_zenodo_record(result)
            all_downloads.extend(downloads)
            count += len(downloads)

        elif source == 'github':
            # Search repo for CSV files
            repo_name = result.get('title', '')
            if repo_name:
                print(f"\n  [GitHub] Searching {repo_name} for data files...")
                file_urls = search_github_repo_files(repo_name, max_files=3)
                for entry in file_urls:
                    if count >= max_downloads:
                        break
                    print(f"  [GitHub] Downloading: {entry['name']}")
                    dl = download_dataset(entry['url'],
                                          dataset_name=repo_name,
                                          source='github')
                    all_downloads.append(dl)
                    count += 1
                    time.sleep(1)

    successful = sum(1 for d in all_downloads if d['success'])
    print(f"\nDownloaded: {successful}/{len(all_downloads)} files")

    return all_downloads


def list_raw_files():
    """List all files in data/raw/."""
    files = []
    if not os.path.exists(RAW_DIR):
        return files

    for root, dirs, filenames in os.walk(RAW_DIR):
        for fn in filenames:
            path = os.path.join(root, fn)
            ext = os.path.splitext(fn)[1].lower()
            if ext in ['.csv', '.xlsx', '.xls', '.json', '.tsv', '.txt']:
                files.append({
                    'path': path,
                    'name': fn,
                    'ext': ext,
                    'size': os.path.getsize(path),
                })

    return files


if __name__ == "__main__":
    print("Testing downloader...")

    # Test with a known open dataset (UCI Yeast)
    test_url = ("https://archive.ics.uci.edu/ml/machine-learning-databases/"
                "00222/bank.zip")
    result = download_dataset(test_url, source='test')
    print(f"Result: {result['success']}")

    print("\nRaw files:")
    for f in list_raw_files():
        print(f"  {f['name']} ({f['size']/1024:.0f} KB)")
