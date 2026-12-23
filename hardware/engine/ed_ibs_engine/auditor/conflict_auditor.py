"""Automated spec-conflict & decision auditor for ED-IBS.

Cross-checks solved DeviceSpec outputs against:
- docs/user-specification.md (byte-locked, read-only),
- docs/hardware-docs-review.md (all documented conflicts),
- docs/decisions-and-deviations.md & docs/requirements-matrix.md.

Surfaces every conflict and OPEN decision with exact calculated values and
options for Caleb. Never flips or silently resolves any OPEN decision.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

from .ledger import (
    BASELINE_DECISIONS,
    COMPACT_DECISIONS,
    REPO_ROOT,
    verify_decision_sync,
)

USER_SPEC_SHA256 = "995efb5790190767d4a5bb53b461882b275b5e584cd09c55849d23b9ed453f4a"


def _finding(
    fid: str,
    decision_id: str,
    status: str,
    category: str,
    summary: str,
    source_value: str,
    computed_value: str,
    options: list[str],
    severity: str = "CONFLICT",
    tag: str = "C",
) -> dict[str, Any]:
    return {
        "id": fid,
        "decision_id": decision_id,
        "decision_status": status,
        "category": category,
        "severity": severity,
        "summary": summary,
        "source_claim": source_value,
        "computed": computed_value,
        "options_for_caleb": options,
        "tag": tag,
    }


def run_conflict_audit(
    baseline_result: dict[str, Any],
    compact_result: dict[str, Any],
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Produce a deterministic JSON-serializable conflict audit across both configs."""
    spec_path = repo_root / "docs" / "user-specification.md"
    spec_sha = hashlib.sha256(spec_path.read_bytes()).hexdigest() if spec_path.exists() else "MISSING"
    spec_locked_ok = spec_sha == USER_SPEC_SHA256

    sync = verify_decision_sync(repo_root)

    bf = baseline_result["flexure"]
    be = baseline_result["escapement"]
    bo = baseline_result["optics"]
    cf = compact_result["flexure"]
    ce = compact_result["escapement"]
    co = compact_result["optics"]

    osc_b = be["oscillator"]
    rem_b = be["remontoire"]
    idx_b = be["indexer"]["light"]
    d30_b = be["d30_backlash_windup"]
    et_b = bo["etendue"]
    mv_c = ce["mover_disturbance"]

    findings: list[dict[str, Any]] = []

    # --- Conflicts from docs/hardware-docs-review.md & D-01..D-43 ---
    findings.append(_finding(
        "HW-01", "D-01", BASELINE_DECISIONS["D-01"]["status"], "frequency_band",
        "BP/MAN 1-60 Hz vs approved 4-20 Hz target vs spec-law blade-only band",
        "BP p1 / MAN p17: 1-60 Hz (DMX default 128=30 Hz); Spec: 4-20 Hz",
        f"Spec law ring-only: {osc_b['f_long_hz']:.3f} Hz (18 mm) to {osc_b['f_stress_capped_hi_hz']:.3f} Hz (8.78 mm stress floor), "
        f"{osc_b['f_short_spec_hz']:.3f} Hz (8.5 mm). Needs K ratio {bf['k_ratio_needed_for_target_band']:.1f}:1 vs "
        f"{bf['k_ratio_available_from_length_travel']:.2f}:1 available.",
        ["Cap DMX frequency to modeled band (working)", "Add auxiliary stiffness spring for 4-20 Hz (unproven)"],
    ))
    findings.append(_finding(
        "HW-02", "D-06", BASELINE_DECISIONS["D-06"]["status"], "dmx_personality",
        "8-ch DMX personality vs 4-ch app bank vs 13/15-ch proposals; BP Ch1 vs MAN Ch3 freq",
        "BP p1: freq trim on Ch1; MAN p17: freq on Ch3 (8-ch); App: 4 faders",
        "4-ch app, 8-ch MAN, 13-ch Step-1, 15-ch Item-7, 10-ch mover, 18-ch stage-aware maps all disagree.",
        ["Adopt reconciled personality matrix per SKU", "Split fixed vs mover DMX personalities"],
    ))
    findings.append(_finding(
        "HW-03", "D-02", BASELINE_DECISIONS["D-02"]["status"], "clear_bore",
        "ED-07 seat bore 28.2 mm, 6807 ID 35 mm, chassis bore 47.0 mm vs 56 mm target",
        "BP p2-p3: 28.20 / 35 / 47.00 mm; Working target: 56.00 mm",
        f"25x25 mm Dove diagonal = {bo['dove_diagonal_mm']:.2f} mm: clashes BP 28.2 mm seat by "
        f"{et_b['bp_28p2_seat_clearance_mm']:.2f} mm radial; clears 56 mm bore by {bo['radial_clearance_mm']:.2f} mm radial.",
        ["Keep 56 mm bore on SKF 61813-2RZ / Kaydon KA025 (working)", "Create separate small-bore SKU (see D-N1)"],
    ))
    findings.append(_finding(
        "HW-04", "D-04", BASELINE_DECISIONS["D-04"]["status"], "flexure_blade",
        "Blade t=0.18 mm and fixed 12 mm span vs 0.25 mm min and 18-8.5 mm tuning",
        "BP p3-p4 / MAN p4: t=0.18 mm, fixed 12 mm span, 10 mm actuator",
        f"Implied width at t=0.25 mm for K_base=0.1104: b={bf['implied_width_for_k_base_mm']:.3f} mm; "
        f"stress floor at +/-18 deg, 510 MPa: L={bf['stress_floor_length_mm']:.2f} mm (9.22 mm travel fits 10 mm actuator).",
        ["Keep 0.25 mm min and clamp L_min >= 8.78 mm at +/-18 deg (working)"],
    ))
    findings.append(_finding(
        "HW-05", "D-03", BASELINE_DECISIONS["D-03"]["status"], "amplitude_stress",
        "Amplitude limit +/-12 deg in BP vs +/-18 deg spec target",
        "BP p3: +/-12 deg; Spec: +/-18 deg",
        f"At +/-18 deg, t=0.25 mm: sigma(18 mm)={bf['analytical_cases'][0]['stress_at_amp_mpa']:.1f} MPa, "
        f"sigma(8.5 mm)={bf['analytical_cases'][-1]['stress_at_amp_mpa']:.1f} MPa (>510 MPa cap).",
        ["Clamp L_min=8.78 mm at +/-18 deg", "Cap amplitude when L < 8.78 mm"],
    ))
    findings.append(_finding(
        "HW-06", "D-07", BASELINE_DECISIONS["D-07"]["status"], "mechanism_ambiguity",
        "ED-07 both rotates continuously in 6807 bearings (1-60 Hz) and oscillates in ED-04 (+/-12 deg)",
        "BP p1 / MAN p6: continuous rotation AND flexure oscillation",
        f"Working split: light carrier spring-swing indexer (15 ms step, k={idx_b['spring_k_n_m_per_rad']:.2f} N*m/rad, "
        f"peak {idx_b['cocked_torque_peak_n_m']:.2f} N*m, latch {idx_b['latch_load_peak_n']:.1f} N, "
        f"dark {idx_b['dark_fraction_lo_pct']:.1f}-{idx_b['dark_fraction_hi_pct']:.1f}%).",
        ["Keep release-only escapement + spring-swing indexer (working)", "Revise PDFs to remove wording contradiction"],
    ))
    findings.append(_finding(
        "HW-07", "D-10", BASELINE_DECISIONS["D-10"]["status"], "ed05_geometry",
        "ED-05 '15 beats/rev' vs 2 beats/tooth (30/rev), OD 14.8 vs m0.45 PD 6.75, root dia vs radius, spokes cut root",
        "BP p3: Z=15, m=0.45, OD 14.80, root dia 5.40, spokes PCD 6.80 dia 2.20; BP p4: root_r=5.40",
        "Expected gear OD for m=0.45, Z=15 is 7.65 mm (not 14.80 mm). Spoke inner radius 3.4-1.1=2.30 mm cuts through root dia 5.40 mm (r=2.70 mm).",
        ["Regenerate ED-05 from consistent club-tooth standard", "Clip crest to 14.80 mm OD per D-42 (interim)"],
    ))
    findings.append(_finding(
        "HW-08", "D-08", BASELINE_DECISIONS["D-08"]["status"], "ed04_internal",
        "ED-04 internal inconsistencies: 68/52 vs 85/30, 12 mm span in 5 mm annulus, blade crosses bore, 5 vs 6 mm sep",
        "BP p3: 68/52 mm, 5 mm sep; MAN p4: 85/30 mm; BP p4 OpenSCAD: 63 mm blade through center, z=2 & z=8",
        "63 mm centered blade blocks the optical bore; z=8-2=6 mm != 5 mm spec; '90 deg in XY, 45 deg to optical axis' contradicts itself.",
        ["Use working 56 mm bore tangential crossed-flexure envelope in CAD", "Update PDF drawings in a future revision"],
    ))
    findings.append(_finding(
        "HW-09", "D-09", BASELINE_DECISIONS["D-09"]["status"], "hard_stop_gap",
        "Hard-stop radial gap disagrees: 0.05 mm vs 0.08 mm",
        "Conversation: 0.05 mm; BP p3 / MAN p4, p11: 0.08 mm",
        "CAD parameterizes hard_stop_gap_m (working 0.08 mm).",
        ["Confirm 0.08 mm with wire-EDM tolerance stack"],
    ))
    findings.append(_finding(
        "HW-10", "D-11", BASELINE_DECISIONS["D-11"]["status"], "ed03_packaging",
        "ED-03 130x130 plate cannot sit inside 102 mm ID round tube; arbors at r=36-39 mm collide with 85 mm bearing housing",
        "BP p3 / MAN p3: 130x130 mm plate; BP p3 arbors r=36-39 mm; 61813 OD=85 mm (r=42.5 mm)",
        "Plate corner radius = 91.9 mm > 51 mm tube ID radius. Arbor radius 36-39 mm < 42.5 mm bearing outer radius.",
        ["Relocate train outward of 85 mm bearing housing (working)", "Resolve D-39 square vs round chassis first"],
    ))
    findings.append(_finding(
        "HW-11", "D-12", BASELINE_DECISIONS["D-12"]["status"], "remontoire",
        "BP 0.12 N*m nominal torque and 0.08x1.2x180 mm ribbon vs working 2.8e-3 / 4.2e-3 N*m sizing",
        "BP p2 HR-03: 0.08x1.2x180 mm ribbon; MAN p17: 0.12 N*m nominal / 0.18 N*m clutch",
        f"Working need = {rem_b['working_nominal_max_n_m']:.3e} N*m nom / {rem_b['working_clutch_n_m']:.3e} N*m clutch "
        f"(BP is {rem_b['bp_over_working_ratio']:.1f}x high). BP ribbon at 45 deg = {rem_b['bp_ribbon_torque_at_45deg_n_m']:.3e} N*m "
        f"({rem_b['bp_ribbon_shortfall_vs_0p12']:.0f}x short of 0.12 N*m, E=220 GPa); max at 1 GPa = {rem_b['bp_ribbon_max_at_1gpa_n_m']:.3e} N*m "
        f"({rem_b['bp_ribbon_share_of_working_clutch']*100:.1f}% of working clutch).",
        ["Adopt Nivaflex 0.08x4.0x~177 mm pre-wound ribbon (working)", "Re-specify HR-03 and ED-09 clutch torque"],
    ))
    findings.append(_finding(
        "HW-12", "D-15", BASELINE_DECISIONS["D-15"]["status"], "optics_etendue",
        "Unreachable <0.25 mrad divergence claim from 150 W COB; 75 mm beam vs 25 mm Dove aperture",
        "MAN p13-p14: <0.25 mrad, 75 mm beam; OPT-01: 22 mm LES COB; OPT-03: 25x25 mm prism",
        f"COB min full div at f60={et_b['min_full_div_at_collimator_deg']:.1f} deg, at f150={et_b['min_full_div_at_output_deg']:.1f} deg "
        f"({et_b['claim_unreachable_factor']:.0f}x above 0.25 mrad half-angle claim). "
        f"75 mm beam vs 25 mm prism vignetting loss = {et_b['vignetted_loss_pct']:.1f}%.",
        ["Keep D-15 >=2.4 deg working target for COB", "Use compact RGB laser variant for pencil beams"],
    ))
    findings.append(_finding(
        "HW-13", "D-16", BASELINE_DECISIONS["D-16"]["status"], "misc_pdf_internal",
        "Internal PDF fastener, preload, lens, motor, DMX quantization, PID oversampling, and safety-class conflicts",
        "docs/hardware-docs-review.md: 4 vs 2 dowels; M3 1.1 vs 1.80 N*m; M8 vs M12 both 22 N*m; "
        "3 Belleville 30x15.2x0.4+Kapton vs 4 15x8.2x0.6+Viton; OPT-02 50mm f60 vs 75mm M78; DCX 22 S vs EC-Max; "
        "Class 3R on LED vs IEC 62471; proof load 5x tare vs 5x SWL; 8-bit 0.24 Hz vs +/-0.01%; 100 kHz PID vs ~10 kHz AS5048A",
        "8-bit step across 1-60 Hz = 0.236 Hz (79x coarser than 0.01% at 30 Hz). "
        "100 kHz PID on ~10 kHz AS5048A = 10x oversampled (unverified datasheet rate).",
        ["Track firmware/DMX fixes in firmware/ specs", "Exclude certifications from repo claims (OUT_OF_SCOPE)"],
        severity="CONFLICT_OUT_OF_SCOPE",
    ))

    # --- Issue #16 conflicts D-39..D-43 ---
    findings.append(_finding(
        "PDF16-1", "D-39", BASELINE_DECISIONS["D-39"]["status"], "chassis_envelope",
        "Square 150x150 mm chassis profile vs round OD 120 x 10 mm tube (OPEN)",
        "BP p1: 150.00x150.00 mm square; MAN p1: OD 120.00 mm wall 10.00 mm round",
        "Both chassis variants are generated parametrically in hardware/cad/; neither is locked.",
        ["Select round extruded tube OD 120x10", "Select square 150x150 extrusion"],
        severity="OPEN_DECISION",
    ))
    findings.append(_finding(
        "PDF16-2", "D-40", BASELINE_DECISIONS["D-40"]["status"], "ed03_pockets",
        "ED-03 arbor pockets 7.00 mm H7 vs MAN 10.00 mm; pocket count 4 vs 7 vs BOM 10 unresolved",
        "BP p3-p4: 4x Dia 7.00 mm H7; MAN p3: 7x 10.00 mm; BOM HR-02: qty 10 of 3x7x3 mm",
        "Diameter resolved to 7.00 mm H7 (WORKING). Count parameterized cleanly as 4 | 7 | 10 in CAD.",
        ["Reconcile final gear-train arbor count and spare bearing quantity"],
    ))
    findings.append(_finding(
        "PDF16-3", "D-41", BASELINE_DECISIONS["D-41"]["status"], "ed10_yoke",
        "ED-10 BOM missing 20.00 mm top mounting block line alongside 6.00 mm side plates",
        "BP p2: 6 mm plate only; MAN p7-p8: 6.00 mm sides + 20.00 mm top block",
        "Derived CAD and BOM include ED-10A/B (6 mm) and ED-10C (20 mm). Nearest inch stock: 0.25 in / 0.75 in.",
        ["Confirm metric machined vs inch plate stock at quote time"],
    ))
    findings.append(_finding(
        "PDF16-4", "D-42", BASELINE_DECISIONS["D-42"]["status"], "ed05_crest",
        "ED-05 OpenSCAD crest vertex sits outside Dia 14.80 mm OD",
        "BP p4 OpenSCAD: [outer_r+0.15, 1.35] => r~7.67 mm vs BP p3 OD 14.80 mm (r=7.40 mm)",
        f"Radial overshoot = {math.hypot(7.40 + 0.15, 1.35) - 7.40:.3f} mm; clipped to 7.40 mm in derived CAD.",
        ["Keep crest clipped to OD in derived CAD (working)"],
    ))
    findings.append(_finding(
        "PDF16-5", "D-43", BASELINE_DECISIONS["D-43"]["status"], "side_hatches",
        "Side access hatches missing from BP p2 BOM (material, thickness, qty OPEN)",
        "MAN p1 Op 30 ('2x side access hatches'), p16, p19; BP p2: absent",
        "BOM includes ED-11 placeholder with material/thickness/qty explicitly marked OPEN_UNSPECIFIED.",
        ["Specify ED-11 hatch material, thickness, fasteners, and gasket"],
    ))

    # --- Open decisions D-30, D-31, D-33..D-37, D-21, D-26 ---
    c_csf8 = next(c for c in d30_b["candidates"] if c["id"] == "gpx22_5p3_csf8_30")
    c_csf5 = next(c for c in d30_b["candidates"] if c["id"] == "direct_csf5_100")
    c_gpx = next(c for c in d30_b["candidates"] if c["id"] == "gpx22_hp_150")
    findings.append(_finding(
        "OPEN-D30", "D-30", "OPEN", "gearhead_backlash",
        "Gearhead backlash and elastic windup vs 0.1 deg cock-hold under reversing 1.0 N*m catch torque",
        "GPX 22 HP catalog avg no-load backlash: 1.2 deg; target cock-hold: 0.1 deg",
        f"Direct GPX 150:1 = {c_gpx['no_load_lash_deg']:.3f} deg lash + {c_gpx['elastic_windup_deg']:.3f} deg windup "
        f"(single-sided {c_gpx['single_sided_total_deg']:.3f} deg, full-reversal {c_gpx['full_reversal_swing_deg']:.3f} deg). "
        f"GPX 5.3 + CSF-8-30 = {c_csf8['no_load_lash_deg']:.3f} deg lash + {c_csf8['elastic_windup_deg']:.3f} deg windup "
        f"(single-sided {c_csf8['single_sided_total_deg']:.3f} deg, full-reversal {c_csf8['full_reversal_swing_deg']:.3f} deg). "
        f"Direct CSF-5-100 = {c_csf5['no_load_lash_deg']:.3f} deg lash + {c_csf5['elastic_windup_deg']:.3f} deg windup "
        f"(single-sided {c_csf5['single_sided_total_deg']:.3f} deg, full-reversal {c_csf5['full_reversal_swing_deg']:.3f} deg; windup dominates). "
        "Torsional stiffnesses 260/1800/600/1400 N*m/rad are [T] assumptions, not vendor datasheet values. "
        "D-30 remains OPEN; no candidate is selected.",
        ["GPX 22 5.3:1 + Harmonic Drive CSF-8-30", "Direct Harmonic Drive CSF-8/CSF-11 (higher stiffness)", "Preloaded anti-backlash stage >=12:1"],
        severity="OPEN_DECISION",
    ))

    opt_len = bo["optimal_dove_length_587nm_mm"]
    findings.append(_finding(
        "OPEN-D31", "D-31", "OPEN", "prism_length",
        "Dove prism length source conflict: 106.1 mm vs 103.18 mm vs 105.68 mm",
        "BP p2 #45-942: 106.1 mm; Edmund #45-403: 103.18 mm; Edmund #49-429: 105.68 mm",
        f"Ideal centered axial bounce at 587.6 nm N-BK7 = {opt_len:.2f} mm (matches #49-429 coated 105.68 mm closely).",
        ["Select Edmund #49-429 (105.68 mm AR coated)", "Select Edmund #45-403 (103.18 mm uncoated)", "Confirm #45-942 drawing"],
        severity="OPEN_DECISION",
    ))
    findings.append(_finding(
        "OPEN-D33", "D-33", "OPEN", "blank_duration",
        "Blanking duration mismatch: solver 4.652 ms vs spec claim 2.2 ms",
        "user-specification.md: 2.2 ms (2.1 ms display); D-21: 15 ms step",
        f"RK4 undriven blank @18 deg, 8.00 Hz = {osc_b['undriven_blank_duration_rk4_s']*1e3:.3f} ms "
        f"(harmonic {osc_b['undriven_blank_duration_harmonic_s']*1e3:.3f} ms).",
        ["Keep 2.2 ms labeled as source claim", "Align spec wording with active indexer dark time"],
        severity="OPEN_DECISION",
    ))
    findings.append(_finding(
        "OPEN-D34", "D-34", "OPEN", "hold_q_decay",
        "Q=350 decay retains ~34% amplitude after 15 s unwind",
        "Spec: 15 s unwind stops motion",
        f"RK4 15 s amplitude ratio = {osc_b['decay_15s_amp_ratio_rk4']:.6f} "
        f"(analytic {osc_b['decay_15s_amp_ratio_analytic']:.6f}).",
        ["Keep D-23 powered DMX spiral effect with active eddy braking", "Leave open for sim comparison"],
        severity="OPEN_DECISION",
    ))
    findings.append(_finding(
        "OPEN-D35", "D-35", "OPEN", "optical_bias",
        "15 deg facet tilt parks rest spot at D*tan(15 deg), not dead-center pinspot",
        "Spec: dead-center pinspot",
        "Rest spot at 50 m = 13.4 m radius.",
        ["Add park shutter/optic", "Revise pinspot wording"],
        severity="OPEN_DECISION",
    ))
    findings.append(_finding(
        "OPEN-D36", "D-36", "OPEN", "impulse_timing",
        "Zero-velocity impulse conjunction vs directional-lift-zone-drive",
        "Spec §2.A.3: impulse at zero velocity inside +/-3.5 deg",
        "EscapementSolver keeps directional-lift-zone-drive (TLC locates ImpulseOnlyAtZeroInsideLift).",
        ["Keep labeled prototype assumption", "Build dedicated contact/pallet dynamic model"],
        severity="OPEN_DECISION",
    ))
    fea_b_l0 = next((c for c in bf["calculix_fea_cases"] if c.get("available") and c["label"].endswith("_L0")), None)
    fea_msg = (
        f"Idealized 4-blade CalculiX worst radial sag = {fea_b_l0['worst_radial_sag_mm']:.4f} mm "
        f"(excludes bearing play, housing compliance, clamp flexibility -- does NOT close D-37)."
        if fea_b_l0
        else "CalculiX FEA not run in this invocation."
    )
    findings.append(_finding(
        "OPEN-D37", "D-37", "OPEN", "gravity_shift",
        "All-orientation 0.25 mm gravity-shift target remains unpassed",
        "Target: <= 0.25 mm radial shift in any mounting orientation",
        fea_msg,
        ["Complete full bearing + housing + nonlinear FEA and physical test rig"],
        severity="OPEN_DECISION",
    ))
    findings.append(_finding(
        "OPEN-D21", "D-21", "OPEN", "step_time_options",
        "15 ms step, dual optical path, and continuous rotation + strobe remain open (Revisit)",
        "12:10 CT answer reopened all three options",
        f"15 ms light-carrier electric release dark time = {idx_b['dark_fraction_lo_pct']:.1f}-{idx_b['dark_fraction_hi_pct']:.1f}%.",
        ["Confirm 15 ms Timing B", "Evaluate dual path / strobe trade"],
        severity="OPEN_DECISION",
    ))
    findings.append(_finding(
        "OPEN-D26", "D-26", "OPEN", "smear_tolerance",
        "Smear tolerance before blanking requires look test (0.25 spot is placeholder)",
        "12:10 CT answer: decide with a look test",
        "No automated pass/fail claimed.",
        ["Run physical/visual look test"],
        severity="OPEN_DECISION",
    ))

    # --- Compact Laser variant D-N1..D-N18 (ALL OPEN) ---
    compact_prism_gap = co["etendue"]["prism_corner_vs_round_bore_mm"]
    cf_by_lbl = {c["label"]: c for c in cf["analytical_cases"]}
    ca_by_lbl = {c["label"]: c for c in cf["alt_material_cases"]}
    dn_computed = {
        "D-N1": f"Compact 6 mm bore, OD 38.1x110 mm = {co['volume_this_L']:.4f} L ({co['volume_ratio_baseline_over_this']:.1f}x smaller than 3.17 L). "
                f"5 mm Dove diagonal {co['dove_diagonal_mm']:.2f} mm vs 6.2 mm round ID ({compact_prism_gap:.2f} mm corner gap -> requires square pocket!).",
        "D-N2": f"Compact f0={ce['oscillator']['f0_hz']:.2f} Hz, curb band {ce['oscillator']['f_long_hz']:.2f}-{ce['oscillator']['f_short_spec_hz']:.2f} Hz (does not reach 4 Hz).",
        "D-N3": "D-37 0.25 mm target carried as OPEN gate on compact SKU.",
        "D-N4": (
            f"0.127 mm leaf at L0=12 mm: Grade 5={cf_by_lbl['L0']['stress_at_amp_mpa']:.1f} MPa, "
            f"Grade 2={ca_by_lbl['L0_alt']['stress_at_amp_mpa']:.1f} MPa; "
            f"at L=8 mm: Grade 2={ca_by_lbl['L_short_spec_alt']['stress_at_amp_mpa']:.1f} MPa vs 275 MPa yield!"
        ),
        "D-N5": "Scaled carrier inertia 8e-7 kg*m^2 drops indexer torque sharply; architecture still OPEN.",
        "D-N6": "Timing B without blanking is harsher with sharp laser pencils.",
        "D-N7": "CPS diodes ~0.02 deg pencil class vs D-15 >=2.4 deg target.",
        "D-N8": "RGB 3-diode source (635/520/450 nm) requires per-color DMX + interlocks.",
        "D-N9": "3x 4.5 mW (13.5 mW combined) Class 3R stand-in; touring Class 3B/4 needs FDA/CDRH variance.",
        "D-N10": f"Round OD 38.10 x 110 mm tube ({co['volume_this_L']:.4f} L) vs baseline D-39 square/round OPEN.",
        "D-N11": "Carousel/winding ring excluded from compact volume budget.",
        "D-N12": "Off-center 15 deg facet tilt parks a sharp pencil beam off center.",
        "D-N13": "Escapement, pallet fork, flexure cage, and Dove carrier remain custom.",
        "D-N14": (
            f"alpha_max={mv_c['alpha_max_deg_s2']:.0f} deg/s^2 (0.5 deg study bias); "
            f"gravity COM bias={mv_c['theta_gravity_bias_deg']:.2f} deg EXCEEDS study bias! "
            f"Mover above clamp={mv_c['envelope_above_clamp_L']:.2f} L (vs 3.17 L fixed)."
        ) if mv_c else "Mover disabled.",
        "D-N15": "PAN-TILT adds pan/tilt/fine/speed/blackout channels (10-ch proposal).",
        "D-N16": "Stage-space keep-outs + pose trust concept only; FDA variance for moving-aim unverified.",
        "D-N17": "Omron EE-SX672A (+/-0.05 deg assumption) + ST LSM6DSO (+/-1 deg static accel class) unmeasured.",
        "D-N18": "18-ch stage-aware map with aim mode + target XYZ + zone enable (bypass forbidden in show mode).",
    }
    for did, meta in COMPACT_DECISIONS.items():
        findings.append(_finding(
            f"COMPACT-{did}", did, "OPEN", "compact_laser_variant",
            meta["topic"],
            "issue #21 / explore/laser-compact DECISIONS-NEEDED.md (compact IDs are not yet on main; tracked here only)",
            dn_computed[did],
            ["See docs/explore/laser-compact/DECISIONS-NEEDED.md for Caleb options (no silent pick)"],
            severity="OPEN_DECISION",
        ))

    return {
        "schema_version": "1.0.0",
        "user_specification_sha256": spec_sha,
        "user_specification_lock_ok": spec_locked_ok,
        "decision_index_sync": sync,
        "summary": {
            "total_findings": len(findings),
            "baseline_decisions_tracked": len(BASELINE_DECISIONS),
            "compact_decisions_tracked": len(COMPACT_DECISIONS),
            "open_baseline_decisions": sorted(k for k, v in BASELINE_DECISIONS.items() if v["status"] == "OPEN"),
            "open_compact_decisions": sorted(COMPACT_DECISIONS.keys()),
            "conflicts_count": sum(1 for f in findings if f["severity"].startswith("CONFLICT")),
            "open_decisions_count": sum(1 for f in findings if f["severity"] == "OPEN_DECISION"),
            "baseline_decisions_scope": (
                "D-01..D-43 are cross-checked against the Decision index in "
                "docs/gemini-revision-deviations.md, docs/requirements-matrix.md, "
                "and docs/decisions-and-deviations.md on this branch (those IDs exist on main)."
            ),
            "compact_decisions_scope": (
                "D-N1..D-N18 track issue #21 / explore/laser-compact. They are not yet on main "
                "and are not part of the main Decision index. All 18 remain OPEN."
            ),
        },
        "findings": findings,
        "not_claimed": [
            "No OPEN decision was flipped or silently resolved.",
            "No experimental validation, hardware measurement, or safety certification.",
        ],
    }


