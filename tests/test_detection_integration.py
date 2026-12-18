
from datetime import datetime, timedelta

from app import app
from database.database import get_connection

manager = app.extensions["monitoring_manager"]
engine = manager.detection_engine

# Generate enough unique ports to trigger a port scan alert.
base_time = datetime.now()

alerts = []

for i in range(12):
    packet = {
        "timestamp": (
            base_time + timedelta(seconds=i * 0.1)
        ).isoformat(timespec="seconds"),
        "src_ip": "192.168.100.10",
        "dst_ip": "192.168.100.20",
        "protocol": "TCP",
        "src_port": 50000 + i,
        "dst_port": 1000 + i,
        "tcp_flags": "S",
        "icmp_type": None,
        "size": 100,
        "direction": "outgoing"
    }

    alerts.extend(engine.process(packet))

print("Generated alerts:", len(alerts))

for alert in alerts:
    print(alert)

# Save generated alerts using the database function.
from database.database import insert_monitoring_batch

insert_monitoring_batch([], alerts)

with get_connection() as conn:
    rows = conn.execute(
        "SELECT rule_id, src_ip, alert_type FROM alerts "
        "WHERE src_ip = ? ORDER BY id DESC LIMIT 5",
        ("192.168.100.10",)
    ).fetchall()

print("\nSaved alerts in database:")

for row in rows:
    print(tuple(row))
