"""Optical, ray-tracing, Gaussian ABCD, Optiland, and MPE/NOHD module.

SAFETY NOTICE:
The MPE/NOHD section is strictly CALCULATION / TEACHING ONLY. It is NOT an
IEC 60825-1 product classification, NOT an IEC 62471 risk-group rating, and
NOT an FDA/CDRH 21 CFR 1040.10 variance or safety certification.
"""

from __future__ import annotations

import math
from typing import Any

from ..schema import DeviceSpec

PI = math.pi


def nbk7_index(wavelength_nm: float) -> float:
    """Schott N-BK7 Sellmeier refractive index [S Schott glass catalog]."""
    lam_um = wavelength_nm / 1000.0
    l2 = lam_um * lam_um
    b1, b2, b3 = 1.03961212, 0.231792344, 1.01046945
    c1, c2, c3 = 0.00600069867, 0.0200179144, 103.560653
    n2 = 1.0 + (b1 * l2) / (l2 - c1) + (b2 * l2) / (l2 - c2) + (b3 * l2) / (l2 - c3)
    return math.sqrt(n2)


def _snell_refract(d: tuple[float, float], n_vec: tuple[float, float], n1: float, n2: float) -> tuple[float, float] | None:
    """2D Snell refraction. Returns None on TIR."""
    dot_ni = d[0] * n_vec[0] + d[1] * n_vec[1]
    if dot_ni > 0.0:
        n_vec = (-n_vec[0], -n_vec[1])
        dot_ni = -dot_ni
    eta = n1 / n2
    k = 1.0 - eta * eta * (1.0 - dot_ni * dot_ni)
    if k < 0.0:
        return None
    s = math.sqrt(k)
    rx = eta * d[0] + (eta * (-dot_ni) - s) * n_vec[0]
    ry = eta * d[1] + (eta * (-dot_ni) - s) * n_vec[1]
    mag = math.hypot(rx, ry)
    return (rx / mag, ry / mag)


def _reflect(d: tuple[float, float], n_vec: tuple[float, float]) -> tuple[float, float]:
    dot_ni = d[0] * n_vec[0] + d[1] * n_vec[1]
    rx = d[0] - 2.0 * dot_ni * n_vec[0]
    ry = d[1] - 2.0 * dot_ni * n_vec[1]
    mag = math.hypot(rx, ry)
    return (rx / mag, ry / mag)


