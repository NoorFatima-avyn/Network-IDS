# Capture Module Handoff Document
Version: 1.1 | Date: 2026-12-10 | Author: Noor Fatima (f25607145) | Read by: Malaika Sajjad (detection), Muhammad Abdullah Khan (backend)

## 1. Purpose and scope
Captures live IPv4 TCP, UDP and ICMP packets from a network interface, turns each one into a **packet record** (a Python dict), and gives it to your code through a callback. It also keeps running statistics (totals, protocol split, direction split, packets per second, top source IPs).

It does **not** detect attacks (Malaika's module), store anything in a database (Abdullah's module), or capture IPv6, ARP or other protocols (these are ignored on purpose).

## 2. Files and location
| File | What it holds |
|---|---|
| `capture/packet_capture.py` | `PacketCapture` class and `packet_to_record()` |
| `capture/traffic_monitor.py` | `TrafficMonitor` class (statistics) |
| `config.py` -> `CAPTURE` | Capture settings |
| `docs/design/packet_spec.md` | Packet record specification |
| `tests/test_capture.py` | Unit tests |
| `scripts/capture_demo.py` | Live manual check |

Branch: `network-monitoring`.

## 3. Setup and how to run
1. `pip install -r requirements.txt` (installs Scapy).
2. **Windows:** install Npcap from npcap.com and tick "WinPcap API-compatible mode".
3. Live capture needs **administrator rights** (Windows: run VS Code or the terminal as Administrator; Linux/macOS: `sudo`). Without them no packets arrive.
4. Quick check: `python scripts/capture_demo.py` prints live packets for 15 seconds, then the statistics.
5. Tests (need no admin rights): `python tests/test_capture.py`.

## 4. Inputs
Raw packets from the network interface, filtered by the BPF filter `tcp or udp or icmp`. Nothing needs to be passed in by hand.

## 5. Outputs
**Packet record**, one per packet, passed to your callback:
```json
{ "timestamp": "2026-12-10T10:15:42", "src_ip": "192.168.1.10", "dst_ip": "142.250.1.1",
  "protocol": "TCP", "src_port": 51234, "dst_port": 443, "size": 74,
  "tcp_flags": "S", "direction": "outgoing" }
```
Field rules: `size` is the whole frame in bytes including the Ethernet header (same as Wireshark's Length column). `protocol` is "TCP", "UDP" or "ICMP". Ports are `null` for ICMP. `tcp_flags` is `null` unless TCP (S=SYN, A=ACK, F=FIN, R=RST, P=PSH). `direction` is "incoming", "outgoing" or "other". Full table in `docs/design/packet_spec.md`.

**Statistics snapshot**, from `monitor.snapshot()`:
```json
{ "total_packets": 1520,
  "protocol_distribution": {"TCP": 1100, "UDP": 380, "ICMP": 40},
  "direction": {"incoming": 800, "outgoing": 700, "other": 20},
  "packets_per_second": 12.4,
  "top_sources": [{"ip": "192.168.1.10", "packets": 700}] }
```

## 6. How to use it from your code
```python
from capture.packet_capture import PacketCapture
from capture.traffic_monitor import TrafficMonitor

monitor = TrafficMonitor()
capture = PacketCapture()

def on_packet(rec):          # runs in the sniffer's background thread
    monitor.record(rec)
    # Malaika: pass rec to the detection engine here
    # Abdullah: put rec in a queue for batched database writes

capture.start(on_packet)     # returns immediately
capture.is_running           # True while sniffing
monitor.snapshot()           # dict for /api/stats
capture.stop()
monitor.reset()              # clears the statistics
```
**Important for callers:** the callback runs on a background thread for every packet, so keep it fast. Do **not** write to the database inside it (put records in a `queue.Queue` and write in batches). Calling `start()` twice does nothing the second time.

## 7. Configuration options (`config.py` -> `CAPTURE`)
| Setting | Default | Meaning |
|---|---|---|
| `interface` | `None` | Interface name, e.g. `"Wi-Fi"` or `"eth0"`. `None` uses Scapy's default. |
| `bpf_filter` | `"tcp or udp or icmp"` | Which packets to capture. |
| `local_ips` | `None` | This machine's IPs. `None` = auto-detect. Used for `direction`. |
| `pps_window_seconds` | `5` | Window for packets per second. |
| `top_sources_count` | `5` | Entries in `top_sources`. |

## 8. Dependencies
Scapy (>= 2.5). Npcap on Windows. Python standard library only otherwise.

## 9. How to test it
- `python tests/test_capture.py` should print 6 lines starting with PASS.
- Live: run `scripts/capture_demo.py` as administrator while Wireshark captures on the same interface, browse a site or run `ping 8.8.8.8`, and compare packet counts and fields.

## 10. Known limitations and issues
- IPv4 only; IPv6, ARP and other protocols are ignored.
- On a machine with several adapters (Wi-Fi, VPN, virtual), set `interface` and `local_ips` explicitly, because auto-detect may pick the wrong one and `direction` would come out as "other".
- `direction` is "other" for packets that neither start nor end at this machine.
- Timestamps have one-second precision.
- `size` can be larger than 1514 bytes (seen up to about 42,000) because Windows network adapters merge or split packets in hardware (offloading) before Scapy sees them. Do not treat a very large size as an attack.
- Normal browsing produces a lot of packets: about 3,300 packets in 15 seconds (peaks above 400 per second), almost all from one or two servers. Detection rules based on raw packet counts per source (for example "more than 500 packets in 10 seconds") would fire on ordinary downloads. Use SYN counts, distinct ports or distinct hosts instead, or raise the numbers, and ignore the machine's own IP as a source for rate rules.
- Broadcast packets from other devices on the network (for example UDP 24821 and NetBIOS ports 137/138) are captured with `direction` = "other".
- Live check on 2026-12-10 (Windows, Wi-Fi, Npcap): the local IP was detected correctly, TCP and UDP records were produced with correct IPs, ports, sizes and directions, and the same kinds of packets (for example 194-byte UDP broadcasts, 55-byte TCP keep-alives) appear in Wireshark with the same lengths. Wireshark showed 0 dropped packets. **Still to record:** ICMP (the first ping ran after the capture ended) and an exact packet-count comparison over the same time window.

## 11. Change log
| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-10 | First version |
| 1.1 | 2026-12-10 | Added live-check results, size note, and traffic-volume warning |
