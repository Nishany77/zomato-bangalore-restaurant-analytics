# Zomato Bangalore Restaurant Analytics

A Product Analyst case study on 51,717 Zomato restaurant listings from Bangalore
(public Kaggle dataset: "Zomato Bangalore Restaurants" by Himanshu Poddar).

## What this project answers

1. Does paying more get you a better-rated meal in Bangalore?
2. **Key question:** in the popular Rs 400-600 (cost for two) band, do restaurants
   with online ordering get better ratings than those without?
3. Which high-demand localities are short of mid-premium (Rs 400-600) restaurants?
4. What natural cohorts (price x cuisine x locality) exist for benchmarking?

## How it was built (pipeline)

```
zomato.csv (547 MB raw, 51,717 rows)
   |  DuckDB ingestion  - pandas alone runs out of memory on this file,
   |                      so DuckDB streams it and keeps only 10 columns
   v
Pandas cleaning
   |  1. drop duplicate listings (same restaurant on many category pages)
   |     51,717 -> 12,499 unique restaurants
   |  2. cost "1,200" (text) -> 1200 (number)
   |  3. rating "4.1/5" (text) -> 4.1 (number); "NEW"/"-" -> missing
   |  4. drop rows missing rating/cost/location/cuisines -> 9,281 rows
   v
cleaned_zomato.csv (9,281 restaurants)
   |
   +--> Python analysis (zomato_analysis.ipynb) -> 5 charts (PNG)
   +--> SQL analysis    (queries.sql, DuckDB)   -> same numbers, cross-checked
```

## Files

| File | What it is |
|---|---|
| `zomato_analysis.ipynb` | Full commented notebook: load -> clean -> analyse -> charts |
| `queries.sql` | The same analysis in SQL (GROUP BY, HAVING, CTEs, JOIN, DENSE_RANK) |
| `cleaned_zomato.csv` | The cleaned dataset (9,281 restaurants, 11 columns) |
| `chart1..5_*.png` | The five headline charts |
| `findings.md` | Every key number, ready to memorise |
| `scripts/` | The pipeline as plain Python scripts (clean -> analyse -> SQL -> notebook) |
| `zomato.csv` | Raw Kaggle file (not committed anywhere - 547 MB) |

## Headline results (real numbers)

- Ratings are flat (~3.54-3.56) below Rs 600, then rise: 3.66 (Rs 600-1000)
  and 4.03 (Rs 1000+).
- **Rs 400-600 band: online ordering 3.60 avg vs 3.47 without = +3.53% difference**
  (1,957 vs 857 restaurants). Association, not proven causation.
- Mid-premium supply gaps vs 30.3% city average share: Lavelle Road (9.6%),
  MG Road (12.9%), Church Street (13.0%) - all high-vote (high-demand) areas.
- 34 robust cohorts (n >= 20) for peer benchmarking; best: Cafes in
  Koramangala 5th Block at Rs 600-1000 (avg 4.10, ~1,460 votes each).

## How to re-run

```
pip install pandas matplotlib duckdb
python scripts/step1_clean.py      # raw -> cleaned_zomato.csv
python scripts/step2_analysis.py   # tables + charts + results.json
python scripts/step3_sql.py        # runs queries.sql via DuckDB
```
Or just open `zomato_analysis.ipynb` and run all cells.

## Honest limitations

- Ratings/votes are a snapshot (dataset scraped March 2019); Bangalore today differs.
- Online-vs-offline gap is correlational - no experiment was run.
- `location` is Zomato's listing locality, not exact geo-coordinates.
- Votes proxy demand imperfectly (popular != underserved by definition).
