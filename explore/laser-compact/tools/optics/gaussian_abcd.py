"""Gaussian beam ABCD calculator. Calculation only. Not a product safety claim."""
from __future__ import annotations
import math

def q_propagate(q, z):
    return q + z

def q_lens(q, f):
    # ABCD: A=1,B=0,C=-1/f,D=1
    return q / (-q/f + 1)

def waist_from_q(q, wavelength):
    inv = 1/q
    R = 1/inv.real if abs(inv.real) > 1e-30 else float('inf')
    w = math.sqrt(-wavelength / (math.pi * inv.imag))
    return R, w

def main():
    lam = 635e-9  # [S CPS635 typ]
    w0 = 0.5e-3   # [A] 1 mm 1/e2 diameter -> w0=0.5 mm
    zR = math.pi * w0**2 / lam
    q0 = 1j * zR
    print(f"lambda={lam*1e9:.1f} nm [S], w0={w0*1e3:.2f} mm [A], zR={zR*1e3:.2f} mm [C]")
    for z in (0.0, 0.05, 0.5, 5.0, 12.0):
        q = q_propagate(q0, z)
        R, w = waist_from_q(q, lam)
        print(f"z={z:5.2f} m -> w={w*1e3:7.3f} mm, R={R:g} m [C]")
    # thin lens f=100 mm then 1 m propagate
    q1 = q_lens(q_propagate(q0, 0.04), 0.1)
    q2 = q_propagate(q1, 1.0)
    R, w = waist_from_q(q2, lam)
    print(f"after f=100 mm lens + 1 m: w={w*1e3:.3f} mm [C]")

if __name__ == '__main__':
    main()
