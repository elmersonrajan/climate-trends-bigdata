-- =====================================================================
-- Tamil Nadu climate - Hive layer
--
-- Section A (DDL) is for a real Hadoop + Hive cluster and is skipped by
-- src/hive_queries_tn.py. Section B is plain HiveQL that runs unchanged
-- both in Hive and in Spark SQL; the local runner registers the cleaned
-- data under the same table names (tn_hourly, tn_monthly).
-- Each query in section B starts with a "-- name: <table>" marker.
-- =====================================================================

-- ---------------- Section A: DDL (Hive cluster only) -----------------
-- hdfs dfs -mkdir -p /climate/tn/raw
-- hdfs dfs -put data_tn/raw/*.csv /climate/tn/raw/
--
-- CREATE DATABASE IF NOT EXISTS tnclimate;
-- USE tnclimate;
--
-- -- One external table over every district file. The district is recovered
-- -- from the file name, which Hive exposes as INPUT__FILE__NAME.
-- CREATE EXTERNAL TABLE tn_hourly_raw (
--   ts STRING, temp DOUBLE, humidity DOUBLE, precip DOUBLE, wind DOUBLE)
-- ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
-- LOCATION '/climate/tn/raw';
--
-- CREATE TABLE tn_hourly STORED AS ORC AS
-- SELECT
--   regexp_extract(INPUT__FILE__NAME, '([^/]+)\\.csv$', 1) AS district,
--   temp, humidity, precip, wind,
--   CAST(substr(ts, 1, 4) AS INT)  AS year,
--   CAST(substr(ts, 6, 2) AS INT)  AS month,
--   CAST(substr(ts, 12, 2) AS INT) AS hour,
--   CAST(floor(CAST(substr(ts, 1, 4) AS INT) / 10) * 10 AS INT) AS decade
-- FROM tn_hourly_raw
-- WHERE ts RLIKE '^[0-9]{4}-'          -- drop the CSV metadata lines
--   AND temp IS NOT NULL AND NOT isnan(temp)
--   AND temp BETWEEN -20 AND 60;
--
-- CREATE TABLE tn_monthly STORED AS ORC AS
-- SELECT district, year, month, decade,
--        CASE WHEN month IN (12,1,2) THEN 'Winter'
--             WHEN month IN (3,4,5)  THEN 'Summer'
--             WHEN month IN (6,7,8)  THEN 'Southwest monsoon'
--             ELSE 'Northeast monsoon' END AS season,
--        AVG(temp) AS avg_temp, MIN(temp) AS min_temp, MAX(temp) AS max_temp,
--        SUM(precip) AS total_rain_mm, COUNT(*) AS hours
-- FROM tn_hourly
-- GROUP BY district, year, month, decade
-- HAVING COUNT(*) >= 672;

-- ---------------- Section B: analysis queries ------------------------

-- name: hive_tn_yearly_state
-- Statewide mean temperature and total rainfall per year, complete years only.
SELECT year,
       ROUND(AVG(avg_temp), 3)      AS avg_temp,
       ROUND(AVG(total_rain_mm) * 12, 1) AS avg_annual_rain_mm,
       COUNT(DISTINCT district)     AS districts
FROM tn_monthly
GROUP BY year
HAVING COUNT(DISTINCT month) = 12
ORDER BY year;

-- name: hive_tn_district_decade
-- Decadal mean temperature per district - the shape behind the heatmap.
SELECT district, decade,
       ROUND(AVG(avg_temp), 3) AS avg_temp,
       ROUND(SUM(total_rain_mm) / COUNT(DISTINCT year), 1) AS avg_annual_rain_mm,
       COUNT(*) AS months
FROM tn_monthly
GROUP BY district, decade
HAVING COUNT(*) >= 100
ORDER BY district, decade;

-- name: hive_tn_season_share
-- How much of each district's rain arrives in each season. Tamil Nadu is
-- unusual in India: most of it comes from the northeast monsoon.
SELECT district, season,
       ROUND(SUM(total_rain_mm), 0) AS season_rain_mm,
       ROUND(100 * SUM(total_rain_mm)
             / SUM(SUM(total_rain_mm)) OVER (PARTITION BY district), 1) AS pct_of_annual
FROM tn_monthly
GROUP BY district, season
ORDER BY district, season_rain_mm DESC;

-- name: hive_tn_hottest_months
-- The single hottest month on record for every district, and when it happened.
SELECT district, year, month, ROUND(avg_temp, 2) AS record_avg_temp,
       ROUND(max_temp, 1) AS hottest_hour
FROM (
  SELECT district, year, month, avg_temp, max_temp,
         ROW_NUMBER() OVER (PARTITION BY district ORDER BY avg_temp DESC) AS rn
  FROM tn_monthly
) ranked
WHERE rn = 1
ORDER BY record_avg_temp DESC;

-- name: hive_tn_records_per_decade
-- How many districts set their hottest month in each decade.
SELECT decade, COUNT(*) AS districts_with_record
FROM (
  SELECT district, decade,
         ROW_NUMBER() OVER (PARTITION BY district ORDER BY avg_temp DESC) AS rn
  FROM tn_monthly
) ranked
WHERE rn = 1
GROUP BY decade
ORDER BY decade;

-- name: hive_tn_monthly_climatology
-- Average temperature and rainfall for each calendar month by decade,
-- across all districts.
SELECT decade, month,
       ROUND(AVG(avg_temp), 3)   AS avg_temp,
       ROUND(AVG(total_rain_mm), 1) AS avg_rain_mm,
       COUNT(DISTINCT district)  AS districts
FROM tn_monthly
GROUP BY decade, month
ORDER BY decade, month;

-- name: hive_tn_wettest_driest
-- The wettest and driest year each district has recorded.
SELECT district,
       MAX(CASE WHEN rk_wet = 1 THEN year END)        AS wettest_year,
       MAX(CASE WHEN rk_wet = 1 THEN annual_rain END) AS wettest_mm,
       MAX(CASE WHEN rk_dry = 1 THEN year END)        AS driest_year,
       MAX(CASE WHEN rk_dry = 1 THEN annual_rain END) AS driest_mm
FROM (
  SELECT district, year, annual_rain,
         ROW_NUMBER() OVER (PARTITION BY district ORDER BY annual_rain DESC) AS rk_wet,
         ROW_NUMBER() OVER (PARTITION BY district ORDER BY annual_rain ASC)  AS rk_dry
  FROM (
    SELECT district, year, ROUND(SUM(total_rain_mm), 0) AS annual_rain
    FROM tn_monthly
    GROUP BY district, year
    HAVING COUNT(DISTINCT month) = 12
  ) yearly
) ranked
GROUP BY district
ORDER BY wettest_mm DESC;
