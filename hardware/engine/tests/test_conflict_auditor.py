"""Tests for automated spec-conflict auditor and end-to-end CLI artifact generation."""

import re
from pathlib import Path
from ed_ibs_engine.auditor import BASELINE_DECISIONS, COMPACT_DECISIONS, run_conflict_audit, verify_decision_sync
from ed_ibs_engine.cli import main as cli_main, solve_config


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
            assert "issue #21" in f["source_claim"]
            assert "explore/laser-compact" in f["source_claim"]
            assert "not yet on main" in f["source_claim"]
    assert "issue #21" in audit["summary"]["compact_decisions_scope"]
    assert "not yet on main" in audit["summary"]["compact_decisions_scope"]
    assert "D-01..D-43" in audit["summary"]["baseline_decisions_scope"]
    # Key baseline conflicts and OPEN items present
    for required in ("D-01", "D-02", "D-03", "D-04", "D-06", "D-07", "D-08", "D-09", "D-10", "D-11", "D-12", "D-15", "D-16", "D-30", "D-31", "D-33", "D-34", "D-35", "D-36", "D-37", "D-39", "D-40", "D-41", "D-42", "D-43"):
        assert required in ids, f"Missing {required} in conflict audit"
        assert required in BASELINE_DECISIONS


def test_no_v_tag_or_em_dash_in_engine_sources():
    eng_dir = Path(__file__).resolve().parents[1]
    tag_rule_files = {"schema.py", "test_schema.py", "test_conflict_auditor.py"}
    v_bracket_re = re.compile(r"\[V\b[^\]]*\]")
    v_kwarg_re = re.compile(r'\btag\s*=\s*["\']V["\']')
    for p in eng_dir.rglob("*"):
        if p.is_file() and p.suffix in {".py", ".json", ".md"}:
            txt = p.read_text(encoding="utf-8")
            assert "\u2014" not in txt, f"Found em dash in {p}"
            if p.suffix in {".md", ".json"}:
                assert not v_bracket_re.search(txt), f"Found [V] tag in {p}"
                assert '"tag": "V"' not in txt, f'Found "tag": "V" in {p}'
            elif p.name not in tag_rule_files:
                assert not v_bracket_re.search(txt), f"Found [V] tag in {p}"
                assert not v_kwarg_re.search(txt), f"Found tag='V' in {p}"


def test_cli_audit_subcommand_runs_cleanly():
    assert cli_main(["audit", "--no-fea"]) == 0