def trace_dove_prism_2d(aperture_mm: float, length_mm: float, wavelength_nm: float, y_in_mm: float = 0.0) -> dict[str, Any]:
    """Exact 2D meridional Snell + TIR ray trace through an N-BK7 Dove prism.

    Prism lies along +z with entrance face from (z=0, y=0) to (z=A, y=A),
    TIR base at y=0 from z=0 to z=L, exit face from (z=L, y=0) to (z=L-A, y=A),
    top face at y=A from z=A to z=L-A.
    Input ray travels along +z at height y = A/2 + y_in_mm.
    """
    n = nbk7_index(wavelength_nm)
    A = aperture_mm
    L = length_mm
    y0 = A / 2.0 + y_in_mm
    # Entrance face: z = y, normal pointing left-up (-1, 1)/sqrt(2)
    z_ent = y0
    d_in = (1.0, 0.0)  # (dz, dy)
    n_ent = (-1.0 / math.sqrt(2.0), 1.0 / math.sqrt(2.0))
    d1 = _snell_refract(d_in, n_ent, 1.0, n)
    if d1 is None:
        return {"clipped": True, "reason": "TIR or refraction failure at entrance face", "n": n, "tag": "C"}
    # Intersect base y = 0
    if d1[1] >= 0.0:
        return {"clipped": True, "reason": "ray missed base", "n": n}
    t_base = -y0 / d1[1]
    z_base = z_ent + t_base * d1[0]
    hit_base_ok = 0.0 <= z_base <= L
    # Check TIR at base (normal (0, 1))
    cos_inc = abs(d1[1])
    sin_inc = math.sqrt(max(0.0, 1.0 - cos_inc * cos_inc))
    sin_crit = 1.0 / n
    tir_ok = sin_inc > sin_crit
    tir_margin_deg = math.degrees(math.asin(min(1.0, sin_inc)) - math.asin(sin_crit))
    # Reflect at base
    d2 = _reflect(d1, (0.0, 1.0))
    # Intersect exit face: z + y = L -> (z_base + t*d2[0]) + (0 + t*d2[1]) = L
    t_exit = (L - z_base) / (d2[0] + d2[1])
    z_exit = z_base + t_exit * d2[0]
    y_exit = t_exit * d2[1]
    clipped_exit = not (0.0 <= y_exit <= A)
    # Exit refraction (normal (1, 1)/sqrt(2) pointing outward)
    n_exit = (1.0 / math.sqrt(2.0), 1.0 / math.sqrt(2.0))
    d_out = _snell_refract(d2, n_exit, n, 1.0)
    if d_out is None:
        return {"clipped": True, "reason": "TIR at exit face", "n": n}
    # Expected inversion for center ray is y_exit = A - y0
    y_ideal = A - y0
    return {
        "wavelength_nm": wavelength_nm,
        "n_nbk7": n,
        "aperture_mm": A,
        "length_mm": L,
        "l_over_a": L / A,
        "y_in_offset_mm": y_in_mm,
        "z_base_hit_mm": z_base,
        "z_base_center_offset_mm": z_base - L / 2.0,
        "hit_base_ok": hit_base_ok,
        "tir_ok": tir_ok,
        "tir_margin_deg": tir_margin_deg,
        "y_exit_mm": y_exit,
        "y_exit_offset_from_inverted_mm": y_exit - y_ideal,
        "exit_angle_deg": math.degrees(math.atan2(d_out[1], d_out[0])),
        "clipped": (not hit_base_ok) or clipped_exit or (not tir_ok),
        "tag": "C",
    }


def optimal_dove_length_mm(aperture_mm: float, wavelength_nm: float = 587.6) -> float:
    """Exact theoretical L/A for a centered axial ray to bounce at z = L/2."""
    n = nbk7_index(wavelength_nm)
    # sin(r) = sin(45 deg)/n; ray slope inside prism relative to z is tan(r - 45 deg)
    sin_r = math.sin(PI / 4.0) / n
    r = math.asin(sin_r)
    alpha = PI / 4.0 - r  # downward angle from +z
    # Entrance at (A/2, A/2); reaches y=0 at dz = (A/2)/tan(alpha); L = 2*(A/2 + dz)
    return aperture_mm * (1.0 + 1.0 / math.tan(alpha))


def q_propagate(q: complex, z_m: float) -> complex:
    return q + z_m


def q_lens(q: complex, f_m: float) -> complex:
    return q / (-q / f_m + 1.0)


def gaussian_beam_params(q: complex, wavelength_m: float) -> tuple[float, float]:
    inv = 1.0 / q
    radius_m = 1.0 / inv.real if abs(inv.real) > 1e-30 else float("inf")
    w_m = math.sqrt(-wavelength_m / (PI * inv.imag))
    return radius_m, w_m


def analyze_dichroic_walkoff(spec: DeviceSpec) -> list[dict[str, Any]]:
    """Compute Snell lateral beam walk-off through tilted 1 mm fused-silica/N-BK7 substrates."""
    results = []
    n_sub = 1.517  # typical N-BK7 / glass substrate around 550 nm [S]
    for plate in spec.optics.dichroic_plates:
        t_mm = float(plate["thickness_mm"])
        theta_i = math.radians(float(plate["aoi_deg"]))
        theta_t = math.asin(math.sin(theta_i) / n_sub)
        walkoff_mm = t_mm * math.sin(theta_i - theta_t) / math.cos(theta_t)
        results.append({
            "name": plate["name"],
            "part_class": plate["part_class"],
            "z_mm": float(plate["z_mm"]),
            "thickness_mm": t_mm,
            "aoi_deg": float(plate["aoi_deg"]),
            "reflects_nm": plate["reflects_nm"],
            "transmits_nm": plate["transmits_nm"],
            "walkoff_per_transmission_mm": walkoff_mm,
            "tag": "C",
        })
    return results


