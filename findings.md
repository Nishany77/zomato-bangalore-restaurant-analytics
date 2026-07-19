# Key Findings - Numbers to Memorise

All numbers computed from the cleaned dataset and cross-checked in Python AND SQL.

## Dataset journey (know this cold)

- **51,717** raw listings -> **12,499** unique restaurants after removing
  **39,218** duplicate listings (same restaurant repeated across Zomato
  category pages; unique key = name + address)
- -> **9,281** analysis-ready rows after dropping **3,218** rows missing
  rating, cost, location or cuisines
- Rating range 1.8-4.9; cost-for-two range Rs 40-6,000

## 1. Average rating by price band (cost for two)

| Band | Avg rating | Restaurants |
|---|---|---|
| Under 300 | 3.55 | 1,960 |
| 300-400 | 3.54 | 1,574 |
| 400-600 | 3.56 | 2,814 (biggest band) |
| 600-1000 | 3.66 | 1,939 |
| 1000+ | **4.03** | 994 |

Story: ratings are FLAT until Rs 600, then climb. Premium places over-deliver.

## 2. THE KEY NUMBER (question 3b)

**Rs 400-600 band: restaurants WITH online ordering average 3.597 vs 3.474
WITHOUT = +3.53% higher** (n = 1,957 online vs 857 offline).

- Whole-city version: 3.65 vs 3.59 (+1.6%) - the gap is bigger in the mid band.
- Say it as: "about a three and a half percent rating advantage"
- ALWAYS add: this is an association, not causation. Online-enabled restaurants
  may be newer, better capitalised, or more operationally mature. To prove
  causation you'd need an A/B test or a natural experiment.

## 3. Underrepresented localities for mid-premium (400-600)

City-wide, 30.3% of restaurants sit in the 400-600 band. These high-demand
localities (votes above the median, >= 50 restaurants) have far less:

| Locality | Mid-premium share | Total votes | Restaurants |
|---|---|---|---|
| Lavelle Road | 9.6% (5 of 52) | 43,083 | 52 |
| MG Road | 12.9% (11 of 85) | 35,779 | 85 |
| Church Street | 13.0% (7 of 54) | 48,258 | 54 |

Story: the CBD (central business district) skews premium; a mid-premium
entrant faces less same-band competition there. Caveat: rents may be WHY
supply is low - flag this yourself before the interviewer does.

## 4. Other numbers worth knowing

- Online ordering overall: 5,702 restaurants Yes (61%) vs 3,579 No
- Top cuisines by rating (min 50 outlets): Asian 4.11, American 4.03,
  Continental 3.88; biggest cuisine by count is North Indian
- Top localities by rating: Lavelle Road 4.07, Koramangala 5th Block 3.91,
  Church Street 3.90; Indiranagar has most listings among top-10 (431)
- **34 cohorts** with n >= 20 (price x cuisine x locality). Best cohort:
  Cafes, Koramangala 5th Block, Rs 600-1000 -> avg 4.10, ~1,460 votes each
- Rating distribution mean ~3.6

## 5. Methods you must be able to defend

- **Duplicates**: dropped on (name, address) - name alone would wrongly merge
  chains like Empire Restaurant with many branches
- **Price bands**: pd.cut with right=False -> [400, 600) means 400 included,
  600 excluded (600 falls in the next band)
- **Min-50 filter** for cuisine/locality rankings: small samples give
  unstable averages (a cuisine with 3 outlets can fake a 4.8)
- **Votes as demand proxy**: votes accumulate where people order/dine;
  imperfect but the best signal inside this dataset
- **SQL**: CTEs + conditional aggregation for 3b; CROSS JOIN to attach the
  city benchmark; DENSE_RANK() OVER (PARTITION BY location ORDER BY rating
  DESC) for top-3 per locality; HAVING for min-sample filters
- **Why DuckDB for loading**: 547 MB file with megabyte-long review fields
  crashes pandas' parser; DuckDB streams it (right tool for each job)
