"""Escapement RK4 wrapper, remontoire sizing, indexer & D-30 drive-train budget.

Reuses the exact RK4 algorithm from sim/src/physics/EscapementSolver.ts
(dt = 0.00025 s, directional-lift-zone-drive, interpolated blank enter/exit
including single-step bracket crossing) WITHOUT retuning any baseline constant.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from ..schema import DeviceSpec
from .flexure import beam_stiffness, natural_frequency_hz, spec_stiffness, stress_floor_length_m

PI = math.pi
DEG = PI / 180.0
G_ACCEL = 9.80665


@dataclass(frozen=True)
class SolverParams:
    inertia: float
    stiffness: float
    c0: float
    c_eddy: float
    torque_magnitude: float
    lift_half_angle: float
    blank_half_angle: float
    unlock_amplitude: float
    tooth_count: int
    omega_epsilon: float


@dataclass
class SolverState:
    t: float
    step: int
    theta: float
    omega: float
    valid_beats: int = 0
    raw_crossings: int = 0
    peak_since_crossing: float = 0.0
    last_half_peak: float = 0.0
    prev_half_peak: float = 0.0
    angular_blank: bool = False
    blank_enter_time: float | None = None
    last_blank_duration: float | None = None
    blank_event_count: int = 0
    last_cross_time: float | None = None
    prev_cross_time: float | None = None
    last_half_period: float | None = None
    prev_half_period: float | None = None
    beat_error: float | None = None
    mech_angle: float = 0.0
    optical_angle: float = 0.0


def create_initial_state(theta: float, omega: float, blank_half_angle: float) -> SolverState:
    abs_t = abs(theta)
    return SolverState(
        t=0.0,
        step=0,
        theta=theta,
        omega=omega,
        peak_since_crossing=abs_t,
        last_half_peak=abs_t,
        prev_half_peak=abs_t,
        angular_blank=abs_t <= blank_half_angle,
    )


def escapement_torque(theta: float, omega: float, params: SolverParams) -> float:
    if not (params.torque_magnitude > 0.0):
        return 0.0
    if abs(theta) <= params.lift_half_angle and abs(omega) > params.omega_epsilon:
        return params.torque_magnitude * (1.0 if omega > 0.0 else -1.0)
    return 0.0


def _accel(theta: float, omega: float, params: SolverParams) -> float:
    tau = escapement_torque(theta, omega, params)
    damp = params.c0 + params.c_eddy
    return (tau - damp * omega - params.stiffness * theta) / params.inertia


def _cross_fraction(theta0: float, theta1: float, level: float) -> float:
    denom = theta0 - theta1
    if denom == 0.0:
        return 1.0
    frac = (theta0 - level) / denom
    if frac < 0.0:
        return 0.0
    if frac > 1.0:
        return 1.0
    return frac


def _is_new_zero_crossing(prev: float, nxt: float) -> bool:
    if prev == 0.0:
        return False
    if nxt == 0.0:
        return True
    return prev * nxt < 0.0


def rk4_step(state: SolverState, params: SolverParams, dt: float = 0.00025) -> SolverState:
    """Exact Python mirror of sim/src/physics/EscapementSolver.ts step()."""
    if not (params.inertia > 0.0) or not (dt > 0.0):
        raise ValueError("Solver requires positive inertia and dt.")
    theta0 = state.theta
    omega0 = state.omega

    a1 = _accel(theta0, omega0, params)
    t2 = theta0 + 0.5 * dt * omega0
    w2 = omega0 + 0.5 * dt * a1
    a2 = _accel(t2, w2, params)
    t3 = theta0 + 0.5 * dt * w2
    w3 = omega0 + 0.5 * dt * a2
    a3 = _accel(t3, w3, params)
    t4 = theta0 + dt * w3
    w4 = omega0 + dt * a3
    a4 = _accel(t4, w4, params)

    theta1 = theta0 + (dt / 6.0) * (omega0 + 2.0 * w2 + 2.0 * w3 + w4)
    omega1 = omega0 + (dt / 6.0) * (a1 + 2.0 * a2 + 2.0 * a3 + a4)
    step_index = state.step + 1
    t1 = step_index * dt

    angular_blank = abs(theta1) <= params.blank_half_angle
    blank_enter_time = state.blank_enter_time
    last_blank_duration = state.last_blank_duration
    blank_event_count = state.blank_event_count
    abs0 = abs(theta0)
    abs1 = abs(theta1)

    if not state.angular_blank and abs1 <= params.blank_half_angle and abs0 > params.blank_half_angle:
        level = params.blank_half_angle if theta0 > 0.0 else -params.blank_half_angle
        blank_enter_time = state.t + _cross_fraction(theta0, theta1, level) * dt
        angular_blank = True
    elif state.angular_blank and abs1 > params.blank_half_angle and abs0 <= params.blank_half_angle:
        level = params.blank_half_angle if theta1 > 0.0 else -params.blank_half_angle
        exit_time = state.t + _cross_fraction(theta0, theta1, level) * dt
        if blank_enter_time is not None:
            last_blank_duration = exit_time - blank_enter_time
            blank_event_count += 1
        blank_enter_time = None
        angular_blank = False
    elif (
        not state.angular_blank
        and abs0 > params.blank_half_angle
        and abs1 > params.blank_half_angle
        and theta0 * theta1 < 0.0
    ):
        enter_level = params.blank_half_angle if theta0 > 0.0 else -params.blank_half_angle
        exit_level = params.blank_half_angle if theta1 > 0.0 else -params.blank_half_angle
        enter_time = state.t + _cross_fraction(theta0, theta1, enter_level) * dt
        exit_time = state.t + _cross_fraction(theta0, theta1, exit_level) * dt
        last_blank_duration = exit_time - enter_time
        blank_event_count += 1
        blank_enter_time = None
        angular_blank = False

    valid_beats = state.valid_beats
    raw_crossings = state.raw_crossings
    peak = max(state.peak_since_crossing, abs0, abs1)
    last_half_peak = state.last_half_peak
    prev_half_peak = state.prev_half_peak
    last_cross_time = state.last_cross_time
    prev_cross_time = state.prev_cross_time
    last_half_period = state.last_half_period
    prev_half_period = state.prev_half_period
    beat_error = state.beat_error
    mech_angle = state.mech_angle
    optical_angle = state.optical_angle

    if _is_new_zero_crossing(theta0, theta1):
        raw_crossings += 1
        cross_time = state.t + _cross_fraction(theta0, theta1, 0.0) * dt
        if peak > params.unlock_amplitude:
            valid_beats += 1
            if last_cross_time is not None:
                prev_half_period = last_half_period
                last_half_period = cross_time - last_cross_time
                if prev_half_period is not None and last_half_period is not None:
                    beat_error = last_half_period - prev_half_period
            prev_cross_time = last_cross_time
            last_cross_time = cross_time
            mech_angle += PI / params.tooth_count
            optical_angle += (2.0 * PI) / params.tooth_count
        prev_half_peak = last_half_peak
        last_half_peak = peak
        peak = abs1

    return SolverState(
        t=t1,
        step=step_index,
        theta=theta1,
        omega=omega1,
        valid_beats=valid_beats,
        raw_crossings=raw_crossings,
        peak_since_crossing=peak,
        last_half_peak=last_half_peak,
        prev_half_peak=prev_half_peak,
        angular_blank=angular_blank,
        blank_enter_time=blank_enter_time,
        last_blank_duration=last_blank_duration,
        blank_event_count=blank_event_count,
        last_cross_time=last_cross_time,
        prev_cross_time=prev_cross_time,
        last_half_period=last_half_period,
        prev_half_period=prev_half_period,
        beat_error=beat_error,
        mech_angle=mech_angle,
        optical_angle=optical_angle,
    )


def advance_to_time(state: SolverState, params: SolverParams, t_target: float, dt: float = 0.00025) -> SolverState:
    target_step = int(math.floor(t_target / dt + 1e-12))
    cur = state
    while cur.step < target_step:
        cur = rk4_step(cur, params, dt)
    return cur


def _energy_balance_torque(stiffness: float, q: float, lift_half: float, amp: float) -> float:
    return (PI * stiffness * amp * amp) / (4.0 * q * lift_half)


def _linear_decay_ratio(freq_hz: float, q: float, duration_s: float) -> float:
    return math.exp(-(PI * freq_hz * duration_s) / q)


def _harmonic_blank_duration(amp_rad: float, blank_half_rad: float, freq_hz: float) -> float:
    return (2.0 * math.asin(blank_half_rad / amp_rad)) / (2.0 * PI * freq_hz)


def _k_at(spec: DeviceSpec, length_m: float) -> float:
    fl = spec.flexure
    if fl.use_spec_curb_law and fl.k_base_n_m_per_rad and fl.l_ref_m:
        return spec_stiffness(length_m, fl.k_base_n_m_per_rad.num, fl.l_ref_m.num)
    return beam_stiffness(
        fl.leaf_count.integer,
        fl.material.young_modulus_pa.num,
        fl.width_m.num,
        fl.thickness_m.num,
        length_m,
    )


def _swing(inertia: float, k: float, omega_arm: float, r0: float, drag: float, step_rad: float, dt: float = 1e-5):
    th, v, t = 0.0, 0.0, 0.0

    def acc(th_: float, v_: float, t_: float) -> float:
        return (k * (r0 + omega_arm * t_ - th_) - (drag if v_ > 0.0 else 0.0)) / inertia

    while t < 0.2:
        k1v = acc(th, v, t)
        k1x = v
        k2v = acc(th + 0.5 * dt * k1x, v + 0.5 * dt * k1v, t + 0.5 * dt)
        k2x = v + 0.5 * dt * k1v
        k3v = acc(th + 0.5 * dt * k2x, v + 0.5 * dt * k2v, t + 0.5 * dt)
        k3x = v + 0.5 * dt * k2v
        k4v = acc(th + dt * k3x, v + dt * k3v, t + dt)
        k4x = v + dt * k3v
        th2 = th + (dt / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
        v2 = v + (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v)
        if th2 >= step_rad:
            fr = (step_rad - th) / (th2 - th)
            tt = t + fr * dt
            return tt, step_rad, v + fr * (v2 - v), r0 + omega_arm * tt - step_rad
        if t > 0.002 and v2 <= 0.0:
            fr = v / (v - v2)
            tt = t + fr * dt
            thr = th + fr * (th2 - th)
            return tt, thr, 0.0, r0 + omega_arm * tt - thr
        th, v, t = th2, v2, t + dt
    return t, th, v, r0 + omega_arm * t - th


def _find_r0(inertia: float, k: float, omega_arm: float, drag: float, step_rad: float) -> float:
    lo, hi = 0.0, 3.0 * (step_rad / 2.0)
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if _swing(inertia, k, omega_arm, mid, drag, step_rad)[1] >= step_rad:
            hi = mid
        else:
            lo = mid
    return hi


def _design_indexer_k(inertia: float, ts: float, f_hi: float, drag_max: float, step_rad: float) -> float:
    omega_arm = step_rad * 2.0 * f_hi
    k = inertia * (PI / ts) ** 2
    for _ in range(8):
        r0 = _find_r0(inertia, k, omega_arm, drag_max, step_rad)
        t1 = _swing(inertia, k, omega_arm, r0, drag_max, step_rad)[0]
        k *= (t1 / ts) ** 2
    return k


def _motor_power(
    inertia: float,
    k: float,
    f_hz: float,
    ratio: float,
    eta: float,
    drag_max: float,
    step_rad: float,
    kt: float,
    r_ohm: float,
) -> dict[str, float]:
    omega_arm = step_rad * 2.0 * f_hz
    r0 = _find_r0(inertia, k, omega_arm, drag_max, step_rad)
    tb = 1.0 / (2.0 * f_hz)
    dt = 2e-5
    th, v, t = 0.0, 0.0, 0.0
    t_sq, t_pk, e_pos, e_neg = 0.0, 0.0, 0.0, 0.0
    while th < step_rad and t < tb:
        rel = r0 + omega_arm * t - th
        ta = k * rel
        acc = (ta - drag_max) / inertia
        v += acc * dt
        th += v * dt
        t_sq += ta * ta * dt
        t_pk = max(t_pk, abs(ta))
        e_pos += max(ta, 0.0) * omega_arm * dt
        e_neg += max(-ta, 0.0) * omega_arm * dt
        t += dt
    rel = r0 + omega_arm * t - step_rad
    while t < tb:
        ta = k * rel
        t_sq += ta * ta * dt
        t_pk = max(t_pk, abs(ta))
        e_pos += max(ta, 0.0) * omega_arm * dt
        e_neg += max(-ta, 0.0) * omega_arm * dt
        rel += omega_arm * dt
        t += dt
    t_rms = math.sqrt(t_sq / tb)
    tm_pk = t_pk / (ratio * eta)
    tm_rms = t_rms / (ratio * eta)
    n_rpm = omega_arm * ratio * 60.0 / (2.0 * PI)
    p_mech = (e_pos / eta + drag_max * step_rad / eta) / tb
    p_cu = (tm_rms / kt) ** 2 * r_ohm
    return {
        "ratio": ratio,
        "arm_peak_n_m": t_pk,
        "arm_rms_n_m": t_rms,
        "motor_peak_mn_m": tm_pk * 1e3,
        "motor_rms_mn_m": tm_rms * 1e3,
        "motor_speed_rpm": n_rpm,
        "power_mech_w": p_mech,
        "power_copper_w": p_cu,
        "power_total_w": p_mech + p_cu,
    }


def analyze_d30_backlash_and_windup(
    spec: DeviceSpec,
    *,
    f_hi: float,
    step_rad: float,
    arm_rms_n_m: float,
) -> dict[str, Any]:
    """Separate no-load backlash from torsional elastic windup at T_rev (D-30 OPEN).

    Catalog stiffnesses & lost-motion figures are planning [S]/[T] inputs from
    Maxon GPX 22 HP and Harmonic Drive CSF-8 / CSF-5 datasheet classes; they are
    NOT measured on ED-IBS hardware. D-30 remains OPEN.
    """
    ix = spec.indexer_drive
    t_rev = ix.reverse_catch_torque_n_m.num
    target_deg = ix.cock_hold_target_deg.num
    kt = ix.motor_kt_n_m_per_a.num
    m_nom = ix.motor_nom_torque_n_m.num
    n_max = ix.gearhead_3stage_max_in_rpm.num
    omega_arm = step_rad * 2.0 * f_hi

    candidates_raw = [
        {
            "id": "gpx22_hp_150",
            "label": "GPX 22 HP 3-stage 150:1 (direct)",
            "total_ratio": 150.0,
            "downstream_ratio": 1.0,
            "upstream_lash_deg": 1.2,
            "downstream_lost_motion_deg": 0.0,
            "torsional_stiffness_n_m_per_rad": 260.0,
            "torsional_stiffness_tag": "T",
            "torsional_stiffness_note": "[T] planning assumption for a small planetary class; not a vendor datasheet value.",
            "eta": 0.65,
            "note": "Direct baseline; 1.2 deg catalog avg no-load backlash [S]. Stiffness 260 N*m/rad is [T], not a datasheet value.",
        },
        {
            "id": "gpx22_hp_186",
            "label": "GPX 22 HP 3-stage 186:1 (direct)",
            "total_ratio": 186.0,
            "downstream_ratio": 1.0,
            "upstream_lash_deg": 1.2,
            "downstream_lost_motion_deg": 0.0,
            "torsional_stiffness_n_m_per_rad": 260.0,
            "torsional_stiffness_tag": "T",
            "torsional_stiffness_note": "[T] planning assumption for a small planetary class; not a vendor datasheet value.",
            "eta": 0.65,
            "note": "Direct baseline high ratio; same 1.2 deg catalog lash [S]. Stiffness 260 N*m/rad is [T], not a datasheet value.",
        },
        {
            "id": "gpx22_5p3_csf8_30",
            "label": "GPX 22 5.3:1 + Harmonic Drive CSF-8-30 (159:1)",
            "total_ratio": 5.3 * 30.0,
            "downstream_ratio": 30.0,
            "upstream_lash_deg": 0.7,  # [S/T] 1-stage planetary class
            "downstream_lost_motion_deg": 1.0 / 30.0,  # ~2 arcmin = 0.033 deg class
            "torsional_stiffness_n_m_per_rad": 1800.0,
            "torsional_stiffness_tag": "T",
            "torsional_stiffness_note": "[T] planning assumption in the CSF-8 low-torque class (~1800-3400 N*m/rad range cited as context); not a selected vendor datasheet value.",
            "eta": 0.85 * 0.65,
            "note": "Downstream ratio 30 >= 12 attenuates upstream lash by 30x. Stiffness 1800 N*m/rad is [T], not a datasheet pick.",
        },
        {
            "id": "direct_csf5_100",
            "label": "Direct Harmonic Drive CSF-5-100 (100:1)",
            "total_ratio": 100.0,
            "downstream_ratio": 100.0,
            "upstream_lash_deg": 0.0,
            "downstream_lost_motion_deg": 1.0 / 30.0,  # ~2 arcmin = 0.033 deg class
            "torsional_stiffness_n_m_per_rad": 600.0,
            "torsional_stiffness_tag": "T",
            "torsional_stiffness_note": "[T] planning assumption in the CSF-5 lower-stiffness class (~600-840 N*m/rad range cited as context); not a selected vendor datasheet value.",
            "eta": 0.65,
            "note": "Eliminates upstream lash; elastic windup dominates at 1.0 N m. Stiffness 600 N*m/rad is [T], not a datasheet pick.",
        },
        {
            "id": "gpx22_16_ab12",
            "label": "GPX 22 16:1 + 12:1 anti-backlash scissor stage (192:1)",
            "total_ratio": 16.0 * 12.0,
            "downstream_ratio": 12.0,
            "upstream_lash_deg": 1.05,  # [S] GPX 2-stage catalog class
            "downstream_lost_motion_deg": 0.01,  # [T] preloaded scissor residual
            "torsional_stiffness_n_m_per_rad": 1400.0,
            "torsional_stiffness_tag": "T",
            "torsional_stiffness_note": "[T] scissor-stage planning estimate; not a vendor datasheet value.",
            "eta": 0.75 * 0.85,
            "note": "Minimum downstream ratio = 12; upstream 1.05/12 = 0.0875 deg alone. Stiffness 1400 N*m/rad is [T], not a datasheet value.",
        },
    ]

    results = []
    for c in candidates_raw:
        reflected_upstream_lash_deg = c["upstream_lash_deg"] / c["downstream_ratio"]
        no_load_lash_deg = reflected_upstream_lash_deg + c["downstream_lost_motion_deg"]
        elastic_windup_deg = math.degrees(t_rev / c["torsional_stiffness_n_m_per_rad"])
        single_sided_total_deg = no_load_lash_deg + elastic_windup_deg
        full_reversal_swing_deg = 2.0 * single_sided_total_deg
        motor_rpm = omega_arm * c["total_ratio"] * 60.0 / (2.0 * PI)
        motor_rms_n_m = arm_rms_n_m / (c["total_ratio"] * c["eta"])
        results.append({
            **c,
            "reflected_upstream_lash_deg": reflected_upstream_lash_deg,
            "no_load_lash_deg": no_load_lash_deg,
            "elastic_windup_deg": elastic_windup_deg,
            "single_sided_total_deg": single_sided_total_deg,
            "full_reversal_swing_deg": full_reversal_swing_deg,
            "dcx22_speed_rpm": motor_rpm,
            "dcx22_rms_torque_mn_m": motor_rms_n_m * 1e3,
            "motor_ok": motor_rms_n_m <= m_nom and motor_rpm <= n_max,
            "meets_downstream_ratio_12": c["downstream_ratio"] >= 12.0,
            "passes_0p1_deg_single_sided": single_sided_total_deg <= target_deg,
            "passes_0p1_deg_full_reversal": full_reversal_swing_deg <= target_deg,
            "dominant_error": "no_load_lash" if no_load_lash_deg >= elastic_windup_deg else "elastic_windup",
            "tag": "C",
        })

    return {
        "decision_id": "D-30",
        "status": "OPEN",
        "reverse_catch_torque_n_m": t_rev,
        "cock_hold_target_deg": target_deg,
        "candidates": results,
        "torsional_stiffness_assumption": (
            "[T] Candidate torsional stiffnesses 260 / 1800 / 600 / 1400 N*m/rad are planning "
            "assumptions, not vendor datasheet values and not ED-IBS measurements."
        ),
        "reporting": (
            "Each candidate reports both single-sided total (lash + windup) and full-reversal "
            "swing (2x single-sided). A single-sided figure below 0.1 deg is not a D-30 selection."
        ),
        "note": (
            "Separates no-load lash (reflected upstream + downstream lost motion) from "
            "elastic windup (T_rev / K_torsional). Example only: GPX 5.3 + CSF-8-30 is about "
            "0.088 deg single-sided and about 0.177 deg full-reversal under the [T] 1800 N*m/rad "
            "assumption. CSF-5-100 shows elastic windup exceeding lash at 1.0 N m. "
            "D-30 remains OPEN pending Caleb's selection and supplier data. No candidate is selected."
        ),
    }


def _analyze_mover_disturbance(spec: DeviceSpec, i_ring: float, k_nom: float, f0_hz: float) -> dict[str, Any] | None:
    mv = spec.mover
    if mv is None or not mv.enabled:
        return None
    lumps = mv.mass_lumps_g_at_z_mm
    head_mass_g = sum(m for _, m, _ in lumps)
    head_mass_kg = head_mass_g / 1000.0
    cm_from_rear_mm = sum(m * z for _, m, z in lumps) / head_mass_g
    head_len_mm = spec.chassis.length_mm.num
    cm_offset_mm = cm_from_rear_mm - head_len_mm / 2.0

    # Swept clearance radii
    r_od = spec.chassis.round_od_mm.num / 2.0
    z_rear = -cm_from_rear_mm
    z_front = head_len_mm - cm_from_rear_mm
    sweep_r_360 = max(math.hypot(abs(z_rear), r_od), math.hypot(abs(z_front), r_od))
    drop = 0.0
    for th_deg in range(-135, 136):
        th = math.radians(th_deg)
        c, s = math.cos(th), math.sin(th)
        for z_end in (z_rear, z_front):
            for y_end in (-r_od, r_od):
                z_rot = y_end * s + z_end * c
                drop = max(drop, -z_rot)
    margin = mv.clear_margin_mm.num
    tilt_above_bridge_mm = drop + margin

    # Disturbance accel limit from study bias assumption (NOT locked target)
    theta_bias_rad = math.radians(mv.study_osc_bias_deg.num)
    alpha_max_rad_s2 = theta_bias_rad * k_nom / i_ring
    alpha_max_deg_s2 = math.degrees(alpha_max_rad_s2)
    alpha_spectral_deg_s2 = math.degrees(
        (theta_bias_rad / 2.0) * (k_nom / i_ring) / mv.study_q_assumed.num
    )

    m_bal = spec.flexure.ring_mass_kg.num
    r_com_ring_m = 0.0005  # 0.5 mm balance CoM offset assumption
    tau_g_bal = m_bal * G_ACCEL * r_com_ring_m
    theta_g_bal_deg = math.degrees(tau_g_bal / k_nom)

    # Slew times (trapezoidal with t_accel = 0.35 s)
    t_a = 0.35
    v_peak = alpha_max_deg_s2 * t_a
    s_acc = 0.5 * alpha_max_deg_s2 * t_a * t_a
    t_pan = 2.0 * t_a + max(mv.pan_range_deg.num - 2.0 * s_acc, 0.0) / v_peak
    t_tilt = 2.0 * t_a + max(mv.tilt_range_deg.num - 2.0 * s_acc, 0.0) / v_peak

    # Holding torque margins
    r_res = mv.residual_cm_error_mm.num / 1000.0
    tau_grav_res = head_mass_kg * G_ACCEL * r_res
    i_head = head_mass_kg * ((head_len_mm / 1000.0) ** 2) / 12.0
    tau_acc_head = i_head * alpha_max_rad_s2
    tau_axis = mv.tilt_motor_holding_n_m.num * mv.belt_ratio.num * mv.belt_efficiency.num

    # Envelope volume
    half_x = max(mv.base_xy_mm.num / 2.0, sweep_r_360 + margin)
    half_y = max(mv.base_xy_mm.num / 2.0, sweep_r_360 + margin)
    h_above = mv.base_z_mm.num + mv.bridge_h_mm.num + tilt_above_bridge_mm + sweep_r_360 + margin
    h_total = h_above + mv.pan_motor_len_mm.num
    vol_above_L = (2 * half_x) * (2 * half_y) * h_above / 1e6
    vol_total_L = (2 * half_x) * (2 * half_y) * h_total / 1e6

    return {
        "head_mass_kg": head_mass_kg,
        "yoke_and_base_mass_kg": mv.yoke_and_base_mass_kg.num,
        "total_mover_mass_kg": head_mass_kg + mv.yoke_and_base_mass_kg.num,
        "cm_from_rear_mm": cm_from_rear_mm,
        "cm_offset_from_mid_mm": cm_offset_mm,
        "sweep_r_360_mm": sweep_r_360,
        "tilt_drop_270_mm": drop,
        "tilt_above_bridge_mm": tilt_above_bridge_mm,
        "alpha_max_rad_s2": alpha_max_rad_s2,
        "alpha_max_deg_s2": alpha_max_deg_s2,
        "alpha_spectral_at_f0_deg_s2": alpha_spectral_deg_s2,
        "theta_gravity_bias_deg": theta_g_bal_deg,
        "study_osc_bias_deg": mv.study_osc_bias_deg.num,
        "gravity_bias_exceeds_study_budget": theta_g_bal_deg > mv.study_osc_bias_deg.num,
        "v_peak_deg_s": v_peak,
        "pan_540_slew_s": t_pan,
        "tilt_270_slew_s": t_tilt,
        "tau_axis_available_n_m": tau_axis,
        "tau_gravity_residual_n_m": tau_grav_res,
        "tau_accel_head_n_m": tau_acc_head,
        "margin_vs_gravity": tau_axis / tau_grav_res,
        "margin_vs_accel": tau_axis / tau_acc_head,
        "envelope_above_clamp_L": vol_above_L,
        "envelope_including_pan_motor_L": vol_total_L,
        "f0_hz": f0_hz,
        "decision_id": "D-N14",
        "status": "OPEN",
        "tag": "C",
    }


def analyze_escapement_and_drive(spec: DeviceSpec) -> dict[str, Any]:
    """Run RK4 EscapementSolver wrapper, remontoire, indexer, D-30, and mover budgets."""
    fl = spec.flexure
    es = spec.escapement
    rm = spec.remontoire
    ix = spec.indexer_drive

    dt = es.dt_s.num
    q = es.q_factor.num
    amp = fl.amplitude_target_rad.num
    lift = math.radians(es.lift_half_deg.num)
    blank = math.radians(es.blank_half_deg.num)
    unlock = math.radians(es.unlock_amp_deg.num)
    I_ring = fl.ring_inertia_kg_m2.num
    step_rad = PI / es.tooth_count.integer
    eta_esc = es.escapement_efficiency.num

    l0 = fl.l0_m.num
    l_long = fl.l_long_m.num
    l_short_spec = fl.l_short_spec_m.num
    l_stress = stress_floor_length_m(
        fl.material.young_modulus_pa.num,
        fl.thickness_m.num,
        amp,
        fl.material.allowable_stress_pa.num,
    )
    l_hi = max(l_short_spec, l_stress) if l_short_spec < l_stress < l_long else l_short_spec

    k0 = _k_at(spec, l0)
    k_long = _k_at(spec, l_long)
    k_hi = _k_at(spec, l_hi)
    k_short_spec = _k_at(spec, l_short_spec)

    f0 = natural_frequency_hz(k0, I_ring)
    f_long = natural_frequency_hz(k_long, I_ring)
    f_hi = natural_frequency_hz(k_hi, I_ring)
    f_short_spec = natural_frequency_hz(k_short_spec, I_ring)

    # 1. Exact RK4 checks (mirroring sim/tests/statechart.test.ts)
    free_params = SolverParams(
        inertia=I_ring,
        stiffness=k0,
        c0=0.0,
        c_eddy=0.0,
        torque_magnitude=0.0,
        lift_half_angle=lift,
        blank_half_angle=blank,
        unlock_amplitude=unlock,
        tooth_count=es.tooth_count.integer,
        omega_epsilon=es.omega_epsilon.num,
    )
    undriven_0p5 = advance_to_time(create_initial_state(amp, 0.0, blank), free_params, 0.5, dt)
    harmonic_blank_s = _harmonic_blank_duration(amp, blank, f0)

    c0_base = math.sqrt(k0 * I_ring) / q
    decay_params = SolverParams(
        inertia=I_ring,
        stiffness=k0,
        c0=c0_base,
        c_eddy=0.0,
        torque_magnitude=0.0,
        lift_half_angle=lift,
        blank_half_angle=blank,
        unlock_amplitude=unlock,
        tooth_count=es.tooth_count.integer,
        omega_epsilon=es.omega_epsilon.num,
    )
    decayed_15 = advance_to_time(create_initial_state(amp, 0.0, blank), decay_params, 15.0, dt)
    decay_amp_ratio_rk4 = max(
        decayed_15.last_half_peak, decayed_15.prev_half_peak, decayed_15.peak_since_crossing
    ) / abs(amp)
    decay_amp_ratio_analytic = _linear_decay_ratio(f0, q, 15.0)

    driven_params = SolverParams(
        inertia=I_ring,
        stiffness=k0,
        c0=c0_base,
        c_eddy=0.0,
        torque_magnitude=_energy_balance_torque(k0, q, lift, amp),
        lift_half_angle=lift,
        blank_half_angle=blank,
        unlock_amplitude=unlock,
        tooth_count=es.tooth_count.integer,
        omega_epsilon=es.omega_epsilon.num,
    )
    driven_2s = advance_to_time(create_initial_state(amp, 0.0, blank), driven_params, 2.0, dt)
    measured_f_hz = (
        1.0 / (driven_2s.last_half_period + driven_2s.prev_half_period)
        if driven_2s.last_half_period and driven_2s.prev_half_period
        else None
    )

    # 2. Remontoire sizing (D-12)
    e_hi = 0.5 * k_hi * amp * amp
    d_eb_lo = PI * (0.5 * k_long * amp * amp) / q
    d_eb_hi = PI * e_hi / q
    t_esc_lo = d_eb_lo / (step_rad * eta_esc)
    t_esc_hi = d_eb_hi / (step_rad * eta_esc)
    t_rel_lo = (rm.trip_energy_share.num * d_eb_lo) / step_rad
    t_rel_hi = (rm.trip_energy_share.num * d_eb_hi) / step_rad
    m_nom_calc = (t_esc_hi + t_rel_hi) * rm.headroom_factor.num
    m_clutch_calc = m_nom_calc * (rm.bp_clutch_torque_n_m.num / rm.bp_nominal_torque_n_m.num)

    # BP ribbon 0.08 x 1.2 x 180 mm evaluation
    bp_t = rm.bp_ribbon_t_mm.num * 1e-3
    bp_b = rm.bp_ribbon_b_mm.num * 1e-3
    bp_L = rm.bp_ribbon_L_mm.num * 1e-3
    bp_k = rm.nivaflex_E_pa.num * bp_b * (bp_t**3) / (12.0 * bp_L)
    bp_tau_45 = bp_k * math.radians(rm.wind_up_angle_deg.num)
    bp_max_torque_1gpa = rm.nivaflex_allowable_static_pa.num * bp_b * (bp_t**2) / 6.0

    # Working pre-wound ribbon (2 turns + 45 deg band)
    th_tot = rm.prewind_turns.num * 2.0 * PI + math.radians(rm.wind_up_angle_deg.num)
    k_rb = m_nom_calc / th_tot
    bt2_req = 6.0 * m_clutch_calc / rm.nivaflex_allowable_static_pa.num
    w_t = rm.working_ribbon_t_mm.num * 1e-3
    w_b = math.ceil((bt2_req / (w_t**2)) * 1e4) / 1e4
    w_L = rm.nivaflex_E_pa.num * w_b * (w_t**3) / (12.0 * k_rb)

    # 3. Spring-swing indexer budget (D-07 / D-20 / D-22)
    ts = ix.step_time_s.num
    t_set = ix.settle_time_s.num
    jitter = ix.vca_jitter_s.num
    drag_max = ix.carrier_drag_max_n_m.num
    r_lock = ix.lock_radius_m.num
    i_light = ix.indexed_inertia_light_kg_m2.num
    i_base = ix.indexed_inertia_baseline_kg_m2.num

    def _idx_row(inertia: float, label: str) -> dict[str, Any]:
        k_s = _design_indexer_k(inertia, ts, f_hi, drag_max, step_rad)
        r0_lo = _find_r0(inertia, k_s, step_rad * 2.0 * f_long, drag_max, step_rad)
        r0_hi = _find_r0(inertia, k_s, step_rad * 2.0 * f_hi, drag_max, step_rad)
        t_step_lo = _swing(inertia, k_s, step_rad * 2.0 * f_long, r0_lo, drag_max, step_rad)[0]
        t_step_hi = _swing(inertia, k_s, step_rad * 2.0 * f_hi, r0_hi, drag_max, step_rad)[0]
        t_hold_lo = k_s * r0_lo
        t_hold_hi = k_s * r0_hi
        dark_lo_s = t_step_lo + t_set + 2.0 * jitter
        dark_hi_s = t_step_hi + t_set + 2.0 * jitter
        dark_frac_lo = dark_lo_s * 2.0 * f_long
        dark_frac_hi = dark_hi_s * 2.0 * f_hi
        m150_lo = _motor_power(
            inertia, k_s, f_long, 150.0, ix.gearhead_3stage_eta.num, drag_max, step_rad,
            ix.motor_kt_n_m_per_a.num, ix.motor_resistance_ohm.num,
        )
        m150_hi = _motor_power(
            inertia, k_s, f_hi, 150.0, ix.gearhead_3stage_eta.num, drag_max, step_rad,
            ix.motor_kt_n_m_per_a.num, ix.motor_resistance_ohm.num,
        )
        m186_hi = _motor_power(
            inertia, k_s, f_hi, 186.0, ix.gearhead_3stage_eta.num, drag_max, step_rad,
            ix.motor_kt_n_m_per_a.num, ix.motor_resistance_ohm.num,
        )
        return {
            "label": label,
            "inertia_kg_m2": inertia,
            "spring_k_n_m_per_rad": k_s,
            "cock_angle_lo_deg": math.degrees(r0_lo),
            "cock_angle_hi_deg": math.degrees(r0_hi),
            "cocked_torque_peak_n_m": max(t_hold_lo, t_hold_hi),
            "latch_load_peak_n": max(t_hold_lo, t_hold_hi) / r_lock,
            "step_time_lo_ms": t_step_lo * 1e3,
            "step_time_hi_ms": t_step_hi * 1e3,
            "dark_time_lo_ms": dark_lo_s * 1e3,
            "dark_time_hi_ms": dark_hi_s * 1e3,
            "dark_fraction_lo_pct": dark_frac_lo * 100.0,
            "dark_fraction_hi_pct": dark_frac_hi * 100.0,
            "chop_rate_lo_hz": 2.0 * f_long,
            "chop_rate_hi_hz": 2.0 * f_hi,
            "motor_gpx150_lo": m150_lo,
            "motor_gpx150_hi": m150_hi,
            "motor_gpx186_hi": m186_hi,
            "tag": "C",
        }

    idx_light = _idx_row(i_light, "light_carrier")
    idx_base = _idx_row(i_base, "baseline_carrier")

    d30 = analyze_d30_backlash_and_windup(
        spec,
        f_hi=f_hi,
        step_rad=step_rad,
        arm_rms_n_m=idx_light["motor_gpx150_hi"]["arm_rms_n_m"],
    )

    mover = _analyze_mover_disturbance(spec, I_ring, k0, f0)

    return {
        "config_id": spec.config_id,
        "oscillator": {
            "dt_s": dt,
            "i_ring_kg_m2": I_ring,
            "k0_n_m_per_rad": k0,
            "f0_hz": f0,
            "f_long_hz": f_long,
            "f_stress_capped_hi_hz": f_hi,
            "f_short_spec_hz": f_short_spec,
            "measured_driven_f_hz": measured_f_hz,
            "undriven_blank_duration_rk4_s": undriven_0p5.last_blank_duration,
            "undriven_blank_duration_harmonic_s": harmonic_blank_s,
            "source_claim_blank_s": 0.0022,
            "decay_15s_amp_ratio_rk4": decay_amp_ratio_rk4,
            "decay_15s_amp_ratio_analytic": decay_amp_ratio_analytic,
            "decay_15s_theta_deg": math.degrees(decayed_15.theta),
            "valid_beats_in_2s": driven_2s.valid_beats,
            "tag": "C",
        },
        "remontoire": {
            "release_budget_10pct_lo_j": rm.trip_energy_share.num * d_eb_lo,
            "release_budget_10pct_hi_j": rm.trip_energy_share.num * d_eb_hi,
            "loss_per_beat_lo_j": d_eb_lo,
            "loss_per_beat_hi_j": d_eb_hi,
            "working_nominal_max_n_m": m_nom_calc,
            "working_clutch_n_m": m_clutch_calc,
            "bp_nominal_n_m": rm.bp_nominal_torque_n_m.num,
            "bp_over_working_ratio": rm.bp_nominal_torque_n_m.num / m_nom_calc,
            "bp_ribbon_k_n_m_per_rad": bp_k,
            "bp_ribbon_torque_at_45deg_n_m": bp_tau_45,
            "bp_ribbon_shortfall_vs_0p12": rm.bp_nominal_torque_n_m.num / bp_tau_45,
            "bp_ribbon_max_at_1gpa_n_m": bp_max_torque_1gpa,
            "bp_ribbon_share_of_working_clutch": bp_max_torque_1gpa / m_clutch_calc,
            "working_ribbon_t_mm": w_t * 1e3,
            "working_ribbon_b_mm": w_b * 1e3,
            "working_ribbon_L_mm": w_L * 1e3,
            "ripple_pm2deg_pct": (2.0 * DEG / th_tot) * 100.0,
            "tag": "C",
        },
        "indexer": {
            "light": idx_light,
            "baseline": idx_base,
        },
        "d30_backlash_windup": d30,
        "mover_disturbance": mover,
    }
