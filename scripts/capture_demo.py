"""Quick manual check of the capture module. Run as administrator/root:
    python scripts/capture_demo.py
Prints packets for 15 seconds, then the statistics. Compare with Wireshark."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from capture.packet_capture import PacketCapture
from capture.traffic_monitor import TrafficMonitor

mon = TrafficMonitor()
def on_packet(rec):
    mon.record(rec)
    print(rec["timestamp"], rec["direction"][:3], rec["protocol"], f'{rec["src_ip"]}:{rec["src_port"]} -> {rec["dst_ip"]}:{rec["dst_port"]}', rec["size"])

cap = PacketCapture()
print("Local IPs:", cap.local_ips, "| capturing 15 s...")
cap.start(on_packet); time.sleep(15); cap.stop()
print(mon.snapshot())
