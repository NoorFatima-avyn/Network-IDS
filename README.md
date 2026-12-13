# Network Intrusion Detection System (Project No. 18)

Computer Networks PBL project built with Python, Scapy, Flask, SQLite, and an HTML/CSS/JavaScript dashboard.

The system captures network traffic, processes packets through a detection engine, stores monitoring data, and provides API endpoints for the dashboard.

**Authorization:** Monitor only devices and networks owned by the group or used in an authorized lab.

## Team and Modules

| Member | Module | Branch |
|---|---|---|
| Noor Fatima (Lead) | Packet capture and monitoring | `network-monitoring` |
| Malaika Sajjad | Detection engine and rules | `intrusion-detection` |
| Muhammad Abdullah Khan | Backend and database | `backend-database` |
| Warisha Sajjad | Frontend dashboard | `frontend-dashboard` |

## Technology Stack

- Python 3
- Scapy
- Flask
- SQLite
- HTML, CSS, JavaScript
- Chart.js (dashboard)

## Setup

Create and activate a virtual environment:

```powershell
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

On Windows, install Npcap and enable **WinPcap API-compatible mode** if packet capture requires it.

Packet capture may require administrator privileges. Run monitoring only on authorized networks.

## Running the Backend

From the project root directory, run:

```powershell
python app.py
```

The backend initializes the SQLite database automatically and starts the Flask application.

Default local address:

```text
http://127.0.0.1:5000
```

The database is stored at:

```text
database/ids.db
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/status` | Monitoring and backend status |
| POST | `/api/monitor/start` | Start monitoring |
| POST | `/api/monitor/stop` | Stop monitoring |
| GET | `/api/stats` | Current traffic statistics |
| GET | `/api/packets` | Retrieve captured packets |
| GET | `/api/alerts` | Retrieve detection alerts |
| GET | `/api/events` | Retrieve system events |
| GET | `/api/stats/history?minutes=60` | Retrieve traffic history |

The dashboard is expected to communicate with the backend through these API endpoints.

## Running Tests

Run the complete test suite from the project root:

```powershell
python -m unittest discover -s tests -v
```

The tests cover database operations, API routes, worker processing, monitoring, queue handling, and recovery/shutdown behavior.

## Project Structure

```text
Network-IDS/
│
├── app.py
├── config.py
├── requirements.txt
│
├── backend/
│   ├── monitoring.py
│   ├── routes.py
│   └── worker.py
│
├── capture/
│   ├── packet_capture.py
│   └── traffic_monitor.py
│
├── detection/
│
├── database/
│   ├── database.py
│   └── init_db.py
│
├── frontend/
│
├── docs/
│   ├── design/
│   ├── handoff/
│   └── questions.md
│
├── scripts/
└── tests/
```

Some modules are developed independently by their assigned team members and will be integrated through their handoff specifications.

## Git Workflow

- Work only on your assigned branch.
- Do not push directly to `main`.
- Merge changes through a pull request.
- Follow the module ownership and integration agreements.
- Keep design documents in `docs/design/`.
- Keep module handoff documents in `docs/handoff/`.

## Generated and Local Files

The following files and directories should not be committed:

- `database/ids.db`
- `logs/`
- Python cache files such as `__pycache__/`
- Virtual environments such as `venv/`