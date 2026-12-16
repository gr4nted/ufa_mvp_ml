import numpy as np
import pandas as pd

df = pd.read_csv("data/player_season_stats_raw.csv").dropna(subset=["player.playerID"]).copy()
mvps = pd.read_csv("data/mvp_winners.csv")
mvps = mvps[mvps["year"] != 2020].copy()

team_recs = pd.read_csv("data/player_team_records.csv")

#Merging MVP labels
mvps["is_mvp"] = 1
df = df.merge(
    mvps[["year", "firstName", "lastName", "is_mvp"]],
    left_on=["year", "player.firstName", "player.lastName"],
    right_on=["year", "firstName", "lastName"],
    how="left",
).drop(columns=["firstName", "lastName"])
df["is_mvp"] = df["is_mvp"].fillna(0).astype(int)

# Merge team win-loss records
df = df.merge(
    team_recs[["player.playerID", "year", "teamID", "wins", "losses", "standing", "winPct", "isTop2Division"]],
    on=["player.playerID", "year"],
    how="left",
)
df["winPct"] = df["winPct"].fillna(0).astype(int)