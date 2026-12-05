
from dashboard.database import (
    init_db,
    import_events,
    get_events,
    count_events
)

# Create database
init_db()

# Import events from logs.jsonl
imported = import_events()

print("New events imported:", imported)

# Count all events
print("Total events:", count_events())

# Count login attempts
print("Login attempts:", count_events("login_attempt"))

# Count commands
print("Commands:", count_events("command"))

# Display latest events
events = get_events(limit=5)

print("\nLatest events:")

for event in events:
    print(event)
