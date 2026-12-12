# Network Intrusion Detection System
## Backend Module Handoff

**Module Owner:** Abdullah Khan  
**Module:** Backend and Database  
**Version:** 1.0  
**Status:** Implemented; detection and frontend integration pending.

---

## 1. Overview

The backend connects the packet capture module, detection engine, database, and frontend dashboard.

It is responsible for:

- Managing monitoring start and stop operations.
- Receiving captured packet records.
- Passing packets through a processing queue.
- Coordinating detection processing.
- Storing packets and alerts in SQLite.
- Maintaining traffic statistics.
- Exposing Flask API endpoints.
- Tracking errors, dropped packets, and recovery status.

---

## 2. Module Structure

| File | Responsibility |
|---|---|
| `app.py` | Flask application entry point |
| `config.py` | Central backend configuration |
| `backend/monitoring.py` | Monitoring lifecycle and capture coordination |
| `backend/worker.py` | Background queue processing and database storage |
| `backend/routes.py` | Flask API endpoints |
| `database/database.py` | Database connections and CRUD operations |
| `database/init_db.py` | Database initialization entry point |

---

## 3. Processing Architecture

The implemented backend follows this workflow:

1. The monitoring manager starts the capture module.
2. Noor's capture callback supplies packet records.
3. The monitoring manager updates traffic statistics.
4. Packet records are placed into a thread-safe queue.
5. The backend worker consumes queued records.
6. The worker validates packet data.
7. The worker passes packets to the detection engine.
8. Generated alerts are collected alongside packet records.
9. Packet and alert batches are saved to SQLite.
10. The Flask API provides data to the dashboard.

The capture callback does not perform database operations or detection processing.

---

## 4. Monitoring Manager

File: `backend/monitoring.py`

The `MonitoringManager` coordinates the monitoring lifecycle.

Responsibilities:

- Initialize the packet queue.
- Initialize `PacketCapture` and `TrafficMonitor`.
- Start the backend worker.
- Start and stop packet capture.
- Receive packet callbacks.
- Track dropped packets and capture errors.
- Provide monitoring status and traffic statistics.
- Record monitoring events.

### Starting Monitoring

The manager starts the worker and capture module and updates the monitoring state.

Repeated start requests are handled without creating duplicate workers.

### Stopping Monitoring

The intended shutdown sequence is:

1. Stop packet capture.
2. Allow the worker to process queued packets.
3. Flush pending packet and alert batches.
4. Record the stopped event.
5. Update the monitoring state.

If shutdown cannot finish, the manager reports an incomplete stop rather than falsely reporting success.

---

## 5. Backend Worker

File: `backend/worker.py`

The `BackendWorker` processes packets in a background thread.

Responsibilities:

- Consume queued packet records.
- Validate incoming packet fields.
- Maintain packet and alert batches.
- Call the detection engine.
- Save batches to SQLite.
- Maintain minute-based traffic history.
- Perform packet cleanup.
- Track processing and database errors.
- Retry failed database operations.

### Configuration

The backend configuration is maintained in `config.py`.

| Setting | Current Value | Purpose |
|---|---:|---|
| Host | `127.0.0.1` | Local Flask host |
| Port | `5000` | Flask port |
| Database path | `database/ids.db` | SQLite database |
| Packet retention | `50000` | Maximum retained packets |
| Queue capacity | `10000` | Maximum queued packets |
| Batch size | `100` | Batch processing threshold |
| Flush interval | `1` second | Timed batch flush |
| Shutdown timeout | `10` seconds | Worker shutdown wait |
| Recovery retry interval | `5` seconds | Retry interval |
| Cleanup interval | `60` seconds | Packet cleanup interval |

---

## 6. Database Integration

File: `database/database.py`

The backend stores four categories of information:

- Captured packets
- Detection alerts
- System events
- Per-minute traffic history

Packet and alert batches are written using `insert_monitoring_batch()`.

This function uses a single transaction so both batches are committed together or rolled back together.

