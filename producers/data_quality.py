# producers/data_quality.py
import json
import logging
from datetime import datetime

CORRIDORS = {
    "ring_road", "october_bridge", "corniche_el_nil",
    "salah_salem", "26_july_corridor", "alexandria_corniche",
}
CITIES = {"Cairo", "Alexandria"}

bad_log = logging.getLogger("bad_records")
_h = logging.FileHandler("bad_records.log", encoding="utf-8")
_h.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
bad_log.addHandler(_h)
bad_log.setLevel(logging.WARNING)


def _valid_time(t):
    if not isinstance(t, str) or not t.endswith("Z"):
        return False
    try:
        datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ")
        return True
    except ValueError:
        return False


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate(hub: str, e: dict):
    """Returns (is_valid, reason)."""
    if not _valid_time(e.get("event_time")):
        return False, "event_time must be ISO-8601 UTC ending in Z"

    if hub == "traffic_events":
        if e.get("corridor_id") not in CORRIDORS:
            return False, f"unknown corridor_id: {e.get('corridor_id')}"
        if e.get("city") not in CITIES:
            return False, f"invalid city: {e.get('city')}"
        for k in ("current_speed_kmh", "free_flow_speed_kmh",
                  "current_travel_time_sec", "free_flow_travel_time_sec"):
            if not _num(e.get(k)) or e[k] <= 0:
                return False, f"{k} must be a number > 0 (got {e.get(k)})"

    elif hub == "weather_events":
        if e.get("city") not in CITIES:
            return False, f"invalid city: {e.get('city')}"
        t = e.get("temperature_c")
        if not _num(t) or not (-10 < t < 60):
            return False, f"temperature_c out of range (got {t})"
        for k in ("wind_speed_kmh", "precipitation_mm"):
            if not _num(e.get(k)) or e[k] < 0:
                return False, f"{k} must be >= 0 (got {e.get(k)})"
        if not isinstance(e.get("weather_code"), int):
            return False, "weather_code must be int"

    elif hub == "vehicle_position_events":
        if e.get("corridor_id") not in CORRIDORS:
            return False, f"unknown corridor_id: {e.get('corridor_id')}"
        if not e.get("vehicle_id"):
            return False, "missing vehicle_id"
        for k in ("lat", "lon"):
            v = e.get(k)
            if not _num(v) or not (29.0 < v < 32.0):
                return False, f"{k} out of range (got {v})"
        s = e.get("speed_kmh")
        if not _num(s) or not (0 <= s < 160):
            return False, f"speed_kmh out of range (got {s})"
        h = e.get("heading_deg")
        if not isinstance(h, int) or not (0 <= h < 360):
            return False, f"heading_deg out of range (got {h})"
    else:
        return False, f"unknown hub: {hub}"

    return True, "ok"


def check_and_log(hub: str, event: dict, on_reject=None):
    """Validate; on failure write to bad_records.log and call on_reject(hub, event, reason)."""
    ok, reason = validate(hub, event)
    if not ok:
        bad_log.warning("%s | %s | %s", hub, reason, json.dumps(event, ensure_ascii=False))
        try:
            from health_monitor import alert
            alert("Data quality rejected a record", f"{hub}: {reason}")
        except Exception:
            pass
        if on_reject:
            on_reject(hub, event, reason)
    return ok


if __name__ == "__main__":
    good = {"event_time": "2026-12-04T15:15:00Z", "corridor_id": "ring_road",
            "city": "Cairo", "current_speed_kmh": 24.5, "free_flow_speed_kmh": 70.0,
            "current_travel_time_sec": 420, "free_flow_travel_time_sec": 150}
    bad = {**good, "current_speed_kmh": -5}
    print("good:", validate("traffic_events", good))
    print("bad :", validate("traffic_events", bad))