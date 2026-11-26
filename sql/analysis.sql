-- DuckDB: duckdb data/processed/labour.duckdb < sql/analysis.sql
-- Table panel(municipality_code, municipality, year, measure, value)

-- 1. Year-over-year growth (window function)
SELECT municipality, year, value AS population,
       ROUND(100.0 * (value - LAG(value) OVER w) / LAG(value) OVER w, 2) AS yoy_pct
FROM panel WHERE measure = 'population'
WINDOW w AS (PARTITION BY municipality ORDER BY year)
ORDER BY municipality, year;

-- 2. Immigrant share of population (CTEs + join)
WITH p AS (SELECT municipality, year, value AS pop FROM panel WHERE measure = 'population'),
     i AS (SELECT municipality, year, value AS imm FROM panel WHERE measure = 'immigrants')
SELECT p.municipality, p.year, ROUND(100.0 * i.imm / p.pop, 2) AS immigrant_share_pct
FROM p JOIN i USING (municipality, year)
ORDER BY p.municipality, p.year;

-- 3. Ranking by growth since the first year
WITH b AS (
  SELECT municipality, ARG_MIN(value, year) AS v0, ARG_MAX(value, year) AS v1
  FROM panel WHERE measure = 'population' GROUP BY municipality)
SELECT municipality, ROUND(100.0 * (v1 - v0) / v0, 1) AS growth_pct,
       RANK() OVER (ORDER BY (v1 - v0) / v0 DESC) AS growth_rank
FROM b;

-- 4. Population growth next to national unemployment (join on year)
WITH g AS (
  SELECT municipality, year,
         100.0 * (value - LAG(value) OVER (PARTITION BY municipality ORDER BY year))
               / LAG(value) OVER (PARTITION BY municipality ORDER BY year) AS yoy_pct
  FROM panel WHERE measure = 'population'),
     u AS (SELECT year, value AS unemployment_rate FROM panel WHERE measure = 'unemployment_rate_lfs')
SELECT g.municipality, g.year, ROUND(g.yoy_pct, 2) AS pop_growth_pct, ROUND(u.unemployment_rate, 1) AS unemployment_rate
FROM g JOIN u USING (year) WHERE g.yoy_pct IS NOT NULL
ORDER BY g.municipality, g.year;
