# Data Pipeline Plan

## Goal

Build a reusable pipeline for preparing interim (silver) and processed (gold)
tables from the raw (bronze) layer. Keep each storage implementation scoped to
its own layer; put cross-layer coordination in a pipeline runner.

## Proposed structure

```text
src/nba_prediction/
├── domain/
│   ├── ingestion.py          # Existing ingestion metadata dataclasses
│   ├── tables.py             # Pandera models for tabular data contracts
│   └── builds.py             # BuildInfo and BuildRecord metadata dataclasses
├── data/
│   ├── storage.py            # BronzeStorage and reusable TableStorage
│   ├── pipeline.py           # Sources, specs, layer dispatch, build runner
│   ├── interim.py            # Interim table specs/registry
│   ├── processed.py          # Processed table specs/registry (when needed)
│   ├── transforms/
│   │   └── games.py          # Pure DataFrame transformations
│   └── ...                   # Existing ingestion and sources modules
scripts/
└── build_tables.py           # Composition root; creates storage instances
```

Keep the existing raw layout. Interim and processed tables live under their
respective data folders, for example:

```text
data/
├── raw/
├── interim/
│   ├── team_games.parquet
│   └── _metadata/builds.parquet
└── processed/
```

When a deliberate schema-generation change is needed, versioned subfolders can
be introduced, e.g. `data/interim/v2/`. Do not add versioned folders before
there is a concrete need.

## Storage and orchestration responsibilities

- `BronzeStorage` remains responsible only for raw-layer reads, writes, and
  ingestion metadata.
- A reusable `TableStorage(layer_path)` handles whole-table reads and writes
  for interim and processed layers. It takes its layer path as an argument;
  it does not decide which layer to access.
- Storage modules contain classes and path constants, not module-level
  instances. Create instances in `scripts/build_tables.py` (or another
  composition root), so imports have no filesystem side effects and tests can
  inject temporary paths.
- Storages do not import or call one another. The pipeline runner is the only
  place that coordinates reads from one layer and writes to another.
- Transforms are pure functions of DataFrames: no storage access or filesystem
  writes inside them.

## Generic pipeline design

Use declarative specifications so the same runner handles raw-to-interim,
interim-to-processed, and future multi-input transforms:

- `TableSource`: source layer, endpoint/table name, optional filters, and
  optional schema-generation pin.
- `TableSpec`: output table name and layer, named source mapping, and transform.
  The source mapping keys become the transform's keyword arguments.
- `Layers`: thin dispatcher that routes source reads and output writes to the
  injected storage objects.
- `build_table(spec, layers)`: load inputs, run the transform, then write the
  output.

Build interim tables before processed tables while dependencies only point to
earlier layers. Add dependency-graph ordering only if tables later depend on
other tables in the same layer.

## First interim table: `team_games`

The table grain is one row per team per game, so `team_games` is a clearer name
than `games`.

Suggested columns:

```text
game_id, team_id, opponent_id, is_home, game_date, season, season_type
```

The transform should normalize raw API column names, derive opponent and home
status, and deduplicate according to the intended row grain. Keep the
transformation independently testable with DataFrame fixtures.

## Validation and schemas

- Use Pandera DataFrame models for bulk tabular contracts in interim and
  processed layers.
- Validate the transform's inputs against the fields it consumes, and validate
  its output against the destination table contract. Raw input models should
  generally allow unrelated API columns (`strict = False`); output contracts
  can be strict.
- Put deduplication and output-grain constraints on the output side, not on raw
  data that may contain overlapping ingestion runs.
- Keep dataclasses for individual metadata records such as ingestion and build
  records; they are already used by the existing ingestion implementation.
- DuckDB is an optional query/transform engine, not a replacement for the
  layer storage interfaces. It can be introduced later if SQL transforms or
  larger-than-memory workloads justify it.

## Reruns, replacement, and build metadata

- Raw ingestion remains append-oriented and retains its run manifests.
- Interim and processed tables are full derived snapshots: rerunning a build
  replaces the current table rather than appending rows.
- A storage write should also create that layer's build-catalog entry, so a
  successful write cannot silently go uncataloged.
- The pipeline supplies build facts it knows, such as a version ID, transform
  identity, and input references. The destination storage adds write facts such
  as path, row count, hash, and timestamps, then persists the completed record.
- Keep catalog metadata with the layer it describes, e.g.
  `data/interim/_metadata/builds.parquet`.
- Consider content-based build IDs and skipping unchanged builds once there is
  a reliable way to hash all relevant inputs and transform/spec versions.
  Transforms must be deterministic for such caching to be correct.
- A future schema-generation identifier (such as `v2`) is distinct from a
  particular build's data/version ID. Introduce a generation folder and a
  single code-level current-version constant when an actual incompatible table
  redesign requires it. Training metadata can later pin both the generation
  and build ID.

## Raw `params` Parquet representation

`IngestionRun.params` is declared as `dict[str, str]`, but it is persisted as a
PyArrow map. In this project's current Parquet/pandas round trip, the read value
is represented as a list of `(key, value)` tuples. `BronzeStorage.load_raw`
currently relies on this representation for filtering and adding parameter
columns; this is intentional behavior, not an iteration bug.

Make the representation explicit so future readers do not mistake the tuple
list for an error:

- Document the PyArrow map-to-list-of-tuples conversion at the Parquet read
  boundary in `BronzeStorage.load_raw`.
- Add a round-trip test asserting the returned representation and verifying
  filtering/parameter-column behavior.
- Optionally normalize the values to dictionaries immediately after reading,
  then use ordinary dictionary operations downstream. If doing so, test that
  boundary conversion. Avoid silently changing the stored representation
  without considering existing Parquet files.

## Suggested implementation order

1. Add tests documenting the existing raw `params` round trip and behavior.
2. Define Pandera models for the consumed raw game fields and `team_games`.
3. Implement a pure `build_team_games` transform and fixture-based tests.
4. Add `TableStorage` with layer-local save/load and build-catalog behavior.
5. Add the generic source/spec/runner and layer dispatcher.
6. Add the interim registry and a script that wires storage instances and builds
   the requested tables.
7. Run the initial build and inspect the resulting `team_games` table and
   metadata.
8. Add processed tables, optional DuckDB execution, and schema-generation
   folders only as the project needs them.
