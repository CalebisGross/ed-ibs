# TOOLS: what actually ran in this VM

Exploration on `explore/laser-compact`. Every tool below was installed and exercised here on 2026-12-08 unless marked failed. Raw captured stdout lives in `explore/laser-compact/tools/run-outputs.txt`.

Venvs used:

- Analysis / optics / FEA / dynamics: `$HOME/.local/share/ed-ibs/laser-compact-venv`
- CadQuery CAD: `$HOME/.local/share/ed-ibs/laser-compact-cad-venv`
- build123d CAD: `$HOME/.local/share/ed-ibs/laser-compact-b123d-venv`

CadQuery and build123d needed separate venvs because their `cadquery-ocp` pins conflict.

---

## 1. Parametric CAD

### build123d

- Helps with: compact solid models, STEP/STL export.
- Headless: yes, in its own venv.
- Gotcha: conflicts with CadQuery's OCP build if combined in one venv.
- Example: `explore/laser-compact/tools/cad/build123d_smoke.py` wrote `build123d_box.stl`.
- Command:

```bash
$HOME/.local/share/ed-ibs/laser-compact-b123d-venv/bin/python \
  explore/laser-compact/tools/cad/build123d_smoke.py
```

### CadQuery

- Helps with: main study assembly, STEP + STL.
- Headless: yes.
- Example: `explore/laser-compact/models/compact_laser_fixture.py` produced STEP/STL and PNG renders.
- Command:

```bash
$HOME/.local/share/ed-ibs/laser-compact-cad-venv/bin/python \
  explore/laser-compact/models/compact_laser_fixture.py
```

Observed: `study_chassis_mm3=1.382e+05`, ratio vs current tube ≈ 22.91 [C].

### OpenSCAD

- Helps with: quick constructive solids, matches the sim's existing export culture.
- Headless: yes (`openscad` apt 2021.01).
- Example: `explore/laser-compact/models/compact_laser_fixture.scad` -> `generated/compact_laser_fixture_openscad.stl`.
- Command:

```bash
openscad -o explore/laser-compact/models/generated/compact_laser_fixture_openscad.stl \
  explore/laser-compact/models/compact_laser_fixture.scad
```

### FreeCAD headless

- Helps with: GUI CAD, FEM workbench, STEP repair.
- Result here: **failed to install**. `apt` has no `freecad` candidate on this image; `pip` has no `freecad` distribution. Not used.

---

## 2. Optical ray tracing / beam propagation

### rayoptics

- Helps with: sequential lens models.
- Headless import: OK (`rayoptics 0.9.10`).
- Example: `tools/optics/rayoptics_smoke.py`.

### Optiland

- Helps with: modern Python optics models.
- Headless import: OK.
- Example: `tools/optics/optiland_smoke.py`.

### KrakenOS

- Helps with: non-sequential / more complex ray paths.
- Headless: import OK after pinning `setuptools<81` for `pkg_resources`.
- Gotcha: needs older setuptools API.

### Gaussian ABCD calculator

- Helps with: quick waist and Rayleigh-range checks for laser pencils.
- Example: `tools/optics/gaussian_abcd.py` (ran successfully; see run-outputs).

### prysm

- Helps with: diffraction / pupil sampling.
- Headless: OK (`prysm 0.21.1`) with setuptools pin.
- Example: `tools/optics/prysm_smoke.py`.

---

## 3. Flexure / stress FEA

### gmsh

- Helps with: meshing leaves and cages.
- Headless: OK (`gmsh 4.15.2` via pip; system `gmsh` also installed).
- Pip module needed `libglu1-mesa`.
- Example: `tools/fea/gmsh_leaf.geo` -> `gmsh_leaf.msh` (184 nodes).

### CalculiX (`ccx`)

- Helps with: linear static stress on meshed parts.
- Headless: OK (apt `calculix-ccx` 2.21).
- Example: `tools/fea/one_hex.inp` finished a one-element smoke job.

### scikit-fem

- Helps with: quick Python FEM prototypes.
- Headless: OK (`skfem 12.0.2`).
- Example: `tools/fea/flexure_skfem.py`.

### sfepy

- Result: **failed to build** (`ModuleNotFoundError: skbuild.command` during pip build). Not used.

---

## 4. Multibody / escapement dynamics

### MuJoCo

- Helps with: contact-rich multibody experiments.
- Headless: OK (`mujoco 4.1.0`); tiny hinge model stepped.
- Not a replacement for the repo's deterministic RK4 time base.

### PyChrono

- Helps with: alternate multibody backend.
- Headless: import OK (`pychrono 1.1.0` from pip).
- Note: this pip package may be a thin/namespace build; treat as smoke only until a real model runs.

### Repo EscapementSolver

- Helps with: the project's beat, blanking, and optics timing truth for the current architecture.
- Untouched on this branch (per brief).
- Path: `sim/src/physics/EscapementSolver.ts`.

### Toy RK4 in `tools/dynamics/harmonic_compare.py`

- Analytic f = 8.001352 Hz [C] matches the known law; toy RK4 ≈ 8.000 Hz [simulated].

---

## 5. Laser safety math (calculation only)

- Script: `tools/laser-safety/mpe_nohd.py`
- Uses a teaching-style visible CW MPE formula and a NOHD estimate.
- **Not** a product classification and **not** an ANSI/IEC certificate.
- Ran successfully; sample outputs in `run-outputs.txt`.

---

## 6. Thermal

### Lumped model

- Script: `tools/thermal/lumped_thermal.py`
- Shows why a 150 W-class source fights compact packaging and a CPS-class diode does not [C with assumed h, A].

### Elmer

- Not installed (`apt-cache search elmer` empty on this image). Skipped.

---

## 7. Recommended minimal toolchain

For this explore branch and follow-on analysis:

1. **CadQuery** (assembly STEP/STL) + **OpenSCAD** (fast twins / sim export kinship)
2. **Gaussian ABCD script** + **rayoptics** or **Optiland** for optics
3. **gmsh + CalculiX** for leaf stress, with **scikit-fem** for quick checks
4. **Repo EscapementSolver** for timing; MuJoCo only if contact mechanics are in scope
5. **mpe_nohd.py** style calcs for early power/divergence trades (still not a cert)
6. **lumped thermal** until a watt-class source forces a real CFD/FEM thermal model

Skip for now: FreeCAD (unavailable here), sfepy (build break), Elmer (unavailable), combining build123d and CadQuery in one venv.

---

## 8. Failed / weak tools summary

| Tool | Result | Why |
| --- | --- | --- |
| FreeCAD | Failed | No apt candidate, no pip package on this image |
| sfepy | Failed | pip build missing `skbuild.command` |
| Elmer | Not found | No package in apt cache |
| build123d + CadQuery same venv | Conflict | Incompatible `cadquery-ocp` pins |
| McMaster CAD downloads | Blocked | Site requires login; no account created |
| Grainger web | Unusable here | Bot/technical blocks on product pages |
| PyChrono | Import only | Needs a real model before trusting |
