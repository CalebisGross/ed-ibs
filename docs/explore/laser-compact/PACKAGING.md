# PACKAGING: no wasted space study (pass 2, scaled)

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

## 2. Scaled study envelope (layout A)

| Item | Value | Why / math |
| --- | --- | --- |
| Chassis | OD 31.75 mm (1.250 in stock), wall 0.049 in, ID 29.26 mm, L 105 mm [S/T] | Fits laser triad + barrel + exit stack |
| Clear optical bore | 6.0 mm [T] | 5 mm Dove [S] + margin; laser etendue does not need 56 mm |
| Optical barrel | OD 14 / ID 11 x 48 mm [T] | Holds bearings and carrier |
| Shaft | Ø6 x 40 mm [T catalog trade] | Matches bearing 686 |
| Bearings | 6 x 13 x 3.5 mm trade 686 [S typical] | Off-the-shelf thin section |
| Dove | 5 x 5 x 20.64 mm [S Edmund #49-424] | Catalog |
| Carrier | OD 12 / ID 6.2 x 26 mm [T] | Custom around prism |
| Balance | OD 30 / ID 17 x 4 mm [T] | Sized for f≈10.3 Hz; see below |
| Leaves | t 0.127 mm (0.005 in shim), b 1.2 mm, L0 12 mm, N 4 [S/T] | Soft enough for small I |
| Escape wheel | OD 6 x 0.8 mm [T scaled] | Z=15 still; module reduced |
| Lasers | 3x CPS Ø11; catalog L 40 mm, modeled L 36 mm clipped for bay [S/T] | Catalog diameter kept |
| Mounts | Compact clamp collars in-head; full MK11F/M external [T] | MK11F footprint fights Ø32 tube |

### Oscillator band vs 4 to 20 Hz

From `sizing_math.py` [C]:

- I ≈ 1.85e-6 kg m^2
- K(L0=12 mm) ≈ 7.78e-3 N m/rad
- f0 ≈ **10.34 Hz**
- Curb L 14 to 8 mm → **9.57 to 12.66 Hz**
- Stress at +/-18 deg, L0: ≈ 190 MPa (under 510 MPa user threshold)

Lands inside the main 4 to 20 Hz target near mid/high band. It does not cover down to 4 Hz. That is recorded, not hidden.

### Headline volume

```
V_study = pi * (15.875 mm)^2 * 105 mm = 8.31e4 mm^3 ≈ 0.083 L [C]
V_current / V_study ≈ 38.1 [C]
```

Pass 1 (pre-scale, Ø40 x 110, 56 mm identity still in mind) was ≈ 0.138 L / 23x. Pass 2 volume **changed**: smaller chassis, clear bore dropped to 6 mm under Caleb's Dec 7 scaling approval.

---

## 3. Volume budget

| Part | Volume basis | Why not smaller |
| --- | --- | --- |
| Chassis exterior | 8.31e4 mm^3 [C] | 1.250 in stock + length for stack |
| Laser housings x3 | catalog Ø11 x ~40 [S] | Diode modules |
| Dove | 516 mm^3 [S] | Smallest catalog Dove used |
| Balance ring | annulus OD30/ID17 x 4 [T] | Sets I for ~10 Hz |
| Bearings x2 | 686 trade [S] | Shaft stiffness |
| Electronics placeholder | 24 x 14 x 8 mm [placeholder] | May move to remote brick |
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

Renders (Blender EEVEE headless, 1800 px):

- `renders/01_half_section_cutaway.png`
- `renders/02_exploded.png`
- `renders/03_side_section_beam.png`
- `renders/04_scale_compare.png`

---

## 5. Clearance / interference results

Method: AABB + sampled proximity (`scripts/clearance_check.py`). Modeled only.

| Finding | Detail |
| --- | --- |
| Hard clashes | **None** after pass-2 spacing fixes |
| Near miss | front_bulkhead vs window ≈ 0.50 mm |
| Outside radius | flexure_leaves overhang ≈ 0.13 mm; pallet_placeholder overhang ≈ 0.82 mm |
| Outside length | none (chassis L 105 mm) |

Notes:

1. Leaf free span in the CAD is clipped to the radial gap between balance OD and anchor ID. Sizing still uses L0 = 12 mm for frequency. That gap vs length mismatch is a real packaging tension to resolve (longer leaves need a larger chassis or a folded flexure).
2. Electronics placeholder is intentionally allowed outside the tube as a remote-brick candidate.
3. Full MK11F/M mounts (20.0 x 13.3 mm) are **not** packed inside the Ø31.75 tube; in-head collars are stand-ins. Using the catalog kinematic mounts needs an external rear plate.

---

## 6. Real-world touring test (checklist, not passed)

| Demand | Scaled laser impact |
| --- | --- |
| Shock | Small mass helps; transit lock still needed |
| Vibration | Indexer reaction still couples into a light chassis |
| Heat | CPS-class waste heat is small [C lumped]; pad placeholder present |
| Dust | Open 686 bearings need labyrinths |
| Any orientation | 0.25 mm shift target still OPEN for main; harder on a light ring |
| Manufacturable | Tube, bearings, shim, lasers, Dove are COTS; cage/escapement/carrier remain custom |

---

## 7. Comparison snapshot

| | Current tube [S] | Scaled study [T/C] |
| --- | --- | --- |
| OD | 120 mm | 31.75 mm |
| Length | 280 mm | 105 mm |
| Exterior volume | 3.17 L | 0.083 L |
| Ratio | 1 | ~1/38 |
| Clear optical aperture | 56 mm target | 6 mm |
| Oscillator | 8.00 to 11.46 Hz modeled main band | 9.57 to 12.66 Hz study curb [C] |
| Source | 150 W COB class | 3x CPS 4.5 mW class stand-in |

Nothing here is hardware-verified.
