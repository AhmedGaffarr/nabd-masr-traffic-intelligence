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

![NabdMasr Architecture](docs/ARCHITECTURE.png)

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
| **Ahmed Hassan** | Azure Cloud Infrastructure, Batch & Real-Time Data Engineering |
| **Omar Ebied** | Azure SQL Database & Analytical Views |

---

## My Contributions — Ahmed Hassan

**Role:** Azure Cloud Infrastructure, Batch & Real-Time Data Engineering

- Designed and implemented a simplified Lambda Architecture supporting real-time traffic analytics and historical batch processing.
- Provisioned and integrated Azure Event Hubs, ADLS Gen2, Azure Stream Analytics, Azure Synapse Analytics, and Azure SQL Database.
- Implemented real-time stream processing using tumbling windows, congestion calculations, anomaly detection, and Azure Functions integration for automated Discord alerts.
- Developed an automated batch ingestion framework comprising one master pipeline, three child pipelines, three Mapping Data Flows, and seven hourly scheduled triggers.
- Implemented hybrid ETL/ELT workflows for Avro data extraction, JSON parsing, SQL staging, and dimensional warehouse loading.
- Enabled incremental loading, parallel processing, batch tracking, duplicate prevention, and failure recovery in collaboration with the database engineering team.
- Configured managed identities and role-based access control (RBAC) for secure service-to-service authentication.
- Validated batch ingestion by successfully processing 12 Avro files containing 3,888 vehicle GPS records, with zero rejected or duplicate records.

**Technologies:** Microsoft Azure · Azure Event Hubs · ADLS Gen2 · Azure Stream Analytics · Azure Synapse Analytics · Azure SQL Database · SQL · Mapping Data Flows · Azure Functions · Apache Avro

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
