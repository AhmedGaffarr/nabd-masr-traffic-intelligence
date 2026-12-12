"""Swiss/Apple-precision Plotly visualizations for 2-hour trends, 7-day baselines, and weather impact."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from config import to_cairo_time

CORRIDOR_PALETTE = [
    "#0A84FF",
    "#22C55E",
    "#F97316",
    "#A78BFA",
    "#EAB308",
    "#38BDF8",
]

DAY_NAMES = {
    1: "Sun",
    2: "Mon",
    3: "Tue",
    4: "Wed",
    5: "Thu",
    6: "Fri",
    7: "Sat",
}


def _apply_graphite_layout(fig: go.Figure, title: str, y_title: str, height: int = 385) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Inter, sans-serif", size=14, color="#F4F4F5"),
            x=0.015,
            y=0.95,
            yanchor="top",
        ),
        paper_bgcolor="#141518",
        plot_bgcolor="#141518",
        font=dict(family="Inter, sans-serif", size=12, color="#8A8F98"),
        height=height,
        margin=dict(l=52, r=24, t=56, b=68),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor="#1C1E22",
            bordercolor="#262930",
            font=dict(family="Inter, sans-serif", size=12, color="#F4F4F5"),
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.18,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color="#8A8F98"),
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor="#1F2229",
            zeroline=False,
            tickfont=dict(color="#8A8F98"),
        ),
        yaxis=dict(
            title=dict(text=y_title, font=dict(color="#8A8F98", size=12)),
            showgrid=True,
            gridcolor="#1F2229",
            zeroline=False,
            tickfont=dict(color="#8A8F98"),
        ),
    )
    return fig


def build_speed_trend_chart(trends_df: pd.DataFrame, city_filter: str = "All") -> go.Figure:
    """2-hour average speed line chart (Cairo UTC+2) with 15 km/h Gridlock threshold."""
    df = trends_df.copy()
    if city_filter != "All" and not df.empty:
        df = df[df["city"] == city_filter]

    fig = go.Figure()
    if df.empty:
        return _apply_graphite_layout(fig, "2-hour corridor speed (Cairo UTC+2)", "Speed (km/h)")

    df["cairo_time"] = df["window_end"].apply(lambda v: to_cairo_time(v).replace(tzinfo=None))
    df = df.sort_values("cairo_time")

    for idx, (corridor_name, grp) in enumerate(df.groupby("display_name", sort=False)):
        fig.add_trace(
            go.Scatter(
                x=grp["cairo_time"],
                y=grp["avg_speed_kmh"],
                mode="lines",
                name=corridor_name,
                line=dict(width=2.2, shape="spline", smoothing=0.6, color=CORRIDOR_PALETTE[idx % len(CORRIDOR_PALETTE)]),
                hovertemplate="%{y:.1f} km/h<extra>%{fullData.name}</extra>",
            )
        )

    fig.add_hline(
        y=15.0,
        line_dash="dash",
        line_color="#EF4444",
        annotation_text="15 km/h gridlock threshold",
        annotation_position="bottom right",
        annotation_font=dict(color="#EF4444", size=11),
    )
    return _apply_graphite_layout(fig, "2-hour corridor speed (Cairo UTC+2)", "Avg speed (km/h)")


def build_congestion_trend_chart(trends_df: pd.DataFrame, city_filter: str = "All") -> go.Figure:
    """2-hour congestion index chart with Severe (0.70) and Heavy (0.50) thresholds."""
    df = trends_df.copy()
    if city_filter != "All" and not df.empty:
        df = df[df["city"] == city_filter]

    fig = go.Figure()
    if df.empty:
        return _apply_graphite_layout(fig, "2-hour congestion index (Cairo UTC+2)", "Congestion index")

    df["cairo_time"] = df["window_end"].apply(lambda v: to_cairo_time(v).replace(tzinfo=None))
    df = df.sort_values("cairo_time")

    for idx, (corridor_name, grp) in enumerate(df.groupby("display_name", sort=False)):
        fig.add_trace(
            go.Scatter(
                x=grp["cairo_time"],
                y=grp["congestion_index"],
                mode="lines",
                name=corridor_name,
                line=dict(width=2.2, shape="spline", smoothing=0.6, color=CORRIDOR_PALETTE[idx % len(CORRIDOR_PALETTE)]),
                hovertemplate="%{y:.2f}<extra>%{fullData.name}</extra>",
            )
        )

    fig.add_hline(
        y=0.70,
        line_dash="dash",
        line_color="#EF4444",
        annotation_text="0.70 severe",
        annotation_position="top right",
        annotation_font=dict(color="#EF4444", size=11),
    )
    fig.add_hline(
        y=0.50,
        line_dash="dot",
        line_color="#F97316",
        annotation_text="0.50 heavy",
        annotation_position="bottom right",
        annotation_font=dict(color="#F97316", size=11),
    )
    return _apply_graphite_layout(fig, "2-hour congestion index (Cairo UTC+2)", "Congestion index")


def build_baseline_heatmap(baselines_df: pd.DataFrame, corridor_id: str) -> go.Figure:
    """7-day x 24-hour Cairo-time heatmap of historical normal congestion for a corridor."""
    df = baselines_df[baselines_df["corridor_id"] == corridor_id].copy()
    fig = go.Figure()
    if df.empty:
        return _apply_graphite_layout(fig, "7-day normal congestion heatmap", "Day", height=345)

    df["hour_cairo"] = (df["hour_utc"].astype(int) + 2) % 24
    pivot = df.pivot_table(
        index="day_of_week",
        columns="hour_cairo",
        values="baseline_congestion_index",
        aggfunc="mean",
    ).sort_index()

    y_labels = [DAY_NAMES.get(int(d), str(d)) for d in pivot.index]
    x_labels = [f"{int(h):02d}:00" for h in pivot.columns]

    fig.add_trace(
        go.Heatmap(
            z=pivot.values,
            x=x_labels,
            y=y_labels,
            colorscale=[
                [0.0, "#14532D"],
                [0.35, "#22C55E"],
                [0.55, "#EAB308"],
                [0.75, "#F97316"],
                [1.0, "#991B1B"],
            ],
            zmin=0.0,
            zmax=0.95,
            colorbar=dict(title="CI", tickfont=dict(size=10, color="#8A8F98")),
            hovertemplate="Day: %{y}<br>Cairo Time: %{x}<br>Normal CI: %{z:.2f}<extra></extra>",
        )
    )
    fig = _apply_graphite_layout(fig, "7-day normal congestion heatmap (Cairo UTC+2)", "Day", height=345)
    fig.update_layout(hovermode="closest")
    return fig


def build_baseline_hourly_chart(baselines_df: pd.DataFrame, corridor_id: str) -> go.Figure:
    """24-hour average baseline speed profile for a selected corridor."""
    df = baselines_df[baselines_df["corridor_id"] == corridor_id].copy()
    fig = go.Figure()
    if df.empty:
        return _apply_graphite_layout(fig, "Typical 24-hour speed profile", "Speed (km/h)", height=345)

    df["hour_cairo"] = (df["hour_utc"].astype(int) + 2) % 24
    hourly = (
        df.groupby("hour_cairo", as_index=False)[["baseline_speed_kmh", "baseline_congestion_index"]]
        .mean()
        .sort_values("hour_cairo")
    )
    x_labels = [f"{int(h):02d}:00" for h in hourly["hour_cairo"]]

    fig.add_trace(
        go.Bar(
            x=x_labels,
            y=hourly["baseline_speed_kmh"],
            name="Baseline speed (km/h)",
            marker_color="#0A84FF",
            opacity=0.88,
            hovertemplate="%{x} Cairo: %{y:.1f} km/h<extra></extra>",
        )
    )
    return _apply_graphite_layout(fig, "Typical 24-hour speed profile (Cairo UTC+2)", "Avg speed (km/h)", height=345)


def build_weather_impact_chart(weather_impact_df: pd.DataFrame) -> go.Figure:
    """Compare Clear vs. Wind/Rain traffic speed across Cairo & Alexandria."""
    fig = go.Figure()
    if weather_impact_df.empty:
        return _apply_graphite_layout(fig, "Weather impact on speed", "Avg speed (km/h)", height=350)

    city_colors = {"Cairo": "#0A84FF", "Alexandria": "#22C55E"}
    for city, grp in weather_impact_df.groupby("city", sort=False):
        fig.add_trace(
            go.Bar(
                x=grp["weather_condition"],
                y=grp["avg_speed_kmh"],
                name=city,
                marker_color=city_colors.get(city, "#A78BFA"),
                text=[f"{v:.1f} km/h" for v in grp["avg_speed_kmh"]],
                textposition="outside",
                textfont=dict(color="#F4F4F5", size=11),
                customdata=grp[["avg_congestion_index", "sample_count"]].values,
                hovertemplate=(
                    "<b>%{fullData.name}</b> · %{x}<br>"
                    "Avg speed: %{y:.1f} km/h<br>"
                    "Congestion index: %{customdata[0]:.2f}<br>"
                    "Samples: %{customdata[1]}<extra></extra>"
                ),
            )
        )

    fig = _apply_graphite_layout(fig, "Weather impact: Clear vs. Rain / High Wind", "Avg speed (km/h)", height=350)
    fig.update_layout(barmode="group", hovermode="closest")
    fig.update_yaxes(range=[0, max(65, float(weather_impact_df["avg_speed_kmh"].max()) * 1.18)])
    return fig
