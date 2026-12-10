# BOM: off-the-shelf parts for the compact laser study

Date checked: 2026-12-08. Parts list only. No accounts created, no carts, no purchases.

Pass 3 packaging: chassis is 1.500 in OD tube so the CPS triad fits inside the ID. Carrier is hollow on OD bearings (no on-axis shaft). Older 686 / 6 mm shaft rows below are superseded for this study layout.

Price rules:

- **VERIFIED:** list price and key specs read from the vendor page (or headless browser of that page) on the check date.
- **UNVERIFIED:** part number and/or dimensions confirmed from a public listing or page title, but price could not be read (McMaster login wall in this VM; Grainger pages blocked).

Custom parts that remain unavoidable are listed at the bottom with why.

CAD note: McMaster free CAD downloads were not fetched (login required). The study model uses published catalog dimensions instead.

---

## Optics and lasers

| Ref | Description | Vendor | Part / stock | Qty | Key specs | List price | Checked | URL | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L1 | Collimated laser diode module, red | Thorlabs | CPS635 | 1 | 635 nm typ, 4.5 mW typ, Class 3R on page, beam 4.5 x 1.0 mm at 50.8 mm, housing Ø11.0 x 40.0 mm | $112.82 | 2026-12-08 | https://www.thorlabs.com/item/CPS635 | VERIFIED |
| L2 | Collimated laser diode module, green | Thorlabs | CPS520 | 1 | 520 nm typ, 4.5 mW typ, Class 3R, beam 4.6 x 1.7 mm at 50.8 mm, Ø11.0 x 40 mm | $240.23 | 2026-12-08 | https://www.thorlabs.com/item/CPS520 | VERIFIED |
| L3 | Collimated laser diode module, blue | Thorlabs | CPS450 | 1 | 450 nm typ, 4.5 mW typ, Class 3R, beam 3.2 x 1.0 mm at 50.8 mm, Ø11.0 x 40 mm | $275.81 | 2026-12-08 | https://www.thorlabs.com/item/CPS450 | VERIFIED |
| M1 | Mini kinematic mount for Ø11 mm | Thorlabs | MK11F/M | 3 | 20.0 x 13.3 mm footprint, M3 taps, ±4 deg | $112.16 each | 2026-12-08 | https://www.thorlabs.com/compact-laser-modules-with-phono-jack?pn=CPS635 | VERIFIED |
| A1 | Ø11 mm to SM1 adapter (optional) | Thorlabs | AD11F | 3 | SM1-threaded adapter for Ø11 mm | $36.22 each | 2026-12-08 | same family page | VERIFIED |
| P1 | Dove prism, 5 mm, VIS coated | Edmund Optics | 49-424 | 1 | N-BK7, A 5.00 mm, B 20.64 mm, VIS 0° AR 425-675 nm | $164.00 (qty 1-5) | 2026-12-08 | https://www.edmundoptics.com/p/5mm-vis-0deg-coated-dove-prism/9855/ | VERIFIED |
| D1 | Dichroic longpass, 490 nm class | Thorlabs | DMLP490 | 1 | Study candidate for 450 nm inject @45 deg AOI; transmits 520+635 [T/S] | not captured | 2026-12-08 | https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=3313 | UNVERIFIED; size/mount TBD |
| D2 | Dichroic longpass, 550 nm class | Thorlabs | DMLP550 | 1 | Study candidate for 520 nm inject @45 deg AOI; transmits 635 [T/S] | not captured | 2026-12-08 | https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=3313 | UNVERIFIED; size/mount TBD |
| F1 | Protected fold mirrors (outer doglegs) | Thorlabs | TBD (small protected Al/Ag) | 3 | 45 deg folds at each CPS radius; study plate envelope 7x5x1 mm [T] | not captured | 2026-12-08 | https://www.thorlabs.com/navigation.cfm?guide_id=20 | UNVERIFIED PN/size |
| P1b | Dove prism, 5 mm, uncoated alt | Edmund Optics | 32-998 | 0 (alt) | Same size, uncoated | $148.00 (qty 1-5) | 2026-12-08 | https://www.edmundoptics.com/p/5mm-uncoated-dove-prism/2763/ | VERIFIED |