def run_optiland_check(spec: DeviceSpec) -> dict[str, Any]:
    """Build and trace a sequential Optiland model matching the device optical train."""
    # Only the optional Optiland import is guarded. Trace and numeric errors
    # propagate so a real bug cannot be swallowed as "unavailable".
    try:
        import numpy as np
        from optiland.optic import Optic
    except ImportError:
        return {"available": False, "reason": "optiland not installed", "tag": "C"}

    optic = Optic()
    if spec.optics.source_kind == "cob":
        # Model OPT-02 collimator (f~60 mm, N-BK7 thick lens stand-in) + OPT-05 output (f~150 mm)
        f_col = spec.optics.collimator_focal_mm.num if spec.optics.collimator_focal_mm else 60.0
        optic.surfaces.add(index=0, thickness=f_col)
        optic.surfaces.add(index=1, radius=62.0, thickness=12.0, material="N-BK7", is_stop=True)
        optic.surfaces.add(index=2, radius=-62.0, thickness=120.0)
        optic.surfaces.add(index=3, radius=155.0, thickness=15.0, material="N-BK7")
        optic.surfaces.add(index=4, radius=-155.0, thickness=5000.0)
        optic.surfaces.add(index=5)
        optic.set_aperture(aperture_type="EPD", value=min(spec.optics.dove_aperture_mm.num, 25.0))
        optic.fields.set_type(field_type="angle")
        optic.fields.add(y=0.0)
        # Half-angle from LES radius / f_col
        les_r = (spec.optics.source_les_diameter_mm.num / 2.0) if spec.optics.source_les_diameter_mm else 11.0
        half_deg = math.degrees(math.atan(les_r / f_col))
        optic.fields.add(y=half_deg)
        optic.wavelengths.add(value=0.488)
        optic.wavelengths.add(value=0.577, is_primary=True)
        optic.wavelengths.add(value=0.638)
        rays_on = optic.trace(Hx=0.0, Hy=0.0, wavelength=0.577, num_rays=9)
        rays_edge = optic.trace(Hx=0.0, Hy=1.0, wavelength=0.577, num_rays=9)
        y_on = np.asarray(rays_on.y)
        y_edge = np.asarray(rays_edge.y)
        return {
            "available": True,
            "model": "optiland sequential COB collimator + output lens stand-in (thick N-BK7)",
            "on_axis_rms_radius_at_5m_mm": float(np.sqrt(np.mean(y_on**2))),
            "field_edge_centroid_at_5m_mm": float(np.mean(y_edge)),
            "input_half_field_deg": half_deg,
            "implied_full_div_from_collimator_deg": 2.0 * half_deg,
            "tag": "C",
        }
    else:
        # Compact laser: collimated (infinite-object) beam through equivalent N-BK7 Dove glass block to 5 m throw
        L = spec.optics.dove_length_mm.num
        optic.surfaces.add(index=0, thickness=np.inf)
        optic.surfaces.add(index=1, thickness=L, material="N-BK7", is_stop=True)
        optic.surfaces.add(index=2, thickness=5000.0)
        optic.surfaces.add(index=3)
        optic.set_aperture(aperture_type="EPD", value=spec.optics.dove_aperture_mm.num)
        optic.fields.set_type(field_type="angle")
        optic.fields.add(y=0.0)
        optic.fields.add(y=math.degrees(0.0005))
        optic.wavelengths.add(value=0.450)
        optic.wavelengths.add(value=0.520, is_primary=True)
        optic.wavelengths.add(value=0.635)
        rays_on = optic.trace(Hx=0.0, Hy=0.0, wavelength=0.520, num_rays=9)
        rays_div = optic.trace(Hx=0.0, Hy=1.0, wavelength=0.520, num_rays=9)
        y_on = np.asarray(rays_on.y)
        y_div = np.asarray(rays_div.y)
        return {
            "available": True,
            "model": "optiland sequential collimated (infinite-object) compact RGB Dove equivalent N-BK7 block to 5 m",
            "on_axis_rms_radius_at_5m_mm": float(np.sqrt(np.mean(y_on**2))),
            "on_axis_max_radius_at_5m_mm": float(np.max(np.abs(y_on))),
            "half_div_0p5mrad_centroid_at_5m_mm": float(np.mean(y_div)),
            "dove_aperture_mm": spec.optics.dove_aperture_mm.num,
            "tag": "C",
        }


