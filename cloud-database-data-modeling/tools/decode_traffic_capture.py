"""Decode traffic, weather or vehicle Event Hubs Capture to staging JSON.

The historical filename is retained for existing callers.
"""

import argparse
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID
from urllib.parse import urlsplit

from fastavro import reader


CAPTURE_PATH = re.compile(
    r"raw/(?P<namespace>[a-zA-Z0-9-]{1,256})/(?P<hub>traffic_events|weather_events|vehicle_position_events)/"
    r"(?P<partition>[0-9]+)/[0-9]{4}(?:/[0-9]{2}){4}/[0-9]{2}\.avro"
)
FIELDS = {"traffic_events": (
    "event_time", "corridor_id", "city", "current_speed_kmh",
    "free_flow_speed_kmh", "current_travel_time_sec", "free_flow_travel_time_sec",
), "weather_events": (
    "event_time", "city", "temperature_c", "wind_speed_kmh", "precipitation_mm", "weather_code",
), "vehicle_position_events": (
    "event_time", "vehicle_id", "corridor_id", "lat", "lon", "speed_kmh", "heading_deg",
)}


def canonical_path(blob_path):
    path = blob_path.strip()
    if "://" in path:
        url = urlsplit(path)
        if url.query or url.fragment:
            raise ValueError("Capture identity must not contain a query or fragment.")
        if url.scheme == "https" and url.netloc.lower() in {
            "adlstrafficintelligence.blob.core.windows.net", "adlstrafficintelligence.dfs.core.windows.net",
        } and url.path.startswith("/trafficdata/"):
            path = url.path[len("/trafficdata/"):]
        elif url.scheme == "abfss" and url.netloc.lower() == "trafficdata@adlstrafficintelligence.dfs.core.windows.net":
            path = url.path[1:]
        else:
            raise ValueError("Expected the project trafficdata storage container.")
    if CAPTURE_PATH.fullmatch(path) is None:
        raise ValueError("Expected the original raw/<namespace>/<hub>/<partition>/... Capture path.")
    return path


def decoded_rows(source, blob_path, batch_id):
    path = CAPTURE_PATH.fullmatch(canonical_path(blob_path))
    partition = int(path["partition"])
    if partition > 2_147_483_647:
        raise ValueError("Capture partition does not fit SQL int.")

    for index, record in enumerate(reader(source), start=1):
        sequence = record.get("SequenceNumber")
        body = record.get("Body")
        if type(sequence) is not int or not 0 <= sequence <= 9_223_372_036_854_775_807 or not isinstance(body, bytes):
            raise ValueError(f"Capture record {index} has invalid SequenceNumber or Body.")
        try:
            payload = json.loads(body.decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Capture record {index} has an invalid UTF-8 JSON Body.") from exc
        if not isinstance(payload, dict):
            raise ValueError(f"Capture record {index} must contain a JSON object.")
        yield {
            "batch_id": str(batch_id),
            "namespace_name": path["namespace"],
            "partition_id": partition,
            "sequence_number": sequence,
            **{key: payload.get(key) for key in FIELDS[path["hub"]]},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("avro_file", type=Path)
    parser.add_argument("blob_path")
    parser.add_argument("batch_id", type=UUID)
    parser.add_argument("output_json", type=Path)
    args = parser.parse_args()
    if args.avro_file.resolve() == args.output_json.resolve():
        parser.error("Use a different path for the decoded JSON output.")

    temporary_path = None
    count = 0
    try:
        with args.avro_file.open("rb") as source, NamedTemporaryFile(
            dir=args.output_json.parent, mode="w", encoding="utf-8", delete=False
        ) as output:
            temporary_path = Path(output.name)
            output.write("[")
            for row in decoded_rows(source, args.blob_path, args.batch_id):
                if count:
                    output.write(",\n")
                json.dump(row, output, ensure_ascii=False, allow_nan=False)
                count += 1
            output.write("]\n")
        temporary_path.replace(args.output_json)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    print(f"Decoded {count} Capture records.")


if __name__ == "__main__":
    main()
