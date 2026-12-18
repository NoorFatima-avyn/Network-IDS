import logging
import queue
import threading
import time
from collections import Counter

from config import BACKEND
from database.database import (
    insert_monitoring_batch,
    insert_traffic_history,
    trim_old_packets,
)

log = logging.getLogger(__name__)


class BackendWorker:

    def __init__(self, packet_queue, detection_engine=None):
        self.packet_queue = packet_queue
        self.detection_engine = detection_engine

        self.running = False
        self.thread = None

        # Error tracking
        self.capture_errors = 0
        self.detection_errors = 0
        self.backend_errors = 0
        self.dropped_packets = 0
        self.last_error = None

        # Recovery tracking
        self.recovery_pending = False
        self.recovery_attempts = 0
        self.last_recovery_attempt = 0

        # Batches
        self.packet_batch = []
        self.alert_batch = []
        self.pending_history = []

        self.batch_size = BACKEND["batch_size"]
        self.flush_interval = BACKEND["batch_flush_interval"]
        self.cleanup_interval = BACKEND["cleanup_interval"]

        # Traffic history
        self.minute_counts = Counter()
        self.current_minute = None

        self.last_flush = time.monotonic()
        self.last_cleanup = time.monotonic()

    # --------------------------------------------------
    # THREAD MANAGEMENT
    # --------------------------------------------------

    def start(self):
        if self.thread and self.thread.is_alive():
            raise RuntimeError("Backend worker is already running.")

        if self.running:
            raise RuntimeError("Backend worker is already active.")

        self.running = True

        self.thread = threading.Thread(
            target=self._run,
            name="IDS-Backend-Worker",
            daemon=False
        )

        try:
            self.thread.start()

        except Exception:
            self.running = False
            self.thread = None
            raise

    # --------------------------------------------------
    # PACKET VALIDATION
    # --------------------------------------------------

    @staticmethod
    def _validate_packet(packet):
        required = (
            "timestamp",
            "src_ip",
            "dst_ip",
            "protocol",
            "size",
            "direction",
        )

        if not isinstance(packet, dict):
            raise ValueError("Packet must be a dictionary.")

        for field in required:
            if field not in packet or packet[field] is None:
                raise ValueError(f"Missing packet field: {field}")

        if packet["protocol"] not in ("TCP", "UDP", "ICMP"):
            raise ValueError("Unsupported packet protocol.")

        icmp_type = packet.get("icmp_type")

        if icmp_type is not None:
            if packet["protocol"] != "ICMP":
                raise ValueError("ICMP type is only valid for ICMP packets.")

            if (
                isinstance(icmp_type, bool)
                or not isinstance(icmp_type, int)
                or not 0 <= icmp_type <= 255
            ):
                raise ValueError("Invalid ICMP type.")

        if packet["direction"] not in (
            "incoming", "outgoing", "other"
        ):
            raise ValueError("Invalid packet direction.")

        if not isinstance(packet["size"], int) or packet["size"] < 0:
            raise ValueError("Invalid packet size.")

        if not isinstance(packet["timestamp"], str):
            raise ValueError("Invalid packet timestamp.")

        if len(packet["timestamp"]) < 16:
            raise ValueError("Invalid packet timestamp format.")

    # --------------------------------------------------
    # PACKET PROCESSING
    # --------------------------------------------------

    def _process_packet(self, packet):

        self._validate_packet(packet)

        minute = packet["timestamp"][:16]

        if (
            self.current_minute is not None
            and minute != self.current_minute
        ):
            self._queue_minute_history()

        self.current_minute = minute

        self.packet_batch.append(packet)

        self.minute_counts["total_packets"] += 1
        self.minute_counts[
            f'{packet["protocol"].lower()}_count'
        ] += 1

        if packet["direction"] in ("incoming", "outgoing"):
            self.minute_counts[
                f'{packet["direction"]}_count'
            ] += 1

        if self.detection_engine is not None:
            try:
                alerts = self.detection_engine.process(packet)

                if alerts:
                    self.alert_batch.extend(alerts)

            except Exception as exc:
                self.detection_errors += 1
                self.last_error = repr(exc)
                log.exception("Detection processing failed.")

        if len(self.packet_batch) >= self.batch_size:
            self._flush()

    # --------------------------------------------------
    # TRAFFIC HISTORY
    # --------------------------------------------------

    def _queue_minute_history(self):

        if self.current_minute is None:
            return

        summary = {
            "minute": self.current_minute,
            "total_packets": self.minute_counts["total_packets"],
            "tcp_count": self.minute_counts["tcp_count"],
            "udp_count": self.minute_counts["udp_count"],
            "icmp_count": self.minute_counts["icmp_count"],
            "incoming_count": self.minute_counts["incoming_count"],
            "outgoing_count": self.minute_counts["outgoing_count"],
        }

        if summary["total_packets"] > 0:
            self.pending_history.append(summary)

        self.minute_counts.clear()
        self.current_minute = None

    def _save_minute_history(self):

        while self.pending_history:

            summary = self.pending_history[0]

            try:
                insert_traffic_history(summary)

                self.pending_history.pop(0)

            except Exception as exc:
                self._record_backend_failure(
                    exc,
                    "Traffic history write failed."
                )
                return False

        return True

    # --------------------------------------------------
    # DATABASE FLUSHING
    # --------------------------------------------------

    def _flush(self):

        if not self.packet_batch and not self.alert_batch:
            if not self.pending_history:
                self.recovery_pending = False
                self.recovery_attempts = 0
                self.last_recovery_attempt = 0

            return True

        try:
            insert_monitoring_batch(
                self.packet_batch,
                self.alert_batch
            )

            self.packet_batch.clear()
            self.alert_batch.clear()

            self.last_flush = time.monotonic()

            # Clear recovery state only when all pending
            # recovery work has succeeded.
            if not self.pending_history:
                self.recovery_pending = False
                self.recovery_attempts = 0
                self.last_recovery_attempt = 0

            return True

        except Exception as exc:
            self._record_backend_failure(
                exc,
                "Database batch write failed."
            )

            return False

    def _record_backend_failure(self, error, message):

        self.backend_errors += 1
        self.last_error = repr(error)

        self.recovery_pending = True
        self.recovery_attempts += 1
        self.last_recovery_attempt = time.monotonic()

        log.exception(message)

    def _recover_pending(self):

        batch_success = self._flush()
        history_success = self._save_minute_history()

        if batch_success and history_success:
            self.recovery_pending = False
            self.recovery_attempts = 0
            self.last_recovery_attempt = 0
            return True

        return False

    # --------------------------------------------------
    # PACKET CLEANUP
    # --------------------------------------------------

    def _cleanup(self):

        now = time.monotonic()

        if now - self.last_cleanup < self.cleanup_interval:
            return

        # Advance the timer even on failure to avoid
        # repeatedly hammering the database.
        self.last_cleanup = now

        try:
            trim_old_packets()

        except Exception as exc:
            self.backend_errors += 1
            self.last_error = repr(exc)
            log.exception("Packet cleanup failed.")

    # --------------------------------------------------
    # MAIN WORKER LOOP
    # --------------------------------------------------

    def _run(self):

        while True:

            # During shutdown, save the final minute summary.
            if not self.running and self.packet_queue.empty():
                self._queue_minute_history()

                if (
                    not self.packet_batch
                    and not self.alert_batch
                    and not self.pending_history
                ):
                    break

            # Recover failed writes before processing
            # additional queued packets.
            if self.recovery_pending:

                now = time.monotonic()

                if (
                    now - self.last_recovery_attempt
                    >= BACKEND["recovery_retry_interval"]
                ):
                    self.last_recovery_attempt = now
                    self._recover_pending()

                else:
                    time.sleep(0.1)

                continue

            try:
                packet = self.packet_queue.get(timeout=0.2)

                try:
                    self._process_packet(packet)

                except Exception as exc:
                    self.backend_errors += 1
                    self.last_error = repr(exc)
                    log.exception("Worker packet processing failed.")

                finally:
                    self.packet_queue.task_done()

            except queue.Empty:
                pass

            now = time.monotonic()

            # Time-based batch flushing
            if (
                now - self.last_flush >= self.flush_interval
                and (self.packet_batch or self.alert_batch)
            ):
                self._flush()

            # Save pending history
            if self.pending_history and not self.recovery_pending:
                self._save_minute_history()

            # Periodic packet cleanup
            self._cleanup()

        log.info("Backend worker stopped successfully.")

    # --------------------------------------------------
    # SHUTDOWN
    # --------------------------------------------------

    def stop(self):

        self.running = False

        if self.thread is None:
            return True

        if self.thread.is_alive():

            self.thread.join(
                timeout=BACKEND["shutdown_timeout"]
            )

        if self.thread.is_alive():

            log.error(
                "Backend worker shutdown timed out after %s seconds.",
                BACKEND["shutdown_timeout"]
            )

            return False

        return True

    # --------------------------------------------------
    # CAPTURE ERROR REPORTING
    # --------------------------------------------------

    def record_capture_error(self, error):

        self.capture_errors += 1
        self.last_error = repr(error)

        log.error("Capture error: %s", error)
        