"""Automated OSH Cut and SendCutSend DFM pre-flight checker.

Derives thickness, smallest circular hole/pocket diameter, and minimum web /
edge margin directly from the generated OCCT B-Rep CadQuery solids (zero
hardcoded part geometry literals). Encodes documented sheet-cut constraints
(min hole/slot vs thickness, edge/web margin, thickness routing to laser vs
waterjet/CNC billet, inch-gauge stock mapping, bend relief notes, and
anodize/powdercoat masking).

Output is strictly a DFM pre-flight screen -- NOT machine-ready, NOT a quote,
and NOT a structural or proof-load check.
"""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path
from typing import Any

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec, load_device_spec
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepTools import BRepTools
from OCP.GeomAbs import GeomAbs_Circle
from OCP.TopAbs import TopAbs_EDGE, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

# Representative published SendCutSend / OSH Cut aluminum guidelines [S/T]
LASER_MAX_AL_MM = 6.5      # ~0.250 in sheet laser ceiling
WATERJET_MAX_AL_MM = 25.4  # ~1.000 in plate waterjet/CNC billet
MIN_HOLE_FACTOR_T = 1.0    # conservative min hole dia >= 1.0 * thickness for laser/cut
MIN_WEB_MM = 2.0           # conservative min edge/web margin
NEAREST_INCH_AL_MM = [
    (0.125, 3.175),
    (0.190, 4.826),
    (0.250, 6.350),
    (0.3125, 7.9375),
    (0.375, 9.525),
    (0.500, 12.700),
    (0.750, 19.050),
    (1.000, 25.400),
]


def _nearest_inch_gauge(t_mm: float) -> tuple[float, float, float]:
    best_in, best_mm = min(NEAREST_INCH_AL_MM, key=lambda pair: abs(pair[1] - t_mm))
    return best_in, best_mm, best_mm - t_mm


def _wire_min_dist_mm(w1, w2) -> float:
    dss = BRepExtrema_DistShapeShape(w1, w2)
    dss.Perform()
    if not dss.IsDone() or dss.NbSolution() < 1:
        raise RuntimeError("BRepExtrema_DistShapeShape failed while measuring DFM web distance")
    return float(dss.Value())


def measure_cut_part_geometry(wp: cq.Workplane, normal_axis: str = "Z") -> dict[str, float]:
    """Measure thickness, min circular hole diameter, and min web from OCCT B-Rep."""
    axis = normal_axis.upper()
    if axis not in {"X", "Y", "Z"}:
        raise ValueError(f"Unsupported normal_axis {normal_axis!r}")

    bb = wp.val().BoundingBox()
    thickness_mm = float({"X": bb.xlen, "Y": bb.ylen, "Z": bb.zlen}[axis])

    face = wp.faces(f">{axis}").val().wrapped
    outer_wire = BRepTools.OuterWire_s(face)

    inner_wires = []
    hole_dias: list[float] = []
    w_exp = TopExp_Explorer(face, TopAbs_WIRE)
    while w_exp.More():
        wire = TopoDS.Wire_s(w_exp.Current())
        if not wire.IsSame(outer_wire):
            inner_wires.append(wire)
            e_exp = TopExp_Explorer(wire, TopAbs_EDGE)
            wire_dias: list[float] = []
            while e_exp.More():
                edge = TopoDS.Edge_s(e_exp.Current())
                adaptor = BRepAdaptor_Curve(edge)
                if adaptor.GetType() == GeomAbs_Circle:
                    wire_dias.append(2.0 * float(adaptor.Circle().Radius()))
                e_exp.Next()
            if wire_dias:
                hole_dias.append(min(wire_dias))
        w_exp.Next()

    if not hole_dias:
        raise ValueError(f"No circular holes/pockets found on >{axis} face during DFM measurement")

    web_dists: list[float] = []
    for iw in inner_wires:
        web_dists.append(_wire_min_dist_mm(iw, outer_wire))
    for w1, w2 in combinations(inner_wires, 2):
        web_dists.append(_wire_min_dist_mm(w1, w2))

    if not web_dists:
        raise ValueError(f"No web distances could be measured on >{axis} face")

    return {
        "thickness_mm": round(thickness_mm, 3),
        "min_hole_dia_mm": round(min(hole_dias), 3),
        "min_web_mm": round(min(web_dists), 3),
        "hole_count": len(inner_wires),
    }


