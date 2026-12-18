"""
Helper script to download the official AI4I 2020 Predictive Maintenance Dataset
from the UCI Machine Learning Repository into datasets/raw/.
"""

from pathlib import Path
import urllib.request
import zipfile

UCI_AI4I_URL = "https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip"


def main():
    root = Path(__file__).resolve().parent.parent
    raw_dir = root / "datasets" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    zip_path = raw_dir / "ai4i_2020.zip"

    print(f"Downloading official AI4I 2020 dataset from {UCI_AI4I_URL}...")
    urllib.request.urlretrieve(UCI_AI4I_URL, zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(raw_dir)
    print(f"Extracted official dataset to {raw_dir}")


if __name__ == "__main__":
    main()
