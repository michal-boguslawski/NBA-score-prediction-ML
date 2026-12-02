# NBA Team Score Prediction --- Project Decisions

*Last updated: 1 December 2026*

## 1. Project objective

Build a reproducible machine-learning project that predicts NBA team
scores **before a game starts**, with an interactive **Streamlit**
dashboard for predictions, team analytics, model evaluation, and
explainability.

The project is primarily a portfolio project demonstrating practical ML
engineering and sound statistical modeling.

### Agreed problem definition

-   **Prediction timing:** pregame only.
-   **Target:** one team's score from that team's perspective.
-   **Modeling approach:** one shared model for all teams, rather than
    one model per franchise or separate home/away models initially.
-   **Game coverage:** regular season and playoffs.
-   **Historical coverage:** collect as much reliable historical data as
    possible, while being careful about changing feature availability
    across eras.
-   **Player data:** team-level features initially; no player-level
    modeling in the first version.
-   **Dashboard:** Streamlit.
-   **Overtime:** default proposal is to predict the official final
    score including overtime. This has not yet been explicitly
    confirmed.

## 2. Observation design and prediction contract

Represent each game as two team-perspective observations.

  Perspective   Team        Opponent      Is home? Target
  ------------- ----------- ----------- ---------- ------------
  Home          Home team   Away team         True Home score
  Away          Away team   Home team        False Away score

Both observations use the same model:

``` text
predicted_team_score =
    f(team_features,
      opponent_features,
      matchup_features,
      schedule_features,
      game_context_features)
```

**Data-splitting rule:** both observations from the same game must
always be assigned to the same train, validation, or test partition.
They are correlated observations, not independent games.

### Possible prediction domain objects

``` python
@dataclass(frozen=True)
class TeamScorePrediction:
    expected_score: float
    lower_bound: float | None = None
    upper_bound: float | None = None
    distribution_name: str | None = None
    distribution_params: dict[str, float] | None = None


@dataclass(frozen=True)
class GamePrediction:
    game_id: str
    home_team_id: int
    away_team_id: int
    home: TeamScorePrediction
    away: TeamScorePrediction
    home_win_probability: float | None
    predicted_total: float
    predicted_margin: float
    model_version: str
```

Not every initial model will provide a predictive distribution. Keep
point prediction and probabilistic prediction as separate capabilities.
A standard CatBoost regressor does not automatically provide a
calibrated predictive distribution.

Derived quantities:

-   `predicted_total = predicted_home_score + predicted_away_score`
-   `predicted_margin = predicted_home_score - predicted_away_score`

A home-win probability requires modeling or calibrating the joint
behavior of the two scores. Do not assume the home and away scores are
independent without testing that assumption.

## 3. Data architecture

Use canonical analytical tables, with raw source responses retained
separately.

### Core tables

**`games` --- one row per game**

-   `game_id`
-   game date
-   season
-   season type (regular season / playoffs)
-   home team ID
-   away team ID
-   home score
-   away score
-   game status

**`team_game_stats` --- two rows per game**

-   `game_id`
-   `team_id`
-   `opponent_id`
-   `is_home`
-   points
-   available team box-score statistics

**`teams`**

-   team ID
-   franchise ID
-   team name
-   abbreviation
-   validity dates where applicable

Keep historical team identity and franchise continuity distinct.
Franchise names and locations can change.

**Optional later table: `venues`**

-   venue / arena
-   city
-   location coordinates
-   validity dates

No player-level tables are required for the initial project.

### Data sources and storage

Candidate sources:

-   `nba_api`, a community-maintained Python wrapper around NBA Stats
    endpoints.
-   Historical datasets such as Basketball Reference-derived data,
    subject to source terms and scraping reliability.
-   Kaggle datasets as a bootstrap or cross-check, while recording
    provenance.

Do not assume any source provides complete, consistent advanced
statistics for every historical season. Investigate actual coverage
before committing to a historical feature set.

Storage choices:

-   Raw source responses: archive separately and preserve provenance.
-   Interim and processed analytical data: Parquet.
-   Query/analysis engine: DuckDB.
-   Data manipulation: Polars, with pandas only where library
    compatibility requires it.
