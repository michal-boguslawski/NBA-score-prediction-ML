# NBA Score Prediction

A reproducible machine-learning project that predicts NBA team scores **before tip-off**, with a planned Streamlit dashboard for game predictions, team analytics, model evaluation, and explainability.

The project is built as a portfolio piece for practical ML engineering: a layered, validated data pipeline, careful leakage prevention, chronological backtesting, and models that are compared against honest baselines rather than presented in isolation.

> **Status:** early development. The data ingestion and table-building pipeline is working end to end; feature engineering, modeling, and the dashboard are in progress.

---

## What it predicts

Each game becomes **two team-perspective observations** — one for the home team, one for the away team — and both are scored by the same shared model:

| Perspective | Team        | Opponent    | Is home? | Target      |
| ----------- | ----------- | ----------- | -------- | ----------- |
| Home        | Home team   | Away team   | `True`   | Home score  |
| Away        | Away team   | Home team   | `False`  | Away score  |

From the two predicted scores the project derives the predicted total, margin, and — only once a properly calibrated joint model exists — win probability.

Pregame only. Every feature must be computable from information available before the game starts, which makes leakage prevention a first-class requirement rather than an afterthought.

---

## Architecture

```mermaid
flowchart LR
    A[nba_api] -->|season + playoff logs| B[(raw snapshots<br/>JSON.gz + manifest)]
    B --> C[(interim tables<br/>team_games, rolling means,<br/>season averages, teams)]
    C --> D[(processed / feature tables)]
    D --> E[models + backtesting]
    E --> F[Streamlit dashboard]

    B -. validation .-> Q[(quarantine)]
    C -. validation .-> Q

    B --> BC[(ingestion catalog)]
    C --> TC[(build + feature catalog)]
    D --> TC
```

The pipeline follows a medallion-style layout:

1. **Raw (`data/raw`)** — every API response is written to a compressed JSON snapshot with a manifest recording run ID, source, endpoint, parameters, row counts, column names, SHA-256 checksum, and timestamps. An ingestion catalog indexes runs and tracks which game IDs have already been fetched, so re-runs are incremental.
2. **Interim (`data/interim`)** — validated, normalized Parquet tables built from raw snapshots. Each table is versioned by schema version and registered in a build catalog along with the feature catalog.
3. **Processed (`data/processed`)** — feature and modeling-ready tables, built the same way from upstream tables.
4. **Quarantine (`data/quarantine`)** — rows rejected by validation are preserved rather than silently dropped.

Every table build records its inputs, transform function, schema version, row counts (`valid` / `rejected`), output path, checksum, and timestamps, so any table can be traced back to the exact source data that produced it.

### Current tables

| Table                            | Description                                                                 |
| -------------------------------- | --------------------------------------------------------------------------- |
| `team_games`                     | Two rows per game, one per team, with box-score totals and opponent linkage  |
| `rolling_means`                  | Leakage-safe rolling mean/std of box-score stats over 5, 10, and 20 games   |
| `rolling_means_same_venue`       | Same, grouped separately by home/away                                       |
| `season_averages`                | Expanding season-to-date mean/std per team                                  |
| `season_averages_same_venue`     | Same, grouped separately by home/away                                       |
| `teams`                          | Team identity reference table                                               |

### Data coverage

The ingestion pipeline currently collects **1980-81 through the current season**, regular season and playoffs — roughly **111,000 team-game rows** across 47 seasons. Data is intentionally not committed to the repository; it is rebuilt by running the ingestion scripts.

Validation currently rejects rows that cannot satisfy the schema (for example, a cancelled game with zero minutes and zero points), which are retained in quarantine for inspection.

---

## Tech stack

