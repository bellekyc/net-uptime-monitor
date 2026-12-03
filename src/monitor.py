import csv
import json
import logging
import os
import socket
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CSV_FIELDS = ("timestamp", "target", "type", "status", "latency_ms", "details")


def validate_targets(targets):
    if not isinstance(targets, list) or not targets:
        raise ValueError("targets must be a non-empty JSON list")

    names = set()
    for index, target in enumerate(targets):
        if not isinstance(target, dict):
            raise ValueError(f"target {index + 1} must be a JSON object")

        name = target.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"target {index + 1} needs a non-empty name")
        if name in names:
            raise ValueError(f"target names must be unique: {name}")
        names.add(name)

        target_type = target.get("type")
        if target_type == "http":
            parsed_url = urlparse(target.get("url", ""))
            if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
                raise ValueError(f"HTTP target '{name}' needs a valid http or https URL")
        elif target_type == "tcp":
            port = target.get("port")
            if not isinstance(target.get("host"), str) or not target["host"].strip():
                raise ValueError(f"TCP target '{name}' needs a host")
            if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
                raise ValueError(f"TCP target '{name}' needs a port from 1 to 65535")
        else:
            raise ValueError(f"target '{name}' type must be 'http' or 'tcp'")

    return targets


def load_targets(path):
    with Path(path).open(encoding="utf-8") as target_file:
        targets = json.load(target_file)
    return validate_targets(targets)


def check_target(target, timeout):
    started = time.perf_counter()
    status = "up"
    details = ""

    try:
        if target["type"] == "http":
            request = Request(target["url"], method="GET")
            with urlopen(request, timeout=timeout) as response:
                response_code = response.status
            details = f"HTTP {response_code}"
            if not 200 <= response_code < 400:
                status = "down"
        else:
            with socket.create_connection((target["host"], target["port"]), timeout=timeout):
                pass
            details = "TCP connection succeeded"
    except HTTPError as error:
        status = "down"
        details = f"HTTP {error.code}"
    except (OSError, TimeoutError, URLError) as error:
        status = "down"
        details = str(error)[:300]

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target": target["name"],
        "type": target["type"],
        "status": status,
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        "details": details,
    }


def append_result(path, result):
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    needs_header = not output_path.exists() or output_path.stat().st_size == 0

    with output_path.open("a", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=CSV_FIELDS)
        if needs_header:
            writer.writeheader()
        writer.writerow(result)


def configured_path(variable, default):
    value = os.environ.get(variable)
    if not value:
        return default
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    try:
        interval = int(os.environ.get("MONITOR_INTERVAL_SECONDS", "30"))
        timeout = float(os.environ.get("MONITOR_TIMEOUT_SECONDS", "3"))
    except ValueError as error:
        raise SystemExit("monitor interval and timeout must be numbers") from error
    if interval < 1 or timeout <= 0:
        raise SystemExit("monitor interval must be at least 1 and timeout must be positive")

    targets_path = configured_path("TARGETS_FILE", ROOT / "config" / "targets.json")
    data_path = configured_path("DATA_FILE", ROOT / "data" / "uptime.csv")
    try:
        targets = load_targets(targets_path)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise SystemExit(f"could not load targets from {targets_path}: {error}") from error

    logging.info("Monitoring %d target(s) every %d second(s)", len(targets), interval)
    try:
        while True:
            for target in targets:
                result = check_target(target, timeout)
                append_result(data_path, result)
                logging.info(
                    "%s status=%s latency_ms=%.2f details=%s",
                    result["target"],
                    result["status"],
                    result["latency_ms"],
                    result["details"],
                )
            time.sleep(interval)
    except KeyboardInterrupt:
        logging.info("Monitor stopped")


if __name__ == "__main__":
    main()