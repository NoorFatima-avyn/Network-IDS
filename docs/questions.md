# Questions and Sign-offs

Write questions here instead of asking in chat. The author answers by **updating the handoff document**, then marks the question done.

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Noor | `docs/design/packet_spec.md` |  Answered | store as received, see capture_handoff.md section 12 |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` |  Answered | capture continues, see capture_handoff.md section 12 |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` |   Answered | TCP/UDP done, ICMP and count pending |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` | Answered | Ready for integration now, final sign-off after ICMP and count checks |

## Sign-offs

| Document | Reader | Result ("ready" or what is missing) | Date |
|---|---|---|---|


## 2. Detection Integration - Malaika

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Malaika | Detection handoff | What function or class will the backend use to submit packet records to the detection engine? | Answered |Proposed (Noor, Malaika to confirm): class DetectionEngine in detection/detection_engine.py, method process(record) returns a list of alerts. See docs/design/integration_answers.md |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | What is the exact structure of an alert produced by the detection engine? Please identify mandatory and optional fields. |  Answered | Proposed (Noor, Malaika to confirm): dict with timestamp, rule_id, alert_type, severity, src_ip, description (mandatory) and dst_ip (optional). No packet_id and no alert id (the database adds it) |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | Which alert fields will be provided, including detection type, description, source IP, destination IP, timestamp, and severity? Which fields can be null? |  Answered | Proposed (Noor, Malaika to confirm): all fields are provided. Only dst_ip may be null (many targets, for example a ping sweep). Severity is Low, Medium or High |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | How will alerts be delivered to the backend: callback, queue, return value, or another interface? |  Answered |Proposed (Noor, Malaika to confirm): return value of process(), a list of alert dicts, empty when nothing triggered |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | Can one packet generate multiple alerts, and how should repeated detections or duplicate alerts be handled? |  Answered | Proposed (Noor, Malaika to confirm): yes, one packet can trigger several rules. Repeats are limited by a cooldown per rule_id and src_ip (start value 30 seconds, kept in config.py) |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | What exceptions or errors can the detection engine raise, and how should the backend handle them? |  Answered | Proposed (Noor, Malaika to confirm): the engine catches rule errors, logs them and keeps error_count and last_error. The backend catches anything else, stores a detection error event and continues |

## 3. Frontend Integration - Warisha

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | What fields should the dashboard display in the packet table? | Answered | Proposed (Noor, Warisha to confirm): timestamp, source IP:port, destination IP:port, protocol, size, direction. Latest 100 rows, newest first |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | What information should each alert display? | Answered |  Proposed (Noor, Warisha to confirm): timestamp, severity badge (Low yellow, Medium orange, High red), alert type, source IP, destination IP (- if null), description |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | What fields and information are required in the searchable event log? | Answered | Proposed (Noor, Warisha to confirm): one table of alerts and system events with timestamp, kind, type, severity, source IP and message. Search by IP, type and message text |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | How frequently should the frontend request updated dashboard data? |  Answered | Proposed (Noor, Warisha to confirm): every 2 seconds for status, stats, packets and alerts. The event log loads when opened and when a search changes |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | Which filters, search options, and pagination controls are required for packets, alerts, and events? |  Answered | Proposed (Noor, Warisha to confirm): packets filter by protocol and direction. Alerts filter by severity, latest 50. Events: text search, severity and date filters, 25 rows per page |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | How should the dashboard display stopped monitoring, empty data, loading states, and backend errors? |  Answered | Proposed (Noor, Warisha to confirm): Running or Stopped badge, messages for stopped and empty tables, spinner on first load only, red banner when the backend is unreachable |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | Are the API endpoints listed in the project proposal sufficient, or does the frontend require additional endpoints? |  Answered | Proposed (Noor, Warisha to confirm): almost. Add offset on /api/alerts and /api/events, add GET /api/stats/history, and add capture_errors and detection_errors to /api/status |

## 4. Shared Backend and Database Decisions - Whole Team

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Whole team | Database design | What packet retention limit should be used? Should older records be removed by maximum row count, age, or another policy? |  Answered | Proposed (Noor, team to confirm): keep the latest 50,000 packet rows by row count. Alerts and events are never deleted automatically. Per-minute summary table for history charts |
| 2026-12-10 | Abdullah | Whole team | Database design | Which system activities should be stored as events, such as monitoring start/stop, capture errors, and backend errors? |  Answered | Proposed (Noor, team to confirm): monitoring started and stopped, capture errors, detection errors and backend errors |
| 2026-12-10 | Abdullah | Whole team | Backend design | Should traffic statistics reset when monitoring restarts, or remain cumulative while the application is running? | Answered | Proposed (Noor, team to confirm): live counters reset each time monitoring starts. History stays in the database |
| 2026-12-10 | Abdullah | Whole team | Backend design | When monitoring stops, should the backend finish writing queued packets to the database before shutting down the capture pipeline? | Answered | Proposed (Noor, team to confirm): yes. Stop capture, write the queued records, store the stopped event, then report stopped |
| 2026-12-10 | Abdullah | Whole team | Backend design | What is the agreed procedure for initializing the database and starting the complete application? | Answered | Proposed (Noor, team to confirm): run database/init_db.py once, then run app.py as administrator, then open http://127.0.0.1:5000 |
| 2026-12-10 | Abdullah | Whole team | Project plan | What tests and conditions must each module satisfy before it is considered ready for integration? | Answered | Proposed (Noor, team to confirm): tests pass, handoff document delivered, reader signs off, pull request merged, module check passes. See docs/design/team_decisions.md |
