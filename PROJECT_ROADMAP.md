# Real-Time Traffic & Transit Intelligence on Azure — Master Engineering Roadmap

> ## Instructions for Any AI Assistant Reading This Document
> When a team member gives you this file and says something like *"I am Person 1, what do I do?"* or *"I am Person 2, explain the project and walk me through my role step by step"*:
> 1. **Explain simply first:** Give them a plain-English summary of what the project does and how their role fits into the 4-person pipeline.
> 2. **Follow the Locked Contracts (Section 2) strictly:** NEVER rename any Azure resource, Event Hub name, `corridor_id`, JSON field, SQL table/column name, or `.env` variable. All 4 teammates depend on these exact names to connect their work on Integration Day.
> 3. **Walk step by step:** Guide them through their exact playbook in **Section 3** one step at a time, giving copy-pasteable code, SQL, or exact Azure Portal clicks, and verify each step with their **Independent Testing** checklist before moving on.
> 4. **Keep everyone unblocked:** Always show them how to test locally/independently first (dry-run mode, ASA sample data, mock data, `curl`) so they never have to wait for another teammate.
> 5. **Prevent the 3 Azure Cloud Gotchas:**
>    - **Azure SQL Firewall:** Remind Person 2 to enable *"Allow Azure services and resources to access this server"* AND add every teammate's client IP in the Azure SQL Firewall rules so ASA, Person 3, and Person 4 can connect without firewall errors.
>    - **Azure for Students Region:** If `uaenorth` or `westeurope` restricts a resource on a Student subscription, pick another allowed region (e.g., `eastus`) and keep **all** resources in that single region.
>    - **Protect Azure Student Credits:** Remind Person 2 to click **Stop** on Azure Stream Analytics when nobody is testing, and enable serverless auto-pause (60 min) on Azure SQL.

---

## 1. Project Overview & Architectural Decision

### What We Are Building
A **24/7 Real-Time Traffic & Transit Intelligence Command Center** for **Greater Cairo and Alexandria, Egypt**, built on **Microsoft Azure** by a 4-person team for graduation defense on **December 12, 2026**.

### Architecture: Direct Streaming (Kappa / Stream-First)
Instead of a slow batch Medallion (Bronze → Silver → Gold) pipeline on Databricks, this project follows **real-time streaming best practices**:
- **True Real-Time Path (1–2 sec latency):** `Python Producers (with Data Quality Gate) → Azure Event Hubs → Azure Stream Analytics (SQL) → Live Dashboard + Instant Discord Alerts`
- **Historical Storage Path (same ASA job):** `Azure Stream Analytics → Azure SQL Database` (persists history for 2-hour trend charts, 7-day "normal traffic" baselines, and weather-vs-speed correlation).
- **Observability & Data Quality:** Automated validation before ingestion + `#pipeline-health` Discord alerts if an external API fails, returns invalid data, or stops sending.

```text
[TomTom API] ───────┐
[Open-Meteo API] ───┼─► [Person 1: Python Producers + Data Quality Gate]
[GPS Simulator] ────┘         │                                │
                              │ (Clean JSON, UTC)              │ (Bad data / API down)
                              ▼                                ▼
                    [Azure Event Hubs]               [Discord: #pipeline-health]
                    ├─ traffic_events
                    ├─ weather_events
                    └─ vehicle_position_events
                              │
                              ▼
             [Person 2: Azure Stream Analytics (SQL)]
                ├──► [Azure SQL Database] ──► [Person 3: SQL Views (Baselines & Weather)]
                │                                       │
                ├──► [Person 3: Azure Function / Logic App] ──► [Discord: #traffic-alerts]
                │
                └──► [Person 4: Live Command Dashboard (Streamlit or Power BI)]
```

---

## 2. Single Source of Truth (LOCKED CONTRACTS)

> **CRITICAL RULE:** Nobody may rename any resource, hub, table, column, or JSON field below without updating this section and notifying all 4 teammates.

### 2.1 Azure Resource Naming Registry
All resources are deployed in **`Poland Central`** (`polandcentral`) on Azure for Students.

