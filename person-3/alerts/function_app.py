import json
import logging
import math
import os
import re
from datetime import datetime, timezone
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

import azure.functions as func

app = func.FunctionApp()
CAIRO = ZoneInfo("Africa/Cairo")
FUNCTION_NAME = "traffic_alerts"
BATCH_SIZE = 4
MAX_RATE_LIMIT_WAIT = 5
CORRIDORS = {
    "ring_road": "Ring Road",
    "october_bridge": "6th of October Bridge",
    "salah_salem": "Salah Salem Road",
    "26_july_corridor": "26th of July Corridor",
    "corniche_el_nil": "Corniche El Nil",
    "alexandria_corniche": "Alexandria Corniche",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def required_text(alert, field):
    value = alert.get(field)
    if not isinstance(value, str) or not value.strip() or len(value) > 120:
        raise ValueError(field)
    return value.strip()


def number(alert, field, minimum=0):
    value = alert.get(field)
    if (
        type(value) not in (int, float)
        or value < minimum
        or not math.isfinite(value)
    ):
        raise ValueError(field)
    return value


def make_embed(alert):
    if not isinstance(alert, dict):
        raise ValueError("each alert must be an object")
    corridor = required_text(alert, "corridor_id")
    city = required_text(alert, "city")
    alert_type = required_text(alert, "alert_type").replace("_", " ").title()
    severity = required_text(alert, "severity").upper()
    speed = number(alert, "current_speed_kmh")
    congestion = number(alert, "congestion_index", minimum=-1)
    try:
        timestamp = datetime.fromisoformat(required_text(alert, "alert_time").replace("Z", "+00:00"))
        # Stream Analytics may serialize a UTC datetime without an offset.
        timestamp = timestamp.replace(tzinfo=timezone.utc) if timestamp.tzinfo is None else timestamp
        utc_time = timestamp.astimezone(timezone.utc)
        cairo_time = utc_time.astimezone(CAIRO)
    except (ValueError, OverflowError) as exc:
        raise ValueError("alert_time") from exc

    fields = {
        "Corridor": CORRIDORS.get(corridor, corridor.replace("_", " ").title())[:256],
        "City": city,
        "Current Speed": f"{speed:.1f} km/h",
        "Congestion Index": f"{congestion:.2f}",
        "Alert Type": alert_type[:256],
        "Severity": severity[:256],
    }
    return {
        "title": f"🚨 {severity} TRAFFIC ALERT",
        "color": 0xEF4444,
        "fields": [
            {"name": name, "value": value, "inline": True}
            for name, value in fields.items()
        ],
        "footer": {
            "text": f"UTC: {utc_time:%Y-%m-%d %H:%M} | Cairo: {cairo_time:%Y-%m-%d %H:%M}"
        },
        "timestamp": utc_time.isoformat(),
    }


def discord_endpoint():
    url = urlsplit(os.environ.get("DISCORD_TRAFFIC_WEBHOOK_URL", "").strip())
    if (
        url.scheme != "https"
        or url.netloc.lower() not in {"discord.com", "discordapp.com", "ptb.discord.com", "canary.discord.com"}
        or not re.fullmatch(r"/api(?:/v\d+)?/webhooks/\d+/[A-Za-z0-9_.-]+", url.path)
    ):
        raise ValueError("invalid Discord webhook configuration")
    query = dict(parse_qsl(url.query, keep_blank_values=True))
    if "thread_id" in query and not re.fullmatch(r"[0-9]+", query["thread_id"]):
        raise ValueError("invalid Discord thread")
    query["wait"] = "true"
    return url._replace(netloc="discord.com", query=urlencode(query), fragment="").geturl()


def send_embeds(endpoint, embeds):
    body = json.dumps({"embeds": embeds, "allowed_mentions": {"parse": []}}).encode()
    request = Request(endpoint, data=body, headers={
        "Content-Type": "application/json",
        "User-Agent": "TrafficIntelligence/1.0",
    })
    opener = build_opener(NoRedirect())
    try:
        with opener.open(request, timeout=8):
            return
    except HTTPError as exc:
        if exc.code != 429 or exc.headers is None:
            raise
        try:
            retry_after = float(exc.headers.get("Retry-After", "nan"))
        except ValueError:
            retry_after = math.nan
        if not 0 <= retry_after <= MAX_RATE_LIMIT_WAIT:
            raise
        exc.close()

    # Discord rejected this post before processing it. Retry just this chunk.
    sleep(retry_after)
    with opener.open(request, timeout=8):
        pass


@app.function_name(name=FUNCTION_NAME)
@app.route(route=FUNCTION_NAME, methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def traffic_alerts(req: func.HttpRequest) -> func.HttpResponse:
    try:
        payload = req.get_json()
        alerts = payload if isinstance(payload, list) else [payload]
        embeds = [make_embed(alert) for alert in alerts]
    except (ValueError, OverflowError):
        return func.HttpResponse("Invalid traffic alert payload.", status_code=400)

    if not embeds:
        return func.HttpResponse("No alerts to send.", status_code=200)

    try:
        endpoint = discord_endpoint()
    except ValueError:
        logging.error("Discord traffic webhook is missing or invalid.")
        return func.HttpResponse("Discord delivery is unavailable.", status_code=503)

    try:
        # Keep each post below both Discord limits (10 embeds and 6,000 characters).
        for start in range(0, len(embeds), BATCH_SIZE):
            send_embeds(endpoint, embeds[start:start + BATCH_SIZE])
    except HTTPError as exc:
        logging.warning("Discord traffic webhook returned HTTP %s.", exc.code)
        exc.close()
        status = 503 if exc.code == 429 or exc.code >= 500 else 502
        return func.HttpResponse("Discord delivery failed.", status_code=status)
    except (URLError, TimeoutError):
        logging.warning("Discord traffic webhook connection failed.")
        return func.HttpResponse("Discord delivery is unavailable.", status_code=503)

    return func.HttpResponse("Traffic alerts delivered.", status_code=200)
