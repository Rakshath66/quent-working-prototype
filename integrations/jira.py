from __future__ import annotations

import os
from typing import Optional

import requests


def create_issue(summary: str, description: str) -> Optional[str]:
    base = os.environ.get("JIRA_BASE_URL")
    token = os.environ.get("JIRA_API_TOKEN")
    email = os.environ.get("JIRA_USER_EMAIL")
    project_key = os.environ.get("JIRA_PROJECT_KEY")

    if not all([base, token, email, project_key, summary]):
        return None

    url = base.rstrip("/") + "/rest/api/3/issue"
    payload = {
        "fields": {
            "project": {"key": project_key},
            "summary": summary,
            "issuetype": {"name": "Task"},
            "description": description,
        }
    }
    try:
        resp = requests.post(
            url,
            json=payload,
            auth=(email, token),
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            timeout=8,
        )
        if resp.status_code >= 400:
            return None
        data = resp.json()
        return data.get("key")
    except Exception:
        return None

