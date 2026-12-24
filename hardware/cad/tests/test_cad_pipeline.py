"""Tests for CadQuery parametric cut parts, baseline assemblies, compact mover, SolidCraft parity, and DFM."""

from __future__ import annotations

from pathlib import Path

import cadquery as cq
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
from ed_ibs_cad.dfm import build_baseline_bom, build_compact_bom, dfm_checker, run_dfm_preflight
from ed_ibs_cad.dfm.dfm_checker import evaluate_cut_part_dfm, measure_cut_part_geometry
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
        assert irep["part_count"] == 21
        assert irep["interference_pairs_checked"] == 210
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


def test_swept_clearance_fails_closed_when_occt_distance_fails(monkeypatch):
    import cadquery as cq
    from ed_ibs_cad.compact import swept_clearance

    class FakeDss:
        def __init__(self, a, b):
            pass

        def Perform(self):
            pass

        def IsDone(self):
            return False

        def NbSolution(self):
            return 0

        def Value(self):
            return 999.0

    monkeypatch.setattr(swept_clearance, "BRepExtrema_DistShapeShape", FakeDss)
    a = cq.Workplane("XY").box(5.0, 5.0, 5.0)
    b = cq.Workplane("XY").transformed(offset=(20.0, 0.0, 0.0)).box(5.0, 5.0, 5.0)
    with pytest.raises(RuntimeError, match="BRepExtrema_DistShapeShape failed"):
        swept_clearance._min_dist_mm(a, b)


