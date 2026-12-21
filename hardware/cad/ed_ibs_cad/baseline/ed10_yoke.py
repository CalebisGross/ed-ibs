"""Baseline cut-part builders for ED-10 Yoke (6 mm side plates + D-41 20 mm top block)."""

from __future__ import annotations

from dataclasses import dataclass

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


@dataclass(frozen=True)
class Ed10Dims:
    inner_span_mm: float
    side_plate_t_mm: float
    side_width_mm: float
    side_height_mm: float
    trunnion_bore_dia_mm: float
    trunnion_from_bottom_mm: float
    top_block_t_mm: float
    top_block_width_mm: float
    top_block_depth_mm: float
    m12_tap_drill_mm: float
    m8_tap_drill_mm: float
    mount_hole_dia_mm: float
    mount_hole_offset_y_mm: float


def ed10_dims_from_spec(spec: DeviceSpec, trace: TraceRegistry | None = None) -> Ed10Dims:
    ch = spec.chassis
    assert ch.yoke_inner_span_mm and ch.yoke_side_plate_mm and ch.yoke_top_block_mm and ch.yoke_trunnion_bore_mm
    d = Ed10Dims(
        inner_span_mm=ch.yoke_inner_span_mm.num,
        side_plate_t_mm=ch.yoke_side_plate_mm.num,
        side_width_mm=50.0,
        side_height_mm=160.0,
        trunnion_bore_dia_mm=ch.yoke_trunnion_bore_mm.num,
        trunnion_from_bottom_mm=30.0,
        top_block_t_mm=ch.yoke_top_block_mm.num,
        top_block_width_mm=ch.yoke_inner_span_mm.num + 2.0 * ch.yoke_side_plate_mm.num,
        top_block_depth_mm=50.0,
        m12_tap_drill_mm=10.2,  # M12 x 1.75 6H tap drill
        m8_tap_drill_mm=6.8,    # M8 x 1.25 6H tap drill for DIN 582 eye nut
        mount_hole_dia_mm=6.6,  # M6 clearance
        mount_hole_offset_y_mm=14.0,
    )
    if trace is not None:
        trace.add("ED-10", "inner_span_mm", d.inner_span_mm, "mm", "S", "MAN p8 Op 10; BP p1 Datum C", "D-41")
        trace.add("ED-10", "side_plate_t_mm", d.side_plate_t_mm, "mm", "S", "BP p2; MAN p7-p8 (0.25 in stock note)", "D-41")
        trace.add("ED-10", "side_width_mm", d.side_width_mm, "mm", "T", "Derived cut-part pilot width", "D-41")
        trace.add("ED-10", "side_height_mm", d.side_height_mm, "mm", "T", "Clears 120 OD / 150 sq half-height + margin", "D-41")
        trace.add("ED-10", "trunnion_bore_dia_mm", d.trunnion_bore_dia_mm, "mm", "S", "MAN p8 Op 20 (Dia 20.00 H7)", "D-41")
        trace.add("ED-10", "top_block_t_mm", d.top_block_t_mm, "mm", "S", "MAN p7-p8 (0.75 in stock note)", "D-41")
        trace.add("ED-10", "top_block_width_mm", d.top_block_width_mm, "mm", "C", "inner_span + 2*side_plate_t", "D-41")
        trace.add("ED-10", "m12_tap_drill_mm", d.m12_tap_drill_mm, "mm", "S", "MAN p8 Op 20 M12x1.75 6H Doughty clamp", "D-41")
        trace.add("ED-10", "m8_tap_drill_mm", d.m8_tap_drill_mm, "mm", "S", "MAN p15 DIN 582 M8 safety eye nut", "D-41")
    return d


