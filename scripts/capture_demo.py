"""Manual check of the capture module. Run as administrator/root:
    python scripts/capture_demo.py
Captures for 15 seconds, runs a ping to 8.8.8.8 by itself during the capture (so ICMP shows up),
prints the first 15 packets plus every ICMP packet, then the statistics.
Compare with Wireshark using the display filter:  icmp   (expect 8 packets: 4 out, 4 in)."""
import os, sys, time, subprocess
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from capture.packet_capture import PacketCapture
from capture.traffic_monitor import TrafficMonitor

mon = TrafficMonitor()
icmp_dirs = Counter()
icmp_types = Counter()
shown = 0

def on_packet(rec):
    global shown
    mon.record(rec)
    is_icmp = rec["protocol"] == "ICMP"
    if is_icmp:
        icmp_dirs[rec["direction"]] += 1
        icmp_types[(rec["direction"], rec["icmp_type"])] += 1
    if is_icmp or shown < 15:
        shown += 1 if not is_icmp else 0
        print(rec["timestamp"], rec["direction"][:3], rec["protocol"],
              f'{rec["src_ip"]}:{rec["src_port"]} -> {rec["dst_ip"]}:{rec["dst_port"]}', rec["size"],
              ("icmp_type=" + str(rec["icmp_type"])) if is_icmp else "")

cap = PacketCapture()
print("Local IPs:", cap.local_ips, "| capturing 15 s (a 4-packet ping starts in 2 s)...")
cap.start(on_packet)
time.sleep(2)
count_flag = "-n" if os.name == "nt" else "-c"
subprocess.Popen(["ping", count_flag, "4", "8.8.8.8"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(13)
cap.stop()

snap = mon.snapshot()
print("\n--- statistics ---")
for k, v in snap.items():
    print(f"{k}: {v}")
print("\nICMP by direction:", dict(icmp_dirs), "(expected: outgoing 4, incoming 4)")
print("ICMP by (direction, type):", dict(icmp_types), "(expected: ('outgoing', 8): 4 echo requests, ('incoming', 0): 4 echo replies)")
