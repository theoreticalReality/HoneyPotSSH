import json
import threading
import os
from datetime import datetime, timezone

LOG_FILE = os.getenv("LOG_FILE", "logs.jsonl")

_lock = threading.Lock()


def log_event(ip, username, password=None, event="login_attempt",
              extra=None, log_file=None):

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ),
        "ip": ip,
        "event": event,
        "username": username,
    }

    if password is not None:
        record["password_length"] = len(password)

    if extra:
        reserved_fields = {
            "timestamp", "ip", "event",
            "username", "password", "password_length"
        }

        for key, value in extra.items():
            if key not in reserved_fields:
                record[key] = value

    path = log_file or LOG_FILE

    with _lock:
        with open(path, "a", encoding="utf-8") as file:
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    return record


def read_events(log_file=None):

    events = []
    path = log_file or LOG_FILE

    try:
        with open(path, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()

                if not line:
                    continue

                try:
                    event = json.loads(line)

                    if isinstance(event, dict):
                        events.append(event)

                except json.JSONDecodeError:
                    continue

    except FileNotFoundError:
        pass

    return events


def export_json(out_path="export.json", log_file=None):

    events = read_events(log_file)

    with open(out_path, "w", encoding="utf-8") as file:
        json.dump(
            events,
            file,
            ensure_ascii=False,
            indent=4
        )

    return len(events)


