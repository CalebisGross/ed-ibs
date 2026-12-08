"""
MPE / NOHD style calculation ONLY for study comparison.
Uses simplified visible CW formulas commonly shown in teaching notes.
NOT a product classification. NOT IEC/ANSI certification.
Sources for formula shapes: ANSI Z136.1 / IEC 60825-1 conceptual (see docs).
"""
from __future__ import annotations
import math

def mpe_visible_cw_w_per_cm2(t_s: float = 10.0) -> float:
    # Simplified photochemical/thermal teaching form for 400-700 nm CW,
    # MPE ~ 1e-3 W/cm^2 for long exposure class examples is often cited;
    # here use the common 10 s pulse-train style: 1.8 t^{-0.25} * 1e-3 J/cm2 / t
    # -> H = 1.8e-3 * t^{-0.25} J/cm2, E = H/t W/cm2
    H = 1.8e-3 * (t_s ** -0.25)  # J/cm^2 [A teaching formula]
    return H / t_s  # W/cm^2

def nohd_m(power_w: float, divergence_rad: float, mpe_w_cm2: float, a_m: float = 0.0) -> float:
    # NOHD ≈ (1/phi) * sqrt(4P/(pi MPE) - a^2)
    mpe_w_m2 = mpe_w_cm2 * 1e4
    inside = 4 * power_w / (math.pi * mpe_w_m2) - a_m**2
    if inside <= 0:
        return 0.0
    return (1.0 / divergence_rad) * math.sqrt(inside)

def main():
    mpe = mpe_visible_cw_w_per_cm2(10.0)
    print(f"MPE teaching value at t=10 s: {mpe:.3e} W/cm^2 [A formula]")
    for P in (0.0045, 0.1, 1.0, 5.0):
        for phi in (0.001, 0.01, 0.042):  # rad full-ish angles [A]
            r = nohd_m(P, phi, mpe)
            print(f"P={P:5.4f} W, phi={phi:5.3f} rad -> NOHD={r:8.2f} m [C from teaching formula]")
    print('No product class assigned. Calculation only.')

if __name__ == '__main__':
    main()
