# Questions and Sign-offs

Write questions here instead of asking in chat. The author answers by **updating the handoff document**, then marks the question done.

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Noor | `docs/design/packet_spec.md` | The timestamp is specified as local capture-machine time in ISO 8601 format without a timezone offset. Should the backend store it exactly as received, or should timezone information be included? | Pending |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` | If the packet callback raises an exception while processing a packet, is capture expected to continue processing subsequent packets, or should the capture process stop? | Pending |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` | Section 10 states that live comparison against Wireshark has not been recorded. Has this validation been completed, and can its results be added to the handoff document? | Pending |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` | Please confirm whether this handoff is ready for backend and detection integration. If it is not ready, what remaining items must be completed before sign-off? | Pending |

## Sign-offs

| Document | Reader | Result ("ready" or what is missing) | Date |
|---|---|---|---|


## 2. Detection Integration â€” Malaika

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Malaika | Detection handoff | What function or class will the backend use to submit packet records to the detection engine? | Pending |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | What is the exact structure of an alert produced by the detection engine? Please identify mandatory and optional fields. | Pending |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | Which alert fields will be provided, including detection type, description, source IP, destination IP, timestamp, and severity? Which fields can be null? | Pending |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | How will alerts be delivered to the backend: callback, queue, return value, or another interface? | Pending |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | Can one packet generate multiple alerts, and how should repeated detections or duplicate alerts be handled? | Pending |
| 2026-12-10 | Abdullah | Malaika | Detection handoff | What exceptions or errors can the detection engine raise, and how should the backend handle them? | Pending |

## 3. Frontend Integration â€” Warisha

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | What fields should the dashboard display in the packet table? | Pending |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | What information should each alert display? | Pending |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | What fields and information are required in the searchable event log? | Pending |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | How frequently should the frontend request updated dashboard data? | Pending |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | Which filters, search options, and pagination controls are required for packets, alerts, and events? | Pending |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | How should the dashboard display stopped monitoring, empty data, loading states, and backend errors? | Pending |
| 2026-12-10 | Abdullah | Warisha | Frontend handoff | Are the API endpoints listed in the project proposal sufficient, or does the frontend require additional endpoints? | Pending |

## 4. Shared Backend and Database Decisions â€” Whole Team

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Whole team | Database design | What packet retention limit should be used? Should older records be removed by maximum row count, age, or another policy? | Pending |
| 2026-12-10 | Abdullah | Whole team | Database design | Which system activities should be stored as events, such as monitoring start/stop, capture errors, and backend errors? | Pending |
| 2026-12-10 | Abdullah | Whole team | Backend design | Should traffic statistics reset when monitoring restarts, or remain cumulative while the application is running? | Pending |
| 2026-12-10 | Abdullah | Whole team | Backend design | When monitoring stops, should the backend finish writing queued packets to the database before shutting down the capture pipeline? | Pending |
| 2026-12-10 | Abdullah | Whole team | Backend design | What is the agreed procedure for initializing the database and starting the complete application? | Pending |
| 2026-12-10 | Abdullah | Whole team | Project plan | What tests and conditions must each module satisfy before it is considered ready for integration? | Pending |
