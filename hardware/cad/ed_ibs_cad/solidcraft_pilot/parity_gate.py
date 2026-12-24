"""Automated OCCT parity gate comparing CadQuery vs SolidCraft ED-10 STEP and DXF outputs."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import ezdxf
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def _load_step_shape(path: Path):
    reader = STEPControl_Reader()
    status = reader.ReadFile(str(path))
    if status != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP {path} (status={status})")
    reader.TransferRoots()
    return reader.OneShape()


def _volume(shape) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return float(props.Mass())


def _bbox(shape) -> list[float]:
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    return [float(v) for v in box.Get()]


def _extract_cylindrical_holes(shape) -> list[dict[str, float]]:
    """Extract unique cylindrical hole features (center X/Y and diameter in mm)."""
    holes: list[dict[str, float]] = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        surf = BRepAdaptor_Surface(face)
        if surf.GetType() == GeomAbs_Cylinder:
            cyl = surf.Cylinder()
            loc = cyl.Location()
            dia = 2.0 * float(cyl.Radius())
            cx, cy = float(loc.X()), float(loc.Y())
            if not any(math.hypot(cx - h["cx"], cy - h["cy"]) < 1e-2 and abs(dia - h["dia"]) < 1e-2 for h in holes):
                holes.append({"cx": round(cx, 5), "cy": round(cy, 5), "dia": round(dia, 5)})
        exp.Next()
    holes.sort(key=lambda h: (round(h["cx"], 2), round(h["cy"], 2), round(h["dia"], 2)))
    return holes


def _inspect_dxf(path: Path) -> dict[str, Any]:
    doc = ezdxf.readfile(str(path))
    msp = doc.modelspace()
    types: dict[str, int] = {}
    circles: list[dict[str, float]] = []
    xs: list[float] = []
    ys: list[float] = []
    for e in msp:
        et = e.dxftype()
        types[et] = types.get(et, 0) + 1
        if et == "LINE":
            xs.extend([e.dxf.start.x, e.dxf.end.x])
            ys.extend([e.dxf.start.y, e.dxf.end.y])
        elif et == "CIRCLE":
            cx, cy, r = float(e.dxf.center.x), float(e.dxf.center.y), float(e.dxf.radius)
            circles.append({"cx": round(cx, 5), "cy": round(cy, 5), "dia": round(2.0 * r, 5)})
            xs.extend([cx - r, cx + r])
            ys.extend([cy - r, cy + r])
        elif et == "ARC":
            cx, cy, r = float(e.dxf.center.x), float(e.dxf.center.y), float(e.dxf.radius)
            xs.extend([cx - r, cx + r])
            ys.extend([cy - r, cy + r])
    circles.sort(key=lambda h: (round(h["cx"], 2), round(h["cy"], 2), round(h["dia"], 2)))
    has_mesh = any(k in types for k in ("3DFACE", "MESH", "POLYFACE"))
    bbox = [min(xs), min(ys), max(xs), max(ys)] if xs and ys else [0.0, 0.0, 0.0, 0.0]
    return {"entity_types": types, "has_mesh": has_mesh, "circles": circles, "bbox_2d": bbox}


def compare_part_parity(
    name: str,
    cq_step: Path,
    sc_step: Path,
    cq_dxf: Path,
    sc_dxf: Path,
) -> dict[str, Any]:
    s_cq = _load_step_shape(cq_step)
    s_sc = _load_step_shape(sc_step)

    vol_cq = _volume(s_cq)
    vol_sc = _volume(s_sc)
    vol_rel_err = abs(vol_cq - vol_sc) / max(abs(vol_cq), 1e-9)

    bb_cq = _bbox(s_cq)
    bb_sc = _bbox(s_sc)
    bbox_max_err = max(abs(a - b) for a, b in zip(bb_cq, bb_sc))

    cut_cq_sc = BRepAlgoAPI_Cut(s_cq, s_sc)
    cut_cq_sc.Build()
    cut_sc_cq = BRepAlgoAPI_Cut(s_sc, s_cq)
    cut_sc_cq.Build()
    sym_diff_vol = _volume(cut_cq_sc.Shape()) + _volume(cut_sc_cq.Shape())
    sym_diff_ratio = sym_diff_vol / max(abs(vol_cq), 1e-9)

    holes_cq = _extract_cylindrical_holes(s_cq)
    holes_sc = _extract_cylindrical_holes(s_sc)
    holes_match = len(holes_cq) == len(holes_sc)
    max_hole_dia_err = 0.0
    max_hole_ctr_err = 0.0
    if holes_match:
        for ha, hb in zip(holes_cq, holes_sc):
            max_hole_dia_err = max(max_hole_dia_err, abs(ha["dia"] - hb["dia"]))
            max_hole_ctr_err = max(max_hole_ctr_err, math.hypot(ha["cx"] - hb["cx"], ha["cy"] - hb["cy"]))
        holes_match = max_hole_dia_err <= 0.005 and max_hole_ctr_err <= 0.01

    dxf_cq = _inspect_dxf(cq_dxf)
    dxf_sc = _inspect_dxf(sc_dxf)
    dxf_bbox_err = max(abs(a - b) for a, b in zip(dxf_cq["bbox_2d"], dxf_sc["bbox_2d"]))
    dxf_circles_match = len(dxf_cq["circles"]) == len(dxf_sc["circles"])
    if dxf_circles_match:
        for ca, cb in zip(dxf_cq["circles"], dxf_sc["circles"]):
            if abs(ca["dia"] - cb["dia"]) > 0.01 or math.hypot(ca["cx"] - cb["cx"], ca["cy"] - cb["cy"]) > 0.02:
                dxf_circles_match = False

    passed = (
        vol_rel_err <= 1e-4
        and bbox_max_err <= 0.01
        and sym_diff_ratio <= 5e-4
        and holes_match
        and not dxf_cq["has_mesh"]
        and not dxf_sc["has_mesh"]
        and dxf_bbox_err <= 0.02
        and dxf_circles_match
    )
    return {
        "part": name,
        "parity_pass": passed,
        "volume_cq_mm3": round(vol_cq, 4),
        "volume_sc_mm3": round(vol_sc, 4),
        "volume_rel_err": vol_rel_err,
        "bbox_cq_mm": [round(x, 4) for x in bb_cq],
        "bbox_sc_mm": [round(x, 4) for x in bb_sc],
        "bbox_max_err_mm": bbox_max_err,
        "symmetric_diff_mm3": round(sym_diff_vol, 6),
        "symmetric_diff_ratio": sym_diff_ratio,
        "holes_cq": holes_cq,
        "holes_sc": holes_sc,
        "holes_match": holes_match,
        "max_hole_dia_err_mm": max_hole_dia_err,
        "max_hole_ctr_err_mm": max_hole_ctr_err,
        "dxf_cq": dxf_cq,
        "dxf_sc": dxf_sc,
        "dxf_bbox_max_err_mm": dxf_bbox_err,
        "dxf_circles_match": dxf_circles_match,
        "tag": "C",
    }


def write_parity_report(parts_reports: list[dict[str, Any]], out_dir: Path, sc_version: str) -> dict[str, Any]:
    overall = all(p["parity_pass"] for p in parts_reports)
    report = {
        "solidcraft_version": sc_version,
        "cadquery_version": "2.8.0",
        "overall_parity_pass": overall,
        "parts": parts_reports,
        "note": "OCCT B-Rep symmetric boolean difference + hole + DXF parity check. Design files only.",
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ed10_parity_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    md = [
        "# ED-10 Dual B-Rep Kernel Parity Report (CadQuery vs SolidCraft)",
        "",
        f"- SolidCraft CLI: `{sc_version}`",
        "- CadQuery: `2.8.0` (OCCT 7.9.3)",
        f"- Overall parity gate: `{'PASS' if overall else 'FAIL'}`",
        "",
        "| Part | Vol CQ (mm^3) [C] | Vol SC (mm^3) [C] | Rel Err | Sym Diff (mm^3) | BBox Err (mm) | Holes | DXF Match | Pass |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for p in parts_reports:
        md.append(
            f"| {p['part']} | {p['volume_cq_mm3']:.2f} | {p['volume_sc_mm3']:.2f} | "
            f"{p['volume_rel_err']:.2e} | {p['symmetric_diff_mm3']:.4f} | {p['bbox_max_err_mm']:.4f} | "
            f"{len(p['holes_cq'])}/{len(p['holes_sc'])} ({'ok' if p['holes_match'] else 'FAIL'}) | "
            f"{'ok' if p['dxf_circles_match'] and p['dxf_bbox_max_err_mm'] <= 0.02 else 'FAIL'} | "
            f"{'PASS' if p['parity_pass'] else 'FAIL'} |"
        )
    md.extend(["", "Design files only. Not machine-ready, validated, or certified.", ""])
    (out_dir / "ed10_parity_report.md").write_text("\n".join(md), encoding="utf-8")
    return report