| Component | Exact Name | Status / Notes | Owner |
| :--- | :--- | :--- | :--- |
| **Resource Group** | `rg-traffic-intelligence` | **Created** (`Poland Central`) — shared by all 4 members | Person 2 |
| **Event Hubs Namespace** | `evhns-traffic-intelligence` | **Created** (`Poland Central`) | Person 2 |
| **Event Hub 1** | `traffic_events` | **Active** (3 partitions, 24h retention) | Person 2 |
| **Event Hub 2** | `weather_events` | **Active** (1 partition, 24h retention) | Person 2 |
| **Event Hub 3** | `vehicle_position_events` | **Active** (3 partitions, 24h retention) | Person 2 |
| **Storage Account** | `adlstrafficintelligence` | **Created** (`Poland Central`) — optional raw archive | Person 2 |
| **Stream Analytics Job** | `asa-traffic-intelligence` | 1 Streaming Unit (SU) — **stop when not testing to save credits!** | Person 2 |
| **Azure SQL Server** | `sql-traffic-intelligence` | Allow Azure Services + Team IPs in firewall | Person 2 |
| **Azure SQL Database** | `db_egypt_traffic` | Basic / Serverless (auto-pause after 60 min) | Person 2 |
| **Alert Trigger** | `fn-traffic-alerts` | Azure Function (HTTP Trigger) OR Azure Logic App | Person 3 |
| **Container / Host** | `aca-traffic-producers` | Azure Container Apps (or local runner during demo) | Person 1 |

### 2.2 Locked Corridors (6 Monitored Corridors)
Every script, SQL table, and map marker **must** use these exact `corridor_id` strings:

| `corridor_id` | Display Name | `city` | Reference `lat` | Reference `lon` |
| :--- | :--- | :--- | :--- | :--- |
| `ring_road` | Ring Road | `Cairo` | `30.0880` | `31.3290` |
| `october_bridge` | 6th of October Bridge | `Cairo` | `30.0561` | `31.2394` |
| `corniche_el_nil` | Corniche El Nil | `Cairo` | `30.0444` | `31.2286` |
| `salah_salem` | Salah Salem Road | `Cairo` | `30.0680` | `31.2980` |
| `26_july_corridor` | 26th of July Corridor | `Cairo` | `30.0609` | `31.1850` |
| `alexandria_corniche` | Alexandria Corniche | `Alexandria` | `31.2094` | `29.9097` |

### 2.3 Locked JSON Event Schemas (Event Hubs Contracts)
**Rule:** Every `event_time` **MUST** be ISO-8601 UTC ending in `Z` (`YYYY-MM-DDTHH:MM:SSZ`). Convert to Cairo time (`UTC+2`) **only** in the final dashboard UI.

#### Hub 1: `traffic_events` (Source: TomTom API, polled every 15 min)
```json
{
  "event_time": "2026-12-04T15:15:00Z",
  "corridor_id": "ring_road",
  "city": "Cairo",
  "current_speed_kmh": 24.5,
  "free_flow_speed_kmh": 70.0,
  "current_travel_time_sec": 420,
  "free_flow_travel_time_sec": 150
}
```

#### Hub 2: `weather_events` (Source: Open-Meteo API, polled every 10 min)
```json
{
  "event_time": "2026-12-04T15:15:00Z",
  "city": "Cairo",
  "temperature_c": 22.4,
  "wind_speed_kmh": 14.2,
  "precipitation_mm": 0.0,
  "weather_code": 1
}
```

#### Hub 3: `vehicle_position_events` (Source: Python GPS Simulator, every 5 sec, 18 vehicles)
```json
{
  "event_time": "2026-12-04T15:15:05Z",
  "vehicle_id": "BUS_04",
  "corridor_id": "october_bridge",
  "lat": 30.0561,
  "lon": 31.2394,
  "speed_kmh": 18.2,
  "heading_deg": 92
}
```

### 2.4 Locked Business Logic & Alert Thresholds
```sql
congestion_index = (current_travel_time_sec - free_flow_travel_time_sec) / NULLIF(CAST(free_flow_travel_time_sec AS FLOAT), 0)
```

| Metric / Condition | `status_label` | Dashboard Color | Alert Fired? | `alert_type` | `severity` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `congestion_index < 0.30` | `Free Flow` | Green (`#22C55E`) | No | — | — |
| `0.30 <= congestion_index < 0.50` | `Moderate` | Yellow (`#EAB308`) | No | — | — |
| `0.50 <= congestion_index <= 0.70` | `Heavy` | Orange (`#F97316`) | No | — | — |
| `congestion_index > 0.70` | `Severe` | Red (`#EF4444`) | **Yes (Discord)** | `high_congestion` | `CRITICAL` |
| `current_speed_kmh < 15.0` | `Gridlock` | Dark Red (`#991B1B`) | **Yes (Discord)** | `low_speed` | `CRITICAL` |

