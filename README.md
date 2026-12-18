# UFA MVP Predictor (`ufa_mvp_ml`)

Machine learning pipeline and analysis for predicting the **Ultimate Frisbee Association (UFA, formerly AUDL)** regular-season MVP using player-season box-score statistics and team records across 14 seasons (2012–2026, excluding the cancelled 2020 season).

## Overview

Rather than treating MVP prediction as a standard binary classification problem with a random train/test split, this project frames it as a **within-season ranking problem** evaluated with **Leave-One-Season-Out Cross-Validation (LOSO-CV)**:

- **Standardization:** Raw stats are converted to within-season Z-scores (`_z`) to normalize across eras, schedule lengths, and rule/tracking changes (for example, yardage stats were not tracked prior to 2021).
- **Filtering:** Player-seasons are filtered to a minimum playing time threshold (`totalPoints >= 50`, retaining 7,681 player-seasons and all 14 MVPs in `data/player_season_clean.csv`).
- **Model:** Class-balanced `LogisticRegression(class_weight="balanced")` trained on all other seasons and evaluated on the held-out season by ranking players on predicted MVP probability (`predict_proba`).
- **Metrics:** Top-1 Accuracy, Top-3 Hit Rate, and Mean Reciprocal Rank (MRR).

## Repository Structure

```text
ufa_mvp_ml/
├── build_dataset.py           # Fetches /players and /playerStats from UFA Stats API into cache/ & CSV
├── 01b_fetch_teams.py         # Fetches /teams records and joins player-season rosters
├── data_clean.py              # Data quality checks (duplicates, negative values, MVP label matching)
├── 02_clean_team_features.py  # Script merging raw stats, MVP labels, and team records
├── analysis.ipynb             # Feature engineering, LOSO-CV modeling, and evaluation results
├── data/
│   ├── mvp_winners.csv            # Historical MVP labels (2012–2026, excluding 2020)
│   ├── player_season_stats_raw.csv
│   ├── player_season_clean.csv    # Filtered & Z-score normalized dataset (7,681 rows, 52 cols)
│   ├── team_records.csv
│   └── player_team_records.csv
└── cache/                     # Cached JSON responses from https://www.backend.ufastats.com/api/v1/
```

## Modeling Progression (`analysis.ipynb`)

All experiments use Leave-One-Season-Out CV (`LeaveOneGroupOut` grouped by `year`) across the 14 seasons:

| Iteration | Features & Configuration | Top-1 Accuracy | Top-3 Hit Rate | MRR |
| :--- | :--- | :---: | :---: | :---: |
| 1. All Z-score box-score stats | 12 `_z` features (`C=1.0`) | 42.9% | 57.1% | — |
| 2. Pruned box-score stats | `goals_z`, `assists_z`, `blocks_z`, `completions_z`, `completionPct_z`, `throwaways_z`, `drops_z` (`C=1.0`) | 50.0% | 57.1% | — |
| 3. + Team context | Iteration 2 + `winPct_z`, `isTop2Division` (`C=1.0`) | 42.9% | 64.3% | 0.579 |
| 4. + Regularization tuning | Iteration 2 + `winPct_z` (dropped `isTop2Division`, `C=0.25`) | 50.0% | 57.1% | 0.615 |
| 5. + Team offensive share | `totalScores_z`, `teamScoreShare_z`, `blocks_z`, `completions_z`, `completionPct_z`, `throwaways_z`, `drops_z`, `winPct_z` (`C=0.25`) | 50.0% | 64.3% | 0.605 |
| 6. + Score-to-turnover ratio | `totalScores_z`, `blocks_z`, `completions_z`, `completionPct_z`, `scoreToTurnRatio_z`, `winPct_z`, `teamScoreShare_z` (`C=0.25`) | 50.0% | 57.1% | 0.617 |

### Final Model Feature Weights (Iteration 6)

Fit on all 14 seasons (`LogisticRegression(C=0.25, class_weight="balanced")`) for interpretability:

| Feature | Coefficient (Log-Odds) | Odds Ratio |
| :--- | :---: | :---: |
| `completions_z` | 2.026 | 7.58 |
| `totalScores_z` | 1.977 | 7.22 |
| `blocks_z` | 1.946 | 7.00 |
| `teamScoreShare_z` | 1.465 | 4.33 |
| `winPct_z` | 1.457 | 4.29 |
| `completionPct_z` | 1.338 | 3.81 |
| `scoreToTurnRatio_z` | 0.774 | 2.17 |

## Getting Started

### Prerequisites

- Python 3
- Packages: `pandas`, `numpy`, `requests`, `scikit-learn`, `matplotlib`, and `jupyter`

### Running the Pipeline

Cached API responses and processed CSVs are already included in `cache/` and `data/`, so you can open `analysis.ipynb` directly to inspect or re-run the modeling experiments.

To refresh data from the UFA Stats API (`https://www.backend.ufastats.com/api/v1/`):

```bash
python build_dataset.py
python 01b_fetch_teams.py
python data_clean.py
```

> **Note:** `build_dataset.py` and `01b_fetch_teams.py` write output CSVs to the project root, whereas `data_clean.py`, `02_clean_team_features.py`, and `analysis.ipynb` read from `data/`. Move generated CSVs into `data/` if refreshing from scratch.
