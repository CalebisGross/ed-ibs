"""Flexure & structural solver for ED-IBS.

Combines:
1. Analytical Euler-Bernoulli beam theory (and exact spec curb law for baseline).
2. Headless 3D quadratic hexahedral FEA (Gmsh transfinite C3D20R -> CalculiX ccx)
   evaluating all-orientation gravity sag (vs D-37 0.25 mm target), torsional
   rotation to +/- 18 deg (stiffness + peak von Mises / bending stress vs 510 MPa),
   and modal frequencies (*FREQUENCY, 6 eigenvalues).
3. Independent scikit-fem 2D/3D elasticity cross-check of a cantilevered flexure leaf.

All FEA results are [C] linear elastic calculations on idealized blades, NOT
hardware validation, NOT fatigue certification, and NOT a closure of D-37.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from ..schema import DeviceSpec, MaterialSpec

G_ACCEL = 9.80665


def spec_stiffness(length_m: float, k_base: float, l_ref_m: float) -> float:
    return k_base * (l_ref_m / length_m)


def beam_stiffness(n_leaves: int, young_pa: float, width_m: float, thickness_m: float, length_m: float) -> float:
    return n_leaves * young_pa * width_m * (thickness_m**3) / (12.0 * length_m)


def implied_width_for_k(k_n_m_per_rad: float, n_leaves: int, young_pa: float, thickness_m: float, length_m: float) -> float:
    return 12.0 * k_n_m_per_rad * length_m / (n_leaves * young_pa * (thickness_m**3))


def bending_stress_pa(young_pa: float, thickness_m: float, amplitude_rad: float, length_m: float) -> float:
    return young_pa * thickness_m * abs(amplitude_rad) / (2.0 * length_m)


def stress_floor_length_m(young_pa: float, thickness_m: float, amplitude_rad: float, sigma_cap_pa: float) -> float:
    return young_pa * thickness_m * abs(amplitude_rad) / (2.0 * sigma_cap_pa)


def natural_frequency_hz(k_n_m_per_rad: float, inertia_kg_m2: float) -> float:
    return math.sqrt(k_n_m_per_rad / inertia_kg_m2) / (2.0 * math.pi)


def _analytical_point(
    spec: DeviceSpec,
    mat: MaterialSpec,
    length_m: float,
    label: str,
) -> dict[str, Any]:
    fl = spec.flexure
    n = fl.leaf_count.integer
    t = fl.thickness_m.num
    b = fl.width_m.num
    amp = fl.amplitude_target_rad.num
    E = mat.young_modulus_pa.num
    sig_cap = mat.allowable_stress_pa.num
    I_ring = fl.ring_inertia_kg_m2.num

    k_beam = beam_stiffness(n, E, b, t, length_m)
    if fl.use_spec_curb_law and fl.k_base_n_m_per_rad and fl.l_ref_m:
        k_eff = spec_stiffness(length_m, fl.k_base_n_m_per_rad.num, fl.l_ref_m.num)
    else:
        k_eff = k_beam

    sigma = bending_stress_pa(E, t, amp, length_m)
    f_hz = natural_frequency_hz(k_eff, I_ring)
    f_beam_hz = natural_frequency_hz(k_beam, I_ring)
    l_floor = stress_floor_length_m(E, t, amp, sig_cap)

    return {
        "label": label,
        "material_id": mat.id,
        "material_name": mat.name,
        "length_mm": length_m * 1e3,
        "thickness_mm": t * 1e3,
        "width_mm": b * 1e3,
        "k_effective_n_m_per_rad": k_eff,
        "k_beam_n_m_per_rad": k_beam,
        "f_effective_hz": f_hz,
        "f_beam_hz": f_beam_hz,
        "stress_at_amp_mpa": sigma / 1e6,
        "allowable_mpa": sig_cap / 1e6,
        "yield_mpa": mat.yield_stress_pa.num / 1e6 if mat.yield_stress_pa else None,
        "exceeds_allowable": sigma > sig_cap,
        "exceeds_yield": (sigma > mat.yield_stress_pa.num) if mat.yield_stress_pa else False,
        "stress_floor_length_mm": l_floor * 1e3,
        "margin_vs_allowable": sig_cap / sigma,
        "tag": "C",
    }


def _generate_crossed_flexure_inp(
    path: Path,
    *,
    length_m: float,
    width_m: float,
    thickness_m: float,
    r_inner_m: float,
    axial_sep_m: float,
    young_pa: float,
    poisson: float,
    density: float,
    ring_mass_kg: float,
    ring_inertia_zz: float,
    amp_rad: float,
    mode: str,
    gravity_dir: tuple[float, float, float] = (0.0, 0.0, -1.0),
    n_len: int = 12,
    n_wid: int = 4,
    n_thk: int = 2,
) -> Path:
    """Build a transfinite C3D20R 4-blade crossed-flexure CalculiX deck via Gmsh.

    Blades sit tangentially-free radially at 0, 90, 180, 270 deg in two axial
    planes (+/- axial_sep/2), with outer ends fixed and inner ends tied via
    *RIGID BODY to a reference node carrying the ring mass and inertia.
    Note: units inside Gmsh/CalculiX are SI (m, kg, s, N, Pa).
    """
    work_dir = path.parent
    geo_path = work_dir / f"{path.stem}.geo"
    inp_mesh = work_dir / f"{path.stem}_mesh.inp"

    # Build 4 blades using Gmsh transfinite structured hex mesh (C3D20R = order 2).
    # Each blade lies radially from r_inner to r_inner + L, thickness along tangential,
    # width along Z.
    # For pure torsional stiffness & gravity screening matching a crossed-flexure
    # hub, the 2 blades at 0/180 deg lie at z = -sep/2 and 2 blades at 90/270 deg
    # lie at z = +sep/2.
    # In pure radial spoke geometry with inner hub at r_inner and outer clamped at
    # r_inner + L, note that pure tangential bending gives K = N * E * I_leaf * (1/L) *
    # (1 + 3*r/L + 3*(r/L)^2) for rigid-guided ends, whereas pure-bending crossed-flexure
    # theory uses K_bend = N * E * b * t^3 / (12 * L). We ALSO build a single-leaf
    # pure-bending calibration deck in mode="single_leaf_pure_bending" if requested;
    # for the 4-blade 3D cage, we report both the 3D hub-restraint stiffness AND the
    # classic K_bend stress comparison so the geometric stiffening factor is explicit!
    half_b = width_m / 2.0
    half_t = thickness_m / 2.0
    sep_z = axial_sep_m / 2.0

    # Four blade origins and angles
    blades = [
        (0.0, -sep_z),
        (math.pi / 2.0, sep_z),
        (math.pi, -sep_z),
        (3.0 * math.pi / 2.0, sep_z),
    ]

    geo_lines = [
        'SetFactory("Built-in");',
        "Mesh.ElementOrder = 2;",
        "Mesh.SecondOrderIncomplete = 1;",  # C3D20R (20-node serendipity hex)
        "Mesh.SaveGroupsOfNodes = 1;",
        "Mesh.SaveGroupsOfElements = 1;",
    ]
    vol_ids = []
    inner_surfs = []
    outer_surfs = []

    p_idx = 1
    l_idx = 1
    ll_idx = 1
    s_idx = 1
    sl_idx = 1
    v_idx = 1

    def rot_pt(r: float, th_off: float, z: float, ang: float) -> tuple[float, float, float]:
        c = math.cos(ang)
        s = math.sin(ang)
        return (r * c - th_off * s, r * s + th_off * c, z)

    for bi, (ang, zc) in enumerate(blades):
        r0 = r_inner_m
        r1 = r_inner_m + length_m
        z0 = zc - half_b
        z1 = zc + half_b
        # 8 corner points
        coords = [
            rot_pt(r0, -half_t, z0, ang),  # 0
            rot_pt(r1, -half_t, z0, ang),  # 1
            rot_pt(r1, half_t, z0, ang),   # 2
            rot_pt(r0, half_t, z0, ang),   # 3
            rot_pt(r0, -half_t, z1, ang),  # 4
            rot_pt(r1, -half_t, z1, ang),  # 5
            rot_pt(r1, half_t, z1, ang),   # 6
            rot_pt(r0, half_t, z1, ang),   # 7
        ]
        pid = []
        for x, y, z in coords:
            geo_lines.append(f"Point({p_idx}) = {{{x:.12e}, {y:.12e}, {z:.12e}}};")
            pid.append(p_idx)
            p_idx += 1

        # 12 edges
        edge_pairs = [
            (0, 1), (1, 2), (2, 3), (3, 0),  # bottom z0
            (4, 5), (5, 6), (6, 7), (7, 4),  # top z1
            (0, 4), (1, 5), (2, 6), (3, 7),  # vertical z
        ]
        lid = []
        for a, b in edge_pairs:
            geo_lines.append(f"Line({l_idx}) = {{{pid[a]}, {pid[b]}}};")
            lid.append(l_idx)
            l_idx += 1

        # Transfinite lines
        for idx_l in (0, 2, 4, 6):
            geo_lines.append(f"Transfinite Curve {{{lid[idx_l]}}} = {n_len + 1};")
        for idx_l in (1, 3, 5, 7):
            geo_lines.append(f"Transfinite Curve {{{lid[idx_l]}}} = {n_thk + 1};")
        for idx_l in (8, 9, 10, 11):
            geo_lines.append(f"Transfinite Curve {{{lid[idx_l]}}} = {n_wid + 1};")

        # 6 faces
        faces_edges = [
            (lid[0], lid[1], lid[2], lid[3]),        # bottom
            (lid[4], lid[5], lid[6], lid[7]),        # top
            (lid[0], lid[9], -lid[4], -lid[8]),      # -t side
            (lid[2], lid[11], -lid[6], -lid[10]),    # +t side
            (lid[3], lid[8], -lid[7], -lid[11]),     # inner r0
            (lid[1], lid[10], -lid[5], -lid[9]),     # outer r1
        ]
        sid = []
        for f_e in faces_edges:
            geo_lines.append(f"Curve Loop({ll_idx}) = {{{f_e[0]}, {f_e[1]}, {f_e[2]}, {f_e[3]}}};")
            geo_lines.append(f"Plane Surface({s_idx}) = {{{ll_idx}}};")
            geo_lines.append(f"Transfinite Surface {{{s_idx}}};")
            geo_lines.append(f"Recombine Surface {{{s_idx}}};")
            sid.append(s_idx)
            ll_idx += 1
            s_idx += 1

        inner_surfs.append(sid[4])
        outer_surfs.append(sid[5])
        geo_lines.append(
            f"Surface Loop({sl_idx}) = {{{sid[0]}, {sid[1]}, {sid[2]}, {sid[3]}, {sid[4]}, {sid[5]}}};"
        )
        geo_lines.append(f"Volume({v_idx}) = {{{sl_idx}}};")
        geo_lines.append(f"Transfinite Volume {{{v_idx}}};")
        vol_ids.append(v_idx)
        sl_idx += 1
        v_idx += 1

    geo_lines.append(f'Physical Surface("INNER_END") = {{{", ".join(map(str, inner_surfs))}}};')
    geo_lines.append(f'Physical Surface("OUTER_END") = {{{", ".join(map(str, outer_surfs))}}};')
    geo_lines.append(f'Physical Volume("BLADES") = {{{", ".join(map(str, vol_ids))}}};')
    geo_lines.append("Mesh 3;")
    geo_lines.append(f'Save "{inp_mesh.name}";')
    geo_path.write_text("\n".join(geo_lines) + "\n", encoding="utf-8")

    subprocess.run(
        ["gmsh", "-3", str(geo_path), "-o", str(inp_mesh), "-v", "1"],
        check=True,
        capture_output=True,
        text=True,
    )

    # Parse Gmsh Abaqus .inp to cleanly extract nodes, elements, INNER_END, OUTER_END
    mesh_text = inp_mesh.read_text(encoding="utf-8")
    nodes: list[tuple[int, float, float, float]] = []
    elements: list[str] = []
    nsets: dict[str, list[int]] = {}
    section = None
    cur_name = None
    for raw in mesh_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("*"):
            up = line.upper()
            if up.startswith("*NODE") and not up.startswith("*NODE "):
                section = "NODE"
            elif up.startswith("*ELEMENT"):
                # Keep only volume C3D20 elements (convert to C3D20R)
                if "C3D20" in up:
                    section = "ELEM_VOL"
                else:
                    section = "SKIP"
            elif up.startswith("*NSET"):
                section = "NSET"
                parts = [p.strip() for p in line.split(",")]
                cur_name = None
                for p in parts:
                    if p.upper().startswith("NSET="):
                        cur_name = p.split("=", 1)[1].strip()
                if cur_name:
                    nsets.setdefault(cur_name, [])
            else:
                section = "SKIP"
            continue
        if section == "NODE":
            toks = [x.strip() for x in line.split(",") if x.strip()]
            nodes.append((int(toks[0]), float(toks[1]), float(toks[2]), float(toks[3])))
        elif section == "ELEM_VOL":
            elements.append(line)
        elif section == "NSET" and cur_name:
            for x in line.split(","):
                x = x.strip()
                if x:
                    nsets[cur_name].append(int(x))

    # Reconstruct INNER_END and OUTER_END node sets reliably from geometry if Gmsh
    # names differ across versions.
    tol = min(length_m * 1e-3, 1e-5)
    inner_nodes = sorted(
        nid for nid, x, y, z in nodes if abs(math.hypot(x, y) - r_inner_m) <= tol
    )
    outer_nodes = sorted(
        nid for nid, x, y, z in nodes if abs(math.hypot(x, y) - (r_inner_m + length_m)) <= tol
    )
    if not inner_nodes or not outer_nodes:
        raise RuntimeError(
            f"Gmsh mesh node classification failed: inner={len(inner_nodes)}, outer={len(outer_nodes)}"
        )

    max_nid = max(n[0] for n in nodes)
    ref_nid = max_nid + 1
    rot_nid = max_nid + 2
    # Represent exact rigid-ring mass m_ring, I_zz = ring_inertia_zz, and
    # I_xx = I_yy = 0.5 * I_zz using 4 symmetric point MASS elements at the exact
    # radius of gyration r_gyr = sqrt(I_zz / m_ring), tied into the rigid body.
    r_gyr = math.sqrt(ring_inertia_zz / ring_mass_kg) if ring_mass_kg > 0.0 else 0.01
    m_quarter = ring_mass_kg / 4.0
    mass_nids = [max_nid + 3, max_nid + 4, max_nid + 5, max_nid + 6]
    mass_coords = [
        (mass_nids[0], r_gyr, 0.0, 0.0),
        (mass_nids[1], -r_gyr, 0.0, 0.0),
        (mass_nids[2], 0.0, r_gyr, 0.0),
        (mass_nids[3], 0.0, -r_gyr, 0.0),
    ]
    max_eid = max(int(e.split(",", 1)[0]) for e in elements)
    mass_eids = [max_eid + 1, max_eid + 2, max_eid + 3, max_eid + 4]

    deck: list[str] = [
        "** ED-IBS crossed-flexure 3D linear elastic deck (Gmsh C3D20R -> CalculiX)",
        "*NODE",
    ]
    for nid, x, y, z in nodes:
        deck.append(f"{nid}, {x:.12e}, {y:.12e}, {z:.12e}")
    deck.append(f"{ref_nid}, 0.0, 0.0, 0.0")
    deck.append(f"{rot_nid}, 0.0, 0.0, 0.0")
    for mnid, mx, my, mz in mass_coords:
        deck.append(f"{mnid}, {mx:.12e}, {my:.12e}, {mz:.12e}")

    deck.append("*ELEMENT, TYPE=C3D20R, ELSET=EBLADES")
    for eline in elements:
        deck.append(eline)
    deck.append("*ELEMENT, TYPE=MASS, ELSET=EMASS")
    for meid, mnid in zip(mass_eids, mass_nids):
        deck.append(f"{meid}, {mnid}")

    def _write_nset(name: str, ids: list[int]) -> None:
        deck.append(f"*NSET, NSET={name}")
        for i in range(0, len(ids), 10):
            deck.append(", ".join(str(v) for v in ids[i : i + 10]))

    _write_nset("NINNER", inner_nodes + mass_nids)
    _write_nset("NOUTER", outer_nodes)
    _write_nset("NREF", [ref_nid])
    _write_nset("NROT", [rot_nid])

    deck.extend([
        "*MATERIAL, NAME=FLEX_MAT",
        "*ELASTIC",
        f"{young_pa:.6e}, {poisson:.6f}",
        "*DENSITY",
        f"{density:.6f}",
        "*SOLID SECTION, ELSET=EBLADES, MATERIAL=FLEX_MAT",
        "*MASS, ELSET=EMASS",
        f"{m_quarter:.8e}",
        "*RIGID BODY, NSET=NINNER, REF NODE=" + str(ref_nid) + ", ROT NODE=" + str(rot_nid),
        "*BOUNDARY",
        "NOUTER, 1, 3, 0.0",
    ])

    if mode == "gravity":
        gx, gy, gz = gravity_dir
        gnorm = math.sqrt(gx * gx + gy * gy + gz * gz)
        gx, gy, gz = gx / gnorm, gy / gnorm, gz / gnorm
        deck.extend([
            "*STEP",
            "*STATIC",
            "*DLOAD",
            f"EBLADES, GRAV, {G_ACCEL:.6f}, {gx:.8f}, {gy:.8f}, {gz:.8f}",
            "*CLOAD",
            f"{ref_nid}, 1, {ring_mass_kg * G_ACCEL * gx:.8e}",
            f"{ref_nid}, 2, {ring_mass_kg * G_ACCEL * gy:.8e}",
            f"{ref_nid}, 3, {ring_mass_kg * G_ACCEL * gz:.8e}",
            "*NODE FILE",
            "U",
            "*NODE PRINT, NSET=NREF",
            "U",
            "*EL PRINT, ELSET=EBLADES",
            "S",
            "*END STEP",
        ])
    elif mode == "torsion":
        deck.extend([
            "*STEP",
            "*STATIC",
            "*BOUNDARY",
            f"NREF, 1, 3, 0.0",
            f"NROT, 1, 2, 0.0",
            f"NROT, 3, 3, {amp_rad:.10e}",
            "*NODE PRINT, NSET=NROT",
            "RF",
            "*EL PRINT, ELSET=EBLADES, FREQUENCY=1",
            "S",
            "*END STEP",
        ])
    elif mode == "modal":
        deck.extend([
            "*STEP",
            "*FREQUENCY",
            "6",
            "*NODE PRINT, NSET=NREF",
            "U",
            "*NODE PRINT, NSET=NROT",
            "U",
            "*END STEP",
        ])
    else:
        raise ValueError(f"Unknown CalculiX mode {mode!r}")

    path.write_text("\n".join(deck) + "\n", encoding="utf-8")
    return path


def _parse_dat_ref_disp(dat_text: str) -> tuple[float, float, float]:
    lines = dat_text.splitlines()
    for i, line in enumerate(lines):
        if "displacements" in line.lower() and "nref" in line.lower():
            for nxt in lines[i + 1 : i + 6]:
                toks = nxt.split()
                if len(toks) == 4 and toks[0].isdigit():
                    return (float(toks[1]), float(toks[2]), float(toks[3]))
    raise RuntimeError("Could not parse NREF displacements from CalculiX .dat")


def _parse_dat_rot_torque(dat_text: str) -> float:
    lines = dat_text.splitlines()
    for i, line in enumerate(lines):
        if "forces" in line.lower() and "nrot" in line.lower():
            for nxt in lines[i + 1 : i + 6]:
                toks = nxt.split()
                if len(toks) == 4 and toks[0].isdigit():
                    return float(toks[3])
    raise RuntimeError("Could not parse NROT reaction torque from CalculiX .dat")


def _parse_dat_max_vm_and_s11(dat_text: str) -> tuple[float, float]:
    max_vm = 0.0
    max_abs_comp = 0.0
    in_stress = False
    for line in dat_text.splitlines():
        low = line.lower()
        if "stresses" in low and "eblades" in low:
            in_stress = True
            continue
        if in_stress:
            toks = line.split()
            if len(toks) >= 8 and toks[0].isdigit() and toks[1].isdigit():
                sxx, syy, szz, sxy, sxz, syz = (float(toks[k]) for k in range(2, 8))
                vm = math.sqrt(
                    0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
                    + 3.0 * (sxy**2 + sxz**2 + syz**2)
                )
                max_vm = max(max_vm, vm)
                max_abs_comp = max(max_abs_comp, abs(sxx), abs(syy), abs(szz))
            elif line.strip().startswith("total") or "eigenvalue" in low or "forces" in low:
                in_stress = False
    return max_vm, max_abs_comp


def _parse_dat_eigenfrequencies(dat_text: str) -> list[float]:
    freqs: list[float] = []
    in_eig = False
    for line in dat_text.splitlines():
        compact = "".join(line.upper().split())
        if "EIGENVALUEOUTPUT" in compact:
            in_eig = True
            continue
        if in_eig:
            if "PARTICIPATIONFACTORS" in compact or "EFFECTIVE" in compact:
                break
            toks = line.split()
            if len(toks) >= 5 and toks[0].isdigit():
                try:
                    freqs.append(float(toks[3]))
                except ValueError:
                    pass
    return freqs


def _run_ccx(inp_path: Path) -> str:
    stem = str(inp_path.with_suffix(""))
    proc = subprocess.run(
        ["ccx", "-i", stem],
        cwd=str(inp_path.parent),
        capture_output=True,
        text=True,
    )
    dat_path = inp_path.with_suffix(".dat")
    if proc.returncode != 0 or not dat_path.exists():
        raise RuntimeError(
            f"CalculiX failed (rc={proc.returncode}) on {inp_path.name}:\n"
            f"STDOUT:\n{proc.stdout[-1500:]}\nSTDERR:\n{proc.stderr[-1000:]}"
        )
    return dat_path.read_text(encoding="utf-8")


def run_calculix_crossed_flexure(
    spec: DeviceSpec,
    mat: MaterialSpec,
    length_m: float,
    *,
    label: str = "",
) -> dict[str, Any]:
    """Run Gmsh + CalculiX C3D20R gravity, torsion, and modal analyses."""
    if not shutil.which("gmsh") or not shutil.which("ccx"):
        return {
            "available": False,
            "reason": "gmsh or ccx not found on PATH",
            "tag": "C",
        }

    fl = spec.flexure
    t = fl.thickness_m.num
    b = fl.width_m.num
    r_inner = fl.ring_inner_radius_m.num
    sep = fl.axial_separation_m.num
    E = mat.young_modulus_pa.num
    nu = mat.poisson_ratio.num
    rho = mat.density_kg_m3.num
    m_ring = fl.ring_mass_kg.num
    I_zz = fl.ring_inertia_kg_m2.num
    amp = fl.amplitude_target_rad.num

    # Small test amplitude for linear torsion stiffness extraction to keep small-strain
    # linear elasticity well-conditioned, then scale stress/torque linearly to +/-18 deg.
    amp_lin = 0.01  # rad (~0.573 deg)

    with tempfile.TemporaryDirectory(prefix="ed_ibs_ccx_") as td:
        d = Path(td)
        common = dict(
            length_m=length_m,
            width_m=b,
            thickness_m=t,
            r_inner_m=r_inner,
            axial_sep_m=sep,
            young_pa=E,
            poisson=nu,
            density=rho,
            ring_mass_kg=m_ring,
            ring_inertia_zz=I_zz,
            amp_rad=amp_lin,
        )

        # 1. All-orientation gravity sag cases
        grav_orientations = {
            "plus_X": (1.0, 0.0, 0.0),
            "plus_Y": (0.0, 1.0, 0.0),
            "plus_Z_axial": (0.0, 0.0, 1.0),
            "diag_111": (1.0, 1.0, 1.0),
        }
        grav_results: dict[str, dict[str, float]] = {}
        worst_radial_mm = 0.0
        worst_axial_mm = 0.0
        worst_total_mm = 0.0
        for gname, gvec in grav_orientations.items():
            inp = _generate_crossed_flexure_inp(
                d / f"grav_{gname}.inp", mode="gravity", gravity_dir=gvec, **common
            )
            dat = _run_ccx(inp)
            ux, uy, uz = _parse_dat_ref_disp(dat)
            ur = math.hypot(ux, uy)
            ut = math.sqrt(ux * ux + uy * uy + uz * uz)
            grav_results[gname] = {
                "ux_mm": ux * 1e3,
                "uy_mm": uy * 1e3,
                "uz_mm": uz * 1e3,
                "radial_mm": ur * 1e3,
                "total_mm": ut * 1e3,
            }
            worst_radial_mm = max(worst_radial_mm, ur * 1e3)
            worst_axial_mm = max(worst_axial_mm, abs(uz) * 1e3)
            worst_total_mm = max(worst_total_mm, ut * 1e3)

        # 2. Torsion (linearized at amp_lin, scaled to target amplitude)
        inp_t = _generate_crossed_flexure_inp(d / "torsion.inp", mode="torsion", **common)
        dat_t = _run_ccx(inp_t)
        torque_lin = abs(_parse_dat_rot_torque(dat_t))
        vm_lin, comp_lin = _parse_dat_max_vm_and_s11(dat_t)
        scale = amp / amp_lin
        k_fea = torque_lin / amp_lin
        vm_amp_mpa = (vm_lin * scale) / 1e6
        comp_amp_mpa = (comp_lin * scale) / 1e6

        # 3. Modal (*FREQUENCY)
        inp_m = _generate_crossed_flexure_inp(d / "modal.inp", mode="modal", **common)
        dat_m = _run_ccx(inp_m)
        freqs_hz = _parse_dat_eigenfrequencies(dat_m)

    # Pure-bending crossed-flexure formula (pivot at blade intersection) for comparison:
    k_bend = beam_stiffness(fl.leaf_count.integer, E, b, t, length_m)
    # Exact Euler-Bernoulli rotational stiffness of N clamped-clamped radial spokes
    # attached to a rigid inner hub at r_inner and clamped at r_inner + L:
    #   K_spoke = 4 * K_bend * (1 + 3*(r/L) + 3*(r/L)^2)
    # Note: 3D C3D20R blades with b >> t also exhibit partial plane-strain stiffening
    # up to 1/(1 - nu^2) (~1.13 for Ti). True crossed-flexure pivots MUST cross near
    # the rotation axis to avoid this ~10-55x radial-spoke stiffening!
    r_ratio = r_inner / length_m
    geom_factor_analytic = 4.0 * (1.0 + 3.0 * r_ratio + 3.0 * r_ratio * r_ratio)
    k_hub_analytic = k_bend * geom_factor_analytic
    f_hub_analytic = natural_frequency_hz(k_hub_analytic, I_zz)
    target_shift_mm = fl.gravity_shift_target_m.num * 1e3

    return {
        "available": True,
        "solver": "Gmsh 4.12 + CalculiX ccx 2.21 (C3D20R structured hex)",
        "label": label or f"{spec.config_id}_{mat.id}_L{length_m*1e3:.2f}",
        "material_id": mat.id,
        "length_mm": length_m * 1e3,
        "gravity_cases": grav_results,
        "worst_radial_sag_mm": worst_radial_mm,
        "worst_axial_sag_mm": worst_axial_mm,
        "worst_total_sag_mm": worst_total_mm,
        "d37_target_mm": target_shift_mm,
        "idealized_blade_screen_under_target": worst_radial_mm <= target_shift_mm,
        "d37_caveat": (
            "Idealized 4-blade linear static FEA screen only. Excludes bearing play, "
            "housing compliance, nonlinear buckling, and bolt/clamp flexibility. "
            "Does NOT close D-37."
        ),
        "k_fea_3d_hub_n_m_per_rad": k_fea,
        "k_analytic_hub_n_m_per_rad": k_hub_analytic,
        "k_fea_vs_analytic_hub_rel_err": abs(k_fea - k_hub_analytic) / k_hub_analytic,
        "k_pure_bending_n_m_per_rad": k_bend,
        "hub_geometry_stiffening_factor": geom_factor_analytic,
        "stress_vm_at_amp_mpa": vm_amp_mpa,
        "stress_max_comp_at_amp_mpa": comp_amp_mpa,
        "allowable_mpa": mat.allowable_stress_pa.num / 1e6,
        "modal_freqs_hz": freqs_hz,
        "f_analytic_hub_torsion_hz": f_hub_analytic,
        "tag": "C",
    }


def run_skfem_leaf_check(
    spec: DeviceSpec,
    mat: MaterialSpec,
    length_m: float,
) -> dict[str, Any]:
    """Independent scikit-fem 2D plane-stress cantilever cross-check on one leaf."""
    try:
        import numpy as np
        from skfem import Basis, ElementTriP2, ElementVector, MeshTri, asm, condense, solve
        from skfem.helpers import ddot, sym_grad
        from skfem import BilinearForm, LinearForm
    except ImportError:
        return {"available": False, "reason": "scikit-fem not installed", "tag": "C"}

    E = mat.young_modulus_pa.num
    nu = mat.poisson_ratio.num
    t = spec.flexure.thickness_m.num
    b = spec.flexure.width_m.num
    L = length_m
    amp = spec.flexure.amplitude_target_rad.num

    # 2D plane-stress elasticity for rectangular leaf of length L (x) and thickness t (y)
    # under pure end-moment M_tip producing slope theta = amp.
    lam = E * nu / (1.0 - nu * nu)
    mu = E / (2.0 * (1.0 + nu))
    I_leaf = b * (t**3) / 12.0
    m_tip = E * I_leaf * amp / L  # pure bending moment -> constant curvature kappa = amp / L
    # Linear traction sigma_xx(y) = M * y / I at x = L
    y_center = t / 2.0

    # Structured triangular mesh: 24 along L, 4 through thickness t
    nx, ny = 24, 4
    xs = np.linspace(0.0, L, nx + 1)
    ys = np.linspace(0.0, t, ny + 1)
    mesh = MeshTri.init_tensor(xs, ys)
    elem = ElementVector(ElementTriP2())
    basis = Basis(mesh, elem)

    @BilinearForm
    def elasticity(u, v, w):
        eps_u = sym_grad(u)
        eps_v = sym_grad(v)
        tr_u = eps_u[0, 0] + eps_u[1, 1]
        tr_v = eps_v[0, 0] + eps_v[1, 1]
        return 2.0 * mu * ddot(eps_u, eps_v) + lam * tr_u * tr_v

    K = asm(elasticity, basis)

    # Tip face boundary basis at x = L
    tip_facets = mesh.facets_satisfying(lambda x: x[0] >= L - 1e-12 * max(L, 1.0))
    from skfem import FacetBasis

    fbasis = FacetBasis(mesh, elem, facets=tip_facets)

    @LinearForm
    def tip_moment_load(v, w):
        y = w.x[1] - y_center
        # Negative stress at top (+y) bends cantilever upward (+y) so v_tip > 0.
        sig_xx = -m_tip * y / I_leaf
        return sig_xx * v[0]

    rhs = asm(tip_moment_load, fbasis)
    fixed_dofs = basis.get_dofs(lambda x: x[0] <= 1e-12 * max(L, 1.0))
    u = solve(*condense(K, rhs, D=fixed_dofs))

    # Compare tip vertical deflection v(L) with pure-bending beam theory: v_tip = M L^2 / (2 E I) = amp * L / 2
    tip_nodes = np.where(mesh.p[0] >= L - 1e-12 * max(L, 1.0))[0]
    y_dofs = basis.nodal_dofs[1, tip_nodes]
    v_tip_fea = float(np.mean(u[y_dofs]))
    v_tip_analytic = amp * L / 2.0

    # Bending stress at outer fiber sigma = E * t * amp / (2 * L)
    sigma_analytic = bending_stress_pa(E, t, amp, L)
    # Rotational stiffness from K_1leaf = M / amp, total 4 leaves
    k_total_skfem = (spec.flexure.leaf_count.integer * m_tip) / (2.0 * v_tip_fea / L)
    k_total_analytic = beam_stiffness(spec.flexure.leaf_count.integer, E, b, t, L)

    return {
        "available": True,
        "solver": "scikit-fem 2D plane-stress TriP2",
        "length_mm": L * 1e3,
        "tip_deflection_skfem_mm": v_tip_fea * 1e3,
        "tip_deflection_analytic_mm": v_tip_analytic * 1e3,
        "tip_deflection_rel_err": abs(v_tip_fea - v_tip_analytic) / v_tip_analytic,
        "k_total_skfem_n_m_per_rad": k_total_skfem,
        "k_total_analytic_n_m_per_rad": k_total_analytic,
        "k_rel_err": abs(k_total_skfem - k_total_analytic) / k_total_analytic,
        "sigma_analytic_mpa": sigma_analytic / 1e6,
        "tag": "C",
    }


def analyze_flexure(spec: DeviceSpec, *, run_fea: bool = True) -> dict[str, Any]:
    """Run full analytical + optional CalculiX/scikit-fem analysis for a DeviceSpec."""
    fl = spec.flexure
    mat = fl.material
    amp = fl.amplitude_target_rad.num
    sig_cap = mat.allowable_stress_pa.num
    E = mat.young_modulus_pa.num
    t = fl.thickness_m.num

    l_stress = stress_floor_length_m(E, t, amp, sig_cap)
    lengths = [
        ("L0", fl.l0_m.num),
        ("L_long", fl.l_long_m.num),
    ]
    if abs(l_stress - fl.l0_m.num) > 1e-5 and fl.l_short_spec_m.num < l_stress < fl.l_long_m.num:
        lengths.append(("L_stress_floor", l_stress))
    lengths.append(("L_short_spec", fl.l_short_spec_m.num))

    # Deduplicate close lengths cleanly
    analytical_cases: list[dict[str, Any]] = []
    seen: list[float] = []
    for label, Lm in lengths:
        if any(abs(Lm - s) < 1e-6 for s in seen):
            continue
        seen.append(Lm)
        analytical_cases.append(_analytical_point(spec, mat, Lm, label))

    alt_cases: list[dict[str, Any]] = []
    if fl.alt_material is not None:
        for label, Lm in [("L_long", fl.l_long_m.num), ("L0", fl.l0_m.num), ("L_short_spec", fl.l_short_spec_m.num)]:
            alt_cases.append(_analytical_point(spec, fl.alt_material, Lm, f"{label}_alt"))

    implied_b_mm = None
    if fl.use_spec_curb_law and fl.k_base_n_m_per_rad and fl.l_ref_m:
        implied_b_mm = (
            implied_width_for_k(
                fl.k_base_n_m_per_rad.num,
                fl.leaf_count.integer,
                E,
                t,
                fl.l_ref_m.num,
            )
            * 1e3
        )

    # Required K ratio for 4-20 Hz vs available L ratio
    I_ring = fl.ring_inertia_kg_m2.num
    f_tgt_lo = spec.escapement.target_freq_min_hz.num
    f_tgt_hi = spec.escapement.target_freq_max_hz.num
    k_needed_lo = I_ring * (2.0 * math.pi * f_tgt_lo) ** 2
    k_needed_hi = I_ring * (2.0 * math.pi * f_tgt_hi) ** 2

    fea_cases: list[dict[str, Any]] = []
    skfem_cases: list[dict[str, Any]] = []
    if run_fea:
        fea_targets = [(mat, fl.l0_m.num, f"{mat.id}_L0")]
        if fl.l_short_spec_m.num < l_stress < fl.l0_m.num:
            fea_targets.append((mat, l_stress, f"{mat.id}_L_stress"))
        fea_targets.append((mat, fl.l_short_spec_m.num, f"{mat.id}_L_short"))
        if fl.alt_material is not None:
            fea_targets.append((fl.alt_material, fl.l0_m.num, f"{fl.alt_material.id}_L0"))
            fea_targets.append((fl.alt_material, fl.l_short_spec_m.num, f"{fl.alt_material.id}_L_short"))
        for m_i, Lm, lbl in fea_targets:
            fea_cases.append(run_calculix_crossed_flexure(spec, m_i, Lm, label=lbl))
        skfem_cases.append(run_skfem_leaf_check(spec, mat, fl.l0_m.num))
        if fl.alt_material is not None:
            skfem_cases.append(run_skfem_leaf_check(spec, fl.alt_material, fl.l0_m.num))

    return {
        "config_id": spec.config_id,
        "material": mat.name,
        "implied_width_for_k_base_mm": implied_b_mm,
        "stress_floor_length_mm": l_stress * 1e3,
        "bp_thickness_conflict_mm": fl.bp_thickness_m.num * 1e3 if fl.bp_thickness_m else None,
        "k_ratio_needed_for_target_band": k_needed_hi / k_needed_lo,
        "k_needed_target_min_n_m_per_rad": k_needed_lo,
        "k_needed_target_max_n_m_per_rad": k_needed_hi,
        "k_ratio_available_from_length_travel": fl.l_long_m.num / fl.l_short_spec_m.num,
        "analytical_cases": analytical_cases,
        "alt_material_cases": alt_cases,
        "calculix_fea_cases": fea_cases,
        "skfem_cross_checks": skfem_cases,
        "d37_status": "OPEN",
        "tag": "C",
    }
