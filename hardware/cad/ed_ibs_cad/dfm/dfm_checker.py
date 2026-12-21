"""Automated OSH Cut and SendCutSend DFM pre-flight checker.

Encodes documented sheet-cut constraints (min hole/slot vs thickness, edge/web
margin, thickness routing to laser vs waterjet/CNC billet, inch-gauge stock
mapping, bend relief notes, and anodize/powdercoat masking).

Output is strictly a DFM pre-flight screen -- NOT machine-ready, NOT a quote,
and NOT a structural or proof-load check.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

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


def evaluate_cut_part_dfm(
    part_id: str,
    name: str,
    material: str,
    thickness_mm: float,
    min_hole_dia_mm: float,
    min_web_mm: float,
    finish: str,
    has_bends: bool = False,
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
    return {
        "part_id": part_id,
        "name": name,
        "material": material,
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


def run_dfm_preflight(out_dir: Path) -> dict[str, Any]:
    parts = [
        evaluate_cut_part_dfm("ED-10A/B", "Yoke Side Arms (pair)", "6061-T6", 6.0, 6.6, 8.0, "Powdercoat black"),
        evaluate_cut_part_dfm("ED-10C", "Yoke Top Mounting Block (D-41)", "6061-T6", 20.0, 6.6, 10.7, "Powdercoat black"),
        evaluate_cut_part_dfm("ED-02-100", "Front Bulkhead Plate", "6061-T6", 12.0, 3.0, 5.88, "Type III hard anodize"),
        evaluate_cut_part_dfm("ED-02-200", "Rear Bulkhead Plate", "6061-T6", 12.0, 3.0, 5.88, "Type III hard anodize"),
        evaluate_cut_part_dfm("ED-03", "Remontoire & Gear Sub-Plate (D-40)", "7075-T6", 8.0, 3.0, 8.0, "Clear Type II anodize"),
        evaluate_cut_part_dfm("C-BASE", "Compact Mover Base Plate", "6061-T6", 10.0, 22.0, 39.0, "Type II anodize"),
        evaluate_cut_part_dfm("C-BRIDGE", "Compact Yoke Bridge", "6061-T6", 10.0, 16.0, 8.0, "Type II anodize"),
        evaluate_cut_part_dfm("C-ARM-POS", "Compact Yoke Drive Arm", "6061-T6", 10.0, 8.0, 4.0, "Type II anodize"),
        evaluate_cut_part_dfm("C-ARM-NEG", "Compact Yoke Idler Arm", "6061-T6", 8.0, 8.0, 4.0, "Type II anodize"),
    ]
    overall = all(p["preflight_pass"] for p in parts)
    report = {
        "notice": "Design files only. DFM pre-flight is NOT machine-ready, NOT a quote, and NOT a structural or proof-load check.",
        "overall_preflight_pass": overall,
        "parts_checked": len(parts),
        "parts": parts,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "dfm_preflight_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    md = [
        "# ED-IBS OSH Cut & SendCutSend DFM Pre-Flight Report",
        "",
        "Design files only. DFM is a manufacturability screen, not a structural or proof-load check.",
        "",
        "| Part ID | Material | t (mm) | Nearest Inch | Min Hole (mm) | Min Web (mm) | Route | Pre-flight |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for p in parts:
        md.append(
            f"| {p['part_id']} | {p['material']} | {p['thickness_mm']:.1f} | "
            f"{p['nearest_inch_stock_in']:g} in | {p['min_hole_dia_mm']:.1f} | {p['min_web_mm']:.1f} | "
            f"{p['shop_fit']} | {'PASS' if p['preflight_pass'] else 'FLAG'} |"
        )
    md.append("")
    (out_dir / "dfm_preflight_report.md").write_text("\n".join(md), encoding="utf-8")
    return report
