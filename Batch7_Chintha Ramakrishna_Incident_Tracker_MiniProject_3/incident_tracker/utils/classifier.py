# utils/classifier.py — regex-based incident classification
"""
Pre-compiled patterns keep classification O(1) per call.
All patterns use re.IGNORECASE so raw data casing is irrelevant.
"""

import re

# ─── Type patterns ────────────────────────────────────────────────────────────
_NETWORK_PATTERN = re.compile(
    r"""
    \b(
        \d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}   # IPv4 address
      | TCP | UDP | ICMP                        # transport protocols
      | VLAN | switch | firewall | router       # network devices/concepts
      | DNS  | BGP  | OSPF | latency            # network services/metrics
      | packet\ loss | bandwidth | subnet
    )\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SECURITY_PATTERN = re.compile(
    r"""
    \b(
        breach | ransomware | brute[\-\s]?force
      | malware | phishing | unauthorized
      | intrusion | exploit | vulnerability
      | credential | zero[\-\s]day | threat
    )\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_APP_PATTERN = re.compile(
    r"""
    \b(
        error\ code | NullPointerException
      | HTTP[\-\s]\d{3}                        # e.g. HTTP-503
      | stack\ trace | exception | traceback
      | \d{3}\ error                           # e.g. 503 error
      | timeout | api | endpoint | service
      | deploy | release | crash | memory\ leak
    )\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# ─── Severity keyword patterns ────────────────────────────────────────────────
_CRITICAL_PATTERN = re.compile(
    r"\b(outage|down|breach|ransomware|production|prod|offline|critical)\b",
    re.IGNORECASE,
)

_HIGH_PATTERN = re.compile(
    r"\b(timeout|failing|unavailable|unreachable|high|major)\b",
    re.IGNORECASE,
)

_MEDIUM_PATTERN = re.compile(
    r"\b(slow|degraded|warning|intermittent|medium|moderate)\b",
    re.IGNORECASE,
)


# ─── Public API ───────────────────────────────────────────────────────────────

def detect_type(text: str) -> str:
    """
    Return 'network', 'security', 'app', or 'general' based on regex matching.
    Security takes priority over network/app to avoid mis-classifying intrusions.
    """
    if _SECURITY_PATTERN.search(text):
        return "security"
    if _NETWORK_PATTERN.search(text):
        return "network"
    if _APP_PATTERN.search(text):
        return "app"
    return "general"


def detect_severity(text: str) -> str:
    """
    Return 'critical', 'high', 'medium', or 'low'.
    Evaluated in descending order of urgency so the worst match wins.
    """
    if _CRITICAL_PATTERN.search(text):
        return "critical"
    if _HIGH_PATTERN.search(text):
        return "high"
    if _MEDIUM_PATTERN.search(text):
        return "medium"
    return "low"
