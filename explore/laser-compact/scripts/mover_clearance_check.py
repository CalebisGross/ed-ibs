"""
Static + swept-volume clearance for the compact moving head [modeled].

Gates on min clearance >= clear_margin_mm from mover_manifest (default 3 mm).
Sweeps:
  - head through full tilt range against yoke+fixed (except allowed mates)
  - yoke+head through full pan against fixed parts

  python explore/laser-compact/scripts/mover_clearance_check.py
"""

from __future__ import annotations

import json
import math
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix

ROOT = Path(__file__).resolve().parents[1]
MAN = ROOT / "models" / "generated" / "mover_manifest.json"
OUT = ROOT / "models" / "generated" / "mover_clearance_report.json"

ALLOWED_STATIC = {
    frozenset({"mover_base", "pan_bearing_post"}),
    frozenset({"mover_base", "slip_ring"}),
    frozenset({"pan_bearing_post", "slip_ring"}),
    frozenset({"pan_bearing_post", "pan_flange"}),
    frozenset({"pan_flange", "pan_pulley_column"}),
    frozenset({"pan_motor_NEMA14", "pan_pulley_motor"}),
    frozenset({"yoke_arm_pos", "yoke_bridge"}),
    frozenset({"yoke_arm_neg", "yoke_bridge"}),
    frozenset({"yoke_arm_pos", "tilt_shaft"}),
    frozenset({"yoke_arm_neg", "tilt_shaft"}),
    frozenset({"yoke_arm_pos", "tilt_motor_NEMA11"}),
    frozenset({"yoke_arm_pos", "tilt_pulley_shaft"}),
    frozenset({"tilt_shaft", "tilt_pulley_shaft"}),
    frozenset({"tilt_shaft", "head_envelope"}),
    frozenset({"head_envelope", "head_bore_hint"}),
    frozenset({"tilt_motor_NEMA11", "tilt_pulley_motor"}),
    frozenset({"tilt_motor_NEMA11", "tilt_pulley_shaft"}),
    frozenset({"tilt_pulley_motor", "tilt_pulley_shaft"}),
    frozenset({"yoke_arm_pos", "tilt_pulley_motor"}),
    frozenset({"pan_flange", "yoke_bridge"}),
    frozenset({"pan_flange", "yoke_arm_pos"}),
    frozenset({"pan_flange", "yoke_arm_neg"}),
    frozenset({"mover_base", "pan_home_sensor"}),
    frozenset({"pan_flange", "pan_home_flag"}),
    frozenset({"yoke_arm_pos", "tilt_home_sensor"}),
    frozenset({"tilt_shaft", "tilt_home_flag"}),
    frozenset({"tilt_home_sensor", "tilt_home_flag"}),
    frozenset({"pan_home_sensor", "pan_home_flag"}),
    frozenset({"tilt_pulley_shaft", "tilt_home_flag"}),
    frozenset({"tilt_pulley_shaft", "tilt_home_sensor"}),
}


def load_mesh(path: Path) -> trimesh.Trimesh:
    m = trimesh.load_mesh(path, force="mesh")
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.geometry.values()))
    m = m.copy()
    return m


def aabb_overlap(a, b, pad=0.2) -> bool:
    amin, amax = a.bounds
    bmin, bmax = b.bounds
    return bool(np.all(amax + pad >= bmin) and np.all(bmax + pad >= amin))


def min_distance(a: trimesh.Trimesh, b: trimesh.Trimesh, samples: int = 80) -> float:
    va, vb = np.asarray(a.vertices), np.asarray(b.vertices)
    if len(va) == 0 or len(vb) == 0:
        return float("inf")
    idx_a = np.linspace(0, len(va) - 1, min(samples, len(va)), dtype=int)
    idx_b = np.linspace(0, len(vb) - 1, min(samples, len(vb)), dtype=int)
    da, db = va[idx_a], vb[idx_b]
    # nearest vertex-vertex
    best = float("inf")
    # chunked to limit memory
    for i in range(0, len(da), 20):
        chunk = da[i : i + 20]
        d = np.linalg.norm(chunk[:, None, :] - db[None, :, :], axis=2).min()
        best = min(best, float(d))
    try:
        if a.is_volume and np.any(a.contains(db[:20])):
            return -1.0
        if b.is_volume and np.any(b.contains(da[:20])):
            return -1.0
    except Exception:
        pass
    # Also probe mesh nearest on surface samples
    try:
        pts = b.sample(min(40, max(1, len(b.faces))))
        d = a.nearest.on_surface(pts)[1]
        best = min(best, float(np.min(d)))
        pts = a.sample(min(40, max(1, len(a.faces))))
        d = b.nearest.on_surface(pts)[1]
        best = min(best, float(np.min(d)))
    except Exception:
        pass
    return best


