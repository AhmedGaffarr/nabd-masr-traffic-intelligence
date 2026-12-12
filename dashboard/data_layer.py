"""Data access layer supporting stateful Mock Mode and Live Azure SQL (pymssql / pyodbc)."""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from config import (
    CORRIDOR_BY_ID,
    CORRIDOR_POLYLINES,
    CORRIDORS,
    VIEW_COLUMNS,
    AppSettings,
    compute_congestion_index,
    compute_status_label,
)


@dataclass
class DashboardDataBundle:
    """Complete dataset powering all dashboard views."""

    corridors: pd.DataFrame
    vehicles: pd.DataFrame
    trends_2h: pd.DataFrame
    baselines: pd.DataFrame
    weather_impact: pd.DataFrame
    live_weather: pd.DataFrame
    alerts: pd.DataFrame
    source_mode: str  # "mock" | "azure_sql"
    last_updated_utc: datetime
    sql_error: str | None = None
    sql_latency_ms: int | None = None
    vehicles_are_live: bool = True
    trends_are_live: bool = True


def _interpolate_polyline(points: list[list[float]], progress: float) -> tuple[float, float, float]:
    """Interpolate (lon, lat, heading_deg) along a multi-point [lon, lat] polyline."""
    if len(points) < 2:
        return points[0][0], points[0][1], 0.0

    clamped = max(0.0, min(1.0, progress))
    segments = len(points) - 1
    scaled = clamped * segments
    idx = min(int(scaled), segments - 1)
    local_t = scaled - idx

    lon1, lat1 = points[idx]
    lon2, lat2 = points[idx + 1]

    lon = lon1 + (lon2 - lon1) * local_t
    lat = lat1 + (lat2 - lat1) * local_t
    heading = (math.degrees(math.atan2(lon2 - lon1, lat2 - lat1)) + 360.0) % 360.0
    return round(lon, 5), round(lat, 5), heading