### 2.5 Locked Azure SQL Database Schema (`db_egypt_traffic`)
Person 2 runs this exact DDL once in `db_egypt_traffic`. Person 3 builds Views on top of these tables. Person 4 queries these exact tables and views.

```sql
-- 1. Static Corridor Reference Table
CREATE TABLE dbo.dim_corridors (
    corridor_id     VARCHAR(50)  PRIMARY KEY,
    display_name    VARCHAR(100) NOT NULL,
    city            VARCHAR(50)  NOT NULL,
    lat             FLOAT        NOT NULL,
    lon             FLOAT        NOT NULL
);

INSERT INTO dbo.dim_corridors (corridor_id, display_name, city, lat, lon) VALUES
('ring_road',           'Ring Road',             'Cairo',      30.0880, 31.3290),
('october_bridge',      '6th of October Bridge', 'Cairo',      30.0561, 31.2394),
('corniche_el_nil',     'Corniche El Nil',       'Cairo',      30.0444, 31.2286),
('salah_salem',         'Salah Salem Road',      'Cairo',      30.0680, 31.2980),
('26_july_corridor',    '26th of July Corridor', 'Cairo',      30.0609, 31.1850),
('alexandria_corniche', 'Alexandria Corniche',   'Alexandria', 31.2094, 29.9097);

-- 2. Streaming Traffic Output (from Azure Stream Analytics)
CREATE TABLE dbo.live_traffic_status (
    window_end                DATETIME2    NOT NULL,
    corridor_id               VARCHAR(50)  NOT NULL,
    city                      VARCHAR(50)  NOT NULL,
    avg_speed_kmh             FLOAT        NOT NULL,
    free_flow_speed_kmh       FLOAT        NOT NULL,
    avg_travel_time_sec       FLOAT        NOT NULL,
    free_flow_travel_time_sec FLOAT        NOT NULL,
    congestion_index          FLOAT        NOT NULL,
    status_label              VARCHAR(20)  NOT NULL
);

-- 3. Streaming Weather Output (from Azure Stream Analytics)
CREATE TABLE dbo.live_weather (
    event_time        DATETIME2   NOT NULL,
    city              VARCHAR(50) NOT NULL,
    temperature_c     FLOAT       NOT NULL,
    wind_speed_kmh    FLOAT       NOT NULL,
    precipitation_mm  FLOAT       NOT NULL,
    weather_code      INT         NOT NULL
);

-- 4. Streaming Vehicle GPS Output (from Azure Stream Analytics)
CREATE TABLE dbo.live_vehicles (
    event_time   DATETIME2   NOT NULL,
    vehicle_id   VARCHAR(30) NOT NULL,
    corridor_id  VARCHAR(50) NOT NULL,
    lat          FLOAT       NOT NULL,
    lon          FLOAT       NOT NULL,
    speed_kmh    FLOAT       NOT NULL,
    heading_deg  INT         NOT NULL
);

-- 5. Traffic Anomaly Alerts Archive (from Azure Stream Analytics)
CREATE TABLE dbo.traffic_alerts (
    alert_time         DATETIME2   NOT NULL,
    corridor_id        VARCHAR(50) NOT NULL,
    city               VARCHAR(50) NOT NULL,
    alert_type         VARCHAR(30) NOT NULL,
    congestion_index   FLOAT       NOT NULL,
    current_speed_kmh  FLOAT       NOT NULL,
    severity           VARCHAR(20) NOT NULL
);
```

### 2.5b Locked SQL Views Contract (Person 3 Creates → Person 4 Queries)
> **Why this is locked:** Even if Person 4 builds the dashboard *before* Person 3 writes the views, both will use these **exact** view names and column names so zero code changes are needed on Integration Day.

