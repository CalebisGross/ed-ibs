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
