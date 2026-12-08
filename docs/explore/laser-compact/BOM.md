# BOM: off-the-shelf parts for the compact laser study

Date checked: 2026-12-08. Parts list only. No accounts created, no carts, no purchases.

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
| P1b | Dove prism, 5 mm, uncoated alt | Edmund Optics | 32-998 | 0 (alt) | Same size, uncoated | $148.00 (qty 1-5) | 2026-12-08 | https://www.edmundoptics.com/p/5mm-uncoated-dove-prism/2763/ | VERIFIED |

Stand-in note: CPS450/520/635 are catalog modules near the spec's cyan/magenta/gold idea. They are **not** the spec wavelengths 488 / 638+450 / 577 nm [S spec 3.1].

---

## Mechanical COTS (McMaster listings)

| Ref | Description | Vendor | Part | Qty | Key specs from listing | List price | Checked | URL | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | Thin-section ball bearing, open steel | McMaster-Carr | 6656K68 | 2 | Trade 6700, 10 mm bore, 15 mm OD, 3 mm W, ABEC 1, 190 lb dyn radial, 15,000 rpm (from McMaster category table via search index) | not captured | 2026-12-08 | https://www.mcmaster.com/6656K68/ | UNVERIFIED price (login wall); dims from public listing |
| B1s | Thin-section ball bearing, 440C SS alt | McMaster-Carr | 6656K69 | 0 (alt) | Same 10 x 15 x 3 trade 6700 stainless row on listing | not captured | 2026-12-08 | https://www.mcmaster.com/6656K69/ | UNVERIFIED (page gated) |
| T1 | Optical insert tube stock 6061-T6 | McMaster-Carr | 9056K89 | 1 | Multipurpose 6061 round tube, 1.000 in OD, 0.930 in ID, 0.035 in wall, cold drawn, ASTM B210 (listing table) | not captured | 2026-12-08 | https://www.mcmaster.com/products/tubing/fabrication~cold-drawn/ | UNVERIFIED price; dims VERIFIED from listing table |
| S1 | Hardened precision shaft 10 mm | McMaster-Carr | 6112K101 | 1 | 10 mm dia, 200 mm long, Rockwell C59, tol -0.009 to 0 mm (listing). Cut to journals [T] | not captured | 2026-12-08 | https://www.mcmaster.com/products/shafts/hardness~rockwell-c59/ | UNVERIFIED price; dims from listing |
| F1 | Ti shim stock for prototype leaves | McMaster-Carr | 5747T35 | 1 | 0.01 in thick, 6 in x 50 in roll; page title confirms size. Listing text describes Grade 2 Ti ASTM B265 | not captured | 2026-12-08 | https://www.mcmaster.com/5747T35/ | UNVERIFIED price; size from page title / listing |
| H1 | Socket head cap screw M3 x 8, 316 SS | McMaster-Carr | 92290A113 | 24 | M3 x 0.5 x 8 mm, 316 SS socket head (cited via Blue Robotics McMaster map; confirm on McMaster before buy) | not captured | 2026-12-08 | https://www.mcmaster.com/92290A113/ | UNVERIFIED price; part number secondary-sourced |

Grainger: product pages returned errors from this environment. No Grainger SKU was trusted into the BOM.

---

## Custom parts still unavoidable

| Custom | Why COTS fails |
| --- | --- |
| Crossed-flexure balance cage | Geometry, bore clearance, and stress targets are fixture-specific. Shim stock can supply blank material only. |
| Escape wheel + pallet fork | 15-tooth club tooth geometry and jewel slots are horological customs. |
| Dove carrier / index ring | Must match the chosen bore and indexer notches. |
| Chassis bulkheads / yoke interface | Depend on D-N1 bore decision and hanging hardware. |
| Remontoire ribbon cartridge | Sized to D-12 torque; Nivaflex strip is purchased, the cartridge is custom. |
| Controller PCB | DMX + laser diode drivers + interlocks are application-specific. |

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
