# config.py — API credentials and global flags
# ⚠️  Never commit real credentials to source control.
#     Use environment variables or a secrets manager in production.

import os

# ─── Mock Mode ────────────────────────────────────────────────────────────────
# Set to True to run the full pipeline without live API credentials.
MOCK_API = True

# ─── ServiceNow ───────────────────────────────────────────────────────────────
SNOW_INSTANCE   = os.getenv("SNOW_INSTANCE",  "dev12345")
SNOW_USERNAME   = os.getenv("SNOW_USERNAME",  "admin")
SNOW_PASSWORD   = os.getenv("SNOW_PASSWORD",  "changeme")
SNOW_BASE_URL   = f"https://{SNOW_INSTANCE}.service-now.com/api/now/table/incident"

# ─── Jira ─────────────────────────────────────────────────────────────────────
JIRA_DOMAIN     = os.getenv("JIRA_DOMAIN",    "yourorg.atlassian.net")
JIRA_EMAIL      = os.getenv("JIRA_EMAIL",     "you@example.com")
JIRA_API_TOKEN  = os.getenv("JIRA_API_TOKEN", "your-jira-api-token")
JIRA_PROJECT    = os.getenv("JIRA_PROJECT",   "OPS")
JIRA_BASE_URL   = f"https://{JIRA_DOMAIN}/rest/api/3/issue"

# ─── Azure Boards ─────────────────────────────────────────────────────────────
AZURE_ORG       = os.getenv("AZURE_ORG",      "your-org")
AZURE_PROJECT   = os.getenv("AZURE_PROJECT",  "IncidentTracker")
AZURE_PAT       = os.getenv("AZURE_PAT",      "your-personal-access-token")
AZURE_BASE_URL  = (
    f"https://dev.azure.com/{AZURE_ORG}/{AZURE_PROJECT}"
    "/_apis/wit/workitems/$Bug?api-version=7.1"
)

# ─── Logging ──────────────────────────────────────────────────────────────────
LOG_LEVEL = "INFO"   # DEBUG | INFO | WARNING | ERROR
