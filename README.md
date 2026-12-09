# Network Intrusion Detection System (Project No. 18)

Computer Networks PBL. Python + Scapy capture, rule-based detection, Flask + SQLite backend, HTML/CSS/JS dashboard.
Monitor only devices and networks owned by the group or in an authorized lab.

## Team and modules
| Member | Reg. no. | Module | Branch |
|---|---|---|---|
| Noor Fatima (lead) | f25607145 | Packet capture and monitoring | `network-monitoring` |
| Malaika Sajjad | f25607106 | Detection engine and rules | `intrusion-detection` |
| Muhammad Abdullah Khan | f25607141 | Backend and database | `backend-database` |
| Warisha Sajjad | f25607140 | Frontend dashboard | `frontend-dashboard` |

## Setup
```
python -m venv venv
venv\Scripts\activate        # Windows   (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
```
Windows: install [Npcap](https://npcap.com) (tick "WinPcap API-compatible mode"). Run the terminal as Administrator (Linux/macOS: use sudo) to capture packets.

## Quick check of capture
```
python -m pytest tests/        # or: python tests/test_capture.py
python scripts/capture_demo.py # as administrator, prints live packets for 15 s
```

## Git rules
- Work only in your own branch. No direct pushes to `main`.
- Merge through a pull request reviewed by your reviewer (see the plan, Section 13).
- Design files live in `docs/design/`, handoff documents in `docs/handoff/` (use `TEMPLATE.md`), questions in `docs/questions.md`.
- `database/ids.db` and `logs/` are never committed.
