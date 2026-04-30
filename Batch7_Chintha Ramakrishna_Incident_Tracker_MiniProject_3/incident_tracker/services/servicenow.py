# services/servicenow.py — ServiceNow REST API integration
"""
Creates and updates incidents in ServiceNow.
Set MOCK_API = True in config.py to run without live credentials.
All public methods are decorated with @log_call and @retry(times=3).
"""

import base64
import json
import logging

try:
    import requests
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

import config
from utils.decorators import log_call, retry

logger = logging.getLogger(__name__)

# urgency mapping: 1=High, 2=Medium, 3=Low
_URGENCY_MAP = {"critical": 1, "high": 1, "medium": 2, "low": 3}

_CATEGORY_MAP = {
    "NetworkIncident":  "Network",
    "AppIncident":      "Software",
    "SecurityIncident": "Security",
    "Incident":         "Inquiry / Help",
}


@log_call
@retry(times=3, delay=2.0)
def create_ticket(incident) -> str:
    """
    Create a ServiceNow incident record.
    Returns the sys_id of the created record (or a mock ID).
    """
    payload = {
        "short_description": incident.title,
        "description":       incident.description,
        "urgency":           str(_URGENCY_MAP.get(incident.severity, 3)),
        "category":          _CATEGORY_MAP.get(type(incident).__name__, "Inquiry / Help"),
        "assignment_group":  incident.assigned_team,
        "caller_id":         incident.reported_by,
    }

    if config.MOCK_API:
        _mock_print("CREATE", payload)
        mock_id = f"MOCK-SNOW-{incident.id}"
        incident.ticket_ids["snow"] = mock_id
        return mock_id

    if not _HAS_REQUESTS:
        raise RuntimeError("'requests' library not installed.")

    auth = (config.SNOW_USERNAME, config.SNOW_PASSWORD)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    response = requests.post(
        config.SNOW_BASE_URL,
        auth=auth,
        headers=headers,
        data=json.dumps(payload),
        timeout=15,
    )
    response.raise_for_status()
    sys_id = response.json()["result"]["sys_id"]
    incident.ticket_ids["snow"] = sys_id
    return sys_id


@log_call
@retry(times=3, delay=2.0)
def update_status(incident, sys_id: str, state: int = 2) -> bool:
    """
    Update the state of an existing ServiceNow record.
    state: 1=New, 2=In Progress, 3=On Hold, 6=Resolved, 7=Closed
    """
    if config.MOCK_API:
        logger.info("[MOCK] SNOW PATCH %s → state=%d", sys_id, state)
        return True

    if not _HAS_REQUESTS:
        raise RuntimeError("'requests' library not installed.")

    url     = f"{config.SNOW_BASE_URL}/{sys_id}"
    auth    = (config.SNOW_USERNAME, config.SNOW_PASSWORD)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    response = requests.patch(
        url, auth=auth, headers=headers,
        data=json.dumps({"state": str(state)}), timeout=15,
    )
    response.raise_for_status()
    return True


# ─── private helpers ─────────────────────────────────────────────────────────

def _mock_print(action: str, payload: dict) -> None:
    logger.info(
        "[MOCK] ServiceNow %s payload:\n%s",
        action,
        json.dumps(payload, indent=2),
    )
