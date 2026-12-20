import sqlite3
from pathlib import Path
from contextlib import contextmanager

from config import BACKEND


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database location
DB_PATH = BASE_DIR / BACKEND["database_path"]


# --------------------------------------------------
# 1. DATABASE CONNECTION
# --------------------------------------------------

@contextmanager
def get_connection():
    """
    Creates and manages an SQLite database connection.
    Automatically commits successful transactions
    and rolls back failed ones.
    """

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# 2. DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_database():
    """
    Creates all required database tables and indexes.
    Existing records are preserved.
    """

    with get_connection() as conn:

        # PACKETS TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS packets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                src_ip TEXT NOT NULL,
                dst_ip TEXT NOT NULL,
                protocol TEXT NOT NULL
                    CHECK(protocol IN ('TCP', 'UDP', 'ICMP')),
                src_port INTEGER,
                dst_port INTEGER,
                size INTEGER NOT NULL,
                tcp_flags TEXT,
                icmp_type INTEGER,
                direction TEXT NOT NULL
                    CHECK(direction IN ('incoming', 'outgoing', 'other'))
            )
        """)

        # BACKWARD-COMPATIBLE MIGRATION
        packet_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(packets)").fetchall()
        }

        if "icmp_type" not in packet_columns:
            conn.execute(
                "ALTER TABLE packets ADD COLUMN icmp_type INTEGER"
            )

        # ALERTS TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                rule_id TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL
                    CHECK(severity IN ('Low', 'Medium', 'High')),
                src_ip TEXT NOT NULL,
                dst_ip TEXT,
                description TEXT NOT NULL
            )
        """)

        # EVENTS TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)

        # TRAFFIC HISTORY TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS traffic_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                minute TEXT NOT NULL UNIQUE,
                total_packets INTEGER NOT NULL DEFAULT 0,
                tcp_count INTEGER NOT NULL DEFAULT 0,
                udp_count INTEGER NOT NULL DEFAULT 0,
                icmp_count INTEGER NOT NULL DEFAULT 0,
                incoming_count INTEGER NOT NULL DEFAULT 0,
                outgoing_count INTEGER NOT NULL DEFAULT 0
            )
        """)

        # INDEXES
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_packets_timestamp
            ON packets(timestamp)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_packets_src_ip
            ON packets(src_ip)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_packets_protocol
            ON packets(protocol)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_alerts_timestamp
            ON alerts(timestamp)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_timestamp
            ON events(timestamp)
        """)

    print("Database initialized successfully.")


# --------------------------------------------------
# 3. BATCH PACKET INSERTION
# --------------------------------------------------

