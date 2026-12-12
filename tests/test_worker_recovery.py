import sqlite3
import unittest
from datetime import datetime
from unittest.mock import patch

from backend.worker import BackendWorker
from database.database import insert_monitoring_batch


class TestWorkerRecovery(unittest.TestCase):

    def test_database_failure_and_successful_recovery(self):

        worker = BackendWorker(packet_queue=None)

        packet = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "src_ip": "198.51.100.88",
            "dst_ip": "203.0.113.20",
            "protocol": "TCP",
            "src_port": 5001,
            "dst_port": 443,
            "size": 150,
            "tcp_flags": "S",
            "direction": "incoming"
        }

        alert = {
            "timestamp": packet["timestamp"],
            "rule_id": "RECOVERY-001",
            "alert_type": "Recovery Test",
            "severity": "High",
            "src_ip": packet["src_ip"],
            "dst_ip": packet["dst_ip"],
            "description": "Test alert for database recovery."
        }

        worker.packet_batch.append(packet)
        worker.alert_batch.append(alert)

        attempts = {"count": 0}

        def fail_once_then_write(packets, alerts):

            attempts["count"] += 1

            if attempts["count"] == 1:
                raise sqlite3.OperationalError(
                    "Simulated database failure"
                )

            return insert_monitoring_batch(packets, alerts)

        with patch(
            "backend.worker.insert_monitoring_batch",
            side_effect=fail_once_then_write
        ):

            # First database write should fail.
            first_result = worker._flush()

            self.assertFalse(first_result)
            self.assertTrue(worker.recovery_pending)

            # Pending data must remain available.
            self.assertEqual(len(worker.packet_batch), 1)
            self.assertEqual(len(worker.alert_batch), 1)

            # Retry the failed database operation.
            worker._recover_pending()

        # Verify successful recovery.
        self.assertEqual(attempts["count"], 2)
        self.assertFalse(worker.recovery_pending)

        self.assertEqual(len(worker.packet_batch), 0)
        self.assertEqual(len(worker.alert_batch), 0)

        self.assertEqual(worker.backend_errors, 1)


if __name__ == "__main__":
    unittest.main()
    