"""
Parametric compact laser ED-IBS study model (CadQuery).

Exploration only. Uses catalog dimensions where cited.
Not manufacturing-ready. Not validated.

Sources for dimensions (see docs/explore/laser-compact/BOM.md):
- Thorlabs CPS635 housing: Ø11.0 x 40.0 mm [S Thorlabs 2026-12-08]
- Edmund #49-424 Dove: 5.00 x 5.00 x 20.64 mm [S Edmund]
- McMaster 6700 bearing: 10 x 15 x 3 mm [S McMaster listing]
- McMaster 9056K89 tube family: 1.000 in OD x 0.930 in ID (0.035 in wall) [S McMaster listing]
  Used here as the optical carrier tube stock size [T].
- Chassis tube for this study: 40 mm OD x 36 mm ID x 110 mm [T]
  (larger than the 1 in optical insert so the balance ring and escapement fit beside the bore)

Run (cad venv):
  ~/.local/share/ed-ibs/laser-compact-cad-venv/bin/python compact_laser_fixture.py
"""

from __future__ import annotations

from pathlib import Path

import cadquery as cq
from cadquery import exporters

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "models" / "generated"
RENDER = ROOT / "renders"
OUT.mkdir(parents=True, exist_ok=True)
RENDER.mkdir(parents=True, exist_ok=True)

# --- Catalog / study parameters (mm) ---
CHASSIS_OD = 40.0  # [T]
CHASSIS_ID = 36.0  # [T]
CHASSIS_LEN = 110.0  # [T]

# Optical insert from McMaster 1" x 0.035" wall tube stock (9056K89 family) [S]
INSERT_OD = 25.4  # 1.000 in [S]
INSERT_ID = 23.62  # 0.930 in [S]
INSERT_LEN = 70.0  # cut length [T]

BEARING_ID = 10.0  # [S 6700]
BEARING_OD = 15.0  # [S 6700]
BEARING_W = 3.0  # [S 6700]

PRISM_A = 5.0  # [S #49-424]
PRISM_L = 20.64  # [S #49-424]

LASER_D = 11.0  # [S CPS635]
LASER_L = 40.0  # [S CPS635]

BALANCE_OD = 34.0  # [T] fits inside chassis ID with clearance
BALANCE_ID = 26.0  # [T] clears insert
BALANCE_H = 6.0  # [T]
LEAF_T = 0.25  # [T] near 0.010 in shim (McMaster 5747T35) [S]
LEAF_W = 4.0  # [T]
LEAF_L = 12.0  # [T]

WHEEL_OD = 14.8  # [S Gemini ED-05 scale]
WHEEL_H = 1.2  # [S]


def chassis_tube() -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .circle(CHASSIS_OD / 2)
        .circle(CHASSIS_ID / 2)
        .extrude(CHASSIS_LEN)
    )


def optical_insert() -> cq.Workplane:
    z0 = (CHASSIS_LEN - INSERT_LEN) / 2
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .circle(INSERT_OD / 2)
        .circle(INSERT_ID / 2)
        .extrude(INSERT_LEN)
    )


def bearing_ring(z: float) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .workplane(offset=z)
        .circle(BEARING_OD / 2)
        .circle(BEARING_ID / 2)
        .extrude(BEARING_W)
    )


def dove_prism() -> cq.Workplane:
    """Approximate Dove as a rectangular bar of catalog A x A x B."""
    z0 = (CHASSIS_LEN - PRISM_L) / 2
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .box(PRISM_A, PRISM_A, PRISM_L, centered=(True, True, False))
    )


def laser_module(x: float, y: float) -> cq.Workplane:
    """CPS-class cylinder at the rear bulkhead plane."""
    return (
        cq.Workplane("XY")
        .workplane(offset=-2.0)
        .center(x, y)
        .circle(LASER_D / 2)
        .extrude(LASER_L)
    )


def balance_ring() -> cq.Workplane:
    z0 = CHASSIS_LEN * 0.55
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .circle(BALANCE_OD / 2)
        .circle(BALANCE_ID / 2)
        .extrude(BALANCE_H)
    )


def flexure_leaves() -> cq.Workplane:
    z0 = CHASSIS_LEN * 0.55 + (BALANCE_H - LEAF_W) / 2
    leaf = (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .box(LEAF_L, LEAF_T, LEAF_W, centered=(True, True, False))
    )
    leaves = leaf
    for ang in (45, 135, 225, 315):
        leaves = leaves.union(leaf.rotate((0, 0, 0), (0, 0, 1), ang))
    return leaves


def escape_wheel() -> cq.Workplane:
    # Offset to the side of the insert, Gemini-scale wheel [S]
    return (
        cq.Workplane("XY")
        .workplane(offset=CHASSIS_LEN * 0.62)
        .center(INSERT_OD / 2 + WHEEL_OD / 2 + 1.0, 0)
        .circle(WHEEL_OD / 2)
        .extrude(WHEEL_H)
    )


