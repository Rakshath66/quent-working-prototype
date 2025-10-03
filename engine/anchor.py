from __future__ import annotations

import os
from typing import Any, Dict


def anchor_snapshot(json_sha256: str) -> Dict[str, Any]:
    http_url = os.environ.get("WEB3_HTTP_URL")
    private_key = os.environ.get("WEB3_PRIVATE_KEY")
    chain_id_env = os.environ.get("WEB3_CHAIN_ID")

    if not http_url or not private_key or not chain_id_env:
        return {"chain_id": None, "tx": None, "dry_run": True, "reason": "web3_not_configured"}

    try:
        from web3 import Web3
    except ImportError:  # pragma: no cover - optional dep
        return {"chain_id": None, "tx": None, "dry_run": True, "reason": "web3_missing"}

    try:
        chain_id = int(chain_id_env)
    except ValueError:  # pragma: no cover - config error
        return {"chain_id": None, "tx": None, "dry_run": True, "reason": "invalid_chain_id"}

    try:
        w3 = Web3(Web3.HTTPProvider(http_url))
        account = w3.eth.account.from_key(private_key)
        nonce = w3.eth.get_transaction_count(account.address)
        gas_price = w3.eth.gas_price
        tx = {
            "nonce": nonce,
            "gasPrice": gas_price,
            "gas": 210000,
            "to": account.address,
            "value": 0,
            "data": bytes.fromhex(json_sha256),
            "chainId": chain_id,
        }
        signed = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
        return {"chain_id": chain_id, "tx": tx_hash.hex()}
    except Exception:  # pragma: no cover - network or provider failures
        return {"chain_id": None, "tx": None, "dry_run": True, "reason": "anchor_failed"}

