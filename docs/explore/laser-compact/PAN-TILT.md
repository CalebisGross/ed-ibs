# PAN-TILT: yoke design for the compact laser head

Exploration on `explore/laser-compact`. Geometry and numbers here are **modeled / predicted**, not measured. No laser or hardware safety claim. No EscapementSolver constants were changed.

Head under study: OD 38.1 mm x L 110 mm, clear bore 6 mm, hollow Dove carrier [C pass 3].

Disturbance math: `explore/laser-compact/scripts/mover_oscillator_disturbance.py` and `models/generated/mover_disturbance.json`.

---

## 1. Goals

- Full pan/tilt moving head around the existing compact laser head.
- Catalog motors, belts/gears, bearings, and slip ring (McMaster / Moons / Orbex or SenRing class).
- Tilt axis through the head center of mass as closely as packaging allows [T].
- Keep disturbance to the escapement oscillator inside a stated study budget, or declare conflict [C].

---

## 2. Ranges and speed

| Axis | Target range | Reasoning |
| --- | --- | --- |
| Pan | 540 deg | Typical entertainment mover continuous-ish pan with soft limits inside hard stops [T, industry norm] |
| Tilt | 270 deg | Typical mover tilt; enough for floor-to-ceiling from a truss hang [T] |

Predicted motion under the oscillator accel budget (section 5):

| Quantity | Value | Tag |
| --- | --- | --- |
| Max angular accel | about 1300 deg/s^2 (22.7 rad/s^2) | [C] for 0.5 deg oscillator bias budget |
| Peak speed (0.35 s accel) | about 456 deg/s | [C] |
| 540 deg pan time (trap) | about 1.53 s | [C] |
| 270 deg tilt time (trap) | about 0.94 s | [C] |

Spectral content near f0 (8.12 Hz) should stay far below that peak accel: study limit about 16 deg/s^2 at f0 if Q~40 [C/A]. Use S-curve / multi-second ramps for show looks that dwell near the oscillator band.

Faster "rock show" mover profiles (thousands of deg/s^2) conflict with the oscillator budget. That is a product decision (D-N12), not a silent retune.

---

## 3. Motors, reduction, drivers

### 3.1 Selection (catalog)

| Role | Part | Key specs | URL | Price | Checked |
| --- | --- | --- | --- | --- | --- |
| Pan motor | Moons AM14HS50A0-01 NEMA14 | Holding 0.40 N m, L 55.5 mm, 1.0 A/phase class, mass about 0.24 kg [S catalog] | https://www.moonsindustries.com/c/hybrid-stepper-motors-a0201 | price unverified | 2026-12-08 |
| Tilt motor | Moons AM11HS5008-01 NEMA11 | Holding 0.125 N m, L 51 mm, mass about 0.20 kg [S catalog] | same family / AM series PDF | price unverified | 2026-12-08 |
| Optional encoder | Moons AM-series -E1000D optical encoder | 1000 CPR, differential A/B/Z [S Moons AM encoder series] | https://www.moonsindustries.com/series/am-series-hybrid-stepper-motors-with-encoder-a020404 | price unverified | 2026-12-08 |
| Driver (x2) | Moons SR2 / SR4 class microstep drive, or TMC2209 module as lab stand-in | Match motor current; closed-loop stall detect when used with Moons encoder [T/S] | Moons drive pages | price unverified | 2026-12-08 |

Steppers (not BLDC) for this pass: simpler absolute-home + open-loop microstepping with encoder following-error blanking [T]. BLDC + FOC remains an option if continuous high-speed pans are required later.

### 3.2 Reduction

| Axis | Reduction | Hardware | Why |
| --- | --- | --- | --- |
| Pan | 5:1 belt | GT2 6 mm belt + 16T motor / 80T pan pulley [T McMaster belt family] | Quieter than gears; 0.40 N m * 5 ≈ 2.0 N m at pan (ignore efficiency) [C] |
| Tilt | 5:1 belt | GT2 6 mm, 16T / 80T on tilt shaft [T] | 0.125 N m * 5 ≈ 0.63 N m at tilt [C] |

McMaster GT2 belts / pulleys: use timing-belt family listings (exact length cut to center distance in CAD) [S McMaster timing belts]. PN TBD at cut length; dims modeled as 6 mm wide GT2 [T].

Holding torque at the axes is predicted above mover friction + residual unbalance for the accel budget [A]. Not a measured torque margin.

---

## 4. Yoke layout

```
          tilt motor (NEMA11)
               |
        +------+------+  yoke bridge
        |             |
     tilt shaft    tilt shaft   (through head CM)
        |             |
        +----HEAD-----+   OD 38.1 x 110
        |             |
        +------+------+
               |
          pan tube + slip ring
               |
          pan pulley / belt
               |
          pan motor (NEMA14) in base
               |
          base plate / clamp
```

- Yoke inside width: 120 mm (head 38.1 + clearance + shaft bosses) [T]
- Yoke arm height: 130 mm so tilt 270 deg clears the base [T]
- Base footprint: 160 x 160 mm plate, 10 mm thick Al [T]
- Pan bearing: thin-section or 6808-class in base (catalog trade; PN TBD) [T]
- Tilt bearings: two flanged ball bearings in the arms, shaft through head CM [T]

Tilt-about-CM: place the head so its predicted COM (about mid-length of the 110 mm tube) sits on the tilt axis. Residual COM offset budget 5 mm [A] for disturbance math.

---

## 5. Oscillator interaction (important)

Study oscillator: I ≈ 2.99e-6 kg m^2, K ≈ 7.78e-3 N m/rad, f0 ≈ 8.12 Hz [C sizing.json].

