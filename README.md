# NabdMasr (Ù†Ø¨Ø¶ Ù…ØµØ±) â€” Egypt Traffic & Transit Intelligence on Azure

**Real-time spatial traffic monitoring, Azure Stream Analytics, and corridor intelligence for Greater Cairo & Alexandria.**

> **DEPI Phase 5 Graduation Project** Â· Ministry of Communications and Information Technology (MCIT) Â· December 2026  
> **Full Documentation:** **[Download Project Documentation (PDF)](Project_Documentation.pdf)**

---

## Overview

NabdMasr ingests live road speeds (**TomTom Traffic API**), simulated public transit GPS telemetry (**18 buses**), and live weather (**OpenWeatherMap**) into **Azure Event Hubs**, processes congestion metrics and alerts in **Azure Stream Analytics**, persists analytical views in **Azure SQL Database** (`db_egypt_traffic`), and visualizes the network in a **3D Spatial Command Dashboard** across 6 major Egyptian corridors:

`Ring Road` Â· `6th of October Bridge` Â· `26th of July Corridor` Â· `Corniche El Nil` Â· `Salah Salem Road` Â· `Alexandria Corniche`

---

## Architecture

![NabdMasr Architecture](docs/ARCHITECTURE.png)

```mermaid
flowchart LR
    P["Producers (ACI)<br/>TomTom Â· GPS Â· Weather"] --> EH["Azure Event Hubs<br/>evhns-traffic-intelligence"]
    EH --> ASA["Azure Stream Analytics<br/>asa-traffic-intelligence"]
    ASA --> SQL["Azure SQL Database<br/>db_egypt_traffic"]
    SQL --> UI["Live Spatial Dashboard<br/>Streamlit + MapLibre + Chart.js"]
```

---

## Team

| Member | Role |
| :--- | :--- |
| **Ahmed Daoud** *(Team Leader)* | Live Spatial Command Dashboard & Demo Lead |
| **Ahmed Mohammed** | Data Ingestion & Containerized Producers (`producers/`) |
| **Ahmed Hassan** | Azure Event Hubs & Stream Analytics |
| **Omar Ebied** | Azure SQL Database & Analytical Views |

---

## Quick Start

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py --server.port 8501
```

Configure Azure SQL credentials in `.streamlit/secrets.toml` (git-ignored) for **Live SQL Mode**, or run directly in **Mock Mode** out of the box.

Copy `dashboard/.streamlit/secrets.toml.example` to `dashboard/.streamlit/secrets.toml` and fill in your credentials. Producers read `.env` (see `.env.example`).

---

## Repository Layout

| Path | Layer | Owner |
| :--- | :--- | :--- |
| `producers/` | Ingestion (TomTom, GPS simulator, weather) + Dockerfile | Ahmed Mohammed |
| `stream_analytics/asa_query.sql` | Azure Stream Analytics query | Ahmed Hassan |
| `sql/` | Tables (`01_tables.sql`) and views (`02_views.sql`) | Omar Ebied |
| `dashboard/` | Streamlit + MapLibre dashboard, tests | Ahmed Daoud |
| `docs/` | Architecture and documentation images | Team |

See `PROJECT_ROADMAP.md` for locked resource names, schemas and team contracts.

## Project Documentation

![DEPI NabdMasr documentation](docs/nabd-masr-doc.jpeg)
