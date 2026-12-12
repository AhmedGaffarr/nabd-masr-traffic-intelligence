"""MapLibre GL JS interactive 3D & Satellite Hybrid map with RTL Arabic shaping and native HTML popups."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
import streamlit.components.v1 as components
import streamlit as st

from config import (
    CAMERA_PRESETS,
    CORRIDOR_BY_ID,
    CORRIDOR_POLYLINES,
    MAP_STYLES,
    STATUS_COLORS,
    STATUS_ORDER,
    format_cairo_time,
)

RTL_PLUGIN_URL = "https://unpkg.com/@mapbox/mapbox-gl-rtl-text@0.2.3/mapbox-gl-rtl-text.min.js"
ESRI_SATELLITE_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
CARTO_LABELS_TILES = "https://basemaps.cartocdn.com/rastertiles/dark_only_labels/{z}/{x}/{y}.png"
OPENFREEMAP_TILES = "https://tiles.openfreemap.org/planet"


def build_map_payload(
    corridors_df: pd.DataFrame,
    vehicles_df: pd.DataFrame,
    camera_preset: str = "Cairo",
    map_style_name: str = "3D Dark",
    pitch_3d: bool = True,
    focused_corridor: str | None = None,
) -> dict[str, Any]:
    """Build GeoJSON features and camera state for MapLibre GL JS (pure Python, testable)."""
    line_features: list[dict[str, Any]] = []
    node_features: list[dict[str, Any]] = []

    for _, row in corridors_df.iterrows():
        cid = str(row["corridor_id"])
        status = str(row["status_label"])
        color = STATUS_COLORS.get(status, "#0A84FF")
        avg_speed = float(row["avg_speed_kmh"])
        ff_speed = float(row["free_flow_speed_kmh"])
        ci = float(row["congestion_index"])
        cairo_ts = format_cairo_time(row["window_end"], "%H:%M Cairo")
        polyline = CORRIDOR_POLYLINES.get(cid, [[float(row["lon"]), float(row["lat"])]])

        props = {
            "corridor_id": cid,
            "display_name": str(row["display_name"]),
            "city": str(row["city"]),
            "status_label": status,
            "color": color,
            "avg_speed_kmh": round(avg_speed, 1),
            "free_flow_speed_kmh": round(ff_speed, 0),
            "congestion_index": round(ci, 2),
            "cairo_time": cairo_ts,
            "label": f"{row['display_name']} · {avg_speed:.0f} km/h",
        }
        line_features.append(
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": polyline},
                "properties": props,
            }
        )
        node_features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [float(row["lon"]), float(row["lat"])]},
                "properties": props,
            }
        )

    bus_features: list[dict[str, Any]] = []
    for _, v in vehicles_df.iterrows():
        cid = str(v["corridor_id"])
        corridor_name = CORRIDOR_BY_ID.get(cid, {}).get("display_name", cid)
        bus_features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [float(v["lon"]), float(v["lat"])]},
                "properties": {
                    "vehicle_id": str(v["vehicle_id"]),
                    "corridor_id": cid,
                    "corridor_name": corridor_name,
                    "speed_kmh": round(float(v["speed_kmh"]), 1),
                    "heading_deg": int(v["heading_deg"]),
                    "cairo_time": format_cairo_time(v["event_time"], "%H:%M:%S Cairo"),
                },
            }
        )

    if focused_corridor and focused_corridor in CORRIDOR_BY_ID:
        c = CORRIDOR_BY_ID[focused_corridor]
        view_lat, view_lon, view_zoom = float(c["lat"]), float(c["lon"]), 12.8
    else:
        preset = CAMERA_PRESETS.get(camera_preset, CAMERA_PRESETS["Cairo"])
        view_lat = preset["latitude"]
        view_lon = preset["longitude"]
        view_zoom = preset["zoom"]

    return {
        "style_mode": map_style_name,
        "style_value": MAP_STYLES.get(map_style_name, MAP_STYLES["3D Dark"]),
        "camera": {
            "center": [view_lon, view_lat],
            "zoom": view_zoom,
            "pitch": 46 if pitch_3d else 0,
            "bearing": -10 if pitch_3d else 0,
        },
        "pitch_3d": pitch_3d,
        "corridor_lines": {"type": "FeatureCollection", "features": line_features},
        "corridor_nodes": {"type": "FeatureCollection", "features": node_features},
        "buses": {"type": "FeatureCollection", "features": bus_features},
    }


def render_map_html(payload: dict[str, Any], height: int = 510) -> str:
    """Generate self-contained MapLibre GL JS HTML with 3D buildings, Satellite Hybrid, RTL Arabic, and HTML popups."""
    payload_json = json.dumps(payload)
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet" />
<script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body, #map {{
    width: 100%;
    height: {height}px;
    background: #0B0C0E;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    border-radius: 10px;
    overflow: hidden;
  }}
  .maplibregl-popup-content {{
    background: rgba(20, 21, 24, 0.96) !important;
    backdrop-filter: blur(12px);
    color: #F4F4F5 !important;
    border: 1px solid #2C303A !important;
    border-radius: 10px !important;
    padding: 10px 12px !important;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55) !important;
    font-size: 12px;
    line-height: 1.45;
    min-width: 205px;
  }}
  .maplibregl-popup-tip {{
    border-top-color: #2C303A !important;
    border-bottom-color: #2C303A !important;
  }}
  .pop-title {{
    font-weight: 600;
    font-size: 13px;
    color: #F4F4F5;
    margin-bottom: 3px;
  }}
  .pop-sub {{
    color: #8A8F98;
    font-size: 11px;
    margin-bottom: 6px;
  }}
  .pop-row {{
    display: flex;
    justify-content: space-between;
    gap: 12px;
    font-variant-numeric: tabular-nums;
  }}
  .pop-key {{ color: #8A8F98; }}
  .pop-val {{ color: #F4F4F5; font-weight: 600; }}
  .maplibregl-ctrl-group {{
    background: rgba(20, 21, 24, 0.90) !important;
    border: 1px solid #262930 !important;
    border-radius: 8px !important;
  }}
  .maplibregl-ctrl-group button {{
    filter: invert(0.9);
  }}
</style>
</head>
<body>
<div id="map"></div>
<script>
(function() {{
  const PAYLOAD = {payload_json};

  try {{
    if (maplibregl.setRTLTextPlugin) {{
      maplibregl.setRTLTextPlugin("{RTL_PLUGIN_URL}", true);
    }}
  }} catch (err) {{
    // Ignore if already initialized
  }}

  const isSatellite = PAYLOAD.style_value === "satellite_hybrid";
  const baseStyle = isSatellite
    ? {{
        version: 8,
        sources: {{
          "esri-satellite": {{
            type: "raster",
            tiles: ["{ESRI_SATELLITE_TILES}"],
            tileSize: 256,
            attribution: "Esri World Imagery"
          }},
          "carto-labels": {{
            type: "raster",
            tiles: ["{CARTO_LABELS_TILES}"],
            tileSize: 256
          }}
        }},
        layers: [
          {{ id: "satellite-base", type: "raster", source: "esri-satellite" }},
          {{ id: "satellite-labels", type: "raster", source: "carto-labels", paint: {{ "raster-opacity": 0.9 }} }}
        ]
      }}
    : PAYLOAD.style_value;

  const map = new maplibregl.Map({{
    container: "map",
    style: baseStyle,
    center: PAYLOAD.camera.center,
    zoom: PAYLOAD.camera.zoom,
    pitch: PAYLOAD.camera.pitch,
    bearing: PAYLOAD.camera.bearing,
    antialias: true
  }});

  map.addControl(new maplibregl.NavigationControl({{ visualizePitch: true }}), "bottom-right");
  map.addControl(new maplibregl.FullscreenControl(), "bottom-right");

  const popup = new maplibregl.Popup({{
    closeButton: false,
    closeOnClick: false,
    offset: 14
  }});

  map.on("load", function() {{
    // Add 3D extruded buildings when in 3D Dark mode with pitch > 0
    if (!isSatellite && PAYLOAD.pitch_3d && PAYLOAD.style_mode === "3D Dark") {{
      try {{
        if (!map.getSource("openmaptiles_3d")) {{
          map.addSource("openmaptiles_3d", {{
            type: "vector",
            url: "{OPENFREEMAP_TILES}"
          }});
          map.addLayer({{
            id: "3d-buildings",
            source: "openmaptiles_3d",
            "source-layer": "building",
            type: "fill-extrusion",
            minzoom: 12,
            paint: {{
              "fill-extrusion-color": "#1E222B",
              "fill-extrusion-height": ["coalesce", ["get", "render_height"], 14],
              "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0],
              "fill-extrusion-opacity": 0.72
            }}
          }});
        }}
      }} catch (e) {{
        // Graceful fallback if building tiles are unavailable
      }}
    }}

    map.addSource("corridor-lines", {{ type: "geojson", data: PAYLOAD.corridor_lines }});
    map.addSource("corridor-nodes", {{ type: "geojson", data: PAYLOAD.corridor_nodes }});
    map.addSource("buses", {{ type: "geojson", data: PAYLOAD.buses }});

    map.addLayer({{
      id: "corridors-glow",
      type: "line",
      source: "corridor-lines",
      layout: {{ "line-cap": "round", "line-join": "round" }},
      paint: {{
        "line-color": ["get", "color"],
        "line-width": 12,
        "line-opacity": isSatellite ? 0.35 : 0.22
      }}
    }});

    map.addLayer({{
      id: "corridors-core",
      type: "line",
      source: "corridor-lines",
      layout: {{ "line-cap": "round", "line-join": "round" }},
      paint: {{
        "line-color": ["get", "color"],
        "line-width": 4.5,
        "line-opacity": 0.96
      }}
    }});

    map.addLayer({{
      id: "corridors-node-circle",
      type: "circle",
      source: "corridor-nodes",
      paint: {{
        "circle-radius": 6.5,
        "circle-color": ["get", "color"],
        "circle-stroke-width": 2,
        "circle-stroke-color": "#F4F4F5"
      }}
    }});

    map.addLayer({{
      id: "corridors-labels",
      type: "symbol",
      source: "corridor-nodes",
      layout: {{
        "text-field": ["get", "label"],
        "text-size": 11.5,
        "text-offset": [0, -1.5],
        "text-anchor": "bottom",
        "text-allow-overlap": false
      }},
      paint: {{
        "text-color": "#F4F4F5",
        "text-halo-color": "#0B0C0E",
        "text-halo-width": 1.6
      }}
    }});

    map.addLayer({{
      id: "buses-layer",
      type: "circle",
      source: "buses",
      paint: {{
        "circle-radius": 6,
        "circle-color": "#0A84FF",
        "circle-stroke-width": 2,
        "circle-stroke-color": "#FFFFFF"
      }}
    }});

    function showCorridorPopup(e) {{
      map.getCanvas().style.cursor = "pointer";
      const p = e.features[0].properties;
      const html =
        "<div class='pop-title'>" + p.display_name + "</div>" +
        "<div class='pop-sub'>" + p.city + " · " + p.cairo_time + "</div>" +
        "<div class='pop-row'><span class='pop-key'>Status</span><span class='pop-val' style='color:" + p.color + "'>" + p.status_label + "</span></div>" +
        "<div class='pop-row'><span class='pop-key'>Speed</span><span class='pop-val'>" + p.avg_speed_kmh + " / " + p.free_flow_speed_kmh + " km/h</span></div>" +
        "<div class='pop-row'><span class='pop-key'>Congestion</span><span class='pop-val'>" + p.congestion_index + "</span></div>";
      popup.setLngLat(e.lngLat).setHTML(html).addTo(map);
    }}

    function showBusPopup(e) {{
      map.getCanvas().style.cursor = "pointer";
      const p = e.features[0].properties;
      const coords = e.features[0].geometry.coordinates.slice();
      const html =
        "<div class='pop-title' style='color:#0A84FF;'>" + p.vehicle_id + "</div>" +
        "<div class='pop-sub'>" + p.corridor_name + "</div>" +
        "<div class='pop-row'><span class='pop-key'>Speed</span><span class='pop-val'>" + p.speed_kmh + " km/h</span></div>" +
        "<div class='pop-row'><span class='pop-key'>Heading</span><span class='pop-val'>" + p.heading_deg + "°</span></div>" +
        "<div class='pop-row'><span class='pop-key'>Updated</span><span class='pop-val'>" + p.cairo_time + "</span></div>";
      popup.setLngLat(coords).setHTML(html).addTo(map);
    }}

    function hidePopup() {{
      map.getCanvas().style.cursor = "";
      popup.remove();
    }}

    map.on("mouseenter", "buses-layer", showBusPopup);
    map.on("mouseleave", "buses-layer", hidePopup);
    map.on("mouseenter", "corridors-node-circle", showCorridorPopup);
    map.on("mouseleave", "corridors-node-circle", hidePopup);
    map.on("mouseenter", "corridors-core", showCorridorPopup);
    map.on("mouseleave", "corridors-core", hidePopup);
  }});
}})();
</script>
</body>
</html>"""


