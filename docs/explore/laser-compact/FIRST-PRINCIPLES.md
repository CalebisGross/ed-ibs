# FIRST-PRINCIPLES: compact laser ED-IBS

Status: exploration only on branch `explore/laser-compact`. Not a hardware design. Not validated. Nothing here changes locked targets or retunes `EscapementSolver.ts`.

Number tags: **[T]** target or chosen assumption for this study, **[C]** calculated from the formulas shown, **[S]** cited from a repo source or catalog page, **[A]** assumed placeholder called out as such. No number here is a hardware measurement.

Dash note: this file uses ASCII hyphens only. No em or en dashes.

---

## 0. What this fixture must do

Strip the product to functions. Form factor follows from physics after that.

| Function | Job | Current architecture (summary) |
| --- | --- | --- |
| Escapement time base | Set a stable beat rate and release each prism step | Crossed-flexure balance + Swiss lever, 15-tooth wheel [S spec 2] |
| Optical modulation / blanking | Dark the beam during a step, or gate so smear is acceptable | Mechanical chopper window and/or LED PWM [S D-25, D-27, D-28] |
| Prism facet stepping | Advance azimuth by 12 deg mech / 24 deg optical per beat | Dove prism on a spring-swing indexer [S D-07] |
| Projection | Put a radial lattice on a wall at throw D | Facet tilt plus Dove doubling: `phi = 15 + 2 theta` [S spec 3.2] |
| Power and control | Energize source, rewind springs, talk DMX | PSU, driver, STM32-class controller [S BP / WR1] |

A laser source changes the optical and thermal parts hard. It does not remove the need for a time base, a steppable rotator, or touring packaging.

---

## 1. Escapement time base: size vs 4 to 20 Hz

### 1.1 Frequency, stiffness, inertia

Simple harmonic oscillator:

```
f = (1 / (2 pi)) * sqrt(K / I)
K = I * (2 pi f)^2
```

Spec ring [S constants.ts / SA 1]:

- `m = 0.042 kg` [S]
- `R_o = 0.036 m`, `R_i = 0.028 m` [S]
- `I = 0.5 m (R_o^2 + R_i^2) = 4.368e-5 kg m^2` [C]

Stiffness needed at that I [C]:

| f [T] | K = I (2 pi f)^2 [C] |
| --- | --- |
| 4 Hz | 0.02759 N m/rad |
| 8 Hz | 0.1104 N m/rad (matches K_base) |
| 20 Hz | 0.6898 N m/rad |

Ratio K(20)/K(4) = 25 [C]. The curb travel 18.0 to 8.5 mm only gives about 2.12:1 under the reference inverse-length law [C, SA]. That conflict is already recorded as D-01 / D-14. A compact laser layout does not fix it by itself.

### 1.2 Flexure leaf scaling

Four identical rectangular leaves in pure bending (crossed flexure, small angle) scale as:

```
K_one leaf ~ E * b * t^3 / (12 L)     (bending about the thin axis)
K_total ~ N * K_one                    [A form; exact factor depends on crossing geometry]
sigma ~ E * t * theta / (2 L)          [S spec 2.C simplified formula]
```

With Ti-6Al-4V `E = 114 GPa` [S], `t = 0.25 mm` [T D-04], `theta = 18 deg = 0.314 rad` [T], `L = 18 mm` [S]:

```
sigma = 114e9 * 0.25e-3 * 0.314 / (2 * 0.018) = 2.49e8 Pa ≈ 249 MPa [C]
```

Matches the recorded 248.7 MPa at L = 18 mm [S VR]. Stress floor 510 MPa at L = 8.78 mm [S D-03].

What sets minimum size:

1. **Stiffness for the chosen I and f.** Shrink I and you can shrink K, so leaves can be shorter or thinner.
2. **Stress at amplitude.** `sigma ∝ t theta / L`. To keep sigma under the 510 MPa user threshold [T, not a life cert], L cannot fall below about `E t theta / (2 * 510 MPa)`.
3. **Fatigue and touring shock.** Not sized here. Needs FEA (see TOOLS.md). Flag only.

If the optical bore shrinks (laser case), the ring can shrink. Annulus inertia scales roughly as `m R^2`. For a geometric shrink factor `s` on radii and thickness held:

- `I_new ≈ I * s^4` if mass also scales with area and thickness (mass ~ s^2, R^2 ~ s^2) for a constant-density ring of fixed axial height [C scaling].
- Then K for the same f scales as I, so `K_new ≈ K * s^4` [C].
- Leaf length needed for the same t and N then scales about as `L_new ≈ L * s^(4/3)` if K ~ t^3 b / L and b ~ s [C rough].

