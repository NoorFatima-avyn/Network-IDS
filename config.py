"""Central settings for the Network IDS. One section per module owner.
Change values here, not inside the module code."""

# ---------------- CAPTURE (owner: Noor) ----------------
CAPTURE = {
    "interface": None,        # None = Scapy default interface. Example: "Wi-Fi" or "eth0"
    "bpf_filter": "tcp or udp or icmp",   # only these protocols are captured
    "local_ips": None,        # None = auto-detect this machine's IP. Or set a list, e.g. ["192.168.1.10"]
    "pps_window_seconds": 5,  # window used for the packets-per-second figure
    "top_sources_count": 5,   # how many top source IPs the statistics report
}

# ---------------- DETECTION (owner: Malaika) ----------------
# Rule thresholds, time windows and severities go here.
# ---------------- DETECTION (owner: Malaika) ----------------
# Rule thresholds and time windows.
DETECTION = {
    "port_scan": {
        "window": 10,
        "threshold": 10
    },
    "syn_flood": {
        "window": 5,
        "threshold": 100
    },
    "icmp_flood": {
        "window": 5,
        "threshold": 50
    },
    "ping_sweep": {
        "window": 10,
        "threshold": 10
    },
    "high_traffic": {
        "window": 5,
        "threshold": 2500
    },
    "sensitive_ports": [
        21, 22, 23, 25, 53,
        80, 135, 139, 443, 445,
        3306, 3389, 5432, 8080
    ],
    "alert_cooldown": 30
}

# ---------------- BACKEND (owner: Abdullah) ----------------
BACKEND = {
    "host": "127.0.0.1",
    "port": 5000,
    "debug": False,

    # Database
    "database_path": "database/ids.db",

    # Packet storage
    "packet_retention_limit": 50000,
    "queue_max_size": 10000,

    # Batch processing
    "batch_size": 100,
    "batch_flush_interval": 1,

    # Shutdown
    "shutdown_timeout": 10,

    # Recovery
    "recovery_retry_interval": 5,

    # Cleanup
    "cleanup_interval": 60,
}


# ---------------- FRONTEND (owner: Warisha) ----------------
# Refresh interval and API address live in frontend/static/js (see her handoff doc).
