import queue
import unittest
from datetime import datetime
from unittest.mock import patch

from backend.worker import BackendWorker
from database.database import insert_monitoring_batch


class TestWorkerShutdownIntegration(unittest.TestCase):

    def test_shutdown_drains_queued_packets(self):

        packet_queue = queue.Queue()

        worker = BackendWorker(packet_queue)

        packets = []

        for i in range(5):
            packets.append({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "src_ip": f"198.51.100.{i + 1}",
                "dst_ip": "203.0.113.10",
                "protocol": "TCP",
                "src_port": 5000 + i,
                "dst_port": 80,
                "size": 120,
                "tcp_flags": "S",
                "direction": "incoming"
            })

        captured_batches = []

        def capture_write(packet_batch, alert_batch):
            captured_batches.append(list(packet_batch))
            return insert_monitoring_batch(
                packet_batch,
                alert_batch
            )

        with patch(
            "backend.worker.insert_monitoring_batch",
            side_effect=capture_write
        ):
            for packet in packets:
                packet_queue.put(packet)

            worker.start()
            stopped = worker.stop()

        self.assertTrue(stopped)
        self.assertEqual(packet_queue.unfinished_tasks, 0)

        saved_packets = [
            packet
            for batch in captured_batches
            for packet in batch
        ]

        self.assertEqual(len(saved_packets), 5)

        saved_ips = {packet["src_ip"] for packet in saved_packets}
        expected_ips = {packet["src_ip"] for packet in packets}

        self.assertEqual(saved_ips, expected_ips)


if __name__ == "__main__":
    unittest.main()
    