Example at s = 0.5 (36 mm OD becomes 18 mm OD) with fixed axial height [C rough]:

- `I ≈ 4.368e-5 * (0.5)^4 = 2.73e-6 kg m^2`
- At 8 Hz, `K ≈ 0.0069 N m/rad`
- Stress formula still needs enough L for the chosen t and theta.

**Options (undefined choice):** keep the full-size balance and only shrink optics; shrink the oscillator with the optics; replace the flexure with a torsion bar or pivot watch-style; drop the 4 to 20 Hz target for the compact variant.

### 1.3 Escape wheel and remontoire

15 teeth, 12 deg per beat [S]. Wheel OD in the Gemini package is about 14.8 mm at module 0.45 [S GT]. That already fits a compact package. Remontoire torque under D-12 is only a few mN m [S], so the winding motor can be a Maxon DCX 16 class or smaller [A catalog class, not a picked SKU yet]. Size floor here is manufacturing of fine teeth and a sealed spring cartridge, not optics.

---

## 2. Optical aperture: laser beam vs 56 mm bore

### 2.1 Current bore reason

The 56 mm clear bore [T LEDGER / D-02] exists so a 25 mm Dove prism and mounts can spin inside a tube that also clears the balance ring. It is an etendue and packaging target for an extended LED/COB source, not a laser waist requirement.

MAN claims a 75 mm collimated beam [S]. A 25 mm prism only passes the central 25 mm [S WR1 a3]. That mismatch is already flagged.

### 2.2 Laser beam diameter and divergence

Thorlabs CPS635 (catalog, checked 2026-12-08) [S Thorlabs item page]:

- Wavelength 635 nm typ [S]
- Power 4.5 mW typ [S]
- Housing Ø11.0 x 40.0 mm [S]
- Beam at 50.8 mm from housing: 4.5 mm x 1.0 mm elliptical [S]
- Class 3R on the catalog page [S]

Gaussian beam far-field half-angle (1/e^2) for a circular beam of waist radius w0:

```
theta = lambda / (pi w0)
```

For lambda = 635 nm and w0 = 1.0 mm (order of the short CPS635 axis) [A, order-of-magnitude from catalog beam size]:

```
theta = 6.35e-7 / (pi * 1.0e-3) = 2.02e-4 rad ≈ 0.012 deg [C]
```

Full angle about 0.023 deg [C]. That is far below the working divergence target of at least 2.4 deg [T D-15] used to hide step smear with an LED-like beam. A laser stage look therefore needs intentional divergence (diffuser, DOE, lens) if the product still wants D-15 behavior. Options listed in DECISIONS-NEEDED.md.

### 2.3 Etendue

Etendue of a source (throughput) for a Lambertian patch:

```
G ≈ pi A sin^2(alpha)
```

A 150 W COB with a large emitting area and wide angle has huge etendue. A single-mode diode has etendue on the order of `lambda^2` [A order]. You can focus a laser through a few-millimeter aperture without the etendue fight that forces a big LED collimator and a big Dove.

### 2.4 Does a big bore still earn its volume?