def test_bom_and_dfm_preflight(tmp_path: Path):
    import cadquery as cq
    from ed_ibs_cad.dfm.dfm_checker import evaluate_cut_part_dfm, measure_cut_part_geometry

    base_spec = load_device_spec("baseline-cob-56")
    comp_spec = load_device_spec("compact-laser-38")
    b_bom = build_baseline_bom(base_spec)
    c_bom = build_compact_bom(comp_spec)
    assert any(r["part_id"] == "ED-10C" and r["thickness_mm"] == 20.0 for r in b_bom)
    assert any(r["part_id"] == "ED-11" and r["material"] == "OPEN_UNSPECIFIED" for r in b_bom)
    assert any(r["part_id"] == "C-SR1" for r in c_bom)

    rep = run_dfm_preflight(tmp_path / "dfm", base_spec=base_spec, comp_spec=comp_spec)
    assert rep["measurement_source"] == "occt_brep_measured"
    assert rep["overall_preflight_pass"] is True
    assert all(p["source"] == "occt_brep_measured" and p["hole_ok"] and p["web_ok"] for p in rep["parts"])
    assert "NOT machine-ready" in rep["notice"]

    # 1. Hole-only mutation on laser sheet (t=6.0 mm, generous web, Dia 3.0 mm < 6.0 mm).
    small_hole_laser = (
        cq.Workplane("XY")
        .rect(40.0, 40.0)
        .extrude(6.0)
        .cut(cq.Workplane("XY").workplane(offset=-1.0).circle(1.5).extrude(8.0))
    )
    g1 = measure_cut_part_geometry(small_hole_laser, normal_axis="Z")
    e1 = evaluate_cut_part_dfm("MUT-H-LASER", "Laser hole-only fail", "6061-T6", g1["thickness_mm"], g1["min_feature_mm"], g1["min_web_mm"], "None")
    assert e1["shop_fit"] == "SHEET_LASER"
    assert e1["web_ok"] is True
    assert e1["hole_ok"] is False
    assert e1["preflight_pass"] is False

    # 2. Hole-only mutation on waterjet/CNC plate (t=12.0 mm, generous web, Dia 1.5 mm < 3.0 mm).
    small_hole_plate = (
        cq.Workplane("XY")
        .rect(40.0, 40.0)
        .extrude(12.0)
        .cut(cq.Workplane("XY").workplane(offset=-1.0).circle(0.75).extrude(14.0))
    )
    g2 = measure_cut_part_geometry(small_hole_plate, normal_axis="Z")
    e2 = evaluate_cut_part_dfm("MUT-H-PLATE", "Plate hole-only fail", "6061-T6", g2["thickness_mm"], g2["min_feature_mm"], g2["min_web_mm"], "None")
    assert e2["shop_fit"] == "WATERJET_OR_CNC"
    assert e2["web_ok"] is True
    assert e2["hole_ok"] is False
    assert e2["preflight_pass"] is False

    # 3. Non-circular rotated rectangular slot mutation (t=6.0 mm, 20 x 2.0 mm slot rotated 30 deg).
    narrow_slot = (
        cq.Workplane("XY")
        .rect(60.0, 60.0)
        .extrude(6.0)
        .cut(
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .transformed(rotate=(0.0, 0.0, 30.0))
            .rect(20.0, 2.0)
            .extrude(8.0)
        )
    )
    g3 = measure_cut_part_geometry(narrow_slot, normal_axis="Z")
    assert g3["min_feature_mm"] == pytest.approx(2.0, abs=0.01)
    assert g3["noncircular_cutout_count"] == 1
    e3 = evaluate_cut_part_dfm(
        "MUT-SLOT", "Narrow rotated slot fail", "6061-T6",
        g3["thickness_mm"], g3["min_feature_mm"], g3["min_web_mm"], "None",
        noncircular_cutout_count=g3["noncircular_cutout_count"],
    )
    assert e3["shop_fit"] == "SHEET_LASER"
    assert e3["web_ok"] is True
    assert e3["hole_ok"] is False
    assert e3["preflight_pass"] is False

    # 4. Web-only mutation on laser sheet (t=6.0 mm, valid Dia 6.6 mm hole 1.0 mm from edge).
    thin_web_plate = (
        cq.Workplane("XY")
        .rect(40.0, 30.0)
        .extrude(6.0)
        .cut(cq.Workplane("XY").workplane(offset=-1.0).center(15.7, 0.0).circle(3.3).extrude(8.0))
    )
    g4 = measure_cut_part_geometry(thin_web_plate, normal_axis="Z")
    assert g4["min_web_mm"] == pytest.approx(1.0, abs=0.01)
    e4 = evaluate_cut_part_dfm("MUT-WEB", "Web-only fail", "6061-T6", g4["thickness_mm"], g4["min_feature_mm"], g4["min_web_mm"], "None")
    assert e4["shop_fit"] == "SHEET_LASER"
    assert e4["hole_ok"] is True
    assert e4["web_ok"] is False
    assert e4["preflight_pass"] is False

    # ED-02 12 mm bulkheads: 3.0 mm holes meet the 0.25*t finished-size floor
    # but sit below the 1.0*t pierce rule, so post-cut drill/ream is required.
    ed02 = next(p for p in rep["parts"] if p["part_id"] == "ED-02-100")
    assert ed02["thickness_mm"] == pytest.approx(12.0, abs=0.05)
    assert ed02["min_feature_mm"] == pytest.approx(3.0, abs=0.05)
    assert ed02["hole_ok"] is True
    assert ed02["post_cut_drill_ream_required"] is True
    assert any("post-cut drilling" in n.lower() or "post-cut drilling/" in n.lower() for n in ed02["notes"])
    assert "0.25 * t" in ed02["plate_hole_assumption"]
    assert "1.0 * t" in ed02["plate_hole_assumption"]


def _cut_plate(cutter, thickness_mm: float = 6.0, plate_mm: float = 80.0):
    return cq.Workplane("XY").rect(plate_mm, plate_mm).extrude(thickness_mm).cut(cutter)


