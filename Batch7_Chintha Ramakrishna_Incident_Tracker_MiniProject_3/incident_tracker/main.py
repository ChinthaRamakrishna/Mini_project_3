#!/usr/bin/env python3
# main.py — CLI entry point for the IT Incident Auto-Triage & Tracker
"""
Usage
-----
  python main.py                        # process all incidents (mock mode)
  python main.py --severity critical    # only push critical incidents
  python main.py --severity high        # only push high incidents
  python main.py --help                 # show usage

All API calls use MOCK_API = True by default (set in config.py).
"""

import argparse
import json
import logging
import os
import sys

# ── allow imports from the project root ──────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

import config
from models.incident    import Incident, NetworkIncident, SecurityIncident, IncidentIterator
from models.report      import ReportGenerator
from services           import servicenow, jira, azure_boards
from utils.helpers      import summarise, sort_by_severity, filter_by_severity
from utils.decorators   import log_call

# ── logging setup ────────────────────────────────────────────────────────────
logging.basicConfig(
    level   = getattr(logging, config.LOG_LEVEL, logging.INFO),
    format  = "%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt = "%H:%M:%S",
)
logger = logging.getLogger("main")

# ── paths ────────────────────────────────────────────────────────────────────
_ROOT        = os.path.dirname(__file__)
_INCIDENTS_F = os.path.join(_ROOT, "data", "incidents.json")
_OUTPUT_DIR  = os.path.join(_ROOT, "output")


# ──────────────────────────────────────────────────────────────────────────────
# Pipeline steps
# ──────────────────────────────────────────────────────────────────────────────

def load_incidents(path: str) -> list:
    """
    Read incidents.json, validate each record, and return a list of
    Incident subclass instances ordered by severity.
    """
    logger.info("Loading incidents from %s", path)
    with open(path, encoding="utf-8") as fh:
        raw_list = json.load(fh)

    incidents = []
    for raw in raw_list:
        try:
            Incident.validate_schema(raw)          # static schema check
            inc = Incident.from_dict(raw)          # build correct subclass
            incidents.append(inc)
        except (ValueError, KeyError) as exc:
            logger.warning("Skipping malformed record %s: %s",
                           raw.get("id", "?"), exc)

    logger.info("Loaded %d valid incidents", len(incidents))
    return incidents


def push_to_platforms(incidents: list) -> None:
    """
    Create tickets on all three platforms for every incident in the list.
    Processes incidents in batches (via the batch generator) so a transient
    API failure only affects one batch, not the whole run.
    """
    total   = len(incidents)
    created = 0

    for batch_num, batch in enumerate(Incident.batch_generator(incidents, batch_size=4), 1):
        logger.info("── Batch %d (%d incidents) ──", batch_num, len(batch))
        for inc in batch:
            logger.info("  Processing %s [%s / %s]",
                        inc.id, type(inc).__name__, inc.severity)
            try:
                servicenow.create_ticket(inc)
                jira.create_ticket(inc)
                azure_boards.create_ticket(inc)

                # Domain-specific side effects
                if isinstance(inc, SecurityIncident):
                    inc.notify_soc()
                elif isinstance(inc, NetworkIncident) and inc.severity in ("critical", "high"):
                    inc.escalate()

                created += 1
            except Exception as exc:
                logger.error("Failed to create tickets for %s: %s", inc.id, exc)

    logger.info("Ticket creation complete: %d/%d succeeded", created, total)


def generate_reports(incidents: list) -> None:
    """Write the HTML report and JSON summary to output/."""
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    reporter   = ReportGenerator(incidents)
    html_path  = reporter.generate_html("report.html")
    json_path  = reporter.export_json("summary.json")
    logger.info("HTML report  → %s", html_path)
    logger.info("JSON summary → %s", json_path)


def print_summary(incidents: list) -> None:
    """Print a human-readable pipeline summary to stdout."""
    stats = summarise(incidents)
    print("\n" + "═" * 58)
    print("  IT INCIDENT AUTO-TRIAGE — RUN COMPLETE")
    print("═" * 58)
    print(f"  Total incidents processed : {stats['total']}")
    print()
    print("  By severity:")
    for sev in ("critical", "high", "medium", "low"):
        count = stats["by_severity"].get(sev, 0)
        bar   = "█" * count
        print(f"    {sev:10} {bar} ({count})")
    print()
    print("  By type:")
    for t, c in stats["by_type"].items():
        print(f"    {t:22} {c}")
    print()
    print("  Ticket IDs (first 5 incidents):")
    for inc in sort_by_severity(incidents)[:5]:
        snow  = inc.ticket_ids.get("snow",  "—")
        jira_ = inc.ticket_ids.get("jira",  "—")
        azure = inc.ticket_ids.get("azure", "—")
        print(f"    {inc.id}  SNOW={snow}  JIRA={jira_}  AZB={azure}")
    print("═" * 58)
    print(f"  Reports written to: output/")
    print("═" * 58 + "\n")


# ──────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ──────────────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="IT Incident Auto-Triage & Tracker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py\n"
            "  python main.py --severity critical\n"
            "  python main.py --severity high\n"
        ),
    )
    parser.add_argument(
        "--severity",
        choices=["critical", "high", "medium", "low"],
        default=None,
        help="Only push incidents of this severity to ticketing platforms.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    logger.info("Starting IT Incident Auto-Triage pipeline")
    logger.info("MOCK_API = %s", config.MOCK_API)

    # 1. Load & classify
    all_incidents = load_incidents(_INCIDENTS_F)

    # 2. Optional severity filter (stretch goal --severity flag)
    if args.severity:
        push_targets = filter_by_severity(all_incidents, args.severity)
        logger.info(
            "--severity=%s filter applied: %d/%d incidents selected",
            args.severity, len(push_targets), len(all_incidents),
        )
    else:
        push_targets = all_incidents

    # 3. Demonstrate IncidentIterator (iterates critical incidents for logging)
    critical_iter = IncidentIterator(all_incidents, severity="critical")
    if len(critical_iter):
        logger.info("Critical incidents requiring immediate attention:")
        for inc in critical_iter:
            logger.warning("  ⚠  %s", inc)

    # 4. Push to all platforms
    push_to_platforms(push_targets)

    # 5. Generate reports from the complete incident set (not just the filtered set)
    generate_reports(all_incidents)

    # 6. Print summary
    print_summary(all_incidents)


if __name__ == "__main__":
    main()
