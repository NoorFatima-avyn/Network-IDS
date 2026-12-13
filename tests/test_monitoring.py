import unittest
import queue
from unittest.mock import Mock, patch

from backend.monitoring import MonitoringManager
from app import create_app


class TestMonitoringQueue(unittest.TestCase):

    def setUp(self):
        self.manager = MonitoringManager()
        self.manager.traffic_monitor.record = Mock()

    def test_packet_enters_queue(self):
        packet = {"protocol": "TCP"}

        self.manager._packet_callback(packet)

        self.assertEqual(self.manager.packet_queue.qsize(), 1)
        self.assertEqual(self.manager.worker.dropped_packets, 0)

    def test_full_queue_drops_packet(self):
        self.manager.packet_queue = queue.Queue(maxsize=1)
        self.manager.worker.packet_queue = self.manager.packet_queue

        self.manager.packet_queue.put({"protocol": "TCP"})

        self.manager._packet_callback({"protocol": "UDP"})

        self.assertEqual(self.manager.packet_queue.qsize(), 1)
        self.assertEqual(self.manager.worker.dropped_packets, 1)

    def test_multiple_dropped_packets(self):
        self.manager.packet_queue = queue.Queue(maxsize=1)
        self.manager.worker.packet_queue = self.manager.packet_queue

        self.manager.packet_queue.put({"protocol": "TCP"})

        for _ in range(5):
            self.manager._packet_callback({"protocol": "UDP"})

        self.assertEqual(self.manager.worker.dropped_packets, 5)

    def test_status_includes_dropped_packets(self):
        status = self.manager.get_status()

        self.assertIn("dropped_packets", status)
        self.assertEqual(status["dropped_packets"], 0)


class TestMonitoringAPI(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_status_api_includes_dropped_packets(self):
        manager = self.app.extensions["monitoring_manager"]
        manager.worker.dropped_packets = 7

        response = self.client.get("/api/status")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["dropped_packets"], 7)


if __name__ == "__main__":
    unittest.main()
    