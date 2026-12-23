# Unified Device Engineering Report (baseline-cob-56 and compact-laser-38)

Status: Theoretical calculations `[C]`, targets/assumptions `[T]`, and cited sources `[S]` only. Nothing in this report is hardware-validated, machine-ready CAD, or safety-certified. No validated-hardware claims are made. All OPEN decisions (`D-21`, `D-26`, `D-30`, `D-31`, `D-33`..`D-37`, `D-39`, and `D-N1`..`D-N18`) remain OPEN for Caleb Gross.

## 1. Architecture Summary

A single declarative, versioned configuration schema (`DeviceSpec`, schema version `1.0.0` `[T]`) in `hardware/engine/` drives four coupled deliverables without duplicating magic constants:

1. **Multi-physics sizing kernel** (`hardware/engine/ed_ibs_engine/`): analytical beam theory, headless CalculiX C3D20R 3D FEA and `scikit-fem` 2D cross-check, RK4 `EscapementSolver` parity wrapper, remontoire/indexer/D-30 lash-vs-windup budgets, optical etendue/Sellmeier/Optiland checks, and a deterministic conflict auditor covering `D-01`..`D-43` and `D-N1`..`D-N18`.
2. **Parametric CAD and DFM pipeline** (`hardware/cad/ed_ibs_cad/`): CadQuery `2.8.0` `[S]` OCCT B-Rep cut parts (`ED-10`, `ED-02`, `ED-03`), full baseline assemblies for both D-39 options, compact laser head and Run 6 moving-head yoke with exact OCCT swept-clearance gating, pinned SolidCraft `v0.69.0` `[S]` `ED-10` parity pilot, structured BOMs, and OSH Cut / SendCutSend DFM pre-flight screening.
3. **Formal statecharts and firmware specs** (`docs/statecharts/`, `firmware/`): five TLC-verified hold-only TLA+ models and Markdown-only controller/timing/DMX/interlock architecture specs (zero hardware-driving code).
4. **Pure TypeScript artifacts** (`sim/src/engineering/`, `sim/src/stageAware/`): typed read-only snapshot consumed by Vitest alongside the `stageAware` geometry/IK/keep-out module. `sim/src/stageAware/` is the TypeScript reference for `dmx_stage_interlock.tla` and the firmware keep-out specs (D-N16/D-N17 OPEN). It is covered by `sim/tests/stageAware.test.ts` and is not wired into the Stage viewer (zero UI/3D Stage viewer edits).

## 2. Flexure and Structural Solver Results

All values in this section are `[C]` solver outputs compared against `[T]` targets and `[S]` material properties.

