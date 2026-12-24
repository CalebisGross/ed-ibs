"""Baseline cut-part builder for ED-03 Remontoire & Gear Sub-Plate (D-11, D-40).

Cleanly parameterizes:
- D-40 pocket count: 4 (BP exact coords) | 7 (MAN) | 10 (BOM HR-02 qty)
- D-40 pocket diameter: Dia 7.00 mm H7 x 3.00 mm deep (rejecting MAN 10.00 mm)
- D-11 outward relocation: places arbor pockets outside r=42.5 mm (85 mm bearing housing)
  when outward_relocate=True.
"""

from __future__ import annotations

import math

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry

# Exact BP p3 arbor pocket coordinates (mm)
BP_ARBOR_COORDS_4: list[tuple[str, float, float]] = [
    ("winding_drive", -38.5, 0.0),
    ("remontoire_barrel", -22.0, 28.0),
    ("intermediate_pinion", 0.0, 36.0),
    ("escape_wheel", 24.5, 26.0),
]


def _pocket_coords(pocket_count: int, outward_relocate: bool) -> list[tuple[str, float, float]]:
    if pocket_count not in (4, 7, 10):
        raise ValueError(f"ED-03 D-40 pocket_count must be 4, 7, or 10; got {pocket_count}")
    if not outward_relocate:
        coords = list(BP_ARBOR_COORDS_4)
        if pocket_count >= 7:
            coords.extend([
                ("aux_5", 38.5, 0.0),
                ("aux_6", -22.0, -28.0),
                ("aux_7", 24.5, -26.0),
            ])
        if pocket_count == 10:
            coords.extend([
                ("aux_8", 0.0, -36.0),
                ("aux_9", -32.0, 18.0),
                ("aux_10", 32.0, 18.0),
            ])
        return coords

    # Outward-relocated ring clear of 85 mm bearing housing (r=42.5 mm + 5.5 mm wall = r=48 mm)
    r_out = 50.0
    names = [
        "winding_drive", "remontoire_barrel", "intermediate_pinion", "escape_wheel",
        "aux_5", "aux_6", "aux_7", "aux_8", "aux_9", "aux_10",
    ]
    out = []
    for i in range(pocket_count):
        ang = math.radians(180.0 - i * (360.0 / pocket_count))
        out.append((names[i], r_out * math.cos(ang), r_out * math.sin(ang)))
    return out


def build_ed03_subplate(
    spec: DeviceSpec,
    *,
    pocket_count: int | None = None,
    outward_relocate: bool = True,
    trim_to_round_od_mm: float | None = None,
    trace: TraceRegistry | None = None,
) -> cq.Workplane:
    ch = spec.chassis
    assert (
        ch.subplate_size_mm
        and ch.subplate_thickness_mm
        and ch.subplate_pocket_dia_mm
        and ch.subplate_pocket_depth_mm
        and ch.subplate_pocket_count_default
    )
    size = ch.subplate_size_mm.num
    t = ch.subplate_thickness_mm.num
    pocket_d = ch.subplate_pocket_dia_mm.num       # 7.00 mm H7 [D-40]
    pocket_depth = ch.subplate_pocket_depth_mm.num # 3.00 mm
    count = pocket_count if pocket_count is not None else ch.subplate_pocket_count_default.integer
    center_bore = ch.carrier_bearing_od_mm.num if outward_relocate else 47.0

    if trace is not None:
        trace.add("ED-03", "blank_size_mm", size, "mm", "S", "BP p3 / MAN p3 (130x130x8 plate)", "D-11")
        trace.add("ED-03", "thickness_mm", t, "mm", "S", "BP p3 / MAN p3")
        trace.add("ED-03", "pocket_dia_mm", pocket_d, "mm", "S", "BP p2-p3 HR-02 (7.00 H7)", "D-40")
        trace.add("ED-03", "pocket_depth_mm", pocket_depth, "mm", "S", "BP p3", "D-40")
        trace.add("ED-03", "pocket_count", count, "count", "T", "D-40 parameterized 4 (BP) | 7 (MAN) | 10 (BOM)", "D-40")
        trace.add("ED-03", "outward_relocate", str(outward_relocate), "bool", "T", "D-11 clear of 85 mm bearing housing", "D-11")

    if trim_to_round_od_mm is not None:
        plate = cq.Workplane("XY").circle(trim_to_round_od_mm / 2.0).circle(center_bore / 2.0).extrude(t)
        dowel_xy = []
    else:
        plate = cq.Workplane("XY").rect(size, size).extrude(t)
        plate = plate.cut(cq.Workplane("XY").workplane(offset=-1.0).circle(center_bore / 2.0).extrude(t + 2.0))
        dowel_xy = [(-55.0, -55.0), (55.0, -55.0), (55.0, 55.0), (-55.0, 55.0)]

    # D-40 H7 bearing pockets (blind pockets from top face Z=t down pocket_depth)
    for _, px, py in _pocket_coords(count, outward_relocate):
        plate = plate.cut(
            cq.Workplane("XY")
            .workplane(offset=t - pocket_depth)
            .center(px, py)
            .circle(pocket_d / 2.0)
            .extrude(pocket_depth + 1.0)
        )

    # Pallet fork pivot pocket (Dia 4.00 H7 x 2.50 mm deep)
    if not outward_relocate:
        plate = plate.cut(
            cq.Workplane("XY")
            .workplane(offset=t - 2.5)
            .center(34.0, 12.0)
            .circle(2.0)
            .extrude(3.5)
        )

    # 4x Dia 3.00 H7 through alignment dowels at (+/-55, +/-55)
    for dx, dy in dowel_xy:
        plate = plate.cut(
            cq.Workplane("XY").workplane(offset=-1.0).center(dx, dy).circle(1.5).extrude(t + 2.0)
        )
    return plate
