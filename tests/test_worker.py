import unittest
import queue
from unittest.mock import patch

from backend.worker import BackendWorker


class TestBackendWorker(unittest.TestCase):

    def setUp(self):
        self.packet_queue = queue.Queue()

        self.worker = BackendWorker(
            packet_queue=self.packet_queue
        )

        self.worker.packet_batch = [
            {
                "timestamp": "2026-12-12T17:00:00",
                "src_ip": "192.168.1.10",
                "dst_ip": "192.168.1.20",
                "protocol": "TCP",
                "src_port": 5000,
                "dst_port": 80,
                "size": 100,
                "tcp_flags": "S",
                "direction": "outgoing"
            }
        ]

        self.worker.alert_batch = [
            {
                "timestamp": "2026-12-12T17:00:00",
                "rule_id": "TEST001",
                "alert_type": "Test Alert",
                "severity": "High",
                "src_ip": "192.168.1.10",
                "dst_ip": "192.168.1.20",
                "description": "Test alert."
            }
        ]

    # TEST 1: Successful database flush
    @patch("backend.worker.insert_monitoring_batch")
    def test_successful_flush(self, mock_insert):

        result = self.worker._flush()

        self.assertTrue(result)
        mock_insert.assert_called_once()

        self.assertEqual(self.worker.packet_batch, [])
        self.assertEqual(self.worker.alert_batch, [])

    # TEST 2: Failed flush followed by successful recovery
    @patch("backend.worker.insert_monitoring_batch")
    def test_retry_then_success(self, mock_insert):

        mock_insert.side_effect = [
            Exception("Temporary database error"),
            None
        ]

        first_result = self.worker._flush()

        self.assertFalse(first_result)
        self.assertTrue(self.worker.recovery_pending)

        second_result = self.worker._flush()

        self.assertTrue(second_result)
        self.assertEqual(mock_insert.call_count, 2)

        self.assertFalse(self.worker.recovery_pending)
        self.assertEqual(self.worker.packet_batch, [])
        self.assertEqual(self.worker.alert_batch, [])

    # TEST 3: Failed flush preserves packet and alert batches
    @patch("backend.worker.insert_monitoring_batch")
    def test_failed_retries_preserve_batches(self, mock_insert):

        mock_insert.side_effect = Exception("Database unavailable")

        result = self.worker._flush()

        self.assertFalse(result)
        self.assertTrue(self.worker.recovery_pending)

        self.assertEqual(mock_insert.call_count, 1)

        self.assertEqual(len(self.worker.packet_batch), 1)
        self.assertEqual(len(self.worker.alert_batch), 1)

    # TEST 4: Recovery state is recorded after failure
    @patch("backend.worker.insert_monitoring_batch")
    def test_recovery_state_after_failure(self, mock_insert):

        mock_insert.side_effect = Exception("Temporary error")

        result = self.worker._flush()

        self.assertFalse(result)
        self.assertTrue(self.worker.recovery_pending)

        self.assertEqual(self.worker.recovery_attempts, 1)
        self.assertGreater(self.worker.last_recovery_attempt, 0)

    # TEST 5: Recovery after database outage
    @patch("backend.worker.insert_monitoring_batch")
    def test_recovery_after_database_outage(self, mock_insert):

        mock_insert.side_effect = [
            Exception("Database unavailable"),
            None
        ]

        result = self.worker._flush()

        self.assertFalse(result)
        self.assertTrue(self.worker.recovery_pending)

        self.assertEqual(len(self.worker.packet_batch), 1)
        self.assertEqual(len(self.worker.alert_batch), 1)

        # Simulate database becoming available.
        result = self.worker._flush()

        self.assertTrue(result)
        self.assertFalse(self.worker.recovery_pending)

        self.assertEqual(self.worker.packet_batch, [])
        self.assertEqual(self.worker.alert_batch, [])

    # TEST 6: Original batch objects remain intact after failure
    @patch("backend.worker.insert_monitoring_batch")
    def test_recovery_preserves_original_batch(self, mock_insert):

        mock_insert.side_effect = Exception("Database unavailable")

        original_packet = self.worker.packet_batch[0]
        original_alert = self.worker.alert_batch[0]

        result = self.worker._flush()

        self.assertFalse(result)

        self.assertIs(
            self.worker.packet_batch[0],
            original_packet
        )

        self.assertIs(
            self.worker.alert_batch[0],
            original_alert
        )

    # TEST 7: Successful worker shutdown
    @patch("backend.worker.threading.Thread")
    def test_successful_shutdown(self, mock_thread):

        thread = mock_thread.return_value
        thread.is_alive.side_effect = [True, False]

        self.worker.thread = thread

        result = self.worker.stop()

        self.assertTrue(result)
        self.assertFalse(self.worker.running)

        thread.join.assert_called_once()

    # TEST 8: Worker shutdown timeout
    @patch("backend.worker.threading.Thread")
    def test_shutdown_timeout(self, mock_thread):

        thread = mock_thread.return_value
        thread.is_alive.return_value = True

        self.worker.thread = thread

        result = self.worker.stop()

        self.assertFalse(result)

        thread.join.assert_called_once()

    # TEST 9: Shutdown when worker was never started
    def test_shutdown_without_started_thread(self):

        self.worker.thread = None

        result = self.worker.stop()

        self.assertTrue(result)
        self.assertFalse(self.worker.running)


if __name__ == "__main__":
    unittest.main()
    