def build_ed10_side_arm(dims: Ed10Dims) -> cq.Workplane:
    """Flat 6.00 mm side plate lying on Z=[0, t] (clean waterjet/DXF + parity geometry).

    Profile: rectangle [0..side_height] x [-side_width/2..+side_width/2] extruded
    along +Z by side_plate_t_mm, with Dia 20.00 mm H7 trunnion bore at
    (x=trunnion_from_bottom, y=0) and 2x M6 top-block mounting holes near top edge.
    """
    h = dims.side_height_mm
    w = dims.side_width_mm
    t = dims.side_plate_t_mm
    cx = dims.trunnion_from_bottom_mm
    mx = h - dims.top_block_t_mm / 2.0

    part = (
        cq.Workplane("XY")
        .center(h / 2.0, 0.0)
        .rect(h, w)
        .extrude(t)
    )
    # Through holes (explicit cylinders for clean parity across CadQuery and SolidCraft)
    trunnion_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(cx, 0.0)
        .circle(dims.trunnion_bore_dia_mm / 2.0)
        .extrude(t + 2.0)
    )
    part = part.cut(trunnion_cut)
    for sy in (-dims.mount_hole_offset_y_mm, dims.mount_hole_offset_y_mm):
        m_cut = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(mx, sy)
            .circle(dims.mount_hole_dia_mm / 2.0)
            .extrude(t + 2.0)
        )
        part = part.cut(m_cut)
    return part


def build_ed10_top_block(dims: Ed10Dims) -> cq.Workplane:
    """D-41 WORKING 20.00 mm top mounting block lying on Z=[0, top_block_t].

    Centered at X=0, Y=0, extruded +Z by 20.00 mm:
    - Central M12x1.75 tap drill (Dia 10.2 mm) at (0, 0)
    - Secondary M8 tap drill (Dia 6.8 mm) at (42, 0) for safety eye nut
    - 4x M6 clearance holes at (+/- (inner_span/2 - 14), +/- 14) for gusset/bracket bolts
    """
    bw = dims.top_block_width_mm
    bd = dims.top_block_depth_mm
    bt = dims.top_block_t_mm

    part = cq.Workplane("XY").rect(bw, bd).extrude(bt)
    holes = [
        (0.0, 0.0, dims.m12_tap_drill_mm),
        (42.0, 0.0, dims.m8_tap_drill_mm),
        (-(dims.inner_span_mm / 2.0 - 14.0), -dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
        (-(dims.inner_span_mm / 2.0 - 14.0), dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
        (dims.inner_span_mm / 2.0 - 14.0, -dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
        (dims.inner_span_mm / 2.0 - 14.0, dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
    ]
    for hx, hy, hd in holes:
        cut = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(hx, hy)
            .circle(hd / 2.0)
            .extrude(bt + 2.0)
        )
        part = part.cut(cut)
    return part


def build_ed10_assembly(spec: DeviceSpec, trace: TraceRegistry | None = None) -> dict[str, cq.Workplane]:
    """Assemble ED-10 around Datum C (trunnion axis along X at Z=yoke_trunnion_z_mm)."""
    dims = ed10_dims_from_spec(spec, trace)
    z_trun = spec.chassis.yoke_trunnion_z_mm.num if spec.chassis.yoke_trunnion_z_mm else 140.0
    arm_flat = build_ed10_side_arm(dims)
    block_flat = build_ed10_top_block(dims)

    # Rotate side arms upright: local (x, y, z) -> global (z, x, y)
    # Bounds: X in [0, 6], Y in [0, 160], Z in [-25, 25], trunnion bore at Y = 30.
    arm_upright = arm_flat.rotate((0, 0, 0), (0, 0, 1), 90.0).rotate((0, 0, 0), (0, 1, 0), 90.0)
    arm_pos = arm_upright.translate(
        (dims.inner_span_mm / 2.0, -dims.trunnion_from_bottom_mm, z_trun)
    )
    arm_neg = arm_upright.translate(
        (-(dims.inner_span_mm / 2.0 + dims.side_plate_t_mm), -dims.trunnion_from_bottom_mm, z_trun)
    )
    # Place D-41 top block above the two side arms cleanly (Y in [130, 150], M12 bore along +Y)
    top_block = block_flat.rotate((0, 0, 0), (1, 0, 0), -90.0).translate(
        (0.0, dims.side_height_mm - dims.trunnion_from_bottom_mm, z_trun)
    )

    return {
        "ed10_side_arm_flat": arm_flat,
        "ed10_top_block_flat": block_flat,
        "ed10_arm_pos": arm_pos,
        "ed10_arm_neg": arm_neg,
        "ed10_top_block": top_block,
    }
