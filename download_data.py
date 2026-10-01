"""
Script to download and extract the MovieLens 100K dataset into the data/ml-100k directory.
Source: GroupLens Research (https://grouplens.org/datasets/movielens/100k/)
"""

import os
import sys
import zipfile
import time
from pathlib import Path
import requests

MOVIELENS_100K_URLS = [
    "https://files.grouplens.org/datasets/movielens/ml-100k.zip",
    "https://raw.githubusercontent.com/ml-100k/movielens-100k/master/ml-100k.zip" # Fallback mirror
]

def download_and_extract_movielens(target_dir: Path | str | None = None) -> Path:
    """
    Downloads and extracts the MovieLens 100K dataset into data/ml-100k.

    Args:
        target_dir: Target directory path for extraction. Defaults to data/ml-100k.

    Returns:
        Path to the extracted dataset directory containing u.data, u.item, etc.
    """
    base_dir = Path(__file__).resolve().parent
    if target_dir is None:
        target_dir = base_dir / "data" / "ml-100k"
    else:
        target_dir = Path(target_dir)

    target_dir.mkdir(parents=True, exist_ok=True)
    
    # Check if already extracted
    expected_files = ["u.data", "u.item", "u.user", "u.genre"]
    all_exist = all((target_dir / f).exists() for f in expected_files)
    if all_exist:
        print(f"[INFO] MovieLens 100K dataset already exists in {target_dir}")
        return target_dir

    zip_path = target_dir.parent / "ml-100k.zip"
    
    downloaded = False
    for url in MOVIELENS_100K_URLS:
        print(f"[INFO] Attempting download from {url}...")
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            response = requests.get(url, headers=headers, stream=True, timeout=30)
            if response.status_code == 200:
                with open(zip_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=65536):
                        if chunk:
                            f.write(chunk)
                downloaded = True
                print(f"[INFO] Downloaded {zip_path.stat().st_size} bytes.")
                break
        except Exception as e:
            print(f"[WARNING] Failed downloading from {url}: {e}")
            time.sleep(1)

    if not downloaded or not zip_path.exists() or zip_path.stat().st_size < 1000:
        raise RuntimeError("Failed to download MovieLens 100K dataset.")

    print(f"[INFO] Extracting {zip_path} into {target_dir}...")
    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        for member in zip_ref.namelist():
            filename = os.path.basename(member)
            if not filename:
                continue
            source = zip_ref.open(member)
            target = open(target_dir / filename, "wb")
            with source, target:
                target.write(source.read())

    if zip_path.exists():
        zip_path.unlink()

    print(f"[SUCCESS] MovieLens 100K extracted to {target_dir}")
    return target_dir

if __name__ == "__main__":
    download_and_extract_movielens()
