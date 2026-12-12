# Graduation Defense Presentation Deck — Real-Time Traffic & Transit Intelligence on Azure

**Defense Date:** December 12, 2026  
**Target Duration:** 8–10 minutes + Live Demo + Q&A  
**Presenter Lead:** Person 4 (Live Command Dashboard & Demo Lead)

---

## Slide 1 — Title & Team Roles
- **Title:** Real-Time Traffic & Transit Intelligence on Azure
- **Subtitle:** 24/7 Streaming Command Center for Greater Cairo & Alexandria
- **Team Ownership:**
  - **Person 1:** Python Streaming Producers (`TomTom`, `Open-Meteo`, `18-Bus GPS Simulator`), Data Quality Gate & `#pipeline-health` Discord Monitor
  - **Person 2:** Azure Cloud Backbone (`Event Hubs`, `Azure Stream Analytics`, `Azure SQL Database`)
  - **Person 3:** Real-Time Discord Alert Service (`#traffic-alerts`) & 5 Historical SQL Analytics Views
  - **Person 4:** Live Command Dashboard (`Streamlit + PyDeck + Plotly`), Presentation & Backup Video

---

## Slide 2 — The Problem
- Greater Cairo and Alexandria suffer from unpredictable congestion across major arteries (Ring Road, 6th of October Bridge, Salah Salem, 26th of July Corridor, Corniche El Nil, Alexandria Corniche).
- **The Gap:** Existing consumer map apps show isolated point-in-time traffic, but city operators lack a **unified real-time + historical command center** that correlates road speeds, transit fleet movement, weather impact, and instant anomaly alerts.
- **Our Goal:** Detect gridlock within **1–2 seconds** of ingestion, alert operators on Discord within **60 seconds**, and retain historical baselines for capacity planning.

---

## Slide 3 — Direct Streaming Architecture (Why Kappa / ASA Over Batch Medallion)
- **Architectural Choice:** **Direct Streaming (Kappa Pattern)** on Microsoft Azure:
  - `Producers (Data Quality Gate)` → `Azure Event Hubs` (`traffic_events`, `weather_events`, `vehicle_position_events`) → `Azure Stream Analytics (SQL)` → `Azure SQL + Instant Discord Alerts + Live Dashboard`
- **Why Azure Stream Analytics instead of Databricks + Medallion (Bronze → Silver → Gold)?**
  - Medallion adds multi-hop batch latency and Spark cluster startup/cost overhead.
  - ASA gives us **serverless, SQL-based, sub-second streaming** directly to alerts and live tables while simultaneously archiving historical rows in `db_egypt_traffic`.

---

## Slide 4 — Data Ingestion, Quality Gate & Pipeline Observability
- **3 Real-Time Streams:**
  1. **TomTom Flow Segment API** — 6 locked corridors every 15 minutes (`traffic_events`).
  2. **Open-Meteo API** — Cairo & Alexandria temperature, wind, precipitation, WMO code every 10 minutes (`weather_events`).
  3. **Python Transit GPS Simulator** — 18 buses (`BUS_01`–`BUS_18`) every 5 seconds (~311,000 events/day, `vehicle_position_events`).
- **Data Quality Gate (`data_quality.py`):** Validates schemas, speed/coordinate bounds, and strict **ISO-8601 UTC (`Z`)** timestamps *before* Event Hubs ingestion.
- **Observability (`#pipeline-health`):** Bad records are quarantined to `bad_records.log` and immediately trigger a Discord `#pipeline-health` alert instead of crashing the stream.

---

## Slide 5 — Real-Time Stream Processing (`asa_query.sql`)
- **Tumbling Window Aggregation:** Computes `avg_speed_kmh`, `free_flow_speed_kmh`, and `congestion_index`:
  ```sql
  congestion_index = (avg_travel_time_sec - free_flow_travel_time_sec) / NULLIF(free_flow_travel_time_sec, 0)
  ```
- **Locked Severity Classification:**
  - `Gridlock` (`#991B1B`): `avg_speed_kmh < 15.0` → **CRITICAL Alert**
  - `Severe` (`#EF4444`): `congestion_index > 0.70` → **CRITICAL Alert**
  - `Heavy` (`#F97316`): `0.50 <= congestion_index <= 0.70`
  - `Moderate` (`#EAB308`): `0.30 <= congestion_index < 0.50`
  - `Free Flow` (`#22C55E`): `congestion_index < 0.30`

---

