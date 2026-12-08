"""
Pan/tilt disturbance estimates for the compact laser oscillator [C/A].

Uses the pass-3 study I and K (f0 about 8.12 Hz) from sizing.json.
Does not modify EscapementSolver.ts. Prints a predicted speed/accel envelope.

  python explore/laser-compact/scripts/mover_oscillator_disturbance.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZING = ROOT / "models" / "generated" / "sizing.json"
OUT = ROOT / "models" / "generated" / "mover_disturbance.json"

# Tolerances [T] for this study (not locked main constants)
THETA_BIAS_MAX_DEG = 0.5  # bias angle from inertial torque [T]
RADIAL_SHIFT_TARGET_MM = 0.25  # locked main target D-37 [S], used as budget
Q_ASSUMED = 40.0  # assumed quality factor for resonant pump estimate [A]


def main():
    s = json.loads(SIZING.read_text())
    I = float(s["I_kg_m2"])
    K = float(s["K0_N_m_per_rad"])
    f0 = float(s["f0_Hz"])
    m = float(s["mass_g"]) / 1000.0
    omega0 = 2 * math.pi * f0

    # Bias from oscillator-axis angular acceleration: tau = I * alpha, theta = tau / K
    theta_max = math.radians(THETA_BIAS_MAX_DEG)
    alpha_max = theta_max * K / I  # rad/s^2
    alpha_max_deg = math.degrees(alpha_max)

    # Head kinematics (predicted envelopes) [T/A]
    # Tilt about head CM; pan about vertical through base.
    head_mass_kg = 0.55  # bare head estimate with lasers/optics [A]
    yoke_mass_kg = 0.85  # arms + motors + base shell [A]
    mover_mass_kg = head_mass_kg + yoke_mass_kg
    r_tilt_arm_m = 0.055  # head CM to tilt axis (should be ~0 if balanced) [T]
    # Residual CM offset after balancing [A]
    r_cm_residual_m = 0.005
    # Inertial force on bearings during tilt accel
    f_inertial = head_mass_kg * alpha_max * r_cm_residual_m
    # Without FEA, compare inertial load to 1 g static as a ratio [C]
    f_gravity = head_mass_kg * 9.81
    inertial_over_g = f_inertial / f_gravity

    # Gravity reorientation: continuous change of "up" vs flexure null.
    # Bias torque from COM offset of balance ring under gravity [C/A]
    # tau_g_max = m_ring * g * r_com_ring (worst orientation)
    r_com_ring_m = 0.0005  # 0.5 mm residual COM of balance [A]
    tau_g = m * 9.81 * r_com_ring_m
    theta_g = tau_g / K

    # Resonant pump: if accel spectrum near f0, amplitude gain ~ Q.
    # Limit spectral component of alpha at f0 so forced theta < theta_max / 2
    alpha_spectral_max = (theta_max / 2) * (K / I) / Q_ASSUMED

    # Trapezoidal move profile for 540 deg pan under alpha_max
    pan_range_deg = 540.0
    # Accel for t_a, cruise, decel for t_a. Choose t_a so peak speed is usable.
    t_a = 0.35  # s [T]
    v_peak_deg = alpha_max_deg * t_a
    s_accel = 0.5 * alpha_max_deg * t_a**2
    s_cruise = max(pan_range_deg - 2 * s_accel, 0.0)
    t_cruise = s_cruise / v_peak_deg if v_peak_deg > 0 else 0.0
    t_total = 2 * t_a + t_cruise

    # Tilt 270 deg same alpha budget
    tilt_range_deg = 270.0
    s_accel_t = 0.5 * alpha_max_deg * t_a**2
    s_cruise_t = max(tilt_range_deg - 2 * s_accel_t, 0.0)
    t_cruise_t = s_cruise_t / v_peak_deg if v_peak_deg > 0 else 0.0
    t_tilt = 2 * t_a + t_cruise_t

    conflicts = []
    if theta_g > theta_max:
        conflicts.append(
            "Gravity COM bias on the balance already exceeds the 0.5 deg study bias budget; "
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
        "oscillator": {
            "I_kg_m2": I,
            "K_N_m_per_rad": K,
            "f0_Hz": f0,
            "omega0_rad_s": omega0,
            "balance_mass_kg": m,
        },
        "tolerances_study": {
            "theta_bias_max_deg": THETA_BIAS_MAX_DEG,
            "radial_shift_target_mm": RADIAL_SHIFT_TARGET_MM,
            "Q_assumed": Q_ASSUMED,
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
                "This script does not compute compliance; it only compares inertial load to 1 g."
            ),
        },
        "mass_volume_predicted": {
            "head_mass_kg": head_mass_kg,
            "yoke_and_base_mass_kg": yoke_mass_kg,
            "mover_mass_kg": mover_mass_kg,
            "head_volume_L": float(s["V_study_mm3"]) / 1e6,
            "mover_envelope_mm": {"w": 160, "d": 160, "h": 280},
            "mover_envelope_volume_L": 160 * 160 * 280 / 1e6,
        },
        "conflicts_with_locked_targets": conflicts,
        "assumptions": [
            "Disturbance torque on the oscillator axis is I * alpha_coupled [A].",
            "No EscapementSolver constants were changed.",
            "Q=40 is assumed for spectral pump estimate [A].",
            "Head and yoke masses are order-of-magnitude packaging estimates [A].",
            "Numbers are predictions for the explore branch only.",
        ],
    }

    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
