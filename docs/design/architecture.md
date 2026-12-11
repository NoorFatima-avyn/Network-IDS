# System Architecture (v1, owner: Noor)

GitHub shows the diagrams below automatically. For the report, take a screenshot of each one.

## 1. Components and data flow
```mermaid
flowchart LR
    NIC["Network interface<br/>(Wi-Fi / Ethernet)"] --> CAP["Packet capture<br/>capture/packet_capture.py<br/>(Noor)"]
    CAP -->|callback: packet record| MON["Traffic statistics<br/>capture/traffic_monitor.py<br/>(Noor)"]
    CAP -->|callback: packet record| Q[["Queue"]]
    Q --> W["Worker thread<br/>(Abdullah)"]
    W -->|packet record| DET["Detection engine<br/>detection/<br/>(Malaika)"]
    DET -->|list of alerts| W
    W -->|batched writes| DB[("SQLite<br/>database/ids.db")]
    API["Flask API<br/>backend/routes.py<br/>(Abdullah)"] -->|reads packets, alerts, events| DB
    API -->|snapshot| MON
    DASH["Web dashboard<br/>frontend/<br/>(Warisha)"] -->|polls every 2 s| API
```

## 2. What happens when monitoring runs
```mermaid
sequenceDiagram
    participant D as Dashboard
    participant A as Flask API
    participant C as Capture
    participant Q as Queue and worker
    participant E as Detection engine
    participant B as SQLite
    D->>A: POST /api/monitor/start
    A->>C: start(callback)
    loop every captured packet
        C->>Q: callback puts packet record in queue
        Q->>E: process(record)
        E-->>Q: list of alerts (often empty)
        Q->>B: batched insert of packets and alerts
    end
    D->>A: GET /api/stats, /api/packets, /api/alerts (every 2 s)
    A->>B: read latest rows
    A-->>D: JSON
    D->>A: POST /api/monitor/stop
    A->>C: stop()
    A->>Q: write remaining queued records
    Q->>B: final batch and "stopped" event
```

## 3. Who owns what
| Part | Owner | Input | Output | Described in |
|---|---|---|---|---|
| Packet capture and statistics | Noor | Raw packets from the interface | Packet records, statistics snapshot | docs/handoff/capture_handoff.md, docs/design/packet_spec.md |
| Detection engine | Malaika | Packet records | List of alerts | docs/design/integration_answers.md (alert format) |
| Backend and database | Abdullah | Packet records, alerts | JSON API, stored rows | docs/design/team_decisions.md |
| Dashboard | Warisha | JSON from the API | Pages and charts | docs/design/integration_answers.md |

## 4. Rules for the whole system
- The capture callback only counts the packet and puts it in the queue. It never writes to the database or runs detection.
- Detection runs in one thread (the worker), so the engine needs no locks.
- Errors in the callback, the engine or the backend are logged and counted, and the system keeps running.
- Packet rows are trimmed to the latest 50,000. Alerts and events are kept.
- The dashboard only talks to the Flask API, never to the database or the capture module directly.
- Monitor only devices and networks owned by the group or in an authorized lab.