-   PyArrow for the Parquet ecosystem.

Build source adapters so the rest of the project is insulated from
source-specific schemas and reliability issues.

### Historical data strategy

-   Acquire the longest reliable history for games and final scores.
-   Build the primary model using the longest period with sufficiently
    consistent feature coverage.
-   Maintain a feature-availability matrix by season and feature.
-   Consider a separate basic-feature experiment using a longer
    historical period.
-   Do not fill decades of unavailable advanced statistics with
    arbitrary values.
-   Account for changes in league size, pace, rules, and the
    introduction of the three-point line.
-   Include season / era context where justified.
-   Compare historical coverage strategies empirically.

### Data validation

At minimum, test:

-   Exactly two team-perspective records per completed game.
-   No duplicate game IDs in the games table.
-   Correct home/away mapping.
-   Valid and non-missing final scores for completed games.
-   Consistent game dates, seasons, and season types.
-   No unexplained missing values in required columns.
-   Team IDs resolve to known teams.
-   Raw-to-canonical transformations are reproducible.

## 4. Feature engineering

Organize features into clear groups.

### Historical scoring and form

-   Team points rolling mean over 5, 10, and 20 games.
-   Season scoring mean.
-   Rolling scoring standard deviation.
-   Exponentially weighted scoring average.
-   Opponent points allowed over rolling windows.
-   Current form relative to the team's season average.

### Team efficiency

Potential features:

-   Field goals made / attempted.
-   Three-pointers made / attempted and three-point rate.
-   Free throws attempted.
-   Offensive and defensive rebounds.
-   Turnovers.
-   Estimated possessions.
-   Offensive rating (points per 100 possessions).
-   Defensive rating.
-   Net rating.
-   Effective field-goal percentage.

Example:

``` text
eFG% = (FGM + 0.5 * FG3M) / FGA
```

A common estimated-possession formula is:

``` text
possessions = FGA - OREB + TOV + 0.44 * FTA
```

Treat this as an estimate and use a consistent convention.

### Opponent and matchup features

-   Opponent defensive form / points allowed.
-   Team offensive strength versus opponent defensive strength.
-   Pace matchup.
-   Efficiency differentials.
-   Later: selected offensive-strength × defensive-strength
    interactions.

### Schedule and context

-   Home / away indicator.
-   Season and season type.
-   Games played in the current season.
-   Days since previous game.
-   Back-to-back indicator.
-   Games played in the last 7 / 14 days.
-   Travel distance can be considered later if reliable venue data is
    available.

### Team-strength features

-   Elo rating.
-   Offensive-strength rating.
-   Defensive-strength rating.
-   Season-level strength estimates.

Elo must be calculated sequentially using only results available before
the prediction timestamp.

### Initial P0 feature set

Start simple and add feature groups in controlled experiments.

``` python
team_features = [
    "points_mean_5",
    "points_mean_10",
    "points_mean_20",
    "points_mean_season",
    "points_std_10",
    "points_ewma_10",
]

opponent_features = [
    "opponent_points_allowed_5",
    "opponent_points_allowed_10",
    "opponent_points_allowed_20",
]

context_features = [
    "is_home",
    "season",
    "season_type",
    "games_played_season",
    "days_since_last_game",
    "is_back_to_back",
]
```

Add efficiency, matchup, and Elo features as subsequent feature-set
versions.

### Strict leakage prevention

All features must represent information available before tipoff.

-   Exclude the current game's result from rolling features.
-   Shift rolling calculations appropriately.
-   Define how same-day games are handled using actual available
    timestamps or a conservative ordering rule.
-   Handle season boundaries explicitly.
-   Decide how regular-season information carries into playoffs.
-   For playoffs, consider regular-season estimates as priors because
    playoff samples are small.
-   Test that changing a game's target score does not change that same
    game's pregame features.
-   Use the same feature definitions and schema during training and
    inference.

Version feature sets, for example:

-   `v1`: scoring history.
-   `v2`: efficiency.
-   `v3`: matchup.
-   `v4`: Elo / team strength.

## 5. Modeling strategy

Use several model families. The goal is to understand what modeling
complexity adds, not merely to pick the most complicated algorithm.

