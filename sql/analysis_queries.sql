-- ================================================================
-- Irish Property Price Analysis - SQL queries
-- Database: property_prices.db (SQLite), built by scripts/clean_ppr.py
-- Table: sales (one row per transaction)
-- ================================================================

-- 1. Median price by county and year
--    SQLite has no MEDIAN() function, so this uses window functions
WITH ranked AS (
    SELECT
        county,
        sale_year,
        price,
        ROW_NUMBER() OVER (PARTITION BY county, sale_year ORDER BY price) AS rn,
        COUNT(*)    OVER (PARTITION BY county, sale_year)                 AS cnt
    FROM sales
    WHERE include_in_price_analysis = 1
)
SELECT county, sale_year, ROUND(AVG(price), 0) AS median_price
FROM ranked
WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
GROUP BY county, sale_year
ORDER BY county, sale_year;


-- 2. Year-over-year price growth by county (self-join on the median CTE)
WITH ranked AS (
    SELECT county, sale_year, price,
        ROW_NUMBER() OVER (PARTITION BY county, sale_year ORDER BY price) AS rn,
        COUNT(*)    OVER (PARTITION BY county, sale_year)                 AS cnt
    FROM sales WHERE include_in_price_analysis = 1
),
medians AS (
    SELECT county, sale_year, AVG(price) AS median_price
    FROM ranked
    WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
    GROUP BY county, sale_year
)
SELECT
    county,
    sale_year,
    ROUND(median_price, 0) AS median_price,
    ROUND(100.0 * (median_price / LAG(median_price)
        OVER (PARTITION BY county ORDER BY sale_year) - 1), 1) AS yoy_growth_pct
FROM medians
ORDER BY county, sale_year;


-- 3. Transaction volume and total market value by province
SELECT
    province,
    sale_year,
    COUNT(*)                        AS transactions,
    ROUND(SUM(price) / 1e6, 1)      AS market_value_millions,
    ROUND(AVG(price), 0)            AS mean_price
FROM sales
WHERE include_in_price_analysis = 1
GROUP BY province, sale_year
ORDER BY province, sale_year;


-- 4. Dublin's share of the national market by year
SELECT
    sale_year,
    COUNT(*) AS total_sales,
    SUM(CASE WHEN county = 'Dublin' THEN 1 ELSE 0 END) AS dublin_sales,
    ROUND(100.0 * SUM(CASE WHEN county = 'Dublin' THEN 1 ELSE 0 END)
          / COUNT(*), 1) AS dublin_share_pct,
    ROUND(100.0 * SUM(CASE WHEN county = 'Dublin' THEN price ELSE 0 END)
          / SUM(price), 1) AS dublin_value_share_pct
FROM sales
WHERE include_in_price_analysis = 1
GROUP BY sale_year;


-- 5. New build vs second-hand: volume and median by year
WITH ranked AS (
    SELECT is_new_build, sale_year, price,
        ROW_NUMBER() OVER (PARTITION BY is_new_build, sale_year ORDER BY price) AS rn,
        COUNT(*)    OVER (PARTITION BY is_new_build, sale_year)                 AS cnt
    FROM sales WHERE include_in_price_analysis = 1
)
SELECT
    sale_year,
    CASE is_new_build WHEN 1 THEN 'New build' ELSE 'Second-hand' END AS property_type,
    MAX(cnt) AS transactions,
    ROUND(AVG(CASE WHEN rn IN ((cnt+1)/2, (cnt+2)/2) THEN price END), 0) AS median_price
FROM ranked
GROUP BY sale_year, is_new_build
ORDER BY sale_year, is_new_build;


-- 6. Price banding: where does the market sit?
SELECT
    sale_year,
    CASE
        WHEN price < 150000 THEN 'a. < 150k'
        WHEN price < 250000 THEN 'b. 150-250k'
        WHEN price < 400000 THEN 'c. 250-400k'
        WHEN price < 600000 THEN 'd. 400-600k'
        ELSE 'e. 600k+'
    END AS price_band,
    COUNT(*) AS sales,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY sale_year), 1) AS pct
FROM sales
WHERE include_in_price_analysis = 1
GROUP BY sale_year, price_band
ORDER BY sale_year, price_band;


-- 7. Quarterly seasonality of transactions
SELECT
    SUBSTR(sale_quarter, -2) AS quarter,
    COUNT(*) AS transactions,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM sales
        WHERE include_in_price_analysis = 1 AND sale_year < 2026), 1) AS pct_of_all
FROM sales
WHERE include_in_price_analysis = 1
  AND sale_year < 2026        -- exclude the partial year
GROUP BY quarter
ORDER BY quarter;


-- 8. Eircode coverage: data quality check by county
SELECT
    county,
    COUNT(*) AS sales,
    ROUND(100.0 * SUM(has_eircode) / COUNT(*), 1) AS eircode_coverage_pct
FROM sales
GROUP BY county
ORDER BY eircode_coverage_pct ASC
LIMIT 10;


-- 9. Top 10 most expensive sales on record (excluded from medians,
--    interesting on their own)
SELECT sale_date, address, county, ROUND(price, 0) AS price
FROM sales
ORDER BY price DESC
LIMIT 10;


-- 10. Non-market-price sales share (family transfers etc.) by county
SELECT
    county,
    COUNT(*) AS total_sales,
    SUM(not_full_market_price) AS non_market_sales,
    ROUND(100.0 * SUM(not_full_market_price) / COUNT(*), 2) AS non_market_pct
FROM sales
GROUP BY county
ORDER BY non_market_pct DESC
LIMIT 10;
