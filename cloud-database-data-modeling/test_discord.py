"""Send one synthetic TEST alert through the traffic alert Function."""

import getpass
import json
import os
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SETTING = "DISCORD_TRAFFIC_WEBHOOK_URL"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "alerts"))


def main():
    import azure.functions as func
    from function_app import FUNCTION_NAME, app

    if not os.environ.get(SETTING):
        if not sys.stdin.isatty():
            print("Open this script in a terminal to enter the webhook privately.")
            return 1
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                webhook = getpass.getpass("Paste the #traffic-alerts Discord webhook (hidden): ")
            except (getpass.GetPassWarning, EOFError, KeyboardInterrupt):
                print("No webhook entered.")
                return 1
        if not webhook.strip():
            print("No webhook entered.")
            return 1
        os.environ[SETTING] = webhook.strip()

    alert = json.loads((ROOT / "traffic-alert.sample.json").read_text(encoding="utf-8"))
    alert.update(severity="TEST", alert_type="synthetic_test", alert_time=datetime.now(timezone.utc).isoformat())
    request = func.HttpRequest(
        "POST", f"http://localhost/api/{FUNCTION_NAME}",
        headers={"Content-Type": "application/json"},
        body=json.dumps(alert).encode(),
    )
    handler = app.get_functions()[0].get_user_function()
    result = handler(request)
    print(f"HTTP {result.status_code} | {result.get_body().decode()}")
    return 0 if result.status_code == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
