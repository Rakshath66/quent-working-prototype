from __future__ import annotations

from typing import Optional

from integrations.slack import send_message
from integrations.jira import create_issue


def _fmt_anchor(snapshot: dict) -> str:
    anchor = snapshot.get("anchor", {})
    tx = anchor.get("tx") or "(not anchored)"
    chain_id = anchor.get("chain_id")
    if chain_id:
        return f"tx: {tx} (chain_id {chain_id})"
    return f"tx: {tx}"


def notify_snapshot_signed(snapshot: dict, verify_url: str) -> None:
    reviewer = snapshot.get("reviewer", {})
    message = (
        f"✅ Snapshot {snapshot.get('snapshot_id')} signed by {reviewer.get('name')} "
        f"({reviewer.get('license_id')}). Verify: {verify_url}"
    )
    send_message(message)

    description = (
        f"Snapshot ID: {snapshot.get('snapshot_id')}\n"
        f"Jurisdiction: {snapshot.get('jurisdiction')} (reg {snapshot.get('reg_version')})\n"
        f"Reviewer: {reviewer.get('name')} ({reviewer.get('license_id')})\n"
        f"Verify: {verify_url}\n"
        f"Anchor: {_fmt_anchor(snapshot)}\n"
    )
    create_issue(summary=f"Snapshot signed {snapshot.get('snapshot_id')}", description=description)


def notify_snapshot_revoked(snapshot: dict, verify_url: str, revoked_by: str, reason: str) -> None:
    message = (
        f"⚠️ Snapshot {snapshot.get('snapshot_id')} revoked by {revoked_by}. "
        f"Reason: {reason}. Verify: {verify_url}"
    )
    send_message(message)

    description = (
        f"Snapshot ID: {snapshot.get('snapshot_id')}\n"
        f"Status: revoked\n"
        f"Revoked By: {revoked_by}\n"
        f"Reason: {reason}\n"
        f"Verify: {verify_url}\n"
        f"Anchor: {_fmt_anchor(snapshot)}\n"
    )
    create_issue(summary=f"Snapshot revoked {snapshot.get('snapshot_id')}", description=description)