## Slide 6 — Instant Alerting & Historical SQL Analytics
- **Real-Time Alerting (`Person 3`):** ASA pushes anomaly JSON payloads to an Azure Function / Logic App HTTP trigger, which formats a rich red Discord Embed into `#traffic-alerts`.
- **5 Decoupled SQL Views (`db_egypt_traffic`):**
  1. `dbo.v_latest_corridor_status` — Live map & KPIs
  2. `dbo.v_latest_vehicles` — Latest ping per bus (last 2 min)
  3. `dbo.v_traffic_trends_2h` — 2-hour speed & congestion curves
  4. `dbo.v_historical_baselines` — 7-day rolling weekday × hour profiles
  5. `dbo.v_weather_traffic_impact` — Clear vs. Wind/Rain speed comparison

---

## Slide 7 — Live Command Dashboard (Person 4)
- **Design & UX:** Obsidian dark-mode Command Center (`Streamlit + PyDeck + Plotly`) with **10-second flicker-free auto-refresh** (`@st.fragment`).
- **Key Capabilities:**
  - **KPI Header:** Active corridors (`6/6`), Avg Cairo Speed, Avg Alexandria Speed, Critical Alerts, Last Updated (`Cairo UTC+2`).
  - **Interactive Vector Map:** Color-coded road polylines, 18 moving buses with live speed/heading tooltips, Cairo/Alexandria/All Egypt camera presets, 3D tilt.
  - **Analytics Tabs:** 2-Hour Trends, 7-Day Historical Heatmap, Weather Impact comparison, and Live Alert Archive.
- **Timezone Discipline:** UTC everywhere in backend/SQL; converted to **Cairo local time (`UTC+2`)** only at the UI layer.

---

## Slide 8 — Live Demo Runbook (3 Minutes)
1. **Open Dashboard:** Show the live Cairo map, 18 moving buses, weather sidebar, and 2-hour trend charts. Click **Focus Alexandria** to show instant camera switching.
2. **Trigger Live Jam (`--simulate-jam`):** Person 1 runs `tomtom_producer.py --simulate-jam` (or toggle **Simulate Jam** in Mock Mode).
3. **Show Propagation:** Within 60 seconds, show the corridor turning **Gridlock (Dark Red)** on the dashboard AND the red embed appearing in Discord **`#traffic-alerts`**.
4. **Show Data Quality Gate:** Feed 1 corrupted record (`current_speed_kmh = -5`) → show it blocked and flagged in Discord **`#pipeline-health`**.

---

## Slide 9 — Engineering Challenges & Solutions
| Challenge | Solution |
| :--- | :--- |
| **No public GTFS-RT bus API in Egypt** | Built a 311k-event/day corridor-bound GPS simulator (`BUS_01`–`BUS_18`) alongside real TomTom & Open-Meteo APIs. |
| **Timezone drift across 4 team members** | Enforced strict ISO-8601 UTC (`Z`) in Event Hubs, ASA, and Azure SQL; converted to `UTC+2` only in `dashboard/config.py`. |
| **Parallel development without blocking** | Locked exact JSON, SQL Table, and 5 SQL View contracts + built stateful `USE_MOCK_DATA=True` mode so UI was finished before cloud integration. |
| **Azure for Students credit limits** | Single region (`Poland Central`), 1 SU ASA job stopped between tests, serverless Azure SQL auto-pause (60 min). |

---

## Slide 10 — Defense Q&A Cheat Sheet
- **Q: Why Azure Stream Analytics instead of Databricks?**  
  *A:* True 1–2s real-time alerting without Spark cluster overhead or Medallion batch hop latency.
- **Q: How do you prevent bad API data from corrupting dashboards?**  
  *A:* Person 1's Data Quality Gate validates schemas/ranges pre-ingestion, logs rejects, and alerts `#pipeline-health`.
- **Q: What happens if Azure SQL is temporarily unreachable during the demo?**  
  *A:* The dashboard surfaces a diagnostic banner and cleanly falls back to stateful Mock Mode—plus we have a 2-minute backup video ready.

---

## 2-Minute Backup Video Recording Checklist
Record at **1080p** (OBS Studio or Windows `Win + Alt + R`) once the live pipeline is running:
- [ ] **0:00 – 0:25:** Full dashboard overview (KPI header in Cairo `UTC+2`, Cairo map with 6 corridors & 18 moving buses, Weather sidebar).
- [ ] **0:25 – 0:50:** Click **Focus Alexandria**, hover over a corridor and a moving bus (`BUS_xx`) to show live tooltips.
- [ ] **0:50 – 1:20:** Switch to **2-Hour Trends** and **Baselines & Weather Impact** tabs; hover over Plotly charts.
- [ ] **1:20 – 1:50:** Trigger `--simulate-jam` → show **Gridlock** alert in **Alert Center** + live **Discord `#traffic-alerts`** embed side-by-side.
- [ ] **1:50 – 2:00:** Show **`#pipeline-health`** catching a bad-data test record.