| View Name | Exact Output Columns | Purpose for Dashboard (Person 4) |
| :--- | :--- | :--- |
| `dbo.v_latest_corridor_status` | `corridor_id`, `display_name`, `city`, `lat`, `lon`, `window_end`, `avg_speed_kmh`, `free_flow_speed_kmh`, `congestion_index`, `status_label` | Latest 1 row per corridor for the live map & KPI cards |
| `dbo.v_latest_vehicles` | `vehicle_id`, `corridor_id`, `lat`, `lon`, `speed_kmh`, `heading_deg`, `event_time` | Latest 1 ping per bus (last 2 min UTC) for moving map markers |
| `dbo.v_traffic_trends_2h` | `window_end`, `corridor_id`, `display_name`, `city`, `avg_speed_kmh`, `congestion_index` | Last 2 hours of data for Plotly line charts |
| `dbo.v_historical_baselines` | `corridor_id`, `display_name`, `day_of_week`, `hour_utc`, `baseline_speed_kmh`, `baseline_congestion_index` | 7-day rolling "normal traffic" averages by weekday & hour |
| `dbo.v_weather_traffic_impact` | `city`, `weather_condition`, `avg_speed_kmh`, `avg_congestion_index`, `sample_count` | Compares traffic speeds during Clear vs. Rain/Wind conditions |

### 2.6 Locked Alert Payload Contract (Person 2 → Person 3)
When Azure Stream Analytics detects an anomaly, it sends this JSON array/object to Person 3's Azure Function / Logic App HTTP endpoint:
```json
{
  "alert_time": "2026-12-04T15:20:00Z",
  "corridor_id": "ring_road",
  "city": "Cairo",
  "alert_type": "high_congestion",
  "congestion_index": 0.85,
  "current_speed_kmh": 12.4,
  "severity": "CRITICAL"
}
```

### 2.7 Shared Environment Variables (`.env` Standard — NEVER commit real secrets to GitHub!)
```env
TOMTOM_API_KEY=<tomtom_key>
EVENT_HUB_CONN_STR=<Endpoint=sb://evhns-traffic-intelligence.servicebus.windows.net/;SharedAccessKeyName=...;SharedAccessKey=...>
DISCORD_HEALTH_WEBHOOK_URL=<webhook_for_#pipeline-health>
DISCORD_TRAFFIC_WEBHOOK_URL=<webhook_for_#traffic-alerts>
AZURE_SQL_SERVER=sql-traffic-intelligence.database.windows.net
AZURE_SQL_DB=db_egypt_traffic
AZURE_SQL_USER=<sql_admin_user>
AZURE_SQL_PASSWORD=<sql_admin_password>
```

---

## 3. Parallel Team Playbooks (Zero Blockers)

All 4 members start on **Day 1** without waiting for anyone else.

---

### PERSON 1: Data Producers, Data Quality Gate & Pipeline Health Monitoring

**Goal:** Guarantee that clean, schema-validated, live UTC events flow reliably into Azure Event Hubs 24/7, and immediately alert the team on Discord if any API fails or returns bad data.

#### Step-by-Step Tasks
1. **Start from existing scripts** in `producers/`:
   - `tomtom_producer.py` (polls 6 corridors every 15 min)
   - `weather_producer.py` (polls Cairo & Alexandria Open-Meteo every 10 min)
   - `gps_simulator.py` (moves 18 buses every 5 sec)
2. **Build a shared `producers/data_quality.py` module:**
   - Validate every event **before** sending to Event Hubs:
     - `traffic_events`: `current_speed_kmh >= 0`, `free_flow_speed_kmh > 0`, `current_travel_time_sec > 0`, `free_flow_travel_time_sec > 0`, `corridor_id` in locked 6 corridors, `event_time` ends with `Z`.
     - `weather_events`: `-10 <= temperature_c <= 60`, `wind_speed_kmh >= 0`, `precipitation_mm >= 0`, `city` in `["Cairo", "Alexandria"]`.
     - `vehicle_position_events`: `29.0 <= lat <= 32.0`, `29.0 <= lon <= 32.0`, `0 <= speed_kmh <= 160`, `0 <= heading_deg <= 360`.
   - Reject invalid records (log them to `bad_records.log` instead of crashing the stream).
3. **Build `producers/health_monitor.py` (Discord `#pipeline-health` Alerts):**
   - Create a Discord channel `#pipeline-health` and generate `DISCORD_HEALTH_WEBHOOK_URL`.
   - Send a formatted Discord alert if:
     - TomTom API or Open-Meteo API returns an HTTP error or times out 3 times in a row.
     - A data quality validation rejects a record (include the reason).
     - Optional: Add a `--simulate-jam` CLI flag to `tomtom_producer.py` that injects 1 fake severe jam (`current_speed_kmh: 9.0`, `current_travel_time_sec: 500`, `free_flow_travel_time_sec: 150`) so the team can trigger a live Discord alert on command during the December 12 presentation!