def transform_mesh(mesh: trimesh.Trimesh, matrix) -> trimesh.Trimesh:
    m = mesh.copy()
    m.apply_transform(matrix)
    return m


def rot_x(angle_deg: float, origin) -> np.ndarray:
    return rotation_matrix(math.radians(angle_deg), [1, 0, 0], point=origin)


def rot_z(angle_deg: float, origin) -> np.ndarray:
    return rotation_matrix(math.radians(angle_deg), [0, 0, 1], point=origin)


def main() -> int:
    man = json.loads(MAN.read_text())
    layout = man["layout_mm"]
    margin = float(man.get("clear_margin_mm", 3.0))
    z_tilt = float(layout["z_tilt"])
    origin_tilt = [0.0, 0.0, z_tilt]
    origin_pan = [0.0, 0.0, 0.0]

    groups = {}
    meshes = {}
    for p in man["parts"]:
        stl = ROOT / p["stl"]
        if not stl.exists():
            continue
        m = load_mesh(stl)
        meshes[p["name"]] = m
        groups[p["name"]] = p.get("group", "fixed")

    # --- Static pairwise (home pose) ---
    static_clashes = []
    static_near = []
    for na, nb in combinations(meshes.keys(), 2):
        a, b = meshes[na], meshes[nb]
        if not aabb_overlap(a, b, pad=1.0):
            continue
        d = min_distance(a, b)
        key = frozenset({na, nb})
        if key in ALLOWED_STATIC:
            continue
        if d < 0 or d < 0.15:
            static_clashes.append({"a": na, "b": nb, "distance_mm": d, "kind": "static"})
        elif d < margin:
            static_near.append({"a": na, "b": nb, "distance_mm": d, "kind": "static_under_margin"})

    # --- Tilt sweep: head vs non-head ---
    tilt_min = -135.0
    tilt_max = 135.0
    tilt_step = 5.0
    head_names = [n for n, g in groups.items() if g == "head"]
    obstacle_tilt = [n for n, g in groups.items() if g != "head"]
    # Allowed during tilt: shaft through head
    tilt_allowed = {
        frozenset({"tilt_shaft", "head_envelope"}),
        frozenset({"tilt_shaft", "head_bore_hint"}),
        frozenset({"head_envelope", "head_bore_hint"}),
    }

    tilt_hits = []
    tilt_min_clear = float("inf")
    tilt_worst = None
    angles_t = np.arange(tilt_min, tilt_max + 1e-9, tilt_step)
    for ang in angles_t:
        T = rot_x(float(ang), origin_tilt)
        moved = {n: transform_mesh(meshes[n], T) for n in head_names}
        for hn, hm in moved.items():
            for on in obstacle_tilt:
                if frozenset({hn, on}) in tilt_allowed:
                    continue
                om = meshes[on]
                if not aabb_overlap(hm, om, pad=2.0):
                    continue
                d = min_distance(hm, om, samples=50)
                if d < tilt_min_clear:
                    tilt_min_clear = d
                    tilt_worst = {"angle_deg": float(ang), "a": hn, "b": on, "distance_mm": d}
                if d < margin:
                    tilt_hits.append(
                        {"angle_deg": float(ang), "a": hn, "b": on, "distance_mm": d}
                    )

    # --- Pan sweep: yoke+head vs fixed ---
    pan_step = 10.0
    moving_pan = [n for n, g in groups.items() if g in ("yoke", "head")]
    fixed = [n for n, g in groups.items() if g == "fixed"]
    pan_allowed = {
        frozenset({"pan_bearing_post", "pan_flange"}),
        frozenset({"pan_bearing_post", "pan_pulley_column"}),
        frozenset({"slip_ring", "pan_flange"}),
        frozenset({"slip_ring", "pan_pulley_column"}),
        frozenset({"mover_base", "pan_flange"}),  # flange sits on deck
        frozenset({"mover_base", "yoke_bridge"}),
        frozenset({"mover_base", "yoke_arm_pos"}),
        frozenset({"mover_base", "yoke_arm_neg"}),
    }
    # Under-deck pulley may be close to post / slip ring by design
    pan_allowed |= {
        frozenset({"pan_bearing_post", "pan_pulley_column"}),
        frozenset({"slip_ring", "pan_pulley_column"}),
        frozenset({"pan_home_sensor", "pan_home_flag"}),
        frozenset({"mover_base", "pan_home_flag"}),
    }

    pan_hits = []
    pan_min_clear = float("inf")
    pan_worst = None
    angles_p = np.arange(0.0, 360.0, pan_step)
    for ang in angles_p:
        T = rot_z(float(ang), origin_pan)
        moved = {n: transform_mesh(meshes[n], T) for n in moving_pan}
        for mn, mm in moved.items():
            for fn in fixed:
                if frozenset({mn, fn}) in pan_allowed:
                    continue
                fm = meshes[fn]
                if not aabb_overlap(mm, fm, pad=2.0):
                    continue
                d = min_distance(mm, fm, samples=50)
                if d < pan_min_clear:
                    pan_min_clear = d
                    pan_worst = {"angle_deg": float(ang), "a": mn, "b": fn, "distance_mm": d}
                if d < margin:
                    pan_hits.append(
                        {"angle_deg": float(ang), "a": mn, "b": fn, "distance_mm": d}
                    )

    # Deduplicate hit lists (keep worst per pair)
    def compress(hits):
        best = {}
        for h in hits:
            key = (h["a"], h["b"])
            if key not in best or h["distance_mm"] < best[key]["distance_mm"]:
                best[key] = h
        return list(best.values())

    tilt_hits = compress(tilt_hits)
    pan_hits = compress(pan_hits)

    gate_ok = (
        len(static_clashes) == 0
        and (tilt_min_clear >= margin or tilt_min_clear == float("inf"))
        and (pan_min_clear >= margin or pan_min_clear == float("inf"))
        and len(tilt_hits) == 0
        and len(pan_hits) == 0
    )

    report = {
        "method": "static AABB/distance + discrete swept poses (tilt 5 deg, pan 10 deg)",
        "tag": "modeled_predicted_not_measured",
        "clear_margin_mm": margin,
        "gate_pass": gate_ok,
        "static_clashes": static_clashes,
        "static_under_margin": static_near,
        "tilt_sweep": {
            "range_deg": [tilt_min, tilt_max],
            "step_deg": tilt_step,
            "min_clearance_mm": None if tilt_min_clear == float("inf") else tilt_min_clear,
            "worst": tilt_worst,
            "hits_under_margin": tilt_hits,
        },
        "pan_sweep": {
            "range_deg": [0, 360],
            "step_deg": pan_step,
            "note": "540 deg pan is >1 rev; 360 covers geometry",
            "min_clearance_mm": None if pan_min_clear == float("inf") else pan_min_clear,
            "worst": pan_worst,
            "hits_under_margin": pan_hits,
        },
        "layout_checks": {
            "sweep_r_mm": layout["sweep_r_mm"],
            "tilt_above_bridge_mm": layout["tilt_above_bridge_mm"],
            "bridge_formula_ok": layout["tilt_above_bridge_mm"]
            >= layout["sweep_r_mm"] + margin - 1e-6,
        },
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "gate",
        gate_ok,
        "static_clashes",
        len(static_clashes),
        "tilt_min_clear",
        report["tilt_sweep"]["min_clearance_mm"],
        "pan_min_clear",
        report["pan_sweep"]["min_clearance_mm"],
    )
    print("wrote", OUT)
    return 0 if gate_ok else 1


if __name__ == "__main__":
    sys.exit(main())