Stand-in note: CPS450/520/635 are catalog modules near the spec's cyan/magenta/gold idea. They are **not** the spec wavelengths 488 / 638+450 / 577 nm [S spec 3.1].

---

## Mechanical COTS (McMaster listings)

| Ref | Description | Vendor | Part | Qty | Key specs from listing | List price | Checked | URL | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | Carrier OD bearing study 14 x 20 x 4 | McMaster-Carr | TBD | 2 | Pass 3 hollow-carrier journals [T]. Exact McMaster PN not confirmed behind login wall | not captured | 2026-12-08 | https://www.mcmaster.com/products/thin-section-bearings/ | UNVERIFIED PN/price; study stand-in |
| B1old | Thin-section ball bearing trade 686 / 6700 (pass 1-2) | McMaster-Carr | 6656K68 / TBD | 0 | Superseded: pass 3 drops on-axis shaft | not captured | 2026-12-08 | https://www.mcmaster.com/products/thin-section-bearings/ | Kept for traceability |
| T1 | Chassis tube stock 6061-T6 | McMaster-Carr | family 9056K (1.500 in OD x 0.049 wall) | 1 | Pass 3: 1.500 in OD, 0.049 in wall, ID 1.402 in [S listing family]. Exact cut-length SKU TBD | not captured | 2026-12-08 | https://www.mcmaster.com/products/tubing/fabrication~cold-drawn/ | UNVERIFIED price; OD/wall from listing table |
| S1 | On-axis shaft (superseded) | McMaster-Carr | n/a | 0 | Pass 3 uses hollow carrier; beam needs clear bore through Dove | n/a | 2026-12-08 | n/a | Removed from study layout |
| F1 | Ti shim stock for leaves | McMaster-Carr | 5747T31 | 1 | 0.005 in thick, 6 in x 50 in roll; Grade 2 ASTM B265 on listing [S]. Used for t=0.127 mm leaves | not captured | 2026-12-08 | https://www.mcmaster.com/products/titanium-shim-stock/ | UNVERIFIED price; thickness from listing |
| H1 | Socket head cap screw M3 x 8, 316 SS | McMaster-Carr | 92290A113 | 24 | M3 x 0.5 x 8 mm, 316 SS socket head (cited via Blue Robotics McMaster map; confirm on McMaster before buy) | not captured | 2026-12-08 | https://www.mcmaster.com/92290A113/ | UNVERIFIED price; part number secondary-sourced |

Grainger: product pages returned errors from this environment. No Grainger SKU was trusted into the BOM.

---

## Moving-head yoke (pan/tilt)

Added for Caleb's LDI request (motorized moving head). Dims from vendor catalogs; prices unverified unless noted. No carts or purchases.

