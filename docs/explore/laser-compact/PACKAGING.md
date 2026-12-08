# PACKAGING: no wasted space study (pass 3, scaled)

Status: exploration on `explore/laser-compact`. Geometry here is **modeled**, not measured. Touring survival notes are design tests to apply later, not claims.

**Caleb approval (Dec 7, 2026):** for this laser-compact variant only, parts may be scaled to realistic manufacturable sizes. Main's 56 mm bore and other locked envelope numbers are not preserved here. Main spec, decision log, and locked targets stay untouched.

Sizing math: `explore/laser-compact/scripts/sizing_math.py` and `models/generated/sizing.json`.

---

## 1. Current envelope (baseline)

Working / package figures [S MAN / GT / BP]:

| Item | Value | Tag |
| --- | --- | --- |
| Optical barrel length | 280 mm excluding yoke | [S] |
| Round tube OD / ID | 120 mm OD, 102 mm ID (MAN) | [S] |
| Clear bore | 56 mm | [T main] |
| Dove | 25 x 25 x ~106 mm | [S] |

```
V_current = pi * (60 mm)^2 * 280 mm = 3.17e6 mm^3 ≈ 3.17 L [C]
```

---

## 2. Scaled study envelope (pass 3)

Pass 2 used OD 31.75 x 105 mm, but the three CPS Ø11 modules sat outside the chassis ID when modeled honestly. Pass 3 enlarges the tube and removes the on-axis shaft so the beam can pass through a hollow Dove carrier.