### A. Simple baselines

-   Global mean.
-   Team / franchise mean.
-   Home / away mean.
-   Rolling mean (10 / 20 games).
-   Shrinkage mean combining team and league averages.

Example shrinkage estimate:

``` text
team_mean_shrunk =
    n / (n + k) * team_mean
    + k / (n + k) * league_mean
```

These are essential benchmarks for all later models.

### B. Classical statistical models: high priority

**GLMs**

-   Gaussian GLM.
-   Poisson GLM.
-   Negative Binomial GLM.
-   Ridge / Elastic Net regression as regularized linear benchmarks.

Negative Binomial is particularly worth testing because score variance
may exceed the mean. Confirm this from the data rather than assuming it.
Compare likelihood and out-of-sample performance.

Example model:

``` text
Y_team ~ NegativeBinomial(mu, alpha)

log(mu) =
    intercept
    + home_effect
    + team_offensive_strength
    + opponent_defensive_strength
    + pace
    + rest_days
    + season effects
```

Gamma regression is lower priority: NBA scores are positive, but the
choice of distribution should be driven by fit and predictive
performance, not positivity alone.

**GAMs**

Generalized Additive Models allow smooth nonlinear feature effects while
remaining more interpretable than many black-box models.

Example:

``` text
log(mu) =
    intercept
    + home_effect
    + f(team_offensive_form)
    + f(opponent_defensive_form)
    + f(pace_matchup)
    + f(rest_days)
    + f(team_Elo)
    + season_effects
```

Potential nonlinear relationships:

-   Offensive form and expected points.
-   Opponent defensive strength and expected points.
-   Pace and expected points.
-   Rest days and expected points, potentially with diminishing returns.
-   Team strength and expected points.

Start with additive smooth terms. Add only a small number of motivated
interactions later, such as offensive strength × opponent defensive
strength.

Candidate libraries:

-   `statsmodels` for GLMs and statistical modeling.
-   `pyGAM` or suitable `statsmodels` GAM functionality for GAM
    experiments.

**Hierarchical / multilevel models --- later experiment**

Potentially useful for partially pooling team-specific offensive and
defensive effects toward league averages. This can stabilize estimates
for teams or periods with limited data. Consider dynamic team-strength
effects later; do not make hierarchical modeling a prerequisite for the
first working version.

### C. Gradient boosting

-   CatBoost --- primary initial boosting candidate.
-   LightGBM.
-   XGBoost.

Use categorical team and opponent variables as categorical features
where supported. Do not treat integer team IDs as ordinary continuous
numeric measurements.

Use Optuna only after identifying a promising feature set and sensible
baseline configuration.

### D. Recommended experiment sequence

1.  Simple means and rolling baselines.
2.  Gaussian / Ridge regression.
3.  Poisson GLM.
4.  Negative Binomial GLM.
5.  GAM, starting with a suitable distribution.
6.  CatBoost with P0 features.
7.  Add efficiency features.
8.  Add matchup features.
9.  Add Elo / team-strength features.
10. Compare LightGBM and XGBoost on the strongest feature set.
11. Try hierarchical / dynamic models if the earlier results justify the
    additional complexity.

A useful portfolio comparison is:

-   GLM: what can a linear statistical model learn?
-   GAM: how much does nonlinear additive modeling improve it?
-   CatBoost: how much do complex interactions and nonlinearities
    improve it further?

### Model interface

Keep a small common interface for point-prediction models:

``` python
class ScoreModel(Protocol):
    def fit(self, X, y) -> Self: ...
    def predict(self, X) -> np.ndarray: ...
```

Use a separate optional protocol / capability for models that provide
predictive distributions. Avoid forcing every model into an interface
that promises uncertainty estimates it cannot produce.

For statistical inference, account for the correlation between the two
team-perspective observations from a game. For example, use game-level
clustered standard errors where appropriate.

## 6. Probabilistic prediction and uncertainty

Develop this after establishing reliable point predictions.

Possible progression:

1.  Negative Binomial regression for a predictive distribution.
2.  Quantile CatBoost / LightGBM for conditional quantiles.
3.  Calibrated residual distributions around a point model.
4.  More advanced joint home/away score modeling.

