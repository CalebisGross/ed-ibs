"""Clash screen for moving-head yoke parts only (modeled)."""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "models" / "generated" / "parts"
MAN = ROOT / "models" / "generated" / "mover_manifest.json"
OUT = ROOT / "models" / "generated" / "mover_clearance_report.json"

ALLOWED = {
    frozenset({"pan_tube", "slip_ring"}),
    frozenset({"pan_tube", "pan_pulley_column"}),
    frozenset({"pan_tube", "yoke_bridge"}),
    frozenset({"yoke_arm_pos", "yoke_bridge"}),
    frozenset({"yoke_arm_neg", "yoke_bridge"}),
    frozenset({"yoke_arm_pos", "tilt_shaft"}),
    frozenset({"yoke_arm_neg", "tilt_shaft"}),
    frozenset({"tilt_shaft", "tilt_pulley_shaft"}),
    frozenset({"tilt_shaft", "head_envelope"}),
    frozenset({"head_envelope", "head_bore_hint"}),
    frozenset({"pan_motor_NEMA14", "pan_pulley_motor"}),
    frozenset({"tilt_motor_NEMA11", "tilt_pulley_motor"}),
    frozenset({"mover_base", "pan_tube"}),
    frozenset({"mover_base", "pan_motor_NEMA14"}),
}


def load_mesh(path: Path) -> trimesh.Trimesh:
    m = trimesh.load_mesh(path, force="mesh")
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.geometry.values()))
    return m


def aabb_overlap(a, b, pad=0.05) -> bool:
    amin, amax = a.bounds
    bmin, bmax = b.bounds
    return bool(np.all(amax + pad >= bmin) and np.all(bmax + pad >= amin))


def min_distance(a, b, samples=60) -> float:
    va, vb = a.vertices, b.vertices
    if len(va) == 0 or len(vb) == 0:
        return float("inf")
    idx_a = np.linspace(0, len(va) - 1, min(samples, len(va)), dtype=int)
    idx_b = np.linspace(0, len(vb) - 1, min(samples, len(vb)), dtype=int)
    da, db = va[idx_a], vb[idx_b]
    best = float("inf")
    for p in da:
        best = min(best, float(np.linalg.norm(db - p, axis=1).min()))
    try:
        if a.is_volume and np.any(a.contains(db[:15])):
            return -1.0
        if b.is_volume and np.any(b.contains(da[:15])):
            return -1.0
    except Exception:
        pass
    return best


def main():
    man = json.loads(MAN.read_text())
    meshes = {}
    for p in man["parts"]:
        stl = ROOT / p["stl"]
        if stl.exists():
            meshes[p["name"]] = load_mesh(stl)

    clashes = []
    contacts = []
    near = []
    for na, nb in combinations(meshes.keys(), 2):
        a, b = meshes[na], meshes[nb]
        if not aabb_overlap(a, b):
            continue
        d = min_distance(a, b)
        key = frozenset({na, nb})
        if d < 0:
            if key in ALLOWED:
                contacts.append({"a": na, "b": nb, "distance_mm": d})
            else:
                clashes.append({"a": na, "b": nb, "distance_mm": d})
        elif d < 0.15:
            if key in ALLOWED:
                contacts.append({"a": na, "b": nb, "distance_mm": d})
            else:
                clashes.append({"a": na, "b": nb, "distance_mm": d})
        elif d < 0.5:
            near.append({"a": na, "b": nb, "distance_mm": d})

    report = {
        "method": "AABB + sampled distance (mover parts only)",
        "part_count": len(meshes),
        "clashes": clashes,
        "allowed_mates": contacts,
        "near_misses_0.15_to_0.5mm": near,
        "notes": [
            "Modeled check only.",
            "Head internals are excluded; head_envelope is a solid stand-in.",
        ],
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print("mover parts", len(meshes), "clashes", len(clashes), "near", len(near))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
