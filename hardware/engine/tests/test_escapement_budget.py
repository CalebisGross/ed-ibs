"""Tests for RK4 EscapementSolver parity, remontoire, indexer, D-30, and mover budgets."""

import pytest
from ed_ibs_engine.schema import load_device_spec
from ed_ibs_engine.solvers.escapement_budget import analyze_escapement_and_drive


def test_baseline_rk4_matches_sim_solver_constants():
    spec = load_device_spec("baseline-cob-56")
    res = analyze_escapement_and_drive(spec)
    osc = res["oscillator"]
    assert osc["f0_hz"] == pytest.approx(8.001351575, rel=1e-6)
    assert osc["f_short_spec_hz"] == pytest.approx(11.643676832, rel=1e-6)
    assert osc["undriven_blank_duration_rk4_s"] == pytest.approx(0.00465183, abs=1e-6)
    assert osc["decay_15s_amp_ratio_analytic"] == pytest.approx(0.340513857, abs=1e-6)
    assert osc["decay_15s_amp_ratio_rk4"] == pytest.approx(0.340513857, abs=5e-3)
    assert osc["measured_driven_f_hz"] == pytest.approx(8.001, abs=0.05)


def test_baseline_remontoire_and_indexer_budgets():
    spec = load_device_spec("baseline-cob-56")
    res = analyze_escapement_and_drive(spec)
    rem = res["remontoire"]
    assert rem["working_nominal_max_n_m"] == pytest.approx(2.83e-3, rel=0.03)
    assert rem["working_clutch_n_m"] == pytest.approx(4.25e-3, rel=0.03)
    assert rem["bp_over_working_ratio"] == pytest.approx(42.4, abs=1.0)
    assert rem["bp_ribbon_shortfall_vs_0p12"] == pytest.approx(2442.0, rel=0.05)
    assert rem["bp_ribbon_share_of_working_clutch"] == pytest.approx(0.301, abs=0.02)

    idx = res["indexer"]["light"]
    assert idx["spring_k_n_m_per_rad"] == pytest.approx(12.48, abs=0.1)
    assert idx["cocked_torque_peak_n_m"] == pytest.approx(1.03, abs=0.03)
    assert idx["latch_load_peak_n"] == pytest.approx(25.8, abs=0.8)
    assert idx["dark_fraction_lo_pct"] == pytest.approx(26.1, abs=0.3)
    assert idx["dark_fraction_hi_pct"] == pytest.approx(39.4, abs=0.3)


def test_d30_separates_lash_from_elastic_windup():
    spec = load_device_spec("baseline-cob-56")
    res = analyze_escapement_and_drive(spec)
    d30 = res["d30_backlash_windup"]
    assert d30["status"] == "OPEN"
    by_id = {c["id"]: c for c in d30["candidates"]}
    assert by_id["gpx22_hp_150"]["no_load_lash_deg"] == pytest.approx(1.2)
    assert by_id["gpx22_hp_150"]["passes_0p1_deg_single_sided"] is False
    assert by_id["gpx22_5p3_csf8_30"]["meets_downstream_ratio_12"] is True
    assert by_id["gpx22_5p3_csf8_30"]["reflected_upstream_lash_deg"] == pytest.approx(0.7 / 30.0)
    assert by_id["direct_csf5_100"]["dominant_error"] == "elastic_windup"
    assert by_id["direct_csf5_100"]["passes_0p1_deg_single_sided"] is False
    assert d30["status"] == "OPEN"
    assert "[T]" in d30["torsional_stiffness_assumption"]
    assert "not vendor datasheet" in d30["torsional_stiffness_assumption"]
    assert "No candidate is selected" in d30["note"]
    for cand in d30["candidates"]:
        assert cand["torsional_stiffness_tag"] == "T"
        assert "not a" in cand["torsional_stiffness_note"]
        assert cand["full_reversal_swing_deg"] == pytest.approx(2.0 * cand["single_sided_total_deg"])
    csf8 = by_id["gpx22_5p3_csf8_30"]
    assert csf8["torsional_stiffness_n_m_per_rad"] == pytest.approx(1800.0)
    assert csf8["single_sided_total_deg"] == pytest.approx(0.088, abs=0.002)
    assert csf8["full_reversal_swing_deg"] == pytest.approx(0.177, abs=0.002)
    assert csf8["passes_0p1_deg_single_sided"] is True
    assert csf8["passes_0p1_deg_full_reversal"] is False


def test_compact_mover_disturbance_budget():
    spec = load_device_spec("compact-laser-38")
    res = analyze_escapement_and_drive(spec)
    mv = res["mover_disturbance"]
    assert mv is not None
    assert mv["status"] == "OPEN"
    assert mv["cm_from_rear_mm"] == pytest.approx(40.9, abs=0.5)
    assert mv["alpha_max_deg_s2"] == pytest.approx(1300.0, abs=100.0)
    assert mv["margin_vs_gravity"] == pytest.approx(68.0, abs=3.0)
    assert mv["gravity_bias_exceeds_study_budget"] is True
