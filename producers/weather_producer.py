"""Open-Meteo Live Weather Producer for Cairo and Alexandria (UTC)."""

import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from health_monitor import FailureTracker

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
EVENT_HUB_NAME = "weather_events"
POLL_INTERVAL_SEC = 600  # 10 minutes

CITIES = [
    {"city": "Cairo", "lat": 30.0444, "lon": 31.2357},
    {"city": "Alexandria", "lat": 31.2001, "lon": 29.9187},
]


def fetch_city_weather(loc: dict, retries: int = 3) -> dict:
    """Fetch current weather in UTC from Open-Meteo, retrying with backoff."""
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={loc['lat']}&longitude={loc['lon']}"
        f"&current=temperature_2m,precipitation,weather_code,wind_speed_10m"
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                current = json.loads(resp.read().decode("utf-8"))["current"]
            break
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)

    return {
        "event_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "city": loc["city"],
        "temperature_c": float(current["temperature_2m"]),
        "wind_speed_kmh": float(current["wind_speed_10m"]),
        "precipitation_mm": float(current["precipitation"]),
        "weather_code": int(current["weather_code"]),
    }


def send_events(events: list[dict]) -> None:
    """Send to Azure Event Hubs, or print locally if no connection string is set."""
    if not EVENT_HUB_CONN_STR:
        for ev in events:
            print("[DRY-RUN weather_events]", json.dumps(ev))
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
    print(f"Sent {len(events)} weather events to {EVENT_HUB_NAME}")


def main(run_once: bool = False) -> None:
    tracker = FailureTracker("Open-Meteo API")
    while True:
        events = []
        for loc in CITIES:
            try:
                event = fetch_city_weather(loc)
                tracker.success()
                if check_and_log("weather_events", event):
                    events.append(event)
            except Exception as exc:
                tracker.failure(str(exc))
                print(f"Error fetching weather for {loc['city']}: {exc}")

        if events:
            send_events(events)

        if run_once:
            break
        time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    try:
        main(run_once="--once" in sys.argv)
    except KeyboardInterrupt:
        print("\n[Weather] Shutting down gracefully...")