| Configuration | Case | Length (mm) `[T]`/`[C]` | Stress at amp (MPa) `[C]` | Allowable (MPa) `[T]`/`[S]` | Radial sag (mm) `[C]` | Axial sag (mm) `[C]` | 3D Hub K FEA / Analytic (N*m/rad) `[C]` | Mode 1 FEA / Analytic (Hz) `[C]` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline-cob-56` | Ti-6Al-4V `L0` | 18.0 | 248.71 (linear) | 510.0 | 0.000044 | 0.000617 | 6.025 / 5.708 | 59.05 / 57.54 |
| `baseline-cob-56` | Ti-6Al-4V `L_stress` | 8.778 | 510.00 (floor) | 510.0 | 0.000020 | 0.000093 | 40.34 / 37.21 | 152.88 / 146.90 |
| `baseline-cob-56` | Ti-6Al-4V `L_short_spec` | 8.500 | 526.68 (exceeds) | 510.0 | 0.000019 | 0.000086 | 44.09 / 40.62 | 159.82 / 153.48 |
| `compact-laser-38` | Ti-6Al-4V `L0` (0.127 mm) | 12.0 | see JSON | 510.0 | see JSON | 0.002660 (total) | 0.1801 / 0.1738 | 39.08 / 38.40 |
| `compact-laser-38` | Ti-6Al-4V `L_short` (0.127 mm) | 8.0 | see JSON | 510.0 | see JSON | 0.000815 (total) | 0.4612 / 0.4408 | 62.54 / 61.15 |
| `compact-laser-38` | Grade 2 shim `L0` (0.127 mm) | 12.0 | 174.55 | 275.0 | see JSON | 0.002888 (total) | 0.1659 / 0.1601 | 37.51 / 36.86 |
| `compact-laser-38` | Grade 2 shim `L_short` (0.127 mm) | 8.0 | see JSON | 275.0 | see JSON | 0.000885 (total) | 0.4248 / 0.4060 | 60.02 / 58.69 |

Key structural observations:

- Baseline `L = 8.5 mm` `[T]` exceeds the `510 MPa` `[T]` ceiling (`526.68 MPa` `[C]`); the analytical stress floor sits at `L = 8.778 mm` `[C]`.
- The `scikit-fem` 2D plane-stress TriP2 cross-check at baseline `L0 = 18.0 mm` `[T]` yields `K = 0.11060 N*m/rad` `[C]` vs analytical `0.11040 N*m/rad` `[C]` (`0.18%` `[C]` relative difference).
- Four clamped-clamped radial spokes attached to a rigid inner ring exhibit geometric hub stiffening of `51.7x` at `L0` `[C]` (`164.4x` at `L_stress` `[C]`) relative to the pure-bending crossed-flexure pivot formula. Linear FEA gravity sag is well below the `0.25 mm` `[T]` D-37 target on the idealized 4-blade mesh only; this excludes bearing play, housing compliance, bolt/clamp flexibility, and buckling, so **D-37 remains OPEN**.
- Compact `0.127 mm` `[S]` Grade 2 Ti shim leaves (D-N4 OPEN) stay below the `275 MPa` `[S]` yield reference at `L = 12.0 mm` (`174.55 MPa` `[C]`) and `L = 14.0 mm` (`149.62 MPa` `[C]`), but fatigue endurance limits are lower than static yield.

## 3. Escapement, Remontoire, Indexer, D-30, and Mover Disturbance

All numerical results below are `[C]` calculations except cited catalog limits `[S]` and design targets `[T]`.

- **Baseline RK4 parity**: `dt = 0.00025 s` `[T]`, `f0 = 8.0014 Hz` `[C]`, measured driven frequency `8.0014 Hz` `[C]`, `32` valid beats in `2 s` `[C]`, undriven harmonic blank `4.652 ms` `[C]` vs `2.2 ms` `[S]` source claim, and `15 s` decay amplitude ratio `0.3436` `[C]` (exact linear `0.3405` `[C]`, leaving `6.08 deg` `[C]` swing at `15 s`).
- **Remontoire budget**: working nominal peak `2.83e-3 N*m` `[C]` and clutch slip `4.25e-3 N*m` `[C]` vs blueprint `0.12 N*m` `[S]` (`42.4x` ratio `[C]`).
- **Spring-swing indexer (light carrier, D-07/D-20/D-22)**: `K = 12.475 N*m/rad` `[C]`, peak cocked torque `1.031 N*m` `[C]`, latch load `25.79 N` `[C]`, step time `14.11` to `15.00 ms` `[C]`, and dark fraction `26.1%` to `39.4%` `[C]`.
- **D-30 anti-backlash and elastic-windup separation** at `1.0 N*m` `[T]` reverse catch torque vs `0.1 deg` `[T]` cock-hold target (**D-30 remains OPEN**; no candidate is selected). Torsional stiffnesses `260 / 1800 / 600 / 1400 N*m/rad` are `[T]` planning assumptions, not vendor datasheet values. Each row reports both single-sided total and full-reversal swing. A single-sided figure below `0.1 deg` is not a D-30 pick.

| Candidate drive `[S]`/`[T]` | Total / Downstream ratio `[S]`/`[T]` | K torsional (N*m/rad) `[T]` | No-load lash (deg) `[C]` | Elastic windup (deg) `[C]` | Single-sided total (deg) `[C]` | Full reversal (deg) `[C]` | Dominant error `[C]` | Single-sided <= 0.1 deg? `[C]` | Full reversal <= 0.1 deg? `[C]` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GPX 22 HP 3-stage 150:1 (direct) | 150 / 1 | 260 | 1.200 | 0.220 | 1.420 | 2.841 | `no_load_lash` | No | No |
| GPX 22 HP 3-stage 186:1 (direct) | 186 / 1 | 260 | 1.200 | 0.220 | 1.420 | 2.841 | `no_load_lash` | No | No |
| GPX 22 5.3:1 + CSF-8-30 | 159 / 30 | 1800 | 0.057 | 0.032 | 0.088 | 0.177 | `no_load_lash` | Yes | No |
| Direct CSF-5-100 | 100 / 100 | 600 | 0.033 | 0.095 | 0.129 | 0.258 | `elastic_windup` | No | No |
| GPX 22 16:1 + 12:1 scissor | 192 / 12 | 1400 | 0.098 | 0.041 | 0.138 | 0.277 | `no_load_lash` | No | No |

- **Compact mover disturbance (D-N14 OPEN)**: total mass `0.847 kg` `[C]` (`0.327 kg` head `[C]`, `0.520 kg` yoke/base `[T]`), CM `40.91 mm` from rear `[C]`, max acceleration `1303.6 deg/s^2` `[C]`, pan `540 deg` slew `1.53 s` `[C]`, tilt `270 deg` slew `0.94 s` `[C]`, swept envelope above clamp `3.57 L` `[C]` (`4.81 L` including pan motor `[C]`), and gravity bias `0.554 deg` `[C]` slightly exceeding the `0.5 deg` `[T]` study budget.

## 4. Optical and Radiometric Results

All computed figures below are `[C]` except source specifications `[S]` and design targets `[T]`.

- **Baseline COB etendue and beam vignetting**: `22 mm` `[S]` LES yields Lambertian etendue `1194.2 mm^2*sr` `[C]`, imposing minimum output full divergence `8.39 deg` (`146.4 mrad` `[C]`, half-angle `73.2 mrad` `[C]`), `292.8x` above the `< 0.25 mrad` `[S]` claim. A `75 mm` `[S]` beam entering a `25 mm` `[S]` Dove aperture loses `88.9%` `[C]` of its cross-sectional area.
- **D-31 Dove prism sizing (25x25 mm aperture `[S]`, D-31 OPEN)**: diagonal `35.36 mm` `[C]` fits the working `56 mm` `[T]` bore (`10.32 mm` radial clearance `[C]`) but interferes with the blueprint `28.2 mm` `[S]` seat (`-3.58 mm` clearance `[C]`). Optimal `587.6 nm` N-BK7 length is `105.70 mm` `[C]`, closely matched by Edmund `#49-429` (`105.68 mm` `[S]`, exit offset `-0.004 mm` `[C]`) vs `#45-403` (`103.18 mm` `[S]`, exit offset `-0.40 mm` at `450 nm` `[C]`).
- **Compact laser volume and prism carrier finding**: head volume `0.1254 L` `[C]` vs baseline `3.1667 L` `[C]` (`25.25x` volume reduction `[C]`). Note that a `5x5 mm` `[S]` Dove prism has diagonal `7.071 mm` `[C]`, which exceeds a `6.2 mm` `[T]` round carrier ID (`-0.54 mm` clearance vs `6.0 mm` bore `[C]`); the CAD model resolves this using an internal `5.15x5.15 mm` `[T]` square pocket inside a `14 mm` `[T]` OD carrier.
- **Teaching/calculation-only IEC 60825-1 MPE/NOHD**: for `13.5 mW` `[C]` combined RGB diodes (`3 x 4.5 mW` `[S]`) at `1 mrad` `[T]` pencil divergence, the thermal-formula calculation gives `0.25 s` NOHD `25.99 m` `[C]` and `10 s` NOHD `41.21 m` `[C]`. This is NOT laser safety classification or FDA/CDRH variance approval.

