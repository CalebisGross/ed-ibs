# Explore: compact laser ED-IBS

Branch: `explore/laser-compact`. Tracking: GitHub issue #21.

Simulation and design study only. No real laser, DMX, or actuator control code. No hardware or laser-safety certification claims. Locked docs and `EscapementSolver.ts` behavior are untouched.

## Documents

| File | Contents |
| --- | --- |
| [FIRST-PRINCIPLES.md](./FIRST-PRINCIPLES.md) | Functions, physics minimums, laser vs COB changes |
| [PACKAGING.md](./PACKAGING.md) | Volume budget, layouts, touring checklist |
| [WHY-FIXED.md](./WHY-FIXED.md) | Why touring lasers stay fixed-mount; moving-head design approaches |
| [PAN-TILT.md](./PAN-TILT.md) | Yoke, motors, slip ring, accel budget, DMX channels |
| [STAGE-AWARE.md](./STAGE-AWARE.md) | Homing, IMU, patch, IK, stage keep-outs, virtual DMX |
| [TOOLS.md](./TOOLS.md) | Tools actually installed and run in the VM |
| [DECISIONS-NEEDED.md](./DECISIONS-NEEDED.md) | Conflicts with locked targets, options for Caleb |
| [BOM.md](./BOM.md) / [BOM.csv](./BOM.csv) | Off-the-shelf parts with vendor, PN, URL, price status |
| [ISSUE-21-COMMENTS.md](./ISSUE-21-COMMENTS.md) | Issue comment drafts (GitHub comment API returned 403) |

## Code / models

Under `explore/laser-compact/`:

- `models/compact_laser_fixture.py` (CadQuery head)
- `models/moving_head_yoke.py` (CadQuery pan/tilt yoke)
- `models/generated/*.step`, `*.stl`
- `scripts/mover_oscillator_disturbance.py` (predicted accel budget)
- `renders/*.png`
- `tools/` working examples

Stage-awareness sim code (pure functions + tests): `sim/src/stageAware/` and `sim/tests/stageAware.test.ts`.

## Headline size result (pass 3 head + mover)

Current working tube OD 120 mm x L 280 mm: **3.17 L** exterior [C].

Pass 3 study head OD 38.10 mm x L 110 mm, clear bore 6 mm, hollow Dove carrier: **0.125 L** exterior [C]. Ratio about **25:1**. Oscillator curb band ≈ 7.52 to 9.95 Hz (f0 ≈ 8.12 Hz) [C].

Moving-head (Run 6 compact, predicted): envelope above clamp about **149 x 149 x 160 mm** ≈ **3.57 L** (including under-hung pan motor ≈ **4.81 L**), mass about **0.85 kg** [A/C]. Swept clearance gate >= 3 mm: tilt min ~6.8 mm, pan min ~3.6 mm [C]. Accel budget about **1300 deg/s^2** for a **0.5 deg study bias assumption** (not a locked target) [C]. See PAN-TILT.md and D-N14.

Caleb approved scaling for this laser variant (Dec 7, 2026). LDI follow-up: motorized pan/tilt. Main locked targets stay untouched.

## Renders

Head: `01_half_section_cutaway.png`, `02_exploded.png`, `03_side_section_beam.png`, `04_scale_compare.png`.

Mover: `05_mover_hero.png`, `06_mover_drive_cutaway.png`, `07_mover_scale_compare.png`.
