"""Baseline ED-05 15-Tooth Club-Tooth Escape Wheel (D-10, D-42 crest clip)."""

from __future__ import annotations

import math

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


def build_ed05_escape_wheel(
    spec: DeviceSpec,
    *,
    clip_crest: bool | None = None,
    root_mode: str = "table_dia_5p40",
    trace: TraceRegistry | None = None,
) -> cq.Workplane:
    es = spec.escapement
    z = es.tooth_count.integer                  # 15
    outer_r = es.escape_wheel_od_mm.num / 2.0   # 7.40 mm (Dia 14.80)
    t = es.escape_wheel_thickness_mm.num        # 1.20 mm
    bore_d = es.escape_wheel_bore_mm.num        # 2.00 mm H6
    spoke_n = es.escape_wheel_spoke_count.integer
    spoke_d = es.escape_wheel_spoke_dia_mm.num
    spoke_pcd = es.escape_wheel_spoke_pcd_mm.num
    do_clip = es.escape_wheel_clip_crest if clip_crest is None else clip_crest

    if root_mode == "table_dia_5p40":
        root_r = es.escape_wheel_root_dia_mm.num / 2.0  # 2.70 mm
    elif root_mode == "openscad_r_5p40":
        root_r = es.escape_wheel_root_dia_mm.num        # 5.40 mm (BP p4 OpenSCAD conflict)
    else:
        raise ValueError(f"Unknown D-10 root_mode {root_mode!r}")

    if trace is not None:
        trace.add("ED-05", "tooth_count", z, "count", "S", "BP p3 ED-05 (Z=15)", "D-10")
        trace.add("ED-05", "od_mm", outer_r * 2.0, "mm", "S", "BP p3 ED-05 (Dia 14.80 mm)", "D-42")
        trace.add("ED-05", "root_r_mm", root_r, "mm", "S", f"D-10 root_mode={root_mode}", "D-10")
        trace.add("ED-05", "clip_crest_to_od", str(do_clip), "bool", "T", "D-42 clip [outer_r+0.15, 1.35] to 7.40 mm", "D-42")

    hub = cq.Workplane("XY").circle(root_r).extrude(t)

    def _clip_pt(x: float, y: float) -> tuple[float, float]:
        r = math.hypot(x, y)
        if do_clip and r > outer_r:
            s = outer_r / r
            return (x * s, y * s)
        return (x, y)

    # 15 club teeth matching BP p4 polygon coordinates (clipped to OD per D-42)
    raw_tooth = [
        (root_r - 0.2, 0.0),
        _clip_pt(outer_r, 0.85),
        _clip_pt(outer_r + 0.15, 1.35),
        (root_r - 0.2, 0.65),
    ]
    wheel = hub
    for i in range(z):
        ang = math.radians(i * (360.0 / z))
        c, s = math.cos(ang), math.sin(ang)
        pts = [(x * c - y * s, x * s + y * c) for x, y in raw_tooth]
        tooth = cq.Workplane("XY").polyline(pts).close().extrude(t)
        wheel = wheel.union(tooth)

    # Center press-fit bore (2.00 mm H6)
    wheel = wheel.cut(cq.Workplane("XY").workplane(offset=-1.0).circle(bore_d / 2.0).extrude(t + 2.0))

    # 5x lightening spokes (safe only when root_r > spoke_pcd/2 + spoke_d/2; kept clipped otherwise)
    if root_r > (spoke_pcd / 2.0 + spoke_d / 2.0 + 0.2):
        for s_i in range(spoke_n):
            ang = math.radians(s_i * (360.0 / spoke_n))
            sx = (spoke_pcd / 2.0) * math.cos(ang)
            sy = (spoke_pcd / 2.0) * math.sin(ang)
            wheel = wheel.cut(
                cq.Workplane("XY").workplane(offset=-1.0).center(sx, sy).circle(spoke_d / 2.0).extrude(t + 2.0)
            )
    return wheel