## 5. Automated Spec-Conflict Audit

`python -m ed_ibs_engine.cli all` emitted `hardware/engine/generated/conflict-audit.json` and `conflict-audit.md` (freshness verified non-destructively in CI via `python -m ed_ibs_engine.cli audit --check-freshness`) with:

- `43` baseline decisions tracked (`10` OPEN: `D-21`, `D-26`, `D-30`, `D-31`, `D-33`..`D-37`, `D-39`) `[C]`.
- `18` compact decisions tracked (all `18` OPEN: `D-N1`..`D-N18`) `[C]`. These IDs track issue `#21` / `explore/laser-compact` and are not yet on `main`. Baseline `D-01`..`D-43` are the IDs cross-checked against the repo Decision index.
- `45` total findings (`17` conflicts, `28` open decisions) `[C]`. Zero OPEN decisions were flipped.

## 6. Parametric CAD, SolidCraft ED-10 Parity, and DFM Gates

Design files only; NOT machine-ready, validated, or certified. `hardware/cad/generated/` is gitignored and built on demand / uploaded as the `hardware-cad-artifacts` CI artifact (`hardware-cad` job).

| Gate | Scope | Result `[C]` | Key metric `[C]` |
| --- | --- | --- | --- |
| Baseline interference (`round_od120_wall10`) | `210` pairs (`21` parts) | Pass (`0` clashes) | All `21` baseline parts checked; fail-closed OCCT check |
| Baseline interference (`square_150x150`) | `210` pairs (`21` parts) | Pass (`0` clashes) | All `21` baseline parts checked; fail-closed OCCT check |
| Compact mover swept clearance | `540 deg` pan / `270 deg` tilt, `3.0 mm` `[T]` gate | Pass (`0` static clashes) | Tilt min `6.205 mm`, pan min `20.0 mm`; fail-closed OCCT check |
| SolidCraft `v0.69.0` `[S]` `ED-10` side arm parity | CadQuery vs SolidCraft STEP AP242 + DXF | Pass | `45704.5011 mm^3`, rel err `2.87e-15`, sym diff `0.0 mm^3`, holes & DXF match |
| SolidCraft `v0.69.0` `[S]` `ED-10` top block parity | CadQuery vs SolidCraft STEP AP242 + DXF | Pass | `176902.4518 mm^3`, rel err `1.15e-15`, sym diff `0.0 mm^3`, holes & DXF match |
| OSH Cut / SendCutSend DFM pre-flight | `9` cut plates (OCCT B-Rep measured) | Pass (`9/9`) | Thickness, rotation-invariant min hole/slot width (Feret / narrowest neck or channel), and min web measured from B-Rep solids. Plate holes below `1.0 * t` (ED-02 `3.0 mm` holes in `12 mm` plate) are flagged for post-cut drilling/reaming under the documented `max(2.0 mm, 0.25 * t)` finished-size floor `[T]`. |

## 7. Formal Statecharts (Hold-Only TLC)

All five models checked via `bash scripts/check-statecharts.sh` (tla2tools `1.7.4` `[S]`) with zero invariant violations `[C]`:

- `escapement.tla`: `74` distinct states `[C]` (unchanged baseline).
- `simrun.tla`: `320` distinct states `[C]` (unchanged baseline).
- `indexer_remontoire.tla`: `41` distinct states `[C]`.
- `power_cut_blanking.tla`: `30` distinct states `[C]`.
- `dmx_stage_interlock.tla`: `800` distinct states `[C]`.

## 8. Not Claimed

This work does NOT claim experimental validation, hardware-validated results, a `0.25 mm` `[T]` gravity-shift pass, `510 MPa` `[T]` fatigue endurance certification, dead-center pinspot behavior, machine-ready CAD, functional safety rating, or IEC 60825-1 / FDA CDRH laser safety certification. Caleb Gross owns all decision changes and merges.
