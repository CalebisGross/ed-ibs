"""CLI entry point for the ED-IBS CadQuery CAD, SolidCraft ED-10 pilot, BOM, and DFM pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ed_ibs_engine.schema import load_device_spec

from .baseline import (
    build_baseline_assembly,
    build_ed02_bulkheads,
    build_ed03_subplate,
    build_ed10_assembly,
    ed10_dims_from_spec,
)
from .compact import (
    build_compact_laser_head,
    build_moving_head_yoke,
    check_mover_swept_clearance,
)
from .dfm import build_baseline_bom, build_compact_bom, run_dfm_preflight, write_bom_files
from .export_utils import export_planar_face_dxf, export_step_ap242
from .solidcraft_pilot import compare_part_parity, run_ed10_solidcraft_pilot, write_parity_report
from .traceability import TraceRegistry

CAD_ROOT = Path(__file__).resolve().parents[1]


def run_all(out_root: Path) -> dict:
    base_spec = load_device_spec("baseline-cob-56")
    comp_spec = load_device_spec("compact-laser-38")
    trace = TraceRegistry()

    cut_dir = out_root / "cut_parts"
    base_dir = out_root / "baseline"
    comp_dir = out_root / "compact"
    sc_dir = out_root / "solidcraft_pilot"
    bom_dir = out_root / "bom"
    dfm_dir = out_root / "dfm"

    # 1. Cut-part first pipeline (#18): ED-10, ED-02, ED-03
    ed10_dims = ed10_dims_from_spec(base_spec, trace)
    ed10_parts = build_ed10_assembly(base_spec, trace)
    arm_step = export_step_ap242(ed10_parts["ed10_side_arm_flat"], cut_dir / "ed10_side_arm.step")
    arm_dxf = export_planar_face_dxf(ed10_parts["ed10_side_arm_flat"], "Z", True, cut_dir / "ed10_side_arm.dxf")
    blk_step = export_step_ap242(ed10_parts["ed10_top_block_flat"], cut_dir / "ed10_top_block.step")
    blk_dxf = export_planar_face_dxf(ed10_parts["ed10_top_block_flat"], "Z", True, cut_dir / "ed10_top_block.dxf")

    ed02 = build_ed02_bulkheads(base_spec, trace)
    export_step_ap242(ed02["ed02_front_bulkhead"], cut_dir / "ed02_front_bulkhead.step")
    export_planar_face_dxf(ed02["ed02_front_bulkhead"], "Z", True, cut_dir / "ed02_front_bulkhead.dxf")
    export_step_ap242(ed02["ed02_rear_bulkhead"], cut_dir / "ed02_rear_bulkhead.step")
    export_planar_face_dxf(ed02["ed02_rear_bulkhead"], "Z", True, cut_dir / "ed02_rear_bulkhead.dxf")

    ed03_p4 = None
    for count in (4, 7, 10):
        sp = build_ed03_subplate(base_spec, pocket_count=count, outward_relocate=True, trace=trace if count == 4 else None)
        export_step_ap242(sp, cut_dir / f"ed03_subplate_p{count}.step")
        if count == 4:
            ed03_p4 = sp
            export_planar_face_dxf(sp, "Z", True, cut_dir / "ed03_subplate_p4.dxf")

    # 2. Full baseline assemblies (BOTH D-39 OPEN chassis options!)
    interference_reports = {}
    for prof in ("round_od120_wall10", "square_150x150"):
        assy, _, irep = build_baseline_assembly(base_spec, chassis_profile=prof, trace=trace)
        export_step_ap242(assy, base_dir / f"baseline_assembly_{prof}.step")
        interference_reports[prof] = irep
    (base_dir / "interference_report.json").write_text(json.dumps(interference_reports, indent=2) + "\n", encoding="utf-8")

    # 3. Compact laser head + moving-head yoke + exact OCCT swept clearance
    compact_parts = build_compact_laser_head(comp_spec, trace)
    comp_assy = None
    for name, (_, wp) in compact_parts.items():
        if comp_assy is None:
            import cadquery as cq
            comp_assy = cq.Assembly(name="compact_laser_fixture")
        comp_assy.add(wp, name=name)
    export_step_ap242(comp_assy, comp_dir / "compact_laser_fixture.step")

    mover_parts, mover_layout = build_moving_head_yoke(comp_spec, trace)
    import cadquery as cq
    mv_assy = cq.Assembly(name="moving_head_yoke")
    for mp in mover_parts:
        mv_assy.add(mp.solid, name=mp.name)
    export_step_ap242(mv_assy, comp_dir / "moving_head_yoke.step")

    clr_report = check_mover_swept_clearance(mover_parts, mover_layout, margin_mm=comp_spec.mover.clear_margin_mm.num)
    (comp_dir / "mover_clearance_report.json").write_text(json.dumps(clr_report, indent=2) + "\n", encoding="utf-8")

    # 4. SolidCraft ED-10 side-by-side pilot + OCCT parity gate
    sc_out = run_ed10_solidcraft_pilot(ed10_dims, sc_dir)
    if sc_out["available"]:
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
        parity_report = write_parity_report([p_arm, p_blk], sc_dir, sc_out["version"])
    else:
        parity_report = {"available": False, "overall_parity_pass": False, "reason": sc_out["reason"]}

    # 5. Structured BOM + OCCT B-Rep measured DFM pre-flight
    b_bom = write_bom_files(build_baseline_bom(base_spec), bom_dir, "baseline_cob_56_bom")
    c_bom = write_bom_files(build_compact_bom(comp_spec), bom_dir, "compact_laser_38_bom")
    mv_map = {p.name: p.solid for p in mover_parts}
    assert ed03_p4 is not None
    dfm_report = run_dfm_preflight(
        dfm_dir,
        base_spec=base_spec,
        comp_spec=comp_spec,
        part_solids={
            "ED-10A/B": (ed10_parts["ed10_side_arm_flat"], "Z"),
            "ED-10C": (ed10_parts["ed10_top_block_flat"], "Z"),
            "ED-02-100": (ed02["ed02_front_bulkhead"], "Z"),
            "ED-02-200": (ed02["ed02_rear_bulkhead"], "Z"),
            "ED-03": (ed03_p4, "Z"),
            "C-BASE": (mv_map["mover_base"], "Z"),
            "C-BRIDGE": (mv_map["yoke_bridge"], "Z"),
            "C-ARM-POS": (mv_map["yoke_arm_pos"], "X"),
            "C-ARM-NEG": (mv_map["yoke_arm_neg"], "X"),
        },
    )

    # 6. Traceability ledger
    trace.write_json(out_root / "dimensions_trace.json")

    return {
        "notice": "Design files only. Not machine-ready, validated, or certified.",
        "baseline_interference": {k: v["gate_pass"] for k, v in interference_reports.items()},
        "compact_mover_clearance_pass": clr_report["gate_pass"],
        "compact_mover_tilt_min_mm": clr_report["tilt_sweep"]["min_clearance_mm"],
        "compact_mover_pan_min_mm": clr_report["pan_sweep"]["min_clearance_mm"],
        "solidcraft_parity_pass": parity_report.get("overall_parity_pass", False),
        "dfm_preflight_pass": dfm_report["overall_preflight_pass"],
        "boms": {"baseline": b_bom, "compact": c_bom},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ED-IBS CadQuery + SolidCraft ED-10 + DFM pipeline")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_all = sub.add_parser("all", help="Build all STEP AP242, DXF, BOM, DFM, clearance, and SolidCraft parity outputs")
    p_all.add_argument("--out-dir", type=Path, default=CAD_ROOT / "generated")
    args = parser.parse_args(argv)
    if args.cmd == "all":
        summary = run_all(args.out_dir)
        print(json.dumps(summary, indent=2))
        ok = (
            all(summary["baseline_interference"].values())
            and summary["compact_mover_clearance_pass"]
            and summary["solidcraft_parity_pass"]
            and summary["dfm_preflight_pass"]
        )
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