def evaluate_cut_part_dfm(
    part_id: str,
    name: str,
    material: str,
    thickness_mm: float,
    min_hole_dia_mm: float,
    min_web_mm: float,
    finish: str,
    *,
    has_bends: bool = False,
    source: str = "occt_brep_measured",
    hole_count: int | None = None,
) -> dict[str, Any]:
    inch_nom, inch_mm, delta_mm = _nearest_inch_gauge(thickness_mm)
    min_hole_req = max(1.5, MIN_HOLE_FACTOR_T * thickness_mm)
    hole_ok_laser = min_hole_dia_mm >= min_hole_req

    if thickness_mm <= LASER_MAX_AL_MM and hole_ok_laser:
        route = "OSH Cut / SendCutSend fiber laser sheet"
        shop_fit = "SHEET_LASER"
        min_web_req = max(MIN_WEB_MM, 0.5 * thickness_mm)
    elif thickness_mm <= WATERJET_MAX_AL_MM:
        route = "SendCutSend waterjet / CNC billet (exceeds 0.25 in laser sheet)"
        shop_fit = "WATERJET_OR_CNC"
        min_web_req = max(MIN_WEB_MM, 0.25 * thickness_mm)
    else:
        route = "Custom machine shop"
        shop_fit = "MACHINE_SHOP"
        min_web_req = max(MIN_WEB_MM, 0.25 * thickness_mm)

    web_ok = min_web_mm >= min_web_req

    notes = []
    if abs(delta_mm) > 0.05:
        notes.append(f"Nearest inch stock: {inch_nom:g} in ({inch_mm:.2f} mm, delta {delta_mm:+.2f} mm).")
    if not hole_ok_laser:
        notes.append(
            f"Smallest hole {min_hole_dia_mm:.2f} mm < {min_hole_req:.2f} mm (1.0x t); "
            "drill/ream post-cut or route to CNC/waterjet."
        )
    if "anodize" in finish.lower() or "powder" in finish.lower():
        notes.append(
            f"Finish '{finish}': SendCutSend supports Type II anodize / powdercoat; "
            "mask H7 bearing bores, dowel holes, and tapped threads."
        )
    if has_bends:
        notes.append("Verify bend relief >= 0.5*t wide x (r + t) deep.")

    passed_preflight = web_ok and shop_fit != "MACHINE_SHOP"
    rec: dict[str, Any] = {
        "part_id": part_id,
        "name": name,
        "material": material,
        "source": source,
        "thickness_mm": thickness_mm,
        "nearest_inch_stock_in": inch_nom,
        "nearest_inch_stock_mm": round(inch_mm, 3),
        "min_hole_dia_mm": min_hole_dia_mm,
        "min_hole_req_laser_mm": round(min_hole_req, 2),
        "min_web_mm": min_web_mm,
        "min_web_req_mm": round(min_web_req, 2),
        "web_ok": web_ok,
        "hole_ok_for_laser": hole_ok_laser,
        "recommended_route": route,
        "shop_fit": shop_fit,
        "preflight_pass": passed_preflight,
        "notes": notes,
        "tag": "C",
    }
    if hole_count is not None:
        rec["hole_count"] = hole_count
    return rec


