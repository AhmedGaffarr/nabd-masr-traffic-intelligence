"""Fetch real road-snapped GeoJSON polylines for the 6 locked corridors via OSRM."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

# Waypoints [lon, lat] anchored at clean start/end highway endpoints (no divided-highway U-turns)
CORRIDOR_WAYPOINTS: dict[str, list[tuple[float, float]]] = {
    "ring_road": [
        (31.3645, 30.1555),   # El-Marg Ring Road
        (31.4060, 30.0305),   # New Cairo / CFC Ring Road
        (31.2650, 29.9740),   # Maadi / Autostrad Ring Road interchange
    ],
    "october_bridge": [
        (31.2020, 30.0490),   # Agouza / Dokki ramp
        (31.2660, 30.0620),   # Ghamra / Nasr City viaduct
    ],
    "corniche_el_nil": [
        (31.2355, 30.0910),   # Rod El Farag Corniche
        (31.2315, 30.0444),   # Corniche El Nil (Garden City / Tahrir east bank)
        (31.2305, 29.9850),   # Maadi Corniche
    ],
    "salah_salem": [
        (31.2630, 30.0290),   # Citadel / Salah Salem South
        (31.3290, 30.0940),   # Heliopolis / Orouba
    ],
    "26_july_corridor": [
        (30.9465, 29.9735),   # 6th of October / Wahat Rd & 26th July Axis west end
        (31.2195, 30.0612),   # 26th of July Bridge / Zamalek
    ],
    "alexandria_corniche": [
        (29.8855, 31.2020),   # Bahary / Mansheya Corniche
        (29.9690, 31.2490),   # San Stefano / Gleem
    ],
}


def fetch_osrm_route(waypoints: list[tuple[float, float]]) -> list[list[float]]:
    coords_str = ";".join(f"{lon},{lat}" for lon, lat in waypoints)
    url = (
        f"https://router.project-osrm.org/route/v1/driving/{coords_str}"
        "?overview=full&geometries=geojson&continue_straight=true"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "EgyptTrafficIntelligence/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("code") != "Ok" or not data.get("routes"):
        raise RuntimeError(f"OSRM error: {data}")
    coords = data["routes"][0]["geometry"]["coordinates"]
    return [[round(float(lon), 5), round(float(lat), 5)] for lon, lat in coords]


def main() -> None:
    out_path = Path(__file__).resolve().parents[1] / "corridor_routes.json"
    routes: dict[str, list[list[float]]] = {}
    for cid, wps in CORRIDOR_WAYPOINTS.items():
        pts = fetch_osrm_route(wps)
        routes[cid] = pts
        print(f"{cid}: {len(pts)} road-snapped vertices")
    out_path.write_text(json.dumps(routes, indent=2), encoding="utf-8")
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
