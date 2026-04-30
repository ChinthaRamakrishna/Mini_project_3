# models/incident.py — Incident base class, three subclasses, and IncidentIterator
"""
Class hierarchy
---------------
Incident (abstract base)
├── NetworkIncident
├── AppIncident
└── SecurityIncident

IncidentIterator — implements the iterator protocol with optional severity filter.
"""

from __future__ import annotations

import json
import re
import logging
from datetime import datetime
from typing import Iterator, List, Optional

from utils.classifier import detect_type, detect_severity

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Base class
# ──────────────────────────────────────────────────────────────────────────────

class Incident:
    """
    Abstract base representing a single IT incident.

    Subclasses MUST override classify(); calling the base version raises
    NotImplementedError so mis-configured subclasses are caught immediately.
    """

    def __init__(self, id: str, title: str, description: str,
                 reported_by: str, timestamp: str, assigned_team: str):
        self.id            = id
        self.title         = title
        self.description   = description
        self.reported_by   = reported_by
        self.timestamp     = timestamp          # ISO 8601 string
        self.assigned_team = assigned_team

        # Derived at construction time by the subclass via classify()
        self.incident_type: str = "general"
        self.severity:      str = "low"

        # Ticket IDs populated after API calls
        self.ticket_ids: dict[str, str] = {}

    # ── class method factory ─────────────────────────────────────────────────

    @classmethod
    def from_dict(cls, data: dict) -> "Incident":
        """
        Build the correct subclass from a raw JSON dict.
        Uses the classifier to choose NetworkIncident / AppIncident /
        SecurityIncident (or plain Incident for 'general').
        """
        text  = f"{data['title']} {data['description']}"
        itype = detect_type(text)

        subclass_map = {
            "network":  NetworkIncident,
            "app":      AppIncident,
            "security": SecurityIncident,
        }
        SubClass = subclass_map.get(itype, Incident)

        instance = SubClass(
            id            = data["id"],
            title         = data["title"],
            description   = data["description"],
            reported_by   = data["reported_by"],
            timestamp     = data["timestamp"],
            assigned_team = data["assigned_team"],
        )
        instance.classify()
        return instance

    # ── static validator ─────────────────────────────────────────────────────

    @staticmethod
    def validate_schema(data: dict) -> bool:
        """
        Validate that a raw JSON record has all required fields.
        Raises ValueError with a descriptive message on failure.
        """
        required = {"id", "title", "description", "reported_by",
                    "timestamp", "assigned_team"}
        missing = required - data.keys()
        if missing:
            raise ValueError(
                f"Incident record missing required fields: {sorted(missing)}"
            )
        # Basic ISO-8601 timestamp check
        try:
            datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(
                f"Invalid timestamp format for incident {data.get('id', '?')}: "
                f"{data['timestamp']!r}"
            )
        return True

    # ── classify (must override) ─────────────────────────────────────────────

    def classify(self) -> None:
        """Subclasses override this to set self.incident_type and self.severity."""
        raise NotImplementedError(
            f"{type(self).__name__} must implement classify()"
        )

    # ── batch generator ──────────────────────────────────────────────────────

    @staticmethod
    def batch_generator(incidents: list, batch_size: int = 4):
        """
        Yield successive non-overlapping slices of *incidents*.
        Using a generator here means large lists are never fully materialised
        in memory — each batch is produced on demand.
        """
        for start in range(0, len(incidents), batch_size):
            yield incidents[start : start + batch_size]

    # ── dunder helpers ───────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(id={self.id!r}, "
            f"severity={self.severity!r}, "
            f"tickets={self.ticket_ids})"
        )

    def __str__(self) -> str:
        return f"[{self.severity.upper():8}] {self.id} — {self.title}"


# ──────────────────────────────────────────────────────────────────────────────
# NetworkIncident
# ──────────────────────────────────────────────────────────────────────────────

