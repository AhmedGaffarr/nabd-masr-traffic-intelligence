"""Simulated Transit Vehicle GPS Producer along Cairo & Alexandria corridors."""

import json
import math
import os
import random
import sys
import time
from datetime import datetime, timezone

from data_quality import check_and_log


def _load_env(path: str = ".env") -> None:
    """Tiny .env loader (KEY=VALUE per line)."""
    full = os.path.join(os.path.dirname(os.path.abspath(__file__)), path)
    if not os.path.exists(full):
        return
    with open(full, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()

EVENT_HUB_CONN_STR = os.getenv("EVENT_HUB_CONN_STR", "")
EVENT_HUB_NAME = "vehicle_position_events"
PING_INTERVAL_SEC = 5  # 18 vehicles every 5s = ~311,000 events/day

# Simplified start/end waypoints for the 6 corridors
ROUTES = {
    "ring_road": ((30.0880, 31.3290), (29.9780, 31.2850)),
    "october_bridge": ((30.0480, 31.2100), (30.0620, 31.2550)),
    "corniche_el_nil": ((30.0150, 31.2280), (30.0750, 31.2350)),
    "salah_salem": ((30.0350, 31.2650), (30.0950, 31.3250)),
    "26_july_corridor": ((30.0580, 31.1200), (30.0620, 31.2150)),
    "alexandria_corniche": ((31.1980, 29.8850), (31.2450, 29.9650)),
}


def init_vehicles() -> list[dict]:
    """Create 18 virtual buses/microbuses (3 per corridor)."""
    vehicles = []
    corridor_ids = list(ROUTES.keys())
    for i in range(18):
        cid = corridor_ids[i % len(corridor_ids)]
        vehicles.append(
            {
                "vehicle_id": f"BUS_{i + 1:02d}",
                "corridor_id": cid,
                "progress": random.random(),
                "direction": 1 if i % 2 == 0 else -1,
            }
        )
    return vehicles


def step_vehicle(v: dict) -> dict:
    """Advance vehicle along its corridor and return a GPS event."""
    start, end = ROUTES[v["corridor_id"]]
    v["progress"] += v["direction"] * random.uniform(0.01, 0.03)
    if v["progress"] >= 1.0:
        v["progress"] = 1.0
        v["direction"] = -1
    elif v["progress"] <= 0.0:
        v["progress"] = 0.0
        v["direction"] = 1

    t = v["progress"]
    lat = start[0] + (end[0] - start[0]) * t
    lon = start[1] + (end[1] - start[1]) * t

    d_lat = (end[0] - start[0]) * v["direction"]
    d_lon = (end[1] - start[1]) * v["direction"]
    heading = (math.degrees(math.atan2(d_lon, d_lat)) + 360) % 360

    return {
        "event_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "vehicle_id": v["vehicle_id"],
        "corridor_id": v["corridor_id"],
        "lat": round(lat, 5),
        "lon": round(lon, 5),
        "speed_kmh": round(random.uniform(12.0, 55.0), 1),
        "heading_deg": int(heading),
    }


def send_events(events: list[dict]) -> None:
    """Send to Azure Event Hubs, or print locally if no connection string is set."""
    if not EVENT_HUB_CONN_STR:
        for ev in events[:3]:  # print first 3 in dry-run to avoid flooding console
            print("[DRY-RUN vehicle_position_events]", json.dumps(ev))
        print(f"[DRY-RUN] ...plus {max(0, len(events) - 3)} more vehicle events")
        return

    from azure.eventhub import EventData, EventHubProducerClient

    producer = EventHubProducerClient.from_connection_string(
        conn_str=EVENT_HUB_CONN_STR, eventhub_name=EVENT_HUB_NAME
    )
    with producer:
        batch = producer.create_batch()
        for ev in events:
            batch.add(EventData(json.dumps(ev)))
        producer.send_batch(batch)
    print(f"Sent {len(events)} vehicle events to {EVENT_HUB_NAME}")

def main(run_once: bool = False) -> None:
    vehicles = init_vehicles()
    try:
        while True:
            events = []
            for v in vehicles:
                event = step_vehicle(v)
                if check_and_log("vehicle_position_events", event):
                    events.append(event)
            if events:
                send_events(events)
            if run_once:
                break
            time.sleep(PING_INTERVAL_SEC)
    except KeyboardInterrupt:
        print("Stopped by user.")


if __name__ == "__main__":
    main(run_once="--once" in sys.argv)    