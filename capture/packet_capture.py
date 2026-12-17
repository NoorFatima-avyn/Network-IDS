"""Packet capture module (Noor).

Turns raw Scapy packets into the shared packet record described in
docs/design/packet_spec.md and hands each record to a callback.
Needs administrator/root rights (and Npcap on Windows) to sniff."""
import logging
import socket
from datetime import datetime

from scapy.all import AsyncSniffer, IP, TCP, UDP, ICMP

import config

log = logging.getLogger(__name__)


def detect_local_ips():
    """Return this machine's main IP without sending any traffic."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))   # UDP connect only picks a route, nothing is sent
        return [s.getsockname()[0]]
    except OSError:
        return ["127.0.0.1"]
    finally:
        s.close()


def packet_to_record(pkt, local_ips):
    """Convert one Scapy packet to a record dict, or None if it is not IPv4 TCP/UDP/ICMP."""
    if IP not in pkt:
        return None
    ip = pkt[IP]
    rec = {
        "timestamp": datetime.fromtimestamp(float(pkt.time)).isoformat(timespec="seconds"),
        "src_ip": ip.src, "dst_ip": ip.dst,
        "protocol": None, "src_port": None, "dst_port": None,
        "size": len(pkt), "tcp_flags": None, "icmp_type": None, "direction": "other",
    }
    if TCP in pkt:
        rec.update(protocol="TCP", src_port=pkt[TCP].sport, dst_port=pkt[TCP].dport,
                   tcp_flags=str(pkt[TCP].flags))
    elif UDP in pkt:
        rec.update(protocol="UDP", src_port=pkt[UDP].sport, dst_port=pkt[UDP].dport)
    elif ICMP in pkt:
        rec["protocol"] = "ICMP"
        rec["icmp_type"] = int(pkt[ICMP].type)   # 8 = echo request, 0 = echo reply
    else:
        return None
    if ip.src in local_ips:
        rec["direction"] = "outgoing"
    elif ip.dst in local_ips:
        rec["direction"] = "incoming"
    return rec


class PacketCapture:
    """start(callback) begins sniffing in a background thread; stop() ends it."""

    def __init__(self, interface=None, bpf_filter=None, local_ips=None):
        c = config.CAPTURE
        self.interface = interface or c["interface"]
        self.bpf_filter = bpf_filter or c["bpf_filter"]
        self.local_ips = local_ips or c["local_ips"] or detect_local_ips()
        self._sniffer = None
        self._callback = None
        self.error_count = 0      # packets whose processing or callback raised an error
        self.last_error = None    # text of the most recent error

    @property
    def is_running(self):
        return self._sniffer is not None and self._sniffer.running

    def _handle(self, pkt):
        """Called by Scapy for every packet. An error here must never stop the capture."""
        try:
            rec = packet_to_record(pkt, self.local_ips)
            if rec:
                self._callback(rec)
        except Exception as exc:
            self.error_count += 1
            self.last_error = repr(exc)
            if self.error_count <= 5 or self.error_count % 1000 == 0:
                log.exception("Packet handling failed (%d so far); capture continues", self.error_count)

    def start(self, callback):
        if self.is_running:
            return
        self._callback = callback
        self.error_count = 0
        self.last_error = None
        self._sniffer = AsyncSniffer(iface=self.interface, filter=self.bpf_filter,
                                     prn=self._handle, store=False)
        self._sniffer.start()

    def stop(self):
        if self.is_running:
            self._sniffer.stop()
        self._sniffer = None
