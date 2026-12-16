
from datetime import datetime
from detection.detection_rules import DetectionRules
from config import DETECTION


class DetectionEngine:

    def __init__(self):
        self.rules = DetectionRules()
        self.cooldown = {}
        self.cooldown_seconds = DETECTION.get(
            "alert_cooldown", 30
        )
        self.error_count = 0
        self.last_error = None

    def process(self, packet):
        alerts = []

        checks = [
            self.rules.detect_port_scan,
            self.rules.detect_syn_flood,
            self.rules.detect_icmp_flood,
            self.rules.detect_ping_sweep,
            self.rules.detect_high_traffic,
            self.rules.detect_sensitive_port
        ]

        try:
            for check in checks:
                try:
                    alert = check(packet)

                    if alert:
                        now = datetime.fromisoformat(
                            packet["timestamp"]
                        ).timestamp()

                        key = (
                            alert["rule_id"],
                            alert["src_ip"]
                        )

                        previous = self.cooldown.get(key)

                        if previous is None or (
                            now - previous >= self.cooldown_seconds
                        ):
                            alert["timestamp"] = packet["timestamp"]
                            alerts.append(alert)
                            self.cooldown[key] = now

                except Exception as exc:
                    self.error_count += 1
                    self.last_error = repr(exc)

        except Exception as exc:
            self.error_count += 1
            self.last_error = repr(exc)

        return alerts
