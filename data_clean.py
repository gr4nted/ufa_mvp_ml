import pandas as pd

stats = pd.read_csv("data/player_season_stats_raw.csv")
mvps = pd.read_csv("data/mvp_winners.csv")
mvps["is_mvp"] = 1

#Checking for duplicate player stats due to mid-season trades or etc 
dupes = stats.duplicated(subset=["player.playerID","year"]).sum()
print(dupes)

#Checking for negative stats that don't make sense
numeric_stats = stats.select_dtypes(include="number")
bad_rows = stats[(numeric_stats < 0).any(axis=1)]
print(bad_rows) 

bad_cols = numeric_stats.columns[(numeric_stats < 0).any(axis=0)]
print(bad_cols.tolist()) 
#Found out that the negative values only exists in yardsThrown and yardsReceived, we can ignore.

#Verfiying MVPs matches cleanly
merged = stats.merge(
    mvps,
    left_on=["year", "player.firstName", "player.lastName"],
    right_on=["year", "firstName", "lastName"],
    how="left",
)
merged["is_mvp"] = merged["is_mvp"].fillna(0).astype(int)
print("Matched MVPs by year:\n", merged[merged["is_mvp"]==1][["year", "player.firstName", "player.lastName"]])