
import unittest
from datetime import datetime, timedelta

from detection.detection_engine import DetectionEngine


class TestDetectionEngine(unittest.TestCase):

    def setUp(self):
        self.engine = DetectionEngine()
        self.start = datetime(2026, 12, 18, 13, 0, 0)

    def packet(self, timestamp=None, **kwargs):
        packet = {
            "timestamp": (timestamp or self.start).isoformat(),
            "src_ip": "192.168.1.10",
            "dst_ip": "192.168.1.20",
            "protocol": "TCP",
            "src_port": 50000,
            "dst_port": 22,
            "tcp_flags": "S",
            "icmp_type": None,
            "size": 100,
            "direction": "incoming"
        }
        packet.update(kwargs)
        return packet

    def test_engine_generates_alert(self):
        alerts = self.engine.process(self.packet())

        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["rule_id"], "SENSITIVE_PORT")
        self.assertIn("timestamp", alerts[0])

    def test_engine_suppresses_repeated_alert(self):
        first = self.engine.process(self.packet())
        second = self.engine.process(
            self.packet(timestamp=self.start + timedelta(seconds=5))
        )

        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 0)

    def test_engine_allows_alert_after_cooldown(self):
        self.engine.process(self.packet())

        alerts = self.engine.process(
            self.packet(timestamp=self.start + timedelta(seconds=31))
        )

        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["rule_id"], "SENSITIVE_PORT")

    def test_engine_tracks_rule_and_source_separately(self):
        self.engine.process(self.packet())

        alerts = self.engine.process(
            self.packet(
                timestamp=self.start + timedelta(seconds=1),
                src_ip="192.168.1.11"
            )
        )

        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["src_ip"], "192.168.1.11")

    def test_engine_handles_bad_packet(self):
        alerts = self.engine.process({
            "src_ip": "192.168.1.10"
        })

        self.assertEqual(alerts, [])
        self.assertGreater(self.engine.error_count, 0)
        self.assertIsNotNone(self.engine.last_error)


if __name__ == "__main__":
    unittest.main()
