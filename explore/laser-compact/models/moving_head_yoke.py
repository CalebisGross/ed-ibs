"""
Compact moving-head yoke around the laser head (CadQuery) [modeled]. Run 6.

Design vs Run 5 (which wasted volume and had swept clashes):
- Pan motor vertical UNDER the fixed base plate (inside XY footprint, clear of yoke sweep).
- Tilt motor on the outer face of one yoke arm (28 mm outboard, not past a 160 mm plate).
- Fork inside width just clears the 38.1 mm head; bridge set below head tilt sweep.
- Single-arm option considered; dual fork kept for bearing stiffness on the oscillator.

Catalog dims:
- Head OD 38.1 x 110 mm [T pass 3]
- Pan NEMA14 35 x 35 x 55.5 (Moons AM14HS50A0 class) [S]
- Tilt NEMA11 28 x 28 x 51 (Moons AM11HS5008 class) [S]
- Slip ring capsule OD 12.5 x L 25 (Orbex 312M2 / SenRing SNM012 class) [S]
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq
from cadquery import exporters

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "models" / "generated"
PARTS = OUT / "parts" / "mover"  # keep head parts in generated/parts untouched
OUT.mkdir(parents=True, exist_ok=True)
PARTS.mkdir(parents=True, exist_ok=True)

HEAD_OD = 38.10
HEAD_LEN = 110.0
HEAD_HALF = HEAD_LEN / 2.0

# Geometric mid sweep (symmetric head). Actual CM-shifted sweep is computed in build_parts.
SWEEP_R_MID = math.hypot(HEAD_HALF, HEAD_OD / 2.0)  # ~58.21 mm [C]
CLEAR_MARGIN_MM = 3.0  # swept-volume gate [T]

RADIAL_CLEAR = 3.0
BOSS = 4.0
YOKE_INSIDE = HEAD_OD + 2 * RADIAL_CLEAR + 2 * BOSS  # 52.1
YOKE_INSIDE = 52.0
ARM_IDLER_T = 8.0
ARM_DRIVE_T = 10.0
BRIDGE_H = 10.0
BRIDGE_DEPTH = 16.0

BASE_XY = 100.0
BASE_Z = 10.0  # thin deck; pan motor hangs underneath

NEMA14 = 35.0
NEMA14_L = 55.5
NEMA11 = 28.0
NEMA11_L = 51.0

SLIP_OD = 12.5
SLIP_L = 25.0

PAN_SHAFT_OD = 22.0
PAN_SHAFT_ID = 14.0
PAN_FLANGE_H = 8.0

TILT_SHAFT_D = 8.0
PULLEY_LOAD_OD = 36.0
PULLEY_MOT_OD = 10.0
PULLEY_H = 8.0


@dataclass
class Part:
    name: str
    kind: str
    color: tuple[float, float, float]
    note: str
    solid: object
    group: str  # fixed | yoke | head


def _box(sx, sy, sz, cx, cy, cz) -> cq.Workplane:
    return cq.Workplane("XY").transformed(offset=(cx, cy, cz)).box(sx, sy, sz, centered=(True, True, True))


def _cyl(d, h, z0, x=0.0, y=0.0) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(h)


def _tube(od, id_, h, z0, x=0.0, y=0.0) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(x, y)
        .circle(od / 2)
        .circle(id_ / 2)
        .extrude(h)
    )


def predicted_head_cm_mm() -> dict:
    """Lumped mass CM along head axis (z=0 at laser/rear end) [A/C]."""
    lumps = [
        ("chassis_Al", 43.0, 55.0),
        ("CPS635", 60.0, 24.0),
        ("CPS520", 60.0, 24.0),
        ("CPS450", 60.0, 24.0),
        ("combiner", 25.0, 50.0),
        ("dove_carrier_brg", 35.0, 72.0),
        ("balance_flex", 18.0, 86.0),
        ("escapement", 8.0, 78.0),
        ("exit_window", 6.0, 105.0),
        ("lead_bundle", 12.0, 10.0),
    ]
    m_sum = sum(m for _, m, _ in lumps)
    z_cm = sum(m * z for _, m, z in lumps) / m_sum
    mid = HEAD_HALF
    return {
        "method": "lumped packaging masses [A]; not weighed",
        "masses_g": {n: m for n, m, _ in lumps},
        "total_mass_g": round(m_sum, 2),
        "cm_from_rear_mm": round(z_cm, 3),
        "geometric_mid_mm": mid,
        "cm_offset_from_mid_mm": round(z_cm - mid, 3),
        "electronics": "remote brick excluded from head CM",
    }


def build_parts() -> list[Part]:
    parts: list[Part] = []
    cm = predicted_head_cm_mm()
    cm_from_rear = cm["cm_from_rear_mm"]
    # Swept clearance about predicted CM [C]
    # Full 360 sphere radius (for pan XY floor when head is horizontal):
    r_od = HEAD_OD / 2.0
    z_rear = -cm_from_rear
    z_front = HEAD_LEN - cm_from_rear
    sweep_r_360 = max(math.hypot(abs(z_rear), r_od), math.hypot(abs(z_front), r_od))
    # Product tilt is ±135 deg (270 total). Worst corner drop toward bridge [C]:
    drop = 0.0
    for th_deg in range(-135, 136, 1):
        th = math.radians(th_deg)
        s, c = math.sin(th), math.cos(th)
        for z_loc in (z_rear, z_front):
            for y_loc in (-r_od, 0.0, r_od):
                z_rel = y_loc * s + z_loc * c
                drop = max(drop, -z_rel)
    tilt_above_bridge = drop + CLEAR_MARGIN_MM
    sweep_r = sweep_r_360  # used for pan XY envelope floor

    # z=0 at deck underside; deck top at BASE_Z. Pan motor from z=-NEMA14_L to 0.
    z_deck = BASE_Z
    z_bridge_top = z_deck + BRIDGE_H
    z_tilt = z_bridge_top + tilt_above_bridge
    z_head0 = z_tilt - cm_from_rear
    z_head1 = z_head0 + HEAD_LEN

    # Fixed base plate
    parts.append(
        Part(
            "mover_base",
            "study",
            (0.22, 0.24, 0.28),
            f"Fixed base plate {BASE_XY}x{BASE_XY}x{BASE_Z} mm [T]",
            _box(BASE_XY, BASE_XY, BASE_Z, 0, 0, BASE_Z / 2),
            "fixed",
        )
    )

    # Pan motor under base, offset in-footprint, shaft up via belt to center hollow shaft
    pan_x = 30.0
    parts.append(
        Part(
            "pan_motor_NEMA14",
            "catalog",
            (0.15, 0.45, 0.75),
            "Moons AM14HS50A0-class NEMA14 under base, inside footprint [S]",
            _box(NEMA14, NEMA14, NEMA14_L, pan_x, 0.0, -NEMA14_L / 2),
            "fixed",
        )
    )
    parts.append(
        Part(
            "pan_pulley_motor",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 16T on pan motor under deck [T]",
            _cyl(PULLEY_MOT_OD, PULLEY_H, -PULLEY_H - 1.0, pan_x, 0.0),
            "fixed",
        )
    )
    parts.append(
        Part(
            "pan_bearing_post",
            "study",
            (0.40, 0.42, 0.45),
            "Fixed hollow post / pan bearing seat [T]",
            _tube(PAN_SHAFT_OD + 6.0, PAN_SHAFT_ID, BASE_Z + 4.0, -2.0),
            "fixed",
        )
    )
    parts.append(
        Part(
            "slip_ring",
            "catalog",
            (0.75, 0.55, 0.15),
            "Capsule slip ring OD12.5 x 25 [S]",
            _cyl(SLIP_OD, min(SLIP_L, BASE_Z + 2.0), 1.0),
            "fixed",
        )
    )

    # Rotating flange + under-deck driven pulley (yoke group; pans)
    parts.append(
        Part(
            "pan_flange",
            "study",
            (0.35, 0.38, 0.42),
            "Rotating pan flange [T]",
            _tube(40.0, PAN_SHAFT_ID, PAN_FLANGE_H, z_deck),
            "yoke",
        )
    )
    parts.append(
        Part(
            "pan_pulley_column",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 80T under deck on pan shaft [T]",
            _tube(PULLEY_LOAD_OD, PAN_SHAFT_OD - 2.0, PULLEY_H, -PULLEY_H - 1.0),
            "yoke",
        )
    )

    arm_x_idler = -(YOKE_INSIDE / 2 + ARM_IDLER_T / 2)
    arm_x_drive = +(YOKE_INSIDE / 2 + ARM_DRIVE_T / 2)
    arm_h = (z_tilt + 14.0) - z_deck
    arm_cz = z_deck + arm_h / 2

    parts.append(
        Part(
            "yoke_arm_neg",
            "study",
            (0.30, 0.32, 0.36),
            "Idler yoke arm [T]",
            _box(ARM_IDLER_T, 12.0, arm_h, arm_x_idler, 0.0, arm_cz),
            "yoke",
        )
    )
    parts.append(
        Part(
            "yoke_arm_pos",
            "study",
            (0.30, 0.32, 0.36),
            "Drive yoke arm [T]",
            _box(ARM_DRIVE_T, 12.0, arm_h, arm_x_drive, 0.0, arm_cz),
            "yoke",
        )
    )
    parts.append(
        Part(
            "yoke_bridge",
            "study",
            (0.30, 0.32, 0.36),
            f"Yoke bridge; axis {tilt_above_bridge:.2f} mm above top [C]",
            _box(
                YOKE_INSIDE + ARM_IDLER_T + ARM_DRIVE_T,
                BRIDGE_DEPTH,
                BRIDGE_H,
                (arm_x_drive + arm_x_idler) / 2.0,
                0.0,
                z_deck + BRIDGE_H / 2,
            ),
            "yoke",
        )
    )

    tilt_shaft_l = YOKE_INSIDE + ARM_IDLER_T + ARM_DRIVE_T + 20.0
    parts.append(
        Part(
            "tilt_shaft",
            "catalog",
            (0.70, 0.70, 0.72),
            "Tilt shaft through predicted head CM [T]",
            cq.Workplane("YZ")
            .workplane(offset=-tilt_shaft_l / 2)
            .center(0.0, z_tilt)
            .circle(TILT_SHAFT_D / 2)
            .extrude(tilt_shaft_l),
            "yoke",
        )
    )

    # Tilt drive: 80T on shaft outboard of arm (inboard gap ~7 mm cannot fit 80T).
    # NEMA11 on the -Y face of the drive arm so width stays sweep-limited, not motor-limited.
    # Head only occupies |x|<=OD/2, so a motor at the arm x-station cannot meet the head [C].
    pulley_x0 = arm_x_drive + ARM_DRIVE_T / 2 + 1.0
    parts.append(
        Part(
            "tilt_pulley_shaft",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 80T on tilt shaft outboard of drive arm [T]",
            cq.Workplane("YZ")
            .workplane(offset=pulley_x0)
            .center(0.0, z_tilt)
            .circle(PULLEY_LOAD_OD / 2)
            .extrude(PULLEY_H),
            "yoke",
        )
    )
    # Motor body along -Y from arm face; axis // tilt for a short belt to the 80T
    tilt_motor_x = arm_x_drive
    tilt_motor_y = -(6.0 + NEMA11_L / 2 + 4.0)  # >=3 mm belt clearance to 80T [C]
    tilt_motor_z = z_tilt
    parts.append(
        Part(
            "tilt_motor_NEMA11",
            "catalog",
            (0.15, 0.55, 0.35),
            "Moons AM11HS5008-class NEMA11 on drive-arm -Y face [S]",
            _box(NEMA11, NEMA11_L, NEMA11, tilt_motor_x, tilt_motor_y, tilt_motor_z),
            "yoke",
        )
    )
    parts.append(
        Part(
            "tilt_pulley_motor",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 16T on tilt motor [T]",
            cq.Workplane("XZ")
            .workplane(offset=tilt_motor_y + NEMA11_L / 2)
            .center(tilt_motor_x, tilt_motor_z)
            .circle(PULLEY_MOT_OD / 2)
            .extrude(PULLEY_H),
            "yoke",
        )
    )

    parts.append(
        Part(
            "head_envelope",
            "study",
            (0.25, 0.28, 0.34),
            "Head envelope; tilt axis through predicted CM [T]",
            _cyl(HEAD_OD, HEAD_LEN, z_head0),
            "head",
        )
    )
    parts.append(
        Part(
            "head_bore_hint",
            "study",
            (0.40, 0.75, 0.90),
            "Clear bore hint 6 mm [T]",
            _cyl(6.0, HEAD_LEN + 4.0, z_head0 - 2.0),
            "head",
        )
    )

    # --- Stage-awareness sensors (catalog envelopes) [S/T] ---
    # Omron EE-SX672A class ~13 x 7.2 x 19.1 mm [S]
    # Pan home UNDER the deck so the rotating yoke cannot hit it (Run 6 pan sweep) [C].
    SX_W, SX_D, SX_H = 13.0, 7.2, 19.1
    parts.append(
        Part(
            "pan_home_sensor",
            "catalog",
            (0.85, 0.25, 0.15),
            "Omron EE-SX672A-class pan home under deck [S]",
            _box(SX_W, SX_D, SX_H, -20.0, 22.0, -SX_H / 2 - 1.0),
            "fixed",
        )
    )
    parts.append(
        Part(
            "pan_home_flag",
            "study",
            (0.9, 0.9, 0.2),
            "Pan index flag through base slot (sheet Al) [T]",
            _box(1.5, 10.0, 18.0, -20.0, 22.0, z_deck - 6.0),
            "yoke",
        )
    )
    # Tilt index: outboard of 80T on +Y; stays with yoke (outside head |x|<=OD/2) [C]
    parts.append(
        Part(
            "tilt_home_sensor",
            "catalog",
            (0.85, 0.25, 0.15),
            "Omron EE-SX672A-class tilt home outboard of drive arm [S]",
            _box(SX_W, SX_D, SX_H, pulley_x0 + PULLEY_H + SX_W / 2 + 2.0, 20.0, z_tilt),
            "yoke",
        )
    )
    parts.append(
        Part(
            "tilt_home_flag",
            "study",
            (0.9, 0.9, 0.2),
            "Tilt index flag on shaft outboard [T]",
            _box(2.0, 8.0, 6.0, pulley_x0 + PULLEY_H + 1.0, 20.0, z_tilt),
            "yoke",
        )
    )
    # IMU breakout under base, clear of pan motor (Adafruit LSM6DSOX ~25 x 18 mm [S])
    parts.append(
        Part(
            "imu_breakout",
            "catalog",
            (0.2, 0.7, 0.85),
            "ST LSM6DSO / Adafruit LSM6DSOX breakout under base [S]",
            _box(25.0, 18.0, 3.0, -32.0, -22.0, -NEMA14_L - 2.0),
            "fixed",
        )
    )

    yoke_x_extent = pulley_x0 + PULLEY_H
    yoke_y_extent = abs(tilt_motor_y) + NEMA11_L / 2
    build_parts.layout = {
        "z_deck": z_deck,
        "z_bridge_top": z_bridge_top,
        "z_tilt": z_tilt,
        "z_head0": z_head0,
        "z_head1": z_head1,
        "z_motor_bottom": -NEMA14_L,
        "cm_from_rear_mm": cm_from_rear,
        "cm_offset_from_mid_mm": cm["cm_offset_from_mid_mm"],
        "sweep_r_mm": sweep_r,
        "sweep_r_360_mm": sweep_r_360,
        "sweep_r_mid_mm": SWEEP_R_MID,
        "tilt_drop_270_mm": drop,
        "clear_margin_mm": CLEAR_MARGIN_MM,
        "tilt_above_bridge_mm": tilt_above_bridge,
        "yoke_inside_mm": YOKE_INSIDE,
        "yoke_x_extent_mm": yoke_x_extent,
        "yoke_y_extent_mm": yoke_y_extent,
        "base_xy_mm": BASE_XY,
        "tilt_motor_x": tilt_motor_x,
        "tilt_motor_y": tilt_motor_y,
        "pan_motor_x": pan_x,
    }
    return parts


def envelope_mm(layout: dict) -> dict:
    sweep = layout["sweep_r_mm"]
    half_x = max(
        BASE_XY / 2.0,
        layout["yoke_x_extent_mm"],
        sweep + CLEAR_MARGIN_MM,
    )
    half_y = max(
        BASE_XY / 2.0,
        layout["yoke_y_extent_mm"],
        sweep + CLEAR_MARGIN_MM,
    )
    z_top = max(layout["z_head1"], layout["z_tilt"] + sweep + CLEAR_MARGIN_MM)
    z_bot = layout["z_motor_bottom"]
    w = 2 * half_x
    d = 2 * half_y
    h = z_top - z_bot
    h_above = z_top - 0.0
    return {
        "w": round(w, 1),
        "d": round(d, 1),
        "h_including_pan_motor": round(h, 1),
        "h_above_clamp": round(h_above, 1),
        "volume_L_including_pan_motor": round(w * d * h / 1e6, 3),
        "volume_L_above_clamp": round(w * d * h_above / 1e6, 3),
        "sweep_floor_xy_mm": round(2 * (sweep + CLEAR_MARGIN_MM), 1),
    }


def holding_torque_margin(cm: dict) -> dict:
    m_kg = cm["total_mass_g"] / 1000.0
    # Axis placed at predicted CM; allow 2 mm packaging residual [A]
    r_res = 0.002
    tau_g = m_kg * 9.81 * r_res
    tau_motor = 0.125
    ratio, eta = 5.0, 0.70
    tau_axis = tau_motor * ratio * eta
    I_head = m_kg * (HEAD_LEN / 1000.0) ** 2 / 12.0
    tau_acc = I_head * 22.7
    return {
        "head_mass_kg": round(m_kg, 3),
        "axis_at_predicted_cm": True,
        "residual_cm_assumption_mm": r_res * 1000.0,
        "tau_gravity_residual_N_m": tau_g,
        "tau_accel_at_study_alpha_max_N_m": tau_acc,
        "tau_axis_available_N_m": tau_axis,
        "margin_vs_gravity": round(tau_axis / tau_g, 1),
        "margin_vs_accel": round(tau_axis / tau_acc, 1),
        "note": "Catalog holding * 5:1 * 0.7 eff [A/S]. Not measured.",
    }


def export_parts(parts: list[Part]) -> dict:
    layout = build_parts.layout
    cm = predicted_head_cm_mm()
    env = envelope_mm(layout)
    torque = holding_torque_margin(cm)
    head_kg = cm["total_mass_g"] / 1000.0
    yoke_kg = 0.52
    mover_kg = head_kg + yoke_kg

    for old in PARTS.glob("*"):
        if old.suffix in {".stl", ".step"}:
            old.unlink()

    # Also remove obsolete Run-5 mover STLs that lived in the shared parts/ folder
    shared = OUT / "parts"
    mover_names = {p.name for p in parts} | {
        "clamp_pad",
        "pan_tube",
    }
    if shared.exists():
        for old in shared.glob("*"):
            if old.suffix in {".stl", ".step"} and old.stem in mover_names:
                old.unlink()

    manifest = {
        "kind": "moving_head_yoke",
        "tag": "modeled_predicted_not_measured",
        "pass": 6,
        "head_mm": {"od": HEAD_OD, "len": HEAD_LEN},
        "envelope_mm": env,
        "layout_mm": layout,
        "cm_report": cm,
        "holding_torque": torque,
        "mass_predicted_kg": {
            "head": round(head_kg, 3),
            "yoke_and_base": yoke_kg,
            "mover": round(mover_kg, 3),
        },
        "compare_L": {
            "bare_head": round(math.pi * (HEAD_OD / 2) ** 2 * HEAD_LEN / 1e6, 3),
            "mover_above_clamp": env["volume_L_above_clamp"],
            "mover_including_pan_motor": env["volume_L_including_pan_motor"],
            "current_fixed_tube": 3.17,
        },
        "design_notes": [
            "Pan motor under base clears rotating yoke (Run 5 clash fix).",
            "Bridge clearance = sweep radius + 3 mm margin (Run 5 tilt clash fix).",
            "Single-arm considered; dual fork kept for oscillator bearing support [A].",
        ],
        "motors": {
            "pan": "Moons AM14HS50A0-class NEMA14 under base [S]",
            "tilt": "Moons AM11HS5008-class NEMA11 on drive-arm face [S]",
        },
        "slip_ring": "Orbex 312M2 / SenRing SNM012 class [S]",
        "ranges_deg": {"pan": 540, "tilt": 270},
        "clear_margin_mm": CLEAR_MARGIN_MM,
        "parts": [],
    }

    assembly = None
    for p in parts:
        exporters.export(p.solid, str(PARTS / f"{p.name}.stl"))
        exporters.export(p.solid, str(PARTS / f"{p.name}.step"))
        assembly = p.solid if assembly is None else assembly.union(p.solid)
        manifest["parts"].append(
            {
                "name": p.name,
                "kind": p.kind,
                "group": p.group,
                "color": [round(c, 3) for c in p.color],
                "note": p.note,
                "stl": f"models/generated/parts/mover/{p.name}.stl",
            }
        )
    exporters.export(assembly, str(OUT / "moving_head_yoke.stl"))
    exporters.export(assembly, str(OUT / "moving_head_yoke.step"))
    (OUT / "mover_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (OUT / "mover_volume_summary.txt").write_text(
        "\n".join(
            [
                "Moving-head envelope [C/T] Run 6 compact (modeled)",
                f"envelope_above_clamp_mm ~ {env['w']} x {env['d']} x {env['h_above_clamp']}",
                f"volume_above_clamp_L = {env['volume_L_above_clamp']}",
                f"volume_including_pan_motor_L = {env['volume_L_including_pan_motor']}",
                f"bare_head_L = {manifest['compare_L']['bare_head']}",
                f"current_fixed_tube_L = 3.17",
                f"mover_mass_kg ~ {mover_kg:.2f}",
                f"cm_offset_from_mid_mm = {cm['cm_offset_from_mid_mm']}",
                f"sweep_r_mm = {layout['sweep_r_mm']:.2f}; margin_mm = {CLEAR_MARGIN_MM}",
                "",
            ]
        )
    )
    return manifest


def main():
    parts = build_parts()
    man = export_parts(parts)
    print("parts", len(man["parts"]))
    print("volume_above_clamp_L", man["envelope_mm"]["volume_L_above_clamp"])
    print("cm_offset_mm", man["cm_report"]["cm_offset_from_mid_mm"])
    print(Path(OUT / "mover_volume_summary.txt").read_text())


if __name__ == "__main__":
    main()