def mpe_teaching_iec_60825_1(t_s: float = 10.0) -> dict[str, float]:
    """Calculation-only visible CW MPE (400-700 nm, thermal limit).

    IEC 60825-1 thermal CW visible form for 10^-4 s <= t <= 10 s:
      H_MPE = 18 * t^0.75 [J/m^2]  =>  E_MPE = 18 * t^-0.25 [W/m^2]
            = 1.8e-3 * t^-0.25 [W/cm^2].
    NOTE: explore/laser-compact mpe_nohd.py used H = 1.8e-3 * t^-0.25 [J/cm^2],
    E = H / t [W/cm^2] (a factor of t lower). Both are reported side-by-side here
    so the discrepancy stays transparent. Calculation / teaching ONLY.
    """
    e_iec_w_m2 = 18.0 * (t_s ** -0.25)
    e_iec_w_cm2 = e_iec_w_m2 / 1e4
    e_explore_teaching_w_cm2 = (1.8e-3 * (t_s ** -0.25)) / t_s
    return {
        "t_s": t_s,
        "mpe_iec_thermal_w_m2": e_iec_w_m2,
        "mpe_iec_thermal_w_cm2": e_iec_w_cm2,
        "mpe_explore_script_w_cm2": e_explore_teaching_w_cm2,
    }


def nohd_m(power_w: float, divergence_rad: float, mpe_w_cm2: float, aperture_m: float = 0.0) -> float:
    mpe_w_m2 = mpe_w_cm2 * 1e4
    inside = (4.0 * power_w) / (PI * mpe_w_m2) - aperture_m * aperture_m
    if inside <= 0.0:
        return 0.0
    return (1.0 / divergence_rad) * math.sqrt(inside)


