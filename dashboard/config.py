"""Locked contracts, corridor geometry, semantic palettes, and settings for the dashboard."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

CAIRO_TZ = timezone(timedelta(hours=2), name="Cairo (UTC+2)")

# Locked 6 corridors from PROJECT_ROADMAP.md Section 2.2
CORRIDORS: list[dict[str, Any]] = [
    {
        "corridor_id": "ring_road",
        "display_name": "Ring Road",
        "city": "Cairo",
        "lat": 30.0880,
        "lon": 31.3290,
        "free_flow_speed_kmh": 90.0,
        "free_flow_travel_time_sec": 180,
    },
    {
        "corridor_id": "october_bridge",
        "display_name": "6th of October Bridge",
        "city": "Cairo",
        "lat": 30.0561,
        "lon": 31.2394,
        "free_flow_speed_kmh": 65.0,
        "free_flow_travel_time_sec": 150,
    },
    {
        "corridor_id": "corniche_el_nil",
        "display_name": "Corniche El Nil",
        "city": "Cairo",
        "lat": 30.0444,
        "lon": 31.2286,
        "free_flow_speed_kmh": 60.0,
        "free_flow_travel_time_sec": 165,
    },
    {
        "corridor_id": "salah_salem",
        "display_name": "Salah Salem Road",
        "city": "Cairo",
        "lat": 30.0680,
        "lon": 31.2980,
        "free_flow_speed_kmh": 70.0,
        "free_flow_travel_time_sec": 160,
    },
    {
        "corridor_id": "26_july_corridor",
        "display_name": "26th of July Corridor",
        "city": "Cairo",
        "lat": 30.0609,
        "lon": 31.1850,
        "free_flow_speed_kmh": 90.0,
        "free_flow_travel_time_sec": 170,
    },
    {
        "corridor_id": "alexandria_corniche",
        "display_name": "Alexandria Corniche",
        "city": "Alexandria",
        "lat": 31.2094,
        "lon": 29.9097,
        "free_flow_speed_kmh": 60.0,
        "free_flow_travel_time_sec": 155,
    },
]

CORRIDOR_BY_ID: dict[str, dict[str, Any]] = {c["corridor_id"]: c for c in CORRIDORS}
LOCKED_CORRIDOR_IDS: tuple[str, ...] = tuple(c["corridor_id"] for c in CORRIDORS)

# Fallback polylines [lon, lat] overridden by real OSRM road-snapped routes in corridor_routes.json
_FALLBACK_POLYLINES: dict[str, list[list[float]]] = {
    "ring_road": [
        [31.3480, 30.1180],
        [31.3390, 30.1040],
        [31.3290, 30.0880],
        [31.3200, 30.0640],
        [31.3120, 30.0360],
        [31.3010, 30.0080],
        [31.2850, 29.9780],
    ],
    "october_bridge": [
        [31.2020, 30.0440],
        [31.2150, 30.0490],
        [31.2280, 30.0535],
        [31.2394, 30.0561],
        [31.2510, 30.0585],
        [31.2640, 30.0620],
    ],
    "corniche_el_nil": [
        [31.2260, 30.0060],
        [31.2272, 30.0240],
        [31.2286, 30.0444],
        [31.2305, 30.0610],
        [31.2345, 30.0790],
    ],
    "salah_salem": [
        [31.2650, 30.0350],
        [31.2780, 30.0480],
        [31.2900, 30.0590],
        [31.2980, 30.0680],
        [31.3120, 30.0820],
        [31.3250, 30.0950],
    ],
    "26_july_corridor": [
        [31.1150, 30.0550],
        [31.1400, 30.0575],
        [31.1640, 30.0595],
        [31.1850, 30.0609],
        [31.2050, 30.0618],
        [31.2210, 30.0622],
    ],
    "alexandria_corniche": [
        [29.8820, 31.1960],
        [29.8950, 31.2025],
        [29.9097, 31.2094],
        [29.9280, 31.2190],
        [29.9460, 31.2300],
        [29.9650, 31.2450],
    ],
}


def _load_corridor_polylines() -> dict[str, list[list[float]]]:
    routes_file = Path(__file__).resolve().parent / "corridor_routes.json"
    if routes_file.exists():
        try:
            loaded = json.loads(routes_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and all(cid in loaded for cid in LOCKED_CORRIDOR_IDS):
                return loaded
        except Exception:
            pass
    return _FALLBACK_POLYLINES


CORRIDOR_POLYLINES: dict[str, list[list[float]]] = _load_corridor_polylines()

# Locked semantic status colors from PROJECT_ROADMAP.md Section 2.4
STATUS_COLORS: dict[str, str] = {
    "Free Flow": "#22C55E",
    "Moderate": "#EAB308",
    "Heavy": "#F97316",
    "Severe": "#EF4444",
    "Gridlock": "#991B1B",
}

STATUS_RGB: dict[str, list[int]] = {
    "Free Flow": [34, 197, 94],
    "Moderate": [234, 179, 8],
    "Heavy": [249, 115, 22],
    "Severe": [239, 68, 68],
    "Gridlock": [153, 27, 27],
}

STATUS_ORDER: list[str] = ["Free Flow", "Moderate", "Heavy", "Severe", "Gridlock"]

# Locked SQL column contracts (Section 2.5 & 2.5b)
VIEW_COLUMNS: dict[str, list[str]] = {
    "dbo.v_latest_corridor_status": [
        "corridor_id",
        "display_name",
        "city",
        "lat",
        "lon",
        "window_end",
        "avg_speed_kmh",
        "free_flow_speed_kmh",
        "congestion_index",
        "status_label",
    ],
    "dbo.v_latest_vehicles": [
        "vehicle_id",
        "corridor_id",
        "lat",
        "lon",
        "speed_kmh",
        "heading_deg",
        "event_time",
    ],
    "dbo.v_traffic_trends_2h": [
        "window_end",
        "corridor_id",
        "display_name",
        "city",
        "avg_speed_kmh",
        "congestion_index",
    ],
    "dbo.v_historical_baselines": [
        "corridor_id",
        "display_name",
        "day_of_week",
        "hour_utc",
        "baseline_speed_kmh",
        "baseline_congestion_index",
    ],
    "dbo.v_weather_traffic_impact": [
        "city",
        "weather_condition",
        "avg_speed_kmh",
        "avg_congestion_index",
        "sample_count",
    ],
    "dbo.live_weather": [
        "event_time",
        "city",
        "temperature_c",
        "wind_speed_kmh",
        "precipitation_mm",
        "weather_code",
    ],
    "dbo.traffic_alerts": [
        "alert_time",
        "corridor_id",
        "city",
        "alert_type",
        "congestion_index",
        "current_speed_kmh",
        "severity",
    ],
}

# Open-Meteo WMO Weather interpretation codes
WMO_WEATHER_CODES: dict[int, tuple[str, str]] = {
    0: ("Clear Sky", "☀️"),
    1: ("Mainly Clear", "🌤️"),
    2: ("Partly Cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"),
    48: ("Depositing Rime Fog", "🌫️"),
    51: ("Light Drizzle", "🌦️"),
    53: ("Moderate Drizzle", "🌦️"),
    55: ("Dense Drizzle", "🌧️"),
    61: ("Slight Rain", "🌧️"),
    63: ("Moderate Rain", "🌧️"),
    65: ("Heavy Rain", "⛈️"),
    71: ("Light Snow", "🌨️"),
    80: ("Slight Rain Showers", "🌦️"),
    81: ("Moderate Rain Showers", "🌧️"),
    82: ("Violent Rain Showers", "⛈️"),
    95: ("Thunderstorm", "⛈️"),
}

MAP_STYLES: dict[str, str] = {
    "3D Dark": "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
    "Satellite Hybrid": "satellite_hybrid",
    "3D Streets": "https://tiles.openfreemap.org/styles/liberty",
}

CAMERA_PRESETS: dict[str, dict[str, float]] = {
    "Cairo": {"latitude": 30.0560, "longitude": 31.2500, "zoom": 11.1},
    "Alexandria": {"latitude": 31.2150, "longitude": 29.9200, "zoom": 12.1},
    "All Egypt": {"latitude": 30.6500, "longitude": 30.6000, "zoom": 7.1},
}


def compute_congestion_index(current_travel_time_sec: float, free_flow_travel_time_sec: float) -> float:
    """Compute congestion_index using the locked formula from Section 2.4."""
    if free_flow_travel_time_sec <= 0:
        return 0.0
    return round((current_travel_time_sec - free_flow_travel_time_sec) / float(free_flow_travel_time_sec), 4)


def compute_status_label(avg_speed_kmh: float, congestion_index: float) -> str:
    """Evaluate status_label using the exact precedence in streaming/asa_query.sql."""
    if avg_speed_kmh < 15.0:
        return "Gridlock"
    if congestion_index > 0.70:
        return "Severe"
    if congestion_index >= 0.50:
        return "Heavy"
    if congestion_index >= 0.30:
        return "Moderate"
    return "Free Flow"


def decode_weather_code(code: int) -> tuple[str, str]:
    """Return (label, icon) for an Open-Meteo WMO weather code."""
    return WMO_WEATHER_CODES.get(int(code), ("Variable", "🌤️"))


def to_cairo_time(value: Any) -> datetime:
    """Convert a UTC datetime, ISO-8601 string, or pandas Timestamp to Cairo local time (UTC+2)."""
    if isinstance(value, str):
        normalized = value.strip()
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"
        dt = datetime.fromisoformat(normalized)
    elif hasattr(value, "to_pydatetime"):
        dt = value.to_pydatetime()
    elif isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.now(timezone.utc)

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(CAIRO_TZ)


def format_cairo_time(value: Any, fmt: str = "%H:%M:%S") -> str:
    """Format a UTC timestamp as Cairo local time string."""
    return to_cairo_time(value).strftime(fmt)


def _read_secret_or_env(key: str, default: str = "") -> str:
    """Read configuration from environment variables first, then Streamlit secrets, then local secrets.toml."""
    val = os.getenv(key)
    if val is not None and val != "":
        return val
    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    try:
        import tomllib

        base = Path(__file__).resolve()
        for candidate in (base.parents[1] / ".streamlit" / "secrets.toml", base.parent / ".streamlit" / "secrets.toml"):
            if candidate.exists():
                data = tomllib.loads(candidate.read_text(encoding="utf-8"))
                if key in data and str(data[key]).strip() != "":
                    return str(data[key]).strip()
    except Exception:
        pass
    return default


@dataclass(frozen=True)
class AppSettings:
    """Runtime settings for Azure SQL and Mock Mode."""

    use_mock_default: bool
    sql_server: str
    sql_db: str
    sql_user: str
    sql_password: str

    @property
    def has_sql_credentials(self) -> bool:
        return bool(
            self.sql_server
            and self.sql_db
            and self.sql_user
            and self.sql_password
            and not self.sql_user.startswith("<")
            and not self.sql_password.startswith("<")
        )


def load_settings() -> AppSettings:
    """Load runtime settings from .env / environment / st.secrets."""
    sql_server = _read_secret_or_env("AZURE_SQL_SERVER", "sql-traffic-intelligence.database.windows.net")
    sql_db = _read_secret_or_env("AZURE_SQL_DB", "db_egypt_traffic")
    sql_user = _read_secret_or_env("AZURE_SQL_USER", "")
    sql_password = _read_secret_or_env("AZURE_SQL_PASSWORD", "")

    raw_mock = _read_secret_or_env("USE_MOCK_DATA", "")
    if raw_mock:
        use_mock_default = raw_mock.strip().lower() in {"1", "true", "yes", "on"}
    else:
        has_creds = bool(sql_user and sql_password and not sql_user.startswith("<"))
        use_mock_default = not has_creds

    return AppSettings(
        use_mock_default=use_mock_default,
        sql_server=sql_server,
        sql_db=sql_db,
        sql_user=sql_user,
        sql_password=sql_password,
    )
