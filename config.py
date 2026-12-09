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
DETECTION = {}

# ---------------- BACKEND (owner: Abdullah) ----------------
# Flask host/port, database path, packet retention go here.
BACKEND = {}

# ---------------- FRONTEND (owner: Warisha) ----------------
# Refresh interval and API address live in frontend/static/js (see her handoff doc).