def test_dfm_narrow_noncircular_cutout_measurement():
    """Caleb's three inner-wire failure modes plus the 9 real plates stay honest."""
    # 1. Crescent from two R=10 mm arcs, 2 mm wide at the middle.
    crescent_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .circle(10.0)
        .extrude(8.0)
        .cut(cq.Workplane("XY").workplane(offset=-1.0).center(2.0, 0.0).circle(10.0).extrude(8.0))
    )
    g_crescent = measure_cut_part_geometry(_cut_plate(crescent_cut), normal_axis="Z")
    assert g_crescent["min_feature_mm"] == pytest.approx(2.0, abs=0.15)
    assert g_crescent["min_feature_mm"] < 6.0
    assert g_crescent["noncircular_cutout_count"] == 1
    e_crescent = evaluate_cut_part_dfm(
        "CRESCENT", "2 mm crescent", "6061-T6",
        g_crescent["thickness_mm"], g_crescent["min_feature_mm"], g_crescent["min_web_mm"], "None",
    )
    assert e_crescent["hole_ok"] is False
    assert e_crescent["preflight_pass"] is False

    # 2a. 20 x 2 mm ellipse rotated 45 deg (old AABB fallback read 14.214 mm).
    ellipse_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .transformed(rotate=(0.0, 0.0, 45.0))
        .ellipse(10.0, 1.0)
        .extrude(8.0)
    )
    g_ell = measure_cut_part_geometry(_cut_plate(ellipse_cut), normal_axis="Z")
    assert g_ell["min_feature_mm"] == pytest.approx(2.0, abs=0.15)
    assert g_ell["min_feature_mm"] < 6.0
    e_ell = evaluate_cut_part_dfm(
        "ELLIPSE45", "Rotated 20x2 ellipse", "6061-T6",
        g_ell["thickness_mm"], g_ell["min_feature_mm"], g_ell["min_web_mm"], "None",
    )
    assert e_ell["hole_ok"] is False
    assert e_ell["preflight_pass"] is False

    # 2b. Thin triangle 2 mm tall, rotated 45 deg (old AABB fallback read 21.213 mm).
    tri_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .transformed(rotate=(0.0, 0.0, 45.0))
        .polyline([(-15.0, 0.0), (15.0, 0.0), (0.0, 2.0)])
        .close()
        .extrude(8.0)
    )
    g_tri = measure_cut_part_geometry(_cut_plate(tri_cut), normal_axis="Z")
    # Convex thin triangle: min Feret equals the 2 mm altitude, not the AABB diagonal.
    assert g_tri["min_feature_mm"] == pytest.approx(2.0, abs=0.15)
    assert g_tri["min_feature_mm"] < 6.0
    e_tri = evaluate_cut_part_dfm(
        "TRI45", "Rotated 2 mm triangle", "6061-T6",
        g_tri["thickness_mm"], g_tri["min_feature_mm"], g_tri["min_web_mm"], "None",
    )
    assert e_tri["hole_ok"] is False
    assert e_tri["preflight_pass"] is False

    # 3. 20 x 8 mm slot with 0.5 mm corner radii (old adjacent-edge gap read 0.707 mm).
    slot_solid = cq.Workplane("XY").workplane(offset=-1.0).rect(20.0, 8.0).extrude(8.0)
    slot_cut = slot_solid.edges("|Z").fillet(0.5)
    g_slot = measure_cut_part_geometry(_cut_plate(slot_cut), normal_axis="Z")
    assert g_slot["min_feature_mm"] == pytest.approx(8.0, abs=0.15)
    assert g_slot["min_feature_mm"] > 6.0
    e_slot = evaluate_cut_part_dfm(
        "SLOT-R05", "20x8 slot with 0.5 mm corners", "6061-T6",
        g_slot["thickness_mm"], g_slot["min_feature_mm"], g_slot["min_web_mm"], "None",
    )
    assert e_slot["hole_ok"] is True
    assert e_slot["web_ok"] is True
    assert e_slot["preflight_pass"] is True

    # Previously verified 2 mm arc and wavy-spline slots stay near 2 mm.
    arc_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .moveTo(12.0, 0.0)
        .threePointArc((0.0, 12.0), (-12.0, 0.0))
        .lineTo(-10.0, 0.0)
        .threePointArc((0.0, 10.0), (10.0, 0.0))
        .close()
        .extrude(8.0)
    )
    g_arc = measure_cut_part_geometry(_cut_plate(arc_cut), normal_axis="Z")
    assert g_arc["min_feature_mm"] == pytest.approx(2.0, abs=0.15)
    assert g_arc["min_feature_mm"] < 6.0
    wavy_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .moveTo(-12.0, 1.0)
        .spline([(-6.0, 4.0), (0.0, 1.0), (6.0, -2.0), (12.0, 1.0)], includeCurrent=True)
        .lineTo(12.0, -1.0)
        .spline([(6.0, -4.0), (0.0, -1.0), (-6.0, 2.0), (-12.0, -1.0)], includeCurrent=True)
        .close()
        .extrude(8.0)
    )
    g_wavy = measure_cut_part_geometry(_cut_plate(wavy_cut), normal_axis="Z")
    assert g_wavy["min_feature_mm"] == pytest.approx(2.0, abs=0.15)
    assert g_wavy["min_feature_mm"] < 6.0