4. **Add Retry & Graceful Shutdown:**
   - Exponential backoff (retry 3× on network hiccups) so scripts never die silently.
5. **Cloud Hosting (Optional / Bonus):**
   - Package the 3 producers with a `Dockerfile` and deploy to **Azure Container Apps** (or run cleanly via a single `run_all_producers.py` launcher script during soak tests and demo).

#### Independent Testing (No Azure Needed)
- Run all 3 scripts with `--once` (dry-run mode) and verify clean JSON output.
- Feed a fake corrupted record (e.g., `current_speed_kmh = -5`) to `data_quality.py` and verify it is blocked and fires an alert to `#pipeline-health`.

#### Handoff to Team
- **Needs from Person 2:** `EVENT_HUB_CONN_STR`.
- **Gives to Team:** Working, quality-checked producers + `--simulate-jam` demo trigger.

---

### PERSON 2: Azure Cloud Infrastructure, Event Hubs & Stream Analytics (The Brain)

**Goal:** Provision the shared Azure backbone and write the real-time SQL streaming job that transforms raw events into live status, alerts, and historical SQL tables.

#### Step-by-Step Tasks
1. **Provision Remaining Azure Resources** inside `rg-traffic-intelligence` (`Poland Central`):
   - **Azure Event Hubs Namespace** (`evhns-traffic-intelligence`) + 3 Event Hubs (`traffic_events`, `weather_events`, `vehicle_position_events`) — **ALREADY CREATED!**
   - **Azure SQL Server** (`sql-traffic-intelligence`) + **Azure SQL Database** (`db_egypt_traffic`).
   - Run the exact SQL DDL from **Section 2.5** to create all 5 tables and seed `dbo.dim_corridors`.
   - **Azure Stream Analytics Job** (`asa-traffic-intelligence`, 1 SU).
2. **Configure ASA Inputs (exact aliases):**
   - `TrafficInput` → Event Hub `traffic_events` (JSON, UTF-8)
   - `WeatherInput` → Event Hub `weather_events` (JSON, UTF-8)
   - `VehicleInput` → Event Hub `vehicle_position_events` (JSON, UTF-8)
3. **Configure ASA Outputs (exact aliases):**
   - `SqlTrafficOutput` → Azure SQL `dbo.live_traffic_status`
   - `SqlWeatherOutput` → Azure SQL `dbo.live_weather`
   - `SqlVehicleOutput` → Azure SQL `dbo.live_vehicles`
   - `SqlAlertsOutput` → Azure SQL `dbo.traffic_alerts`
   - `AlertFunctionOutput` → Person 3's Azure Function / Logic App (connected on Integration Day)
