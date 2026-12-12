"""Contract and smoke tests verifying locked PROJECT_ROADMAP.md schemas and UI builders."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

DASHBOARD_DIR = Path(__file__).resolve().parents[1]
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.charts import (  # noqa: E402
    build_baseline_heatmap,
    build_baseline_hourly_chart,
    build_congestion_trend_chart,
    build_speed_trend_chart,
    build_weather_impact_chart,
)
from components.spatial_app import build_spatial_payload, render_spatial_html  # noqa: E402
from config import (  # noqa: E402
    CORRIDOR_POLYLINES,
    CORRIDORS,
    LOCKED_CORRIDOR_IDS,
    VIEW_COLUMNS,
    compute_congestion_index,
    compute_status_label,
    load_settings,
    to_cairo_time,
)
from data_layer import MockDataEngine, fetch_dashboard_data  # noqa: E402


def test_locked_corridors_match_roadmap() -> None:
    expected = {
        "ring_road": ("Cairo", 30.0880, 31.3290),
        "october_bridge": ("Cairo", 30.0561, 31.2394),
        "corniche_el_nil": ("Cairo", 30.0444, 31.2286),
        "salah_salem": ("Cairo", 30.0680, 31.2980),
        "26_july_corridor": ("Cairo", 30.0609, 31.1850),
        "alexandria_corniche": ("Alexandria", 31.2094, 29.9097),
    }
    assert len(CORRIDORS) == 6
    assert set(LOCKED_CORRIDOR_IDS) == set(expected.keys())
    for c in CORRIDORS:
        city, lat, lon = expected[c["corridor_id"]]
        assert c["city"] == city
        assert c["lat"] == lat
        assert c["lon"] == lon


def test_congestion_and_status_thresholds() -> None:
    assert compute_congestion_index(420, 150) == 1.8
    assert compute_congestion_index(150, 0) == 0.0

    assert compute_status_label(60.0, 0.29) == "Free Flow"
    assert compute_status_label(50.0, 0.30) == "Moderate"
    assert compute_status_label(35.0, 0.50) == "Heavy"
    assert compute_status_label(25.0, 0.70) == "Heavy"
    assert compute_status_label(22.0, 0.71) == "Severe"
    assert compute_status_label(14.9, 0.10) == "Gridlock"


def test_utc_to_cairo_conversion() -> None:
    cairo_dt = to_cairo_time("2026-12-04T15:15:00Z")
    assert cairo_dt.hour == 17
    assert cairo_dt.minute == 15
    assert cairo_dt.utcoffset().total_seconds() == 7200


def test_mock_engine_schemas_and_bus_movement() -> None:
    engine = MockDataEngine(seed=123)
    tick1 = engine.step(simulate_jam=False)
    tick2 = engine.step(simulate_jam=False)

    assert list(tick1.corridors.columns) == VIEW_COLUMNS["dbo.v_latest_corridor_status"]
    assert list(tick1.vehicles.columns) == VIEW_COLUMNS["dbo.v_latest_vehicles"]
    assert list(tick1.trends_2h.columns) == VIEW_COLUMNS["dbo.v_traffic_trends_2h"]
    assert list(tick1.baselines.columns) == VIEW_COLUMNS["dbo.v_historical_baselines"]
    assert list(tick1.weather_impact.columns) == VIEW_COLUMNS["dbo.v_weather_traffic_impact"]
    assert list(tick1.live_weather.columns) == VIEW_COLUMNS["dbo.live_weather"]
    assert list(tick1.alerts.columns) == VIEW_COLUMNS["dbo.traffic_alerts"]

    assert len(tick1.corridors) == 6
    assert len(tick1.vehicles) == 18
    assert tick1.vehicles["vehicle_id"].nunique() == 18
    assert (tick1.vehicles["lat"].between(29.0, 32.0)).all()
    assert (tick1.vehicles["lon"].between(29.0, 32.0)).all()

    # Buses must actually move between ticks
    coords1 = tick1.vehicles.set_index("vehicle_id")[["lat", "lon"]]
    coords2 = tick2.vehicles.set_index("vehicle_id")[["lat", "lon"]]
    assert not coords1.equals(coords2)


def test_simulate_jam_triggers_gridlock_and_critical_alert() -> None:
    engine = MockDataEngine(seed=99)
    settings = load_settings()
    bundle = fetch_dashboard_data(engine, settings=settings, use_mock=True, simulate_jam=True)

    ring_row = bundle.corridors[bundle.corridors["corridor_id"] == "ring_road"].iloc[0]
    assert ring_row["status_label"] == "Gridlock"
    assert ring_row["avg_speed_kmh"] < 15.0

    latest_alert = bundle.alerts.iloc[0]
    assert latest_alert["corridor_id"] == "ring_road"
    assert latest_alert["severity"] == "CRITICAL"


def test_all_visual_builders_execute_cleanly() -> None:
    engine = MockDataEngine(seed=7)
    bundle = engine.step(simulate_jam=False)

    payload = build_spatial_payload(bundle, default_style="Daylight 3D")
    assert len(payload["corridors"]) == 6
    assert len(payload["vehicles"]) == 18
    assert payload["kpis"]["active_corridors"] == 6

    html = render_spatial_html(payload)
    assert "maplibre-gl@5.1.0" in html
    assert "mapbox-gl-rtl-text" in html
    assert "tiles.openfreemap.org/styles/liberty" in html
    assert "World_Imagery/MapServer/tile" in html
    assert "chart.umd.min.js" in html
    assert "maplibregl.Popup" in html
    assert "3d-buildings" in html
    assert 'id="preloader"' in html
    assert 'type: "globe"' in html
    assert "Enter Egypt Command" in html


def test_real_road_snapped_polylines_loaded() -> None:
    routes_file = DASHBOARD_DIR / "corridor_routes.json"
    assert routes_file.exists()
    for cid in LOCKED_CORRIDOR_IDS:
        pts = CORRIDOR_POLYLINES[cid]
        assert len(pts) >= 20, f"{cid} should have dense road-snapped vertices"
        for lon, lat in pts:
            assert 29.0 <= lon <= 32.0
            assert 29.0 <= lat <= 32.0


def test_spatial_payload_nan_safe_empty_safe_and_12h() -> None:
    import pandas as pd
    from data_layer import DashboardDataBundle

    empty_bundle = DashboardDataBundle(
        corridors=pd.DataFrame(columns=VIEW_COLUMNS["dbo.v_latest_corridor_status"]),
        vehicles=pd.DataFrame(columns=VIEW_COLUMNS["dbo.v_latest_vehicles"]),
        trends_2h=pd.DataFrame(columns=VIEW_COLUMNS["dbo.v_traffic_trends_2h"]),
        baselines=pd.DataFrame(columns=VIEW_COLUMNS["dbo.v_historical_baselines"]),
        weather_impact=pd.DataFrame(columns=VIEW_COLUMNS["dbo.v_weather_traffic_impact"]),
        live_weather=pd.DataFrame(columns=VIEW_COLUMNS["dbo.live_weather"]),
        alerts=pd.DataFrame(columns=VIEW_COLUMNS["dbo.traffic_alerts"]),
        source_mode="azure_sql",
        last_updated_utc=datetime(2026, 12, 11, 14, 5, 9, tzinfo=timezone.utc),
        sql_latency_ms=42,
    )
    payload = build_spatial_payload(empty_bundle)
    assert payload["sql_latency_ms"] == 42
    assert payload["vehicle_count"] == 0
    assert payload["last_updated_cairo"].endswith("PM") or payload["last_updated_cairo"].endswith("AM")
    assert payload["corridors"] == []


def test_route_progress_and_trends_ts_ms() -> None:
    from components.spatial_app import SIM_ROUTES, _calc_route_progress

    for cid, ((slat, slon), (elat, elon)) in SIM_ROUTES.items():
        p_start = _calc_route_progress(cid, slat, slon)
        p_end = _calc_route_progress(cid, elat, elon)
        assert p_start is not None and 0.0 <= p_start <= 1.0
        assert p_end is not None and 0.0 <= p_end <= 1.0

    engine = MockDataEngine()
    bundle = engine.step()
    payload = build_spatial_payload(bundle)
    assert payload["trends_2h"]
    assert isinstance(payload["trends_2h"][0]["ts_ms"], int)
