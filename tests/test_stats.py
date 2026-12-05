
from dashboard.stats import (
    get_general_stats,
    get_top_ips,
    get_top_commands,
    get_activity_by_day,
    get_all_stats
)

print("GENERAL STATISTICS:")
print(get_general_stats())

print("\nTOP IP ADDRESSES:")
print(get_top_ips())

print("\nTOP COMMANDS:")
print(get_top_commands())

print("\nACTIVITY BY DAY:")
print(get_activity_by_day())

print("\nALL STATISTICS:")
print(get_all_stats())
