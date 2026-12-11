# Shared Backend and Database Decisions (proposed by Noor, 2026-12-10)
These answer Section 4 of docs/questions.md. They are proposals from the group leader. Abdullah, Malaika and Warisha: reply "agreed" or your change in docs/questions.md. Once all agree, the status becomes Decided.

| # | Question | Proposed decision |
|---|---|---|
| 1 | Packet retention limit | Keep only the latest **50,000 packet rows** (about one minute of very heavy traffic, much longer on normal traffic). Trim in batches (for example once a minute), not on every insert. **Alerts and events are never deleted automatically.** The live table only needs the latest 100 rows. For history charts, store one summary row per minute (total packets, TCP/UDP/ICMP counts, incoming/outgoing counts) in a separate table, so charts do not depend on raw packets. |
| 2 | Which activities are stored as events | Monitoring started, monitoring stopped, capture errors (when `capture.error_count` increases), backend errors, and detection errors. Alerts have their own table. Each event: timestamp, event_type, message. |
| 3 | Statistics reset on restart? | The live counters (`TrafficMonitor`) **reset each time monitoring is started**, so the dashboard shows the current session. The database keeps the history (per-minute summary rows), so nothing is lost. |
| 4 | When monitoring stops | Order: (1) `capture.stop()` so no new packets arrive, (2) write everything still in the queue to the database, (3) store the "stopped" event, (4) then report status "stopped". |
| 5 | Starting the application | One-time: `python database/init_db.py` (creates the tables if missing; the backend should also create them on startup if the file is missing). Then run `python app.py` in a terminal **as administrator** (needed for capture) and open the dashboard at `http://127.0.0.1:5000`. Abdullah finalizes this in the README. |
| 6 | When is a module ready for integration | All five: (a) its unit tests pass, (b) its handoff document is delivered, with real sample input and output, (c) the reader named in the plan wrote "ready" in docs/questions.md, (d) its pull request is reviewed and merged, (e) the module check below passes. |

**Module checks for (e)**
- Capture: tests pass; ping and browsing checked against Wireshark (counts and fields).
- Detection: each rule fires on controlled test traffic and stays quiet during normal browsing.
- Backend: every endpoint returns the documented JSON when called with curl or Postman, and records appear in the database.
- Frontend: every widget shows correct data from sample JSON, including the empty, loading, stopped and error states.
