import pytest

from engine import predicates as P


def page(text, idx=1, ocr=False, anchor="anch"):  # helper
    return {"index": idx, "text": text, "ocr": ocr, "anchors": [{"id": anchor, "offset": 0}]}


def test_has_section_pass():
    pages = [page("Intro"), page("Risk Factors\n" + ("x" * 600), idx=2, anchor="risk-factors")]
    res = P.has_section(pages, "sha", r"risk\s*factors", 500)
    assert res["status"] == "pass"
    assert res["evidence"]


def test_contains_phrases_any_fail_then_pass():
    pages = [page("This is guaranteed to work.")]
    res = P.contains_phrases_any(pages, "sha", ["guaranteed"])  # banned
    assert res["status"] == "fail"
    pages2 = [page("No claims here.")]
    res2 = P.contains_phrases_any(pages2, "sha", ["guaranteed"])  # absent
    assert res2["status"] == "pass"


def test_contains_phrases_all_present_or_abstain():
    pages = [page("Anti-Money Laundering and Know Your Customer policy")]
    res = P.contains_phrases_all(pages, "sha", ["Anti-Money Laundering", "Know Your Customer"])
    assert res["status"] == "pass"
    pages_miss = [page("Only AML mentioned")]
    res2 = P.contains_phrases_all(pages_miss, "sha", ["Anti-Money Laundering", "Know Your Customer"])
    assert res2["status"] == "abstain"  # missing one phrase


def test_cross_doc_numeric_equal_pass_and_fail():
    a = [page("Total Supply 1,000,000 tokens")] 
    b = [page("Total supply 1,000,500 tokens")]
    ok = P.cross_doc_numeric_equal(a, "shaA", b, "shaB", "total supply", 1.0)
    assert ok["status"] == "pass"
    bad = P.cross_doc_numeric_equal(a, "shaA", [page("Total supply 1,200,000")], "shaB", "total supply", 1.0)
    assert bad["status"] == "fail"


def test_sum_to_100_percent():
    pages = [page("Use of proceeds: 50% dev 50% ops", anchor="use-of-proceeds")]
    res = P.sum_to_100_percent(pages, "sha", 0.5)
    assert res["status"] == "pass"