| Area              | Tools                                      |
| ----------------- | ------------------------------------------ |
| Environment       | Python 3.13, `uv`                           |
| Data manipulation | Pandas, Polars                              |
| Storage           | Parquet, PyArrow, DuckDB (analysis)         |
| Data source       | `nba_api`                                   |
| Validation        | Pandera                                     |
| Modeling (planned)| scikit-learn, statsmodels, CatBoost, LightGBM, XGBoost |
| Explainability    | SHAP (planned)                              |
| Dashboard         | Streamlit, Plotly (planned)                 |
| Quality           | Ruff, pytest, MyPy (planned)                |

---

## Repository layout

```text
nba_prediction/
├── data/                       # generated locally, not committed
│   ├── raw/                    # immutable API snapshots + catalogs
│   ├── interim/                # validated intermediate tables
│   ├── processed/              # feature / modeling tables
│   └── quarantine/             # rejected rows
├── docs/
│   └── nba_score_prediction_decisions.md   # full design and modeling decisions
├── notebooks/                  # exploration notebooks
├── scripts/
│   ├── load_nba_api_data.py    # ingest seasons from nba_api
│   └── build_tables.py         # build interim/processed tables
└── src/nba_prediction/
    ├── data/
    │   ├── sources/            # source adapters (nba_api, interface for others)
    │   ├── transforms/         # table transforms
    │   ├── bronze.py           # raw snapshot store + ingestion catalog
    │   ├── pipeline.py         # layered table building
    │   └── table.py            # table store + build/feature catalogs
    ├── domain/                 # dataclasses, Pandera schemas, table specs
    └── utils.py                # Parquet, hashing, validation helpers
```

The code separates **domain** (schemas, records, specs) from **infrastructure** (storage, source adapters), so the rest of the project is insulated from source-specific schemas and reliability issues.

---

## Getting started

Requires [uv](https://docs.astral.sh/uv/) and Python 3.13.

```bash
# Install dependencies
uv sync

# Ingest regular season + playoff logs and team metadata
uv run python scripts/load_nba_api_data.py

# Build interim tables (teams, team_games, rolling means, season averages)
uv run python scripts/build_tables.py
```

Ingestion is incremental: already-seen game IDs are skipped, and each run is recorded in the ingestion catalog. Raw snapshots are kept so downstream tables can be rebuilt offline without hitting the API again.

---

## Roadmap

- ✅ Project foundation: `uv`, `src` layout, Ruff, domain schemas
- ✅ Data ingestion: raw snapshots, incremental runs, ingestion catalog
- ✅ Validation, quarantine, build catalog, feature catalog
- ✅ Interim tables: `team_games`, rolling means, season averages, teams
- 🚧 Processed feature tables: efficiency, matchup, schedule, Elo
- 🚧 Chronological splits and walk-forward backtesting
- 🚧 Baselines: global/team/rolling means, shrinkage estimates
- 🚧 Classical models: Ridge, Poisson and Negative Binomial GLMs, GAMs
- 🚧 Gradient boosting: CatBoost, LightGBM, XGBoost
- 🚧 Probabilistic predictions and calibration
- 🚧 SHAP explainability
- 🚧 Streamlit dashboard: predictions, team analytics, model performance, explainability
- 🚧 MLflow experiment tracking and DVC pipeline versioning

### Modeling principles

- Compare every advanced model against simple baselines (means, rolling averages, shrinkage).
- Use chronological evaluation and expanding-window backtesting — never random splits.
- Keep both team-perspective rows from a game in the same partition.
- Treat GLMs and GAMs as first-class model families, not throwaway benchmarks.
- Keep point prediction and probabilistic prediction separate; do not claim calibrated uncertainty or win probabilities without testing calibration and dependence.

See [`docs/nba_score_prediction_decisions.md`](docs/nba_score_prediction_decisions.md) for the full problem definition, feature plan, model comparison strategy, evaluation metrics, and dashboard design.

---

## Disclaimer

This is an independent portfolio and research project. It is not affiliated with the NBA. Predictions are statistical estimates for educational purposes and should not be used for betting or gambling decisions.