def analyze_optics(spec: DeviceSpec) -> dict[str, Any]:
    """Run etendue, Dove prism ray-trace, dichroic walk-off, Gaussian ABCD, Optiland, and MPE/NOHD."""
    op = spec.optics
    ch = spec.chassis
    dove_a = op.dove_aperture_mm.num
    dove_diag = dove_a * math.sqrt(2.0)
    bore_mm = ch.clear_bore_mm.num
    radial_room_mm = (bore_mm - dove_diag) / 2.0

    # Volume comparison vs baseline reference tube
    v_ref_L = PI * ((ch.baseline_reference_od_mm.num / 2.0) ** 2) * ch.baseline_reference_len_mm.num / 1e6
    if ch.chassis_profile_default == "square_150x150" and ch.square_size_mm:
        v_this_L = (ch.square_size_mm.num ** 2) * ch.length_mm.num / 1e6
    else:
        v_this_L = PI * ((ch.round_od_mm.num / 2.0) ** 2) * ch.length_mm.num / 1e6

    # Dove prism length evaluations (D-31 for baseline, Edmund #49-424 for compact)
    dove_traces = {}
    for key, tv_len in op.dove_length_options_mm.items():
        dove_traces[key] = {
            "length_mm": tv_len.num,
            "source_ref": tv_len.source_ref,
            "center_587": trace_dove_prism_2d(dove_a, tv_len.num, 587.6, 0.0),
            "center_450": trace_dove_prism_2d(dove_a, tv_len.num, 450.0, 0.0),
            "center_635": trace_dove_prism_2d(dove_a, tv_len.num, 635.0, 0.0),
            "edge_plus_20pct": trace_dove_prism_2d(dove_a, tv_len.num, 587.6, 0.2 * dove_a),
        }

    # Etendue & divergence
    etendue: dict[str, Any] = {}
    if op.source_kind == "cob" and op.source_les_diameter_mm and op.collimator_focal_mm and op.output_focal_mm:
        les_d = op.source_les_diameter_mm.num
        les_r = les_d / 2.0
        f_col = op.collimator_focal_mm.num
        f_out = op.output_focal_mm.num
        div_col_rad = math.atan(les_r / f_col)
        div_out_rad = math.atan(les_r / f_out)
        # Full angle = 2 * half angle
        claim_beam = op.claim_beam_diameter_mm.num if op.claim_beam_diameter_mm else 75.0
        area_ratio_beam_vs_prism = (claim_beam / dove_a) ** 2
        throughput_fraction = (dove_a / claim_beam) ** 2
        # Etendue G = pi * A_src * sin^2(theta_NA) ~ pi * (pi r^2) * 1 for Lambertian hemisphere
        g_cob_full = PI * (PI * les_r * les_r)  # mm^2 * sr
        etendue = {
            "source_kind": "cob",
            "les_diameter_mm": les_d,
            "etendue_lambertian_hemisphere_mm2_sr": g_cob_full,
            "min_full_div_at_collimator_deg": math.degrees(2.0 * div_col_rad),
            "min_full_div_at_collimator_mrad": 2.0 * div_col_rad * 1e3,
            "min_full_div_at_output_deg": math.degrees(2.0 * div_out_rad),
            "min_full_div_at_output_mrad": 2.0 * div_out_rad * 1e3,
            "half_angle_div_at_output_mrad": div_out_rad * 1e3,
            "claim_divergence_mrad": op.claim_divergence_mrad.num if op.claim_divergence_mrad else None,
            "claim_unreachable_factor": (
                (div_out_rad * 1e3) / op.claim_divergence_mrad.num
                if op.claim_divergence_mrad
                else None
            ),
            "d15_working_divergence_deg": op.working_divergence_deg.num,
            "claim_beam_diameter_mm": claim_beam,
            "dove_aperture_mm": dove_a,
            "beam_to_aperture_area_ratio": area_ratio_beam_vs_prism,
            "unvignetted_area_fraction": throughput_fraction,
            "vignetted_loss_pct": (1.0 - throughput_fraction) * 100.0,
            "bp_28p2_seat_clearance_mm": (28.2 - dove_diag) / 2.0,
            "working_bore_radial_clearance_mm": radial_room_mm,
            "tag": "C",
        }
    else:
        ch_rows = []
        for c in op.channels:
            w0_m = (c.beam_minor_mm.num * 1e-3) / 2.0
            lam_m = c.wavelength_nm.num * 1e-9
            z_r = PI * w0_m * w0_m / lam_m
            q0 = 1j * z_r
            _, w_5m = gaussian_beam_params(q_propagate(q0, 5.0), lam_m)
            _, w_50m = gaussian_beam_params(q_propagate(q0, 50.0), lam_m)
            div_full_deg = math.degrees(2.0 * lam_m / (PI * w0_m))
            ch_rows.append({
                "id": c.id,
                "part_number": c.part_number,
                "wavelength_nm": c.wavelength_nm.num,
                "power_w": c.power_w.num,
                "rayleigh_range_m": z_r,
                "waist_1e2_radius_at_5m_mm": w_5m * 1e3,
                "waist_1e2_radius_at_50m_mm": w_50m * 1e3,
                "diffraction_limited_full_div_deg": div_full_deg,
                "etendue_mm2_sr": lam_m * lam_m * 1e6,
            })
        etendue = {
            "source_kind": "rgb_laser_diode",
            "channels": ch_rows,
            "dove_diagonal_mm": dove_diag,
            "carrier_round_id_mm": ch.carrier_id_mm.num,
            "prism_corner_vs_round_bore_mm": ch.carrier_id_mm.num - dove_diag,
            "requires_square_pocket_inside_carrier": dove_diag > ch.carrier_id_mm.num,
            "volume_reduction_factor_vs_baseline": v_ref_L / v_this_L,
            "tag": "C",
        }

    # Gaussian ABCD propagation through Dove optical path (L/n) and throw distances.
    # COB [T]: treat the LES radius as the Gaussian waist stand-in
    # (w0 = LES diameter / 2). For the 22 mm LES this is 11 mm. This is an
    # etendue-scale assumption, not a measured collimated waist.
    # RGB laser [T]: w0 = 0.5 mm from the compact diode study.
    lam_ref_m = 587.6e-9 if op.source_kind == "cob" else 520.0e-9
    n_ref = nbk7_index(lam_ref_m * 1e9)
    if op.source_kind == "rgb_laser_diode":
        w0_abcd_m = 0.0005
        w0_assumption = (
            "[T] Compact RGB Gaussian waist w0 = 0.5 mm from the diode study; "
            "not a measured waist."
        )
    else:
        les_d_mm = op.source_les_diameter_mm.num if op.source_les_diameter_mm else 22.0
        w0_abcd_m = (les_d_mm / 2.0) * 1e-3
        w0_assumption = (
            f"[T] COB Gaussian waist w0 equals half the LES diameter "
            f"({les_d_mm:.1f} mm LES -> w0 = {les_d_mm / 2.0:.1f} mm). "
            "This is an etendue-scale stand-in, not a measured collimated waist."
        )
    z_r_abcd = PI * w0_abcd_m * w0_abcd_m / lam_ref_m
    q_after_dove = q_propagate(1j * z_r_abcd, (op.dove_length_mm.num * 1e-3) / n_ref)
    abcd_samples = {}
    for z_m in (0.0, 0.5, 5.0, 12.0, 50.0):
        R_m, w_m = gaussian_beam_params(q_propagate(q_after_dove, z_m), lam_ref_m)
        abcd_samples[f"{z_m:g}m"] = {
            "w_mm": w_m * 1e3,
            "R_m": None if math.isinf(R_m) else R_m,
        }

    # Calculation-only IEC 60825-1 MPE / NOHD table
    mpe_0p25 = mpe_teaching_iec_60825_1(0.25)
    mpe_10 = mpe_teaching_iec_60825_1(10.0)
    nohd_table = []
    for p_w in (0.0045, 0.0135, 0.1, 1.0, 5.0):
        for phi_label, phi_rad in (("1_mrad_pencil", 0.001), ("10_mrad", 0.01), ("41.9_mrad_D15_2p4deg", math.radians(2.4))):
            nohd_table.append({
                "power_w": p_w,
                "divergence_label": phi_label,
                "divergence_rad": phi_rad,
                "nohd_iec_0p25s_m": nohd_m(p_w, phi_rad, mpe_0p25["mpe_iec_thermal_w_cm2"]),
                "nohd_iec_10s_m": nohd_m(p_w, phi_rad, mpe_10["mpe_iec_thermal_w_cm2"]),
                "nohd_explore_10s_m": nohd_m(p_w, phi_rad, mpe_10["mpe_explore_script_w_cm2"]),
            })

    return {
        "config_id": spec.config_id,
        "volume_this_L": v_this_L,
        "volume_baseline_ref_L": v_ref_L,
        "volume_ratio_baseline_over_this": v_ref_L / v_this_L,
        "dove_aperture_mm": dove_a,
        "dove_diagonal_mm": dove_diag,
        "clear_bore_mm": bore_mm,
        "radial_clearance_mm": radial_room_mm,
        "optimal_dove_length_587nm_mm": optimal_dove_length_mm(dove_a, 587.6),
        "dove_length_evaluations": dove_traces,
        "dichroic_walkoff": analyze_dichroic_walkoff(spec),
        "etendue": etendue,
        "gaussian_abcd": {
            "wavelength_nm": lam_ref_m * 1e9,
            "w0_mm": w0_abcd_m * 1e3,
            "w0_assumption": w0_assumption,
            "z_rayleigh_m": z_r_abcd,
            "after_dove_plus_throw": abcd_samples,
            "tag": "C",
        },
        "optiland": run_optiland_check(spec),
        "mpe_nohd_calculation_only": {
            "warning": (
                "CALCULATION / TEACHING ONLY -- NOT IEC 60825-1 CLASSIFICATION, "
                "NOT IEC 62471 RISK GROUP, AND NOT FDA/CDRH VARIANCE."
            ),
            "mpe_0p25s": mpe_0p25,
            "mpe_10s": mpe_10,
            "nohd_table": nohd_table,
            "tag": "C",
        },
    }
