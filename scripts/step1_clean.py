# ============================================================
# STEP 1: DATA CLEANING - Zomato Bangalore Restaurants
# Input : zomato.csv  (raw Kaggle file, ~51,700 rows)
# Output: cleaned_zomato.csv (deduplicated, typed, analysis-ready)
# ============================================================
import pandas as pd
import duckdb

RAW = r"D:\Desktop\zomato_project\zomato.csv"
OUT = r"D:\Desktop\zomato_project\cleaned_zomato.csv"

# ---- 1. Load only the columns we need ----------------------
# The raw file is ~547 MB because 'reviews_list' and 'menu_item'
# store full review text (some single rows are megabytes long).
# pandas' CSV parser runs out of memory on it, so we use DuckDB:
# an in-process SQL engine whose CSV reader streams big files.
# We SELECT only the 10 columns the analysis needs, then hand the
# result to pandas with .df(). (Interview point: right tool for
# ingestion, pandas for cleaning.)
df = duckdb.sql(f"""
    SELECT name, address, location, rest_type, cuisines,
           "approx_cost(for two people)", rate, votes,
           online_order, book_table
    FROM read_csv_auto('{RAW.replace(chr(92), "/")}',
                       max_line_size=20000000,  -- allow huge review rows
                       sample_size=-1)          -- scan all rows to detect types
""").df()
print("Rows loaded:", len(df))

# ---- 1b. Restore Yes/No labels -----------------------------
# DuckDB auto-detects "Yes"/"No" as booleans (True/False).
# We map them back to the dataset's original "Yes"/"No" labels
# so the cleaned file matches the raw data's meaning.
df["online_order"] = df["online_order"].map({True: "Yes", False: "No"})
df["book_table"]   = df["book_table"].map({True: "Yes", False: "No"})

# ---- 2. Rename awkward columns -----------------------------
df = df.rename(columns={"approx_cost(for two people)": "cost_for_two",
                        "rate": "rating"})

# ---- 3. Remove duplicate listings --------------------------
# The same restaurant appears multiple times because Zomato lists
# it once per category page (Delivery, Dine-out, Cafes...).
# A restaurant is uniquely identified by its name + address.
before = len(df)
df = df.drop_duplicates(subset=["name", "address"], keep="first")
print("Duplicates removed:", before - len(df), "| Rows now:", len(df))

# ---- 4. Fix cost stored as text ----------------------------
# Costs like "1,200" are text because of the comma. Remove the
# comma, then convert to a number. errors='coerce' turns anything
# unconvertible into NaN (missing) instead of crashing.
df["cost_for_two"] = (df["cost_for_two"].astype(str)
                        .str.replace(",", "", regex=False))
df["cost_for_two"] = pd.to_numeric(df["cost_for_two"], errors="coerce")

# ---- 5. Convert ratings like "4.1/5" to numbers ------------
# Ratings are text: "4.1/5". Some rows say "NEW" (no rating yet)
# or "-" (not rated). We take the part before "/" and convert;
# "NEW"/"-" become NaN automatically via errors='coerce'.
df["rating"] = (df["rating"].astype(str)
                  .str.split("/").str[0]
                  .str.strip())
df["rating"] = pd.to_numeric(df["rating"], errors="coerce")

# ---- 6. Drop rows missing rating or cost -------------------
# We cannot analyse rating-vs-price for a row with no rating or
# no cost, so those rows are removed. Also need location & cuisines.
before = len(df)
df = df.dropna(subset=["rating", "cost_for_two", "location", "cuisines"])
print("Rows dropped (missing rating/cost/location/cuisines):", before - len(df),
      "| Rows now:", len(df))

# ---- 7. Helper columns for analysis ------------------------
# primary_cuisine: first cuisine listed = the restaurant's main one.
df["primary_cuisine"] = df["cuisines"].str.split(",").str[0].str.strip()

# price_band: business-friendly cost buckets (cost for two people).
# right=False means each band includes its lower edge, excludes upper:
# [0-300), [300-400), [400-600), [600-1000), [1000+)
bins   = [0, 300, 400, 600, 1000, float("inf")]
labels = ["Under 300", "300-400", "400-600", "600-1000", "1000+"]
df["price_band"] = pd.cut(df["cost_for_two"], bins=bins,
                          labels=labels, right=False)

# ---- 8. Save the cleaned dataset ---------------------------
keep = ["name", "location", "rest_type", "cuisines", "primary_cuisine",
        "cost_for_two", "rating", "votes", "online_order",
        "book_table", "price_band"]
df[keep].to_csv(OUT, index=False)
print("Saved:", OUT)
print("Final shape:", df[keep].shape)
print("\nSanity checks:")
print("rating range:", df.rating.min(), "-", df.rating.max())
print("cost range:", df.cost_for_two.min(), "-", df.cost_for_two.max())
print("\nprice_band counts:\n", df.price_band.value_counts().to_string())
