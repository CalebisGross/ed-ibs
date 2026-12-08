# Explore: compact laser ED-IBS

Branch: `explore/laser-compact`. Tracking: GitHub issue #21.

Simulation and design study only. No real laser, DMX, or actuator control code. No hardware or laser-safety certification claims. Locked docs and `EscapementSolver.ts` behavior are untouched.

## Documents

| File | Contents |
| --- | --- |
| [FIRST-PRINCIPLES.md](./FIRST-PRINCIPLES.md) | Functions, physics minimums, laser vs COB changes |
| [PACKAGING.md](./PACKAGING.md) | Volume budget, layouts, touring checklist |
| [TOOLS.md](./TOOLS.md) | Tools actually installed and run in the VM |
| [DECISIONS-NEEDED.md](./DECISIONS-NEEDED.md) | Conflicts with locked targets, options for Caleb |
| [BOM.md](./BOM.md) / [BOM.csv](./BOM.csv) | Off-the-shelf parts with vendor, PN, URL, price status |
| [ISSUE-21-COMMENTS.md](./ISSUE-21-COMMENTS.md) | Issue comment drafts (GitHub comment API returned 403) |

## Code / models

Under `explore/laser-compact/`:

- `models/compact_laser_fixture.py` (CadQuery) and `.scad` (OpenSCAD)
- `models/generated/*.step`, `*.stl`
- `renders/*.png`
- `tools/` working examples (optics, FEA, dynamics, laser-safety math, thermal, CAD)

## Headline size result (pass 3, scaled)

Current working tube OD 120 mm x L 280 mm: **3.17 L** exterior [C].

Pass 3 study chassis OD 38.10 mm x L 110 mm, clear bore 6 mm, hollow Dove carrier: **0.125 L** exterior [C].

Ratio about **25:1**. Oscillator curb band ≈ 7.52 to 9.95 Hz (f0 ≈ 8.12 Hz) [C].

Pass 2's 0.083 L / Ø31.75 claim was wrong packaging: CPS lasers sat outside the chassis. Pass 3 puts them inside ID and drops the on-axis shaft so the beam can pass through the Dove.

Caleb approved scaling for this laser variant (Dec 7, 2026). Main locked targets stay untouched.

Renders: `explore/laser-compact/renders/01_half_section_cutaway.png`, `02_exploded.png`, `03_side_section_beam.png`, `04_scale_compare.png`.
