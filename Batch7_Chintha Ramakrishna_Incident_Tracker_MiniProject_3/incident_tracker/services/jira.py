# services/jira.py — Jira REST API integration
"""
Creates and updates Jira issues for IT incidents.
Set MOCK_API = True in config.py to run without live credentials.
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

_PRIORITY_MAP = {
    "critical": "Highest",
    "high":     "High",
    "medium":   "Medium",
    "low":      "Low",
}

_LABEL_MAP = {
    "NetworkIncident":  ["network", "infrastructure"],
    "AppIncident":      ["application", "bug"],
    "SecurityIncident": ["security", "soc"],
}


def _auth_header() -> str:
    """Build the Bearer token from email + API token."""
    token = base64.b64encode(
        f"{config.JIRA_EMAIL}:{config.JIRA_API_TOKEN}".encode()
    ).decode()
    return f"Basic {token}"


@log_call
@retry(times=3, delay=2.0)
def create_ticket(incident) -> str:
    """
    Create a Jira issue and store the key (e.g. OPS-42) on the incident.
    Returns the issue key.
    """
    labels = _LABEL_MAP.get(type(incident).__name__, ["general"])

    payload = {
        "fields": {
            "project":     {"key": config.JIRA_PROJECT},
            "summary":     incident.title,
            "description": {
                "type":    "doc",
                "version": 1,
                "content": [
                    {
                        "type":    "paragraph",
                        "content": [{"type": "text", "text": incident.description}],
                    }
                ],
            },
            "issuetype":   {"name": "Bug"},
            "priority":    {"name": _PRIORITY_MAP.get(incident.severity, "Medium")},
            "labels":      labels,
        }
    }

    if config.MOCK_API:
        _mock_print("CREATE", payload)
        mock_key = f"MOCK-JIRA-{incident.id}"
        incident.ticket_ids["jira"] = mock_key
        return mock_key

    if not _HAS_REQUESTS:
        raise RuntimeError("'requests' library not installed.")

    headers = {
        "Authorization": _auth_header(),
        "Content-Type":  "application/json",
        "Accept":        "application/json",
    }
    response = requests.post(
        config.JIRA_BASE_URL,
        headers=headers,
        data=json.dumps(payload),
        timeout=15,
    )
    response.raise_for_status()
    key = response.json()["key"]
    incident.ticket_ids["jira"] = key
    return key


@log_call
@retry(times=3, delay=2.0)
def update_priority(issue_key: str, priority: str = "High") -> bool:
    """Update the priority of an existing Jira issue."""
    if config.MOCK_API:
        logger.info("[MOCK] Jira PUT %s → priority=%s", issue_key, priority)
        return True

    if not _HAS_REQUESTS:
        raise RuntimeError("'requests' library not installed.")

    url     = f"{config.JIRA_BASE_URL}/{issue_key}"
    headers = {
        "Authorization": _auth_header(),
        "Content-Type":  "application/json",
    }
    payload = {"fields": {"priority": {"name": priority}}}
    response = requests.put(url, headers=headers,
                            data=json.dumps(payload), timeout=15)
    response.raise_for_status()
    return True


# ─── private helpers ─────────────────────────────────────────────────────────

def _mock_print(action: str, payload: dict) -> None:
    logger.info(
        "[MOCK] Jira %s payload:\n%s",
        action,
        json.dumps(payload, indent=2),
    )
