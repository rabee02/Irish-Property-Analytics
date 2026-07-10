# Power BI dashboard build guide

Connect to `data/processed/ppr_clean.csv` (Get Data → Text/CSV). One flat
table is fine here; add a date table for time intelligence.

## 1. Setup

In Power Query, set types: `sale_date` as Date, `price` as Decimal,
`is_new_build` / `not_full_market_price` / `include_in_price_analysis`
as True/False. Then Close & Apply and create the date table:

```
DimDate = CALENDAR(MIN(sales[sale_date]), MAX(sales[sale_date]))
```

Add Year = YEAR([Date]), MonthNum = MONTH([Date]),
Month = FORMAT([Date], "MMM"), Quarter = "Q" & QUARTER([Date]).
Sort Month by MonthNum, mark as date table, relate DimDate[Date] →
sales[sale_date].

## 2. DAX measures

```
Sales Count = CALCULATE(COUNTROWS(sales), sales[include_in_price_analysis] = TRUE)

Median Price = CALCULATE(MEDIAN(sales[price]), sales[include_in_price_analysis] = TRUE)

Market Value = CALCULATE(SUM(sales[price]), sales[include_in_price_analysis] = TRUE)

Median Price PY = CALCULATE([Median Price], SAMEPERIODLASTYEAR(DimDate[Date]))

YoY Growth % = DIVIDE([Median Price] - [Median Price PY], [Median Price PY])

Dublin Median = CALCULATE([Median Price], sales[county] = "Dublin")

Rest of Ireland Median = CALCULATE([Median Price], sales[county] <> "Dublin")

Dublin Premium % = DIVIDE([Dublin Median] - [Rest of Ireland Median], [Rest of Ireland Median])

New Build Share = DIVIDE(
    CALCULATE([Sales Count], sales[is_new_build] = TRUE),
    [Sales Count])

Eircode Coverage % = AVERAGE(sales[has_eircode])
```

## 3. Report pages

**Page 1 – Market overview**
- Cards: Median Price, YoY Growth %, Sales Count, Market Value
- Line chart: Median Price by month
- Filled map (or bar): Median Price by county — Ireland county maps work
  with the built-in map visual if you set county as Category "County"
  and add ", Ireland" via a calculated column
- Slicers: year, county, new build

**Page 2 – Regional deep dive**
- Bar: Median Price by county, sorted, Dublin conditionally coloured
- Line: Dublin Premium % over time
- 100% stacked column: price bands by year

**Page 3 – Market composition**
- Column: New Build Share by county
- Line: sales volume by month (shows Q4 spike)
- Table: data quality (Eircode Coverage % by county)

Save as `powerbi/property_dashboard.pbix`, screenshot each page into
`powerbi/screenshots/`, and reference them in the README.
