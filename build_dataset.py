"""
Build a player-season dataset from the AUDL/UFA stats API, following Evan Miller's method
(https://22ermiller.github.io/blog/2023/12/01/project-data-generation.html):

  1. /players   -> list of players (and the years they played)
  2. /playerStats -> season stats, requested in batches of 100 player IDs

UNTESTED against the live API. Field names and parameters below come from Miller's 2023
post; the API may have changed since (the league rebranded AUDL -> UFA in 2024).
Run with DEBUG_FIRST_BATCH = True first and check the printed columns.

Raw JSON responses are cached in ./cache so you only hit the API once.
"""
import json
import math
import time
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://www.backend.ufastats.com/api/v1/"  # from Miller's post; verify it still works
YEARS = [y for y in range(2012, 2027) if y != 2020]     # 2020 was cancelled
BATCH_SIZE = 100                                         # API limit per call (per Miller)
SLEEP_SECONDS = 1.0                                      # be polite to a small league's API
DEBUG_FIRST_BATCH = True

CACHE = Path("cache")
CACHE.mkdir(exist_ok=True)


def get_json(endpoint, params, cache_name):
    """GET with on-disk caching and simple retries."""
    path = CACHE / f"{cache_name}.json"
    if path.exists():
        return json.loads(path.read_text())
    for attempt in range(3):
        try:
            r = requests.get(BASE_URL + endpoint, params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
            path.write_text(json.dumps(data))
            time.sleep(SLEEP_SECONDS)
            return data
        except requests.RequestException as e:
            print(f"  attempt {attempt + 1} failed: {e}")
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Failed to fetch {endpoint} ({cache_name})")


# ---- Step 1: players -------------------------------------------------------
players_json = get_json(
    "players", {"years": ",".join(map(str, YEARS))}, "players_all_years"
)

rows = []
for p in players_json["data"]:
    # each player has a list of team entries, one per season (per Miller's code)
    for t in p.get("teams", []):
        rows.append(
            {
                "playerID": p["playerID"],
                "firstName": p["firstName"],
                "lastName": p["lastName"],
                "year": t.get("year"),
            }
        )
players_df = pd.DataFrame(rows).drop_duplicates()
print(f"{players_df['playerID'].nunique()} unique players, {len(players_df)} player-seasons")

# ---- Step 2: season stats in batches of 100 --------------------------------
player_ids = sorted(players_df["playerID"].unique().tolist())
num_batches = math.ceil(len(player_ids) / BATCH_SIZE)

frames = []
for i in range(num_batches):
    batch = player_ids[i * BATCH_SIZE : (i + 1) * BATCH_SIZE]
    stats_json = get_json(
        "playerStats",
        {"playerIDs": ",".join(map(str, batch))},
        f"playerStats_batch_{i:04d}",
    )
    # json_normalize flattens nested dicts, e.g. player.firstName
    df = pd.json_normalize(stats_json["data"])
    if DEBUG_FIRST_BATCH and i == 0:
        print("Columns returned by playerStats:")
        print(list(df.columns))
        print(df.head(3).T)
    frames.append(df)
    print(f"batch {i + 1}/{num_batches} done")

# pd.concat replaces DataFrame.append, which was removed in pandas 2.0
stats_df = pd.concat(frames, ignore_index=True)

# ---- Step 3: save ----------------------------------------------------------
stats_df.to_csv("player_season_stats_raw.csv", index=False)
print("Saved player_season_stats_raw.csv:", stats_df.shape)

# ---- Step 4: attach MVP labels --------------------------------------------
# Fill in mvp_winners.csv yourself from the UFA award announcements.
# Columns: year, firstName, lastName   (only winners that were sourced are prefilled)
mvp_path = Path("mvp_winners.csv")
if not mvp_path.exists():
    pd.DataFrame(
        [
            (2012, "Jonathan", "Helton"),
            (2013, "Jonathan", "Helton"),
            (2014, "Beau", "Kittredge"),
            (2015, "Beau", "Kittredge"),
            (2016, "Dylan", "Tunnell"),
            (2017, "Jon", "Nethercutt"),
            (2018, "Rowan", "McDonnell"),
            (2019, "Ben", "Jagt"),
            (2020, "Ben", "Jagt"),
            (2021, "Ben", "Jagt"),
            (2022, "Ryan", "Osgar"),
            (2023, "Jeff", "Babbitt"),
            (2024, "Jeff", "Babbitt"),
            (2025, "Tobe", "Decraene"),
            (2026, "Tobe", "Decraene"),
        ],
        columns=["year", "firstName", "lastName"],
    ).to_csv(mvp_path, index=False)