def _assert_narrow_cutout_fails(part_id: str, name: str, cutter, expected_mm: float, abs_tol: float = 0.15):
    geom = measure_cut_part_geometry(_cut_plate(cutter, plate_mm=100.0), normal_axis="Z")
    assert geom["min_feature_mm"] == pytest.approx(expected_mm, abs=abs_tol)
    assert geom["min_feature_mm"] < 6.0
    assert geom["noncircular_cutout_count"] == 1
    evaluated = evaluate_cut_part_dfm(
        part_id, name, "6061-T6",
        geom["thickness_mm"], geom["min_feature_mm"], geom["min_web_mm"], "None",
    )
    assert evaluated["hole_ok"] is False
    assert evaluated["preflight_pass"] is False
    return geom


def test_dfm_nonconvex_neck_and_channel_widths():
    """Non-convex necks and channels must measure the narrow opening, not the lobes."""

    def dumbbell(neck_mm: float, lobe_mm: float, rotate_deg: float = 0.0):
        radius = lobe_mm / 2.0
        sep = lobe_mm + 4.0
        body = (
            cq.Workplane("XY").workplane(offset=-1.0).center(-sep / 2.0, 0.0).circle(radius).extrude(8.0)
            .union(cq.Workplane("XY").workplane(offset=-1.0).center(sep / 2.0, 0.0).circle(radius).extrude(8.0))
            .union(cq.Workplane("XY").workplane(offset=-1.0).rect(sep, neck_mm).extrude(8.0))
        )
        if rotate_deg:
            body = body.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), rotate_deg)
        return body

    def keyhole(slot_mm: float, circle_mm: float):
        radius = circle_mm / 2.0
        return (
            cq.Workplane("XY").workplane(offset=-1.0).circle(radius).extrude(8.0)
            .union(
                cq.Workplane("XY").workplane(offset=-1.0).center(0.0, -(radius + 4.0)).rect(slot_mm, 10.0).extrude(8.0)
            )
        )

    def z_slot(channel_mm: float = 2.0):
        top = cq.Workplane("XY").workplane(offset=-1.0).center(0.0, 8.0).rect(18.0, channel_mm).extrude(8.0)
        bot = cq.Workplane("XY").workplane(offset=-1.0).center(0.0, -8.0).rect(18.0, channel_mm).extrude(8.0)
        diag = cq.Workplane("XY").workplane(offset=-1.0).transformed(rotate=(0.0, 0.0, 45.0)).rect(22.0, channel_mm).extrude(8.0)
        return top.union(diag).union(bot)

    def cross(arm_mm: float):
        return (
            cq.Workplane("XY").workplane(offset=-1.0).rect(24.0, arm_mm).extrude(8.0)
            .union(cq.Workplane("XY").workplane(offset=-1.0).rect(arm_mm, 24.0).extrude(8.0))
        )

    def l_channel(width_mm: float = 2.0):
        return (
            cq.Workplane("XY").workplane(offset=-1.0).center(0.0, -6.0).rect(16.0, width_mm).extrude(8.0)
            .union(cq.Workplane("XY").workplane(offset=-1.0).center(-7.0, 0.0).rect(width_mm, 14.0).extrude(8.0))
        )

    def c_channel(width_mm: float = 2.0):
        return (
            cq.Workplane("XY").workplane(offset=-1.0).center(0.0, 6.0).rect(16.0, width_mm).extrude(8.0)
            .union(cq.Workplane("XY").workplane(offset=-1.0).center(0.0, -6.0).rect(16.0, width_mm).extrude(8.0))
            .union(cq.Workplane("XY").workplane(offset=-1.0).center(-7.0, 0.0).rect(width_mm, 14.0).extrude(8.0))
        )

    def t_slot(width_mm: float = 2.0):
        return (
            cq.Workplane("XY").workplane(offset=-1.0).center(0.0, 6.0).rect(16.0, width_mm).extrude(8.0)
            .union(cq.Workplane("XY").workplane(offset=-1.0).center(0.0, -1.0).rect(width_mm, 14.0).extrude(8.0))
        )

    _assert_narrow_cutout_fails("DUMBBELL-2", "Dumbbell 2 mm neck / 10 mm lobes", dumbbell(2.0, 10.0), 2.0)
    _assert_narrow_cutout_fails(
        "DUMBBELL-15-R25", "Dumbbell 1.5 mm neck / 12 mm lobes rotated 25 deg",
        dumbbell(1.5, 12.0, 25.0), 1.5,
    )
    _assert_narrow_cutout_fails("KEYHOLE-2", "Keyhole 2 mm slot / 10 mm circle", keyhole(2.0, 10.0), 2.0)
    _assert_narrow_cutout_fails("KEYHOLE-55", "Keyhole 5.5 mm slot / 12 mm circle", keyhole(5.5, 12.0), 5.5)
    _assert_narrow_cutout_fails("Z-SLOT-2", "Z-shaped 2 mm channel", z_slot(2.0), 2.0)
    _assert_narrow_cutout_fails("CROSS-5", "Cross with 5 mm arms", cross(5.0), 5.0)
    _assert_narrow_cutout_fails("CROSS-2", "Cross with 2 mm arms", cross(2.0), 2.0)
    _assert_narrow_cutout_fails("L-CHAN-2", "L channel 2 mm", l_channel(2.0), 2.0)
    _assert_narrow_cutout_fails("C-CHAN-2", "C channel 2 mm", c_channel(2.0), 2.0)
    _assert_narrow_cutout_fails("T-SLOT-2", "T slot 2 mm", t_slot(2.0), 2.0)


