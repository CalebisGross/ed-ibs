"""Baseline ED-04 Crossed-Flexure Balance Cage parameterized for D-08, D-04, D-09."""

from __future__ import annotations

import math

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


def build_ed04_flexure_cage(
    spec: DeviceSpec,
    *,
    variant: str = "working_56mm_bore",
    trace: TraceRegistry | None = None,
) -> cq.Workplane:
    fl = spec.flexure
    h = fl.ring_height_m.num * 1e3
    t_blade = fl.thickness_m.num * 1e3 if variant == "working_56mm_bore" else (fl.bp_thickness_m.num * 1e3 if fl.bp_thickness_m else 0.18)
    b_blade = fl.width_m.num * 1e3
    sep = fl.axial_separation_m.num * 1e3

    if variant == "working_56mm_bore":
        # Non-bore-blocking tangential crossed-flexure envelope around D-02 56 mm bore
        inner_id = spec.chassis.clear_bore_mm.num  # 56.0 mm clear
        inner_od = fl.ring_outer_radius_m.num * 2.0 * 1e3  # 72.0 mm ref ring OD
        outer_id = 90.0
        outer_od = 98.0
    elif variant == "bp_68_52":
        inner_id, inner_od, outer_id, outer_od = 47.05, 52.0, 62.0, 68.0
    elif variant == "man_85_30":
        inner_id, inner_od, outer_id, outer_od = 30.0, 52.0, 76.0, 85.0
    else:
        raise ValueError(f"Unknown D-08 ED-04 variant {variant!r}")

    if trace is not None:
        trace.add("ED-04", "variant", variant, "variant", "T", "D-08 parameterized envelope", "D-08")
        trace.add("ED-04", "blade_thickness_mm", t_blade, "mm", "T", "D-04 working 0.25 vs BP 0.18", "D-04")
        trace.add("ED-04", "hard_stop_gap_mm", fl.hard_stop_gap_m.num * 1e3, "mm", "T", "D-09 working 0.08 vs 0.05", "D-09")
        trace.add("ED-04", "clear_inner_id_mm", inner_id, "mm", "T", "Must preserve D-02 bore in working variant", "D-02")

    outer = cq.Workplane("XY").circle(outer_od / 2.0).circle(outer_id / 2.0).extrude(h)
    inner = cq.Workplane("XY").circle(inner_od / 2.0).circle(inner_id / 2.0).extrude(h)
    cage = outer.union(inner)

    # 4 radial spoke blades strictly BETWEEN inner_od and outer_id (never crossing clear bore!)
    r0 = inner_od / 2.0 - 0.3
    r1 = outer_id / 2.0 + 0.3
    span = r1 - r0
    r_mid = 0.5 * (r0 + r1)
    z_offsets = (h / 2.0 - sep / 2.0, h / 2.0 + sep / 2.0)
    for i, ang_deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        zc = z_offsets[i % 2]
        ang = math.radians(ang_deg)
        blade = (
            cq.Workplane("XY")
            .transformed(offset=(r_mid * math.cos(ang), r_mid * math.sin(ang), zc), rotate=(0.0, 0.0, ang_deg))
            .box(span, t_blade, b_blade, centered=(True, True, True))
        )
        cage = cage.union(blade)
    return cage
