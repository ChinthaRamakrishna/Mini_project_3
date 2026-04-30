# services/azure_boards.py — Azure Boards REST API integration
"""
Creates work items (Bug type) in Azure Boards using the JSON Patch format.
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

# Azure Boards priority: 1 (highest) → 4 (lowest)
_PRIORITY_MAP = {"critical": 1, "high": 2, "medium": 3, "low": 4}


def _auth_header() -> str:
    """Build the Basic auth header from the PAT."""
    token = base64.b64encode(f":{config.AZURE_PAT}".encode()).decode()
    return f"Basic {token}"


@log_call
@retry(times=3, delay=2.0)
def create_ticket(incident) -> str:
    """
    Create an Azure Boards Bug work item using JSON Patch.
    Returns the work-item ID as a string.
    """
    priority = _PRIORITY_MAP.get(incident.severity, 3)
    patch_doc = [
        {
            "op":    "add",
            "path":  "/fields/System.Title",
            "value": incident.title,
        },
        {
            "op":    "add",
            "path":  "/fields/System.Description",
            "value": incident.description,
        },
        {
            "op":    "add",
            "path":  "/fields/Microsoft.VSTS.Common.Priority",
            "value": priority,
        },
        {
            "op":    "add",
            "path":  "/fields/System.AssignedTo",
            "value": incident.assigned_team,
        },
        {
            "op":    "add",
            "path":  "/fields/System.Tags",
            "value": f"incident; {type(incident).__name__.lower()}; {incident.severity}",
        },
    ]

    if config.MOCK_API:
        _mock_print("CREATE", patch_doc)
        mock_id = f"MOCK-AZB-{incident.id}"
        incident.ticket_ids["azure"] = mock_id
        return mock_id

    if not _HAS_REQUESTS:
        raise RuntimeError("'requests' library not installed.")

    headers = {
        "Authorization": _auth_header(),
        "Content-Type":  "application/json-patch+json",
        "Accept":        "application/json",
    }
    response = requests.post(
        config.AZURE_BASE_URL,
        headers=headers,
        data=json.dumps(patch_doc),
        timeout=15,
    )
    response.raise_for_status()
    work_item_id = str(response.json()["id"])
    incident.ticket_ids["azure"] = work_item_id
    return work_item_id


# ─── private helpers ─────────────────────────────────────────────────────────

def _mock_print(action: str, payload) -> None:
    logger.info(
        "[MOCK] Azure Boards %s payload:\n%s",
        action,
        json.dumps(payload, indent=2),
    )
