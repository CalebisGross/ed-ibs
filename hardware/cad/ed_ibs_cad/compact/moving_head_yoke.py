"""Compact moving-head pan/tilt yoke (Run 6) parameterized from DeviceSpec('compact-laser-38')."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


@dataclass(frozen=True)
class MoverPart:
    name: str
    kind: str
    group: str  # "fixed" | "yoke" | "head"
    solid: cq.Workplane


def _box(sx: float, sy: float, sz: float, cx: float, cy: float, cz: float) -> cq.Workplane:
    return cq.Workplane("XY").transformed(offset=(cx, cy, cz)).box(sx, sy, sz, centered=(True, True, True))


def _cyl(d: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2.0).extrude(h)


def _tube(od: float, id_: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(x, y)
        .circle(od / 2.0)
        .circle(id_ / 2.0)
        .extrude(h)
    )


def build_moving_head_yoke(
    spec: DeviceSpec,
    trace: TraceRegistry | None = None,
) -> tuple[list[MoverPart], dict[str, Any]]:
    assert spec.mover is not None and spec.mover.enabled
    mv = spec.mover
    head_od = spec.chassis.round_od_mm.num
    head_len = spec.chassis.length_mm.num
    margin = mv.clear_margin_mm.num

    # Lumped CM from DeviceSpec mass_lumps_g_at_z_mm
    lumps = mv.mass_lumps_g_at_z_mm
    m_sum = sum(m for _, m, _ in lumps)
    cm_from_rear = sum(m * z for _, m, z in lumps) / m_sum
    z_rear = -cm_from_rear
    z_front = head_len - cm_from_rear
    r_od = head_od / 2.0
    sweep_r_360 = max(math.hypot(abs(z_rear), r_od), math.hypot(abs(z_front), r_od))
    drop = 0.0
    for th_deg in range(-135, 136):
        th = math.radians(th_deg)
        c, s = math.cos(th), math.sin(th)
        for z_end in (z_rear, z_front):
            for y_end in (-r_od, r_od):
                drop = max(drop, -(y_end * s + z_end * c))
    tilt_above_bridge = drop + margin

    yoke_in = mv.yoke_inside_mm.num
    arm_idler_t = mv.arm_idler_t_mm.num
    arm_drive_t = mv.arm_drive_t_mm.num
    bridge_h = mv.bridge_h_mm.num
    bridge_d = mv.bridge_depth_mm.num
    base_xy = mv.base_xy_mm.num
    base_z = mv.base_z_mm.num
    n14 = mv.pan_motor_size_mm.num
    n14_l = mv.pan_motor_len_mm.num
    n11 = mv.tilt_motor_size_mm.num
    n11_l = mv.tilt_motor_len_mm.num
    slip_od = mv.slip_ring_od_mm.num
    slip_l = mv.slip_ring_len_mm.num

    z_deck = base_z
    pan_flange_h = 8.0
    z_bridge_bot = z_deck + pan_flange_h
    z_bridge_top = z_bridge_bot + bridge_h
    z_tilt = z_bridge_top + tilt_above_bridge
    z_head0 = z_tilt - cm_from_rear
    z_head1 = z_head0 + head_len

    if trace is not None:
        trace.add("MOVER", "head_od_mm", head_od, "mm", "S", "DeviceSpec compact-laser-38", "D-N14")
        trace.add("MOVER", "yoke_inside_mm", yoke_in, "mm", "T", "PAN-TILT.md Run 6", "D-N14")
        trace.add("MOVER", "cm_from_rear_mm", round(cm_from_rear, 3), "mm", "C", "Lumped mass CM", "D-N14")
        trace.add("MOVER", "tilt_above_bridge_mm", round(tilt_above_bridge, 3), "mm", "C", "270 deg drop + 3 mm gate", "D-N14")
        trace.add("MOVER", "clear_margin_mm", margin, "mm", "T", "Swept clearance gate >= 3 mm", "D-N14")

    parts: list[MoverPart] = []

    # Fixed base plate (pan axis hole clears slip ring + hollow post)
    base = (
        cq.Workplane("XY")
        .rect(base_xy, base_xy)
        .extrude(base_z)
        .cut(cq.Workplane("XY").workplane(offset=-1.0).circle(11.0).extrude(base_z + 2.0))
    )
    parts.append(MoverPart("mover_base", "custom", "fixed", base))
    parts.append(MoverPart("pan_bearing_post", "custom", "fixed", _tube(22.0, 14.0, 26.0, -26.0)))
    parts.append(MoverPart("slip_ring", "catalog", "fixed", _cyl(slip_od, slip_l, -slip_l - 2.0)))

    # Pan NEMA14 motor vertical UNDER fixed base plate (clear of yoke pan sweep and belt pulleys)
    pan_x = 32.0
    parts.append(MoverPart("pan_motor_NEMA14", "catalog", "fixed", _box(n14, n14, n14_l, pan_x, 0.0, -12.0 - n14_l / 2.0)))
    parts.append(MoverPart("pan_pulley_motor", "catalog", "fixed", _cyl(10.0, 8.0, -10.0, pan_x, 0.0)))
    parts.append(MoverPart("pan_pulley_column", "catalog", "yoke", _tube(36.0, 14.5, 8.0, -10.0)))

    # Rotating yoke fork (pan flange + bridge + idler arm + drive arm)
    parts.append(MoverPart("pan_flange", "custom", "yoke", _tube(46.0, 14.5, pan_flange_h, z_deck)))
    bridge_w = yoke_in + arm_idler_t + arm_drive_t
    bridge_cx = (arm_drive_t - arm_idler_t) / 2.0
    bridge = _box(bridge_w, bridge_d, bridge_h, bridge_cx, 0.0, z_bridge_bot + bridge_h / 2.0).cut(
        _cyl(8.0, bridge_h + 2.0, z_bridge_bot - 1.0)
    )
    parts.append(MoverPart("yoke_bridge", "custom", "yoke", bridge))
    arm_h = z_tilt + 14.0 - z_bridge_top
    arm_zc = z_bridge_top + arm_h / 2.0
    arm_neg_x = -(yoke_in / 2.0 + arm_idler_t / 2.0)
    arm_pos_x = yoke_in / 2.0 + arm_drive_t / 2.0
    arm_neg_bore = (
        cq.Workplane("YZ")
        .workplane(offset=-(yoke_in / 2.0 + arm_idler_t + 1.0))
        .center(0.0, z_tilt)
        .circle(4.0)
        .extrude(arm_idler_t + 2.0)
    )
    arm_pos_bore = (
        cq.Workplane("YZ")
        .workplane(offset=yoke_in / 2.0 - 1.0)
        .center(0.0, z_tilt)
        .circle(4.0)
        .extrude(arm_drive_t + 2.0)
    )
    parts.append(MoverPart("yoke_arm_neg", "custom", "yoke", _box(arm_idler_t, bridge_d, arm_h, arm_neg_x, 0.0, arm_zc).cut(arm_neg_bore)))
    parts.append(MoverPart("yoke_arm_pos", "custom", "yoke", _box(arm_drive_t, bridge_d, arm_h, arm_pos_x, 0.0, arm_zc).cut(arm_pos_bore)))

    # Tilt shaft & outboard GT2 5:1 pulleys + NEMA11 on drive arm face
    shaft_len = yoke_in + arm_idler_t + arm_drive_t + 14.0
    tilt_shaft = (
        cq.Workplane("YZ")
        .workplane(offset=-(yoke_in / 2.0 + arm_idler_t + 4.0))
        .center(0.0, z_tilt)
        .circle(4.0)
        .extrude(shaft_len)
    )
    parts.append(MoverPart("tilt_shaft", "catalog", "yoke", tilt_shaft))
    pulley_x0 = yoke_in / 2.0 + arm_drive_t + 2.0
    tilt_pulley_shaft = (
        cq.Workplane("YZ")
        .workplane(offset=pulley_x0)
        .center(0.0, z_tilt)
        .circle(18.0)
        .extrude(8.0)
    )
    parts.append(MoverPart("tilt_pulley_shaft", "catalog", "yoke", tilt_pulley_shaft))
    z_tilt_mot = z_tilt - 36.0
    tilt_pulley_mot = (
        cq.Workplane("YZ")
        .workplane(offset=pulley_x0)
        .center(0.0, z_tilt_mot)
        .circle(5.0)
        .extrude(8.0)
    )
    parts.append(MoverPart("tilt_pulley_motor", "catalog", "yoke", tilt_pulley_mot))
    parts.append(
        MoverPart(
            "tilt_motor_NEMA11",
            "catalog",
            "yoke",
            _box(n11_l, n11, n11, pulley_x0 + 8.5 + n11_l / 2.0, 0.0, z_tilt_mot),
        )
    )

    # Stage-aware sensors (D-N17): 2x Omron EE-SX672A + flags + ST LSM6DSO IMU under base
    parts.append(MoverPart("pan_home_sensor", "catalog", "fixed", _box(12.0, 12.0, 12.0, -22.0, 24.0, -7.0)))
    parts.append(MoverPart("pan_home_flag", "study", "yoke", _box(1.5, 8.0, 14.0, -22.0, 24.0, z_deck + 7.0)))
    parts.append(MoverPart("tilt_home_sensor", "catalog", "yoke", _box(12.0, 12.0, 12.0, pulley_x0 + 16.0, 20.0, z_tilt)))
    parts.append(MoverPart("tilt_home_flag", "study", "yoke", _box(2.0, 8.0, 6.0, pulley_x0 + 9.0, 20.0, z_tilt)))
    parts.append(MoverPart("imu_breakout", "catalog", "fixed", _box(25.0, 18.0, 3.0, -32.0, -24.0, -n14_l - 2.0)))

    # Head envelope (pivots about tilt axis along X at (0, 0, z_tilt))
    parts.append(MoverPart("head_envelope", "study", "head", _cyl(head_od, head_len, z_head0)))

    layout = {
        "z_deck": z_deck,
        "z_bridge_top": z_bridge_top,
        "z_tilt": z_tilt,
        "z_head0": z_head0,
        "z_head1": z_head1,
        "cm_from_rear_mm": round(cm_from_rear, 3),
        "cm_offset_from_mid_mm": round(cm_from_rear - head_len / 2.0, 3),
        "sweep_r_360_mm": round(sweep_r_360, 3),
        "tilt_drop_270_mm": round(drop, 3),
        "tilt_above_bridge_mm": round(tilt_above_bridge, 3),
        "clear_margin_mm": margin,
        "yoke_inside_mm": yoke_in,
        "base_xy_mm": base_xy,
    }
    return parts, layout
