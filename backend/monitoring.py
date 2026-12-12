import logging
import queue
import threading
from datetime import datetime

from capture.packet_capture import PacketCapture
from capture.traffic_monitor import TrafficMonitor
from backend.worker import BackendWorker
from database.database import insert_event
from config import BACKEND

log = logging.getLogger(__name__)


class MonitoringManager:

    def __init__(self, detection_engine=None):

        self.packet_queue = queue.Queue(
            maxsize=BACKEND["queue_max_size"]
        )

        self.capture = PacketCapture()
        self.traffic_monitor = TrafficMonitor()

        self.detection_engine = detection_engine

        self.worker = BackendWorker(
            packet_queue=self.packet_queue,
            detection_engine=detection_engine
        )

        self._lock = threading.Lock()

        self._running = False
        self._state = "stopped"

    # --------------------------------------------------
    # PACKET CALLBACK
    # --------------------------------------------------

    def _packet_callback(self, packet):

        try:
            self.traffic_monitor.record(packet)

            try:
                self.packet_queue.put_nowait(packet)

            except queue.Full:
                self.worker.dropped_packets += 1

        except Exception as exc:
            self.worker.record_capture_error(exc)
            log.exception("Packet callback failed.")

    # --------------------------------------------------
    # START MONITORING
    # --------------------------------------------------

    def start(self):

        with self._lock:

            if self._state == "running":
                return True

            if self._state == "stopping":
                raise RuntimeError(
                    "Previous monitoring session is still stopping."
                )

            if self.capture.is_running:
                raise RuntimeError(
                    "Capture is already running."
                )

            if (
                self.worker.thread
                and self.worker.thread.is_alive()
            ):
                raise RuntimeError(
                    "Previous backend worker is still alive."
                )

            if not self.packet_queue.empty():
                raise RuntimeError(
                    "Previous packet queue has not been drained."
                )

            self.traffic_monitor.reset()

            self.worker = BackendWorker(
                packet_queue=self.packet_queue,
                detection_engine=self.detection_engine
            )

            self._state = "starting"

            try:

                self.worker.start()

                self.capture.start(self._packet_callback)

                if not self.capture.is_running:
                    raise RuntimeError(
                        "Packet capture did not start."
                    )

                insert_event(
                    "monitoring_started",
                    "Network monitoring started.",
                    datetime.now().isoformat(timespec="seconds")
                )

                self._running = True
                self._state = "running"

                log.info("Network monitoring started.")

                return True

            except Exception:

                log.exception("Monitoring startup failed.")

                try:
                    if self.capture.is_running:
                        self.capture.stop()

                except Exception:
                    self._state = "stopping"
                    raise

                if not self.worker.stop():
                    self._state = "stopping"
                    raise RuntimeError(
                        "Startup failed and worker shutdown is incomplete."
                    )

                self._running = False
                self._state = "stopped"

                raise

    # --------------------------------------------------
    # STOP MONITORING
    # --------------------------------------------------

    def stop(self):

        with self._lock:

            if self._state == "stopped":
                return True

            # Stop capture first. The worker must not
            # exit while capture can still enqueue packets.
            try:

                if self.capture.is_running:
                    self.capture.stop()

                if self.capture.is_running:
                    self._state = "stopping"
                    self._running = False
                    return False

            except Exception:
                self._state = "stopping"
                self._running = False

                log.exception("Capture shutdown failed.")

                return False

            self._running = False
            self._state = "stopping"

            # Worker drains the queue and flushes pending data.
            if not self.worker.stop():

                log.error(
                    "Monitoring shutdown incomplete. "
                    "Backend worker is still active."
                )

                return False

            try:

                insert_event(
                    "monitoring_stopped",
                    "Network monitoring stopped.",
                    datetime.now().isoformat(timespec="seconds")
                )

            except Exception as exc:
                self.worker.backend_errors += 1
                self.worker.last_error = repr(exc)

                log.exception("Could not record monitoring stop event.")

            self._state = "stopped"

            log.info("Network monitoring stopped.")

            return True

    # --------------------------------------------------
    # STATUS
    # --------------------------------------------------

    def get_status(self):

        capture_errors = (
            self.capture.error_count
            + self.worker.capture_errors
        )

        return {
            "status": self._state,
            "capture_errors": capture_errors,
            "detection_errors": self.worker.detection_errors,
            "backend_errors": self.worker.backend_errors,
            "dropped_packets": self.worker.dropped_packets,
            "recovery_pending": self.worker.recovery_pending,
            "recovery_attempts": self.worker.recovery_attempts,
            "message": {
                "running": "Monitoring active.",
                "stopping": "Monitoring shutdown is in progress.",
                "starting": "Monitoring is starting.",
                "stopped": "Monitoring stopped."
            }.get(self._state, "Monitoring status unknown.")
        }

    # --------------------------------------------------
    # STATISTICS
    # --------------------------------------------------

    def get_stats(self):

        return self.traffic_monitor.snapshot()
    