"""Baseline ED-01 Chassis parameterized for D-39 OPEN (round OD 120x10 vs square 150x150)."""

from __future__ import annotations

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


def build_ed01_chassis(
    spec: DeviceSpec,
    *,
    profile: str | None = None,
    trace: TraceRegistry | None = None,
) -> cq.Workplane:
    ch = spec.chassis
    prof = profile or ch.chassis_profile_default
    length = ch.length_mm.num  # 280.0 mm
    reg_od = ch.bulkhead_register_od_mm.num if ch.bulkhead_register_od_mm else 108.0
    z_trun = ch.yoke_trunnion_z_mm.num if ch.yoke_trunnion_z_mm else 140.0

    if trace is not None:
        trace.add("ED-01", "chassis_profile", prof, "variant", "T", "D-39 OPEN (round MAN p1 vs square BP p1)", "D-39")
        trace.add("ED-01", "length_mm", length, "mm", "S", "BP p1 / MAN p1")
        trace.add("ED-01", "trunnion_z_mm", z_trun, "mm", "S", "BP p1 Datum C / MAN p1 Op 30")

    if prof == "round_od120_wall10":
        od = ch.round_od_mm.num
        id_bore = 102.0  # MAN p1 Op 20 bored ID
        body = cq.Workplane("XY").circle(od / 2.0).circle(id_bore / 2.0).extrude(length)
        # End step registers ID 108 mm x 12 mm deep at both ends
        reg_front = cq.Workplane("XY").workplane(offset=length - 12.0).circle(reg_od / 2.0).extrude(13.0)
        reg_rear = cq.Workplane("XY").workplane(offset=-1.0).circle(reg_od / 2.0).extrude(13.0)
        body = body.cut(reg_front).cut(reg_rear)
        half_x = od / 2.0
    elif prof == "square_150x150":
        assert ch.square_size_mm is not None
        sq = ch.square_size_mm.num
        inner_sq = sq - 2.0 * 10.0  # representative 10 mm wall
        body = cq.Workplane("XY").rect(sq, sq).rect(inner_sq, inner_sq).extrude(length)
        half_x = sq / 2.0
    else:
        raise ValueError(f"Unknown D-39 chassis profile {prof!r}")

    # 2x side access hatch openings (D-43 ED-11 placeholders) on +/-Y walls centered at z=140 mm
    hatch_cut = (
        cq.Workplane("XZ")
        .workplane(offset=-(half_x + 20.0))
        .center(0.0, z_trun)
        .rect(70.0, 50.0)
        .extrude(2.0 * (half_x + 20.0))
    )
    body = body.cut(hatch_cut)

    # Trunnion bosses on +/-X walls at z=z_trun
    boss_h = 10.0
    for sign in (-1.0, 1.0):
        boss = (
            cq.Workplane("YZ")
            .workplane(offset=sign * half_x)
            .center(0.0, z_trun)
            .circle(18.0)
            .extrude(sign * boss_h)
        )
        body = body.union(boss)
        hole = (
            cq.Workplane("YZ")
            .workplane(offset=sign * (half_x - 10.0))
            .center(0.0, z_trun)
            .circle(10.0)
            .extrude(sign * (boss_h + 12.0))
        )
        body = body.cut(hole)

    return body
