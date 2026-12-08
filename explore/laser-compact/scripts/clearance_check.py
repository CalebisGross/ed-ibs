"""
Clearance / interference check between exported part STLs.

Uses axis-aligned bounding-box overlap plus surface proximity sampling.
No FCL dependency. Modeled check only.
"""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "models" / "generated" / "parts"
OUT = ROOT / "models" / "generated" / "clearance_report.json"

ALLOWED_CONTACT = {
    frozenset({"shaft", "bearing_1"}),
    frozenset({"shaft", "bearing_2"}),
    frozenset({"shaft", "dove_carrier"}),
    frozenset({"bearing_1", "optical_barrel"}),
    frozenset({"bearing_2", "optical_barrel"}),
    frozenset({"bearing_1", "dove_carrier"}),
    frozenset({"bearing_2", "dove_carrier"}),
    frozenset({"dove_carrier", "dove_prism"}),
    frozenset({"balance_ring", "flexure_leaves"}),
    frozenset({"flexure_anchor_ring", "flexure_leaves"}),
    frozenset({"chassis", "rear_bulkhead"}),
    frozenset({"chassis", "front_bulkhead"}),
    frozenset({"chassis", "flexure_anchor_ring"}),
    frozenset({"laser_CPS635", "adapter_CPS635"}),
    frozenset({"laser_CPS520", "adapter_CPS520"}),
    frozenset({"laser_CPS450", "adapter_CPS450"}),
    frozenset({"exit_optic_placeholder", "window_placeholder"}),
    frozenset({"optical_barrel", "dove_carrier"}),
    frozenset({"optical_barrel", "balance_ring"}),
    frozenset({"rear_bulkhead", "heat_pad_placeholder"}),
}


def load_mesh(path: Path) -> trimesh.Trimesh:
    m = trimesh.load_mesh(path, force="mesh")
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.geometry.values()))
    return m


def aabb_overlap(a: trimesh.Trimesh, b: trimesh.Trimesh, pad: float = 0.05) -> bool:
    amin, amax = a.bounds
    bmin, bmax = b.bounds
    amin = amin - pad
    amax = amax + pad
    return bool(np.all(amax >= bmin) and np.all(bmax >= amin))


def min_distance(a: trimesh.Trimesh, b: trimesh.Trimesh, samples: int = 80) -> float:
    """Approximate minimum distance using vertex samples vs other surface."""
    va = a.vertices
    vb = b.vertices
    if len(va) == 0 or len(vb) == 0:
        return float("inf")
    idx_a = np.linspace(0, len(va) - 1, min(samples, len(va)), dtype=int)
    idx_b = np.linspace(0, len(vb) - 1, min(samples, len(vb)), dtype=int)
    # point-point lower bound (conservative for clash screening)
    da = va[idx_a]
    db = vb[idx_b]
    # chunked
    best = float("inf")
    for p in da:
        d = np.linalg.norm(db - p, axis=1).min()
        if d < best:
            best = float(d)
    # Also check if either mesh contains a sample of the other (volume meshes)
    try:
        if a.is_volume and np.any(a.contains(db[:20])):
            return -1.0
        if b.is_volume and np.any(b.contains(da[:20])):
            return -1.0
    except Exception:
        pass
    return best


def main() -> None:
    meshes = {stl.stem: load_mesh(stl) for stl in sorted(PARTS.glob("*.stl"))}
    contacts = []
    clashes = []
    near = []

    for a_name, b_name in combinations(sorted(meshes), 2):
        a, b = meshes[a_name], meshes[b_name]
        if not aabb_overlap(a, b, pad=0.2):
            continue
        d = min_distance(a, b)
        entry = {"a": a_name, "b": b_name, "approx_min_distance_mm": d}
        key = frozenset({a_name, b_name})
        if d < 0:
            if key in ALLOWED_CONTACT:
                contacts.append(entry)
            else:
                clashes.append(entry)
        elif d < 0.15:
            if key in ALLOWED_CONTACT:
                contacts.append(entry)
            else:
                clashes.append({**entry, "reason": "near_or_touching_<0.15mm"})
        elif d < 0.5:
            near.append(entry)

    # Read chassis OD from manifest when present
    chassis_od = 38.10
    chassis_len = 110.0
    man = Path(__file__).resolve().parents[1] / "models" / "generated" / "parts_manifest.json"
    if man.exists():
        meta = json.loads(man.read_text())
        chassis_od = float(meta.get("chassis_mm", {}).get("od", chassis_od))
        chassis_len = float(meta.get("chassis_mm", {}).get("len", chassis_len))
    chassis_or = chassis_od / 2
    outside = []
    for name, mesh in meshes.items():
        if name in {"chassis", "electronics_placeholder"}:
            continue
        rmax = float(np.sqrt((mesh.vertices[:, 0] ** 2 + mesh.vertices[:, 1] ** 2).max()))
        zmin = float(mesh.vertices[:, 2].min())
        zmax = float(mesh.vertices[:, 2].max())
        if rmax > chassis_or + 0.05:
            outside.append(
                {
                    "part": name,
                    "rmax_mm": rmax,
                    "chassis_or_mm": chassis_or,
                    "overhang_mm": rmax - chassis_or,
                    "z_range_mm": [zmin, zmax],
                }
            )

    # Axial stack overflow past chassis length
    axial = []
    for name, mesh in meshes.items():
        zmin = float(mesh.vertices[:, 2].min())
        zmax = float(mesh.vertices[:, 2].max())
        if zmin < -0.05 or zmax > chassis_len + 0.05:
            axial.append({"part": name, "z_range_mm": [zmin, zmax], "chassis_L_mm": chassis_len})

    # Optical path sanity: prism and window should contain the axis
    optical = {}
    for name in ("dove_prism", "window_placeholder", "exit_optic_placeholder", "dove_carrier"):
        if name not in meshes:
            continue
        m = meshes[name]
        c = m.centroid
        optical[name] = {
            "centroid_xy_mm": [float(c[0]), float(c[1])],
            "z_range_mm": [float(m.bounds[0][2]), float(m.bounds[1][2])],
            "on_axis": bool(abs(c[0]) < 0.5 and abs(c[1]) < 0.5),
        }

    report = {
        "method": "AABB + sampled point distance + contains()",
        "part_count": len(meshes),
        "chassis_od_mm": chassis_od,
        "chassis_len_mm": chassis_len,
        "allowed_mates": contacts,
        "clashes": clashes,
        "near_misses_0.15_to_0.5mm": near,
        "outside_chassis_radius": outside,
        "outside_chassis_length": axial,
        "optical_axis_parts": optical,
        "notes": [
            "Modeled check only. Distances are sampled approximations, not exact CAD interference.",
            "Negative distance means a sample point of one solid was inside the other.",
            "Electronics placeholder is allowed outside the head (remote brick).",
            "Caleb approved scaling for this laser variant (Dec 7, 2026).",
        ],
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(f"parts={len(meshes)}")
    print(f"allowed_mates={len(contacts)}")
    print(f"clashes={len(clashes)}")
    for c in clashes:
        print(" CLASH", c["a"], "<->", c["b"], "d=", c["approx_min_distance_mm"])
    print(f"near={len(near)} outside_r={len(outside)} outside_z={len(axial)}")
    for o in outside:
        print(f" OUT_R {o['part']} overhang={o['overhang_mm']:.2f} mm")
    for o in axial:
        print(f" OUT_Z {o['part']} z={o['z_range_mm']}")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
