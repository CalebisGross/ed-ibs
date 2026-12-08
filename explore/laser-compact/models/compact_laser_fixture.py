"""
Scaled compact laser ED-IBS study model (CadQuery), pass 2.

Caleb Dec 7, 2026: approved scaling this laser variant to realistic sizes.
Main locked targets / EscapementSolver / user-specification stay untouched.

Sizing math: explore/laser-compact/scripts/sizing_math.py
Catalog dims: docs/explore/laser-compact/BOM.md

Undefined items are labeled placeholder envelopes.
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

# --- Scaled study envelope from sizing_math.py [C/T] ---
CHASSIS_OD = 31.75  # 1.250 in tube stock [S/T]
CHASSIS_ID = 29.261  # 0.049 in wall [S/T]
CHASSIS_LEN = 105.0  # [T] lengthened to cover exit window stack

CLEAR_BORE = 6.0  # [T] laser clear aperture

# Optical barrel (custom / cut tube) [T]
BARREL_OD = 14.0
BARREL_ID = 11.0
BARREL_LEN = 48.0
BARREL_Z0 = 42.0

# Shaft 6 mm class [T catalog trade]; cut length [T]
SHAFT_D = 6.0
SHAFT_L = 40.0
SHAFT_Z0 = 46.0

# Bearings trade 686: 6 x 13 x 3.5 mm [S typical]; PN TBD on McMaster
BEARING_ID = 6.0
BEARING_OD = 13.0
BEARING_W = 3.5

# Dove Edmund #49-424 [S]
PRISM_A = 5.0
PRISM_L = 20.64

# Carrier custom around prism [T]
CARRIER_OD = 12.0
CARRIER_ID = 6.2
CARRIER_L = 26.0

# CPS lasers [S] housing is 40 mm; in this stack the rear bay only fits 36 mm
# before the combiner, so the model uses the catalog diameter and a clipped
# length with the overhang called out in clearance notes [T].
LASER_D = 11.0
LASER_L = 36.0  # clipped from catalog 40 mm to clear combiner/shaft [T]
LASER_L_CATALOG = 40.0

# Prefer compact adapters over full MK11F in-head [T]
# AD11F is an adapter; footprint modeled as Ø16 x 6 collar [A envelope from Ø11 family]
ADAPTER_OD = 16.0
ADAPTER_L = 6.0

# Balance from sizing [C/T]
BALANCE_OD = 30.0
BALANCE_ID = 17.0
BALANCE_H = 4.0
LEAF_T = 0.127  # 0.005 in [S]
LEAF_W = 1.2
LEAF_L = 12.0

# Escapement scaled down [T]; module ~0.25, Z=15 -> pitch dia ~3.75, OD ~4.5-5
WHEEL_OD = 6.0
WHEEL_H = 0.8
PALLET_ENV = (6.0, 3.5, 2.5)  # placeholder

# Indexer placeholder (scaled D-07) [placeholder]
INDEXER_ENV = (10.0, 6.0, 7.0)

# Electronics placeholder [placeholder]
ELEC_ENV = (24.0, 14.0, 8.0)

# Heat pad under laser triad [placeholder]
HEAT_PAD = (22.0, 22.0, 1.0)

# Exit optic + window [placeholder]
EXIT_OD = 14.0
EXIT_L = 12.0
WINDOW_D = 14.0
WINDOW_T = 2.0

# Combiner bay [placeholder]
COMBINER = (20.0, 20.0, 6.0)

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


def build_parts() -> list[Part]:
    parts: list[Part] = []

    parts.append(
        Part(
            "chassis",
            "catalog_stock",
            (0.42, 0.45, 0.50),
            "1.250 in OD x 0.049 wall tube cut to 100 mm [S/T]",
            _tube(CHASSIS_OD, CHASSIS_ID, CHASSIS_LEN, 0.0),
        )
    )
    parts.append(
        Part(
            "rear_bulkhead",
            "study",
            (0.32, 0.34, 0.38),
            "Rear bulkhead [T]",
            _tube(CHASSIS_OD, 10.0, 3.0, 0.0),
        )
    )
    parts.append(
        Part(
            "heat_pad_placeholder",
            "placeholder",
            (0.90, 0.40, 0.15),
            "Thermal pad / heat path under lasers [placeholder]",
            _box(HEAT_PAD, (0.0, 0.0, 4.5)),
        )
    )

    # Laser triad: larger pitch so Ø11 housings clear the future shaft axis and
    # each other; adapters use a smaller collar to avoid mutual clash [C/T].
    spacing = 14.5
    triad_r = spacing / math.sqrt(3.0)
    laser_z = 4.0
    adapter_od = 13.0  # tighter than AD11 family plate; clamp collar [T]
    specs = [
        ("laser_CPS635", 0.0, (0.90, 0.18, 0.18)),
        ("laser_CPS520", 120.0, (0.18, 0.78, 0.28)),
        ("laser_CPS450", 240.0, (0.22, 0.38, 0.95)),
    ]
    for name, ang, col in specs:
        x = triad_r * math.cos(math.radians(ang))
        y = triad_r * math.sin(math.radians(ang))
        parts.append(
            Part(
                name,
                "catalog",
                col,
                f"Thorlabs CPS Ø11; catalog L={LASER_L_CATALOG} mm [S], modeled L={LASER_L} mm clipped for bay [T]",
                _cyl(LASER_D, LASER_L, laser_z, x, y),
            )
        )
        parts.append(
            Part(
                name.replace("laser_", "adapter_"),
                "catalog",
                (0.25, 0.25, 0.28),
                "Compact Ø11 clamp collar envelope [T] (full MK11F/M kept external)",
                _cyl(adapter_od, ADAPTER_L, laser_z, x, y),
            )
        )

    parts.append(
        Part(
            "combiner_placeholder",
            "placeholder",
            (0.65, 0.25, 0.75),
            "Dichroic / combiner bay [placeholder undefined]",
            _box(COMBINER, (0.0, 0.0, laser_z + LASER_L + 3.0)),
        )
    )

    parts.append(
        Part(
            "optical_barrel",
            "study",
            (0.72, 0.74, 0.78),
            f"Optical barrel OD{BARREL_OD}/ID{BARREL_ID} clear path {CLEAR_BORE} mm [T]",
            _tube(BARREL_OD, BARREL_ID, BARREL_LEN, BARREL_Z0),
        )
    )
    parts.append(
        Part(
            "shaft",
            "catalog",
            (0.55, 0.55, 0.60),
            "6 mm precision shaft cut to 40 mm [T catalog trade]",
            _cyl(SHAFT_D, SHAFT_L, SHAFT_Z0),
        )
    )

    b1 = SHAFT_Z0 + 2.0
    b2 = SHAFT_Z0 + SHAFT_L - BEARING_W - 2.0
    for i, z in enumerate((b1, b2), 1):
        parts.append(
            Part(
                f"bearing_{i}",
                "catalog",
                (0.95, 0.80, 0.20),
                "Bearing trade 686 6x13x3.5 mm [S typical]",
                _tube(BEARING_OD, BEARING_ID, BEARING_W, z),
            )
        )

    carrier_z = SHAFT_Z0 + (SHAFT_L - CARRIER_L) / 2
    parts.append(
        Part(
            "dove_carrier",
            "study",
            (0.40, 0.58, 0.48),
            "Custom Dove carrier [T]",
            _tube(CARRIER_OD, CARRIER_ID, CARRIER_L, carrier_z),
        )
    )
    prism_z = carrier_z + (CARRIER_L - PRISM_L) / 2
    parts.append(
        Part(
            "dove_prism",
            "catalog",
            (0.70, 0.90, 1.00),
            "Edmund #49-424 5x5x20.64 mm [S]",
            cq.Workplane("XY")
            .workplane(offset=prism_z)
            .box(PRISM_A, PRISM_A, PRISM_L, centered=(True, True, False)),
        )
    )

    bal_z = BARREL_Z0 + 22.0
    parts.append(
        Part(
            "balance_ring",
            "study",
            (0.50, 0.62, 0.82),
            "Scaled balance OD30/ID17 x 4 [T]; f0~10.3 Hz [C sizing_math]",
            _tube(BALANCE_OD, BALANCE_ID, BALANCE_H, bal_z),
        )
    )
    leaf_z = bal_z + (BALANCE_H - LEAF_W) / 2
    # Leaves sit in the radial gap between balance OD and anchor ID.
    # Free span target 12 mm [T]; radial gap here is smaller, so span is clipped to fit [C].
    anchor_id = BALANCE_OD + 1.0
    anchor_od = CHASSIS_ID - 0.6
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
            (0.75, 0.75, 0.78),
            f"0.005 in Ti shim leaves b=1.2; modeled span {leaf_span:.2f} mm inside gap (sizing L0=12 mm) [S/T/C]",
            leaves,
        )
    )

    # Fixed outer flexure rim (anchor) [T]
    parts.append(
        Part(
            "flexure_anchor_ring",
            "study",
            (0.45, 0.48, 0.55),
            "Flexure anchor ring inside chassis [T]",
            _tube(anchor_od, anchor_id, BALANCE_H, bal_z),
        )
    )

    wheel_x = BARREL_OD / 2 + WHEEL_OD / 2 + 1.0
    wheel_z = bal_z + 6.0
    parts.append(
        Part(
            "escape_wheel",
            "study",
            (0.88, 0.72, 0.25),
            "Scaled escape wheel OD6 x 0.8 [T]",
            _cyl(WHEEL_OD, WHEEL_H, wheel_z, wheel_x, 0.0),
        )
    )
    parts.append(
        Part(
            "pallet_placeholder",
            "placeholder",
            (0.92, 0.45, 0.45),
            "Pallet fork envelope [placeholder]",
            _box(PALLET_ENV, (wheel_x + 2.0, 3.0, wheel_z + 1.5)),
        )
    )
    parts.append(
        Part(
            "indexer_placeholder",
            "placeholder",
            (0.95, 0.55, 0.12),
            "Indexer envelope [placeholder; D-07 geometry undefined]",
            _box(INDEXER_ENV, (0.0, -(BARREL_OD / 2 + 4.5), carrier_z + CARRIER_L / 2)),
        )
    )
    parts.append(
        Part(
            "electronics_placeholder",
            "placeholder",
            (0.15, 0.72, 0.55),
            "Electronics bay [placeholder]; may sit external on touring unit",
            _box(ELEC_ENV, (0.0, CHASSIS_OD / 2 + ELEC_ENV[1] / 2 - 1.0, 18.0)),
        )
    )

    front = BARREL_Z0 + BARREL_LEN + 1.0  # 1 mm air gap after barrel [T]
    parts.append(
        Part(
            "exit_optic_placeholder",
            "placeholder",
            (0.55, 0.82, 0.92),
            "Exit optic / diffuser [placeholder]",
            _cyl(EXIT_OD, EXIT_L, front),
        )
    )
    parts.append(
        Part(
            "window_placeholder",
            "placeholder",
            (0.85, 0.95, 1.0),
            "Front window [placeholder]",
            _cyl(WINDOW_D, WINDOW_T, front + EXIT_L),
        )
    )
    parts.append(
        Part(
            "front_bulkhead",
            "study",
            (0.32, 0.34, 0.38),
            "Front bulkhead [T]",
            _tube(CHASSIS_OD, WINDOW_D - 1.0, 3.0, CHASSIS_LEN - 3.0),
        )
    )

    # Ghost of current fixture for scale exports (separate file only)
    return parts


def export_parts(parts: list[Part]) -> dict:
    manifest = {
        "approval": "Caleb Dec 7, 2026: scale laser-compact variant to realistic sizes",
        "chassis_mm": {"od": CHASSIS_OD, "id": CHASSIS_ID, "len": CHASSIS_LEN},
        "clear_bore_mm": CLEAR_BORE,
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

    # Current tube ghost for scale compare
    current = _tube(CURRENT_OD, CURRENT_OD - 4.0, CURRENT_LEN, 0.0)
    exporters.export(current, str(OUT / "current_tube_ghost.stl"))

    (OUT / "parts_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def volume_summary() -> dict:
    chassis = math.pi * (CHASSIS_OD / 2) ** 2 * CHASSIS_LEN
    current = math.pi * (CURRENT_OD / 2) ** 2 * CURRENT_LEN
    return {
        "study_chassis_mm3": chassis,
        "current_tube_mm3": current,
        "ratio_current_over_study": current / chassis,
        "f0_Hz_from_sizing": 10.34,
        "curb_band_Hz": [9.57, 12.66],
        "note": "f0/band from sizing_math leaf L0=12 mm; CAD leaf span may clip to radial gap",
    }


def main() -> None:
    parts = build_parts()
    export_parts(parts)
    vols = volume_summary()
    text = "\n".join(
        [
            "Compact laser study volume summary [C] (scaled pass 2)",
            f"study chassis OD={CHASSIS_OD} mm L={CHASSIS_LEN} mm clear_bore={CLEAR_BORE} mm",
            f"study_chassis_mm3={vols['study_chassis_mm3']:.3e}",
            f"current_tube_mm3={vols['current_tube_mm3']:.3e}",
            f"ratio_current_over_study={vols['ratio_current_over_study']:.2f}",
            f"oscillator f0≈{vols['f0_Hz_from_sizing']} Hz, curb≈{vols['curb_band_Hz']} Hz [C sizing_math]",
            "Caleb approved scaling for this laser variant (Dec 7, 2026).",
            "States: modeled only. Not verified hardware.",
            f"part_count={len(parts)}",
        ]
    ) + "\n"
    (OUT / "volume_summary.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
