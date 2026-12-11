# Proposed Answers to the Backend's Integration Questions (2026-12-10)
Written by Noor (group leader) so work can continue. **Malaika** (detection) and **Warisha** (frontend): these are proposals, because the modules are yours. Reply "agreed" or your change in docs/questions.md. Once you agree, copy the final version into your own handoff document.

## How the pieces connect (context for all answers)
Capture callback -> `queue.Queue` -> one backend worker thread. The worker takes each packet record, passes it to the detection engine, collects alerts, and writes packets and alerts to the database in batches. The callback only puts the record in the queue (fast), and the detection engine runs in a single thread, so it needs no locks.

## 2. Detection integration (for Malaika)
| Question | Proposed answer |
|---|---|
| What function or class will the backend use to submit packet records? | A class `DetectionEngine` in `detection/detection_engine.py` with a method `process(record) -> list` . `record` is the packet record from `docs/design/packet_spec.md`. The backend creates one engine object and calls `process()` for every packet. |
| Exact structure of an alert? Mandatory and optional fields? | A Python dict: `timestamp`, `rule_id`, `alert_type`, `severity`, `src_ip`, `dst_ip`, `description`. **Mandatory:** timestamp, rule_id, alert_type, severity, src_ip, description. **Optional:** dst_ip. There is no `packet_id` (alerts come from patterns over many packets) and no alert `id` (the database creates it). |
| Which fields are provided, which can be null? | `timestamp` = timestamp of the packet that triggered the alert. `rule_id` = fixed code such as PORT_SCAN. `alert_type` = readable name such as "Port scan". `severity` = "Low", "Medium" or "High". `src_ip` = the suspicious source, never null. `dst_ip` = the target, **null** when many targets are involved (for example a ping sweep). `description` = one sentence with the numbers, for example "22 distinct ports probed in 10 seconds". |
| How are alerts delivered: callback, queue, return value? | **Return value.** `process()` returns a list of alert dicts, empty when nothing triggered. This is the simplest to test and needs no threads inside the engine. |
| Can one packet produce several alerts? How are repeats handled? | Yes, one packet can trigger more than one rule, which is why the result is a list. To avoid floods, the engine uses a **cooldown per (rule_id, src_ip)**: after an alert, the same rule for the same source stays quiet for a set time (starting value 30 seconds, kept in `config.py` under `DETECTION`). The backend stores every alert it receives and does no extra filtering. |
| What exceptions can the engine raise, and how should the backend handle them? | The engine should catch errors inside each rule, log them, and carry on, so a normal record never raises. It keeps `error_count` and `last_error` (same as the capture module). If something still escapes, the backend catches it in the worker loop, stores a "detection error" event, and continues with the next packet. |

## 3. Frontend integration (for Warisha)
| Question | Proposed answer |
|---|---|
| Fields in the packet table | timestamp, source (IP:port), destination (IP:port), protocol, size, direction. Show "-" for ports on ICMP. TCP flags are optional, for example in a tooltip. Show the latest 100 packets, newest first. |
| Information per alert | timestamp, severity badge (Low yellow, Medium orange, High red), alert type, source IP, destination IP ("-" if null), description. |
| Searchable event log | One table of alerts and system events. Columns: timestamp, kind (alert or system), type (alert type or event type), severity (alerts only), source IP, message. Search matches IP, type and message text. Filters: severity and date range. |
| How often to request data | Poll every **2 seconds** for status, stats, packets and alerts. The event log is loaded when its tab opens and when a search or filter changes. Keep the interval as one constant in one JavaScript file. |
| Filters, search, pagination | Packets: filter by protocol and direction, no pagination (live view of the latest 100). Alerts: filter by severity, latest 50 with a "load more" button. Event log: text search, severity and date filters, **25 rows per page** using `limit` and `offset`. |
| Stopped monitoring, empty data, loading, errors | Status badge "Running" or "Stopped" with a Start/Stop button. Stopped: show "Monitoring is stopped". Empty: "No packets yet", "No alerts yet". Loading: a spinner on the first load only. Backend unreachable: a red banner "Cannot reach the backend", keep the last data greyed out, keep retrying on each poll. If `/api/status` reports capture errors, show a warning badge. |
| Are the endpoints in the plan enough? | Almost. Add two things: an `offset` parameter on `/api/alerts` and `/api/events` for paging, and **`GET /api/stats/history?minutes=60`** (the per-minute summary rows from the team decisions) for the history chart. `/api/status` should also return `capture_errors` and `detection_errors`. |
