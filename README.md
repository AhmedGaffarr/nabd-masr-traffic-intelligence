# NabdMasr (نبض مصر) — Egypt Traffic & Transit Intelligence on Azure

**Real-Time Spatial Traffic Monitoring, Stream Analytics & Predictive Corridor Intelligence for Greater Cairo & Alexandria**

> **DEPI Graduation Project** · Ministry of Communications and Information Technology (MCIT) · Digital Egypt Pioneers Initiative (DEPI)

| Field | Details |
| :--- | :--- |
| **Project Name** | NabdMasr (نبض مصر) — Egypt Traffic & Transit Intelligence on Azure |
| **Track** | Data Engineering & Cloud Streaming Analytics |
| **Team Leader** | Ahmed Daoud |
| **Team Members** | Ahmed Mohammed (Ingestion), Ahmed Hassan (Stream Analytics), Omar Ebied (Azure SQL & Modeling), Ahmed Daoud (Spatial Dashboard & Presentation) |
| **GitHub Repository** | `https://github.com/ahmeddaoud07/nabd-masr-data-platform` |
| **Submission Date** | December 2026 |
| **Documentation** | **[Download Project Documentation (PDF)](Project_Documentation.pdf)** |

---

## Table of Contents

1. [Project Planning & Management](#1-project-planning--management)
2. [Literature Review](#2-literature-review)
3. [Requirements Gathering](#3-requirements-gathering)
4. [High-Level Architecture & Tech Stack](#4-high-level-architecture--tech-stack)
5. [Repository Structure](#5-repository-structure)
6. [Quick Start (Local Dashboard)](#6-quick-start-local-dashboard)

---

## 1. Project Planning & Management

### 1.1 Project Idea & Overview

**Project Concept:**  
*NabdMasr (نبض مصر)* is an end-to-end, real-time cloud data engineering platform built on Microsoft Azure to ingest, process, store, and visualize live traffic congestion, public transit GPS telemetry, and weather impact across Egypt's busiest arterial corridors in Greater Cairo and Alexandria.

Greater Cairo and Alexandria experience severe, dynamic urban congestion across key corridors such as the Ring Road, 6th of October Bridge, 26th of July Corridor, Corniche El Nil, Salah Salem Road, and Alexandria Corniche. While consumer navigation apps display current road colors, traffic authorities, transit operators, and urban planners lack an open, unified analytical pipeline that combines live corridor speeds, fleet GPS movement, real-time weather conditions, 7-day historical baselines, and automated anomaly alerting in a single operational command center.

**Proposed Solution:**  
The project implements a production-grade Lambda/Streaming pipeline on Microsoft Azure that:

- **Ingests** live traffic flow speeds (TomTom Traffic API), simulated public transit GPS pings (18 buses across 6 corridors), and live weather telemetry (OpenWeatherMap API) via containerized Python producers running on Azure Container Instances (ACI).
- **Streams & Processes** events in real time using Azure Event Hubs and Azure Stream Analytics (ASA) with tumbling/hopping windows to compute Congestion Index (CI), status classifications, and automated critical speed alerts.
- **Stores & Models** live snapshots, 2-hour rolling trends, 7-day × 24-hour historical baselines, weather-impact correlations, and alerts in Azure SQL Database (`db_egypt_traffic`) behind clean analytical views.
- **Visualizes** the entire network in a high-frame-rate, 3D spatial command dashboard (Streamlit + MapLibre GL JS + Chart.js) with zero-flash 10-second live polling, 2-hour replay, guided defense tour, and automatic Mock Mode fallback.

### 1.2 Project Objectives

- **Real-Time Ingestion at Scale:** Continuously stream multi-source telemetry (traffic, GPS, weather) into Azure Event Hubs without manual intervention.
- **Low-Latency Stream Processing:** Calculate corridor-level Congestion Index (`CI`), average speeds, and threshold-based alerts in sub-minute windows via Azure Stream Analytics.
- **Unified Analytical Storage:** Persist real-time and historical metrics in a normalized Azure SQL schema with pre-aggregated views for fast dashboard querying.
- **Actionable Spatial Visualization:** Deliver a 3D map-first operational command center with road-snapped corridors, live vehicle tracking, 2-hour trend analytics, 7-day diurnal baselines, weather impact comparisons, and an interactive Alert Center.
- **Resilience & Cost Efficiency:** Support graceful fallback to Simulation (Mock) Mode if cloud credits pause or network firewalls block SQL, ensuring 100% uptime for live demonstrations.

### 1.3 Project Scope

| In-Scope | Out-of-Scope (Future Enhancements) |
| :--- | :--- |
| • 6 major Egyptian corridors: Ring Road, 6th of October Bridge, Corniche El Nil, Salah Salem Road, 26th of July Corridor, and Alexandria Corniche. | • Physical roadside IoT loop detectors or traffic camera computer-vision feeds. |
| • Real-time traffic flow ingestion from TomTom Traffic API and weather data from OpenWeatherMap API. | • Automated traffic signal control (SCATS/SCOOT actuation). |
| • Simulated real-time transit GPS fleet telemetry (18 vehicles) streaming to Event Hubs. | • Individual commuter PII tracking or mobile app deployment. |
| • Real-time windowing, congestion scoring, and anomaly alerting in Azure Stream Analytics. | • Deep learning / LSTM multi-hour traffic forecasting models. |
| • Relational storage & analytical views in Azure SQL Database (`db_egypt_traffic`). | • Multi-country expansion beyond Egypt (architecture supports future hubs via the 3D World View). |
| • Interactive 3D Spatial Command Dashboard (Map, 2-Hour Trends, 7-Day Baselines & Weather, Alert Center) with Live SQL & Mock modes. | |

### 1.4 Execution Schedule (Project Roadmap)

| Phase | Focus Area | Key Objectives & Deliverables |
| :--- | :--- | :--- |
| **Phase 1** | Architecture & Contract Locking | Define locked Azure resource names, Event Hub topics, JSON schemas, 6 corridor IDs, and SQL tables/views (`PROJECT_ROADMAP.md`). |
| **Phase 2** | Data Producers & Ingestion | Build and containerize `tomtom-producer`, `gps-simulator`, and `weather-producer` on Azure Container Instances streaming into `evhns-traffic-intelligence`. |
| **Phase 3** | Stream Processing | Configure Azure Stream Analytics (`asa-traffic-intelligence`) queries for windowed speed/CI aggregation, GPS pass-through, and automated low-speed/high-CI alerts. |
| **Phase 4** | Storage & Analytical Views | Provision Azure SQL (`sql-traffic-intelligence` / `db_egypt_traffic`), create fact/dimension tables, and build `v_latest_*`, `v_traffic_trends_2h`, `v_historical_baselines`, and `v_weather_traffic_impact` views. |
| **Phase 5** | Spatial Command Dashboard | Build the 3D MapLibre + Streamlit dashboard, road-snapped OSRM polylines, zero-flash local live API (`live_api.py`), smooth Chart.js analytics, and real Azure pipeline health monitor. |
| **Phase 6** | Integration, QA & Defense Prep | Wire live Azure SQL credentials, run automated unit tests (`pytest`) and E2E browser QA, and finalize presentation deck & documentation. |

### 1.5 Team Roles & Responsibilities

| Team Member | Primary Role | Core Responsibilities |
| :--- | :--- | :--- |
| **Ahmed Mohammed** | Data Ingestion & Producers | TomTom Traffic API producer, OpenWeatherMap producer, 18-bus GPS simulator, Dockerization & Azure Container Instances (`traffic-rg`) deployment. |
| **Ahmed Hassan** | Stream Processing & Event Hubs | Azure Event Hubs namespace (`evhns-traffic-intelligence`), Azure Stream Analytics (`asa-traffic-intelligence`) SQL queries, windowing, and alert rules. |
| **Omar Ebied** | Cloud Database & Data Modeling | Azure SQL Server (`sql-traffic-intelligence`) & `db_egypt_traffic` schema, `dim_corridors`, fact tables, analytical views, indexing, and firewall/access management. |
| **Ahmed Daoud** *(Team Leader)* | Live Command Dashboard & Demo Lead | Project coordination, 3D spatial web dashboard (Streamlit + MapLibre GL JS + Chart.js), `live_api.py` zero-flash polling, road-snapped routing, Mock/Live SQL integration, QA testing, and defense presentation. |

### 1.6 Risk Management & Mitigation

| Identified Risk | Impact | Mitigation Strategy |
| :--- | :--- | :--- |
| **Cloud resource pauses or student credit limits** | High | Provide a built-in simulation fallback mode so the dashboard remains operational during offline demos. |
| **External API rate limits (TomTom / OpenWeatherMap)** | Moderate | Schedule producer polling at fixed intervals and cache dashboard API responses locally. |
| **Database firewall blocking dynamic client IPs** | Moderate | Include a live SQL health check in the UI and document IP whitelisting rules for team members. |
| **Late-arriving or missing telemetry windows** | Low | Use Stream Analytics watermarking and handle empty query windows gracefully in the visualization layer. |

### 1.7 Project Success Criteria

- End-to-end live data flow from **Containerized Producers → Event Hubs → Stream Analytics → Azure SQL → Live Dashboard** with sub-minute latency.
- 100% schema adherence to the locked data contract across all 6 corridors, 5 analytical views, and 2 operational tables.
- Accurate, road-snapped 3D spatial visualization with smooth 60fps interaction and zero console errors.
- Automated unit tests (`8/8` passing in `dashboard/tests/test_dashboard.py`) and reproducible local setup.

---

## 2. Literature Review

### 2.1 Background & Context

Urban traffic congestion in megacities like Greater Cairo costs billions of EGP annually in lost productivity, fuel consumption, and emissions. Modern Intelligent Transportation Systems (ITS) rely on cloud-native streaming architectures to transform raw probe-vehicle and API telemetry into real-time operational awareness and historical baseline intelligence.

While global mapping platforms provide consumer turn-by-turn routing, they operate as closed black boxes without exposing historical diurnal congestion matrices, weather-impact correlations, or customizable operational alerting pipelines for local planners and researchers.

### 2.2 Review of Similar Solutions & Platforms

1. **Google Maps / Waze (Consumer Navigation)**
   - *Overview:* Global real-time traffic visualization and crowdsourced incident reporting.
   - *Advantages:* High coverage and familiar consumer UX.
   - *Limitations:* Closed ecosystem; no access to raw historical baselines, custom SQL analytics, or transit fleet telemetry integration.
2. **TomTom Move (Enterprise Traffic Analytics)**
   - *Overview:* Commercial traffic analytics portal providing speed profiles and origin-destination studies.
   - *Advantages:* High-precision probe data and corridor benchmarking.
   - *Limitations:* Expensive enterprise licensing; not tailored for open-source Azure streaming pipelines or custom public transit overlays.

### 2.3 Comparative Analysis

| Feature | Google Maps / Waze | TomTom Move | NabdMasr (Ours) |
| :--- | :--- | :--- | :--- |
| **Live Corridor Speeds** | Yes | Yes | **Automated Real-Time (TomTom + ASA)** |
| **Transit Fleet GPS Overlay** | Partial | No | **Live 18-Bus Telemetry Stream** |
| **7-Day × 24-Hour Baselines** | Hidden | Paid | **Open SQL Views & Interactive Matrix** |
| **Weather Impact Analytics** | No | No | **Live Clear vs. Rain/Wind Correlation** |
| **Automated Alert Pipeline** | Consumer Only | Enterprise | **Custom ASA Threshold Alerts** |
| **Open Cloud Architecture** | Closed | Closed | **100% Reproducible Azure Pipeline** |

### 2.4 Differentiation & Project Value

- **End-to-End Cloud Ownership:** Demonstrates a complete, transparent Azure streaming stack rather than a static CSV dashboard.
- **Multi-Stream Correlation:** Joins live traffic flow, transit GPS, and weather telemetry into unified SQL analytical views.
- **Operational Command UX:** Combines 3D spatial mapping (Daylight 3D, Satellite, Night), 2-hour timeline replay, guided tour, and presentation mode in one interface.

### 2.5 Key References

1. Microsoft Azure Architecture Center – *Real-Time Analytics on Big Data Architecture (Event Hubs + Stream Analytics + Azure SQL)*.
2. TomTom Developer Portal – *Traffic Flow Segment Data API v4*.
3. OpenWeatherMap – *Current Weather Data API v2.5*.
4. MapLibre GL JS & OpenStreetMap / OSRM – *Vector Tile Rendering & Road-Snapped Routing*.

---

## 3. Requirements Gathering

### 3.1 Stakeholder Identification & Personas

| Beneficiary Group | Their Needs | How the Project Solves It |
| :--- | :--- | :--- |
| **Traffic Control Operators** | Instant visibility into bottlenecks, severe slowdowns, and active incidents. | Live 3D map with color-coded congestion, top-right incident pill, and real-time Alert Center. |
| **Transit & Fleet Managers** | Live bus locations, speeds, and corridor delays affecting schedules. | Real-time GPS vehicle layer with smooth interpolation and per-corridor speed metrics. |
| **Urban Planners & Analysts** | Historical rush-hour patterns and weather impact on road capacity. | 7-Day × 24-Hour Congestion Matrix, 24h diurnal speed curve, and Clear vs. Rain/Wind impact charts. |
| **Technical Evaluators / Instructors** | Proof of live cloud connectivity, stream freshness, and architectural rigor. | Built-in **Azure Pipeline Health** monitor (`SELECT 1` latency + Event Hubs / ASA freshness) and Guided Tour. |

### 3.2 Data Sources

- **TomTom Traffic Flow API:** Real-time `currentSpeed`, `freeFlowSpeed`, and road closure status for 6 Egyptian corridors.
- **Transit GPS Simulator:** Continuous JSON telemetry (`vehicle_id`, `corridor_id`, `lat`, `lon`, `speed_kmh`, `heading_deg`, `event_time`) for 18 simulated buses.
- **OpenWeatherMap API:** Live temperature, wind speed, visibility, and weather condition for Cairo and Alexandria.
- **OSRM / OpenStreetMap:** Road-snapped corridor geometries stored locally in `dashboard/corridor_routes.json`.

### 3.3 Functional Requirements

| Area | Functional Requirement |
| :--- | :--- |
| **Real-Time Ingestion** | Ingest traffic, GPS, and weather JSON payloads continuously into Azure Event Hubs. |
| **Stream Processing** | Compute windowed average speed, Congestion Index (`CI`), status labels, and trigger critical alerts in Azure Stream Analytics. |
| **Analytical Storage** | Store processed outputs in Azure SQL (`db_egypt_traffic`) and expose 5 locked analytical views (`v_latest_corridor_status`, `v_latest_vehicles`, `v_traffic_trends_2h`, `v_historical_baselines`, `v_weather_traffic_impact`). |
| **Interactive Mapping** | Render 6 road-snapped corridors and live vehicles on a 3D map with Daylight, Satellite, and Night themes plus Cairo/Alexandria/All Egypt camera presets. |
| **Analytics & Alerting** | Provide 2-Hour Trends, 7-Day Baselines & Weather Impact, and a filterable Alert Center with 12-hour Cairo timestamps. |
| **Live Health & Fallback** | Verify Azure SQL connectivity (`SELECT 1`) and stream freshness on demand, with seamless Live SQL / Mock Mode switching. |

### 3.4 Non-Functional Requirements

| Category | Requirement Specification |
| :--- | :--- |
| **Performance** | Smooth 60fps map navigation and zero-flash 10-second background data refreshes without re-animating charts. |
| **Reliability** | Automatic fallback to Mock Mode if Azure SQL is unreachable (`40615` firewall or network drop) with zero crashes. |
| **Security** | Database credentials stored exclusively in `.streamlit/secrets.toml` / `.env` (git-ignored); never committed to source control. |
| **Maintainability** | Modular Python data layer (`data_layer.py`, `live_api.py`, `spatial_app.py`) covered by automated `pytest` unit tests. |

---

## 4. High-Level Architecture & Tech Stack

```mermaid
flowchart LR
    subgraph Sources["1. Data Sources & Producers (ACI)"]
        T["TomTom Traffic API<br/>(tomtom-producer)"]
        G["Transit Fleet Telemetry<br/>(gps-simulator)"]
        W["OpenWeatherMap API<br/>(weather-producer)"]
    end

    subgraph Streaming["2. Ingestion & Stream Processing (Azure)"]
        EH["Azure Event Hubs<br/>evhns-traffic-intelligence"]
        ASA["Azure Stream Analytics<br/>asa-traffic-intelligence"]
    end

    subgraph Storage["3. Analytical Storage (Azure SQL)"]
        SQL["Azure SQL Database<br/>db_egypt_traffic<br/>(Tables & 5 Locked Views)"]
    end

    subgraph Serving["4. Spatial Command Dashboard"]
        API["Local Live API<br/>live_api.py (:8509)"]
        UI["Streamlit + MapLibre GL JS<br/>+ Chart.js (:8501)"]
    end

    T --> EH
    G --> EH
    W --> EH
    EH --> ASA
    ASA --> SQL
    SQL --> API
    API --> UI
```

### Tech Stack

- **Cloud & Streaming:** Microsoft Azure (Container Instances, Event Hubs, Stream Analytics, Azure SQL Database)
- **Backend & Data Layer:** Python 3.11+, `pymssql`, `pandas`, `streamlit`, `ThreadingHTTPServer` (`live_api.py`)
- **Frontend & Spatial Engine:** MapLibre GL JS (3D buildings, Satellite/Daylight/Night styles, 3D Globe), Chart.js (in-place smooth updates), HTML5/CSS3 Liquid Glass UI
- **Testing:** `pytest` (unit & payload contract tests), `node --check` (frontend syntax verification)

---

## 5. Repository Structure

```text
nabd-masr-data-platform/
├── Project_Documentation.pdf          # DEPI Phase 5 Graduation Project Documentation
├── README.md                          # Project overview, architecture & setup guide
├── .env.example                       # Environment variable template (safe, no secrets)
├── .gitignore                         # Ignores .streamlit/secrets.toml, .env, caches
├── producers/                         # Person 1: Azure Container Instances (ACI) producers
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── tomtom_producer.py             # Real-time TomTom Traffic Flow API producer
│   ├── gps_simulator.py               # 18-bus transit GPS telemetry simulator
│   ├── weather_producer.py            # OpenWeatherMap producer (Cairo & Alexandria)
│   ├── data_quality.py                # Schema & payload validation helpers
│   └── health_monitor.py              # Producer heartbeat & diagnostics
├── dashboard/                         # Person 4: Live Spatial Command Dashboard
│   ├── app.py                         # Streamlit entrypoint
│   ├── live_api.py                    # Zero-flash local HTTP API (:8509)
│   ├── config.py                      # Locked corridor metadata & settings loader
│   ├── data_layer.py                  # Azure SQL (pymssql) + Mock fallback data layer
│   ├── mock_data.py                   # Deterministic simulation generator
│   ├── corridor_routes.json           # Road-snapped OSRM polylines for 6 corridors
│   ├── requirements.txt
│   ├── components/
│   │   ├── spatial_app.py             # Payload builder & 12h Cairo time formatter
│   │   └── spatial_frontend/
│   │       └── index.html             # MapLibre GL JS 3D map, Chart.js & Liquid Glass UI
│   ├── scripts/
│   │   └── fetch_real_routes.py       # OSRM road-snapping utility
│   └── tests/
│       └── test_dashboard.py          # Automated pytest suite (8/8 passing)
└── presentation/
    └── PRESENTATION_DECK.md           # Defense slides & live demo script
```

---

## 6. Quick Start (Local Dashboard)

### Prerequisites
- Python 3.11+
- Azure SQL credentials in `.streamlit/secrets.toml` *(optional — runs in Mock Mode automatically if omitted)*

### 1. Install Dependencies
```bash
pip install -r dashboard/requirements.txt
pip install pymssql
```

### 2. Configure Secrets (for Live Azure SQL Mode)
Create `.streamlit/secrets.toml` (already git-ignored):
```toml
AZURE_SQL_SERVER = "sql-traffic-intelligence.database.windows.net"
AZURE_SQL_DB = "db_egypt_traffic"
AZURE_SQL_USER = "<your-sql-user>"
AZURE_SQL_PASSWORD = "<your-sql-password>"
```

### 3. Run the Dashboard
```bash
streamlit run dashboard/app.py --server.port 8501
```
Open **http://localhost:8501** in your browser.

### 4. Run Unit Tests
```bash
pytest dashboard/tests/test_dashboard.py -q
```