For a collimated few-millimeter laser beam through a 5 mm Dove [S Edmund #49-424: A = 5.00 mm, B = 20.64 mm]:

- Clear optical aperture needed: about 5 to 6 mm plus mount clearance [C from catalog prism]
- Bearing bore can sit near 10 mm (McMaster 6700 trade size, 10 x 15 x 3 mm) [S McMaster listing dimensions]
- The 56 mm bore is then a product identity / pattern-scale choice, not an optical necessity

**Options:** keep 56 mm for brand and large-star geometry; adopt a small-bore laser path and accept a different look; dual path (small laser insert inside a larger mechanical cage).

---

## 3. Where the prism and shutter sit in a collimated laser beam

Proposed coaxial order for a compact stack [T study layout]:

1. Laser module(s) at the rear (Thorlabs CPS class, Ø11 mm) [S]
2. Optional beam combiner / dichroic for multi-color [A, custom or Edmund/Thorlabs cubes]
3. Optional AOM or current-modulation blanking (electronics, no wheel) [A]
4. Dove prism in a small carrier on thin-section bearings [T]
5. Facet / scan element or exit lens [A undefined]
6. Intentional diffuser or projection optic if D-15 divergence is kept [A]

Mechanical chopper (spec P08) only helps if blanking must be wavelength-agnostic or if electronic modulation is not trusted. A diode can be gated in microseconds by drive current [A typical diode behavior, not a measured part]. That can replace the chopper for timing B (D-25) if amplitude stays high enough. It does not automatically replace a fail-safe mechanical shutter for US Class 3B/4 touring gear. See section 8.

### 3.1 Facet law on a laser

Spec [S]:

```
phi_radial(t) = Phi0 + 2 * theta(t)
Phi0 = 15 deg
```

At rest (theta = 0): spot at `D tan(15 deg)`. At D = 12 m: 3.215 m off center [C, GT D160]. Same geometry applies to a laser pencil. The difference is spot size on the wall:

```
spot ≈ beam_diameter + 2 D tan(theta_div)
```

With theta_div ≈ 0.2 mrad and D = 12 m: added blur ≈ 4.8 mm [C]. A 4.5 mm near-field beam stays a tight pencil unless you add divergence on purpose.

Azimuth step: Dove doubles rotation, so 12 deg mech -> 24 deg optical [S]. Unchanged by source type.

---

## 4. Blank timing vs laser modulation

| Mode | Dark mechanism | Notes |
| --- | --- | --- |
| Timing A | Blank around theta = 0 while indexer moves 15 ms [S D-07] | Dark duty 26% at 8 Hz to 39% at 11.46 Hz [S FS] |
| Timing B | Step at pattern center (theta = -7.5 deg); may skip blanking if divergence >= 2.4 deg [S D-25, FS] | Laser without added divergence keeps smear as a sharp streak, so Timing B without blanking is worse, not better |
| Electronic gate | Diode off during step | Fast; needs safe default-off; may still want a mechanical shutter for higher classes |
| D-21 continuous + strobe | Steady prism rate, gate the source [S OPEN] | Laser gates cleanly; flicker and brightness tradeoffs from FS still apply |

**Options rather than a pick:** keep mechanical blanking; electronic only; both (electronic for look, mechanical for safety interlock).

Solver blank window at default settings is about 5.4 ms at 8 Hz / 15.6 deg, not the spec's 2.2 ms claim [S D-33 OPEN]. A laser study must not retune that constant to make numbers agree.

---

## 5. Speckle and chromatic issues

### 5.1 Speckle

Coherent illumination on a rough wall or in haze produces speckle. Contrast falls when:

- Temporal averaging (motion of the spot or of the observer)
- Angular diversity (wider beam / diffuser)
- Multiple uncorrelated wavelengths

A multi-wavelength set (spec channels 488 / 638+450 / 577 nm [S]) already helps if those lines are true simultaneous sources. CPS450 + CPS520 + CPS635 are catalog stand-ins for a three-color pencil [S Thorlabs prices/specs 2026-12-08], not a claim that they match the spec wavelengths.

### 5.2 Chromatic path

A Dove in N-BK7 is dispersive. LED broadband through a Dove already has undefined chromatic offsets in the sim (default 0) [S]. Narrow laser lines make discrete color stars. Dichroic combining before the Dove keeps one mechanical rotator for all colors [T]. Combining after needs multiple rotators or scanners.

### 5.3 Eye-safe vs stage-bright

Catalog CPS modules at 4.5 mW are Class 3R on Thorlabs pages [S]. Stage lasers that look bright in haze are often Class 3B or 4 and need FDA/CDRH variance for US light-show use [S FDA]. This study does not pick a power. Options stay open in DECISIONS-NEEDED.md and section 8.

---

## 6. Thermal load

### 6.1 LED path (current package)

150 W COB [S OPT-01] needs a copper sink and airflow. Waste heat is tens to >100 W [A order]. That alone fights a "no wasted space" tube.

### 6.2 Low-power alignment-class diodes

CPS635 at 5 V, order 0.1 A: electrical input about 0.5 W [A from typical CPS drive]. Optical 4.5 mW [S]. Thermal load is small. Packaging can drop the fan and water block for this class.

### 6.3 Touring-bright laser option

If optical output rises to watts, diode banks and TEC/heat sinks return. Volume then tracks heatsink and PSU again. Lumped model sketch:

```
C dT/dt = P_elec * (1 - eta) - h A (T - T_amb)
```

Steady `dT = P_waste / (h A)` [C]. Numbers need a chosen P and sink. Not filled with fake values.

---

## 7. Drive and electronics

Minimum functional set [T study]:

- Beat timing / release (sensor + latch per D-20, or keep pure mechanical)
- Indexer rewind motor
- Laser diode drivers with blanking input
- DMX / RDM interface
- Transit lock and interlocks
- PSU sized to the source class

Volume of a Neutrik XLR pair + PowerCON + a Mean Well brick can exceed the entire compact optical tube [A packaging observation]. A true Apple-like product may move the brick to a remote PSU and keep only a slim head. That is a product decision.

---

## 8. US touring laser products (factual, not advice)

This section is a short source list for Caleb. It is not a safety claim and not a compliance plan.

1. FDA treats entertainment laser projectors as demonstration laser products under 21 CFR 1040.10 / 1040.11(c). Demonstration products are limited to FDA Class IIIa (about 5 mW visible) unless a variance is approved ([FDA Laser Light Shows](https://www.fda.gov/radiation-emitting-products/home-business-and-entertainment-products/laser-light-shows)).
2. For Class IIIb / IV light shows, FDA expects a product report (Form 3632), a laser light show report (Form 3640), and a variance application (Form 3147) before use ([same FDA page](https://www.fda.gov/radiation-emitting-products/home-business-and-entertainment-products/laser-light-shows); [Form 3147 PDF](https://www.fda.gov/media/72256/download)).
3. IEC 60825-1 Class 3R is treated as comparable to FDA Class IIIa in FDA Laser Notice No. 57 discussion of demonstration limits ([FDA Notice 57](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/classification-and-requirements-laser-illuminated-projectors-lips-laser-notice-no-57)).
4. FDA Laser Notice No. 56 discusses conformance with IEC 60825-1 Ed. 3 relative to 21 CFR 1040 ([FDA media PDF](https://www.fda.gov/media/110120/download)).

MPE and NOHD math for a chosen aperture and power live under `explore/laser-compact/tools/laser-safety/` as calculation-only scripts. No classification claim is made for a finished product.

---

## 9. What a laser changes, in one table

| Topic | COB / LED path | Laser path |
| --- | --- | --- |
| Aperture | Large (bore 56 mm, prism 25 mm) [S] | Few mm (5 mm Dove fits) [S Edmund] |
| Collimator | Big asphere / 50 to 75 mm class [S] | Built into CPS module or small lens [S] |
| Heat | ~150 W class [S] | mW to W depending on product class [S/A] |
| Blanking | PWM + mechanical window [S] | Diode gate possible; mechanical may remain for compliance [A] |
| Divergence | Easy to be wide; D-15 asks >= 2.4 deg [T] | Naturally narrow; need optic to widen if D-15 kept |
| Speckle | Low | High unless mitigated |
| Regulation | IEC 62471 risk groups for LEDs [S HDR] | FDA/CDRH laser rules above |
| Pattern look | Soft shafts in haze | Hard pencils unless diffused |

---

## 10. Physics minimum size sketch (scaled study numbers)

Caleb Dec 7, 2026 approved scaling this laser variant. Numbers below are pass 3, not main.

| Block | Minimum scale driver | Study envelope [T/C] |
| --- | --- | --- |
| Laser modules x3 | Catalog OD 11 x 40 mm each [S] | Inside chassis ID; rmax ≈ 13.0 mm [C] |
| Dove + hollow carrier | Prism 5 x 5 x 20.64 mm [S]; OD bearings on carrier [T] | Carrier OD 14 / ID 6.2 x 28 mm; no on-axis shaft |
| Balance / flexure | I about 2.99e-6; leaves 0.127 x 1.2 x 12; f0 about 8.12 Hz [C] | OD 34 / ID 20 x 4 mm [T] |
| Escapement | Scaled wheel OD 6 mm [T] | Side pack inside OD 38 tube |
| Exit optic / window | Placeholder | On-axis stack to window |
| Electronics | Placeholder | Remote brick; outside head volume |

Chassis: OD 38.10 mm x L 110 mm -> V = 1.254e5 mm^3 ≈ 0.125 L [C].

Current tube OD 120 x L 280 -> V = 3.17e6 mm^3 [C]. Ratio about 25:1 [C]. See PACKAGING.md and `scripts/sizing_math.py`.

---

## 11. What stays undefined on purpose

- Output power and laser class for the touring product
- Whether D-15 divergence stays
- Whether a 56 mm identity shell still wraps the small bore
- Facet hardware for a pencil beam (mirrors vs Risley vs nothing beyond Dove)
- Remote vs integral PSU
- Exact McMaster PN for the carrier OD bearings (login wall; study uses 14x20x4 stand-in)

Each of those is listed for Caleb in DECISIONS-NEEDED.md. No silent pick.