Evaluate:

-   Negative log-likelihood (NLL).
-   CRPS.
-   Prediction interval coverage.
-   Prediction interval width.
-   Calibration at 80%, 90%, and 95%.

Do not derive win probability by assuming independent home and away
score distributions unless that assumption has been tested. The two
scores from a game are related. Consider joint modeling or empirical
calibration for game outcomes.

## 7. Evaluation and backtesting

### Splitting strategy

Do not use random train/test splitting.

Use chronological evaluation:

-   Train on earlier seasons.
-   Validate on a subsequent season.
-   Keep the most recent completed seasons as a final untouched test
    set.

Also use expanding-window / walk-forward backtesting: train on
historical seasons and evaluate on the next season. Exact fold years
should be selected after checking data coverage.

Keep both team-perspective rows from a game in the same partition.

### Training-history experiments

Compare:

1.  All available history with equal weights.
2.  Exponentially decaying recency weights.
3.  Fixed rolling training windows.

This helps quantify the impact of league and team evolution.

### Metrics

**Point prediction**

-   MAE.
-   RMSE.
-   Mean error / bias.

**Game-level derived predictions**

-   Total-points MAE.
-   Margin MAE.
-   Winner accuracy.
-   Brier score for win probability.

**Probabilistic prediction**

-   NLL.
-   CRPS.
-   Interval coverage and width.
-   Calibration.

Segment results by:

-   Team.
-   Season.
-   Regular season / playoffs.
-   Home / away.
-   Score range.
-   Potentially historical era.

Compare against rolling baselines. One useful relative-improvement
metric is:

``` text
1 - MAE_model / MAE_baseline
```

Inspect residuals (`actual - predicted`) for systematic team bias,
home/away bias, season drift, and era effects.

## 8. Explainability

Use SHAP for supported tree-based models, and suitable coefficient /
smooth-effect visualizations for GLMs and GAMs.

Dashboard explainability should include:

-   Global feature importance / SHAP summary.
-   Local explanation for a team's predicted score.
-   Smooth effect plots for GAM terms.
-   Coefficient tables and uncertainty where meaningful.
-   Selected interaction analysis.

Explain model associations, not causal effects. A SHAP contribution or
GAM smooth term does not establish that changing a feature would cause a
score change.

## 9. Technology stack

Initial recommended stack:

 | Area                               | Technology |
 | -----------------------------------| ---------------------------------------------|
 | Python environment / dependencies  | `uv` |
 | Data manipulation                  | Polars |
 | Analytical SQL                     | DuckDB |
 | Columnar storage                   | Parquet / PyArrow |
 | Data source                        | `nba_api` plus validated historical sources |
 | Data validation                    | Pandera, Pydantic |
 | Classical ML                       | scikit-learn, statsmodels, SciPy |
 | GAM                                | pyGAM or statsmodels |
 | Boosting                           | CatBoost, LightGBM, XGBoost |
 | Explainability                     | SHAP |
 | Hyperparameter optimization        | Optuna |
 | Experiment tracking                | MLflow |
 | Data / pipeline versioning         | DVC |
 | Dashboard                          | Streamlit, Plotly |
 | Tests / quality                    | pytest, Ruff, MyPy, pre-commit |

Python 3.12 is the initial compatibility target. PyTorch is not required
for the first version.

Example setup:

``` bash
uv init nba-score-prediction
uv python pin 3.12

uv add polars duckdb pyarrow pandas
uv add nba_api pandera pydantic-settings
uv add scikit-learn statsmodels scipy
uv add catboost lightgbm xgboost
uv add pygam shap optuna
uv add mlflow dvc
uv add streamlit plotly

uv add --dev pytest pytest-cov ruff mypy pre-commit
```

Check package compatibility and whether the selected GAM implementation
supports the required distribution before finalizing dependencies.

## 10. Repository structure

This is the intended destination structure, not a requirement to create
every module on day one.

