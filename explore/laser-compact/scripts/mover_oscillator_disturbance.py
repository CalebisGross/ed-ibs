"""
Pan/tilt disturbance estimates for the compact laser oscillator [C/A].

Uses the pass-3 study I and K (f0 about 8.12 Hz) from sizing.json.
Does not modify EscapementSolver.ts.

The 0.5 deg oscillator bias budget used for alpha_max is a STUDY ASSUMPTION [T],
not a locked main target. D-37 (0.25 mm / any orientation) remains the locked
OPEN item listed under D-N14.

  python explore/laser-compact/scripts/mover_oscillator_disturbance.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZING = ROOT / "models" / "generated" / "sizing.json"
MAN = ROOT / "models" / "generated" / "mover_manifest.json"
OUT = ROOT / "models" / "generated" / "mover_disturbance.json"

# STUDY ASSUMPTION for accel sizing (not a locked main constant) [T]
THETA_BIAS_MAX_DEG = 0.5
RADIAL_SHIFT_TARGET_MM = 0.25  # locked main target D-37 [S], used as budget
Q_ASSUMED = 40.0


def main():
    s = json.loads(SIZING.read_text())
    man = json.loads(MAN.read_text()) if MAN.exists() else {}
    I = float(s["I_kg_m2"])
    K = float(s["K0_N_m_per_rad"])
    f0 = float(s["f0_Hz"])
    m = float(s["mass_g"]) / 1000.0
    omega0 = 2 * math.pi * f0

    theta_max = math.radians(THETA_BIAS_MAX_DEG)
    alpha_max = theta_max * K / I
    alpha_max_deg = math.degrees(alpha_max)

    cm = man.get("cm_report", {})
    torque = man.get("holding_torque", {})
    env = man.get("envelope_mm", {})
    mass = man.get("mass_predicted_kg", {})

    head_mass_kg = float(mass.get("head") or torque.get("head_mass_kg") or 0.33)
    yoke_mass_kg = float(mass.get("yoke_and_base") or 0.52)
    mover_mass_kg = float(mass.get("mover") or (head_mass_kg + yoke_mass_kg))

    # Axis placed at predicted CM; residual packaging tolerance [A]
    r_cm_residual_m = float(torque.get("residual_cm_assumption_mm", 2.0)) / 1000.0
    f_inertial = head_mass_kg * alpha_max * r_cm_residual_m
    f_gravity = head_mass_kg * 9.81
    inertial_over_g = f_inertial / f_gravity if f_gravity else 0.0

    r_com_ring_m = 0.0005
    tau_g = m * 9.81 * r_com_ring_m
    theta_g = tau_g / K

    alpha_spectral_max = (theta_max / 2) * (K / I) / Q_ASSUMED

    t_a = 0.35
    v_peak_deg = alpha_max_deg * t_a
    s_accel = 0.5 * alpha_max_deg * t_a**2
    pan_range_deg = 540.0
    s_cruise = max(pan_range_deg - 2 * s_accel, 0.0)
    t_cruise = s_cruise / v_peak_deg if v_peak_deg > 0 else 0.0
    t_total = 2 * t_a + t_cruise

    tilt_range_deg = 270.0
    s_accel_t = 0.5 * alpha_max_deg * t_a**2
    s_cruise_t = max(tilt_range_deg - 2 * s_accel_t, 0.0)
    t_cruise_t = s_cruise_t / v_peak_deg if v_peak_deg > 0 else 0.0
    t_tilt = 2 * t_a + t_cruise_t

    conflicts = []
    if theta_g > theta_max:
        conflicts.append(
            "Gravity COM bias on the balance already exceeds the 0.5 deg STUDY bias budget; "
            "any-orientation / 0.25 mm (D-37) remains OPEN and is worse under continuous reorientation."
        )
    if inertial_over_g > 0.25:
        conflicts.append(
            "Inertial bearing load during max accel exceeds 0.25 g; radial-shift budget needs FEA before claiming 0.25 mm."
        )
    conflicts.append(
        "EscapementSolver is 1-DOF and does not model gravity, tilt, or pan. These numbers are external estimates [C/A]."
    )
    conflicts.append(
        "Moving-head motion continuously exercises D-37 (any orientation + 0.25 mm). That is a product conflict to decide, not a solver tweak."
    )

    result = {
        "tag": "modeled_predicted_not_measured",
        "pass": 6,
        "oscillator": {
            "I_kg_m2": I,
            "K_N_m_per_rad": K,
            "f0_Hz": f0,
            "omega0_rad_s": omega0,
            "balance_mass_kg": m,
        },
        "tolerances_study": {
            "theta_bias_max_deg": THETA_BIAS_MAX_DEG,
            "theta_bias_is_study_assumption_not_locked_target": True,
            "radial_shift_target_mm": RADIAL_SHIFT_TARGET_MM,
            "Q_assumed": Q_ASSUMED,
        },
        "cm_and_axis": {
            "cm_from_rear_mm": cm.get("cm_from_rear_mm"),
            "cm_offset_from_geometric_mid_mm": cm.get("cm_offset_from_mid_mm"),
            "tilt_axis_at_predicted_cm": True,
            "residual_cm_assumption_mm": r_cm_residual_m * 1000.0,
            "holding_torque_margin_vs_gravity": torque.get("margin_vs_gravity"),
            "holding_torque_margin_vs_accel": torque.get("margin_vs_accel"),
        },
        "limits": {
            "alpha_max_rad_s2": alpha_max,
            "alpha_max_deg_s2": alpha_max_deg,
            "alpha_spectral_at_f0_deg_s2": math.degrees(alpha_spectral_max),
            "v_peak_deg_s": v_peak_deg,
            "pan_540_deg_time_s": t_total,
            "tilt_270_deg_time_s": t_tilt,
            "t_accel_s": t_a,
        },
        "gravity_and_shift": {
            "tau_gravity_bias_N_m": tau_g,
            "theta_gravity_bias_deg": math.degrees(theta_g),
            "inertial_force_over_weight": inertial_over_g,
            "note": (
                "0.25 mm is a structural radial-center target under gravity [S D-37]. "
                "This script does not compute compliance; it only compares inertial load to 1 g. "
                "0.5 deg bias is a study assumption for alpha_max, not a locked target."
            ),
        },
        "mass_volume_predicted": {
            "head_mass_kg": head_mass_kg,
            "yoke_and_base_mass_kg": yoke_mass_kg,
            "mover_mass_kg": mover_mass_kg,
            "head_volume_L": float(s["V_study_mm3"]) / 1e6,
            "mover_envelope_mm": {
                "w": env.get("w"),
                "d": env.get("d"),
                "h_above_clamp": env.get("h_above_clamp"),
            },
            "mover_envelope_volume_L_above_clamp": env.get("volume_L_above_clamp"),
            "mover_envelope_volume_L_including_pan_motor": env.get(
                "volume_L_including_pan_motor"
            ),
            "current_fixed_tube_L": 3.17,
        },
        "conflicts_with_locked_targets": conflicts,
        "assumptions": [
            "Disturbance torque on the oscillator axis is I * alpha_coupled [A].",
            "No EscapementSolver constants were changed.",
            "0.5 deg bias budget is a study assumption [T], not a locked main target.",
            "Q=40 is assumed for spectral pump estimate [A].",
            "Tilt axis placed at lumped-mass predicted CM; 2 mm residual for torque [A].",
            "Numbers are predictions for the explore branch only.",
        ],
    }

    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