def insert_packets_batch(packets):
    """
    Inserts multiple packet records in one transaction.

    packets: list of packet dictionaries.
    """

    if not packets:
        return 0

    query = """
        INSERT INTO packets (
            timestamp, src_ip, dst_ip, protocol,
            src_port, dst_port, size, tcp_flags, icmp_type, direction
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    values = [
        (
            packet["timestamp"],
            packet["src_ip"],
            packet["dst_ip"],
            packet["protocol"],
            packet["src_port"],
            packet["dst_port"],
            packet["size"],
            packet["tcp_flags"],
            packet.get("icmp_type"),
            packet["direction"]
        )
        for packet in packets
    ]

    with get_connection() as conn:
        conn.executemany(query, values)

    return len(values)


# --------------------------------------------------
# 4. ALERT INSERTION
# --------------------------------------------------

def insert_alert(alert):
    """
    Inserts one detection alert.
    Alert ID is generated automatically by SQLite.
    """

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO alerts (
                timestamp, rule_id, alert_type,
                severity, src_ip, dst_ip, description
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            alert["timestamp"],
            alert["rule_id"],
            alert["alert_type"],
            alert["severity"],
            alert["src_ip"],
            alert.get("dst_ip"),
            alert["description"]
        ))

        return cursor.lastrowid
    
def insert_alerts_batch(alerts):
    """
    Inserts multiple detection alerts in one transaction.
    """

    if not alerts:
        return 0

    query = """
        INSERT INTO alerts (
            timestamp, rule_id, alert_type,
            severity, src_ip, dst_ip, description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """

    values = [
        (
            alert["timestamp"],
            alert["rule_id"],
            alert["alert_type"],
            alert["severity"],
            alert["src_ip"],
            alert.get("dst_ip"),
            alert["description"]
        )
        for alert in alerts
    ]

    with get_connection() as conn:
        conn.executemany(query, values)

    return len(values)

def insert_monitoring_batch(packets, alerts):
    """
    Atomically inserts packet and alert batches.

    Both operations succeed together or both are rolled back.
    """

    packet_query = """
        INSERT INTO packets (
            timestamp, src_ip, dst_ip, protocol,
            src_port, dst_port, size, tcp_flags, icmp_type, direction
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    alert_query = """
        INSERT INTO alerts (
            timestamp, rule_id, alert_type,
            severity, src_ip, dst_ip, description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """

    packet_values = [
        (
            packet["timestamp"],
            packet["src_ip"],
            packet["dst_ip"],
            packet["protocol"],
            packet["src_port"],
            packet["dst_port"],
            packet["size"],
            packet["tcp_flags"],
            packet.get("icmp_type"),
            packet["direction"]
        )
        for packet in packets
    ]

    alert_values = [
        (
            alert["timestamp"],
            alert["rule_id"],
            alert["alert_type"],
            alert["severity"],
            alert["src_ip"],
            alert.get("dst_ip"),
            alert["description"]
        )
        for alert in alerts
    ]

    with get_connection() as conn:
        if packet_values:
            conn.executemany(packet_query, packet_values)

        if alert_values:
            conn.executemany(alert_query, alert_values)

    return {
        "packets_inserted": len(packet_values),
        "alerts_inserted": len(alert_values)
    }


# --------------------------------------------------
# 5. EVENT INSERTION
# --------------------------------------------------

def insert_event(event_type, message, timestamp):
    """
    Stores a system event.
    """

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO events (
                timestamp, event_type, message
            )
            VALUES (?, ?, ?)
        """, (timestamp, event_type, message))

        return cursor.lastrowid


# --------------------------------------------------
# 6. RETRIEVE PACKETS
# --------------------------------------------------

def get_packets(limit=100, offset=0, protocol=None, direction=None):
    """
    Retrieves packets, newest first.
    Supports protocol and direction filtering.
    """

    query = "SELECT * FROM packets WHERE 1=1"
    params = []

    if protocol:
        query += " AND protocol = ?"
        params.append(protocol.upper())

    if direction:
        query += " AND direction = ?"
        params.append(direction.lower())

    query += " ORDER BY id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# 7. RETRIEVE ALERTS
# --------------------------------------------------

def get_alerts(limit=50, offset=0, severity=None):

    query = "SELECT * FROM alerts WHERE 1=1"
    params = []

    if severity:
        query += " AND severity = ?"
        params.append(severity)

    query += " ORDER BY id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# 8. RETRIEVE EVENTS
# --------------------------------------------------

def get_events(limit=25, offset=0, search=None):

    query = "SELECT * FROM events WHERE 1=1"
    params = []

    if search:
        query += " AND (event_type LIKE ? OR message LIKE ?)"
        search_value = f"%{search}%"
        params.extend([search_value, search_value])

    query += " ORDER BY id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# 9. PACKET RETENTION
# --------------------------------------------------

def trim_old_packets():
    """
    Retains only the newest configured number of packets.
    """

    retention_limit = BACKEND["packet_retention_limit"]

    with get_connection() as conn:

        conn.execute("""
            DELETE FROM packets
            WHERE id NOT IN (
                SELECT id
                FROM packets
                ORDER BY id DESC
                LIMIT ?
            )
        """, (retention_limit,))


# --------------------------------------------------
# 10. TRAFFIC HISTORY
# --------------------------------------------------

def insert_traffic_history(summary):
    """
    Stores or updates one per-minute traffic summary.

    Expected keys:
    minute, total_packets, tcp_count, udp_count,
    icmp_count, incoming_count, outgoing_count
    """

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO traffic_history (
                minute, total_packets,
                tcp_count, udp_count, icmp_count,
                incoming_count, outgoing_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(minute) DO UPDATE SET
                total_packets = excluded.total_packets,
                tcp_count = excluded.tcp_count,
                udp_count = excluded.udp_count,
                icmp_count = excluded.icmp_count,
                incoming_count = excluded.incoming_count,
                outgoing_count = excluded.outgoing_count
        """, (
            summary["minute"],
            summary["total_packets"],
            summary["tcp_count"],
            summary["udp_count"],
            summary["icmp_count"],
            summary["incoming_count"],
            summary["outgoing_count"]
        ))


def get_traffic_history(minutes=60):
    """
    Retrieves historical traffic summaries.
    """

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM traffic_history
            ORDER BY minute DESC
            LIMIT ?
        """, (minutes,)).fetchall()

    return [dict(row) for row in reversed(rows)]