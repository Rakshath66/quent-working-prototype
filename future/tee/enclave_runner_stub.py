from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from engine.assess_iface import AssessRunner


class EnclaveAssessRunnerStub(AssessRunner):
    """Stubbed enclave runner used for testing the AssessRunner protocol.

    This runner does not provide any actual isolation. It validates the
    presence of an encrypted bundle produced by `scripts/cse_encrypt.py` and
    returns deterministic abstain results. A production enclave implementation
    would decrypt the bundle, verify attestation, execute the ERB, and emit the
    same response schema.
    """

    def run(self, input_bundle_path: str, erb_json: Dict) -> Dict:
        bundle_path = Path(input_bundle_path)
        meta_path = bundle_path / "meta.json"
        if not meta_path.exists():
            raise FileNotFoundError("bundle meta.json missing")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        files = meta.get("input_hashes", [])
        outcomes = []
        for rule in erb_json or []:
            outcomes.append(
                {
                    "obligation_id": rule.get("id"),
                    "title": rule.get("title"),
                    "status": "abstain",
                    "notes": "enclave_stub",
                    "overridden_by": None,
                    "evidence": [],
                }
            )
        return {
            "results_hash": "stubbed",
            "outcomes": outcomes,
            "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
            "meta": {
                "input_hashes": files,
                "encryption": meta.get("encryption"),
            },
        }