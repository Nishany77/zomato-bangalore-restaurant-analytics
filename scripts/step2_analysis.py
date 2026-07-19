# ============================================================
# STEP 2: ANALYSIS - Zomato Bangalore Restaurants
# Input : cleaned_zomato.csv (9,281 restaurants)
# Output: 5 PNG charts + results.txt with every key number
# ============================================================
import pandas as pd
import matplotlib
matplotlib.use("Agg")               # save charts to files (no window)
import matplotlib.pyplot as plt
import json

DIR = r"D:\Desktop\zomato_project"
df = pd.read_csv(DIR + r"\cleaned_zomato.csv")

# keep price bands in logical order, not alphabetical
band_order = ["Under 300", "300-400", "400-600", "600-1000", "1000+"]
df["price_band"] = pd.Categorical(df["price_band"], band_order, ordered=True)

out = {}   # dictionary to collect every key number

# ---- 3a-1. Average rating by PRICE BAND --------------------
rating_by_band = df.groupby("price_band", observed=True)["rating"].agg(["mean", "count"]).round(3)
print("\n=== Avg rating by price band ===\n", rating_by_band)
out["rating_by_band"] = rating_by_band["mean"].to_dict()

# ---- 3a-2. Average rating by CUISINE (min 50 restaurants) --
# min 50 so tiny cuisines with 2-3 outlets don't distort the ranking
cui = (df.groupby("primary_cuisine")["rating"].agg(["mean", "count"])
         .query("count >= 50").sort_values("mean", ascending=False).round(3))
print("\n=== Top 10 cuisines by avg rating (min 50 outlets) ===\n", cui.head(10))
out["top_cuisines"] = cui.head(10)["mean"].to_dict()

# ---- 3a-3. Average rating by LOCALITY (min 50 restaurants) -
loc = (df.groupby("location")["rating"].agg(["mean", "count"])
         .query("count >= 50").sort_values("mean", ascending=False).round(3))
print("\n=== Top 10 localities by avg rating (min 50 outlets) ===\n", loc.head(10))
out["top_localities_rating"] = loc.head(10)["mean"].to_dict()

# ---- 3a-4. Average rating by ONLINE ORDER (whole dataset) --
online_all = df.groupby("online_order")["rating"].agg(["mean", "count"]).round(3)
print("\n=== Avg rating by online_order (all bands) ===\n", online_all)
out["online_all"] = online_all["mean"].to_dict()

# ---- 3b. KEY QUESTION: 400-600 band, online vs offline -----
mid = df[df["price_band"] == "400-600"]
grp = mid.groupby("online_order")["rating"].agg(["mean", "count"])
yes_r, no_r = grp.loc["Yes", "mean"], grp.loc["No", "mean"]
pct_diff = (yes_r - no_r) / no_r * 100          # real % difference
print("\n=== KEY: 400-600 band ===")
print(grp.round(3))
print(f"Online avg {yes_r:.3f} vs Offline avg {no_r:.3f}")
print(f"Percentage difference: {pct_diff:+.2f}%")
out["key_3b"] = {"online_avg": round(yes_r, 3), "offline_avg": round(no_r, 3),
                 "pct_diff": round(pct_diff, 2),
                 "n_online": int(grp.loc["Yes", "count"]),
                 "n_offline": int(grp.loc["No", "count"])}

# ---- 3c. Localities where mid-premium (400-600) is ---------
#          UNDERREPRESENTED vs demand (votes) -----------------
# Logic: votes = demand signal. For each locality compute:
#   * total votes (how much demand exists)
#   * share of its restaurants that are mid-premium (supply mix)
# A locality is "underrepresented" when demand is high (votes in
# the top half of localities) but its mid-premium share is far
# below the city average share.
by_loc = df.groupby("location").agg(
    total_restaurants=("name", "count"),
    total_votes=("votes", "sum"),
    mid_count=("price_band", lambda s: (s == "400-600").sum()))
by_loc["mid_share"] = by_loc["mid_count"] / by_loc["total_restaurants"]
city_share = len(mid) / len(df)
print(f"\nCity-wide mid-premium share: {city_share:.1%}")

votes_median = by_loc["total_votes"].median()
gap = (by_loc[(by_loc["total_votes"] > votes_median) &      # real demand
              (by_loc["total_restaurants"] >= 50)]           # enough data
       .assign(gap_vs_city=lambda x: x["mid_share"] - city_share)
       .sort_values("mid_share"))
