
from collections import defaultdict, deque
from datetime import datetime

from config import DETECTION


class DetectionRules:

    def __init__(self):
        self.port_history = defaultdict(deque)
        self.syn_history = defaultdict(deque)
        self.icmp_history = defaultdict(deque)
        self.ping_history = defaultdict(deque)
        self.traffic_history = defaultdict(deque)

    def get_time(self, packet):
        return datetime.fromisoformat(
            packet["timestamp"]
        ).timestamp()

    def clean_history(self, history, current_time, window):
        while history and current_time - history[0][0] > window:
            history.popleft()

    # RULE 1: PORT SCAN
    def detect_port_scan(self, packet):
        src = packet.get("src_ip")
        port = packet.get("dst_port")

        if not src or port is None:
            return None

        settings = DETECTION["port_scan"]
        now = self.get_time(packet)
        history = self.port_history[src]

        history.append((now, port))
        self.clean_history(history, now, settings["window"])

        ports = {p for t, p in history}

        if len(ports) > settings["threshold"]:
            return {
                "rule_id": "PORT_SCAN",
                "alert_type": "Port scan",
                "severity": "High",
                "src_ip": src,
                "dst_ip": None,
                "description": (
                    f"{len(ports)} distinct ports probed in "
                    f'{settings["window"]} seconds'
                )
            }

        return None

    # RULE 2: SYN FLOOD
    def detect_syn_flood(self, packet):
        if packet.get("protocol") != "TCP":
            return None

        src = packet.get("src_ip")
        flags = packet.get("tcp_flags") or ""

        if not src or str(flags) != "S":
          return None

        settings = DETECTION["syn_flood"]
        now = self.get_time(packet)
        history = self.syn_history[src]

        history.append((now, 1))
        self.clean_history(history, now, settings["window"])

        if len(history) > settings["threshold"]:
            return {
                "rule_id": "SYN_FLOOD",
                "alert_type": "SYN flood",
                "severity": "High",
                "src_ip": src,
                "dst_ip": None,
                "description": (
                    f"{len(history)} SYN packets in "
                    f'{settings["window"]} seconds'
                )
            }

        return None

    # RULE 3: ICMP FLOOD
    def detect_icmp_flood(self, packet):
        if packet.get("protocol") != "ICMP":
            return None

        if packet.get("icmp_type") != 8:
           return None

        src = packet.get("src_ip")

        if not src:
            return None

        settings = DETECTION["icmp_flood"]
        now = self.get_time(packet)
        history = self.icmp_history[src]

        history.append((now, 1))
        self.clean_history(history, now, settings["window"])

        if len(history) > settings["threshold"]:
            return {
                "rule_id": "ICMP_FLOOD",
                "alert_type": "ICMP flood",
                "severity": "Medium",
                "src_ip": src,
                "dst_ip": None,
                "description": (
                    f"{len(history)} ICMP packets in "
                    f'{settings["window"]} seconds'
                )
            }

        return None

    # RULE 4: PING SWEEP
    def detect_ping_sweep(self, packet):
        if packet.get("protocol") != "ICMP":
            return None

        if packet.get("icmp_type") != 8:
         return None
        src = packet.get("src_ip")
        dst = packet.get("dst_ip")

        if not src or not dst:
            return None

        settings = DETECTION["ping_sweep"]
        now = self.get_time(packet)
        history = self.ping_history[src]

        history.append((now, dst))
        self.clean_history(history, now, settings["window"])

        destinations = {ip for t, ip in history}

        if len(destinations) > settings["threshold"]:
            return {
                "rule_id": "PING_SWEEP",
                "alert_type": "Ping sweep",
                "severity": "Medium",
                "src_ip": src,
                "dst_ip": None,
                "description": (
                    f"{len(destinations)} different hosts pinged in "
                    f'{settings["window"]} seconds'
                )
            }

        return None

    # RULE 5: HIGH TRAFFIC RATE
    def detect_high_traffic(self, packet):
        src = packet.get("src_ip")

        if not src:
            return None

        settings = DETECTION["high_traffic"]
        now = self.get_time(packet)
        history = self.traffic_history[src]

        history.append((now, 1))
        self.clean_history(history, now, settings["window"])

        if len(history) > settings["threshold"]:
            return {
                "rule_id": "HIGH_TRAFFIC",
                "alert_type": "High traffic rate",
                "severity": "Medium",
                "src_ip": src,
                "dst_ip": None,
                "description": (
                    f"{len(history)} packets in "
                    f'{settings["window"]} seconds'
                )
            }

        return None

    # RULE 6: SENSITIVE PORT ACCESS
    def detect_sensitive_port(self, packet):
        sensitive_ports = DETECTION["sensitive_ports"]

        if packet.get("direction") != "incoming":
            return None

        port = packet.get("dst_port")
        src = packet.get("src_ip")

        if port not in sensitive_ports or not src:
            return None

        return {
            "rule_id": "SENSITIVE_PORT",
            "alert_type": "Sensitive port access",
            "severity": "Low",
            "src_ip": src,
            "dst_ip": packet.get("dst_ip"),
            "description": (
                f"Incoming connection attempt to sensitive port {port}"
            )
        }
