# Packet Record Specification (v1, owner: Noor)

Every captured packet becomes one record. Detection (Malaika) and Backend (Abdullah) receive exactly this shape.

| Field | Type | Example | Notes |
|---|---|---|---|
| timestamp | string | "2026-12-03T10:15:42" | ISO 8601, local time of the capture machine |
| src_ip | string | "192.168.1.10" | IPv4 |
| dst_ip | string | "142.250.1.1" | IPv4 |
| protocol | string | "TCP" | "TCP", "UDP" or "ICMP" only |
| src_port | int or null | 51234 | null for ICMP |
| dst_port | int or null | 443 | null for ICMP |
| size | int | 74 | bytes of the whole frame including the Ethernet header (same as the Length column in Wireshark). Can exceed 1514 on some adapters because of offloading |
| tcp_flags | string or null | "S" | Scapy flag letters (S=SYN, A=ACK, F=FIN, R=RST, P=PSH); null if not TCP |
| icmp_type | int or null | 8 | ICMP only: 8 = echo request (ping), 0 = echo reply. null for TCP and UDP |
| direction | string | "outgoing" | "incoming", "outgoing" or "other", decided from this machine's IP |

Not captured: IPv6, ARP, and other protocols (ignored on purpose).

## Statistics snapshot (TrafficMonitor.snapshot())
`total_packets`, `protocol_distribution` {TCP, UDP, ICMP}, `direction` {incoming, outgoing, other}, `packets_per_second`, `top_sources` [{ip, packets}].
