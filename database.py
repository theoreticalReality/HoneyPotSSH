
import sqlite3
import json
import hashlib

from logger import read_events

DB_FILE = "honeypot.db"


def get_connection(db_file=None):
    """Creates and returns a database connection."""

    connection = sqlite3.connect(db_file or DB_FILE)
    connection.row_factory = sqlite3.Row

    return connection


def init_db(db_file=None):
    """Creates the events table if it does not exist."""

    connection = get_connection(db_file)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_hash TEXT UNIQUE,
                timestamp TEXT NOT NULL,
                ip TEXT,
                event TEXT NOT NULL,
                username TEXT,
                password_length INTEGER,
                command TEXT,
                details TEXT
            )
        """)

        connection.commit()

    finally:
        connection.close()


def insert_event(event_data, db_file=None):
    """Inserts one event into the database."""

    event_hash = hashlib.sha256(
        json.dumps(
            event_data,
            sort_keys=True,
            ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()

    connection = get_connection(db_file)

    try:
        connection.execute("""
            INSERT OR IGNORE INTO events (
                event_hash,
                timestamp,
                ip,
                event,
                username,
                password_length,
                command,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event_hash,
            event_data.get("timestamp"),
            event_data.get("ip"),
            event_data.get("event", "unknown"),
            event_data.get("username"),
            event_data.get("password_length"),
            event_data.get("command"),
            json.dumps(
                {
                    key: value
                    for key, value in event_data.items()
                    if key not in {
                        "timestamp",
                        "ip",
                        "event",
                        "username",
                        "password_length",
                        "command",
                        "password"
                    }
                },
                ensure_ascii=False
            )
        ))

        connection.commit()

        return connection.total_changes > 0

    finally:
        connection.close()


def import_events(log_file=None, db_file=None):

    events = read_events(log_file)
    imported = 0

    init_db(db_file)

    for event in events:
        if insert_event(event, db_file):
            imported += 1

    return imported


def get_events(ip=None, event_type=None, limit=None, db_file=None):
    """Returns events with optional filters."""

    connection = get_connection(db_file)

    try:
        query = "SELECT * FROM events WHERE 1=1"
        params = []

        if ip:
            query += " AND ip = ?"
            params.append(ip)

        if event_type:
            query += " AND event = ?"
            params.append(event_type)

        query += " ORDER BY timestamp DESC, id DESC"

        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)

        rows = connection.execute(query, params).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def count_events(event_type=None, db_file=None):
    """Returns the total number of recorded events."""

    connection = get_connection(db_file)

    try:
        if event_type:
            result = connection.execute(
                "SELECT COUNT(*) FROM events WHERE event = ?",
                (event_type,)
            ).fetchone()
        else:
            result = connection.execute(
                "SELECT COUNT(*) FROM events"
            ).fetchone()

        return result[0]

    finally:
        connection.close()
