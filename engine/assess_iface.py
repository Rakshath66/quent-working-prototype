from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Protocol, runtime_checkable

from engine.runner import run_assessment


@runtime_checkable
class AssessRunner(Protocol):
    """Protocol for executing an assessment bundle.

    Implementations may run locally (software container) or inside a trusted
    execution environment. The contract is intentionally narrow so that the
    API, artifacts, and attestations remain stable when swapping runners.
    """

    def run(self, input_bundle_path: str, erb_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parameters
        ----------
        input_bundle_path:
            Path to a bundle containing at least `meta.json` with
            `input_hashes` and optional encryption metadata.
        erb_json:
            Frozen executable rule bundle (list/dict). Must be identical across
            environments to preserve determinism.

        Returns
        -------
        dict with keys:
            results_hash: str
            outcomes: list
            flags: dict (stablecoin/custody/shariah/sanctions)
            meta: optional supplementary metadata (e.g., encryption info)
        """
        ...


class LocalAssessRunner:
    """Default software runner used in the PoC."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def run(self, input_bundle_path: str, erb_json: Dict[str, Any]) -> Dict[str, Any]:
        bundle_meta = json.loads(Path(input_bundle_path).read_text(encoding="utf-8"))
        files = bundle_meta.get("input_hashes", [])
        outcomes, results_hash, flags = run_assessment(files, self.data_dir, erb_json)
        return {
            "results_hash": results_hash,
            "outcomes": outcomes,
            "flags": flags,
            "meta": {
                "input_hashes": files,
                "encryption": bundle_meta.get("encryption", {"enabled": False}),
            },
        }