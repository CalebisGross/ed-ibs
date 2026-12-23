"""Tests for optics, N-BK7 Dove ray-trace, dichroic combiner, Optiland, and MPE/NOHD."""

import pytest
from ed_ibs_engine.schema import load_device_spec
from ed_ibs_engine.solvers.optics import analyze_optics, nbk7_index


def test_baseline_optics_etendue_and_d31_dove_lengths():
    spec = load_device_spec("baseline-cob-56")
    res = analyze_optics(spec)
    assert nbk7_index(587.6) == pytest.approx(1.5168, abs=0.001)
    assert res["dove_diagonal_mm"] == pytest.approx(35.355, abs=0.01)
    assert res["radial_clearance_mm"] == pytest.approx(10.322, abs=0.01)
    assert res["etendue"]["bp_28p2_seat_clearance_mm"] < 0.0
    assert res["etendue"]["claim_unreachable_factor"] > 100.0
    assert res["etendue"]["vignetted_loss_pct"] == pytest.approx(88.89, abs=0.2)
    assert res["optimal_dove_length_587nm_mm"] == pytest.approx(105.68, abs=0.5)
    assert set(res["dove_length_evaluations"].keys()) == {
        "gemini_45_942",
        "edmund_45_403_uncoated",
        "edmund_49_429_coated",
    }
    for key, tr in res["dove_length_evaluations"].items():
        assert tr["center_587"]["tir_ok"] is True
        assert tr["center_587"]["clipped"] is False
    assert res["optiland"]["available"] is True
    assert "CALCULATION / TEACHING ONLY" in res["mpe_nohd_calculation_only"]["warning"]
    assert res["gaussian_abcd"]["w0_mm"] == pytest.approx(11.0)
    assert "[T]" in res["gaussian_abcd"]["w0_assumption"]
    assert "LES" in res["gaussian_abcd"]["w0_assumption"]


def test_compact_optics_dichroic_and_square_pocket_finding():
    spec = load_device_spec("compact-laser-38")
    res = analyze_optics(spec)
    assert res["volume_ratio_baseline_over_this"] == pytest.approx(25.25, abs=0.5)
    assert res["etendue"]["requires_square_pocket_inside_carrier"] is True
    assert len(res["dichroic_walkoff"]) == 3
    for plate in res["dichroic_walkoff"]:
        assert 0.25 < plate["walkoff_per_transmission_mm"] < 0.45
    assert res["optiland"]["available"] is True
    assert 0.5 < res["optiland"]["on_axis_rms_radius_at_5m_mm"] < 2.5
    assert 2.0 < res["optiland"]["half_div_0p5mrad_centroid_at_5m_mm"] < 3.0