print("\n=== Top 3 underrepresented localities for 400-600 ===")
print(gap.head(3).round(3))
out["gap_localities"] = gap.head(3).reset_index()[
    ["location", "total_restaurants", "total_votes", "mid_count", "mid_share"]
].to_dict("records")
out["city_mid_share"] = round(city_share, 4)

# ---- 3d. Cohort segmentation (price x cuisine x locality) --
cohorts = (df.groupby(["price_band", "primary_cuisine", "location"], observed=True)
             .agg(n=("name", "count"), avg_rating=("rating", "mean"),
                  avg_votes=("votes", "mean"))
             .query("n >= 20").sort_values("avg_rating", ascending=False).round(2))
print("\n=== Top 10 cohorts by rating (min 20 restaurants) ===\n", cohorts.head(10))
print("\nTotal cohorts with >=20 restaurants:", len(cohorts))
out["top_cohorts"] = cohorts.head(10).reset_index().to_dict("records")
out["n_cohorts"] = int(len(cohorts))

# ============================================================
# CHARTS (saved as PNG in the project folder)
# ============================================================
def style(ax, title):
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)

# 1. Avg rating by price band
fig, ax = plt.subplots(figsize=(8, 5))
vals = rating_by_band["mean"]
ax.bar(vals.index.astype(str), vals.values, color="#E23744")
for i, v in enumerate(vals.values):
    ax.text(i, v + 0.02, f"{v:.2f}", ha="center", fontweight="bold")
ax.set_ylim(3, 4.3); ax.set_ylabel("Average rating")
ax.set_xlabel("Cost for two (Rs)")
style(ax, "Average Rating by Price Band - Bangalore")
fig.tight_layout(); fig.savefig(DIR + r"\chart1_rating_by_price_band.png", dpi=150)

# 2. KEY chart: online vs offline in 400-600 band
fig, ax = plt.subplots(figsize=(7, 5))
bars = ax.bar(["Online ordering", "No online ordering"], [yes_r, no_r],
              color=["#E23744", "#9AA0A6"])
for b, v, n in zip(bars, [yes_r, no_r],
                   [out["key_3b"]["n_online"], out["key_3b"]["n_offline"]]):
    ax.text(b.get_x() + b.get_width()/2, v + 0.01, f"{v:.2f}\n(n={n})",
            ha="center", fontweight="bold")
ax.set_ylim(3, 4.2); ax.set_ylabel("Average rating")
style(ax, f"Rs 400-600 band: Online vs Offline rating ({pct_diff:+.1f}%)")
fig.tight_layout(); fig.savefig(DIR + r"\chart2_online_vs_offline_400_600.png", dpi=150)

# 3. Top 10 cuisines by avg rating
fig, ax = plt.subplots(figsize=(9, 5.5))
top10 = cui.head(10)["mean"][::-1]
ax.barh(top10.index, top10.values, color="#E23744")
ax.set_xlim(3, 4.5); ax.set_xlabel("Average rating")
style(ax, "Top 10 Cuisines by Average Rating (min 50 outlets)")
fig.tight_layout(); fig.savefig(DIR + r"\chart3_top_cuisines.png", dpi=150)

# 4. Mid-premium share: underrepresented localities vs city avg
fig, ax = plt.subplots(figsize=(9, 5))
g3 = gap.head(3)
ax.bar(g3.index, g3["mid_share"]*100, color="#9AA0A6",
       label="Locality mid-premium share")
ax.axhline(city_share*100, color="#E23744", ls="--", lw=2,
           label=f"City average ({city_share:.0%})")
ax.set_ylabel("% of restaurants priced Rs 400-600")
ax.legend()
style(ax, "Localities where Rs 400-600 supply lags demand")
fig.tight_layout(); fig.savefig(DIR + r"\chart4_gap_localities.png", dpi=150)

# 5. Rating distribution
fig, ax = plt.subplots(figsize=(8, 5))
ax.hist(df["rating"], bins=30, color="#E23744", edgecolor="white")
ax.axvline(df["rating"].mean(), color="black", ls="--",
           label=f"Mean {df['rating'].mean():.2f}")
ax.set_xlabel("Rating"); ax.set_ylabel("Restaurants"); ax.legend()
style(ax, "Rating Distribution - All Restaurants")
fig.tight_layout(); fig.savefig(DIR + r"\chart5_rating_distribution.png", dpi=150)

# save all numbers for the findings file
with open(DIR + r"\scripts\results.json", "w") as f:
    json.dump(out, f, indent=2, default=str)
print("\nAll charts + results.json saved.")
