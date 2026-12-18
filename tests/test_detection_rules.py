
import unittest
from datetime import datetime, timedelta

from detection.detection_rules import DetectionRules


class TestDetectionRules(unittest.TestCase):

    def setUp(self):
        self.rules = DetectionRules()
        self.start = datetime(2026, 12, 18, 13, 0, 0)

    def packet(self, **kwargs):
        packet = {
            "timestamp": self.start.isoformat(),
            "src_ip": "192.168.1.10",
            "dst_ip": "192.168.1.20",
            "protocol": "TCP",
            "src_port": 50000,
            "dst_port": 80,
            "tcp_flags": "S",
            "icmp_type": None,
            "size": 100,
            "direction": "incoming"
        }
        packet.update(kwargs)
        return packet

    def test_port_scan_detected(self):
        alert = None
        for port in range(1, 13):
            alert = self.rules.detect_port_scan(
                self.packet(dst_port=port)
            )
        self.assertIsNotNone(alert)
        self.assertEqual(alert["rule_id"], "PORT_SCAN")

    def test_syn_flood_detected(self):
        alert = None
        for i in range(102):
            packet = self.packet(
                timestamp=(self.start + timedelta(milliseconds=i)).isoformat()
            )
            alert = self.rules.detect_syn_flood(packet)

        self.assertIsNotNone(alert)
        self.assertEqual(alert["rule_id"], "SYN_FLOOD")

    def test_syn_ack_not_counted(self):
        for i in range(105):
            packet = self.packet(
                tcp_flags="SA",
                timestamp=(self.start + timedelta(milliseconds=i)).isoformat()
            )
            alert = self.rules.detect_syn_flood(packet)

        self.assertIsNone(alert)
        self.assertEqual(len(self.rules.syn_history["192.168.1.10"]), 0)

    def test_icmp_flood_detected(self):
        alert = None
        for i in range(52):
            packet = self.packet(
                protocol="ICMP",
                icmp_type=8,
                timestamp=(self.start + timedelta(milliseconds=i)).isoformat()
            )
            alert = self.rules.detect_icmp_flood(packet)

        self.assertIsNotNone(alert)
        self.assertEqual(alert["rule_id"], "ICMP_FLOOD")

    def test_icmp_reply_not_counted(self):
        for i in range(55):
            packet = self.packet(
                protocol="ICMP",
                icmp_type=0,
                timestamp=(self.start + timedelta(milliseconds=i)).isoformat()
            )
            alert = self.rules.detect_icmp_flood(packet)

        self.assertIsNone(alert)
        self.assertEqual(len(self.rules.icmp_history["192.168.1.10"]), 0)

    def test_ping_sweep_detected(self):
        alert = None
        for i in range(12):
            packet = self.packet(
                protocol="ICMP",
                icmp_type=8,
                dst_ip=f"192.168.1.{i + 1}",
                timestamp=(self.start + timedelta(milliseconds=i)).isoformat()
            )
            alert = self.rules.detect_ping_sweep(packet)

        self.assertIsNotNone(alert)
        self.assertEqual(alert["rule_id"], "PING_SWEEP")

    def test_repeated_ping_to_one_host_not_sweep(self):
        for i in range(15):
            packet = self.packet(
                protocol="ICMP",
                icmp_type=8,
                dst_ip="192.168.1.20",
                timestamp=(self.start + timedelta(milliseconds=i)).isoformat()
            )
            alert = self.rules.detect_ping_sweep(packet)

        self.assertIsNone(alert)

    def test_high_traffic_detected(self):
        alert = None
        for i in range(2502):
            packet = self.packet(
                timestamp=(self.start + timedelta(milliseconds=i)).isoformat()
            )
            alert = self.rules.detect_high_traffic(packet)

        self.assertIsNotNone(alert)
        self.assertEqual(alert["rule_id"], "HIGH_TRAFFIC")

    def test_sensitive_port_detected(self):
        packet = self.packet(dst_port=22)
        alert = self.rules.detect_sensitive_port(packet)

        self.assertIsNotNone(alert)
        self.assertEqual(alert["rule_id"], "SENSITIVE_PORT")

    def test_outgoing_sensitive_port_ignored(self):
        packet = self.packet(
            dst_port=22,
            direction="outgoing"
        )
        alert = self.rules.detect_sensitive_port(packet)

        self.assertIsNone(alert)


if __name__ == "__main__":
    unittest.main()
