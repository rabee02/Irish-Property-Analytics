"""
Generates a sample dataset in the exact format of the Irish Residential
Property Price Register (PPR) export, so the cleaning pipeline and analysis
can be developed and demoed without the full 700k-row download.

The real file can be fetched with scripts/download_data.py - the cleaning
script works on either one unchanged.

Format quirks reproduced from the real PPR export:
- windows-1252 encoding
- prices as text: "€315,000.00"
- dates as DD/MM/YYYY
- addresses in inconsistent casing
- "Not Full Market Price" and "VAT Exclusive" as Yes/No text
- occasional duplicate rows
"""

import numpy as np
import pandas as pd
from pathlib import Path

np.random.seed(7)

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

N = 30_000

# county -> (share of sales, log-median price 2021, yearly growth)
COUNTIES = {
    "Dublin":    (0.30, 430_000, 0.055),
    "Cork":      (0.11, 295_000, 0.050),
    "Kildare":   (0.06, 330_000, 0.052),
    "Galway":    (0.055, 280_000, 0.048),
    "Meath":     (0.05, 315_000, 0.053),
    "Limerick":  (0.04, 235_000, 0.060),
    "Wicklow":   (0.035, 400_000, 0.045),
    "Wexford":   (0.032, 230_000, 0.058),
    "Louth":     (0.03, 250_000, 0.055),
    "Kerry":     (0.028, 220_000, 0.050),
    "Tipperary": (0.027, 195_000, 0.052),
    "Waterford": (0.026, 225_000, 0.056),
    "Donegal":   (0.025, 170_000, 0.048),
    "Clare":     (0.024, 220_000, 0.050),
    "Mayo":      (0.022, 175_000, 0.045),
    "Westmeath": (0.021, 235_000, 0.050),
    "Laois":     (0.02, 230_000, 0.055),
    "Kilkenny":  (0.02, 245_000, 0.048),
    "Offaly":    (0.018, 210_000, 0.050),
    "Cavan":     (0.017, 175_000, 0.047),
    "Sligo":     (0.016, 195_000, 0.046),
    "Roscommon": (0.015, 160_000, 0.044),
    "Carlow":    (0.015, 235_000, 0.050),
    "Monaghan":  (0.014, 185_000, 0.045),
    "Longford":  (0.012, 150_000, 0.048),
    "Leitrim":   (0.012, 150_000, 0.042),
}

names = list(COUNTIES.keys())
shares = np.array([v[0] for v in COUNTIES.values()])
shares = shares / shares.sum()

county = np.random.choice(names, N, p=shares)

# sale dates: Jan 2021 - Jun 2026, more sales in recent years and in Q4
start = pd.Timestamp("2021-01-01")
days_range = (pd.Timestamp("2026-06-30") - start).days
day_weights = np.linspace(0.8, 1.3, days_range)
day_weights /= day_weights.sum()
sale_dates = start + pd.to_timedelta(
    np.random.choice(days_range, N, p=day_weights), unit="D")

streets = ["Main Street", "Church Road", "The Green", "Castle Avenue", "Mill Lane",
           "Abbey Court", "Oak Drive", "River View", "St. Patricks Terrace",
           "Ashfield Park", "Woodlands", "Harbour Road", "College Green",
           "Sycamore Close", "Meadow Grove", "The Willows", "Station Road"]
towns = {c: [f"{c} Town", f"Bally{c[:4].lower()}", f"{c} Rural"] for c in names}
towns["Dublin"] = ["Dublin 4", "Dublin 15", "Dublin 8", "Swords", "Tallaght",
                   "Blanchardstown", "Dun Laoghaire", "Clontarf", "Rathmines"]
towns["Cork"] = ["Cork City", "Douglas", "Ballincollig", "Midleton", "Carrigaline"]

rows = []
for i in range(N):
    c = county[i]
    d = sale_dates[i]
    share, base, growth = COUNTIES[c]

    years_elapsed = (d - start).days / 365.25
    is_new = np.random.rand() < (0.28 if c in ("Dublin", "Kildare", "Meath", "Cork") else 0.15)

    median = base * (1 + growth) ** years_elapsed * (1.12 if is_new else 1.0)
    price = np.random.lognormal(np.log(median), 0.38)
    price = round(max(25_000, min(price, 4_000_000)), -3) + np.random.choice([0, 0, 500])

    addr_num = np.random.randint(1, 250)
    street = np.random.choice(streets)
    town = np.random.choice(towns[c])
    address = f"{addr_num} {street}, {town}, Co. {c}" if c not in ("Dublin", "Cork") \
        else f"{addr_num} {street}, {town}"
    if np.random.rand() < 0.25:
        address = address.upper()

    not_fmp = "Yes" if np.random.rand() < 0.04 else "No"
    vat_excl = "Yes" if (is_new and np.random.rand() < 0.9) else "No"
    desc = "New Dwelling house /Apartment" if is_new else "Second-Hand Dwelling house /Apartment"

    size_desc = ""
    if is_new and np.random.rand() < 0.7:
        size_desc = np.random.choice([
            "greater than or equal to 38 sq metres and less than 125 sq metres",
            "greater than 125 sq metres",
            "less than 38 sq metres"], p=[0.75, 0.2, 0.05])

    eircode = "" if np.random.rand() < 0.55 else \
        f"{np.random.choice(['D04','D15','T12','H91','V94','X91','A94','K67'])} " \
        f"{np.random.choice(list('ACDEFHKNPRTVWXY'))}{np.random.randint(1,10)}" \
        f"{np.random.choice(list('ACDEFHKNPRTVWXY'))}{np.random.randint(1,10)}"

    rows.append({
        "Date of Sale (dd/mm/yyyy)": d.strftime("%d/%m/%Y"),
        "Address": address,
        "County": c,
        "Eircode": eircode,
        "Price (\u20ac)": f"\u20ac{price:,.2f}",
        "Not Full Market Price": not_fmp,
        "VAT Exclusive": vat_excl,
        "Description of Property": desc,
        "Property Size Description": size_desc,
    })

df = pd.DataFrame(rows)
# real PPR export contains duplicates
df = pd.concat([df, df.sample(300, random_state=3)]).sample(frac=1, random_state=4)

out = RAW_DIR / "ppr_sample.csv"
df.to_csv(out, index=False, encoding="windows-1252")
print(f"Wrote {len(df):,} rows to {out} (windows-1252, PPR export format)")
