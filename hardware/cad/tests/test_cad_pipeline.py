"""Tests for CadQuery parametric cut parts, baseline assemblies, compact mover, SolidCraft parity, and DFM."""

from __future__ import annotations

from pathlib import Path

import ezdxf
import pytest
from ed_ibs_engine.schema import load_device_spec

from ed_ibs_cad.baseline import (
    build_baseline_assembly,
    build_ed02_bulkheads,
    build_ed03_subplate,
    build_ed04_flexure_cage,
    build_ed05_escape_wheel,
    build_ed10_assembly,
    ed10_dims_from_spec,
)
from ed_ibs_cad.compact import build_compact_laser_head, build_moving_head_yoke, check_mover_swept_clearance
from ed_ibs_cad.dfm import build_baseline_bom, build_compact_bom, run_dfm_preflight
from ed_ibs_cad.export_utils import export_planar_face_dxf, export_step_ap242, solid_volume_mm3
from ed_ibs_cad.solidcraft_pilot import compare_part_parity, run_ed10_solidcraft_pilot, write_parity_report


def test_ed10_step_ap242_dxf_and_solidcraft_parity(tmp_path: Path):
    spec = load_device_spec("baseline-cob-56")
    dims = ed10_dims_from_spec(spec)
    parts = build_ed10_assembly(spec)

    arm_step = export_step_ap242(parts["ed10_side_arm_flat"], tmp_path / "arm.step")
    arm_dxf = export_planar_face_dxf(parts["ed10_side_arm_flat"], "Z", True, tmp_path / "arm.dxf")
    blk_step = export_step_ap242(parts["ed10_top_block_flat"], tmp_path / "blk.step")
    blk_dxf = export_planar_face_dxf(parts["ed10_top_block_flat"], "Z", True, tmp_path / "blk.dxf")

    assert "AP242" in arm_step.read_text(encoding="utf-8")[:4000]
    assert arm_dxf["entities"]["LINE"] >= 4
    assert arm_dxf["entities"]["CIRCLE"] == 3  # 20 mm trunnion + 2x M6

    sc_out = run_ed10_solidcraft_pilot(dims, tmp_path / "sc")
    assert sc_out["available"] is True
    p_arm = compare_part_parity(
        "ed10_side_arm",
        arm_step,
        Path(sc_out["parts"]["ed10_side_arm"]["step"]),
        Path(arm_dxf["path"]),
        Path(sc_out["parts"]["ed10_side_arm"]["dxf"]),
    )
    p_blk = compare_part_parity(
        "ed10_top_block",
        blk_step,
        Path(sc_out["parts"]["ed10_top_block"]["step"]),
        Path(blk_dxf["path"]),
        Path(sc_out["parts"]["ed10_top_block"]["dxf"]),
    )
    rep = write_parity_report([p_arm, p_blk], tmp_path / "sc", sc_out["version"])
    assert rep["overall_parity_pass"] is True, f"Parity failed: {rep}"


def test_ed02_ed03_ed04_ed05_parameterization(tmp_path: Path):
    spec = load_device_spec("baseline-cob-56")
    bks = build_ed02_bulkheads(spec)
    assert solid_volume_mm3(bks["ed02_front_bulkhead"]) > 1e4
    assert solid_volume_mm3(bks["ed02_rear_bulkhead"]) > 1e4
    dxf_info = export_planar_face_dxf(bks["ed02_front_bulkhead"], "Z", True, tmp_path / "ed02_f.dxf")
    assert dxf_info["entities"]["CIRCLE"] >= 8
    doc = ezdxf.readfile(dxf_info["path"])
    assert all(e.dxftype() in {"LINE", "ARC", "CIRCLE"} for e in doc.modelspace())

    # D-40 pocket counts 4, 7, 10 all build cleanly with decreasing volume as pockets are added
    vols = [solid_volume_mm3(build_ed03_subplate(spec, pocket_count=n)) for n in (4, 7, 10)]
    assert vols[0] > vols[1] > vols[2]

    # D-08 ED-04 variants
    for var in ("working_56mm_bore", "bp_68_52", "man_85_30"):
        assert solid_volume_mm3(build_ed04_flexure_cage(spec, variant=var)) > 1e3

    # D-42 ED-05 crest clipping reduces radial bounding box
    w_clipped = build_ed05_escape_wheel(spec, clip_crest=True)
    w_unclipped = build_ed05_escape_wheel(spec, clip_crest=False)
    bb_c = w_clipped.val().BoundingBox()
    bb_u = w_unclipped.val().BoundingBox()
    assert max(abs(bb_c.xmin), abs(bb_c.xmax), abs(bb_c.ymin), abs(bb_c.ymax)) <= 7.45
    assert solid_volume_mm3(w_unclipped) >= solid_volume_mm3(w_clipped)


def test_baseline_assemblies_both_d39_options_no_clashes():
    spec = load_device_spec("baseline-cob-56")
    for prof in ("round_od120_wall10", "square_150x150"):
        _, _, irep = build_baseline_assembly(spec, chassis_profile=prof)
        assert irep["gate_pass"] is True, f"Clashes in {prof}: {irep['clashes']}"


def test_compact_head_and_mover_swept_clearance_gate():
    spec = load_device_spec("compact-laser-38")
    head_parts = build_compact_laser_head(spec)
    assert "dove_carrier" in head_parts
    assert "combiner_DMLP550" in head_parts
    assert "combiner_DMLP490" in head_parts
    assert solid_volume_mm3(head_parts["dove_carrier"][1]) > 100.0

    mv_parts, mv_layout = build_moving_head_yoke(spec)
    clr = check_mover_swept_clearance(mv_parts, mv_layout, margin_mm=3.0, tilt_step_deg=10.0, pan_step_deg=20.0)
    assert clr["gate_pass"] is True, f"Mover clearance failed: {clr}"
    assert clr["tilt_sweep"]["min_clearance_mm"] >= 3.0
    assert clr["pan_sweep"]["min_clearance_mm"] >= 3.0


def test_bom_and_dfm_preflight(tmp_path: Path):
    base_spec = load_device_spec("baseline-cob-56")
    comp_spec = load_device_spec("compact-laser-38")
    b_bom = build_baseline_bom(base_spec)
    c_bom = build_compact_bom(comp_spec)
    assert any(r["part_id"] == "ED-10C" and r["thickness_mm"] == 20.0 for r in b_bom)
    assert any(r["part_id"] == "ED-11" and r["material"] == "OPEN_UNSPECIFIED" for r in b_bom)
    assert any(r["part_id"] == "C-SR1" for r in c_bom)

    rep = run_dfm_preflight(tmp_path / "dfm")
    assert rep["overall_preflight_pass"] is True
    assert "NOT machine-ready" in rep["notice"]