``` text
nba-score-prediction/
├── configs/
│   ├── data.yaml
│   ├── features.yaml
│   ├── training.yaml
│   ├── evaluation.yaml
│   └── models/
│       ├── catboost.yaml
│       ├── negative_binomial.yaml
│       └── gam.yaml
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
├── notebooks/
├── src/
│   └── nba_prediction/
│       ├── domain/
│       │   ├── entities.py
│       │   ├── predictions.py
│       │   └── protocols.py
│       ├── data/
│       │   ├── sources/
│       │   │   ├── base.py  #      Defines the common interface for data sources
│       │   │   ├── nba_stats.py  # Connects to NBA Stats API
│       │   │   └── historical_dataset.py  # Connects to a historical dataset
│       │   ├── ingestion.py  # Orchestrates the ingestion workflow
│       │   ├── validation.py  # 	Checks data correctness and completeness
│       │   └── storage.py  # Handles reading and writing data
│       ├── features/
│       │   ├── historical.py
│       │   ├── efficiency.py
│       │   ├── matchup.py
│       │   ├── schedule.py
│       │   ├── elo.py
│       │   └── pipeline.py
│       ├── datasets/
│       │   ├── builder.py
│       │   ├── splitter.py
│       │   └── schema.py
│       ├── benchmarks/
│       │   ├── mean.py
│       │   ├── rolling.py
│       │   ├── poisson.py
│       │   └── negative_binomial.py
│       ├── models/
│       │   ├── base.py
│       │   ├── glm.py
│       │   ├── gam.py
│       │   ├── catboost.py
│       │   ├── lightgbm.py
│       │   ├── xgboost.py
│       │   └── registry.py
│       ├── evaluation/
│       │   ├── metrics.py
│       │   ├── backtesting.py
│       │   ├── calibration.py
│       │   └── reports.py
│       ├── explainability/
│       │   ├── shap.py
│       │   └── feature_importance.py
│       ├── tracking/
│       │   └── mlflow.py
│       └── inference/
│           ├── predictor.py
│           └── feature_provider.py
├── scripts/
│   ├── ingest.py
│   ├── build_features.py
│   ├── train.py
│   ├── evaluate.py
│   └── predict.py
├── dashboard/
│   ├── app.py
│   ├── pages/
│   │   ├── predictions.py
│   │   ├── team_analytics.py
│   │   ├── model_performance.py
│   │   ├── explainability.py
│   │   └── experiments.py
│   └── components/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── leakage/
├── artifacts/
├── dvc.yaml
├── params.yaml
├── pyproject.toml
├── uv.lock
└── README.md
```

Keep the architecture layered:

1.  Data acquisition and validation.
2.  Feature engineering.
3.  Dataset construction and splitting.
4.  Modeling and evaluation.
5.  Prediction / inference.
6.  Streamlit application.

Avoid premature abstraction and do not implement the entire destination
structure at once. The dashboard should consume stable inference and
evaluation interfaces rather than importing training internals.

## 11. MLflow and DVC responsibilities

Keep their roles distinct:

-   **DVC:** data versions and reproducible pipeline stages.
-   **MLflow:** experiment parameters, metrics, model artifacts, and
    comparisons.

Possible DVC stages:

1.  Ingest / snapshot data.
2.  Validate.
3.  Build features.
4.  Build dataset.
5.  Train.
6.  Evaluate.

External API ingestion may need to be run separately or snapshotted so
downstream stages can be reproduced offline.

Track in MLflow:

-   Feature-set version.
-   Dataset / DVC revision.
-   Git commit.
-   Training date range / seasons.
-   Season type.
-   Target definition.
-   Sample-weighting strategy.
-   Model family and hyperparameters.
-   Validation and test metrics.

Useful artifacts:

-   SHAP summaries.
-   GAM smooth-effect plots.
-   Coefficient tables.
-   Residual plots.
-   Calibration plots.
-   Actual-versus-predicted plots.

A key reproducibility goal: given a historical MLflow run, identify the
exact dataset, configuration, code revision, and model needed to
reproduce its predictions.

## 12. Streamlit dashboard

Planned pages:

1.  **Game Predictions**
    -   Select a game / teams.
    -   Show expected home and away scores.
    -   Show prediction intervals where available.
    -   Show predicted total and margin.
    -   Show win probability only when supported by a suitable model.
    -   Show local explanations for both team predictions.
