# Egypt Traffic & Transit Intelligence — Live Command Dashboard (Person 4)

Real-time Streamlit + PyDeck + Plotly command center visualizing Greater Cairo and Alexandria traffic, 18 moving transit buses, Open-Meteo weather, 2-hour streaming trends, 7-day baselines, and critical anomaly alerts.

## Quick Start (Zero-Blocker Mock Mode)

```powershell
py -m pip install -r dashboard/requirements.txt
py -m streamlit run dashboard/app.py
```

By default, if `AZURE_SQL_USER` / `AZURE_SQL_PASSWORD` are not configured, the dashboard launches in **`USE_MOCK_DATA=True`** mode with realistic stateful simulation (18 moving buses + 6 corridors + optional **Simulate Jam** demo trigger).

## Switching to Live Azure SQL (Integration Day)

1. Copy `.env.example` to `.env` at the repository root and fill in the Azure SQL credentials from Person 2:
   - `AZURE_SQL_SERVER`
   - `AZURE_SQL_DB`
   - `AZURE_SQL_USER`
   - `AZURE_SQL_PASSWORD`
   - `USE_MOCK_DATA=False`
2. Ensure your client IP is added to the Azure SQL Server firewall (`sql-traffic-intelligence`) and Person 3 has deployed the 5 SQL views in `db_egypt_traffic`.
3. Launch `py -m streamlit run dashboard/app.py`.

## Deploying to Streamlit Community Cloud

1. Push the repository to GitHub (never commit `.env`).
2. In [share.streamlit.io](https://share.streamlit.io), select `dashboard/app.py` as the main file path.
3. Add your secrets (`AZURE_SQL_SERVER`, `AZURE_SQL_DB`, `AZURE_SQL_USER`, `AZURE_SQL_PASSWORD`, `USE_MOCK_DATA="False"`) in **App Settings → Secrets**.
