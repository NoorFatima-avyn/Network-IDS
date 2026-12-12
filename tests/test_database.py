import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

from database import database


class TestDatabase(unittest.TestCase):

    def setUp(self):
        """Create a separate temporary database for each test."""

        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_db = Path(self.temp_dir.name) / "test_ids.db"

        self.db_patch = patch.object(
            database, "DB_PATH", self.test_db
        )
        self.db_patch.start()

        database.initialize_database()

        self.timestamp = "2026-12-12T10:30:00"

    def tearDown(self):
        """Clean up after each test."""

        self.db_patch.stop()
        self.temp_dir.cleanup()

    # -----------------------------------
    # SAMPLE DATA
    # -----------------------------------

    def sample_packet(self):
        return {
            "timestamp": self.timestamp,
            "src_ip": "192.168.1.10",
            "dst_ip": "142.250.1.1",
            "protocol": "TCP",
            "src_port": 51234,
            "dst_port": 443,
            "size": 74,
            "tcp_flags": "S",
            "direction": "outgoing"
        }

    def sample_alert(self):
        return {
            "timestamp": self.timestamp,
            "rule_id": "PORT_SCAN",
            "alert_type": "Port Scan",
            "severity": "High",
            "src_ip": "192.168.1.20",
            "dst_ip": "192.168.1.1",
            "description": "Multiple ports probed."
        }

    # -----------------------------------
    # TEST 1: PACKET INSERTION
    # -----------------------------------

    def test_packet_insertion(self):

        packet = self.sample_packet()

        result = database.insert_packets_batch([packet])

        self.assertEqual(result, 1)

        packets = database.get_packets()

        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0]["src_ip"], "192.168.1.10")

    # -----------------------------------
    # TEST 2: ALERT INSERTION
    # -----------------------------------

    def test_alert_insertion(self):

        alert = self.sample_alert()

        alert_id = database.insert_alert(alert)

        alerts = database.get_alerts()

        self.assertGreater(alert_id, 0)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["severity"], "High")

    # -----------------------------------
    # TEST 3: EVENT INSERTION
    # -----------------------------------

    def test_event_insertion(self):

        event_id = database.insert_event(
            "monitoring_started",
            "Monitoring successfully started",
            self.timestamp
        )

        events = database.get_events()

        self.assertGreater(event_id, 0)
        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0]["event_type"],
            "monitoring_started"
        )

    # -----------------------------------
    # TEST 4: TRAFFIC HISTORY
    # -----------------------------------

    def test_traffic_history(self):

        summary = {
            "minute": "2026-12-12T10:30",
            "total_packets": 100,
            "tcp_count": 70,
            "udp_count": 20,
            "icmp_count": 10,
            "incoming_count": 40,
            "outgoing_count": 60
        }

        database.insert_traffic_history(summary)

        history = database.get_traffic_history()

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["total_packets"], 100)

    # -----------------------------------
    # TEST 5: PACKET FILTERING
    # -----------------------------------

    def test_packet_filtering(self):

        tcp_packet = self.sample_packet()

        udp_packet = self.sample_packet()
        udp_packet["protocol"] = "UDP"
        udp_packet["tcp_flags"] = None

        database.insert_packets_batch([
            tcp_packet,
            udp_packet
        ])

        packets = database.get_packets(protocol="TCP")

        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0]["protocol"], "TCP")

    # -----------------------------------
    # TEST 6: PAGINATION
    # -----------------------------------

    def test_packet_pagination(self):

        packets = []

        for i in range(5):

            packet = self.sample_packet()
            packet["src_port"] = 50000 + i

            packets.append(packet)

        database.insert_packets_batch(packets)

        result = database.get_packets(limit=2, offset=0)

        self.assertEqual(len(result), 2)

    # -----------------------------------
    # TEST 7: PACKET RETENTION
    # -----------------------------------

    def test_packet_retention(self):

        packets = []

        for i in range(5):

            packet = self.sample_packet()
            packet["src_port"] = 50000 + i

            packets.append(packet)

        database.insert_packets_batch(packets)

        with patch.dict(
            database.BACKEND,
            {"packet_retention_limit": 3}
        ):
            database.trim_old_packets()

        remaining = database.get_packets(limit=100)

        self.assertEqual(len(remaining), 3)

    # -----------------------------------
    # TEST 8: EMPTY BATCH
    # -----------------------------------

    def test_empty_packet_batch(self):

        result = database.insert_packets_batch([])

        self.assertEqual(result, 0)
    
        # -----------------------------------
    # TEST 9: ATOMIC BATCH SUCCESS
    # -----------------------------------

    def test_atomic_batch_success(self):

        packet = self.sample_packet()
        alert = self.sample_alert()

        result = database.insert_monitoring_batch(
            [packet],
            [alert]
        )

        self.assertEqual(result["packets_inserted"], 1)
        self.assertEqual(result["alerts_inserted"], 1)

        self.assertEqual(len(database.get_packets()), 1)
        self.assertEqual(len(database.get_alerts()), 1)

    # -----------------------------------
    # TEST 10: ATOMIC EMPTY BATCH
    # -----------------------------------

    def test_atomic_empty_batch(self):

        result = database.insert_monitoring_batch([], [])

        self.assertEqual(result["packets_inserted"], 0)
        self.assertEqual(result["alerts_inserted"], 0)

        self.assertEqual(len(database.get_packets()), 0)
        self.assertEqual(len(database.get_alerts()), 0)

    # -----------------------------------
    # TEST 11: ATOMIC TRANSACTION ROLLBACK
    # -----------------------------------

    def test_atomic_batch_rollback(self):

        packet = self.sample_packet()
        alert = self.sample_alert()

        # Deliberately violate the severity CHECK constraint.
        alert["severity"] = "Critical"

        with self.assertRaises(Exception):
            database.insert_monitoring_batch(
                [packet],
                [alert]
            )

        # Neither operation should have been committed.
        self.assertEqual(len(database.get_packets()), 0)
        self.assertEqual(len(database.get_alerts()), 0)
        
if __name__ == "__main__":
    unittest.main()