2.  **Team Analytics**
    -   Scoring trends.
    -   Offensive / defensive ratings.
    -   Rolling averages.
    -   Elo and team-strength trends.
    -   Team comparisons.
3.  **Model Performance**
    -   Actual versus predicted.
    -   Residual distributions.
    -   MAE by team and season.
    -   Home / away and regular-season / playoff breakdowns.
    -   Calibration and interval coverage.
4.  **Explainability**
    -   SHAP global summaries.
    -   Local explanations.
    -   GAM smooth effects.
    -   Feature importance and selected interactions.
5.  **Experiments**
    -   MLflow run comparisons.
    -   Model family and feature-set comparisons.
    -   Hyperparameters and metrics.

Use Plotly for charts. Build the prediction page first; add the
remaining pages incrementally.

## 13. Implementation roadmap

A practical initial plan is approximately 12 weeks at 8--12 hours per
week. Adjust based on source-data quality and available time.

  -----------------------------------------------------------------------
  Period                  Focus                   Deliverable
  ----------------------- ----------------------- -----------------------
  Week 1                  Project foundation      Repository, `uv`,
                                                  source layout, quality
                                                  tools, settings, domain
                                                  types

  Weeks 2--3              Data acquisition        Raw snapshots,
                                                  canonical games and
                                                  team-game tables,
                                                  coverage report

  Week 3                  Exploratory analysis    Score distributions,
                                                  variance, season
                                                  trends, home/away and
                                                  score correlation

  Weeks 4--5              Feature engineering     P0 features,
                                                  efficiency, matchup,
                                                  schedule, Elo, leakage
                                                  tests

  Week 6                  Baselines and classical Mean / rolling
                          models                  baselines, GLM and
                                                  initial GAM comparisons

  Weeks 7--8              Boosting                CatBoost, feature-group
                                                  experiments, LightGBM /
                                                  XGBoost comparison

  Week 9                  Probabilistic modeling  Predictive
                                                  distributions,
                                                  quantiles, calibration

  Weeks 9--10             Reproducibility         MLflow tracking, DVC
                                                  pipeline and data
                                                  versioning

  Weeks 10--11            Dashboard               Predictions, analytics,
                                                  model performance,
                                                  explainability,
                                                  experiments

  Week 12                 Portfolio finish        Documentation, model
                                                  report, limitations,
                                                  screenshots,
                                                  walkthrough
  -----------------------------------------------------------------------

### First two weeks: concrete checklist

**Week 1**

-   Create the Git repository.
-   Initialize Python 3.12 and `uv`.
-   Create a `src` layout.
-   Configure Ruff, pytest, and MyPy.
-   Add settings/configuration and logging.
-   Define initial domain objects for games, teams, and team-game
    observations.
-   Investigate NBA data-source coverage and reliability.

**Week 2**

-   Implement the first source adapter.
-   Ingest a small sample of historical seasons.
-   Normalize home/away orientation.
-   Create canonical `games` and `team_game_stats` tables.
-   Save raw snapshots and normalized Parquet files.
-   Add data validation and tests.
-   Document actual source coverage and known limitations.

## 14. Decisions still to confirm

1.  **Overtime target:** the current default proposal is to predict the
    official final score including overtime. Explicit confirmation is
    still pending.
2.  **Historical coverage:** exact start season should be decided after
    source coverage and feature availability have been measured.
3.  **GAM implementation and distribution:** choose after a small
    compatibility / prototype test with the selected library.
4.  **Final test seasons:** choose once the available historical data
    range is known.

## 15. Guiding principles

-   Build a reliable end-to-end pipeline before adding sophisticated
    models.
-   Keep the prediction strictly pregame; leakage prevention is a core
    requirement.
-   Use chronological backtesting, not random splitting.
-   Compare every advanced model against simple baselines.
-   Treat GLMs and GAMs as first-class model families, not throwaway
    baselines.
-   Separate point prediction from probabilistic prediction.
-   Do not claim calibrated uncertainty or win probabilities without
    evaluating calibration and dependence.
-   Preserve raw data, provenance, feature definitions, and experiment
    metadata.
-   Add abstractions only when they solve a real problem.
-   Make the dashboard a consumer of the prediction system, not a second
    implementation of model logic.
