from __future__ import annotations

import os
from typing import Optional

import requests


def send_message(text: str) -> None:
    url = os.environ.get("SLACK_WEBHOOK_URL")
    if not url or not text:
        return
    payload = {"text": text}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception:
        # Slack failures should not break the workflow
        return

