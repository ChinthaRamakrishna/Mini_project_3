# utils/helpers.py — functional helpers using map, filter, reduce
"""
Pure utility functions that operate on lists of incidents.
All helpers are intentionally side-effect-free.
"""

from functools import reduce
from typing import List, Callable, Any


# ─── map helper ───────────────────────────────────────────────────────────────

def map_incidents(incidents: list, transform: Callable) -> list:
    """
    Apply *transform* to every incident and return the results as a list.
    Uses the built-in map() — a generator expression would also work here,
    but list() forces evaluation so callers get a concrete sequence.
    """
    return list(map(transform, incidents))


# ─── filter helper ────────────────────────────────────────────────────────────

def filter_by_severity(incidents: list, severity: str) -> list:
    """Return only incidents whose severity matches *severity* (case-insensitive)."""
    target = severity.lower()
    # Generator expression: evaluated lazily inside filter, then materialised.
    # Using a generator here avoids building an intermediate list — ideal when
    # the caller only needs to iterate once (e.g. feeding into a report).
    return list(filter(lambda inc: inc.severity.lower() == target, incidents))


def filter_by_type(incidents: list, inc_type: str) -> list:
    """Return only incidents of the given class name (e.g. 'NetworkIncident')."""
    return list(
        filter(lambda inc: type(inc).__name__ == inc_type, incidents)
    )


# ─── reduce helpers ───────────────────────────────────────────────────────────

def count_by_severity(incidents: list) -> dict:
    """
    Use reduce to accumulate a {severity: count} tally in a single pass.
    Equivalent to a collections.Counter but demonstrates reduce explicitly.
    """
    def accumulate(acc: dict, inc) -> dict:
        acc[inc.severity] = acc.get(inc.severity, 0) + 1
        return acc

    return reduce(accumulate, incidents, {})


def count_by_type(incidents: list) -> dict:
    """Tally incidents by class name using reduce."""
    def accumulate(acc: dict, inc) -> dict:
        key = type(inc).__name__
        acc[key] = acc.get(key, 0) + 1
        return acc

    return reduce(accumulate, incidents, {})


# ─── sort helper ──────────────────────────────────────────────────────────────

_SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def sort_by_severity(incidents: list) -> list:
    """
    Return a new list sorted from most-critical to least-critical.
    Maps severity strings to integers so comparisons are unambiguous.
    """
    return sorted(incidents, key=lambda inc: _SEVERITY_RANK.get(inc.severity, 99))


# ─── summary helper ───────────────────────────────────────────────────────────

def summarise(incidents: list) -> dict:
    """Return a combined summary dict — useful for the report generator."""
    return {
        "total":        len(incidents),
        "by_severity":  count_by_severity(incidents),
        "by_type":      count_by_type(incidents),
    }
