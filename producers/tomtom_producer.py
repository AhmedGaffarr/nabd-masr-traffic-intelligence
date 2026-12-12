"""TomTom Traffic Flow Producer for 6 major Cairo & Alexandria corridors."""

import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

from data_quality import check_and_log
from health_monitor import FailureTracker


def _load_env(path: str = ".env") -> None:
    """Tiny .env loader (KEY=VALUE per line) so no extra package is needed."""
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

TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY", "")
EVENT_HUB_CONN_STR = os.getenv("EVENT_HUB_CONN_STR", "")
EVENT_HUB_NAME = "traffic_events"
POLL_INTERVAL_SEC = 900  # 15 minutes

CORRIDORS = [
    {"corridor_id": "ring_road", "city": "Cairo", "lat": 30.0880, "lon": 31.3290},
    {"corridor_id": "october_bridge", "city": "Cairo", "lat": 30.0561, "lon": 31.2394},
    {"corridor_id": "corniche_el_nil", "city": "Cairo", "lat": 30.0444, "lon": 31.2286},
    {"corridor_id": "salah_salem", "city": "Cairo", "lat": 30.0680, "lon": 31.2980},
    {"corridor_id": "26_july_corridor", "city": "Cairo", "lat": 30.0609, "lon": 31.1850},
    {"corridor_id": "alexandria_corniche", "city": "Alexandria", "lat": 31.2094, "lon": 29.9097},
]


def fetch_corridor_traffic(corridor: dict, retries: int = 3) -> dict:
    """Fetch live traffic from TomTom, retrying with exponential backoff."""
    url = (
        f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
        f"?point={corridor['lat']},{corridor['lon']}&key={TOMTOM_API_KEY}"
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))["flowSegmentData"]
            break
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)

    return {
        "event_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "corridor_id": corridor["corridor_id"],
        "city": corridor["city"],
        "current_speed_kmh": float(data["currentSpeed"]),
        "free_flow_speed_kmh": float(data["freeFlowSpeed"]),
        "current_travel_time_sec": int(data["currentTravelTime"]),
        "free_flow_travel_time_sec": int(data["freeFlowTravelTime"]),
    }


def make_fake_jam(corridor: dict) -> dict:
    """Fake severe jam for the live demo (CRITICAL alert)."""
    return {
        "event_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "corridor_id": corridor["corridor_id"],
        "city": corridor["city"],
        "current_speed_kmh": 9.0,
        "free_flow_speed_kmh": 70.0,
        "current_travel_time_sec": 500,
        "free_flow_travel_time_sec": 150,
    }


def send_events(events: list[dict]) -> None:
    """Send to Azure Event Hubs, or print locally if no connection string is set."""
    if not EVENT_HUB_CONN_STR:
        for ev in events:
            print("[DRY-RUN traffic_events]", json.dumps(ev))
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
        print(f"Sent {len(events)} traffic events to {EVENT_HUB_NAME}")


def main(run_once: bool = False, simulate_jam: bool = False) -> None:
    tracker = FailureTracker("TomTom API")
    while True:
        events = []
        for corridor in CORRIDORS:
            try:
                if simulate_jam and corridor["corridor_id"] == "ring_road":
                    event = make_fake_jam(corridor)
                else:
                    event = fetch_corridor_traffic(corridor)
                tracker.success()
                if check_and_log("traffic_events", event):
                    events.append(event)
            except Exception as exc:
                tracker.failure(str(exc))
                print(f"Error fetching {corridor['corridor_id']}: {exc}")

        if events:
            send_events(events)

        if run_once:
            break
        time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    try:
        main(run_once="--once" in sys.argv, simulate_jam="--simulate-jam" in sys.argv)
    except KeyboardInterrupt:
        print("\n[TomTom] Shutting down gracefully...")