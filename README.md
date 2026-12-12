# NabdMasr (نبض مصر) — Egypt Traffic & Transit Intelligence on Azure

**Real-time spatial traffic monitoring, Azure Stream Analytics, and corridor intelligence for Greater Cairo & Alexandria.**

> **DEPI Phase 5 Graduation Project** · Ministry of Communications and Information Technology (MCIT) · December 2026  
> **Full Documentation:** **[Download Project Documentation (PDF)](Project_Documentation.pdf)**

---

## Overview

NabdMasr ingests live road speeds (**TomTom Traffic API**), simulated public transit GPS telemetry (**18 buses**), and live weather (**OpenWeatherMap**) into **Azure Event Hubs**, processes congestion metrics and alerts in **Azure Stream Analytics**, persists analytical views in **Azure SQL Database** (`db_egypt_traffic`), and visualizes the network in a **3D Spatial Command Dashboard** across 6 major Egyptian corridors:

`Ring Road` · `6th of October Bridge` · `26th of July Corridor` · `Corniche El Nil` · `Salah Salem Road` · `Alexandria Corniche`

---

## Architecture

```mermaid
flowchart LR
    P["Producers (ACI)<br/>TomTom · GPS · Weather"] --> EH["Azure Event Hubs<br/>evhns-traffic-intelligence"]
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
| **Omar Ebied** | Cloud Database & Data Modeling |

---

## Quick Start

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py --server.port 8501
```

Configure Azure SQL credentials in `.streamlit/secrets.toml` (git-ignored) for **Live SQL Mode**, or run directly in **Mock Mode** out of the box.


## Cloud Database & Data Modeling

See [Cloud Database & Data Modeling implementation](cloud-database-data-modeling/README.md) for staging and the three-star DWH, transactional loaders, five analytics views, the Discord Azure Function, local SQL tests and deployment instructions. Current verification and remaining batch integration work are documented there.
