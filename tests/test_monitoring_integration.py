import unittest
from unittest.mock import patch

from backend.monitoring import MonitoringManager


class FakeCapture:

    def __init__(self):
        self.running = False
        self.error_count = 0

    @property
    def is_running(self):
        return self.running

    def start(self, callback):
        self.running = True
        self.callback = callback

    def stop(self):
        self.running = False


class TestMonitoringIntegration(unittest.TestCase):

    @patch("backend.monitoring.insert_event")
    def test_start_and_stop_monitoring(self, mock_event):

        manager = MonitoringManager()
        manager.capture = FakeCapture()

        self.assertTrue(manager.start())
        self.assertEqual(manager.get_status()["status"], "running")
        self.assertTrue(manager.capture.is_running)

        self.assertTrue(manager.stop())
        self.assertEqual(manager.get_status()["status"], "stopped")
        self.assertFalse(manager.capture.is_running)

        self.assertEqual(mock_event.call_count, 2)

    @patch("backend.monitoring.insert_event")
    def test_start_failure_rolls_back(self, mock_event):

        manager = MonitoringManager()
        manager.capture = FakeCapture()

        def fail_start(callback):
            raise RuntimeError("Simulated capture startup failure")

        manager.capture.start = fail_start

        with self.assertRaises(RuntimeError):
            manager.start()

        self.assertEqual(manager.get_status()["status"], "stopped")
        self.assertFalse(manager.worker.thread.is_alive())

        mock_event.assert_not_called()


if __name__ == "__main__":
    unittest.main()