def render_conflict_audit_markdown(audit: dict[str, Any]) -> str:
    lines = [
        "# ED-IBS Automated Spec-Conflict & Decision Audit",
        "",
        "Generated deterministically by `hardware/engine/ed_ibs_engine/auditor/conflict_auditor.py`. "
        "All numbers are `[C]` calculated predictions, `[T]` targets/assumptions, or `[S]` cited sources. "
        "Nothing here is hardware-validated or certified. No OPEN decision was modified.",
        "",
        "## Integrity Checks",
        "",
        f"- `docs/user-specification.md` SHA-256 lock: `{'PASS' if audit['user_specification_lock_ok'] else 'FAIL'}` (`{audit['user_specification_sha256']}`)",
        f"- Decision index sync across 3 docs: `{'PASS' if audit['decision_index_sync']['in_sync'] else 'FAIL'}` "
        f"({audit['decision_index_sync']['baseline_count']} baseline + {audit['decision_index_sync']['compact_count']} compact decisions tracked)",
        f"- Total findings emitted: {audit['summary']['total_findings']} [C] "
        f"({audit['summary']['conflicts_count']} conflicts, {audit['summary']['open_decisions_count']} OPEN decision records)",
        f"- Baseline ledger scope: {audit['summary']['baseline_decisions_scope']}",
        f"- Compact ledger scope: {audit['summary']['compact_decisions_scope']}",
        "",
        "## Findings Ledger",
        "",
        "| Finding | Decision | Status | Category | Summary | Computed [C] |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for f in audit["findings"]:
        comp = f["computed"].replace("|", "/")
        summ = f["summary"].replace("|", "/")
        lines.append(
            f"| {f['id']} | {f['decision_id']} | {f['decision_status']} | {f['category']} | {summ} | {comp} |"
        )
    lines.extend([
        "",
        "## Boundary",
        "",
        "No experimental validation. No 0.25 mm gravity-shift pass. No 510 MPa endurance certificate. "
        "No dead-center pinspot. No machine-ready CAD. No laser safety classification or FDA/CDRH variance.",
        "",
    ])
    return "\n".join(lines)
