"""
Scaled compact laser ED-IBS study model (CadQuery), pass 3.

Caleb Dec 7, 2026: approved scaling this laser variant.
Hollow Dove carrier on OD bearings so the beam passes through the prism.
No solid shaft on the optical axis.

Main locked targets / EscapementSolver / user-specification stay untouched.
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

# Chassis: enlarge slightly so 3x Ø11 CPS lasers fit inside ID with clearance [C/T]
# 1.500 in OD x 0.049 wall -> ID 1.402 in = 35.61 mm [S McMaster family]
CHASSIS_OD = 38.10  # 1.500 in [S/T]
CHASSIS_WALL = 1.2446  # 0.049 in
CHASSIS_ID = CHASSIS_OD - 2 * CHASSIS_WALL  # 35.61 mm
CHASSIS_LEN = 110.0  # [T]

CLEAR_BORE = 6.0  # [T]

# Hollow optical barrel (stationary) [T]
# Starts after the dichroic combiner bay so off-axis CPS beams can fold onto axis.
BARREL_OD = 18.0
BARREL_ID = 15.2  # seats bearings
BARREL_LEN = 40.0
BARREL_Z0 = 56.0

# Carrier journals / bearings on OD of hollow carrier (beam stays clear) [T]
# Bearing trade 6700: 10x15x3 does not fit this; use thin section on journal:
# Journal OD 14, bearing ID 14 / OD 20 / W 4 as study stand-in [T] (PN TBD)
BEARING_ID = 14.0
BEARING_OD = 20.0
BEARING_W = 4.0

CARRIER_OD = 14.0  # journal diameter
CARRIER_ID = 6.2  # clear aperture around 5 mm prism
CARRIER_L = 28.0

# Dove Edmund #49-424 [S]
PRISM_A = 5.0
PRISM_L = 20.64

# CPS lasers [S] fully inside chassis ID
LASER_D = 11.0
LASER_L = 40.0  # full catalog length [S]
ADAPTER_OD = 12.5
ADAPTER_L = 5.0

# Balance around barrel [T] - resized for new barrel OD
BALANCE_OD = 34.0
BALANCE_ID = 20.0
BALANCE_H = 4.0
LEAF_T = 0.127
LEAF_W = 1.2
LEAF_L = 12.0  # sizing free span; CAD may clip to gap

WHEEL_OD = 6.0
WHEEL_H = 0.8
PALLET_ENV = (5.5, 3.0, 2.5)
INDEXER_ENV = (9.0, 5.5, 6.0)

# Electronics: remote brick candidate, NOT inside head volume [placeholder]
ELEC_ENV = (24.0, 14.0, 8.0)
ELEC_OUTSIDE = True

HEAT_PAD = (20.0, 20.0, 1.0)  # fits in ID 35.6

EXIT_OD = 12.0
EXIT_L = 8.0
WINDOW_D = 12.0
WINDOW_T = 2.0

# Combiner bay: staggered 45-deg doglegs, one per CPS color [T]
# Thorlabs dichroic candidates (45 deg AOI family): DMLP490, DMLP550 [T/S]
COMBINER_Z0 = 44.0  # laser aperture plane
COMBINER_Z1 = 56.0  # hands off to barrel
DICHROIC = (9.0, 6.0, 1.0)  # plate envelope mm [T]
FOLD = (7.0, 5.0, 1.0)

CURRENT_OD = 120.0
CURRENT_LEN = 280.0


@dataclass
class Part:
    name: str
    kind: str
    color: tuple[float, float, float]
    note: str
    solid: object


def _tube(od, id_, h, z0, x=0.0, y=0.0) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(x, y)
        .circle(od / 2)
        .circle(id_ / 2)
        .extrude(h)
    )


def _cyl(d, h, z0, x=0.0, y=0.0) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(x, y)
        .circle(d / 2)
        .extrude(h)
    )


def _box(size, center) -> cq.Workplane:
    sx, sy, sz = size
    cx, cy, cz = center
    return (
        cq.Workplane("XY")
        .transformed(offset=(cx, cy, cz))
        .box(sx, sy, sz, centered=(True, True, True))
    )


def _tilted_plate(size, center, yaw_deg: float, tip_deg: float = 45.0) -> cq.Workplane:
    """Thin optic plate tipped for 45 deg AOI, then yawed about Z."""
    sx, sy, sz = size
    cx, cy, cz = center
    solid = cq.Workplane("XY").box(sx, sy, sz, centered=(True, True, True))
    solid = solid.rotate((0, 0, 0), (0, 1, 0), tip_deg)
    solid = solid.rotate((0, 0, 0), (0, 0, 1), yaw_deg)
    return solid.translate((cx, cy, cz))


def triad_radius() -> float:
    r_max = CHASSIS_ID / 2 - LASER_D / 2 - 0.5
    spacing = min(13.0, r_max * math.sqrt(3.0))
    return spacing / math.sqrt(3.0)


def build_parts() -> list[Part]:
    parts: list[Part] = []

    parts.append(
        Part(
            "chassis",
            "catalog_stock",
            (0.28, 0.32, 0.38),
            f"1.500 in OD x 0.049 wall tube cut to {CHASSIS_LEN:.0f} mm [S/T]",
            _tube(CHASSIS_OD, CHASSIS_ID, CHASSIS_LEN, 0.0),
        )
    )
    parts.append(
        Part(
            "rear_bulkhead",
            "study",
            (0.22, 0.24, 0.28),
            "Rear bulkhead with three laser seats [T]",
            _tube(CHASSIS_OD, 8.0, 3.0, 0.0),
        )
    )
    parts.append(
        Part(
            "heat_pad_placeholder",
            "placeholder",
            (0.85, 0.35, 0.12),
            "Thermal pad under laser triad [placeholder]",
            _box(HEAT_PAD, (0.0, 0.0, 3.5)),
        )
    )

    # Triad: centers so laser outer radius stays inside chassis ID - 0.5 mm [C]
    # r_center_max = CHASSIS_ID/2 - LASER_D/2 - 0.5
    r_max = CHASSIS_ID / 2 - LASER_D / 2 - 0.5
    spacing = min(13.0, r_max * math.sqrt(3.0))
    triad_r = spacing / math.sqrt(3.0)
    assert triad_r + LASER_D / 2 <= CHASSIS_ID / 2 - 0.4, (
        triad_r + LASER_D / 2,
        CHASSIS_ID / 2,
    )
    laser_z = 4.0
    specs = [
        ("laser_CPS635", 0.0, (0.82, 0.12, 0.12)),
        ("laser_CPS520", 120.0, (0.12, 0.65, 0.22)),
        ("laser_CPS450", 240.0, (0.15, 0.30, 0.88)),
    ]
    for name, ang, col in specs:
        x = triad_r * math.cos(math.radians(ang))
        y = triad_r * math.sin(math.radians(ang))
        parts.append(
            Part(
                name,
                "catalog",
                col,
                f"Thorlabs CPS OD11 x {LASER_L} mm [S], inside chassis ID [C]",
                _cyl(LASER_D, LASER_L, laser_z, x, y),
            )
        )
        parts.append(
            Part(
                name.replace("laser_", "adapter_"),
                "catalog",
                (0.18, 0.18, 0.20),
                "Clamp collar on CPS housing [T]",
                _cyl(ADAPTER_OD, ADAPTER_L, laser_z, x, y),
            )
        )

    # Staggered dogleg combiner: each CPS beam folds radially onto the axis.
    # Cascade (low to high z): 635 mirror inject, 520 on DMLP550-class, 450 on DMLP490-class [T/S].
    inject = [
        ("CPS635", 0.0, 47.0, "fold_CPS635", "dichroic_635", (0.75, 0.20, 0.20),
         "Protected fold + on-axis inject for 635 nm [T]; first onto axis"),
        ("CPS520", 120.0, 51.0, "fold_CPS520", "dichroic_DMLP550", (0.20, 0.70, 0.35),
         "Outer fold + Thorlabs DMLP550-class dichroic @45 deg [T/S]; reflects 520, transmits 635"),
        ("CPS450", 240.0, 55.0, "fold_CPS450", "dichroic_DMLP490", (0.25, 0.35, 0.85),
         "Outer fold + Thorlabs DMLP490-class dichroic @45 deg [T/S]; reflects 450, transmits 520+635"),
    ]
    for _tag, ang, z_inj, fold_name, dich_name, col, note in inject:
        rad = math.radians(ang)
        lx = triad_r * math.cos(rad)
        ly = triad_r * math.sin(rad)
        # Outer 45 deg fold at the laser radius: +Z -> toward axis
        parts.append(
            Part(
                fold_name,
                "study",
                (0.55, 0.55, 0.60),
                f"45 deg fold mirror for {_tag} [T]",
                _tilted_plate(FOLD, (lx, ly, z_inj), yaw_deg=ang),
            )
        )
        # On-axis dichroic / inject mirror: radial -> +Z
        parts.append(
            Part(
                dich_name,
                "catalog" if "DMLP" in dich_name else "study",
                col,
                note,
                _tilted_plate(DICHROIC, (0.0, 0.0, z_inj), yaw_deg=ang + 180.0),
            )
        )

    # Bay shell (ghost in renders) so the combiner volume stays readable
    parts.append(
        Part(
            "combiner_bay",
            "placeholder",
            (0.45, 0.15, 0.55),
            "Combiner bay envelope z=44..56 mm; three staggered 45 deg doglegs [T]",
            _tube(CHASSIS_ID - 1.0, 22.0, COMBINER_Z1 - COMBINER_Z0, COMBINER_Z0),
        )
    )

    parts.append(
        Part(
            "optical_barrel",
            "study",
            (0.55, 0.58, 0.62),
            "Stationary optical barrel seating carrier bearings [T]",
            _tube(BARREL_OD, BARREL_ID, BARREL_LEN, BARREL_Z0),
        )
    )

    # Hollow carrier: NO shaft on axis. Beam through CARRIER_ID.
    carrier_z = BARREL_Z0 + (BARREL_LEN - CARRIER_L) / 2
    parts.append(
        Part(
            "dove_carrier",
            "study",
            (0.30, 0.55, 0.42),
            "Hollow Dove carrier; clear ID for beam [T]",
            _tube(CARRIER_OD, CARRIER_ID, CARRIER_L, carrier_z),
        )
    )

    # Bearings on carrier OD / barrel ID
    b1 = carrier_z + 1.5
    b2 = carrier_z + CARRIER_L - BEARING_W - 1.5
    for i, z in enumerate((b1, b2), 1):
        parts.append(
            Part(
                f"bearing_{i}",
                "catalog",
                (0.90, 0.72, 0.12),
                f"Thin bearing {BEARING_ID}x{BEARING_OD}x{BEARING_W} on carrier journal [T]",
                _tube(BEARING_OD, BEARING_ID, BEARING_W, z),
            )
        )

    prism_z = carrier_z + (CARRIER_L - PRISM_L) / 2
    parts.append(
        Part(
            "dove_prism",
            "catalog",
            (0.55, 0.85, 0.95),
            "Edmund #49-424 5x5x20.64 mm on axis [S]",
            cq.Workplane("XY")
            .workplane(offset=prism_z)
            .box(PRISM_A, PRISM_A, PRISM_L, centered=(True, True, False)),
        )
    )

    bal_z = BARREL_Z0 + 20.0
    parts.append(
        Part(
            "balance_ring",
            "study",
            (0.35, 0.55, 0.85),
            "Balance ring around barrel [T]",
            _tube(BALANCE_OD, BALANCE_ID, BALANCE_H, bal_z),
        )
    )

    anchor_id = BALANCE_OD + 0.8
    anchor_od = min(CHASSIS_ID - 0.8, BALANCE_OD + 3.5)
    leaf_z = bal_z + (BALANCE_H - LEAF_W) / 2
    gap = anchor_id - BALANCE_OD
    leaf_span = min(LEAF_L, max(gap - 0.2, 1.0))
    leaf_r = BALANCE_OD / 2 + leaf_span / 2
    leaf0 = (
        cq.Workplane("XY")
        .workplane(offset=leaf_z)
        .box(leaf_span, LEAF_T, LEAF_W, centered=(True, True, False))
        .translate((leaf_r, 0, 0))
    )
    leaves = leaf0
    for ang in (90, 180, 270):
        leaves = leaves.union(leaf0.rotate((0, 0, 0), (0, 0, 1), ang))
    parts.append(
        Part(
            "flexure_leaves",
            "study",
            (0.70, 0.72, 0.78),
            f"0.005 in Ti shim leaves; modeled span {leaf_span:.2f} mm [S/T/C]",
            leaves,
        )
    )
    parts.append(
        Part(
            "flexure_anchor_ring",
            "study",
            (0.40, 0.42, 0.48),
            "Flexure anchor ring [T]",
            _tube(anchor_od, anchor_id, BALANCE_H, bal_z),
        )
    )

    wheel_x = BARREL_OD / 2 + WHEEL_OD / 2 + 0.8
    wheel_z = bal_z + 6.0
    parts.append(
        Part(
            "escape_wheel",
            "study",
            (0.85, 0.65, 0.15),
            "Scaled escape wheel [T]",
            _cyl(WHEEL_OD, WHEEL_H, wheel_z, wheel_x, 0.0),
        )
    )
    parts.append(
        Part(
            "pallet_placeholder",
            "placeholder",
            (0.85, 0.35, 0.35),
            "Pallet fork envelope [placeholder]",
            _box(PALLET_ENV, (wheel_x + 2.2, 2.8, wheel_z + 1.2)),
        )
    )
    parts.append(
        Part(
            "indexer_placeholder",
            "placeholder",
            (0.92, 0.48, 0.08),
            "Indexer envelope on carrier OD [placeholder]",
            _box(INDEXER_ENV, (0.0, -(CARRIER_OD / 2 + 3.5), carrier_z + CARRIER_L / 2)),
        )
    )

    # Electronics outside head (remote brick). Excluded from head volume.
    parts.append(
        Part(
            "electronics_placeholder",
            "placeholder",
            (0.10, 0.62, 0.48),
            "Electronics remote-brick placeholder (outside head volume) [placeholder]",
            _box(ELEC_ENV, (0.0, CHASSIS_OD / 2 + ELEC_ENV[1] / 2 + 2.0, 22.0)),
        )
    )

    front = BARREL_Z0 + BARREL_LEN + 1.0
    parts.append(
        Part(
            "exit_optic_placeholder",
            "placeholder",
            (0.45, 0.75, 0.88),
            "Exit optic / diffuser on axis [placeholder]",
            _cyl(EXIT_OD, EXIT_L, front),
        )
    )
    parts.append(
        Part(
            "window_placeholder",
            "placeholder",
            (0.75, 0.88, 0.95),
            "Front window on axis [placeholder]",
            _cyl(WINDOW_D, WINDOW_T, front + EXIT_L),
        )
    )
    parts.append(
        Part(
            "front_bulkhead",
            "study",
            (0.22, 0.24, 0.28),
            "Front bulkhead [T]",
            _tube(CHASSIS_OD, WINDOW_D - 1.0, 3.0, CHASSIS_LEN - 3.0),
        )
    )
    return parts


def export_parts(parts: list[Part]) -> dict:
    manifest = {
        "approval": "Caleb Dec 7, 2026: scale laser-compact variant to realistic sizes",
        "chassis_mm": {"od": CHASSIS_OD, "id": CHASSIS_ID, "len": CHASSIS_LEN},
        "clear_bore_mm": CLEAR_BORE,
        "optical_path": (
            "CPS triad apertures -> outer 45deg folds -> on-axis dichroics "
            "(635 inject, DMLP550-class, DMLP490-class) -> hollow carrier / Dove -> exit -> window"
        ),
        "combiner": {
            "layout": "staggered_dogleg_triad",
            "z_mm": [COMBINER_Z0, COMBINER_Z1],
            "dichroics": [
                {"role": "635_inject", "pn": "protected fold / inject mirror [T]", "z_mm": 47.0},
                {"role": "520_on_axis", "pn": "Thorlabs DMLP550 family [T/S]", "z_mm": 51.0, "aoi_deg": 45},
                {"role": "450_on_axis", "pn": "Thorlabs DMLP490 family [T/S]", "z_mm": 55.0, "aoi_deg": 45},
            ],
            "notes": (
                "Study sketch. Mount hardware and clear apertures are not sized. "
                "DMLP* are catalog dichroic candidates, not a verified BOM fit check."
            ),
        },
        "parts": [],
    }
    assembly = None
    for p in parts:
        stl = PARTS / f"{p.name}.stl"
        exporters.export(p.solid, str(stl))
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
    exporters.export(assembly, str(OUT / "compact_laser_fixture.stl"))
    exporters.export(assembly, str(OUT / "compact_laser_fixture.step"))
    current = _tube(CURRENT_OD, CURRENT_OD - 4.0, CURRENT_LEN, 0.0)
    exporters.export(current, str(OUT / "current_tube_ghost.stl"))
    (OUT / "parts_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def volume_summary() -> dict:
    chassis = math.pi * (CHASSIS_OD / 2) ** 2 * CHASSIS_LEN
    current = math.pi * (CURRENT_OD / 2) ** 2 * CURRENT_LEN
    # Lasers fully inside chassis; electronics excluded from head volume
    return {
        "study_head_volume_mm3": chassis,
        "electronics_excluded_from_head": True,
        "current_tube_mm3": current,
        "ratio_current_over_study": current / chassis,
        "notes": "Head volume is chassis exterior envelope. Lasers fit inside ID. Electronics placeholder is remote.",
    }


def main() -> None:
    parts = build_parts()
    export_parts(parts)
    vols = volume_summary()
    text = "\n".join(
        [
            "Compact laser study volume summary [C] (pass 3)",
            f"study chassis OD={CHASSIS_OD} mm ID={CHASSIS_ID:.3f} mm L={CHASSIS_LEN} mm clear_bore={CLEAR_BORE} mm",
            f"study_head_volume_mm3={vols['study_head_volume_mm3']:.3e}",
            f"current_tube_mm3={vols['current_tube_mm3']:.3e}",
            f"ratio_current_over_study={vols['ratio_current_over_study']:.2f}",
            "optical_path: CPS doglegs -> dichroics -> hollow Dove carrier -> exit window",
            "electronics placeholder excluded from head volume (remote brick)",
            "Caleb approved scaling for this laser variant (Dec 7, 2026).",
            f"part_count={len(parts)}",
        ]
    ) + "\n"
    (OUT / "volume_summary.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
