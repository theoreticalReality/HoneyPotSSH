
from flask import Flask, render_template, request

from dashboard.stats import get_all_stats
from dashboard.database import get_events, import_events

app = Flask(__name__)


@app.route("/")
def index():
    import_events()
    stats = get_all_stats()

    # Get filter values from the URL
    ip_filter = request.args.get("ip", "")
    event_filter = request.args.get("event_type", "")

    # Get all available IP addresses
    all_events = get_events()
    ip_addresses = sorted({
        event["ip"]
        for event in all_events
        if event.get("ip")
    })

    # Get filtered events
    events = get_events(
        ip=ip_filter or None,
        event_type=event_filter or None,
        limit=20
    )

    return render_template(
        "index.html",
        stats=stats,
        events=events,
        ip_addresses=ip_addresses,
        selected_ip=ip_filter,
        selected_event=event_filter
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
