import json
from pathlib import Path
import pandas as pd
import requests

BASE_URL = "https://www.backend.ufastats.com/api/v1/"
CACHE = Path("cache")
CACHE.mkdir(exist_ok=True)

# 1. Fetch /teams for all years (with local caching)
teams_cache = CACHE / "teams_all_years.json"
if teams_cache.exists():
    teams_json = json.loads(teams_cache.read_text())
else:
    r = requests.get(BASE_URL + "teams", params={"years": "all"}, timeout=30)
    r.raise_for_status()
    teams_json = r.json()
    teams_cache.write_text(json.dumps(teams_json))

teams_df = pd.json_normalize(teams_json["data"])

# Compute team win percentage & divisional standing features
total_games = teams_df["wins"] + teams_df["losses"] + teams_df["ties"]
teams_df["winPct"] = (teams_df["wins"] + 0.5 * teams_df["ties"]) / total_games.replace(0, pd.NA)
teams_df["isTop2Division"] = (teams_df["standing"] <= 2).astype(int)

teams_df.to_csv("team_records.csv", index=False)
print(f"Saved team_records.csv: {teams_df.shape}")
print(teams_df[["year", "teamID", "fullName", "wins", "losses", "standing", "winPct"]].head(5))

# 2. Extract playerID -> teamID mapping from cached players_all_years.json
players_json = json.loads((CACHE / "players_all_years.json").read_text())
roster_rows = []
for p in players_json["data"]:
    for t in p.get("teams", []):
        roster_rows.append({
            "player.playerID": p["playerID"],
            "year": t.get("year"),
            "teamID": t.get("teamID"),
            "active": t.get("active", True),
        })

roster_df = (
    pd.DataFrame(roster_rows)
    .sort_values("active", ascending=False)
    .drop_duplicates(subset=["player.playerID", "year"])
)

# 3. Join player-season -> team record
player_team_df = roster_df.merge(
    teams_df[["year", "teamID", "fullName", "wins", "losses", "ties", "standing", "winPct", "isTop2Division"]],
    on=["year", "teamID"],
    how="left",
)
player_team_df.to_csv("player_team_records.csv", index=False)
print(f"Saved player_team_records.csv: {player_team_df.shape} | Null winPct: {player_team_df['winPct'].isna().sum()}")