def test_dfm_pointed_waist_and_wide_crescent():
    """A pointed waist is gated on the waist; a 12 mm crescent keeps its mid-width."""

    def bowtie(
        waist_mm: float,
        left_lobe_mm: float = 10.0,
        right_lobe_mm: float | None = None,
        length_mm: float = 24.0,
    ):
        half_waist = waist_mm / 2.0
        right_lobe_mm = left_lobe_mm if right_lobe_mm is None else right_lobe_mm
        points = [
            (-length_mm / 2.0, -left_lobe_mm / 2.0),
            (-length_mm / 2.0, left_lobe_mm / 2.0),
            (0.0, half_waist),
            (length_mm / 2.0, right_lobe_mm / 2.0),
            (length_mm / 2.0, -right_lobe_mm / 2.0),
            (0.0, -half_waist),
        ]
        return cq.Workplane("XY").workplane(offset=-1.0).polyline(points).close().extrude(8.0)

    for waist_mm in (2.0, 4.0, 5.5, 5.9):
        _assert_narrow_cutout_fails(
            f"BOWTIE-{waist_mm:g}",
            f"Bowtie pointed waist {waist_mm:g} mm",
            bowtie(waist_mm),
            waist_mm,
        )
        # Short wide bowtie from the review: lobe 20 mm, length 16 mm.
        _assert_narrow_cutout_fails(
            f"BOWTIE-WIDE-{waist_mm:g}",
            f"Wide bowtie pointed waist {waist_mm:g} mm",
            bowtie(waist_mm, left_lobe_mm=20.0, length_mm=16.0),
            waist_mm,
            abs_tol=0.20,
        )

    _assert_narrow_cutout_fails(
        "BOWTIE-ASYM-2",
        "Asymmetric bowtie 2 mm waist",
        bowtie(2.0, left_lobe_mm=12.0, right_lobe_mm=8.0, length_mm=32.0),
        2.0,
        abs_tol=0.20,
    )

    crescent_12 = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .circle(10.0)
        .extrude(8.0)
        .cut(cq.Workplane("XY").workplane(offset=-1.0).center(12.0, 0.0).circle(10.0).extrude(8.0))
    )
    geom = measure_cut_part_geometry(_cut_plate(crescent_12, plate_mm=80.0), normal_axis="Z")
    assert geom["min_feature_mm"] == pytest.approx(12.0, abs=0.20)
    assert geom["min_feature_mm"] > 6.0
    assert geom["noncircular_cutout_count"] == 1
    evaluated = evaluate_cut_part_dfm(
        "CRESCENT-12", "12 mm crescent", "6061-T6",
        geom["thickness_mm"], geom["min_feature_mm"], geom["min_web_mm"], "None",
    )
    assert evaluated["hole_ok"] is True
    assert evaluated["preflight_pass"] is True


def test_dfm_width_measurement_fails_closed(monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("forced width failure")

    monkeypatch.setattr(dfm_checker, "measure_inner_wire_width_mm", boom)
    plate = (
        cq.Workplane("XY").rect(40.0, 40.0).extrude(6.0)
        .cut(cq.Workplane("XY").workplane(offset=-1.0).circle(4.0).extrude(8.0))
    )
    with pytest.raises(RuntimeError, match="forced width failure"):
        dfm_checker.measure_cut_part_geometry(plate, normal_axis="Z")
