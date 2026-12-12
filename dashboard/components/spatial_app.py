"""Full-bleed Apple Maps macOS Sequoia Daylight Spatial Command Center (MapLibre GL JS + Chart.js)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit.components.v1 as components

from config import (
    CAMERA_PRESETS,
    CORRIDOR_BY_ID,
    CORRIDOR_POLYLINES,
    STATUS_COLORS,
    STATUS_ORDER,
    decode_weather_code,
    format_cairo_time,
    to_cairo_time,
)
from data_layer import DashboardDataBundle

FRONTEND_DIR = Path(__file__).resolve().parent / "spatial_frontend"
_SPATIAL_COMPONENT = components.declare_component("spatial_command", path=str(FRONTEND_DIR))

RTL_PLUGIN_URL = "https://unpkg.com/@mapbox/mapbox-gl-rtl-text@0.2.3/mapbox-gl-rtl-text.min.js"
OPENFREEMAP_LIBERTY = "https://tiles.openfreemap.org/styles/liberty"
CARTO_DARK_MATTER = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
OPENFREEMAP_PLANET = "https://tiles.openfreemap.org/planet"
ESRI_SATELLITE_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
ESRI_LABELS_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}"


SIM_ROUTES: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    "ring_road": ((30.0880, 31.3290), (29.9780, 31.2850)),
    "october_bridge": ((30.0480, 31.2100), (30.0620, 31.2550)),
    "corniche_el_nil": ((30.0150, 31.2280), (30.0750, 31.2350)),
    "salah_salem": ((30.0350, 31.2650), (30.0950, 31.3250)),
    "26_july_corridor": ((30.0580, 31.1200), (30.0620, 31.2150)),
    "alexandria_corniche": ((31.1980, 29.8850), (31.2450, 29.9650)),
}


def _calc_route_progress(cid: str, lat: float, lon: float) -> float | None:
    """Project a simulator GPS point onto its SIM_ROUTES segment and orient to CORRIDOR_POLYLINES."""
    route = SIM_ROUTES.get(cid)
    poly = CORRIDOR_POLYLINES.get(cid)
    if not route or not poly:
        return None
    (slat, slon), (elat, elon) = route
    dlat = elat - slat
    dlon = elon - slon
    denom = dlat * dlat + dlon * dlon
    if denom <= 0:
        return 0.0
    t = max(0.0, min(1.0, ((lat - slat) * dlat + (lon - slon) * dlon) / denom))
    p0_lon, p0_lat = poly[0]
    d_start = (p0_lat - slat) ** 2 + (p0_lon - slon) ** 2
    d_end = (p0_lat - elat) ** 2 + (p0_lon - elon) ** 2
    if d_end < d_start:
        t = 1.0 - t
    return round(t, 5)


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        if val is None or pd.isna(val):
            return default
        return float(val)
    except Exception:
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        if val is None or pd.isna(val):
            return default
        return int(float(val))
    except Exception:
        return default


def _fmt_12h(val: Any, with_seconds: bool = False) -> str:
    dt = val if hasattr(val, "hour") else to_cairo_time(val)
    h24 = dt.hour
    ampm = "AM" if h24 < 12 else "PM"
    h12 = h24 % 12 or 12
    if with_seconds:
        return f"{h12}:{dt.minute:02d}:{dt.second:02d} {ampm}"
    return f"{h12}:{dt.minute:02d} {ampm}"


def build_spatial_payload(bundle: DashboardDataBundle, default_style: str = "Daylight 3D") -> dict[str, Any]:
    """Serialize DashboardDataBundle into a clean, JSON-ready payload for the spatial web app."""
    corridors_sorted = bundle.corridors.sort_values("congestion_index", ascending=False) if not bundle.corridors.empty else bundle.corridors
    corridors_list: list[dict[str, Any]] = []
    for _, row in corridors_sorted.iterrows():
        cid = str(row["corridor_id"])
        status = str(row["status_label"])
        corridors_list.append(
            {
                "corridor_id": cid,
                "display_name": str(row["display_name"]),
                "city": str(row["city"]),
                "lat": _safe_float(row["lat"]),
                "lon": _safe_float(row["lon"]),
                "avg_speed_kmh": round(_safe_float(row["avg_speed_kmh"]), 1),
                "free_flow_speed_kmh": round(_safe_float(row["free_flow_speed_kmh"]), 0),
                "congestion_index": round(_safe_float(row["congestion_index"]), 2),
                "status_label": status,
                "color": STATUS_COLORS.get(status, "#0071E3"),
                "cairo_time": _fmt_12h(row["window_end"], with_seconds=False) + " Cairo",
                "polyline": CORRIDOR_POLYLINES.get(cid, [[_safe_float(row["lon"]), _safe_float(row["lat"])]]),
            }
        )

    vehicles_list: list[dict[str, Any]] = []
    for _, v in bundle.vehicles.iterrows():
        cid = str(v["corridor_id"])
        v_lat = _safe_float(v["lat"])
        v_lon = _safe_float(v["lon"])
        vehicles_list.append(
            {
                "vehicle_id": str(v["vehicle_id"]),
                "corridor_id": cid,
                "corridor_name": CORRIDOR_BY_ID.get(cid, {}).get("display_name", cid),
                "lat": v_lat,
                "lon": v_lon,
                "speed_kmh": round(_safe_float(v["speed_kmh"]), 1),
                "heading_deg": _safe_int(v["heading_deg"]),
                "cairo_time": _fmt_12h(v["event_time"], with_seconds=True) + " Cairo",
                "route_progress": _calc_route_progress(cid, v_lat, v_lon),
            }
        )

    weather_list: list[dict[str, Any]] = []
    for _, w in bundle.live_weather.iterrows():
        wcode = _safe_int(w["weather_code"])
        cond_label, _ = decode_weather_code(wcode)
        weather_list.append(
            {
                "city": str(w["city"]),
                "temperature_c": round(_safe_float(w["temperature_c"]), 1),
                "wind_speed_kmh": round(_safe_float(w["wind_speed_kmh"]), 1),
                "precipitation_mm": round(_safe_float(w["precipitation_mm"]), 1),
                "weather_code": wcode,
                "condition_label": cond_label,
                "cairo_time": _fmt_12h(w["event_time"], with_seconds=False),
            }
        )

    trends_list: list[dict[str, Any]] = []
    if not bundle.trends_2h.empty:
        tdf = bundle.trends_2h.copy()
        tdf["cairo_dt"] = tdf["window_end"].apply(lambda v: to_cairo_time(v))
        tdf = tdf.sort_values("cairo_dt")
        for _, t in tdf.iterrows():
            trends_list.append(
                {
                    "cairo_time": _fmt_12h(t["cairo_dt"], with_seconds=False),
                    "ts_ms": int(t["cairo_dt"].timestamp() * 1000),
                    "corridor_id": str(t["corridor_id"]),
                    "display_name": str(t["display_name"]),
                    "city": str(t["city"]),
                    "avg_speed_kmh": round(_safe_float(t["avg_speed_kmh"]), 1),
                    "congestion_index": round(_safe_float(t["congestion_index"]), 2),
                }
            )

    baselines_list: list[dict[str, Any]] = []
    for _, b in bundle.baselines.iterrows():
        baselines_list.append(
            {
                "corridor_id": str(b["corridor_id"]),
                "display_name": str(b["display_name"]),
                "day_of_week": _safe_int(b["day_of_week"], 1),
                "hour_cairo": (_safe_int(b["hour_utc"]) + 2) % 24,
                "baseline_speed_kmh": round(_safe_float(b["baseline_speed_kmh"]), 1),
                "baseline_congestion_index": round(_safe_float(b["baseline_congestion_index"]), 2),
            }
        )

    weather_impact_list: list[dict[str, Any]] = []
    for _, wi in bundle.weather_impact.iterrows():
        weather_impact_list.append(
            {
                "city": str(wi["city"]),
                "weather_condition": str(wi["weather_condition"]),
                "avg_speed_kmh": round(_safe_float(wi["avg_speed_kmh"]), 1),
                "avg_congestion_index": round(_safe_float(wi["avg_congestion_index"]), 2),
                "sample_count": _safe_int(wi["sample_count"]),
            }
        )

    alerts_list: list[dict[str, Any]] = []
    if not bundle.alerts.empty:
        adf = bundle.alerts.sort_values("alert_time", ascending=False).head(50)
        for _, a in adf.iterrows():
            cid = str(a["corridor_id"])
            alerts_list.append(
                {
                    "cairo_time": _fmt_12h(a["alert_time"], with_seconds=True),
                    "cairo_date_time": format_cairo_time(a["alert_time"], "%d %b") + " · " + _fmt_12h(a["alert_time"], with_seconds=False),
                    "corridor_id": cid,
                    "display_name": CORRIDOR_BY_ID.get(cid, {}).get("display_name", cid),
                    "city": str(a["city"]),
                    "alert_type": str(a["alert_type"]).replace("_", " ").title(),
                    "congestion_index": round(_safe_float(a["congestion_index"]), 2),
                    "current_speed_kmh": round(_safe_float(a["current_speed_kmh"]), 1),
                    "severity": str(a["severity"]),
                }
            )

    cairo_df = bundle.corridors[bundle.corridors["city"] == "Cairo"]
    alex_df = bundle.corridors[bundle.corridors["city"] == "Alexandria"]
    cairo_avg = round(float(cairo_df["avg_speed_kmh"].mean()), 1) if not cairo_df.empty else 0.0
    alex_avg = round(float(alex_df["avg_speed_kmh"].mean()), 1) if not alex_df.empty else 0.0
    critical_count = sum(1 for a in alerts_list if a["severity"].upper() == "CRITICAL")
    severe_corridors = sum(1 for c in corridors_list if c["status_label"] in ("Severe", "Gridlock"))

    cairo_now = to_cairo_time(bundle.last_updated_utc)
    return {
        "default_style": default_style,
        "source_mode": bundle.source_mode,
        "sql_error": bundle.sql_error,
        "sql_latency_ms": bundle.sql_latency_ms,
        "vehicles_are_live": bundle.vehicles_are_live,
        "trends_are_live": bundle.trends_are_live,
        "vehicle_count": len(vehicles_list),
        "last_updated_cairo": _fmt_12h(cairo_now, with_seconds=True),
        "last_updated_short": _fmt_12h(cairo_now, with_seconds=False) + " UTC+2",
        "cameras": CAMERA_PRESETS,
        "status_order": STATUS_ORDER,
        "status_colors": STATUS_COLORS,
        "kpis": {
            "active_corridors": len(corridors_list),
            "cairo_avg_speed": cairo_avg,
            "alex_avg_speed": alex_avg,
            "critical_alerts": critical_count,
            "severe_corridors": severe_corridors,
        },
        "corridors": corridors_list,
        "vehicles": vehicles_list,
        "weather": weather_list,
        "trends_2h": trends_list,
        "baselines": baselines_list,
        "weather_impact": weather_impact_list,
        "alerts": alerts_list,
    }


def render_spatial_html(payload: dict[str, Any]) -> str:
    """Return the static frontend HTML (used for tests and offline inspection)."""
    html_path = FRONTEND_DIR / "index.html"
    template = html_path.read_text(encoding="utf-8")
    return template.replace("__INITIAL_PAYLOAD__", json.dumps(payload))


def render_spatial_component(payload: dict[str, Any]) -> Any:
    """Mount the same-origin Streamlit custom component so MapLibre Web Workers run at 60fps."""
    return _SPATIAL_COMPONENT(payload=payload, key="spatial_command_center", default=None)
