import json
from pathlib import Path
from typing import Any, List

from .hashutil import canonical_json_bytes, sha256_hex


def rules_dir_for(jurisdiction: str) -> Path:
    base = Path(__file__).resolve().parent.parent / "rules"
    return base / jurisdiction.upper()


def load_rules_for(jurisdiction: str) -> List[dict]:
    dirp = rules_dir_for(jurisdiction)
    if not dirp.exists():
        raise FileNotFoundError(f"rules directory not found for {jurisdiction}: {dirp}")
    rules: List[dict] = []
    for path in sorted(dirp.glob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                rules.append(data)
            elif isinstance(data, list):
                rules.extend(data)
    return rules


def build_erb_hash(rules: List[dict], engine_version: str = "assess-1.0.0") -> str:
    payload = {"engine_version": engine_version, "rules": rules}
    return sha256_hex(canonical_json_bytes(payload)).hexdigest()

