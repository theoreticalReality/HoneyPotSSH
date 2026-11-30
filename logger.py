import json
import threading
from datetime import datetime, timezone

LOG_FILE = "logs.jsonl"
_lock = threading.Lock()

def log_event(ip, username, password, event = "login_attempt", extra = None, log_file = None):
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec = "seconds"),
        "ip": ip,
        "event": event,
        "username": username,
        "password": password,
    }
    if extra:
        record.update(extra)

    with _lock:
        with open(log_file or LOG_FILE, "a", encoding = "utf-8") as f:
            f.write(json.dumps(record, ensure_ascii = False) + "\n")
    return record

def read_events(log_file = None):
    events = []
    try:
        with open(log_file or LOG_FILE, "r", encoding = "utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        pass
    return events

def export_json(out_path = "export.json", log_file = None):
    events = read_events(log_file)
    with open(out_path, "w", encoding = "utf-8") as f:
        json.dump(events, f, ensure_ascii = False, indent = 2)
    return len(events)

