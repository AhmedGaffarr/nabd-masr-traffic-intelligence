# Cloud Database & Data Modeling

Implementation owned by **Omar Ebied**, whose documented project role is **Cloud Database & Data Modeling**. Scope: Azure SQL staging and three independent star schemas, transactional loading with source-identity deduplication, five dashboard views, and a Python Azure Function for Discord traffic alerts.

## Layout

- `sql/`: schema, procedures, validation/public views, permissions, migrations and Avro Copy mapping.
- `alerts/`: Python v2 HTTP Function (`POST /api/traffic_alerts`, Function-key authentication).
- `tests/`: disposable local SQL fixtures and regression checks.
- `tools/`: optional diagnostic Avro decoder; not required by the raw SQL loading path.
- [Star schemas](STAR_SCHEMA.md), [demo runbook](DEMO_RUNBOOK.md), [verified status](HISTORICAL_CUTOVER.md).

## Data flow

Event Hubs → ASA → live SQL / Function → Discord.

Event Hubs Capture → ADLS Avro → Copy to SQL staging → SQL procedures → DWH → historical views.

Traffic, weather and vehicle facts each own their analytical dimensions. Fact grain is one source observation, deduplicated by namespace, partition and sequence number within each hub-specific fact. UTC is stored throughout.

## Installation and loading

The Roadmap reference/live tables and verified Synapse database principal must already exist. From `sql/`, use SQLCMD mode and `install.sql` for a **fresh** database, or `upgrade.sql` for an existing installation. Never rerun `01_schema.sql` against the project database. Historical cutover is separate: review coverage before `05_historical_views.sql`; it rejects empty facts, missing eligible recent traffic or missing city/hour weather matches.

Per completed Capture file: `staging.usp_begin_file(@hub_name,@capture_file)` → Copy original binary Body and source metadata → `staging.usp_seal_file(@batch_id)` → `dwh.usp_load_facts(@batch_id)`. The final procedure loads dimensions internally. Skip Copy for sealed/completed files, use one writer per file, and do not wrap these calls in an outer transaction. See `sql/synapse_raw_mapping.json` for mappings. File normalization, unique source constraints and atomic completion prevent duplicate facts on retry.

The five public views retain their published names and columns. Weather comparison aggregates by city/hour to avoid multiplying traffic observations; unmatched observations remain in facts. `demo_windows.csv` is an empty template: register only confirmed finished demo intervals, following the runbook.

## Local checks

SQL fixture scripts refuse databases outside `traffic_p3_test_*`. In a fresh disposable SQL Server database, apply `tests/reference_corridors.sql`, then `sql/01_schema.sql`, `08_raw_capture.sql`, `02_load.sql`, `03_batch_control.sql`, `10_demo_control.sql`. Run `tests/04_local_smoke.sql` or `09_local_regression.sql` in separate fresh fixtures. For historical tests also apply `tests/live_fixture_tables.sql`, `sql/analytics_views.sql`, `sql/05_historical_views.sql`, then `tests/06_local_historical_test.sql`. `tests/11_local_minor_regression.sql` covers the demo helper and raw/path fixes; `13_local_star_topology.sql` checks independent relationships.

Install `alerts/requirements.txt` in a virtual environment for local Function development. `test_discord.py` is an **explicit live test**: it privately requests a webhook and sends a real TEST message. It is never run by installation. Configure the real webhook privately as `DISCORD_TRAFFIC_WEBHOOK_URL`; `.env.example` contains no credentials. Do not commit Function keys, app settings, connection strings containing credentials, real Avro exports or operational evidence dumps.

## Verification limits

Local Function/SQL tests and real Azure SQL view reads passed on 12 December 2026. Historical views use DWH; warehouse coverage remains limited. The inspected Synapse master run performed no new ingestion despite reporting success, so a new effective Synapse load and replay still need proof. This package does not claim dashboard verification or full seven-day history.
