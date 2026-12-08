# Issue #21 comment drafts

The Cursor GitHub integration token returns HTTP 403 on `POST .../issues/21/comments`
("Resource not accessible by integration"). A Slack draft to myself was saved as a
backup paste path. These drafts are ready to paste onto the issue as Caleb once
comment write access works.

## Start comment

I am starting the compact laser exploration on branch `explore/laser-compact`, cut from main. Work stays on that branch only. No PR and no merge until I say so.

Plan:
1. First-principles size and mass limits for the time base, optics, prism stepping, projection, power and control
2. Packaging study with a volume budget and a parametric CAD model that actually builds STEP/STL and renders
3. Hands-on tool survey in the VM (CAD, ray tracing, FEA, dynamics, laser safety math, thermal)
4. Decisions-needed list wherever a laser compact layout conflicts with locked targets (56 mm bore, 4-20 Hz, orientation, 0.25 mm gravity shift, DMX, D-07/D-21/D-25/D-33, etc.)
5. Off-the-shelf BOM from McMaster/Grainger/Thorlabs/Edmund with real part numbers

I will not touch `docs/user-specification.md`, existing decision log entries, or `EscapementSolver.ts` behavior. New files go under `docs/explore/laser-compact/` and `explore/laser-compact/`.

## Closing comment

I finished the first pass on `explore/laser-compact` (no PR, no merge).

Headline size: current tube about 3.17 L exterior (OD 120 x L 280) vs study chassis about 0.138 L (OD 40 x L 110), roughly 23x smaller for the head volume. That assumes dropping the 56 mm bore for a 5 mm Dove / laser pencil path, which is a decision for me, not a silent change.

Docs:
- https://github.com/CalebisGross/ed-ibs/blob/explore/laser-compact/docs/explore/laser-compact/FIRST-PRINCIPLES.md
- https://github.com/CalebisGross/ed-ibs/blob/explore/laser-compact/docs/explore/laser-compact/PACKAGING.md
- https://github.com/CalebisGross/ed-ibs/blob/explore/laser-compact/docs/explore/laser-compact/TOOLS.md
- https://github.com/CalebisGross/ed-ibs/blob/explore/laser-compact/docs/explore/laser-compact/DECISIONS-NEEDED.md
- https://github.com/CalebisGross/ed-ibs/blob/explore/laser-compact/docs/explore/laser-compact/BOM.md

CAD + renders:
- https://github.com/CalebisGross/ed-ibs/blob/explore/laser-compact/explore/laser-compact/models/compact_laser_fixture.py
- https://github.com/CalebisGross/ed-ibs/blob/explore/laser-compact/explore/laser-compact/renders/compact_laser_fixture.png

Recommended toolchain: CadQuery + OpenSCAD, Gaussian ABCD + rayoptics/Optiland, gmsh + CalculiX (+ scikit-fem), repo EscapementSolver for timing, teaching MPE/NOHD script for early trades only.

Failed here: FreeCAD (no package), sfepy (build break), Elmer (not in apt), McMaster prices/CAD downloads (login wall, no account created), Grainger pages (blocked).

Top decisions I still need to make: small-bore new SKU vs keep 56 mm identity; laser class / FDA variance path; keep D-15 wide divergence or embrace pencils; keep D-07 indexer when inertia shrinks; remote vs integral PSU.

## Moving-head pass (paste as Caleb)

I looked at LDI and every laser was fixed-mount. Nobody had a good answer why. I want the compact laser variant on `explore/laser-compact` explored as a motorized moving head with full pan and tilt. Still no PR and no merge.

What I want on the branch:
1. A first-principles note on why lasers stay fixed (galvos, FDA/CDRH variance geometry, alignment, thermal, cost) and how a mover could address each item as design approach, not a safety claim.
2. Yoke / pan-tilt design around the OD 38.1 x 110 head, with catalog motors, slip ring, and real BOM lines.
3. The hard part: how pan/tilt acceleration and gravity reorientation disturb the escapement oscillator (f0 about 8.12 Hz on this study). Cap accel or say it conflicts with locked targets. Do not retune EscapementSolver to hide it.
4. Virtual DMX channels for pan/tilt beside the existing four faders.
5. CAD + clash check + Blender renders of the full mover.

I will paste the summary onto issue #21 when I am ready. Agents: commit and push on `explore/laser-compact` only.

## Moving-head results (paste as Caleb)

Moving-head pass is on `explore/laser-compact` (still no PR / no merge).

Why fixed: galvos already steer; FDA/CDRH variance and audience-scan geometry are easier on a fixed mount; diode/combiner alignment and thermal paths hate continuous reorientation; yoke + slip ring add cost and mass. Design approaches for a mover (not safety claims): hard pan/tilt stops, absolute encoders, position-based blanking / zone masks, scan-fail and motion-fail interlocks, kinematic optical seats. See WHY-FIXED.md.

Yoke (predicted, catalog dims): Moons NEMA14 AM14HS50A0-01 pan, NEMA11 AM11HS5008-01 tilt, Orbex 312M2-1200 capsule slip ring (SenRing SNM012A-12 alt), GT2 5:1 belts. Target ranges 540 deg pan / 270 deg tilt. Accel budget about 1300 deg/s^2 for 0.5 deg oscillator bias, about 1.53 s / 540 deg pan and 0.94 s / 270 deg tilt. Mover envelope about 160 x 160 x 280 mm (7.17 L), mass about 1.4 kg vs 0.125 L bare head. Prices unverified. PAN-TILT.md + BOM.

Oscillator: study f0 about 8.12 Hz from EscapementSolver I/K. Gravity COM bias already about 0.55 deg vs 0.5 deg study budget; inertial bearing load at alpha_max is only about 0.012 g, so static gravity / compliance dominates the 0.25 mm D-37 story. Moving-head motion conflicts with locked any-orientation / 0.25 mm (D-37 OPEN). Listed as D-N14. Did not retune EscapementSolver.

DMX (virtual only): keep torque / curb / brake / intensity; add pan, pan fine, tilt, tilt fine, speed, blackout-on-move / zone.

CAD: moving_head_yoke.py, clash check 0 clashes, STEP/STL exported. Renders 05 hero, 06 drive cutaway, 07 scale vs current tube; also reframed 02 explode.

Unverified: all prices, FEA for 0.25 mm, real slip-ring noise on diode current, FDA path for a moving optical axis, motor torque margins under touring shock.