| Item | Value | Why / math |
| --- | --- | --- |
| Chassis | OD 38.10 mm (1.500 in stock), wall 0.049 in, ID 35.61 mm, L 110 mm [S/T] | Fits laser triad fully inside ID |
| Clear optical bore | 6.0 mm [T] | 5 mm Dove [S] + margin; laser etendue does not need 56 mm |
| Optical barrel | OD 18 / ID 15.2 x 50 mm [T] | Seats OD bearings around hollow carrier |
| Carrier | OD 14 / ID 6.2 x 28 mm [T] | Hollow; no solid shaft on the optical axis |
| Bearings | study stand-in 14 x 20 x 4 mm on carrier OD [T] | Keeps bore clear for beam through Dove |
| Dove | 5 x 5 x 20.64 mm [S Edmund #49-424] | Catalog; on axis inside carrier |
| Balance | OD 34 / ID 20 x 4 mm [T] | Around larger barrel; see oscillator band |
| Leaves | t 0.127 mm (0.005 in shim), b 1.2 mm, L0 12 mm, N 4 [S/T] | Soft enough for small I |
| Escape wheel | OD 6 x 0.8 mm [T scaled] | Z=15 still; module reduced |
| Lasers | 3x CPS Ø11 x 40 mm catalog length, rmax ≈ 13.0 mm [S/C] | Inside chassis OR 19.05 mm |
| Electronics | 24 x 14 x 8 mm remote brick [placeholder] | Excluded from head volume |

### Oscillator band vs 4 to 20 Hz

From `sizing_math.py` [C] (pass 3 balance):

- I ≈ 2.99e-6 kg m^2
- K(L0=12 mm) ≈ 7.78e-3 N m/rad
- f0 ≈ **8.12 Hz**
- Curb L 14 to 8 mm → **7.52 to 9.95 Hz**
- Stress at +/-18 deg, L0: ≈ 190 MPa (under 510 MPa user threshold)

Lands inside the main 4 to 20 Hz target near mid band. It does not cover down to 4 Hz. That is recorded, not hidden.

### Headline volume

```
V_study = pi * (19.05 mm)^2 * 110 mm = 1.254e5 mm^3 ≈ 0.125 L [C]
V_current / V_study ≈ 25.25 [C]
```

Electronics placeholder is outside the head and is not counted in V_study.

Pass history: pass 1 ≈ 0.138 L / 23x; pass 2 claimed 0.083 L / 38x but lasers stuck out of the Ø31.75 chassis; pass 3 corrects packaging to 0.125 L / 25x with lasers inside.

---

## 3. Volume budget

| Part | Volume basis | Why not smaller |
| --- | --- | --- |
| Chassis exterior | 1.254e5 mm^3 [C] | 1.500 in stock + length for stack; lasers must fit ID |
| Laser housings x3 | catalog Ø11 x 40 [S] | Diode modules |
| Dove | 516 mm^3 [S] | Smallest catalog Dove used |
| Balance ring | annulus OD34/ID20 x 4 [T] | Sets I for ~9 Hz |
| Bearings x2 | 14x20x4 study [T] | Carrier OD support, clear bore |
| Electronics placeholder | 24 x 14 x 8 mm [placeholder] | Remote brick; not in head volume |
| Indexer / pallet | placeholders | Geometry undefined |

---

## 4. CAD and renders

Model: `explore/laser-compact/models/compact_laser_fixture.py`

Exports:

- `models/generated/compact_laser_fixture.step` / `.stl`
- per-part STEP/STL under `models/generated/parts/`
- `models/generated/parts_manifest.json`
- `models/generated/sizing.json`
- `models/generated/clearance_report.json`
- `models/generated/volume_summary.txt`

Renders (Blender EEVEE headless, AgX/Filmic, 1800 px):

- `renders/01_half_section_cutaway.png`: mesh-bisect half-section into internals
- `renders/02_exploded.png`: axial explode with ghost chassis + callouts
- `renders/03_side_section_beam.png`: section with beam drawn through Dove
- `renders/04_scale_compare.png`: study vs current ghost tube

---

## 5. Clearance / interference results

Method: AABB + sampled proximity (`scripts/clearance_check.py`). Modeled only. Re-run after pass 3 geometry.

| Finding | Detail |
| --- | --- |
| Hard clashes | **None** |
| Outside chassis radius | **None** (lasers rmax 13.0 mm < OR 19.05 mm) |
| Outside chassis length | **None** (L 110 mm) |
| Optical axis parts | dove_prism, dove_carrier, exit_optic, window all on axis [C] |

Notes:

1. Leaf free span in the CAD is clipped to the radial gap between balance OD and anchor ID. Sizing still uses L0 = 12 mm for frequency.
2. Electronics placeholder is intentionally outside the tube as a remote-brick candidate.
3. Full MK11F/M mounts are not packed inside the head; in-head collars are stand-ins.
4. On-axis shaft was removed in pass 3. Beam path: each CPS fires +Z into a 45 deg outer fold, doglegs radially onto a staggered on-axis dichroic (635 inject mirror, DMLP550-class for 520, DMLP490-class for 450), then combined +Z through the hollow carrier / Dove to the exit window. Combiner bay is z=44..56 mm. This is a study sketch; mount hardware is not sized.
5. In +Y half-sections, CPS450 (at 240 deg, y<0) is cut away. CPS635 (on +X) and CPS520 (in +Y) remain visible.

---

## 6. Real-world touring test (checklist, not passed)

| Demand | Scaled laser impact |
| --- | --- |
| Shock | Small mass helps; transit lock still needed |
| Vibration | Indexer reaction still couples into a light chassis |
| Heat | CPS-class waste heat is small [C lumped]; pad placeholder present |
| Dust | Open OD bearings need labyrinths |
| Any orientation | 0.25 mm shift target still OPEN for main; harder on a light ring |
| Manufacturable | Tube, shim, lasers, Dove are COTS; carrier/escapement/cage remain custom |

---

## 7. Comparison snapshot

| | Current tube [S] | Pass 3 study [T/C] |
| --- | --- | --- |
| OD | 120 mm | 38.10 mm |
| Length | 280 mm | 110 mm |
| Exterior volume | 3.17 L | 0.125 L |
| Ratio | 1 | ~1/25 |
| Clear optical aperture | 56 mm target | 6 mm |
| Oscillator | 8.00 to 11.46 Hz modeled main band | 7.52 to 9.95 Hz study curb [C] |
| Source | 150 W COB class | 3x CPS 4.5 mW class stand-in |
| Carrier | shafted (main) | hollow on OD bearings |

Nothing here is hardware-verified.
