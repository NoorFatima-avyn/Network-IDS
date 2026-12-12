import queue
import unittest

from backend.monitoring import MonitoringManager


class TestQueueOverflow(unittest.TestCase):

    def test_queue_full_increments_dropped_packets(self):

        manager = MonitoringManager()

        manager.packet_queue = queue.Queue(maxsize=1)

        manager.worker.dropped_packets = 0

        first_packet = {
            "timestamp": "2026-12-12T12:00:00",
            "src_ip": "192.0.2.1",
            "dst_ip": "192.0.2.2",
            "protocol": "TCP",
            "src_port": 5000,
            "dst_port": 80,
            "size": 100,
            "tcp_flags": "S",
            "direction": "incoming"
        }

        second_packet = {
            "timestamp": "2026-12-12T12:00:01",
            "src_ip": "192.0.2.3",
            "dst_ip": "192.0.2.4",
            "protocol": "UDP",
            "src_port": 5001,
            "dst_port": 53,
            "size": 120,
            "tcp_flags": None,
            "direction": "incoming"
        }

        manager.packet_queue.put_nowait(first_packet)

        manager._packet_callback(second_packet)

        self.assertEqual(manager.packet_queue.qsize(), 1)

        self.assertEqual(
            manager.worker.dropped_packets,
            1
        )

        self.assertEqual(
            manager.traffic_monitor.total,
            1
        )


if __name__ == "__main__":
    unittest.main()