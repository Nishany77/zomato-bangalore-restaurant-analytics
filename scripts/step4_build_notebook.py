# ============================================================
# STEP 4: Build zomato_analysis.ipynb from the tested code and
# execute it so every cell shows real output.
# ============================================================
import nbformat as nbf
from nbclient import NotebookClient

nb = nbf.v4.new_notebook()
C = []  # cells

md = lambda s: C.append(nbf.v4.new_markdown_cell(s))
code = lambda s: C.append(nbf.v4.new_code_cell(s))

md("""# Zomato Bangalore Restaurant Analytics
**A Product Analyst case study** | Data: Kaggle "Zomato Bangalore Restaurants" (51,717 raw listings)

**Business question:** How do price, location, cuisine and *online ordering* relate to
customer ratings in Bangalore - and where are the supply gaps?

**Pipeline:** raw CSV (547 MB) -> DuckDB ingestion -> Pandas cleaning -> analysis -> charts -> SQL replication.
""")

md("""## Step 1 - Load the raw data
The raw file is ~547 MB because `reviews_list` and `menu_item` store full review text
(some single rows are megabytes long). Pandas' CSV parser runs out of memory on it,
so we use **DuckDB** - an in-process SQL engine whose CSV reader streams large files -
and select only the 10 columns the analysis needs.""")

code("""import pandas as pd
import duckdb
import matplotlib.pyplot as plt

RAW = r"D:\\Desktop\\zomato_project\\zomato.csv"

df = duckdb.sql(f'''
    SELECT name, address, location, rest_type, cuisines,
           "approx_cost(for two people)", rate, votes,
           online_order, book_table
    FROM read_csv_auto('{RAW.replace(chr(92), "/")}',
                       max_line_size=20000000,  -- allow huge review rows
                       sample_size=-1)          -- scan all rows for type detection
''').df()
print("Rows loaded:", len(df))
df.head(3)""")

md("""## Step 2 - Cleaning
Four problems in the raw data, fixed one by one:
1. **Duplicate listings** - the same restaurant appears once per Zomato category page (Delivery, Dine-out, Cafes...). Unique key = name + address.
2. **Cost stored as text** - "1,200" has a comma, so it is a string.
3. **Ratings stored as text** - "4.1/5", plus "NEW" and "-" for unrated places.
4. **Missing values** - rows without rating or cost cannot be used for a rating-vs-price analysis.""")

code("""# DuckDB auto-detected Yes/No as booleans - map back to the original labels
df["online_order"] = df["online_order"].map({True: "Yes", False: "No"})
df["book_table"]   = df["book_table"].map({True: "Yes", False: "No"})

# rename awkward columns
df = df.rename(columns={"approx_cost(for two people)": "cost_for_two", "rate": "rating"})

# 1. remove duplicate listings (same restaurant on multiple category pages)
before = len(df)
df = df.drop_duplicates(subset=["name", "address"], keep="first")
print(f"Duplicates removed: {before - len(df):,} | unique restaurants: {len(df):,}")""")

code("""# 2. fix cost: remove the thousands comma, then convert text -> number
#    errors='coerce' turns anything unconvertible into NaN instead of crashing
df["cost_for_two"] = pd.to_numeric(
    df["cost_for_two"].astype(str).str.replace(",", "", regex=False),
    errors="coerce")

# 3. fix rating: "4.1/5" -> take the part before "/" -> 4.1
#    "NEW" and "-" become NaN automatically via errors='coerce'
df["rating"] = pd.to_numeric(
    df["rating"].astype(str).str.split("/").str[0].str.strip(),
    errors="coerce")

# 4. drop rows that cannot be analysed
before = len(df)
df = df.dropna(subset=["rating", "cost_for_two", "location", "cuisines"])
print(f"Rows dropped (missing rating/cost/location/cuisines): {before - len(df):,}")
print(f"Analysis-ready rows: {len(df):,}")""")