| Ref | Description | Vendor | Part / stock | Qty | Key specs | List price | Checked | URL | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MT1 | Pan stepper NEMA14 | Moons' | AM14HS50A0-01 | 1 | Holding 0.40 N m, L 55.5 mm, mass about 0.24 kg [S catalog] | price unverified | 2026-12-08 | https://www.moonsindustries.com/c/hybrid-stepper-motors-a0201 | UNVERIFIED price |
| MT2 | Tilt stepper NEMA11 | Moons' | AM11HS5008-01 | 1 | Holding 0.125 N m, L 51 mm, mass about 0.20 kg [S catalog] | price unverified | 2026-12-08 | https://www.moonsindustries.com/c/hybrid-stepper-motors-a0201 | UNVERIFIED price |
| MT3 | Optical encoder option | Moons' | AM-series -E1000D | 2 | 1000 CPR differential A/B/Z [S] | price unverified | 2026-12-08 | https://www.moonsindustries.com/series/am-series-hybrid-stepper-motors-with-encoder-a020404 | UNVERIFIED price |
| SR1 | Capsule slip ring 12x2A | Orbex | 312M2-1200 | 1 | OD 12.4 mm, L 19.5 mm, 12 circuits x 2 A [S] | price unverified | 2026-12-08 | https://orbexgroup.com/product/300-series-miniature-slip-rings-312m2-1200/ | UNVERIFIED price |
| SR1b | Capsule slip ring alt | SenRing | SNM012A-12 | 0 (alt) | OD 12.5 mm, L 25 mm, 12 x 2 A [S datasheet] | about 32 GBP on one reseller; treat unverified | 2026-12-08 | https://bluerobotics.com/wp-content/uploads/2024/09/SLIP-RING-SNM012A-08-DATASHEET.pdf | UNVERIFIED price |
| TB1 | GT2 timing belt 6 mm | McMaster-Carr | GT2 6 mm family | 2 | Cut length to pan/tilt center distance [T] | not captured | 2026-12-08 | https://www.mcmaster.com/products/timing-belts/ | UNVERIFIED PN/price |
| TP1 | GT2 pulley 16T / 80T | McMaster-Carr | GT2 pulley family | 4 | 16T motor + 80T load per axis [T] | not captured | 2026-12-08 | https://www.mcmaster.com/products/timing-belt-pulleys/ | UNVERIFIED PN/price |
| DR1 | Microstep driver | Moons' | SR2/SR4 class (or TMC2209 lab stand-in) | 2 | Match motor current; stall detect with encoder [T/S] | price unverified | 2026-12-08 | https://www.moonsindustries.com/ | UNVERIFIED PN/price |
| HS1 | Pan home slot sensor | Omron | EE-SX672A | 1 | Photomicrosensor, under deck [S] | price unverified | 2026-12-10 | https://www.ia.omron.com/product/item/ee_sx672a/ | UNVERIFIED price |
| HS2 | Tilt home slot sensor | Omron | EE-SX672A | 1 | Photomicrosensor, outboard drive arm [S] | price unverified | 2026-12-10 | https://www.ia.omron.com/product/item/ee_sx672a/ | UNVERIFIED price |
| IMU1 | 6-axis IMU | ST / Adafruit | LSM6DSO / LSM6DSOX breakout 4517 | 1 | Under base; hang / pitch-roll sense [S] | about 15 USD breakout list; unverified | 2026-12-10 | https://www.st.com/en/mems-and-sensors/lsm6dso.html ; https://www.adafruit.com/product/4517 | UNVERIFIED price |

Yoke plates, pan column, and tilt shafts are cut from catalog Al plate / precision shaft stock (McMaster) but final machining is custom.

---

## Custom parts still unavoidable

| Custom | Why COTS fails |
| --- | --- |
| Crossed-flexure balance cage | Geometry, bore clearance, and stress targets are fixture-specific. Shim stock can supply blank material only. |
| Escape wheel + pallet fork | 15-tooth club tooth geometry and jewel slots are horological customs. |
| Dove carrier / index ring | Must match the chosen bore and indexer notches. |
| Chassis bulkheads / yoke interface | Depend on D-N1 bore decision and hanging hardware. |
| Moving-head yoke weldment / machine plate | Arm spacing and tilt-CM geometry are fixture-specific; plate stock is COTS. |
| Remontoire ribbon cartridge | Sized to D-12 torque; Nivaflex strip is purchased, the cartridge is custom. |
| Controller PCB | DMX + laser diode drivers + pan/tilt + interlocks are application-specific. |

---

## Cost snapshot (VERIFIED lines only)

Sum of one each L1+L2+L3 + one P1 + three MK11F/M:

```
112.82 + 240.23 + 275.81 + 164.00 + 3*112.16 = 1129.34 USD [C from verified list prices]
```

That is optics/mounts only. It excludes tube, bearings, screws, custom machining, PSU, and connectors.

---

## CSV

Machine-readable copy: `BOM.csv` in this folder.
