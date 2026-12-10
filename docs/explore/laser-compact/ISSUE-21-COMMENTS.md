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

Moving-head pass is on `explore/laser-compact` (still no PR / no merge). Run 6 fixed the geometry I flagged on ceca4d6.

Why fixed: galvos already steer; FDA/CDRH variance and audience-scan geometry are easier on a fixed mount; diode/combiner alignment and thermal paths hate continuous reorientation; yoke + slip ring add cost and mass. Design approaches (not safety claims) in WHY-FIXED.md.

Compact yoke (Run 6): pan NEMA14 AM14HS50A0-01 under the base (inside footprint), tilt NEMA11 AM11HS5008-01 on the drive-arm -Y face, Orbex 312M2-1200 slip ring, GT2 5:1. Fork inside 52 mm. Bridge clearance from 270 deg corner drop + 3 mm (~65 mm). Swept check gates on >= 3 mm: tilt min ~6.8 mm, pan min ~3.6 mm. Envelope above clamp about 149 x 149 x 160 mm ≈ 3.57 L (with under-hung pan motor ≈ 4.81 L) vs current fixed 3.17 L and bare head 0.125 L. Mass about 0.85 kg. The XY floor is the long-end sweep about a CM that sits 14 mm toward the lasers, not wasted plate. PAN-TILT.md + BOM. Prices unverified.

CM: lumped packaging CM 40.9 mm from the laser end (14 mm off mid). Tilt axis on that CM. Holding torque margin vs 2 mm residual gravity ~68x, vs study accel ~58x (catalog * 5:1 * 0.7, not measured).

Oscillator: f0 about 8.12 Hz. 0.5 deg bias for alpha_max (~1300 deg/s^2) is a study assumption, not a locked target. Gravity COM bias already ~0.55 deg. Moving head still conflicts with D-37 any-orientation / 0.25 mm → D-N14. Did not retune EscapementSolver.

DMX virtual: pan / pan fine / tilt / tilt fine / speed / blackout-on-move beside the four existing faders.

Renders: 05 hero, 06 drive cutaway, 07 scale compare, 02 axial explode.

Unverified: prices, weighed CM, FEA for 0.25 mm, slip-ring noise on diode current, FDA path for a moving optical axis.

## Stage awareness (paste as Caleb)

I approved adding stage awareness on `explore/laser-compact` (still no PR / no merge). Simulation and design only. No real DMX, laser, or actuator control.

What landed:
1. STAGE-AWARE.md: absolute home (Omron EE-SX672A class on pan/tilt), LSM6DSO IMU under the base for hang / patch check, fixture patch + IK for 540/270 with shortest-path and singularity handling, stage keep-out boxes and half-spaces (3 m / 2.5 m as configurable geometry), and how that differs from Pangolin BAM/PASS. Design concept only. Not certified. FDA/CDRH variance for a moving-aim laser is unverified.
2. Pure TypeScript in sim/src/stageAware/ with vitest coverage (pose, IK round trips, inverted hang, singularity, zone blanking on a sweep, blank on lost homing / IMU disagree).
3. CAD placeholders for the two home sensors and the IMU on the Run 6 yoke; swept clearance still gates >= 3 mm. Blender render for sensors was skipped in this environment (no EGL).
4. New decisions D-N16 (stage awareness), D-N17 (homing/IMU), D-N18 (aim-mode DMX). EscapementSolver untouched.

I will paste this onto issue #21 myself if the agent comment API is still 403.
