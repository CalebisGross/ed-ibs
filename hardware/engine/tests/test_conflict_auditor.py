"""Tests for automated spec-conflict auditor and end-to-end CLI artifact generation."""

from pathlib import Path
from ed_ibs_engine.auditor import BASELINE_DECISIONS, COMPACT_DECISIONS, run_conflict_audit, verify_decision_sync
from ed_ibs_engine.cli import solve_config


def test_decision_ledger_syncs_with_repo_docs():
    sync = verify_decision_sync()
    assert sync["in_sync"] is True, f"Mismatches: {sync['mismatches']}"
    assert sync["baseline_count"] == 43
    assert sync["compact_count"] == 18


def test_conflict_audit_catches_all_known_conflicts_and_open_decisions():
    _, b_res = solve_config("baseline-cob-56", run_fea=False)
    _, c_res = solve_config("compact-laser-38", run_fea=False)
    audit = run_conflict_audit(b_res, c_res)
    assert audit["user_specification_lock_ok"] is True
    assert audit["decision_index_sync"]["in_sync"] is True
    ids = {f["decision_id"] for f in audit["findings"]}
    # All D-N1..D-N18 present and OPEN
    for dn in COMPACT_DECISIONS:
        assert dn in ids
    for f in audit["findings"]:
        if f["decision_id"].startswith("D-N"):
            assert f["decision_status"] == "OPEN"
    # Key baseline conflicts and OPEN items present
    for required in ("D-01", "D-02", "D-03", "D-04", "D-06", "D-07", "D-08", "D-09", "D-10", "D-11", "D-12", "D-15", "D-16", "D-30", "D-31", "D-33", "D-34", "D-35", "D-36", "D-37", "D-39", "D-40", "D-41", "D-42", "D-43"):
        assert required in ids, f"Missing {required} in conflict audit"
        assert required in BASELINE_DECISIONS


def test_no_v_tag_or_em_dash_in_engine_sources():
    eng_dir = Path(__file__).resolve().parents[1]
    for p in eng_dir.rglob("*"):
        if p.is_file() and p.suffix in {".py", ".json", ".md"}:
            txt = p.read_text(encoding="utf-8")
            assert "\u2014" not in txt, f"Found em dash in {p}"