class MockDataEngine:
    """Stateful mock simulator matching all 5 locked SQL views and 2 SQL tables."""

    def __init__(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)
        self._tick = 0
        self._vehicles: list[dict[str, Any]] = self._init_vehicles()
        self._corridor_baselines: dict[str, float] = {
            "ring_road": 0.42,
            "october_bridge": 0.62,
            "corniche_el_nil": 0.34,
            "salah_salem": 0.24,
            "26_july_corridor": 0.48,
            "alexandria_corniche": 0.21,
        }
        self._alerts_history: list[dict[str, Any]] = self._seed_initial_alerts()
        self._jam_injected_tick: int | None = None

    def _init_vehicles(self) -> list[dict[str, Any]]:
        vehicles: list[dict[str, Any]] = []
        for i in range(18):
            cid = CORRIDORS[i % len(CORRIDORS)]["corridor_id"]
            vehicles.append(
                {
                    "vehicle_id": f"BUS_{i + 1:02d}",
                    "corridor_id": cid,
                    "progress": self._rng.random(),
                    "direction": 1 if i % 2 == 0 else -1,
                }
            )
        return vehicles

    def _seed_initial_alerts(self) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [
            {
                "alert_time": (now - timedelta(minutes=8)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "corridor_id": "october_bridge",
                "city": "Cairo",
                "alert_type": "high_congestion",
                "congestion_index": 0.78,
                "current_speed_kmh": 17.4,
                "severity": "CRITICAL",
            },
            {
                "alert_time": (now - timedelta(minutes=24)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "corridor_id": "ring_road",
                "city": "Cairo",
                "alert_type": "high_congestion",
                "congestion_index": 0.73,
                "current_speed_kmh": 21.6,
                "severity": "CRITICAL",
            },
            {
                "alert_time": (now - timedelta(minutes=52)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "corridor_id": "26_july_corridor",
                "city": "Cairo",
                "alert_type": "low_speed",
                "congestion_index": 0.89,
                "current_speed_kmh": 13.8,
                "severity": "CRITICAL",
            },
        ]

    def _advance_vehicles(self, now_utc: datetime) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        ts_str = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        for v in self._vehicles:
            delta = self._rng.uniform(0.025, 0.055)
            v["progress"] += v["direction"] * delta
            if v["progress"] >= 1.0:
                v["progress"] = 1.0
                v["direction"] = -1
            elif v["progress"] <= 0.0:
                v["progress"] = 0.0
                v["direction"] = 1

            polyline = CORRIDOR_POLYLINES[v["corridor_id"]]
            lon, lat, heading = _interpolate_polyline(polyline, v["progress"])
            if v["direction"] < 0:
                heading = (heading + 180.0) % 360.0

            base_ci = self._corridor_baselines[v["corridor_id"]]
            max_speed = CORRIDOR_BY_ID[v["corridor_id"]]["free_flow_speed_kmh"]
            bus_speed = max(11.0, min(68.0, (max_speed / (1.0 + base_ci)) * self._rng.uniform(0.75, 1.05)))

            rows.append(
                {
                    "vehicle_id": v["vehicle_id"],
                    "corridor_id": v["corridor_id"],
                    "lat": lat,
                    "lon": lon,
                    "speed_kmh": round(bus_speed, 1),
                    "heading_deg": int(round(heading)),
                    "event_time": ts_str,
                }
            )
        return pd.DataFrame(rows, columns=VIEW_COLUMNS["dbo.v_latest_vehicles"])

    def _build_corridors(self, now_utc: datetime, simulate_jam: bool) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        ts_str = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        for c in CORRIDORS:
            cid = c["corridor_id"]
            ff_speed = float(c["free_flow_speed_kmh"])
            ff_tt = float(c["free_flow_travel_time_sec"])

            if simulate_jam and cid == "ring_road":
                avg_speed = round(9.4 + self._rng.uniform(-0.8, 0.8), 1)
                current_tt = round(ff_tt * (ff_speed / max(avg_speed, 5.0)), 1)
                ci = compute_congestion_index(current_tt, ff_tt)
            else:
                wave = 0.06 * math.sin((self._tick + len(cid)) * 0.45)
                ci = max(0.08, min(0.95, self._corridor_baselines[cid] + wave + self._rng.uniform(-0.03, 0.03)))
                current_tt = ff_tt * (1.0 + ci)
                avg_speed = round(max(12.5, ff_speed / (1.0 + ci)), 1)
                ci = compute_congestion_index(current_tt, ff_tt)

            status = compute_status_label(avg_speed, ci)
            rows.append(
                {
                    "corridor_id": cid,
                    "display_name": c["display_name"],
                    "city": c["city"],
                    "lat": c["lat"],
                    "lon": c["lon"],
                    "window_end": ts_str,
                    "avg_speed_kmh": avg_speed,
                    "free_flow_speed_kmh": ff_speed,
                    "congestion_index": round(ci, 3),
                    "status_label": status,
                }
            )

        if simulate_jam and self._jam_injected_tick is None:
            self._jam_injected_tick = self._tick
            self._alerts_history.insert(
                0,
                {
                    "alert_time": ts_str,
                    "corridor_id": "ring_road",
                    "city": "Cairo",
                    "alert_type": "low_speed",
                    "congestion_index": rows[0]["congestion_index"],
                    "current_speed_kmh": rows[0]["avg_speed_kmh"],
                    "severity": "CRITICAL",
                },
            )
        elif not simulate_jam:
            self._jam_injected_tick = None

        return pd.DataFrame(rows, columns=VIEW_COLUMNS["dbo.v_latest_corridor_status"])

    def _build_trends_2h(self, now_utc: datetime, corridors_df: pd.DataFrame) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        latest_by_cid = corridors_df.set_index("corridor_id").to_dict(orient="index")

        # 24 steps of 5 minutes = 2 hours
        for step in range(24, -1, -1):
            ts = (now_utc - timedelta(minutes=step * 5)).strftime("%Y-%m-%dT%H:%M:%SZ")
            for c in CORRIDORS:
                cid = c["corridor_id"]
                if step == 0:
                    speed = latest_by_cid[cid]["avg_speed_kmh"]
                    ci = latest_by_cid[cid]["congestion_index"]
                else:
                    base_ci = self._corridor_baselines[cid]
                    phase = (24 - step) * 0.28 + len(cid) * 0.5
                    ci = max(0.08, min(0.88, base_ci + 0.11 * math.sin(phase)))
                    speed = round(max(13.0, c["free_flow_speed_kmh"] / (1.0 + ci)), 1)
                    ci = round(ci, 3)

                rows.append(
                    {
                        "window_end": ts,
                        "corridor_id": cid,
                        "display_name": c["display_name"],
                        "city": c["city"],
                        "avg_speed_kmh": speed,
                        "congestion_index": ci,
                    }
                )
        return pd.DataFrame(rows, columns=VIEW_COLUMNS["dbo.v_traffic_trends_2h"])

    def _build_baselines(self) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        for c in CORRIDORS:
            ff_speed = c["free_flow_speed_kmh"]
            base_ci = self._corridor_baselines[c["corridor_id"]]
            for day_of_week in range(1, 8):
                # Weekend in Egypt: Friday (6) & Saturday (7) in SQL DATEPART(WEEKDAY)
                weekend_factor = -0.14 if day_of_week in (6, 7) else 0.04
                for hour_utc in range(0, 24):
                    cairo_hour = (hour_utc + 2) % 24
                    morning_peak = 0.24 * math.exp(-((cairo_hour - 9) ** 2) / 6.0)
                    evening_peak = 0.34 * math.exp(-((cairo_hour - 17) ** 2) / 8.0)
                    ci = max(0.06, min(0.92, base_ci + weekend_factor + morning_peak + evening_peak))
                    speed = round(ff_speed / (1.0 + ci), 1)
                    rows.append(
                        {
                            "corridor_id": c["corridor_id"],
                            "display_name": c["display_name"],
                            "day_of_week": day_of_week,
                            "hour_utc": hour_utc,
                            "baseline_speed_kmh": speed,
                            "baseline_congestion_index": round(ci, 3),
                        }
                    )
        return pd.DataFrame(rows, columns=VIEW_COLUMNS["dbo.v_historical_baselines"])

    def _build_weather_impact(self) -> pd.DataFrame:
        rows = [
            {
                "city": "Cairo",
                "weather_condition": "Clear / Dry",
                "avg_speed_kmh": 46.8,
                "avg_congestion_index": 0.38,
                "sample_count": 412,
            },
            {
                "city": "Cairo",
                "weather_condition": "High Wind / Dust",
                "avg_speed_kmh": 37.2,
                "avg_congestion_index": 0.56,
                "sample_count": 64,
            },
            {
                "city": "Cairo",
                "weather_condition": "Rain / Wet Road",
                "avg_speed_kmh": 28.4,
                "avg_congestion_index": 0.74,
                "sample_count": 29,
            },
            {
                "city": "Alexandria",
                "weather_condition": "Clear / Dry",
                "avg_speed_kmh": 49.5,
                "avg_congestion_index": 0.24,
                "sample_count": 388,
            },
            {
                "city": "Alexandria",
                "weather_condition": "High Wind / Dust",
                "avg_speed_kmh": 40.1,
                "avg_congestion_index": 0.43,
                "sample_count": 91,
            },
            {
                "city": "Alexandria",
                "weather_condition": "Rain / Wet Road",
                "avg_speed_kmh": 31.6,
                "avg_congestion_index": 0.65,
                "sample_count": 58,
            },
        ]
        return pd.DataFrame(rows, columns=VIEW_COLUMNS["dbo.v_weather_traffic_impact"])

    def _build_live_weather(self, now_utc: datetime) -> pd.DataFrame:
        ts = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = [
            {
                "event_time": ts,
                "city": "Cairo",
                "temperature_c": round(21.4 + 0.3 * math.sin(self._tick * 0.2), 1),
                "wind_speed_kmh": round(13.8 + self._rng.uniform(-0.6, 0.6), 1),
                "precipitation_mm": 0.0,
                "weather_code": 1,
            },
            {
                "event_time": ts,
                "city": "Alexandria",
                "temperature_c": round(19.2 + 0.2 * math.cos(self._tick * 0.2), 1),
                "wind_speed_kmh": round(21.5 + self._rng.uniform(-0.9, 0.9), 1),
                "precipitation_mm": 0.2,
                "weather_code": 2,
            },
        ]
        return pd.DataFrame(rows, columns=VIEW_COLUMNS["dbo.live_weather"])

    def step(self, simulate_jam: bool = False) -> DashboardDataBundle:
        """Advance simulation by one 10s tick and return a complete DashboardDataBundle."""
        self._tick += 1
        now_utc = datetime.now(timezone.utc)
        corridors_df = self._build_corridors(now_utc, simulate_jam=simulate_jam)
        vehicles_df = self._advance_vehicles(now_utc)
        trends_df = self._build_trends_2h(now_utc, corridors_df)
        baselines_df = self._build_baselines()
        weather_impact_df = self._build_weather_impact()
        live_weather_df = self._build_live_weather(now_utc)
        alerts_df = pd.DataFrame(self._alerts_history, columns=VIEW_COLUMNS["dbo.traffic_alerts"])

        return DashboardDataBundle(
            corridors=corridors_df,
            vehicles=vehicles_df,
            trends_2h=trends_df,
            baselines=baselines_df,
            weather_impact=weather_impact_df,
            live_weather=live_weather_df,
            alerts=alerts_df,
            source_mode="mock",
            last_updated_utc=now_utc,
        )


class AzureSQLDataClient:
    """Queries the 5 locked SQL views and 2 SQL tables in Azure SQL (`db_egypt_traffic`)."""

    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings

    def _connect(self):
        try:
            import pymssql  # type: ignore

            return pymssql.connect(
                server=self._settings.sql_server,
                user=self._settings.sql_user,
                password=self._settings.sql_password,
                database=self._settings.sql_db,
                login_timeout=8,
                timeout=10,
            )
        except ImportError:
            pass

        import pyodbc  # type: ignore

        for driver in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server"):
            if driver in pyodbc.drivers():
                conn_str = (
                    f"DRIVER={{{driver}}};"
                    f"SERVER={self._settings.sql_server};"
                    f"DATABASE={self._settings.sql_db};"
                    f"UID={self._settings.sql_user};"
                    f"PWD={self._settings.sql_password};"
                    "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=8;"
                )
                return pyodbc.connect(conn_str)
        raise RuntimeError(
            "Neither pymssql nor an ODBC SQL Server driver (17/18) is installed in this environment."
        )

    @staticmethod
    def _query_df(cursor, sql: str, expected_columns: list[str]) -> pd.DataFrame:
        cursor.execute(sql)
        rows = cursor.fetchall()
        cols = [col[0] for col in (cursor.description or [])] or expected_columns
        if not rows:
            return pd.DataFrame(columns=cols)
        return pd.DataFrame.from_records(rows, columns=cols)

    def fetch_all(self) -> DashboardDataBundle:
        """Fetch all locked views and tables from Azure SQL."""
        t0 = time.perf_counter()
        conn = self._connect()
        try:
            cursor = conn.cursor()
            corridors = self._query_df(cursor, "SELECT * FROM dbo.v_latest_corridor_status;", VIEW_COLUMNS["dbo.v_latest_corridor_status"])
            vehicles = self._query_df(cursor, "SELECT * FROM dbo.v_latest_vehicles;", VIEW_COLUMNS["dbo.v_latest_vehicles"])
            trends_2h = self._query_df(cursor, "SELECT * FROM dbo.v_traffic_trends_2h ORDER BY window_end ASC;", VIEW_COLUMNS["dbo.v_traffic_trends_2h"])
            vehicles_are_live = not vehicles.empty
            trends_are_live = not trends_2h.empty
            baselines = self._query_df(cursor, "SELECT * FROM dbo.v_historical_baselines;", VIEW_COLUMNS["dbo.v_historical_baselines"])
            weather_impact = self._query_df(cursor, "SELECT * FROM dbo.v_weather_traffic_impact;", VIEW_COLUMNS["dbo.v_weather_traffic_impact"])
            live_weather = self._query_df(
                cursor,
                """
                WITH RankedWeather AS (
                    SELECT *,
                           ROW_NUMBER() OVER (PARTITION BY city ORDER BY event_time DESC) AS rn
                    FROM dbo.live_weather
                )
                SELECT event_time, city, temperature_c, wind_speed_kmh, precipitation_mm, weather_code
                FROM RankedWeather
                WHERE rn = 1;
                """,
                VIEW_COLUMNS["dbo.live_weather"],
            )
            alerts = self._query_df(
                cursor,
                "SELECT TOP 50 alert_time, corridor_id, city, alert_type, congestion_index, current_speed_kmh, severity "
                "FROM dbo.traffic_alerts ORDER BY alert_time DESC;",
                VIEW_COLUMNS["dbo.traffic_alerts"],
            )
        finally:
            conn.close()
        latency_ms = int(round((time.perf_counter() - t0) * 1000))

        return DashboardDataBundle(
            corridors=corridors,
            vehicles=vehicles,
            trends_2h=trends_2h,
            baselines=baselines,
            weather_impact=weather_impact,
            live_weather=live_weather,
            alerts=alerts,
            source_mode="azure_sql",
            last_updated_utc=datetime.now(timezone.utc),
            sql_latency_ms=latency_ms,
            vehicles_are_live=vehicles_are_live,
            trends_are_live=trends_are_live,
        )

    @staticmethod
    def _age_label(ts: Any, now_utc: datetime) -> tuple[float | None, str]:
        if ts is None or pd.isna(ts):
            return None, "No data"
        dt = ts.to_pydatetime() if hasattr(ts, "to_pydatetime") else ts
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        sec = max(0.0, (now_utc - dt).total_seconds())
        if sec < 90:
            return sec, f"{int(round(sec))}s ago"
        if sec < 5400:
            return sec, f"{int(round(sec / 60))}m ago"
        return sec, f"{round(sec / 3600, 1)}h ago"

    def check_health(self) -> dict[str, Any]:
        """Perform a real Azure SQL ping and inspect stream freshness across tables."""
        t0 = time.perf_counter()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1;")
            cur.fetchone()
            ping_ms = int(round((time.perf_counter() - t0) * 1000))

            cur.execute("SELECT MAX(window_end) FROM dbo.live_traffic_status;")
            traffic_max = cur.fetchone()[0]
            cur.execute("SELECT MAX(event_time) FROM dbo.live_vehicles;")
            veh_max = cur.fetchone()[0]
            cur.execute("SELECT COUNT(DISTINCT vehicle_id) FROM dbo.v_latest_vehicles;")
            live_veh_cnt = int(cur.fetchone()[0] or 0)
            cur.execute("SELECT COUNT(*) FROM dbo.traffic_alerts;")
            alert_cnt = int(cur.fetchone()[0] or 0)
        finally:
            conn.close()

        now_utc = datetime.now(timezone.utc)
        t_sec, t_age = self._age_label(traffic_max, now_utc)
        v_sec, v_age = self._age_label(veh_max, now_utc)

        asa_ok = t_sec is not None and t_sec <= 960
        eh_ok = v_sec is not None and v_sec <= 150

        return {
            "ok": True,
            "sql": {"s": "ok", "v": f"{ping_ms} ms", "sub": "db_egypt_traffic · SELECT 1 OK"},
            "asa": {
                "s": "ok" if asa_ok else "warn",
                "v": "Streaming" if asa_ok else "Idle",
                "sub": f"Last traffic batch {t_age} · {alert_cnt} alerts",
            },
            "eh": {
                "s": "ok" if eh_ok else "warn",
                "v": f"{live_veh_cnt} live" if eh_ok else "Paused",
                "sub": f"Last GPS ping {v_age}" if v_sec is not None else "No GPS pings",
            },
        }


def fetch_dashboard_data(
    mock_engine: MockDataEngine,
    settings: AppSettings,
    use_mock: bool,
    simulate_jam: bool = False,
) -> DashboardDataBundle:
    """Return live Azure SQL data when enabled & reachable, otherwise clean Mock Mode data."""
    if use_mock:
        return mock_engine.step(simulate_jam=simulate_jam)

    if not settings.has_sql_credentials:
        bundle = mock_engine.step(simulate_jam=simulate_jam)
        bundle.sql_error = (
            "Azure SQL credentials are not configured yet (AZURE_SQL_USER / AZURE_SQL_PASSWORD). "
            "Showing Mock Mode so the dashboard stays usable."
        )
        return bundle

    try:
        client = AzureSQLDataClient(settings)
        return client.fetch_all()
    except Exception as exc:
        bundle = mock_engine.step(simulate_jam=simulate_jam)
        bundle.sql_error = f"Azure SQL connection failed ({exc}). Falling back to Mock Mode."
        return bundle
