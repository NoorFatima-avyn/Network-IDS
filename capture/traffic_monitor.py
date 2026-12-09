"""Traffic statistics (Noor). Feed every packet record to record(); read snapshot()."""
import threading
import time
from collections import Counter, deque

import config


class TrafficMonitor:
    def __init__(self):
        c = config.CAPTURE
        self._window = c["pps_window_seconds"]
        self._top_n = c["top_sources_count"]
        self._lock = threading.Lock()
        self.reset()

    def reset(self):
        with self._lock:
            self.total = 0
            self.by_protocol = Counter()
            self.by_direction = Counter()
            self.sources = Counter()
            self._recent = deque()      # arrival times for packets-per-second

    def record(self, rec):
        now = time.time()
        with self._lock:
            self.total += 1
            self.by_protocol[rec["protocol"]] += 1
            self.by_direction[rec["direction"]] += 1
            self.sources[rec["src_ip"]] += 1
            self._recent.append(now)
            self._trim(now)

    def _trim(self, now):
        while self._recent and now - self._recent[0] > self._window:
            self._recent.popleft()

    def snapshot(self):
        now = time.time()
        with self._lock:
            self._trim(now)
            return {
                "total_packets": self.total,
                "protocol_distribution": {p: self.by_protocol.get(p, 0) for p in ("TCP", "UDP", "ICMP")},
                "direction": {d: self.by_direction.get(d, 0) for d in ("incoming", "outgoing", "other")},
                "packets_per_second": round(len(self._recent) / self._window, 2),
                "top_sources": [{"ip": ip, "packets": n} for ip, n in self.sources.most_common(self._top_n)],
            }
