"""Tests for analytical flexure theory, CalculiX C3D20R 3D FEA, and scikit-fem cross-check."""

import pytest
from ed_ibs_engine.schema import load_device_spec
from ed_ibs_engine.solvers.flexure import analyze_flexure


def test_baseline_analytical_stress_floor_and_endpoints():
    spec = load_device_spec("baseline-cob-56")
    res = analyze_flexure(spec, run_fea=False)
    assert res["implied_width_for_k_base_mm"] == pytest.approx(3.347, abs=0.005)
    assert res["stress_floor_length_mm"] == pytest.approx(8.7793, abs=0.01)
    by_label = {c["label"]: c for c in res["analytical_cases"]}
    assert by_label["L0"]["f_effective_hz"] == pytest.approx(8.001351575, rel=1e-6)
    assert by_label["L0"]["stress_at_amp_mpa"] == pytest.approx(248.709, abs=0.05)
    assert by_label["L_stress_floor"]["f_effective_hz"] == pytest.approx(11.459, abs=0.01)
    assert by_label["L_stress_floor"]["stress_at_amp_mpa"] == pytest.approx(510.0, abs=0.1)
    assert by_label["L_short_spec"]["f_effective_hz"] == pytest.approx(11.643676832, rel=1e-6)
    assert by_label["L_short_spec"]["stress_at_amp_mpa"] == pytest.approx(526.76, abs=0.1)
    assert by_label["L_short_spec"]["exceeds_allowable"] is True
    assert res["d37_status"] == "OPEN"


def test_compact_grade5_and_grade2_shim_stress():
    spec = load_device_spec("compact-laser-38")
    res = analyze_flexure(spec, run_fea=False)
    by_lbl = {c["label"]: c for c in res["analytical_cases"]}
    alt_lbl = {c["label"]: c for c in res["alt_material_cases"]}
    assert by_lbl["L0"]["f_effective_hz"] == pytest.approx(8.12, abs=0.05)
    assert by_lbl["L0"]["stress_at_amp_mpa"] == pytest.approx(190.0, abs=2.0)
    assert alt_lbl["L0_alt"]["stress_at_amp_mpa"] == pytest.approx(175.0, abs=2.0)
    assert alt_lbl["L_short_spec_alt"]["stress_at_amp_mpa"] == pytest.approx(262.0, abs=3.0)


def test_baseline_calculix_fea_and_skfem_agreement():
    spec = load_device_spec("baseline-cob-56")
    res = analyze_flexure(spec, run_fea=True)
    ccx_cases = res["calculix_fea_cases"]
    assert len(ccx_cases) >= 2
    for case in ccx_cases:
        assert case["available"] is True
        assert case["worst_radial_sag_mm"] > 0.0
        assert len(case["modal_freqs_hz"]) >= 4
        # 3D C3D20R hub-restraint stiffness lies between Euler-Bernoulli and
        # wide-plate plane-strain E/(1-nu^2) (~1.13x for Ti).
        assert case["k_fea_vs_analytic_hub_rel_err"] < 0.15
    sk_cases = res["skfem_cross_checks"]
    assert len(sk_cases) >= 1
    assert sk_cases[0]["available"] is True
    assert sk_cases[0]["tip_deflection_rel_err"] < 0.01
    assert sk_cases[0]["k_rel_err"] < 0.01


def test_compact_calculix_fea_and_skfem_agreement():
    spec = load_device_spec("compact-laser-38")
    res = analyze_flexure(spec, run_fea=True)
    ccx_cases = res["calculix_fea_cases"]
    assert len(ccx_cases) == 4  # Grade 5 L0/Lshort + Grade 2 L0/Lshort
    for case in ccx_cases:
        assert case["available"] is True
        assert case["k_fea_vs_analytic_hub_rel_err"] < 0.15
        assert len(case["modal_freqs_hz"]) >= 4
    sk_cases = res["skfem_cross_checks"]
    assert len(sk_cases) == 2
    for sk in sk_cases:
        assert sk["available"] is True
        assert sk["tip_deflection_rel_err"] < 0.01
