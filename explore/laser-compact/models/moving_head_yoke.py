"""
Moving-head yoke around the compact laser head (CadQuery) [modeled].

Catalog dims:
- Head envelope OD 38.1 x 110 mm [T pass 3]
- Pan motor NEMA14 35 x 35 x 55.5 mm (Moons AM14HS50A0 class) [S]
- Tilt motor NEMA11 28 x 28 x 51 mm (Moons AM11HS5008 class) [S]
- Slip ring capsule OD 12.5 x L 25 mm (SenRing SNM012 / Orbex 312M2 class) [S]

EscapementSolver / user-specification untouched.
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
PARTS = OUT / "parts"
OUT.mkdir(parents=True, exist_ok=True)
PARTS.mkdir(parents=True, exist_ok=True)

HEAD_OD = 38.10
HEAD_LEN = 110.0
HEAD_CM_Z = HEAD_LEN / 2  # packaging target: CM mid-tube [T]

BASE_XY = 160.0
BASE_Z = 12.0
YOKE_INSIDE = 120.0
YOKE_ARM_T = 10.0
YOKE_ARM_H = 130.0
YOKE_BRIDGE_T = 12.0

NEMA14 = 35.0
NEMA14_L = 55.5
NEMA11 = 28.0
NEMA11_L = 51.0

SLIP_OD = 12.5
SLIP_L = 25.0

PAN_TUBE_OD = 30.0
PAN_TUBE_ID = 14.0
PAN_TUBE_H = 40.0

TILT_SHAFT_D = 8.0
TILT_SHAFT_L = YOKE_INSIDE + 2 * YOKE_ARM_T + 8.0

PULLEY_PAN_OD = 40.0  # 80T GT2 approx pitch diameter stand-in [T]
PULLEY_MOT_OD = 10.0  # 16T GT2 stand-in [T]
PULLEY_H = 8.0


@dataclass
class Part:
    name: str
    kind: str
    color: tuple[float, float, float]
    note: str
    solid: object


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


def build_parts() -> list[Part]:
    parts: list[Part] = []

    # Coordinate: pan axis = +Z. Base on XY. Head optical axis along +Z when tilt=0 (straight up).
    # Tilt axis = +X through head CM.
    z_base_top = BASE_Z
    z_pan_tube0 = z_base_top
    z_yoke_deck = z_pan_tube0 + PAN_TUBE_H
    # Head CM at tilt height
    z_tilt = z_yoke_deck + YOKE_ARM_H / 2
    z_head0 = z_tilt - HEAD_CM_Z

    parts.append(
        Part(
            "mover_base",
            "study",
            (0.22, 0.24, 0.28),
            f"Al base plate {BASE_XY}x{BASE_XY}x{BASE_Z} mm [T]",
            _box(BASE_XY, BASE_XY, BASE_Z, 0, 0, BASE_Z / 2),
        )
    )

    parts.append(
        Part(
            "pan_tube",
            "study",
            (0.35, 0.38, 0.42),
            "Pan column tube seating slip ring [T]",
            _tube(PAN_TUBE_OD, PAN_TUBE_ID, PAN_TUBE_H, z_pan_tube0),
        )
    )

    parts.append(
        Part(
            "slip_ring",
            "catalog",
            (0.75, 0.55, 0.15),
            "Capsule slip ring OD12.5 x 25 mm (SenRing SNM012 / Orbex 312M2 class) [S]",
            _cyl(SLIP_OD, SLIP_L, z_pan_tube0 + 8.0),
        )
    )

    # Pan motor in base, offset
    pan_motor_x = 45.0
    parts.append(
        Part(
            "pan_motor_NEMA14",
            "catalog",
            (0.15, 0.45, 0.75),
            "Moons AM14HS50A0-class NEMA14 stepper [S]",
            _box(NEMA14, NEMA14, NEMA14_L, pan_motor_x, 0.0, BASE_Z + NEMA14_L / 2),
        )
    )
    parts.append(
        Part(
            "pan_pulley_motor",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 16T pulley stand-in on pan motor [T]",
            _cyl(PULLEY_MOT_OD, PULLEY_H, BASE_Z + NEMA14_L, pan_motor_x, 0.0),
        )
    )
    parts.append(
        Part(
            "pan_pulley_column",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 80T pulley stand-in on pan column [T]",
            _tube(PULLEY_PAN_OD, PAN_TUBE_OD - 1.0, PULLEY_H, z_pan_tube0 + 5.0),
        )
    )

    # Yoke arms and bridge (U shape opening +Y for beam when tilted)
    arm_y = YOKE_INSIDE / 2 + YOKE_ARM_T / 2
    for sign, name in ((+1, "yoke_arm_pos"), (-1, "yoke_arm_neg")):
        parts.append(
            Part(
                name,
                "study",
                (0.30, 0.32, 0.36),
                "Yoke arm [T]",
                _box(YOKE_ARM_T, YOKE_ARM_T, YOKE_ARM_H, sign * arm_y, 0.0, z_yoke_deck + YOKE_ARM_H / 2),
            )
        )
    parts.append(
        Part(
            "yoke_bridge",
            "study",
            (0.30, 0.32, 0.36),
            "Yoke bridge [T]",
            _box(YOKE_INSIDE + 2 * YOKE_ARM_T, YOKE_BRIDGE_T, YOKE_BRIDGE_T, 0.0, 0.0, z_yoke_deck + YOKE_BRIDGE_T / 2),
        )
    )

    # Tilt shafts through CM
    parts.append(
        Part(
            "tilt_shaft",
            "catalog",
            (0.70, 0.70, 0.72),
            f"Tilt shaft OD{TILT_SHAFT_D} through head CM [T/S stock]",
            cq.Workplane("YZ")
            .workplane(offset=-TILT_SHAFT_L / 2)
            .center(0.0, z_tilt)
            .circle(TILT_SHAFT_D / 2)
            .extrude(TILT_SHAFT_L),
        )
    )

    # Tilt motor on +X arm
    tilt_motor_x = arm_y + YOKE_ARM_T / 2 + NEMA11_L / 2
    parts.append(
        Part(
            "tilt_motor_NEMA11",
            "catalog",
            (0.15, 0.55, 0.35),
            "Moons AM11HS5008-class NEMA11 stepper [S]",
            _box(NEMA11_L, NEMA11, NEMA11, tilt_motor_x, 0.0, z_tilt),
        )
    )
    parts.append(
        Part(
            "tilt_pulley_motor",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 16T on tilt motor [T]",
            cq.Workplane("YZ")
            .workplane(offset=arm_y + YOKE_ARM_T / 2 - 2)
            .center(0.0, z_tilt)
            .circle(PULLEY_MOT_OD / 2)
            .extrude(PULLEY_H),
        )
    )
    parts.append(
        Part(
            "tilt_pulley_shaft",
            "catalog",
            (0.55, 0.55, 0.58),
            "GT2 80T on tilt shaft [T]",
            cq.Workplane("YZ")
            .workplane(offset=arm_y - YOKE_ARM_T / 2 - PULLEY_H)
            .center(0.0, z_tilt)
            .circle(PULLEY_PAN_OD / 2)
            .extrude(PULLEY_H),
        )
    )

    # Head envelope (simplified solid for mover clash / render; detailed internals stay in compact_laser_fixture)
    parts.append(
        Part(
            "head_envelope",
            "study",
            (0.25, 0.28, 0.34),
            "Compact laser head envelope OD38.1 x 110 [T pass 3]; internals in compact_laser_fixture",
            _cyl(HEAD_OD, HEAD_LEN, z_head0),
        )
    )
    # Head bore hint (visual)
    parts.append(
        Part(
            "head_bore_hint",
            "study",
            (0.40, 0.75, 0.90),
            "Clear bore hint 6 mm on axis [T]",
            _cyl(6.0, HEAD_LEN + 4.0, z_head0 - 2.0),
        )
    )

    # Clamp / floor stand ghost for scale
    parts.append(
        Part(
            "clamp_pad",
            "placeholder",
            (0.18, 0.18, 0.20),
            "Truss clamp pad placeholder [placeholder]",
            _box(40.0, 40.0, 8.0, 0.0, BASE_XY / 2 + 10.0, 4.0),
        )
    )

    return parts


def export_parts(parts: list[Part]) -> dict:
    manifest = {
        "kind": "moving_head_yoke",
        "tag": "modeled_predicted_not_measured",
        "head_mm": {"od": HEAD_OD, "len": HEAD_LEN},
        "envelope_mm": {"w": BASE_XY, "d": BASE_XY, "h": BASE_Z + PAN_TUBE_H + YOKE_ARM_H + 20},
        "motors": {
            "pan": "Moons AM14HS50A0-class NEMA14 [S]",
            "tilt": "Moons AM11HS5008-class NEMA11 [S]",
        },
        "slip_ring": "SenRing SNM012 / Orbex 312M2 class OD12.5 x 25 [S]",
        "ranges_deg": {"pan": 540, "tilt": 270},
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
                "color": [round(c, 3) for c in p.color],
                "note": p.note,
                "stl": f"models/generated/parts/{p.name}.stl",
            }
        )
    exporters.export(assembly, str(OUT / "moving_head_yoke.stl"))
    exporters.export(assembly, str(OUT / "moving_head_yoke.step"))
    (OUT / "mover_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    # Volume note
    env = manifest["envelope_mm"]
    vol = env["w"] * env["d"] * env["h"]
    (OUT / "mover_volume_summary.txt").write_text(
        "\n".join(
            [
                "Moving-head envelope summary [C/T] (modeled)",
                f"envelope_mm = {env['w']} x {env['d']} x {env['h']}",
                f"envelope_volume_mm3 = {vol:.3e}",
                f"envelope_volume_L = {vol/1e6:.3f}",
                f"bare_head_volume_L = {math.pi*(HEAD_OD/2)**2*HEAD_LEN/1e6:.3f}",
                "Mass predictions are in mover_disturbance.json (not measured).",
                "Caleb LDI request: motorized pan/tilt compact laser variant.",
                "",
            ]
        )
    )
    return manifest


def main():
    parts = build_parts()
    man = export_parts(parts)
    print("mover parts", len(man["parts"]))
    print("wrote", OUT / "moving_head_yoke.step")
    print(Path(OUT / "mover_volume_summary.txt").read_text())


if __name__ == "__main__":
    main()
