"""Compare analytic SHO period to a tiny RK4, and mention repo solver path."""
from __future__ import annotations
import math

def rk4_period(I, K, dt=1e-4, seconds=2.0):
    theta, omega = math.radians(12), 0.0
    t = 0.0
    crossings = []
    prev = theta
    while t < seconds:
        def deriv(th, w):
            return w, -(K/I)*th
        k1th, k1w = deriv(theta, omega)
        k2th, k2w = deriv(theta + 0.5*dt*k1th, omega + 0.5*dt*k1w)
        k3th, k3w = deriv(theta + 0.5*dt*k2th, omega + 0.5*dt*k2w)
        k4th, k4w = deriv(theta + dt*k3th, omega + dt*k3w)
        theta += dt*(k1th + 2*k2th + 2*k3th + k4th)/6
        omega += dt*(k1w + 2*k2w + 2*k3w + k4w)/6
        t += dt
        if prev > 0 >= theta:
            crossings.append(t)
        prev = theta
    if len(crossings) >= 2:
        # successive same-direction zero crossings are one full period apart
        period = crossings[1] - crossings[0]
        return 1.0 / period
    return float('nan')

def main():
    I = 4.368e-5  # [S]
    K = 0.1104    # [S]
    f_an = (1/(2*math.pi))*math.sqrt(K/I)
    f_rk = rk4_period(I, K)
    print(f'analytic f={f_an:.6f} Hz [C]')
    print(f'rk4 f≈{f_rk:.6f} Hz [simulated toy]')
    print('Repo solver: sim/src/physics/EscapementSolver.ts (unchanged by this explore branch)')
    try:
        import mujoco
        print('mujoco', mujoco.__version__, 'import OK')
    except Exception as e:
        print('mujoco', e)
    try:
        import pychrono
        print('pychrono', getattr(pychrono,'__version__','?'), 'import OK')
    except Exception as e:
        print('pychrono', e)

if __name__ == '__main__':
    main()