4. **Write & Test the ASA SQL Query** (save in `streaming/asa_query.sql`):
   ```sql
   -- 1. Compute live congestion per corridor (10-minute Tumbling Window, or 1-minute for fast demo)
   WITH TrafficMetrics AS (
       SELECT
           System.Timestamp() AS window_end,
           corridor_id,
           city,
           AVG(CAST(current_speed_kmh AS FLOAT)) AS avg_speed_kmh,
           AVG(CAST(free_flow_speed_kmh AS FLOAT)) AS free_flow_speed_kmh,
           AVG(CAST(current_travel_time_sec AS FLOAT)) AS avg_travel_time_sec,
           AVG(CAST(free_flow_travel_time_sec AS FLOAT)) AS free_flow_travel_time_sec,
           (AVG(CAST(current_travel_time_sec AS FLOAT)) - AVG(CAST(free_flow_travel_time_sec AS FLOAT)))
               / NULLIF(AVG(CAST(free_flow_travel_time_sec AS FLOAT)), 0) AS congestion_index
       FROM TrafficInput TIMESTAMP BY event_time
       GROUP BY corridor_id, city, TumblingWindow(minute, 1)
   )
   -- Output A: Live Traffic Status to Azure SQL
   SELECT
       window_end,
       corridor_id,
       city,
       avg_speed_kmh,
       free_flow_speed_kmh,
       avg_travel_time_sec,
       free_flow_travel_time_sec,
       congestion_index,
       CASE
           WHEN avg_speed_kmh < 15.0 THEN 'Gridlock'
           WHEN congestion_index > 0.70 THEN 'Severe'
           WHEN congestion_index >= 0.50 THEN 'Heavy'
           WHEN congestion_index >= 0.30 THEN 'Moderate'
           ELSE 'Free Flow'
       END AS status_label
   INTO SqlTrafficOutput
   FROM TrafficMetrics

   -- Output B: Traffic Anomaly Alerts to Azure SQL
   SELECT
       window_end AS alert_time,
       corridor_id,
       city,
       CASE
           WHEN avg_speed_kmh < 15.0 THEN 'low_speed'
           ELSE 'high_congestion'
       END AS alert_type,
       congestion_index,
       avg_speed_kmh AS current_speed_kmh,
       'CRITICAL' AS severity
   INTO SqlAlertsOutput
   FROM TrafficMetrics
   WHERE congestion_index > 0.70 OR avg_speed_kmh < 15.0

   -- Output C: Traffic Anomaly Alerts to Real-Time Discord Trigger (Person 3)
   SELECT
       window_end AS alert_time,
       corridor_id,
       city,
       CASE
           WHEN avg_speed_kmh < 15.0 THEN 'low_speed'
           ELSE 'high_congestion'
       END AS alert_type,
       congestion_index,
       avg_speed_kmh AS current_speed_kmh,
       'CRITICAL' AS severity
   INTO AlertFunctionOutput
   FROM TrafficMetrics
   WHERE congestion_index > 0.70 OR avg_speed_kmh < 15.0;

   -- Output D: Live Weather to Azure SQL
   SELECT
       CAST(event_time AS DATETIME) AS event_time,
       city,
       CAST(temperature_c AS FLOAT) AS temperature_c,
       CAST(wind_speed_kmh AS FLOAT) AS wind_speed_kmh,
       CAST(precipitation_mm AS FLOAT) AS precipitation_mm,
       CAST(weather_code AS BIGINT) AS weather_code
   INTO SqlWeatherOutput
   FROM WeatherInput TIMESTAMP BY event_time;

   -- Output E: Live Vehicle GPS to Azure SQL
   SELECT
       CAST(event_time AS DATETIME) AS event_time,
       vehicle_id,
       corridor_id,
       CAST(lat AS FLOAT) AS lat,
       CAST(lon AS FLOAT) AS lon,
       CAST(speed_kmh AS FLOAT) AS speed_kmh,
       CAST(heading_deg AS BIGINT) AS heading_deg
   INTO SqlVehicleOutput
   FROM VehicleInput TIMESTAMP BY event_time;
   ```
   *(Note: Using `TumblingWindow(minute, 1)` during the live demo ensures judges see updates and alerts within 60 seconds instead of waiting 10 minutes!)*

#### Independent Testing
- Use Azure Stream Analytics' built-in **"Upload sample data from file"** feature with the JSON samples in Section 2.3 to test every query output before Person 1 connects.

#### Handoff to Team
- **Gives to Person 1:** `EVENT_HUB_CONN_STR`.
- **Gives to Person 3 & 4:** Azure SQL credentials (`AZURE_SQL_SERVER`, `AZURE_SQL_DB`, `AZURE_SQL_USER`, `AZURE_SQL_PASSWORD`).
- **Needs from Person 3:** Azure Function / Logic App URL to attach to `AlertFunctionOutput`.

---

### PERSON 3: Real-Time Discord Alerting & Historical Analytics (SQL Views)

**Goal:** Turn raw anomalies into instant, human-readable Discord alerts and build the historical SQL analytics layer (7-day baselines & weather impact) that powers the dashboard's insights.

#### Step-by-Step Tasks
1. **Build the Real-Time Discord Alert Service (`alerts/`):**
   - Create Discord channel `#traffic-alerts` and generate `DISCORD_TRAFFIC_WEBHOOK_URL`.
   - Build an **Azure Function (Python HTTP Trigger)** OR **Azure Logic App (HTTP Request Trigger)** that:
     - Accepts the exact JSON payload from **Section 2.6** (handle both a single JSON object and a JSON list, because ASA sends batches as a JSON array `[ {...}, {...} ]`).
     - Formats a rich Discord Embed (Red color `#EF4444`, corridor name, city, speed km/h, congestion index, UTC & Cairo time).
     - Posts to `DISCORD_TRAFFIC_WEBHOOK_URL`.
