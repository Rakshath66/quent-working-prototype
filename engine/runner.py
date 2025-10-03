from __future__ import annotations

from typing import Dict, List, Tuple

from .extract.extractor import extract, FileRef
from .hashutil import canonical_json_bytes, sha256_hex
from . import predicates as P


def _classify_file(filename: str) -> str:
    f = filename.lower()
    if "whitepaper" in f:
        return "whitepaper"
    if "token" in f or f.endswith(".xlsx") or f.endswith(".xls"):
        return "tokenomics"
    if "aml" in f or "kyc" in f:
        return "aml"
    return "other"


def _gather(docs: List[Dict], kinds: List[str]) -> List[Dict]:
    out = []
    for k in kinds:
        out.extend([d for d in docs if d.get("kind") == k])
    return out


def run_assessment(files: List[Dict], data_dir, rules: List[Dict]) -> Tuple[List[Dict], str, Dict]:
    """Run rules deterministically and produce outcomes, results_hash, derived_flags.

    `files` is a list of {filename, sha256}.
    `rules` is the JSON-DSL array loaded for the jurisdiction.
    """
    file_refs = [FileRef(filename=f["filename"], sha256=f["sha256"]) for f in files]
    docs = extract(file_refs, data_dir)

    # Attach classification and sha
    for i, f in enumerate(files):
        docs[i]["kind"] = _classify_file(f["filename"])

    derived_flags: Dict = {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False}

    outcomes: List[Dict] = []
    for rule in sorted(rules, key=lambda r: r.get("id", "")):
        rid = rule["id"]
        title = rule.get("title", rid)
        pred = rule.get("predicate", {})
        ptype = pred.get("type")
        source = rule.get("source", [])
        src_docs = _gather(docs, source) if source else docs

        status = "abstain"
        evidence: List[Dict] = []
        notes = ""

        def on_doc(doc: Dict) -> Tuple[str, List[Dict], str]:
            sha = doc.get("file_sha256")
            pages = doc.get("pages", [])
            if ptype == "has_section":
                return_tuple = P.has_section(pages, sha, pred.get("pattern", ".*"), int(pred.get("min_chars", 0)))
            elif ptype == "contains_phrases_any":
                return_tuple = P.contains_phrases_any(pages, sha, pred.get("phrases", []))
            elif ptype == "contains_phrases_all":
                return_tuple = P.contains_phrases_all(pages, sha, pred.get("phrases", []))
            elif ptype == "sum_to_100_percent":
                return_tuple = P.sum_to_100_percent(pages, sha, float(pred.get("tolerance_pct", 0.5)))
            elif ptype == "table_or_section_present":
                return_tuple = P.table_or_section_present(pages, sha, pred.get("pattern", ".*"), int(pred.get("min_chars", 0)))
            else:
                return {"status": "abstain", "evidence": [], "notes": "unknown_predicate"}
            return return_tuple

        if ptype == "cross_doc_numeric_equal":
            # Expect two sources: whitepaper and tokenomics
            wp = _gather(docs, ["whitepaper"])[:1]
            tk = _gather(docs, ["tokenomics"])[:1]
            if wp and tk:
                res = P.cross_doc_numeric_equal(wp[0]["pages"], wp[0]["file_sha256"], tk[0]["pages"], tk[0]["file_sha256"], pred.get("key", ""), float(pred.get("tolerance_pct", 1.0)))
            else:
                res = {"status": "abstain", "evidence": [], "notes": "documents_missing"}
        else:
            # Combine across src docs deterministically
            res_docwise: List[Dict] = []
            for d in src_docs:
                r = on_doc(d)
                res_docwise.append(r)
            # Reduce: if any fail → fail; else if any pass → pass; else abstain
            if any(r.get("status") == "fail" for r in res_docwise):
                res = next(r for r in res_docwise if r.get("status") == "fail")
            elif any(r.get("status") == "pass" for r in res_docwise):
                res = next(r for r in res_docwise if r.get("status") == "pass")
            else:
                res = {"status": "abstain", "evidence": [], "notes": ";".join(r.get("notes", "") for r in res_docwise)}

        status = res.get("status", "abstain")
        evidence = res.get("evidence", [])
        notes = res.get("notes", "")

        # Special handling: VARA-011 stablecoin flag — set snapshot flag, keep status as pass/fail by presence policy
        if rid == "VARA-011" and status in {"pass", "fail"}:
            # If phrase present our predicate returns fail; treat as pass with flag, but keep evidence
            if status == "fail":
                derived_flags["stablecoin"] = True
                status = "pass"
                notes = (notes + "; " if notes else "") + "flag:stablecoin"

        outcomes.append({
            "obligation_id": rid,
            "title": title,
            "status": status,
            "notes": notes,
            "overridden_by": None,
            "evidence": evidence,
        })

    results_hash = sha256_hex(canonical_json_bytes(outcomes)).hexdigest()
    return outcomes, results_hash, derived_flags