code("""# helper columns
# primary_cuisine = first cuisine listed = the restaurant's main identity
df["primary_cuisine"] = df["cuisines"].str.split(",").str[0].str.strip()

# price bands (cost for two). right=False -> each band includes its
# lower edge and excludes the upper: [400-600) etc.
bins   = [0, 300, 400, 600, 1000, float("inf")]
labels = ["Under 300", "300-400", "400-600", "600-1000", "1000+"]
df["price_band"] = pd.cut(df["cost_for_two"], bins=bins, labels=labels, right=False)

# save the cleaned dataset used by the SQL part as well
keep = ["name", "location", "rest_type", "cuisines", "primary_cuisine",
        "cost_for_two", "rating", "votes", "online_order", "book_table", "price_band"]
df[keep].to_csv(r"D:\\Desktop\\zomato_project\\cleaned_zomato.csv", index=False)
df["price_band"].value_counts()""")

md("""## Step 3a - Average rating by price band, cuisine, locality, online ordering""")

code("""# by PRICE BAND - does paying more get you a better-rated meal?
rating_by_band = df.groupby("price_band", observed=True)["rating"].agg(["mean", "count"]).round(3)
rating_by_band""")

code("""# chart: average rating by price band
vals = rating_by_band["mean"]
fig, ax = plt.subplots(figsize=(8, 5))
ax.bar(vals.index.astype(str), vals.values, color="#E23744")
for i, v in enumerate(vals.values):
    ax.text(i, v + 0.02, f"{v:.2f}", ha="center", fontweight="bold")
ax.set_ylim(3, 4.3); ax.set_ylabel("Average rating"); ax.set_xlabel("Cost for two (Rs)")
ax.set_title("Average Rating by Price Band - Bangalore", fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
plt.show()""")

code("""# by CUISINE - min 50 outlets so tiny cuisines don't distort the ranking
(df.groupby("primary_cuisine")["rating"].agg(["mean", "count"])
   .query("count >= 50").sort_values("mean", ascending=False).round(3).head(10))""")

code("""# by LOCALITY - min 50 outlets
(df.groupby("location")["rating"].agg(["mean", "count"])
   .query("count >= 50").sort_values("mean", ascending=False).round(3).head(10))""")

code("""# by ONLINE ORDERING - whole city, all price bands
df.groupby("online_order")["rating"].agg(["mean", "count"]).round(3)""")

md("""## Step 3b - KEY QUESTION
**Within the Rs 400-600 cost band, do restaurants with online ordering rate better than
those without?** This band is Bangalore's biggest (2,814 restaurants), so it is where
the answer matters most commercially.""")

code("""mid = df[df["price_band"] == "400-600"]
grp = mid.groupby("online_order")["rating"].agg(["mean", "count"])
yes_r, no_r = grp.loc["Yes", "mean"], grp.loc["No", "mean"]
pct_diff = (yes_r - no_r) / no_r * 100
print(grp.round(3))
print(f"\\nOnline {yes_r:.3f} vs Offline {no_r:.3f}  ->  difference: {pct_diff:+.2f}%")""")

code("""# chart: the key comparison
fig, ax = plt.subplots(figsize=(7, 5))
bars = ax.bar(["Online ordering", "No online ordering"], [yes_r, no_r],
              color=["#E23744", "#9AA0A6"])
for b, v, n in zip(bars, [yes_r, no_r],
                   [int(grp.loc['Yes','count']), int(grp.loc['No','count'])]):
    ax.text(b.get_x() + b.get_width()/2, v + 0.01, f"{v:.2f}\\n(n={n})",
            ha="center", fontweight="bold")
ax.set_ylim(3, 4.2); ax.set_ylabel("Average rating")
ax.set_title(f"Rs 400-600 band: Online vs Offline ({pct_diff:+.1f}%)", fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
plt.show()""")

md("""## Step 3c - Where is mid-premium (Rs 400-600) supply missing?
**Logic:** votes = demand signal (people voting = people eating out there).
For each locality we compare its *share* of Rs 400-600 restaurants against the city
average share. Underrepresented = high demand (votes above the median locality) but a
mid-premium share far below the city average. Only localities with >= 50 restaurants
are considered, so shares are statistically meaningful.""")