2. **Build the Historical Analytics SQL Views (`sql/analytics_views.sql`):**
   - **`dbo.v_latest_corridor_status`**: Returns the single most recent row per `corridor_id`, joined with `dbo.dim_corridors` (so Person 4 gets `display_name`, `lat`, `lon`, `avg_speed_kmh`, `congestion_index`, `status_label` in one fast query).
   - **`dbo.v_latest_vehicles`**: Returns the latest GPS ping per `vehicle_id` (within the last 2 minutes) so the map shows 18 moving dots instead of 50,000 old dots.
   - **`dbo.v_historical_baselines`**: Calculates rolling 7-day average speed & average congestion index grouped by `corridor_id`, `DATEPART(WEEKDAY, window_end)`, and `DATEPART(HOUR, window_end)`.
   - **`dbo.v_weather_traffic_impact`**: Joins `dbo.live_traffic_status` with `dbo.live_weather` on `city` and matching hour to compare average speeds during clear vs. rainy/windy conditions.
   - **`dbo.v_traffic_trends_2h`**: Returns the last 2 hours of speed & congestion per corridor for line charts.

#### Independent Testing
- Test the Discord alert endpoint locally using `curl` / Python with the sample JSON from Section 2.6 and confirm the red embed appears in `#traffic-alerts`.
- Test all 5 SQL Views against local SQL / sample rows in `db_egypt_traffic`.

#### Handoff to Team
- **Gives to Person 2:** Azure Function / Logic App endpoint details for `AlertFunctionOutput`.
- **Gives to Person 4:** Exact names of the 5 ready-to-query SQL Views (`v_latest_corridor_status`, `v_latest_vehicles`, `v_historical_baselines`, `v_weather_traffic_impact`, `v_traffic_trends_2h`).

---

### PERSON 4: Live Command Dashboard & Demo Presentation

**Goal:** Build a fast, clean, auto-refreshing live web dashboard that visualizes Cairo & Alexandria traffic, moving vehicles, weather, trends, and alerts—and lead the final presentation & backup video.

#### Step-by-Step Tasks
1. **Build the Dashboard (`dashboard/app.py` using Streamlit + Plotly + PyDeck/Folium, OR Power BI):**
   - *Recommended:* **Streamlit** deployed free on **Streamlit Community Cloud**, auto-refreshing every 10 seconds (`streamlit-autorefresh`), reading Azure SQL via `pyodbc` or `pymssql`.
   - **Mock Mode First (Zero Blockers):** Include a `USE_MOCK_DATA=True` toggle that reads local sample JSON/CSV matching Section 2.5 & Person 3's 5 SQL Views. Build and polish the entire UI before Azure SQL is even live!
2. **Required Dashboard Sections:**
   - **KPI Header:** Active corridors (6), Avg Cairo Speed, Avg Alexandria Speed, Active Critical Alerts, Last Updated (Cairo Time `UTC+2`).
   - **Interactive Live Map:** Centered on Cairo (with a quick toggle button for Alexandria), showing:
     - 6 corridor markers color-coded by `status_label` (Green / Yellow / Orange / Red).
     - 18 moving bus markers (`dbo.v_latest_vehicles`) with tooltips showing `vehicle_id` and `speed_kmh`.
   - **Weather Sidebar:** Live Cairo & Alexandria temperature, wind speed, precipitation (`dbo.live_weather`).
   - **2-Hour Speed & Congestion Trend Charts:** Plotly line charts from `dbo.v_traffic_trends_2h`.
   - **Historical Baseline & Weather Impact Tab:** Bar/line charts from `dbo.v_historical_baselines` and `dbo.v_weather_traffic_impact`.
   - **Live Alert Feed:** Latest rows from `dbo.traffic_alerts` (ordered by `alert_time DESC`).
3. **Demo & Backup Preparation:**
   - Record a clean **2-minute backup video** showing the live map updating, weather sidebar, 2-hour charts, and a live Discord alert firing.
   - Build the presentation slide deck: Problem → Direct Streaming Architecture (and why ASA over Medallion) → Data Quality & Health → Live Demo → Engineering Challenges.

