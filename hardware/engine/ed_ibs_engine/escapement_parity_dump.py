"""Dump Python RK4 EscapementSolver metrics for live TypeScript parity checks.

Reads a JSON request from stdin and writes a JSON result to stdout. The
algorithm is the Python mirror in escapement_budget.py. This module does not
retune constants.
"""

from __future__ import annotations

import json
import sys
from typing import Any

from .solvers.escapement_budget import (
    SolverParams,
    advance_to_time,
    create_initial_state,
    rk4_step,
)


def _params_from_request(raw: dict[str, Any]) -> SolverParams:
    return SolverParams(
        inertia=float(raw["inertia"]),
        stiffness=float(raw["stiffness"]),
        c0=float(raw["c0"]),
        c_eddy=float(raw["cEddy"]),
        torque_magnitude=float(raw["torqueMagnitude"]),
        lift_half_angle=float(raw["liftHalfAngle"]),
        blank_half_angle=float(raw["blankHalfAngle"]),
        unlock_amplitude=float(raw["unlockAmplitude"]),
        tooth_count=int(raw["toothCount"]),
        omega_epsilon=float(raw["omegaEpsilon"]),
    )


def _state_payload(state) -> dict[str, Any]:
    return {
        "t": state.t,
        "step": state.step,
        "theta": state.theta,
        "omega": state.omega,
        "validBeats": state.valid_beats,
        "rawCrossings": state.raw_crossings,
        "peakSinceCrossing": state.peak_since_crossing,
        "lastHalfPeak": state.last_half_peak,
        "prevHalfPeak": state.prev_half_peak,
        "angularBlank": state.angular_blank,
        "lastBlankDuration": state.last_blank_duration,
        "blankEventCount": state.blank_event_count,
        "lastHalfPeriod": state.last_half_period,
        "prevHalfPeriod": state.prev_half_period,
        "beatError": state.beat_error,
        "mechAngle": state.mech_angle,
        "opticalAngle": state.optical_angle,
    }


def run_case(params: SolverParams, theta0: float, omega0: float, t_target: float, dt: float, sample_every: int) -> dict[str, Any]:
    state = create_initial_state(theta0, omega0, params.blank_half_angle)
    samples = [_state_payload(state)]
    target_step = int(t_target / dt + 1e-12)
    while state.step < target_step:
        state = rk4_step(state, params, dt)
        if sample_every > 0 and (state.step % sample_every == 0 or state.step == target_step):
            samples.append(_state_payload(state))
    checked = advance_to_time(create_initial_state(theta0, omega0, params.blank_half_angle), params, t_target, dt)
    if checked.step != state.step or checked.theta != state.theta or checked.omega != state.omega:
        raise RuntimeError("advance_to_time drifted from stepwise RK4 dump")
    return {"final": _state_payload(state), "samples": samples}


def main() -> int:
    req = json.load(sys.stdin)
    dt = float(req.get("dt", 0.00025))
    sample_every = int(req.get("sampleEvery", 400))
    out_cases = {}
    for name, case in req["cases"].items():
        params = _params_from_request(case["params"])
        out_cases[name] = run_case(
            params,
            float(case["theta0"]),
            float(case["omega0"]),
            float(case["tTarget"]),
            dt,
            sample_every,
        )
    json.dump({"engine": "python", "cases": out_cases}, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
