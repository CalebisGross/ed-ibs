"""
Physics sizing for the scaled laser-compact study.

Caleb, Dec 7, 2026: approved scaling parts down for this laser variant only.
Main locked targets stay untouched.

Tags: [T] study choice, [C] calculated, [S] catalog/source, [A] assumed material constant.
"""

from __future__ import annotations
import json
import math
from pathlib import Path

PI = math.pi

E_TI = 114e9  # Pa [S]
RHO_TI = 4430.0  # kg/m3 [A]
RHO_CU = 8960.0  # kg/m3 [A]
THETA = math.radians(18.0)  # [T]
SIGMA_CAP = 510e6  # Pa [T user threshold]


def annulus_mass(ro, ri, h, rho):
    return PI * (ro**2 - ri**2) * h * rho


def annulus_I(m, ro, ri):
    return 0.5 * m * (ro**2 + ri**2)


def f_from_K(I, K):
    return (1 / (2 * PI)) * math.sqrt(K / I)


def leaf_K(N, E, b, t, L):
    return N * E * b * (t**3) / (12.0 * L)


def sigma_leaf(E, t, theta, L):
    return E * t * theta / (2.0 * L)


def main():
    # Pass 3 balance: OD 34 / ID 20 / H 4.0 mm (around larger barrel) [T]
    ro, ri, h = 0.017, 0.010, 0.0040
    rho = 0.55 * RHO_TI + 0.45 * RHO_CU  # [T]
    m = annulus_mass(ro, ri, h, rho)
    I = annulus_I(m, ro, ri)

    # 0.005 in Ti shim leaves [S McMaster 5747T31], narrow width [T]
    t = 0.005 * 25.4e-3
    b = 0.0012
    N = 4
    L0 = 0.012
    K0 = leaf_K(N, E_TI, b, t, L0)
    f0 = f_from_K(I, K0)
    sig0 = sigma_leaf(E_TI, t, THETA, L0)

    L_long = 0.014
    L_stress = E_TI * t * THETA / (2.0 * SIGMA_CAP)
    L_short = max(L_stress, 0.008)
    f_long = f_from_K(I, leaf_K(N, E_TI, b, t, L_long))
    f_short = f_from_K(I, leaf_K(N, E_TI, b, t, L_short))

    # Pass 3: 1.500 in tube so 3x CPS lasers fit inside ID [S/T]
    chassis_od = 1.500 * 25.4e-3  # [S] 1.500 in tube stock
    wall = 0.049 * 25.4e-3
    chassis_id = chassis_od - 2 * wall
    chassis_L = 0.110  # [T]

    V = PI * (chassis_od / 2) ** 2 * chassis_L
    V_old = PI * (0.060) ** 2 * 0.280

    result = {
        "pass": 3,
        "architecture": "hollow Dove carrier on OD bearings; no on-axis shaft",
        "balance_ro_mm": ro * 1e3,
        "balance_ri_mm": ri * 1e3,
        "balance_h_mm": h * 1e3,
        "rho_mix": rho,
        "mass_g": m * 1e3,
        "I_kg_m2": I,
        "leaf_t_mm": t * 1e3,
        "leaf_b_mm": b * 1e3,
        "leaf_L0_mm": L0 * 1e3,
        "leaf_N": N,
        "K0_N_m_per_rad": K0,
        "f0_Hz": f0,
        "sigma_MPa": sig0 / 1e6,
        "L_long_mm": L_long * 1e3,
        "L_short_mm": L_short * 1e3,
        "f_long_Hz": f_long,
        "f_short_Hz": f_short,
        "clear_bore_mm": 6.0,
        "chassis_od_mm": chassis_od * 1e3,
        "chassis_id_mm": chassis_id * 1e3,
        "chassis_L_mm": chassis_L * 1e3,
        "V_study_mm3": V * 1e9,
        "V_current_mm3": V_old * 1e9,
        "ratio": V_old / V,
        "band_vs_4_20": (
            f"Study curb band {f_long:.2f} to {f_short:.2f} Hz [C]. "
            f"Nominal at L0={L0*1e3:.1f} mm is {f0:.2f} Hz [C]. "
            "Main 4 to 20 Hz target [S] is not retuned; this variant lands near mid/high band."
        ),
    }

    out = Path(__file__).resolve().parents[1] / "models" / "generated" / "sizing.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")

    print("=== Laser-compact sizing [C unless noted] ===")
    for k, v in result.items():
        if isinstance(v, float):
            print(f"{k}={v:.6g}")
        else:
            print(f"{k}={v}")


if __name__ == "__main__":
    main()
