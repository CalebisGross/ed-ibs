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

## Headline size result

Current working tube OD 120 mm x L 280 mm: **3.17 L** exterior [C].

Study layout A chassis OD 40 mm x L 110 mm: **0.138 L** exterior [C].

Ratio about **23:1** smaller for the optical-mechanical head chassis. Not a brightness or finished-product mass claim.
