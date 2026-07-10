"""
Cleans the Property Price Register export and loads it into SQLite.

The PPR file is notoriously messy:
- windows-1252 encoded, not UTF-8
- prices stored as text like "€315,000.00"
- dates as DD/MM/YYYY
- inconsistent address casing, missing Eircodes, duplicate rows

Run on the sample:   python scripts/clean_ppr.py
Run on the full set: python scripts/clean_ppr.py --input data/raw/ppr_all.csv
"""

import argparse
import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = BASE / "data" / "raw" / "ppr_sample.csv"
PROCESSED = BASE / "data" / "processed"
DB_PATH = BASE / "property_prices.db"

LEINSTER = {"Dublin", "Kildare", "Meath", "Wicklow", "Wexford", "Louth",
            "Laois", "Offaly", "Westmeath", "Longford", "Kilkenny", "Carlow"}
MUNSTER = {"Cork", "Limerick", "Tipperary", "Waterford", "Kerry", "Clare"}
CONNACHT = {"Galway", "Mayo", "Roscommon", "Sligo", "Leitrim"}
# remaining counties (Cavan, Donegal, Monaghan) -> Ulster (RoI part)


def province(county: str) -> str:
    if county in LEINSTER:
        return "Leinster"
    if county in MUNSTER:
        return "Munster"
    if county in CONNACHT:
        return "Connacht"
    return "Ulster"


def clean(input_path: Path) -> pd.DataFrame:
    df = pd.read_csv(input_path, encoding="windows-1252")
    n_raw = len(df)

    df.columns = [
        "sale_date", "address", "county", "eircode", "price",
        "not_full_market_price", "vat_exclusive", "property_description",
        "size_description",
    ]

    # price: "€315,000.00" -> 315000.0
    df["price"] = (
        df["price"].astype(str)
        .str.replace("\u20ac", "", regex=False)
        .str.replace(",", "", regex=False)
        .astype(float)
    )

    df["sale_date"] = pd.to_datetime(df["sale_date"], format="%d/%m/%Y")

    # normalise flags and text fields
    df["not_full_market_price"] = df["not_full_market_price"].eq("Yes")
    df["vat_exclusive"] = df["vat_exclusive"].eq("Yes")
    df["is_new_build"] = df["property_description"].str.startswith("New")
    df["address"] = df["address"].str.title()
    df["eircode"] = df["eircode"].fillna("").str.strip()
    df["has_eircode"] = df["eircode"].ne("")

    # duplicates: same address, date and price is a re-submitted record
    before = len(df)
    df = df.drop_duplicates(subset=["address", "sale_date", "price"])
    print(f"[clean] removed {before - len(df)} duplicate records")

    # analysis flags rather than deletion, so the full data stays available:
    # non-market-price sales and extreme outliers get excluded from *price*
    # analysis but kept in the table
    lo, hi = df["price"].quantile([0.001, 0.999])
    df["include_in_price_analysis"] = (
        ~df["not_full_market_price"] & df["price"].between(lo, hi)
    )

    # derived columns
    df["sale_year"] = df["sale_date"].dt.year
    df["sale_month"] = df["sale_date"].dt.to_period("M").astype(str)
    df["sale_quarter"] = df["sale_date"].dt.to_period("Q").astype(str)
    df["province"] = df["county"].map(province)
    df["region"] = df["county"].where(df["county"] == "Dublin", "Rest of Ireland")

    print(f"[clean] {n_raw:,} raw rows -> {len(df):,} clean rows")
    return df


def load(df: pd.DataFrame):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED / "ppr_clean.csv", index=False)

    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("sales", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS ix_sales_county ON sales(county)")
        conn.execute("CREATE INDEX IF NOT EXISTS ix_sales_year ON sales(sale_year)")
    print(f"[load] wrote {PROCESSED / 'ppr_clean.csv'} and {DB_PATH.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    args = parser.parse_args()
    load(clean(args.input))
