-- =====================================================================
-- Climate Trends — Hive layer
--
-- Section A (DDL) is for a real Hadoop + Hive cluster and is skipped by
-- src/hive_queries.py. Section B is plain HiveQL that runs unchanged both
-- in Hive and in Spark SQL; the local runner registers the cleaned Spark
-- DataFrames under the same table names (city_clean, country_clean).
-- Each query in section B starts with a "-- name: <table>" marker.
-- =====================================================================

-- ---------------- Section A: DDL (Hive cluster only) -----------------
-- hdfs dfs -mkdir -p /climate/raw/city /climate/raw/country
-- hdfs dfs -put data/GlobalLandTemperaturesByCity.csv    /climate/raw/city/
-- hdfs dfs -put data/GlobalLandTemperaturesByCountry.csv /climate/raw/country/
--
-- CREATE DATABASE IF NOT EXISTS climate;
-- USE climate;
--
-- CREATE EXTERNAL TABLE city_raw (
--   dt STRING, AverageTemperature DOUBLE, AverageTemperatureUncertainty DOUBLE,
--   City STRING, Country STRING, Latitude STRING, Longitude STRING)
-- ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
-- LOCATION '/climate/raw/city'
-- TBLPROPERTIES ('skip.header.line.count'='1');
--
-- CREATE TABLE city_clean STORED AS ORC AS
-- SELECT DISTINCT
--   CAST(AverageTemperature AS DOUBLE)            AS temp,
--   CAST(AverageTemperatureUncertainty AS DOUBLE) AS uncertainty,
--   City, Country,
--   concat_ws('|', City, Country, Latitude, Longitude) AS city_id,
--   CASE WHEN Latitude LIKE '%S' THEN -CAST(regexp_extract(Latitude,'^([0-9.]+)',1) AS DOUBLE)
--        ELSE CAST(regexp_extract(Latitude,'^([0-9.]+)',1) AS DOUBLE) END AS lat,
--   year(dt) AS year, month(dt) AS month, CAST(floor(year(dt)/10)*10 AS INT) AS decade
-- FROM city_raw
-- WHERE AverageTemperature <> '' AND CAST(AverageTemperature AS DOUBLE) BETWEEN -90 AND 60;

-- ---------------- Section B: analysis queries ------------------------

-- name: hive_yearly_avg_from_cities
-- Mean of all city readings per year, with how many cities reported.
SELECT year,
       ROUND(AVG(temp), 3)        AS avg_temp,
       COUNT(DISTINCT city_id)    AS cities_reporting,
       COUNT(*)                   AS readings
FROM city_clean
GROUP BY year
ORDER BY year;

-- name: hive_country_decade_avg
-- Decadal mean temperature per country (complete decades only).
SELECT Country, decade,
       ROUND(AVG(temp), 3) AS avg_temp,
       COUNT(*)            AS months
FROM country_clean
WHERE decade BETWEEN 1850 AND 2000
GROUP BY Country, decade
HAVING COUNT(*) >= 100
ORDER BY Country, decade;

-- name: hive_monthly_climatology_by_decade
-- Average temperature for each calendar month in each decade, across all cities.
SELECT decade, month,
       ROUND(AVG(temp), 3)     AS avg_temp,
       COUNT(DISTINCT city_id) AS cities
FROM city_clean
WHERE decade >= 1850
GROUP BY decade, month
ORDER BY decade, month;

-- name: hive_hottest_cities_recent
-- Hottest cities by 30-year mean (1983–2012).
SELECT City, Country,
       ROUND(AVG(temp), 2) AS mean_temp_1983_2012,
       COUNT(*)            AS months
FROM city_clean
WHERE year BETWEEN 1983 AND 2012
GROUP BY City, Country, city_id
HAVING COUNT(*) >= 300
ORDER BY mean_temp_1983_2012 DESC
LIMIT 25;

-- name: hive_country_record_months
-- The single hottest month on record for every country, and when it happened.
SELECT Country, year, month, ROUND(temp, 2) AS record_temp
FROM (
  SELECT Country, year, month, temp,
         ROW_NUMBER() OVER (PARTITION BY Country ORDER BY temp DESC) AS rn
  FROM country_clean
  WHERE year >= 1850
) ranked
WHERE rn = 1
ORDER BY year DESC;

-- name: hive_records_per_decade
-- How many countries set their all-time hottest month in each decade.
SELECT decade, COUNT(*) AS countries_with_record
FROM (
  SELECT Country, decade,
         ROW_NUMBER() OVER (PARTITION BY Country ORDER BY temp DESC) AS rn
  FROM country_clean
  WHERE year >= 1850
) ranked
WHERE rn = 1
GROUP BY decade
ORDER BY decade;
