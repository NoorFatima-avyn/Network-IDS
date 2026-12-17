"""Run from the project root:  python -m pytest tests/   (or: python tests/test_capture.py)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scapy.all import IP, TCP, UDP, ICMP, ARP, Ether
from capture.packet_capture import packet_to_record, PacketCapture
from capture.traffic_monitor import TrafficMonitor

LOCAL = ["192.168.1.10"]

def test_tcp_outgoing():
    r = packet_to_record(IP(src="192.168.1.10", dst="8.8.8.8") / TCP(sport=50000, dport=443, flags="S"), LOCAL)
    assert r["protocol"] == "TCP" and r["dst_port"] == 443 and r["tcp_flags"] == "S"
    assert r["direction"] == "outgoing"

def test_udp_incoming():
    r = packet_to_record(IP(src="8.8.8.8", dst="192.168.1.10") / UDP(sport=53, dport=40000), LOCAL)
    assert r["protocol"] == "UDP" and r["direction"] == "incoming"

def test_icmp_has_no_ports():
    r = packet_to_record(IP(src="192.168.1.55", dst="192.168.1.10") / ICMP(), LOCAL)
    assert r["protocol"] == "ICMP" and r["src_port"] is None
    assert r["icmp_type"] == 8            # default ICMP() is an echo request

def test_icmp_echo_reply_type():
    r = packet_to_record(IP(src="8.8.8.8", dst="192.168.1.10") / ICMP(type=0), LOCAL)
    assert r["icmp_type"] == 0 and r["direction"] == "incoming"

def test_non_icmp_has_no_icmp_type():
    r = packet_to_record(IP(src="192.168.1.10", dst="8.8.8.8") / TCP(flags="S"), LOCAL)
    assert r["icmp_type"] is None

def test_other_direction():
    r = packet_to_record(IP(src="1.1.1.1", dst="2.2.2.2") / TCP(), LOCAL)
    assert r["direction"] == "other"

def test_non_ip_ignored():
    assert packet_to_record(Ether() / ARP(), LOCAL) is None

def test_monitor_counts():
    m = TrafficMonitor()
    for proto, d, src in [("TCP", "incoming", "1.1.1.1"), ("TCP", "outgoing", "1.1.1.1"), ("ICMP", "incoming", "2.2.2.2")]:
        m.record({"protocol": proto, "direction": d, "src_ip": src})
    s = m.snapshot()
    assert s["total_packets"] == 3
    assert s["protocol_distribution"] == {"TCP": 2, "UDP": 0, "ICMP": 1}
    assert s["top_sources"][0] == {"ip": "1.1.1.1", "packets": 2}

def test_callback_error_does_not_stop_capture():
    cap = PacketCapture(local_ips=LOCAL)
    got = []
    def bad(rec): raise ValueError("boom")
    pkt = IP(src="192.168.1.10", dst="8.8.8.8") / TCP(sport=1, dport=443)
    cap._callback = bad
    cap._handle(pkt); cap._handle(pkt)
    assert cap.error_count == 2 and "boom" in cap.last_error
    cap._callback = got.append
    cap._handle(pkt)                      # capture still works after errors
    assert len(got) == 1 and got[0]["dst_port"] == 443

if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
