"""
Downloads the full Residential Property Price Register from
propertypriceregister.ie (all years, all counties - roughly 700k rows).

Run:  python scripts/download_data.py

The cleaning pipeline (clean_ppr.py) works on this file or on the
generated sample without any changes.
"""

import zipfile
from io import BytesIO
from pathlib import Path

import requests

URL = ("https://www.propertypriceregister.ie/website/npsra/ppr/"
       "npsra-ppr.nsf/Downloads/PPR-ALL.zip/$FILE/PPR-ALL.zip")

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def main():
    print("Downloading PPR-ALL.zip (this can take a minute)...")
    resp = requests.get(URL, timeout=120, verify=False)  # site cert chain is incomplete
    resp.raise_for_status()

    with zipfile.ZipFile(BytesIO(resp.content)) as zf:
        name = zf.namelist()[0]
        zf.extract(name, RAW_DIR)
        extracted = RAW_DIR / name
        target = RAW_DIR / "ppr_all.csv"
        extracted.rename(target)

    size_mb = target.stat().st_size / 1e6
    print(f"Saved {target} ({size_mb:.1f} MB)")
    print("Now run: python scripts/clean_ppr.py --input data/raw/ppr_all.csv")


if __name__ == "__main__":
    main()