def assembly() -> cq.Workplane:
    # Lasers packed as a triangular triad behind the insert [T]
    r = 7.5
    lasers = laser_module(r, 0)
    lasers = lasers.union(laser_module(-r * 0.5, r * 0.866))
    lasers = lasers.union(laser_module(-r * 0.5, -r * 0.866))

    z_b1 = (CHASSIS_LEN - INSERT_LEN) / 2 + 2.0
    z_b2 = (CHASSIS_LEN + INSERT_LEN) / 2 - BEARING_W - 2.0

    model = chassis_tube()
    model = model.union(optical_insert())
    model = model.union(bearing_ring(z_b1))
    model = model.union(bearing_ring(z_b2))
    model = model.union(dove_prism())
    model = model.union(lasers)
    model = model.union(balance_ring())
    model = model.union(flexure_leaves())
    model = model.union(escape_wheel())
    return model


def render_png(stl_path: Path, png_path: Path) -> None:
    """Simple matplotlib render from STL vertices (no GUI)."""
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import matplotlib.pyplot as plt
    import struct

    # Minimal binary STL reader
    raw = stl_path.read_bytes()
    if raw[:5] == b"solid" and b"\x00" not in raw[:80]:
        # ASCII unlikely from CadQuery; fall back
        raise RuntimeError("ASCII STL not expected")
    n = struct.unpack_from("<I", raw, 80)[0]
    tris = []
    off = 84
    for _ in range(n):
        # normal (3f) + 3 vertices (9f) + attr (H)
        vals = struct.unpack_from("<12fH", raw, off)
        verts = [
            (vals[3], vals[4], vals[5]),
            (vals[6], vals[7], vals[8]),
            (vals[9], vals[10], vals[11]),
        ]
        tris.append(verts)
        off += 50

    fig = plt.figure(figsize=(8, 8), dpi=120)
    ax = fig.add_subplot(111, projection="3d")
    coll = Poly3DCollection(tris, alpha=0.85)
    coll.set_facecolor((0.55, 0.58, 0.62))
    coll.set_edgecolor((0.15, 0.15, 0.18))
    ax.add_collection3d(coll)
    pts = np.array([v for t in tris for v in t])
    mins = pts.min(axis=0)
    maxs = pts.max(axis=0)
    centers = (mins + maxs) / 2
    span = (maxs - mins).max() / 2
    ax.set_xlim(centers[0] - span, centers[0] + span)
    ax.set_ylim(centers[1] - span, centers[1] + span)
    ax.set_zlim(centers[2] - span, centers[2] + span)
    ax.set_xlabel("X mm")
    ax.set_ylabel("Y mm")
    ax.set_zlabel("Z mm")
    ax.set_title("Compact laser ED-IBS study [modeled]")
    ax.view_init(elev=22, azim=35)
    fig.tight_layout()
    fig.savefig(png_path, facecolor="white")
    plt.close(fig)

    # Second view
    fig = plt.figure(figsize=(8, 8), dpi=120)
    ax = fig.add_subplot(111, projection="3d")
    coll = Poly3DCollection(tris, alpha=0.85)
    coll.set_facecolor((0.45, 0.62, 0.70))
    coll.set_edgecolor((0.12, 0.12, 0.14))
    ax.add_collection3d(coll)
    ax.set_xlim(centers[0] - span, centers[0] + span)
    ax.set_ylim(centers[1] - span, centers[1] + span)
    ax.set_zlim(centers[2] - span, centers[2] + span)
    ax.set_xlabel("X mm")
    ax.set_ylabel("Y mm")
    ax.set_zlabel("Z mm")
    ax.set_title("Compact laser ED-IBS study, end view [modeled]")
    ax.view_init(elev=8, azim=90)
    fig.tight_layout()
    fig.savefig(png_path.with_name(png_path.stem + "_end.png"), facecolor="white")
    plt.close(fig)


def volume_mm3() -> dict[str, float]:
    chassis = 3.1415926535 * ((CHASSIS_OD / 2) ** 2) * CHASSIS_LEN
    current = 3.1415926535 * (60.0**2) * 280.0  # OD 120 x L 280 [S]
    return {
        "study_chassis_mm3": chassis,
        "current_tube_mm3": current,
        "ratio_current_over_study": current / chassis,
    }


def main() -> None:
    model = assembly()
    stl = OUT / "compact_laser_fixture.stl"
    step = OUT / "compact_laser_fixture.step"
    exporters.export(model, str(stl))
    exporters.export(model, str(step))
    png = RENDER / "compact_laser_fixture.png"
    render_png(stl, png)
    vols = volume_mm3()
    summary = OUT / "volume_summary.txt"
    summary.write_text(
        "\n".join(
            [
                "Compact laser study volume summary [C from dimensions above]",
                f"study chassis OD={CHASSIS_OD} mm L={CHASSIS_LEN} mm",
                f"study_chassis_mm3={vols['study_chassis_mm3']:.3e}",
                f"current_tube_mm3 (OD120 x L280)={vols['current_tube_mm3']:.3e}",
                f"ratio_current_over_study={vols['ratio_current_over_study']:.2f}",
                "States: modeled geometry only. Not verified hardware.",
            ]
        )
        + "\n"
    )
    print(summary.read_text())
    print("Wrote", stl)
    print("Wrote", step)
    print("Wrote", png)
    print("Wrote", png.with_name(png.stem + "_end.png"))


if __name__ == "__main__":
    main()
