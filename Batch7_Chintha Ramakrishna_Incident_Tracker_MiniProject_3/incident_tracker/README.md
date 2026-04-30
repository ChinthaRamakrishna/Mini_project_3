# IT Incident Auto-Triage & Tracker

A command-line Python tool that automatically classifies IT incidents by type and severity, creates tickets across three enterprise platforms (ServiceNow, Jira, Azure Boards), and generates a styled HTML summary report — all in a single command.

---

## Project Structure

```
incident_tracker/
├── main.py                  # CLI entry point
├── config.py                # API credentials + MOCK_API flag
├── models/
│   ├── incident.py          # Base class + NetworkIncident, AppIncident, SecurityIncident
│   └── report.py            # ReportGenerator (HTML + JSON output)
├── services/
│   ├── servicenow.py        # ServiceNow REST integration
│   ├── jira.py              # Jira REST integration
│   └── azure_boards.py      # Azure Boards JSON Patch integration
├── utils/
│   ├── classifier.py        # Regex-based type & severity detection
│   ├── decorators.py        # @log_call and @retry decorators
│   └── helpers.py           # map / filter / reduce helpers
├── data/
│   └── incidents.json       # 12 sample incident records
└── output/
    ├── report.html           # Auto-generated on run
    └── summary.json          # Machine-readable summary
```

---

## Setup

### Requirements

- Python 3.9+
- `requests` library (optional — only needed for live API calls)

```bash
pip install requests
```

### Configuration

Open `config.py` and set:

| Variable | Description |
|---|---|
| `MOCK_API` | `True` = mock mode (no real API calls). Set `False` for live. |
| `SNOW_INSTANCE` | Your ServiceNow instance name (e.g. `dev12345`) |
| `JIRA_DOMAIN` | e.g. `yourorg.atlassian.net` |
| `JIRA_EMAIL` | Your Atlassian email |
| `JIRA_API_TOKEN` | Jira API token |
| `JIRA_PROJECT` | Jira project key (e.g. `OPS`) |
| `AZURE_ORG` | Azure DevOps organisation name |
| `AZURE_PROJECT` | Azure DevOps project name |
| `AZURE_PAT` | Personal Access Token |

Alternatively, all credentials can be passed via environment variables with the same names.

---

## Running the Tool

```bash
# From the incident_tracker/ directory:

# Process all 12 incidents (mock mode)
python main.py

# Only push critical incidents to ticketing platforms
python main.py --severity critical

# Only push high-severity incidents
python main.py --severity high

# Help
python main.py --help
```

### What happens on a run

1. **Load** — Reads and validates `data/incidents.json`
2. **Classify** — Each incident is auto-classified by type (`NetworkIncident`, `AppIncident`, `SecurityIncident`) and severity (`critical`, `high`, `medium`, `low`) using regex patterns
3. **Iterate** — Critical incidents are logged via `IncidentIterator`
4. **Push** — Tickets are created in batches of 4 on ServiceNow, Jira, and Azure Boards
5. **Side effects** — SecurityIncidents trigger `notify_soc()`; critical/high NetworkIncidents trigger `escalate()`
6. **Report** — `output/report.html` and `output/summary.json` are written

---

## Output

After a successful run:

- **`output/report.html`** — Styled HTML table with all incidents, severity colour-coding, and ticket IDs
- **`output/summary.json`** — Machine-readable JSON with counts by severity and type

---

## Python Concepts Demonstrated

| Concept | Where |
|---|---|
| OOP — inheritance, `super()`, `__repr__` | `models/incident.py` |
| Abstract method with `NotImplementedError` | `Incident.classify()` |
| Class method factory (`from_dict`) | `Incident.from_dict()` |
| Static method | `Incident.validate_schema()` |
| Iterator protocol (`__iter__`, `__next__`) | `IncidentIterator` |
| Generator (batch processing) | `Incident.batch_generator()` |
| Decorators with `functools.wraps` | `utils/decorators.py` |
| `map`, `filter`, `reduce` | `utils/helpers.py` |
| Pre-compiled regex with `re.IGNORECASE` | `utils/classifier.py` |
| File I/O with context managers | `models/report.py` |
| `argparse` CLI | `main.py` |
| REST API integration (mock + real) | `services/` |
| JSON Patch format | `services/azure_boards.py` |
| Base64 auth encoding | `services/jira.py`, `services/azure_boards.py` |

---

## Stretch Goals Implemented

- ✅ `--severity` CLI flag to filter which incidents get pushed
- ✅ Generator expression in `batch_generator` (commented in code)
- ✅ `Incident.validate_schema()` static method validates JSON before loading
- ⬜ Live API credentials (connect and demo real ticket creation)
