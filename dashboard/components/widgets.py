"""De-slopped UI widgets: minimalist masthead, hairline KPIs, SVG weather cards, corridor & alert panels."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from config import (
    CORRIDOR_BY_ID,
    STATUS_COLORS,
    decode_weather_code,
    format_cairo_time,
    to_cairo_time,
)

# Clean monochrome 16px Lucide-style SVG icons (zero emoji clutter)
_SVG_SUN = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#8A8F98" '
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41'
    'M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>'
)
_SVG_CLOUD = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#8A8F98" '
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/></svg>'
)
_SVG_RAIN = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#8A8F98" '
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/>'
    '<path d="M16 14v6m-8-6v6m4-4v6"/></svg>'
)


def _weather_svg(code: int) -> str:
    if code in (0, 1):
        return _SVG_SUN
    if code in (51, 53, 55, 61, 63, 65, 80, 81, 82, 95):
        return _SVG_RAIN
    return _SVG_CLOUD


def render_top_header(last_updated_utc: datetime, source_mode: str, auto_refresh: bool) -> None:
    """Render a clean Swiss/Apple single-line command masthead (zero neon pills or emojis)."""
    cairo_now = to_cairo_time(last_updated_utc).strftime("%d %b %Y · %H:%M:%S UTC+2")
    mode_label = "Live Azure SQL" if source_mode == "azure_sql" else "Simulation mode"
    refresh_label = "Auto-refresh 10s" if auto_refresh else "Refresh paused"

    st.markdown(
        f"""
        <div class="cmd-header">
            <div>
                <div class="cmd-title">Egypt Traffic &amp; Transit</div>
                <div class="cmd-subtitle">Greater Cairo &amp; Alexandria streaming command center</div>
            </div>
            <div class="cmd-meta">
                <span class="cmd-meta-live">{mode_label}</span>
                <span class="cmd-sep">·</span>
                <span>{refresh_label}</span>
                <span class="cmd-sep">·</span>
                <span>{cairo_now}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_strip(
    corridors_df: pd.DataFrame,
    alerts_df: pd.DataFrame,
    last_updated_utc: datetime,
) -> None:
    """Render the 5-card hairline KPI strip."""
    active_corridors = len(corridors_df)
    cairo_df = corridors_df[corridors_df["city"] == "Cairo"] if not corridors_df.empty else corridors_df
    alex_df = corridors_df[corridors_df["city"] == "Alexandria"] if not corridors_df.empty else corridors_df

    avg_cairo = float(cairo_df["avg_speed_kmh"].mean()) if not cairo_df.empty else 0.0
    avg_alex = float(alex_df["avg_speed_kmh"].mean()) if not alex_df.empty else 0.0

    critical_alerts = (
        int((alerts_df["severity"].str.upper() == "CRITICAL").sum())
        if not alerts_df.empty and "severity" in alerts_df.columns
        else 0
    )
    severe_corridors = (
        int(corridors_df["status_label"].isin(["Severe", "Gridlock"]).sum())
        if not corridors_df.empty
        else 0
    )

    last_cairo = to_cairo_time(last_updated_utc).strftime("%H:%M:%S")
    alert_color = "#EF4444" if severe_corridors > 0 else ("#EAB308" if critical_alerts > 0 else "#F4F4F5")

    st.markdown(
        f"""
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Active corridors</div>
                <div class="kpi-value">{active_corridors} / 6</div>
                <div class="kpi-foot">5 Cairo · 1 Alexandria</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Cairo avg speed</div>
                <div class="kpi-value">{avg_cairo:.1f} <span class="kpi-unit">km/h</span></div>
                <div class="kpi-foot">Across 5 arteries</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Alexandria avg speed</div>
                <div class="kpi-value">{avg_alex:.1f} <span class="kpi-unit">km/h</span></div>
                <div class="kpi-foot">Alexandria Corniche</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Critical alerts</div>
                <div class="kpi-value" style="color:{alert_color};">{critical_alerts}</div>
                <div class="kpi-foot">{severe_corridors} corridor(s) in Severe or Gridlock</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Last updated</div>
                <div class="kpi-value">{last_cairo}</div>
                <div class="kpi-foot">Cairo local time (UTC+2)</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_weather_sidebar(weather_df: pd.DataFrame) -> None:
    """Render live Cairo & Alexandria weather cards with monochrome SVG icons."""
    st.markdown("**Live weather**")
    if weather_df.empty:
        st.caption("Waiting for weather telemetry...")
        return

    for _, row in weather_df.iterrows():
        wcode = int(row["weather_code"])
        label, _ = decode_weather_code(wcode)
        cairo_ts = format_cairo_time(row["event_time"], "%H:%M")
        svg = _weather_svg(wcode)
        st.markdown(
            f"""
            <div class="weather-card">
                <div class="weather-head">
                    <span class="weather-city-wrap">{svg} {row['city']}</span>
                    <span class="weather-temp">{float(row['temperature_c']):.1f}°C</span>
                </div>
                <div class="weather-metrics">
                    {label} · {cairo_ts} Cairo<br/>
                    Wind {float(row['wind_speed_kmh']):.1f} km/h · Precip {float(row['precipitation_mm']):.1f} mm
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_corridor_panel(corridors_df: pd.DataFrame) -> None:
    """Render a clean 1px-divided corridor status list."""
    if corridors_df.empty:
        st.info("No corridor status rows available yet.")
        return

    ordered = corridors_df.sort_values("congestion_index", ascending=False)
    rows_html: list[str] = []
    for _, row in ordered.iterrows():
        status = str(row["status_label"])
        color = STATUS_COLORS.get(status, "#8A8F98")
        text_color = "#FCA5A5" if status == "Gridlock" else color
        avg_speed = float(row["avg_speed_kmh"])
        ff_speed = float(row["free_flow_speed_kmh"])
        ci = float(row["congestion_index"])

        rows_html.append(
            f'<div class="corridor-row">'
            f'<div>'
            f'<div class="corridor-name">{row["display_name"]}</div>'
            f'<div class="corridor-sub">{row["city"]} · {avg_speed:.1f}/{ff_speed:.0f} km/h · CI {ci:.2f}</div>'
            f"</div>"
            f'<span class="status-cell" style="color:{text_color};">'
            f'<span class="status-dot" style="background:{color};"></span>'
            f"{status}</span>"
            f"</div>"
        )

    st.markdown(
        f'<div class="surface-panel">'
        f'<div class="panel-heading"><span>Corridor status</span><span>{len(ordered)} active</span></div>'
        f'{"".join(rows_html)}'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_alert_feed(alerts_df: pd.DataFrame, limit: int = 8) -> None:
    """Render live traffic alerts ordered by alert_time DESC in Cairo UTC+2."""
    if alerts_df.empty:
        st.markdown(
            '<div class="surface-panel"><div class="panel-heading"><span>Incident feed</span></div>'
            '<div style="font-size:0.84rem;color:#8A8F98;padding:0.4rem 0;">All corridors operating normally.</div></div>',
            unsafe_allow_html=True,
        )
        return

    sorted_df = alerts_df.sort_values("alert_time", ascending=False).head(limit)
    cards: list[str] = []
    for _, row in sorted_df.iterrows():
        cid = str(row["corridor_id"])
        corridor_name = CORRIDOR_BY_ID.get(cid, {}).get("display_name", cid)
        cairo_ts = format_cairo_time(row["alert_time"], "%d %b · %H:%M:%S")
        alert_type = str(row["alert_type"]).replace("_", " ").title()
        speed = float(row["current_speed_kmh"])
        ci = float(row["congestion_index"])
        is_gridlock = speed < 15.0 or row["alert_type"] == "low_speed"
        extra_cls = " gridlock" if is_gridlock else ""
        tag_style = (
            "color:#FECACA;background:rgba(153,27,27,0.45);border:1px solid rgba(239,68,68,0.45);"
            if is_gridlock
            else "color:#FCA5A5;background:rgba(239,68,68,0.14);border:1px solid rgba(239,68,68,0.32);"
        )

        cards.append(
            f'<div class="alert-item{extra_cls}">'
            f'<div>'
            f'<div class="alert-title">{corridor_name} · {alert_type}</div>'
            f'<div class="alert-meta">{cairo_ts} Cairo · {speed:.1f} km/h · CI {ci:.2f}</div>'
            f"</div>"
            f'<span class="severity-tag" style="{tag_style}">{row["severity"]}</span>'
            f"</div>"
        )

    st.markdown(
        f'<div class="surface-panel">'
        f'<div class="panel-heading"><span>Incident feed</span><span>{len(alerts_df)} total</span></div>'
        f'{"".join(cards)}'
        f"</div>",
        unsafe_allow_html=True,
    )
