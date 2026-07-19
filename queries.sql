-- ============================================================
-- ZOMATO BANGALORE ANALYTICS - SQL (DuckDB)
-- Same analysis as the Python notebook, done in pure SQL.
-- Run with: python scripts\step3_sql.py   (or any DuckDB shell)
-- Table 'z' = cleaned_zomato.csv (9,281 restaurants)
-- ============================================================

-- Q0. Load the cleaned CSV into a table.
-- types=... keeps Yes/No as text (DuckDB would otherwise guess
-- they are booleans and print True/False).
CREATE OR REPLACE TABLE z AS
SELECT * FROM read_csv_auto('D:/Desktop/zomato_project/cleaned_zomato.csv',
                            types={'online_order':'VARCHAR','book_table':'VARCHAR'});

-- Q1. Average rating by PRICE BAND
-- We rebuild the band with CASE WHEN (instead of using the saved
-- column) to show the banding logic itself in SQL.
SELECT CASE
         WHEN cost_for_two < 300  THEN 'Under 300'
         WHEN cost_for_two < 400  THEN '300-400'
         WHEN cost_for_two < 600  THEN '400-600'
         WHEN cost_for_two < 1000 THEN '600-1000'
         ELSE '1000+' END                    AS price_band,
       ROUND(AVG(rating), 3)                 AS avg_rating,
       COUNT(*)                              AS restaurants
FROM z
GROUP BY 1
ORDER BY MIN(cost_for_two);

-- Q2. Average rating by CUISINE (only cuisines with >= 50 outlets,
-- so small samples don't distort the ranking) - HAVING clause
SELECT primary_cuisine,
       ROUND(AVG(rating), 3) AS avg_rating,
       COUNT(*)              AS restaurants
FROM z
GROUP BY primary_cuisine
HAVING COUNT(*) >= 50
ORDER BY avg_rating DESC
LIMIT 10;

-- Q3. Average rating by LOCALITY (min 50 outlets)
SELECT location,
       ROUND(AVG(rating), 3) AS avg_rating,
       COUNT(*)              AS restaurants
FROM z
GROUP BY location
HAVING COUNT(*) >= 50
ORDER BY avg_rating DESC
LIMIT 10;

-- Q4. Average rating: online ordering vs not (whole city)
SELECT online_order,
       ROUND(AVG(rating), 3) AS avg_rating,
       COUNT(*)              AS restaurants
FROM z
GROUP BY online_order;

-- Q5. KEY QUESTION: within the Rs 400-600 band, how much better
-- do online-ordering restaurants rate? Conditional aggregation
-- puts both averages on one row, then computes the % difference.
WITH mid AS (
    SELECT * FROM z
    WHERE cost_for_two >= 400 AND cost_for_two < 600
)
SELECT ROUND(AVG(CASE WHEN online_order = 'Yes' THEN rating END), 3) AS online_avg,
       ROUND(AVG(CASE WHEN online_order = 'No'  THEN rating END), 3) AS offline_avg,
       ROUND( (AVG(CASE WHEN online_order = 'Yes' THEN rating END)
             - AVG(CASE WHEN online_order = 'No'  THEN rating END))
             / AVG(CASE WHEN online_order = 'No'  THEN rating END) * 100, 2)
             AS pct_difference
FROM mid;

-- Q6. Localities where mid-premium (400-600) supply lags demand.
-- CTE 1: per-locality stats. CTE 2: the city-wide average share.
-- CROSS JOIN attaches the city benchmark to every locality row
-- (this is the project's JOIN). Filter: demand above the median
-- and at least 50 restaurants, then rank by lowest mid share.
WITH loc_stats AS (
    SELECT location,
           COUNT(*)                                            AS total_restaurants,
           SUM(votes)                                          AS total_votes,
           SUM(CASE WHEN cost_for_two >= 400
                     AND cost_for_two < 600 THEN 1 ELSE 0 END) AS mid_count
    FROM z
    GROUP BY location
),
city AS (
    SELECT AVG(CASE WHEN cost_for_two >= 400
                     AND cost_for_two < 600 THEN 1.0 ELSE 0 END) AS city_share
    FROM z
)
SELECT l.location,
       l.total_restaurants,
       l.total_votes,
       l.mid_count,
       ROUND(l.mid_count * 1.0 / l.total_restaurants, 3) AS mid_share,
       ROUND(c.city_share, 3)                            AS city_avg_share
FROM loc_stats l
CROSS JOIN city c
WHERE l.total_votes > (SELECT MEDIAN(total_votes) FROM loc_stats)
  AND l.total_restaurants >= 50
ORDER BY mid_share ASC
LIMIT 3;

-- Q7. WINDOW FUNCTION: top 3 restaurants per locality by rating.
-- DENSE_RANK() restarts the ranking inside each locality
-- (PARTITION BY). Votes >= 500 keeps ratings trustworthy.
WITH ranked AS (
    SELECT location, name, rating, votes,
           DENSE_RANK() OVER (PARTITION BY location
                              ORDER BY rating DESC, votes DESC) AS rnk
    FROM z
    WHERE votes >= 500
)
SELECT location, name, rating, votes, rnk
FROM ranked
WHERE rnk <= 3
  AND location IN ('Indiranagar', 'Koramangala 5th Block', 'Jayanagar')
ORDER BY location, rnk;

-- Q8. Cohorts: price band x cuisine x locality (min 20 outlets)
SELECT price_band, primary_cuisine, location,
       COUNT(*)              AS n,
       ROUND(AVG(rating), 2) AS avg_rating,
       ROUND(AVG(votes), 0)  AS avg_votes
FROM z
GROUP BY price_band, primary_cuisine, location
HAVING COUNT(*) >= 20
ORDER BY avg_rating DESC
LIMIT 10;