def run_dfm_preflight(
    out_dir: Path,
    *,
    base_spec: DeviceSpec | None = None,
    comp_spec: DeviceSpec | None = None,
    part_solids: dict[str, tuple[cq.Workplane, str]] | None = None,
) -> dict[str, Any]:
    """Measure all 9 cut plates from actual CadQuery B-Rep solids and emit DFM report."""
    if part_solids is None:
        from ..baseline import build_ed02_bulkheads, build_ed03_subplate, build_ed10_assembly
        from ..compact import build_moving_head_yoke

        b_spec = base_spec or load_device_spec("baseline-cob-56")
        c_spec = comp_spec or load_device_spec("compact-laser-38")
        ed10 = build_ed10_assembly(b_spec)
        ed02 = build_ed02_bulkheads(b_spec)
        ed03 = build_ed03_subplate(b_spec, pocket_count=4, outward_relocate=True)
        mv_parts, _ = build_moving_head_yoke(c_spec)
        mv_map = {p.name: p.solid for p in mv_parts}
        part_solids = {
            "ED-10A/B": (ed10["ed10_side_arm_flat"], "Z"),
            "ED-10C": (ed10["ed10_top_block_flat"], "Z"),
            "ED-02-100": (ed02["ed02_front_bulkhead"], "Z"),
            "ED-02-200": (ed02["ed02_rear_bulkhead"], "Z"),
            "ED-03": (ed03, "Z"),
            "C-BASE": (mv_map["mover_base"], "Z"),
            "C-BRIDGE": (mv_map["yoke_bridge"], "Z"),
            "C-ARM-POS": (mv_map["yoke_arm_pos"], "X"),
            "C-ARM-NEG": (mv_map["yoke_arm_neg"], "X"),
        }

    meta = [
        ("ED-10A/B", "Yoke Side Arms (pair)", "6061-T6", "Powdercoat black"),
        ("ED-10C", "Yoke Top Mounting Block (D-41)", "6061-T6", "Powdercoat black"),
        ("ED-02-100", "Front Bulkhead Plate", "6061-T6", "Type III hard anodize"),
        ("ED-02-200", "Rear Bulkhead Plate", "6061-T6", "Type III hard anodize"),
        ("ED-03", "Remontoire & Gear Sub-Plate (D-40)", "7075-T6", "Clear Type II anodize"),
        ("C-BASE", "Compact Mover Base Plate", "6061-T6", "Type II anodize"),
        ("C-BRIDGE", "Compact Yoke Bridge", "6061-T6", "Type II anodize"),
        ("C-ARM-POS", "Compact Yoke Drive Arm", "6061-T6", "Type II anodize"),
        ("C-ARM-NEG", "Compact Yoke Idler Arm", "6061-T6", "Type II anodize"),
    ]
    parts = []
    for part_id, name, material, finish in meta:
        wp, axis = part_solids[part_id]
        geom = measure_cut_part_geometry(wp, normal_axis=axis)
        parts.append(
            evaluate_cut_part_dfm(
                part_id,
                name,
                material,
                geom["thickness_mm"],
                geom["min_hole_dia_mm"],
                geom["min_web_mm"],
                finish,
                source="occt_brep_measured",
                hole_count=geom["hole_count"],
            )
        )

    overall = all(p["preflight_pass"] for p in parts)
    report = {
        "notice": "Design files only. DFM pre-flight is NOT machine-ready, NOT a quote, and NOT a structural or proof-load check.",
        "overall_preflight_pass": overall,
        "measurement_source": "occt_brep_measured",
        "parts_checked": len(parts),
        "parts": parts,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "dfm_preflight_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    md = [
        "# ED-IBS OSH Cut & SendCutSend DFM Pre-Flight Report",
        "",
        "Design files only. DFM is a manufacturability screen derived directly from OCCT B-Rep solids, not a structural or proof-load check.",
        "",
        "| Part ID | Material | t (mm) | Nearest Inch | Min Hole (mm) | Min Web (mm) | Route | Pre-flight |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for p in parts:
        md.append(
            f"| {p['part_id']} | {p['material']} | {p['thickness_mm']:.2f} | "
            f"{p['nearest_inch_stock_in']:g} in | {p['min_hole_dia_mm']:.2f} | {p['min_web_mm']:.2f} | "
            f"{p['shop_fit']} | {'PASS' if p['preflight_pass'] else 'FLAG'} |"
        )
    md.append("")
    (out_dir / "dfm_preflight_report.md").write_text("\n".join(md), encoding="utf-8")
    return report