`EscapementSolver` integrates `I θ'' + c θ' + K θ = τ_esc` only. It has no gravity, pan, or tilt terms [S sim/src/physics/EscapementSolver.ts].

### 5.1 Inertial bias

Assume a disturbance torque on the oscillator axis `τ_d = I * α_coupled` [A]. Equilibrium shift `θ_bias = τ_d / K`.

Study budget: `|θ_bias| ≤ 0.5 deg` [T].

Then `α_max = θ_bias * K / I ≈ 22.7 rad/s^2 ≈ 1300 deg/s^2` [C].

### 5.2 Gravity reorientation and 0.25 mm shift

Locked target D-37: any orientation and ≤ 0.25 mm gravity-only radial center shift [S]. Already OPEN on main.

A moving head changes the gravity vector continuously in the head frame. A 0.5 mm residual COM on the balance ring already predicts about 0.55 deg gravity bias at this K [C disturbance script], which exceeds the 0.5 deg study bias budget. Inertial bearing load at α_max with 5 mm head COM residual is only about 0.012 g [C], so **static gravity / compliance dominates** over motion inertia for the radial-shift story. FEA is still required; this script does not compute 0.25 mm.

**Conflict (plain language):** Moving-head motion conflicts with treating D-37 as a static hang checklist. It does not require retuning EscapementSolver. Decide in DECISIONS-NEEDED D-N12 whether to (1) keep D-37 and restrict move rates / orientations, (2) relax D-37 for this SKU, or (3) drop moving-head for the escapement product.

### 5.3 Resonant pump

If the accel spectrum near 8.12 Hz is large, amplitude can grow by about Q. With Q≈40 [A], keep α spectral density at f0 below about 16 deg/s^2 [C]. Prefer multi-second artistic moves, not square accel.

### 5.4 Design mitigations (not safety claims)

- Enforce α_max in the motion planner.
- S-curve profiles; avoid dwell of periodic motion at f0.
- Blank beam (DMX blackout-on-move) during coarse slews [T].
- Absolute encoders + following-error blank.
- Balance the head on the tilt axis.

---

## 6. Slip ring vs cable wrap

| Option | Pros | Cons | Study pick |
| --- | --- | --- | --- |
| Capsule slip ring on pan | Unlimited pan; catalog OD 12.4 to 22 mm | Contact noise; current per ring limited | **Pick** |
| Cable wrap | Cheap, low noise | Pan range limited; fatigue | Reject for 540 deg |

Catalog candidates [S]:

- Orbex 312M2-1200: 12 circuits x 2 A, OD 12.4 mm, L 19.5 mm, https://orbexgroup.com/product/300-series-miniature-slip-rings-312m2-1200/ (price unverified, 2026-12-08)
- SenRing SNM012A-12: 12 x 2 A, OD 12.5 mm, L 25 mm, datasheet via Blue Robotics / SenRing (retail about 32 GBP on one reseller page; treat as unverified, 2026-12-08)

Circuit budget (predicted): 3x laser anode/return (or shared return), 5 V logic, RS-485/DMX stub or CAN to head, tilt motor phases if tilt drive lives in head (prefer tilt drive in yoke/base to save rings) [T]. Put both motor drivers in the base; only pass diode power + sense + interlock through the ring [T].

---

## 7. Mass and volume

| Item | Predicted | Tag |
| --- | --- | --- |
| Bare head exterior volume | 0.125 L | [C pass 3] |
| Bare head mass | about 0.55 kg | [A] |
| Yoke + base + motors | about 0.85 kg | [A] |
| Full mover mass | about 1.4 kg | [A] |
| Mover upright CAD height | about 180 mm (base + column + yoke + head) | [C from moving_head_yoke.py] |
| Mover swing envelope (budget) | 160 x 160 x 280 mm | [T] includes tilt clearances |
| Mover swing envelope volume | 7.17 L | [C] |
| Envelope vs current tube 3.17 L | larger envelope, much lighter optics head | [C] |

The product envelope is dominated by yoke swing clearances, not the 0.125 L head. The CadQuery export is the upright pose.

---

## 8. DMX (virtual map proposal)

Existing app: four virtual faders (torque, curb, brake, intensity) [S requirements-matrix]. Analysis also has a 15-channel proposal [S item7]. This explore adds mover channels as docs only (no DMX hardware in repo):

| Ch | Name | Notes |
| --- | --- | --- |
| 1 | Torque / amplitude | existing |
| 2 | Curb | existing |
| 3 | Brake | existing |
| 4 | Intensity / blank depth | existing |
| 5 | Pan | 0..540 deg mapped |
| 6 | Pan fine | 16-bit fine |
| 7 | Tilt | 0..270 deg mapped |
| 8 | Tilt fine | 16-bit fine |
| 9 | Move speed / accel scale | scales within α_max |
| 10 | Zone / blackout-on-move | 0 = track, high = blank diodes while moving |

Personality is virtual only. No RDM implementation here.

---

## 9. CAD / renders

- Model: `explore/laser-compact/models/moving_head_yoke.py` (CadQuery) builds base, yoke, motors, slip ring, and mates the existing head envelope.
- Clash: `scripts/clearance_check.py` extended for mover parts.
- Renders: `renders/05_mover_hero.png`, `06_mover_drive_cutaway.png`, `07_mover_scale_compare.png`, plus fixed explode framing for `02_exploded.png`.

---

## 10. Unverified

- All motor/driver/slip-ring prices.
- Exact Moons SKU suffixes and McMaster belt cut lengths.
- Real CM of the pass-3 head (tilt-about-CM is a packaging target).
- Bearing PNs for pan/tilt.
- Any variance, interlock, or MPE calculation for a moving laser head.
- Oscillator Q and true coupled inertia about pan/tilt.