def render_command_map(
    corridors_df: pd.DataFrame,
    vehicles_df: pd.DataFrame,
    camera_preset: str = "Cairo",
    map_style_name: str = "3D Dark",
    pitch_3d: bool = True,
    focused_corridor: str | None = None,
) -> None:
    """Render the interactive MapLibre GL JS 3D / Satellite map and semantic legend."""
    payload = build_map_payload(
        corridors_df=corridors_df,
        vehicles_df=vehicles_df,
        camera_preset=camera_preset,
        map_style_name=map_style_name,
        pitch_3d=pitch_3d,
        focused_corridor=focused_corridor,
    )
    html = render_map_html(payload, height=505)
    components.html(html, height=512, scrolling=False)

    legend_items = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;color:#F4F4F5;font-size:0.78rem;font-weight:500;">'
        f'<span style="width:8px;height:8px;border-radius:50%;background:{STATUS_COLORS[label]};display:inline-block;"></span>'
        f"{label}</span>"
        for label in STATUS_ORDER
    )
    bus_count = len(vehicles_df)
    st.markdown(
        f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.6rem;'
        f'padding:0.55rem 0.85rem;margin-top:0.35rem;border-radius:9px;background:#141518;border:1px solid #262930;">'
        f'<div style="display:flex;align-items:center;flex-wrap:wrap;gap:0.95rem;">{legend_items}</div>'
        f'<div style="display:inline-flex;align-items:center;gap:6px;color:#8A8F98;font-size:0.78rem;font-weight:500;">'
        f'<span style="width:8px;height:8px;border-radius:50%;background:#0A84FF;border:1.5px solid #FFFFFF;display:inline-block;"></span>'
        f"Transit fleet ({bus_count} buses)</div></div>",
        unsafe_allow_html=True,
    )
