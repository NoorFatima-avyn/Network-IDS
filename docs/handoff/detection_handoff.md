
# Network IDS – Detection Module Handoff

**Module Owner:** Malaika  
**Module:** Detection Engine and Detection Rules  
**Project:** Network Intrusion Detection System

---

## 1. Introduction

The Detection Module analyzes captured network packets and identifies potentially suspicious network activities using predefined rule-based detection techniques.

It receives packet information from the Packet Capture Module and generates alerts when suspicious behavior is detected.

## 2. Detection Rules

The module implements six detection rules:

### Rule 1: Port Scan Detection
Detects a source IP address accessing multiple different destination ports within a specified time window.

### Rule 2: SYN Flood Detection
Detects an unusually high number of TCP SYN packets from the same source IP address.

Only packets with the exact SYN flag are counted.

### Rule 3: ICMP Flood Detection
Detects an unusually high number of ICMP Echo Request packets (ICMP Type 8).

### Rule 4: Ping Sweep Detection
Detects a source IP address sending ping requests to multiple different destination IP addresses.

### Rule 5: High Traffic Rate Detection
Detects unusually high packet rates from an individual source IP address.

### Rule 6: Sensitive Port Access Detection
Detects incoming connection attempts targeting predefined sensitive network ports.

---

## 3. Detection Configuration

Detection thresholds are maintained in `config.py`.

| Detection Rule | Threshold | Time Window |
|---|---:|---:|
| Port Scan | More than 10 ports | 10 seconds |
| SYN Flood | More than 100 packets | 5 seconds |
| ICMP Flood | More than 50 packets | 5 seconds |
| Ping Sweep | More than 10 hosts | 10 seconds |
| High Traffic | More than 2500 packets | 5 seconds |
| Sensitive Port Access | Configured port list | Immediate |

### Sensitive Ports

21, 22, 23, 25, 53, 80, 135, 139, 443, 445, 3306, 3389, 5432 and 8080.

### Alert Cooldown

The configured alert cooldown is 30 seconds.

Repeated alerts from the same source IP for the same rule are suppressed during this period.

---

## 4. Packet Input Format

The Detection Engine accepts packet information as a Python dictionary.

Example:

```python
packet = {
    "timestamp": "2026-12-18T13:00:00",
    "src_ip": "192.168.1.10",
    "dst_ip": "192.168.1.20",
    "protocol": "TCP",
    "src_port": 50000,
    "dst_port": 22,
    "tcp_flags": "S",
    "icmp_type": None,
    "size": 100,
    "direction": "incoming"
}
```

The packet information includes source and destination IP addresses, protocol, ports, timestamp, TCP flags, ICMP type, packet size and direction.

---

## 5. Alert Output Format

When suspicious activity is detected, the engine generates an alert dictionary.

Example:

```python
{
    "rule_id": "SENSITIVE_PORT",
    "alert_type": "Sensitive port access",
    "severity": "Low",
    "src_ip": "192.168.1.10",
    "dst_ip": "192.168.1.20",
    "description": "Incoming connection attempt to sensitive port 22",
    "timestamp": "2026-12-18T13:00:00"
}
```

The alert identifies the detection rule, severity, source, destination, description and timestamp.

---

## 6. Main Project Files

| File | Responsibility |
|---|---|
| config.py | Detection thresholds and settings |
| detection/detection_rules.py | Six detection rules |
| detection/detection_engine.py | Executes rules and manages alert cooldown |
| tests/test_detection_rules.py | Detection rule tests |
| tests/test_detection.py | Detection engine tests |

---

## 7. Detection Engine Integration

The Detection Engine is initialized using:

```python
from detection.detection_engine import DetectionEngine

detection_engine = DetectionEngine()
```

The backend processes captured packets using:

```python
alerts = detection_engine.process(packet)
```

The engine returns a list of generated alerts.

The backend is responsible for receiving and storing generated alerts in the database and making them available to the dashboard.

---

## 8. Testing

The Detection Module has dedicated unit tests.

### Detection Rule Tests

The tests cover:

- Port scan detection
- SYN flood detection
- SYN-ACK exclusion
- ICMP flood detection
- ICMP Echo Reply exclusion
- Ping sweep detection
- Repeated ping to one host
- High traffic detection
- Sensitive port detection
- Outgoing sensitive-port exclusion

### Detection Engine Tests

The tests cover:

- Alert generation
- Duplicate alert suppression
- Cooldown expiry
- Separate source IP alert handling
- Invalid packet error handling

**Actual Test Results:**Detection Rule Tests: 10 passed
Detection Engine Tests: 5 passed

---

## 9. Limitations

- Detection is based on predefined rules and thresholds.
- Thresholds may require adjustment according to normal network traffic.
- High traffic does not necessarily indicate malicious activity.
- The module does not use machine learning to classify attacks.

---

## 10. Conclusion

The Detection Module provides six rule-based detection capabilities for identifying suspicious network activities.

It is designed to work with the packet capture module and backend of the Network IDS project.