Packet retention is limited to the newest 50,000 records.

Alerts, events, and traffic history are retained by the current packet cleanup operation.

---

## 7. Flask API

File: `backend/routes.py`

The backend exposes the following endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/status` | Retrieve monitoring and backend status |
| POST | `/api/monitor/start` | Start monitoring |
| POST | `/api/monitor/stop` | Stop monitoring |
| GET | `/api/stats` | Retrieve current traffic statistics |
| GET | `/api/packets` | Retrieve stored packets |
| GET | `/api/alerts` | Retrieve stored alerts |
| GET | `/api/events` | Retrieve system events |
| GET | `/api/stats/history?minutes=60` | Retrieve historical traffic statistics |

The API provides the interface between the backend and the frontend dashboard.

The dashboard is expected to refresh its data approximately every two seconds, according to the shared architecture.

---

## 8. Error Handling and Recovery

The backend tracks:

- Capture errors
- Detection errors
- Backend errors
- Dropped packets
- Recovery attempts
- Pending recovery status

Database failures are handled through transaction rollback and worker recovery logic.

Packet processing errors are tracked without intentionally terminating the entire monitoring workflow.

Incomplete shutdowns are reported to the application rather than silently treated as successful.

---

## 9. Running the Backend

From the project root:

```powershell
python app.py
```

The application initializes the database automatically.

Default address:

`http://127.0.0.1:5000`

The backend can be checked through the root endpoint:

`http://127.0.0.1:5000/`

The root endpoint returns basic application status information.

---

## 10. Testing

The backend has been tested using Python's built-in `unittest` framework.

Run:

```powershell
python -m unittest discover -s tests -v
```

The latest reported test result is:

**38 tests passed.**

Coverage includes:

- Database operations
- API integration
- Monitoring manager
- Worker processing
- Queue overflow handling
- Worker recovery
- Shutdown integration

These results cover the current backend implementation and its tests. They do not establish that the detection engine and frontend have completed integration.

---

## 11. Integration Requirements

### Noor Fatima — Capture Module

The backend consumes packet records through the capture callback.

Expected packet fields:

- `timestamp`
- `src_ip`
- `dst_ip`
- `protocol`
- `src_port`
- `dst_port`
- `size`
- `tcp_flags`
- `direction`

The capture module must not perform database operations inside its callback.

### Malaika Sajjad — Detection Engine

The backend worker is designed to call:

`DetectionEngine.process(record)`

Expected output:

A list of alert dictionaries containing:

- `timestamp`
- `rule_id`
- `alert_type`
- `severity`
- `src_ip`
- `dst_ip`
- `description`

The detection engine's final implementation and integration must be verified against the agreed detection handoff.

### Warisha Sajjad — Frontend Dashboard

The frontend communicates with the backend using the documented Flask API endpoints.

The dashboard should consume API responses rather than access the SQLite database directly.

The final frontend integration must be tested against the actual API response structures.

---

## 12. Current Status and Remaining Work

| Component | Status |
|---|---|
| Database foundation | Implemented |
| Database tests | Passing |
| Flask application | Implemented |
| API routes | Implemented |
| Background worker | Implemented |
| Monitoring manager | Implemented |
| Queue handling | Implemented |
| Database recovery handling | Implemented |
| Backend integration tests | Passing |
| Capture module integration | Available for integration testing |
| Detection engine integration | Pending final module delivery |
| Frontend integration | Pending final module delivery |
| Full-system testing | Pending |

---

## 13. Handoff Notes

The backend module is ready for integration testing with the remaining team modules.

Before declaring the complete Network IDS project finished, the team should:

1. Integrate Malaika's detection engine.
2. Verify alert generation and database storage.
3. Integrate Warisha's dashboard.
4. Verify all dashboard API interactions.
5. Perform authorized end-to-end monitoring tests.
6. Update documentation with final integration results.

**Backend owner:** Abdullah Khan  
**Primary implementation directory:** `backend/` and `database/`