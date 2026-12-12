"""Pipeline health alerts: console + log file, and Discord if a webhook is set."""

import json
import os
import urllib.request
from datetime import datetime, timezone


def _load_env(path: str = ".env") -> None:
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
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "health_alerts.log")


def alert(title: str, message: str) -> None:
    """Never raises: a failing alert must not stop the pipeline."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    text = f"[{now}] {title} | {message}"
    print("[HEALTH ALERT]", text)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(text + "\n")
    except Exception:
        pass

    webhook = os.getenv("DISCORD_HEALTH_WEBHOOK_URL", "")
    if not webhook:
        return
    try:
        payload = {"embeds": [{
            "title": f"\u26a0\ufe0f {title}",
            "description": message[:1800],
            "color": 0xEF4444,
            "footer": {"text": now},
        }]}
        req = urllib.request.Request(
            webhook,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "User-Agent": "DiscordBot (traffic-project, 1.0)"},
        )
        urllib.request.urlopen(req, timeout=10)
    except Exception as exc:
        print("[HEALTH ALERT] Discord send failed:", exc)


class FailureTracker:
    """Alerts once when a source fails threshold times in a row."""

    def __init__(self, name: str, threshold: int = 3):
        self.name = name
        self.threshold = threshold
        self.count = 0

    def success(self) -> None:
        self.count = 0

    def failure(self, reason: str) -> None:
        self.count += 1
        if self.count == self.threshold:
            alert(f"{self.name} is failing",
                  f"{self.count} failures in a row. Last error: {reason}")


if __name__ == "__main__":
    alert("Test alert", "health_monitor.py is working")