class NetworkIncident(Incident):
    """Incidents involving network infrastructure."""

    _IP_RE       = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")
    _PROTOCOL_RE = re.compile(r"\b(TCP|UDP|ICMP|BGP|OSPF|DNS)\b", re.IGNORECASE)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        text = f"{self.title} {self.description}"
        ip_match    = self._IP_RE.search(text)
        proto_match = self._PROTOCOL_RE.search(text)
        self.affected_host = ip_match.group()    if ip_match    else "unknown"
        self.protocol      = proto_match.group() if proto_match else "unknown"

    def classify(self) -> None:
        self.incident_type = "network"
        text = f"{self.title} {self.description}"
        self.severity = detect_severity(text)

    def escalate(self) -> str:
        """Page the on-call network team."""
        msg = (
            f"🚨 ESCALATION — Network incident {self.id} [{self.severity.upper()}]\n"
            f"   Host: {self.affected_host}  Protocol: {self.protocol}\n"
            f"   Paging on-call network team…"
        )
        logger.warning(msg)
        return msg


# ──────────────────────────────────────────────────────────────────────────────
# AppIncident
# ──────────────────────────────────────────────────────────────────────────────

class AppIncident(Incident):
    """Incidents originating from application-layer errors."""

    _APP_RE  = re.compile(r"\b([A-Z][a-zA-Z]*Exception|[A-Z][a-zA-Z]*Error)\b")
    _HTTP_RE = re.compile(r"\b(HTTP[-\s]?(\d{3})|(\d{3})\s+error)\b", re.IGNORECASE)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        text = f"{self.title} {self.description}"
        app_match  = self._APP_RE.search(text)
        http_match = self._HTTP_RE.search(text)
        self.app_name   = self.assigned_team   # derive from team assignment
        self.error_code = (
            app_match.group()  if app_match  else
            http_match.group() if http_match else "UNKNOWN"
        )

    def classify(self) -> None:
        self.incident_type = "app"
        text = f"{self.title} {self.description}"
        self.severity = detect_severity(text)

    def get_stack_trace(self) -> str:
        """Return a representative log snippet (simulated)."""
        return (
            f"=== Stack Trace Snippet for {self.id} ===\n"
            f"Error : {self.error_code}\n"
            f"App   : {self.app_name}\n"
            f"<simulated stack trace — attach real logs in production>\n"
        )


# ──────────────────────────────────────────────────────────────────────────────
# SecurityIncident
# ──────────────────────────────────────────────────────────────────────────────

class SecurityIncident(Incident):
    """Incidents involving security threats or breaches."""

    _THREAT_RE = re.compile(
        r"\b(breach|ransomware|brute[\-\s]?force|malware|phishing|"
        r"unauthorized|intrusion|exploit|credential|zero[\-\s]day)\b",
        re.IGNORECASE,
    )
    _IP_RE = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        text = f"{self.title} {self.description}"
        threat_match = self._THREAT_RE.search(text)
        ip_match     = self._IP_RE.search(text)
        self.threat_type = threat_match.group().lower() if threat_match else "unknown"
        self.source_ip   = ip_match.group()              if ip_match     else "unknown"

    def classify(self) -> None:
        self.incident_type = "security"
        text = f"{self.title} {self.description}"
        self.severity = detect_severity(text)

    def notify_soc(self) -> str:
        """Send an alert to the Security Operations Centre."""
        msg = (
            f"🔐 SOC ALERT — Security incident {self.id} [{self.severity.upper()}]\n"
            f"   Threat : {self.threat_type}\n"
            f"   Source : {self.source_ip}\n"
            f"   Notifying SOC team immediately…"
        )
        logger.critical(msg)
        return msg


# ──────────────────────────────────────────────────────────────────────────────
# IncidentIterator
# ──────────────────────────────────────────────────────────────────────────────

class IncidentIterator:
    """
    Implements the iterator protocol to step through a list of incidents.
    Supports optional *severity* filtering so callers can iterate only over,
    e.g., 'critical' incidents.

    Usage:
        it = IncidentIterator(incidents, severity='critical')
        for inc in it:
            process(inc)
    """

    def __init__(self, incidents: List[Incident],
                 severity: Optional[str] = None):
        self._severity = severity.lower() if severity else None
        # Pre-filter once so __next__ is O(1)
        if self._severity:
            self._items = [i for i in incidents
                           if i.severity.lower() == self._severity]
        else:
            self._items = list(incidents)
        self._index = 0

    def __iter__(self) -> "IncidentIterator":
        return self

    def __next__(self) -> Incident:
        if self._index >= len(self._items):
            raise StopIteration
        item = self._items[self._index]
        self._index += 1
        return item

    def __len__(self) -> int:
        return len(self._items)
