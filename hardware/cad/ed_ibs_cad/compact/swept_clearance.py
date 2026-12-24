"""Exact OCCT B-Rep static + swept-pose clearance checker (>= 3.0 mm gate)."""

from __future__ import annotations

from itertools import combinations
from typing import Any

from OCP.BRepExtrema import BRepExtrema_DistShapeShape

from .moving_head_yoke import MoverPart

ALLOWED_STATIC = frozenset({
    frozenset({"mover_base", "pan_bearing_post"}),
    frozenset({"mover_base", "slip_ring"}),
    frozenset({"mover_base", "pan_flange"}),
    frozenset({"mover_base", "pan_motor_NEMA14"}),
    frozenset({"mover_base", "pan_home_sensor"}),
    frozenset({"mover_base", "pan_home_flag"}),
    frozenset({"pan_bearing_post", "slip_ring"}),
    frozenset({"pan_bearing_post", "pan_pulley_column"}),
    frozenset({"slip_ring", "pan_pulley_column"}),
    frozenset({"pan_motor_NEMA14", "pan_pulley_motor"}),
    frozenset({"pan_flange", "yoke_bridge"}),
    frozenset({"yoke_bridge", "yoke_arm_neg"}),
    frozenset({"yoke_bridge", "yoke_arm_pos"}),
    frozenset({"yoke_arm_neg", "tilt_shaft"}),
    frozenset({"yoke_arm_pos", "tilt_shaft"}),
    frozenset({"yoke_arm_pos", "tilt_pulley_shaft"}),
    frozenset({"tilt_shaft", "tilt_pulley_shaft"}),
    frozenset({"tilt_shaft", "head_envelope"}),
    frozenset({"tilt_shaft", "tilt_home_flag"}),
    frozenset({"tilt_motor_NEMA11", "tilt_pulley_motor"}),
    frozenset({"tilt_pulley_shaft", "tilt_home_flag"}),
    frozenset({"pan_home_sensor", "pan_home_flag"}),
    frozenset({"tilt_home_sensor", "tilt_home_flag"}),
})


def _min_dist_mm(a_wp, b_wp) -> float:
    dss = BRepExtrema_DistShapeShape(a_wp.val().wrapped, b_wp.val().wrapped)
    dss.Perform()
    if not dss.IsDone() or dss.NbSolution() < 1:
        raise RuntimeError("BRepExtrema_DistShapeShape failed to compute clearance")
    return float(dss.Value())


def check_mover_swept_clearance(
    parts: list[MoverPart],
    layout: dict[str, Any],
    *,
    margin_mm: float = 3.0,
    tilt_step_deg: float = 5.0,
    pan_step_deg: float = 10.0,
) -> dict[str, Any]:
    by_name = {p.name: p for p in parts}
    z_tilt = float(layout["z_tilt"])

    # 1. Static pairwise check (home pose)
    static_clashes = []
    for na, nb in combinations(by_name.keys(), 2):
        if frozenset({na, nb}) in ALLOWED_STATIC:
            continue
        d = _min_dist_mm(by_name[na].solid, by_name[nb].solid)
        if d < 0.1:
            static_clashes.append({"a": na, "b": nb, "distance_mm": round(d, 4)})

    # 2. Tilt sweep (-135..+135 deg) head vs yoke+fixed (excluding tilt shaft)
    head_parts = [p for p in parts if p.group == "head"]
    tilt_obs = [p for p in parts if p.group != "head" and p.name != "tilt_shaft"]
    tilt_min = float("inf")
    tilt_worst = None
    tilt_hits = []
    ang = -135.0
    while ang <= 135.0 + 1e-9:
        for hp in head_parts:
            moved = hp.solid.rotate((0.0, 0.0, z_tilt), (1.0, 0.0, 0.0), ang)
            for op in tilt_obs:
                d = _min_dist_mm(moved, op.solid)
                if d < tilt_min:
                    tilt_min = d
                    tilt_worst = {"angle_deg": ang, "a": hp.name, "b": op.name, "distance_mm": round(d, 4)}
                if d < margin_mm:
                    tilt_hits.append({"angle_deg": ang, "a": hp.name, "b": op.name, "distance_mm": round(d, 4)})
        ang += tilt_step_deg

    # 3. Pan sweep (0..360 deg) yoke+head vs fixed (excluding base/post/slip_ring/pan_home_sensor)
    pan_moving = [p for p in parts if p.group in ("yoke", "head") and p.name not in ("pan_flange", "pan_pulley_column", "pan_home_flag")]
    pan_obs = [p for p in parts if p.group == "fixed" and p.name not in ("pan_bearing_post", "slip_ring", "pan_home_sensor")]
    pan_min = float("inf")
    pan_worst = None
    pan_hits = []
    ang = 0.0
    while ang < 360.0 - 1e-9:
        for mp in pan_moving:
            moved = mp.solid.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), ang)
            for op in pan_obs:
                # Ignore yoke bridge seated right above pan_flange / base
                if mp.name in ("yoke_bridge", "yoke_arm_pos", "yoke_arm_neg") and op.name == "mover_base":
                    continue
                d = _min_dist_mm(moved, op.solid)
                if d < pan_min:
                    pan_min = d
                    pan_worst = {"angle_deg": ang, "a": mp.name, "b": op.name, "distance_mm": round(d, 4)}
                if d < margin_mm:
                    pan_hits.append({"angle_deg": ang, "a": mp.name, "b": op.name, "distance_mm": round(d, 4)})
        ang += pan_step_deg

    gate_pass = (
        len(static_clashes) == 0
        and tilt_min >= margin_mm
        and pan_min >= margin_mm
        and len(tilt_hits) == 0
        and len(pan_hits) == 0
    )
    return {
        "method": "Exact OCCT BRepExtrema_DistShapeShape static + discrete swept poses",
        "clear_margin_mm": margin_mm,
        "gate_pass": gate_pass,
        "static_clashes": static_clashes,
        "tilt_sweep": {
            "range_deg": [-135.0, 135.0],
            "step_deg": tilt_step_deg,
            "min_clearance_mm": round(tilt_min, 4) if tilt_min < float("inf") else None,
            "worst": tilt_worst,
            "hits_under_margin_count": len(tilt_hits),
        },
        "pan_sweep": {
            "range_deg": [0.0, 360.0],
            "step_deg": pan_step_deg,
            "min_clearance_mm": round(pan_min, 4) if pan_min < float("inf") else None,
            "worst": pan_worst,
            "hits_under_margin_count": len(pan_hits),
        },
        "tag": "C",
    }
