# Irish Residential Property Price Analysis

Analysis of Ireland's Property Price Register (PPR): every residential sale
declared for stamp duty since 2010, published by the PSRA. This project
covers cleaning the notoriously messy export, loading it into SQLite,
answering market questions in SQL and pandas, and a Power BI dashboard.

The repo ships with a 30,000-row sample generated in the exact PPR export
format so everything runs out of the box. `scripts/download_data.py` pulls
the real full register (~700k rows) and the same pipeline handles it
unchanged.

## Questions answered

- How have prices moved since 2021, nationally and county by county?
- How big is the Dublin premium over the rest of the country?
- Do new builds sell at a premium, and how much of that is location?
- When do sales actually close? (Q4, mostly)
- Where is the data weakest? (Eircode coverage varies a lot by county)

![County medians](charts/02_county_medians.png)

## Why the cleaning step matters

The raw PPR export is a well-known mess, and handling it properly is most
of the work:

- it's windows-1252 encoded, so a default UTF-8 read fails
- prices are text: `€315,000.00`
- dates come as DD/MM/YYYY
- address casing is inconsistent, Eircodes are missing for roughly half
  of records, and duplicates exist
- ~4% of records are declared below market price (family transfers etc.)
  and would distort any price statistics

`scripts/clean_ppr.py` fixes all of the above. Non-market sales and extreme
outliers are flagged with an `include_in_price_analysis` column rather than
deleted, so nothing is silently thrown away.

## Structure

```
irish-property-analytics/
├── data/raw/              # PPR-format sample (or the real download)
├── data/processed/        # cleaned output
├── scripts/
│   ├── generate_sample.py # builds the sample in real PPR format
│   ├── download_data.py   # fetches the full register from the PSRA
│   └── clean_ppr.py       # cleaning + load to SQLite
├── analysis/
│   └── property_analysis.ipynb   # EDA notebook (runs top to bottom)
├── sql/analysis_queries.sql      # 10 queries incl. median-via-window-functions
├── charts/                # PNGs exported by the notebook
├── powerbi/dashboard_guide.md    # model, DAX, page layout
└── property_prices.db     # SQLite database
```

## Run it

```bash
pip install -r requirements.txt
python scripts/generate_sample.py        # or download_data.py for real data
python scripts/clean_ppr.py
jupyter notebook analysis/property_analysis.ipynb
```

## A note on the SQL

SQLite has no MEDIAN() function. Query 1 in `sql/analysis_queries.sql`
computes it with ROW_NUMBER() and COUNT() window functions, handling both
odd and even row counts. Query 2 layers LAG() on top for year-over-year
growth. Means are avoided throughout because property prices are heavily
right-skewed.

## Known limitations

The PPR has no floor area for most records, no bedroom counts and no
property type beyond new vs second-hand, so per-square-metre or
like-for-like comparisons need other sources (CSO property price index,
daft.ie reports). The register also records the stamp-duty declared price,
which for VAT-exclusive new builds understates what the buyer paid by 13.5%.

## Stack

Python (pandas, numpy, matplotlib) · Jupyter · SQLite · SQL · Power BI
