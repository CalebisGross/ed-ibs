"""Baseline cut-part builders for ED-02 Front & Rear Bulkheads (MAN p2, BP p1-p2)."""

from __future__ import annotations

import math

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


def build_ed02_bulkheads(spec: DeviceSpec, trace: TraceRegistry | None = None) -> dict[str, cq.Workplane]:
    ch = spec.chassis
    assert ch.bulkhead_register_od_mm and ch.bulkhead_thickness_mm
    od = ch.bulkhead_register_od_mm.num  # 108.0 mm f7 register
    t = ch.bulkhead_thickness_mm.num     # 12.0 mm ground from 15 mm plate
    bore_clear = ch.clear_bore_mm.num    # 56.0 mm working clear bore
    m78_minor = 77.25                    # M78 x 0.75 internal minor dia [S MAN p2]
    dowel_dia = 3.0                      # Dia 3.00 H7 [S MAN p2]
    dowel_r = 46.2                       # centered between M78 minor R=38.625 and OD R=54.0 [T]

    if trace is not None:
        trace.add("ED-02", "register_od_mm", od, "mm", "S", "MAN p2 Op 20 (108.00 mm f7)")
        trace.add("ED-02", "thickness_mm", t, "mm", "S", "MAN p2 Op 10 (12.00 mm ground from 15 mm)")
        trace.add("ED-02", "front_m78_bore_mm", m78_minor, "mm", "S", "MAN p2 Op 20 (M78x0.75 6H)")
        trace.add("ED-02", "rear_clear_bore_mm", bore_clear, "mm", "T", "D-02 working clear bore", "D-02")
        trace.add("ED-02", "dowel_dia_mm", dowel_dia, "mm", "S", "MAN p2 Op 20 (2x Dia 3.00 H7)")

    # Front bulkhead (ED-02-100): M78x0.75 cell bore + 2x dowels + 6x M3 perimeter mount holes
    front = cq.Workplane("XY").circle(od / 2.0).circle(m78_minor / 2.0).extrude(t)
    for ang_deg in (0.0, 180.0):
        ax = dowel_r * math.cos(math.radians(ang_deg))
        ay = dowel_r * math.sin(math.radians(ang_deg))
        front = front.cut(
            cq.Workplane("XY").workplane(offset=-1.0).center(ax, ay).circle(dowel_dia / 2.0).extrude(t + 2.0)
        )
    for i in range(6):
        ang = math.radians(30.0 + i * 60.0)
        front = front.cut(
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(46.2 * math.cos(ang), 46.2 * math.sin(ang))
            .circle(1.7)
            .extrude(t + 2.0)
        )

    # Rear bulkhead (ED-02-200): 56 mm bore (working D-02) + 4x M3 COB mount + M8 eye-nut hole + 2x dowels
    rear = cq.Workplane("XY").circle(od / 2.0).circle(bore_clear / 2.0).extrude(t)
    for ang_deg in (0.0, 180.0):
        ax = dowel_r * math.cos(math.radians(ang_deg))
        ay = dowel_r * math.sin(math.radians(ang_deg))
        rear = rear.cut(
            cq.Workplane("XY").workplane(offset=-1.0).center(ax, ay).circle(dowel_dia / 2.0).extrude(t + 2.0)
        )
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        ang = math.radians(ang_deg)
        rear = rear.cut(
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(38.0 * math.cos(ang), 38.0 * math.sin(ang))
            .circle(1.7)
            .extrude(t + 2.0)
        )
    # Safety eye-nut tap drill (M8 -> 6.8 mm) on upper rim [S BP p2 FAST-02]
    rear = rear.cut(
        cq.Workplane("XY").workplane(offset=-1.0).center(0.0, 44.0).circle(3.4).extrude(t + 2.0)
    )

    return {
        "ed02_front_bulkhead": front,
        "ed02_rear_bulkhead": rear,
    }
