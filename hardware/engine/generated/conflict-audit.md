# ED-IBS Automated Spec-Conflict & Decision Audit

Generated deterministically by `hardware/engine/ed_ibs_engine/auditor/conflict_auditor.py`. All numbers are `[C]` calculated predictions, `[T]` targets/assumptions, or `[S]` cited sources. Nothing here is hardware-validated or certified. No OPEN decision was modified.

## Integrity Checks

- `docs/user-specification.md` SHA-256 lock: `PASS` (`995efb5790190767d4a5bb53b461882b275b5e584cd09c55849d23b9ed453f4a`)
- Decision index sync across 3 docs: `PASS` (43 baseline + 18 compact decisions tracked)
- Total findings emitted: 45 [C] (17 conflicts, 28 OPEN decision records)
- Baseline ledger scope: D-01..D-43 are cross-checked against the Decision index in docs/gemini-revision-deviations.md, docs/requirements-matrix.md, and docs/decisions-and-deviations.md on this branch (those IDs exist on main).
- Compact ledger scope: D-N1..D-N18 track issue #21 / explore/laser-compact. They are not yet on main and are not part of the main Decision index. All 18 remain OPEN.

## Findings Ledger

| Finding | Decision | Status | Category | Summary | Computed [C] |
| --- | --- | --- | --- | --- | --- |
| HW-01 | D-01 | WORKING | frequency_band | BP/MAN 1-60 Hz vs approved 4-20 Hz target vs spec-law blade-only band | Spec law ring-only: 8.001 Hz (18 mm) to 11.458 Hz (8.78 mm stress floor), 11.644 Hz (8.5 mm). Needs K ratio 25.0:1 vs 2.12:1 available. |
| HW-02 | D-06 | WORKING | dmx_personality | 8-ch DMX personality vs 4-ch app bank vs 13/15-ch proposals; BP Ch1 vs MAN Ch3 freq | 4-ch app, 8-ch MAN, 13-ch Step-1, 15-ch Item-7, 10-ch mover, 18-ch stage-aware maps all disagree. |
| HW-03 | D-02 | WORKING | clear_bore | ED-07 seat bore 28.2 mm, 6807 ID 35 mm, chassis bore 47.0 mm vs 56 mm target | 25x25 mm Dove diagonal = 35.36 mm: clashes BP 28.2 mm seat by -3.58 mm radial; clears 56 mm bore by 10.32 mm radial. |
| HW-04 | D-04 | WORKING | flexure_blade | Blade t=0.18 mm and fixed 12 mm span vs 0.25 mm min and 18-8.5 mm tuning | Implied width at t=0.25 mm for K_base=0.1104: b=3.347 mm; stress floor at +/-18 deg, 510 MPa: L=8.78 mm (9.22 mm travel fits 10 mm actuator). |
| HW-05 | D-03 | WORKING | amplitude_stress | Amplitude limit +/-12 deg in BP vs +/-18 deg spec target | At +/-18 deg, t=0.25 mm: sigma(18 mm)=248.7 MPa, sigma(8.5 mm)=526.7 MPa (>510 MPa cap). |
| HW-06 | D-07 | WORKING | mechanism_ambiguity | ED-07 both rotates continuously in 6807 bearings (1-60 Hz) and oscillates in ED-04 (+/-12 deg) | Working split: light carrier spring-swing indexer (15 ms step, k=12.47 N*m/rad, peak 1.03 N*m, latch 25.8 N, dark 26.1-39.4%). |
| HW-07 | D-10 | WORKING | ed05_geometry | ED-05 '15 beats/rev' vs 2 beats/tooth (30/rev), OD 14.8 vs m0.45 PD 6.75, root dia vs radius, spokes cut root | Expected gear OD for m=0.45, Z=15 is 7.65 mm (not 14.80 mm). Spoke inner radius 3.4-1.1=2.30 mm cuts through root dia 5.40 mm (r=2.70 mm). |
| HW-08 | D-08 | WORKING | ed04_internal | ED-04 internal inconsistencies: 68/52 vs 85/30, 12 mm span in 5 mm annulus, blade crosses bore, 5 vs 6 mm sep | 63 mm centered blade blocks the optical bore; z=8-2=6 mm != 5 mm spec; '90 deg in XY, 45 deg to optical axis' contradicts itself. |
| HW-09 | D-09 | WORKING | hard_stop_gap | Hard-stop radial gap disagrees: 0.05 mm vs 0.08 mm | CAD parameterizes hard_stop_gap_m (working 0.08 mm). |
| HW-10 | D-11 | WORKING | ed03_packaging | ED-03 130x130 plate cannot sit inside 102 mm ID round tube; arbors at r=36-39 mm collide with 85 mm bearing housing | Plate corner radius = 91.9 mm > 51 mm tube ID radius. Arbor radius 36-39 mm < 42.5 mm bearing outer radius. |
| HW-11 | D-12 | WORKING | remontoire | BP 0.12 N*m nominal torque and 0.08x1.2x180 mm ribbon vs working 2.8e-3 / 4.2e-3 N*m sizing | Working need = 2.832e-03 N*m nom / 4.248e-03 N*m clutch (BP is 42.4x high). BP ribbon at 45 deg = 4.915e-05 N*m (2442x short of 0.12 N*m, E=220 GPa); max at 1 GPa = 1.280e-03 N*m (30.1% of working clutch). |
| HW-12 | D-15 | WORKING | optics_etendue | Unreachable <0.25 mrad divergence claim from 150 W COB; 75 mm beam vs 25 mm Dove aperture | COB min full div at f60=20.8 deg, at f150=8.4 deg (293x above 0.25 mrad half-angle claim). 75 mm beam vs 25 mm prism vignetting loss = 88.9%. |
| HW-13 | D-16 | OUT_OF_SCOPE | misc_pdf_internal | Internal PDF fastener, preload, lens, motor, DMX quantization, PID oversampling, and safety-class conflicts | 8-bit step across 1-60 Hz = 0.236 Hz (79x coarser than 0.01% at 30 Hz). 100 kHz PID on ~10 kHz AS5048A = 10x oversampled (unverified datasheet rate). |
| PDF16-1 | D-39 | OPEN | chassis_envelope | Square 150x150 mm chassis profile vs round OD 120 x 10 mm tube (OPEN) | Both chassis variants are generated parametrically in hardware/cad/; neither is locked. |
| PDF16-2 | D-40 | WORKING | ed03_pockets | ED-03 arbor pockets 7.00 mm H7 vs MAN 10.00 mm; pocket count 4 vs 7 vs BOM 10 unresolved | Diameter resolved to 7.00 mm H7 (WORKING). Count parameterized cleanly as 4 / 7 / 10 in CAD. |
| PDF16-3 | D-41 | WORKING | ed10_yoke | ED-10 BOM missing 20.00 mm top mounting block line alongside 6.00 mm side plates | Derived CAD and BOM include ED-10A/B (6 mm) and ED-10C (20 mm). Nearest inch stock: 0.25 in / 0.75 in. |
| PDF16-4 | D-42 | WORKING | ed05_crest | ED-05 OpenSCAD crest vertex sits outside Dia 14.80 mm OD | Radial overshoot = 0.270 mm; clipped to 7.40 mm in derived CAD. |
| PDF16-5 | D-43 | WORKING | side_hatches | Side access hatches missing from BP p2 BOM (material, thickness, qty OPEN) | BOM includes ED-11 placeholder with material/thickness/qty explicitly marked OPEN_UNSPECIFIED. |
| OPEN-D30 | D-30 | OPEN | gearhead_backlash | Gearhead backlash and elastic windup vs 0.1 deg cock-hold under reversing 1.0 N*m catch torque | Direct GPX 150:1 = 1.200 deg lash + 0.220 deg windup (single-sided 1.420 deg, full-reversal 2.841 deg). GPX 5.3 + CSF-8-30 = 0.057 deg lash + 0.032 deg windup (single-sided 0.088 deg, full-reversal 0.177 deg). Direct CSF-5-100 = 0.033 deg lash + 0.095 deg windup (single-sided 0.129 deg, full-reversal 0.258 deg; windup dominates). Torsional stiffnesses 260/1800/600/1400 N*m/rad are [T] assumptions, not vendor datasheet values. D-30 remains OPEN; no candidate is selected. |
| OPEN-D31 | D-31 | OPEN | prism_length | Dove prism length source conflict: 106.1 mm vs 103.18 mm vs 105.68 mm | Ideal centered axial bounce at 587.6 nm N-BK7 = 105.70 mm (matches #49-429 coated 105.68 mm closely). |
| OPEN-D33 | D-33 | OPEN | blank_duration | Blanking duration mismatch: solver 4.652 ms vs spec claim 2.2 ms | RK4 undriven blank @18 deg, 8.00 Hz = 4.652 ms (harmonic 4.652 ms). |
| OPEN-D34 | D-34 | OPEN | hold_q_decay | Q=350 decay retains ~34% amplitude after 15 s unwind | RK4 15 s amplitude ratio = 0.343646 (analytic 0.340514). |
| OPEN-D35 | D-35 | OPEN | optical_bias | 15 deg facet tilt parks rest spot at D*tan(15 deg), not dead-center pinspot | Rest spot at 50 m = 13.4 m radius. |
| OPEN-D36 | D-36 | OPEN | impulse_timing | Zero-velocity impulse conjunction vs directional-lift-zone-drive | EscapementSolver keeps directional-lift-zone-drive (TLC locates ImpulseOnlyAtZeroInsideLift). |
| OPEN-D37 | D-37 | OPEN | gravity_shift | All-orientation 0.25 mm gravity-shift target remains unpassed | Idealized 4-blade CalculiX worst radial sag = 0.0000 mm (excludes bearing play, housing compliance, clamp flexibility -- does NOT close D-37). |
| OPEN-D21 | D-21 | OPEN | step_time_options | 15 ms step, dual optical path, and continuous rotation + strobe remain open (Revisit) | 15 ms light-carrier electric release dark time = 26.1-39.4%. |
| OPEN-D26 | D-26 | OPEN | smear_tolerance | Smear tolerance before blanking requires look test (0.25 spot is placeholder) | No automated pass/fail claimed. |
| COMPACT-D-N1 | D-N1 | OPEN | compact_laser_variant | 56 mm clear bore vs 6 mm compact laser bore / dual SKU | Compact 6 mm bore, OD 38.1x110 mm = 0.1254 L (25.3x smaller than 3.17 L). 5 mm Dove diagonal 7.07 mm vs 6.2 mm round ID (-0.87 mm corner gap -> requires square pocket!). |
| COMPACT-D-N2 | D-N2 | OPEN | compact_laser_variant | Frequency band 4-20 Hz vs compact study 7.52-9.95 Hz (f0 ~8.12 Hz) | Compact f0=8.13 Hz, curb band 7.52-9.95 Hz (does not reach 4 Hz). |
| COMPACT-D-N3 | D-N3 | OPEN | compact_laser_variant | Any orientation + 0.25 mm gravity shift (D-37) on compact variant | D-37 0.25 mm target carried as OPEN gate on compact SKU. |
| COMPACT-D-N4 | D-N4 | OPEN | compact_laser_variant | Amplitude +/-18 deg and 0.127 mm Grade 2 Ti shim vs Grade 5 / 0.25 mm min | 0.127 mm leaf at L0=12 mm: Grade 5=189.5 MPa, Grade 2=174.6 MPa; at L=8 mm: Grade 2=261.8 MPa vs 275 MPa yield! |
| COMPACT-D-N5 | D-N5 | OPEN | compact_laser_variant | Prism motion D-07 scaled 15 ms spring-swing vs micro servo vs D-21 | Scaled carrier inertia 8e-7 kg*m^2 drops indexer torque sharply; architecture still OPEN. |
| COMPACT-D-N6 | D-N6 | OPEN | compact_laser_variant | Timing B / blanking with sharp laser pencil smear | Timing B without blanking is harsher with sharp laser pencils. |
| COMPACT-D-N7 | D-N7 | OPEN | compact_laser_variant | Divergence D-15 (>=2.4 deg) vs ~0.02 deg laser pencil | CPS diodes ~0.02 deg pencil class vs D-15 >=2.4 deg target. |
| COMPACT-D-N8 | D-N8 | OPEN | compact_laser_variant | Source / DMX map (COB vs RGB diode modules) | RGB 3-diode source (635/520/450 nm) requires per-color DMX + interlocks. |
| COMPACT-D-N9 | D-N9 | OPEN | compact_laser_variant | Output power and US laser regulation (Class 3R 4.5 mW vs 3B/4 variance) | 3x 4.5 mW (13.5 mW combined) Class 3R stand-in; touring Class 3B/4 needs FDA/CDRH variance. |
| COMPACT-D-N10 | D-N10 | OPEN | compact_laser_variant | Chassis envelope D-39 vs OD 38.1 x 110 mm round tube | Round OD 38.10 x 110 mm tube (0.1254 L) vs baseline D-39 square/round OPEN. |
| COMPACT-D-N11 | D-N11 | OPEN | compact_laser_variant | Carousel / tourbillon features in compact volume budget | Carousel/winding ring excluded from compact volume budget. |
| COMPACT-D-N12 | D-N12 | OPEN | compact_laser_variant | Dead-center pinspot / power cut with sharp laser | Off-center 15 deg facet tilt parks a sharp pencil beam off center. |
| COMPACT-D-N13 | D-N13 | OPEN | compact_laser_variant | Custom horological identity parts vs COTS movement/crystal | Escapement, pallet fork, flexure cage, and Dove carrier remain custom. |
| COMPACT-D-N14 | D-N14 | OPEN | compact_laser_variant | Motorized pan/tilt moving head vs D-37 and alpha_max ~1300 deg/s^2 | alpha_max=1304 deg/s^2 (0.5 deg study bias); gravity COM bias=0.55 deg EXCEEDS study bias! Mover above clamp=3.57 L (vs 3.17 L fixed). |
| COMPACT-D-N15 | D-N15 | OPEN | compact_laser_variant | DMX map with pan/tilt channels | PAN-TILT adds pan/tilt/fine/speed/blackout channels (10-ch proposal). |
| COMPACT-D-N16 | D-N16 | OPEN | compact_laser_variant | Stage awareness (patch + IK + stage keep-outs) vs fixed mount variance | Stage-space keep-outs + pose trust concept only; FDA variance for moving-aim unverified. |
| COMPACT-D-N17 | D-N17 | OPEN | compact_laser_variant | Homing (Omron EE-SX672A) / IMU (LSM6DSO) parts and repeatability | Omron EE-SX672A (+/-0.05 deg assumption) + ST LSM6DSO (+/-1 deg static accel class) unmeasured. |
| COMPACT-D-N18 | D-N18 | OPEN | compact_laser_variant | Virtual DMX aim mode (raw pan/tilt vs stage XYZ + zone enable) | 18-ch stage-aware map with aim mode + target XYZ + zone enable (bypass forbidden in show mode). |

## Boundary

No experimental validation. No 0.25 mm gravity-shift pass. No 510 MPa endurance certificate. No dead-center pinspot. No machine-ready CAD. No laser safety classification or FDA/CDRH variance.
