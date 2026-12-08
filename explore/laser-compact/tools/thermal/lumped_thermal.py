"""Lumped thermal model. Calculation only."""
from __future__ import annotations

def dT_steady(P_waste_w: float, h_w_m2k: float, area_m2: float) -> float:
    return P_waste_w / (h_w_m2k * area_m2)

def main():
    # CPS-class: ~0.5 W electrical, ~0 optical => ~0.5 W waste [A]
    cases = [
        ('CPS-class 0.5 W', 0.5, 10.0, 0.002),   # h, A assumed
        ('1 W diode', 1.0, 10.0, 0.004),
        ('150 W COB-like', 120.0, 25.0, 0.02),
    ]
    for name, P, h, A in cases:
        print(f"{name}: dT={dT_steady(P,h,A):.1f} K [C] with h={h} W/m^2K [A], A={A} m^2 [A]")

if __name__ == '__main__':
    main()