#### Independent Testing
- Run `streamlit run dashboard/app.py` with `USE_MOCK_DATA=True` and verify zero crashes, responsive layout, and 10-second auto-refresh.

#### Handoff to Team
- **Needs from Person 2:** Azure SQL credentials.
- **Needs from Person 3:** The 5 SQL Views live in `db_egypt_traffic`.
- **Gives to Team:** Deployed public dashboard URL + backup demo video + slide deck.

---

## 4. Integration Day Checklist & 8-Day Schedule (Dec 4 – Dec 12, 2026)

| Dates | Phase | What Happens |
| :--- | :--- | :--- |
| **Dec 4 – Dec 6** | **Parallel Build** | All 4 members build and unit-test their own modules independently using the locked contracts in Section 2. |
| **Dec 7** | **Integration Day** | Connect everything in exact order:<br>1. Person 2 shares `EVENT_HUB_CONN_STR` & SQL credentials.<br>2. Person 1 turns on producers → verify incoming spikes in Event Hubs.<br>3. Person 2 starts ASA job → verify rows arriving in `dbo.live_traffic_status`, `live_weather`, `live_vehicles`.<br>4. Person 3 deploys SQL views + attaches Discord alert endpoint to ASA.<br>5. Person 1 runs `--simulate-jam` → verify Discord `#traffic-alerts` fires within 60 seconds.<br>6. Person 4 switches `USE_MOCK_DATA=False` → verify live map & charts populate. |
| **Dec 8 – Dec 9** | **Soak Test & Freeze** | Run the full pipeline for 2–3 continuous hours to fill 2-hour trend charts and baselines. **Code freeze Dec 9 night.** Record 2-minute backup video. |
| **Dec 10 – Dec 11** | **Deck & Rehearsal** | Finalize slides and run 2 timed full-team rehearsals (every member practices defending their layer + Q&A). |
| **Dec 12** | **Graduation Defense** | Show the live dashboard, trigger 1 live `--simulate-jam` alert in front of judges, and trigger 1 bad-data test to show `#pipeline-health` catching it! |

---

## 5. Defense Q&A Cheat Sheet (For All 4 Members)

- **Q: Why Azure Stream Analytics instead of Databricks + Medallion Architecture?**
  - *A:* Because our core requirement is **true real-time** monitoring and alerting (1–2 second latency). Medallion (Bronze/Silver/Gold) is great for batch warehouses, but adds hop latency and cluster overhead. Azure Stream Analytics gives us serverless, SQL-based **Direct Streaming (Kappa pattern)** straight to alerts and the dashboard while simultaneously archiving to Azure SQL for historical baselines.
- **Q: Why are bus GPS positions simulated?**
  - *A:* Egypt has no public real-time GTFS-RT / GPS API for buses or microbuses. Combining **real** TomTom road speeds and **real** Open-Meteo weather with a high-volume GPS simulator (~311,000 events/day) is standard engineering practice to stress-test streaming throughput.
- **Q: How do you know if your pipeline breaks or receives corrupted data?**
  - *A:* Person 1 built a **Data Quality Gate** that validates every schema, range, and UTC timestamp before ingestion, plus a **Pipeline Health Monitor** that fires instant alerts to `#pipeline-health` on Discord if an API fails or bad records are rejected.
- **Q: How do you avoid timezone bugs?**
  - *A:* We enforce **ISO-8601 UTC (`Z`) everywhere** in producers, Event Hubs, Stream Analytics, and Azure SQL, converting to Cairo local time (`UTC+2`) only in the final dashboard UI.

---

## 6. Repository Folder Structure
```text
Depi Grad project/
├── PROJECT_ROADMAP.md          <-- This file (give to any AI!)
├── .env.example                <-- Template for secrets (never commit .env)
├── producers/                  <-- Person 1
│   ├── tomtom_producer.py
│   ├── weather_producer.py
│   ├── gps_simulator.py
│   ├── data_quality.py
│   ├── health_monitor.py
│   └── requirements.txt
├── streaming/                  <-- Person 2
│   ├── schema_ddl.sql
│   └── asa_query.sql
├── alerts/                     <-- Person 3
│   ├── discord_alert_fn/
│   └── analytics_views.sql
└── dashboard/                  <-- Person 4
    ├── app.py
    └── requirements.txt
```
