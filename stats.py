
from collections import Counter

from database import get_events, count_events


def get_general_stats():
    """Returns general honeypot statistics."""

    events = get_events()

    unique_ips = {
        event["ip"]
        for event in events
        if event.get("ip")
    }

    return {
        "total_events": len(events),
        "unique_ips": len(unique_ips),
        "login_attempts": count_events("login_attempt"),
        "commands": count_events("command")
    }


def get_top_ips(limit=5):
    """Returns the most active IP addresses."""

    events = get_events()

    ip_counter = Counter(
        event["ip"]
        for event in events
        if event.get("ip")
    )

    return [
        {"ip": ip, "count": count}
        for ip, count in ip_counter.most_common(limit)
    ]


def get_top_commands(limit=5):
    """Returns the most frequently executed commands."""

    events = get_events(event_type="command")

    command_counter = Counter(
        event["command"]
        for event in events
        if event.get("command")
    )

    return [
        {"command": command, "count": count}
        for command, count in command_counter.most_common(limit)
    ]


def get_activity_by_day():
    """Groups events by calendar day."""

    events = get_events()
    activity = Counter()

    for event in events:
        timestamp = event.get("timestamp")

        if timestamp:
            day = timestamp.split("T")[0]
            activity[day] += 1

    return [
        {"date": day, "count": count}
        for day, count in sorted(activity.items())
    ]


def get_all_stats():
    """Returns all statistics in one dictionary."""

    return {
        "general": get_general_stats(),
        "top_ips": get_top_ips(),
        "top_commands": get_top_commands(),
        "activity_by_day": get_activity_by_day()
    }