code("""by_loc = df.groupby("location").agg(
    total_restaurants=("name", "count"),
    total_votes=("votes", "sum"),
    mid_count=("price_band", lambda s: (s == "400-600").sum()))
by_loc["mid_share"] = by_loc["mid_count"] / by_loc["total_restaurants"]
city_share = len(mid) / len(df)
print(f"City-wide mid-premium share: {city_share:.1%}")

gap = (by_loc[(by_loc["total_votes"] > by_loc["total_votes"].median())
            & (by_loc["total_restaurants"] >= 50)]
       .sort_values("mid_share"))
gap.head(3).round(3)""")

md("""## Step 3d - Cohort segmentation (price x cuisine x locality)""")

code("""cohorts = (df.groupby(["price_band", "primary_cuisine", "location"], observed=True)
             .agg(n=("name", "count"), avg_rating=("rating", "mean"),
                  avg_votes=("votes", "mean"))
             .query("n >= 20").sort_values("avg_rating", ascending=False).round(2))
print("Cohorts with >= 20 restaurants:", len(cohorts))
cohorts.head(10)""")

md("""## Step 4 - Same analysis in SQL (DuckDB)
The full query set lives in `queries.sql`. Two highlights run here to prove
Python and SQL agree. Note `types=...`: without it DuckDB guesses Yes/No
columns are booleans.""")

code("""con = duckdb.connect()
con.execute('''
CREATE OR REPLACE TABLE z AS
SELECT * FROM read_csv_auto('D:/Desktop/zomato_project/cleaned_zomato.csv',
                            types={'online_order':'VARCHAR','book_table':'VARCHAR'})''')

# KEY question in SQL - conditional aggregation
con.execute('''
SELECT ROUND(AVG(CASE WHEN online_order = 'Yes' THEN rating END), 3) AS online_avg,
       ROUND(AVG(CASE WHEN online_order = 'No'  THEN rating END), 3) AS offline_avg,
       ROUND((AVG(CASE WHEN online_order = 'Yes' THEN rating END)
            - AVG(CASE WHEN online_order = 'No'  THEN rating END))
            / AVG(CASE WHEN online_order = 'No'  THEN rating END) * 100, 2) AS pct_diff
FROM z WHERE cost_for_two >= 400 AND cost_for_two < 600''').df()""")

code("""# window function: top 3 restaurants per locality by rating (votes >= 500)
con.execute('''
WITH ranked AS (
    SELECT location, name, rating, votes,
           DENSE_RANK() OVER (PARTITION BY location
                              ORDER BY rating DESC, votes DESC) AS rnk
    FROM z WHERE votes >= 500)
SELECT location, name, rating, votes, rnk
FROM ranked
WHERE rnk <= 3 AND location IN ('Indiranagar', 'Koramangala 5th Block', 'Jayanagar')
ORDER BY location, rnk''').df()""")

md("""## Conclusions
1. **Ratings barely move with price until Rs 600** (3.54-3.56), then climb: 3.66 for
   Rs 600-1000 and **4.03 for Rs 1000+**. Premium dining over-delivers on experience.
2. **KEY: in the Rs 400-600 band, online-ordering restaurants average 3.60 vs 3.47
   without - a real +3.53% gap** (n = 1,957 vs 857). Correlation, not causation:
   online-enabled places may simply be younger, better-run businesses.
3. **Supply gap:** Lavelle Road (9.6%), MG Road (12.9%) and Church Street (13.0%) have
   the city's lowest mid-premium share vs a 30.3% city average, despite heavy vote
   traffic - candidate zones for onboarding mid-premium partners.
4. **34 cohorts** (price x cuisine x locality, n >= 20) let us benchmark any restaurant
   against its true peer group instead of the whole city.""")

nb["cells"] = C
nb.metadata.kernelspec = {"name": "python3", "display_name": "Python 3", "language": "python"}

OUT = r"D:\\Desktop\\zomato_project\\zomato_analysis.ipynb"
with open(OUT, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Notebook written. Executing (the 547 MB ingest takes a minute)...")

client = NotebookClient(nb, timeout=600, kernel_name="python3")
client.execute()
with open(OUT, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Executed notebook saved:", OUT)
