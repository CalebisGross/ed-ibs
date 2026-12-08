# PACKAGING: no wasted space study

Status: exploration on `explore/laser-compact`. Geometry here is **modeled**, not measured. Touring survival notes are design tests to apply later, not claims.

---

## 1. Current envelope (baseline)

Working / package figures [S MAN / GT / BP]:

| Item | Value | Tag |
| --- | --- | --- |
| Optical barrel length | 280 mm excluding yoke | [S] |
| Round tube OD / ID | 120 mm OD, 102 mm ID (MAN) | [S] |
| Square profile claim | 150 x 150 mm (BP) | [S] D-39 OPEN |
| Clear bore | 56 mm | [T] |
| Tare weight claim | 8.5 kg | [S] unvalidated |
| Dove | 25 x 25 x ~106 mm | [S] |

Round-tube exterior volume:

```
V_current = pi * (60 mm)^2 * 280 mm = 3.17e6 mm^3 ≈ 3.17 L [C]
```

(If the square BP profile wins: `150 * 150 * 280 = 6.30e6 mm^3` [C].)

---

## 2. Physics minimums that earn volume

From FIRST-PRINCIPLES.md:

| Block | Why it cannot vanish | Study size |
| --- | --- | --- |
| Laser triad | Catalog CPS modules Ø11 x 40 mm [S Thorlabs] | ~25 x 25 x 45 mm pack [T] |
| Dove + bearings | 5 mm prism [S Edmund]; 10x15x3 bearings [S McMaster 6700] | Ø18 x 30 mm [T] |
| Balance / flexure | f and stress still need I, K, L [C] | Ø34 x 6 mm ring [T modeled] |
| Escapement | ~15 mm wheel [S] | side pack ~30 x 15 mm [T] |
| Exit optic | divergence choice | Ø20 x 15 mm [T] |
| Connectors / PSU | Neutrik + brick often dominate | see options below |

---

## 3. Study layout A: "pencil head"

One composition: a Ø40 x 110 mm chassis around a 1.000 in OD optical insert (McMaster 9056K89 family stock) [S dims], with three CPS-class lasers behind a 5 mm Dove.

| Part | Volume [C] | Why not smaller |
| --- | --- | --- |
| Chassis cylinder Ø40 x 110 | 1.38e5 mm^3 | Clears Ø34 balance + insert [T] |
| Optical insert Ø25.4 x 70 | 3.55e4 mm^3 exterior | Catalog tube OD [S]; cut length [T] |
| Dove 5 x 5 x 20.64 | 516 mm^3 | Catalog prism [S] |
| Bearings 2x (approx annulus) | ~590 mm^3 | Catalog 6700 [S] |
| Lasers 3x Ø11 x 40 | 1.14e4 mm^3 | Catalog housings [S] |
| Balance ring annulus | ~2.3e3 mm^3 | Study shrink [T]; stress/f still open |
| Escape wheel disc | ~206 mm^3 | Gemini-scale [S] |

Headline ratio (chassis only):

```
V_current / V_study = 3.17e6 / 1.38e5 ≈ 23 [C]
```

Saved output also in `explore/laser-compact/models/generated/volume_summary.txt`.

### 3.1 CAD

Parametric CadQuery model:

- `explore/laser-compact/models/compact_laser_fixture.py`
- Exports: `generated/compact_laser_fixture.step`, `.stl`
- OpenSCAD twin: `compact_laser_fixture.scad` -> `generated/compact_laser_fixture_openscad.stl`
- Renders: `explore/laser-compact/renders/compact_laser_fixture.png`, `_end.png`

Catalog dimensions used in the model are listed in the script header and in BOM.md. McMaster STEP downloads were not fetched (login wall); dimensions from public listings were used instead.

---

## 4. Layout B options (not drawn)

1. **Remote brick.** Head stays Ø40 x 110. PSU and DMX isolation live in a truss brick. System volume rises; head volume stays small.
2. **Keep 56 mm bore identity.** Chassis jumps toward Ø90+ and most of the laser size win disappears. See DECISIONS-NEEDED.md.
3. **Watch-scale oscillator, laser on a stalk.** Smallest mechanical core; hardest gravity-shift and touring story.

---

## 5. Real-world touring test (checklist, not passed)

Apply Caleb's "whatever makes sense in the real world" test [S LOG]:

| Demand | Compact laser impact |
| --- | --- |
| Shock / road case | Small mass helps. Thin 0.25 mm leaves still need a transit lock [S ED-08 concept]. |
| Vibration / bass | Escapement and indexer reaction still couple into the chassis [S I7]. |
| Heat | CPS-class is easy [C lumped]. Watt-class lasers bring sinks back. |
| Dust / haze | Open 6700 bearings need labyrinths (D-38 spirit: avoid contact seals that drag). |
| Any orientation | Gravity shift 0.25 mm [T] is harder on a light small ring; still OPEN (D-37). |
| Mounting | Yoke/clamp may outweigh the head. Decide remote vs integral PSU. |
| Manufacturable | Prefer McMaster/Thorlabs/Edmund cuts; flag custom parts in BOM.md. |

Nothing above is verified on hardware.

---

## 6. Volume budget table (study layout A)

| Part | Volume (mm^3) | Basis | Smaller? |
| --- | --- | --- | --- |
| Chassis wall + bore | 1.38e5 (exterior) | Ø40 x 110 [T] | Only if balance shrinks more or moves out |
| 1 in optical insert | 3.55e4 exterior | 9056K89 family [S] | Thinner wall risks stiffness |
| Laser housings x3 | 1.14e4 | CPS [S] | Single-color drops to one module |
| Dove | 516 | #49-424 [S] | 5 mm is already a small catalog size |
| Bearings x2 | ~6e2 | 6700 [S] | Smaller bore bearings exist; shaft stiffness falls |
| Balance ring | ~2e3 | study [T] | Bound by f/stress, not optics |
| Escapement wheel | ~2e2 | Gemini scale [S] | Marginal |
| Connectors (not in head CAD) | often >1e5 | Neutrik class [A] | Remote brick |

---

## 7. Comparison snapshot

| | Current tube [S] | Study layout A [T/C] |
| --- | --- | --- |
| OD | 120 mm | 40 mm |
| Length | 280 mm | 110 mm |
| Exterior volume | 3.17 L | 0.138 L |
| Ratio | 1 | ~1/23 |
| Clear optical aperture | 56 mm target | ~5 mm prism / ~11 mm lasers |
| Source | 150 W COB class | 3x 4.5 mW CPS class (stand-in) |

The 23x figure is a chassis exterior volume ratio [C]. It is not a finished fixture mass ratio and not a brightness ratio.
