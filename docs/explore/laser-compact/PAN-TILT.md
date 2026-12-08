# PAN-TILT: compact yoke for the laser head (Run 6)

Exploration on `explore/laser-compact`. Geometry and numbers here are **modeled / predicted**, not measured. No laser or hardware safety claim. No EscapementSolver constants were changed.

Head under study: OD 38.1 mm x L 110 mm, clear bore 6 mm, hollow Dove carrier [C pass 3].

Scripts: `moving_head_yoke.py`, `mover_clearance_check.py` (static + swept), `mover_oscillator_disturbance.py`.

---

## 1. Goals

- Full pan/tilt around the compact laser head.
- Catalog motors, belts, bearings, slip ring.
- Tilt axis through the **predicted** head CM (lumped packaging masses) [C/A].
- No wasted envelope: pan motor inside base footprint, tilt motor on an arm face, fork just clears the head.
- Swept-volume gate: min clearance >= 3 mm margin [T].
- Keep oscillator disturbance inside a stated **study** budget, or declare conflict [C].

---

## 2. Why Run 5 was wrong (and what changed)

| Run 5 problem | Run 6 fix |
| --- | --- |
| Pan NEMA14 on the deck under the rotating yoke (540 deg hit) | Pan motor **under** the fixed base plate, inside XY footprint |
| Bridge only ~52 mm under tilt axis; head corner sweep needs more | Bridge clearance = worst **270 deg** corner drop + 3 mm (~65.3 mm) [C] |
| 160 mm plate, 120 mm fork, 7.17 L envelope | 100 mm plate, 52 mm inside fork, sweep-limited XY |
| Static-only clash check | Discrete tilt (±135 deg / 5 deg) and pan (360 / 10 deg) sweeps |

---

## 3. Ranges and speed

| Axis | Target range | Reasoning |
| --- | --- | --- |
| Pan | 540 deg | Typical entertainment mover soft limits inside hard stops [T] |
| Tilt | 270 deg (±135) | Floor-to-ceiling from a truss hang [T] |

Predicted motion under the **study** accel budget (0.5 deg oscillator bias assumption, not a locked target):

| Quantity | Value | Tag |
| --- | --- | --- |
| Max angular accel | about 1300 deg/s^2 (22.7 rad/s^2) | [C] for 0.5 deg **study** bias |
| Peak speed (0.35 s accel) | about 456 deg/s | [C] |
| 540 deg pan time | about 1.53 s | [C] |
| 270 deg tilt time | about 0.94 s | [C] |

Spectral content near f0 (8.12 Hz): study limit about 16 deg/s^2 at f0 if Q~40 [C/A].

---

## 4. Motors, reduction, drivers

| Role | Part | Key specs | URL | Price | Checked |
| --- | --- | --- | --- | --- | --- |
| Pan motor | Moons AM14HS50A0-01 NEMA14 | Holding 0.40 N m, L 55.5 mm [S] | https://www.moonsindustries.com/c/hybrid-stepper-motors-a0201 | price unverified | 2026-12-08 |
| Tilt motor | Moons AM11HS5008-01 NEMA11 | Holding 0.125 N m, L 51 mm [S] | same family | price unverified | 2026-12-08 |
| Encoder opt. | Moons AM-series -E1000D | 1000 CPR [S] | https://www.moonsindustries.com/series/am-series-hybrid-stepper-motors-with-encoder-a020404 | price unverified | 2026-12-08 |
| Driver x2 | Moons SR2/SR4 or TMC2209 lab | Match current [T/S] | Moons drive pages | price unverified | 2026-12-08 |

Reduction: GT2 5:1 (16T / 80T) on both axes [T McMaster timing-belt family].

Holding torque margin (predicted): axis available ~0.44 N m (0.125 * 5 * 0.7). Gravity residual at 2 mm CM error ~0.0064 N m (**~68x**). Accel at study alpha_max ~0.0075 N m (**~58x**). [C/A] Not measured.

---

## 5. Compact yoke layout

```
        NEMA11 on drive-arm -Y face
                 |
     idler arm   |   drive arm + 80T outboard
           \     |     /
            +----CM----+   head OD 38.1 x 110
           /     |     \
          +------+------+  bridge (tilt axis ~65 mm above)
                 |
            pan flange
                 |
          fixed base plate
                 |
          NEMA14 under base (in footprint) + slip ring
```

| Dim | Value | Tag |
| --- | --- | --- |
| Yoke inside width | 52 mm | [T] head 38.1 + 2x3 clear + bosses |
| Tilt above bridge | 65.3 mm | [C] 270 deg corner drop + 3 mm |
| Full-360 sweep R about CM | 71.7 mm | [C] long end dominates (CM not mid) |
| Base plate | 100 x 100 x 10 mm | [T] |
| Single-arm option | considered | Rejected for this pass: dual fork keeps two bearings on the oscillator [A] |

### 5.1 CM and tilt axis

Lumped packaging CM (lasers, chassis, Dove, balance, leads; remote PSU excluded) [A/C]:

| Quantity | Value |
| --- | --- |
| CM from rear (laser end) | 40.9 mm |
| Offset from geometric mid | **-14.1 mm** (toward lasers) |
| Tilt axis | placed at predicted CM |
| Residual for torque math | 2 mm packaging [A] |

---

## 6. Swept-volume clearance (gate)

`mover_clearance_check.py`:

- Static pairwise (allowed mates excepted).
- Head swept through tilt -135..+135 deg step 5 deg vs yoke+fixed.
- Yoke+head swept through pan 0..360 deg step 10 deg vs fixed (540 deg is >1 rev).

| Check | Min clearance | Gate (>= 3 mm) |
| --- | --- | --- |
| Tilt sweep | about 6.8 mm | PASS |
| Pan sweep | about 3.6 mm | PASS |
| Static clashes | 0 | PASS |

Modeled only. Fine mesh / CAD kernel boolean not used.

---

## 7. Oscillator interaction

Study oscillator: I ≈ 2.99e-6 kg m^2, K ≈ 7.78e-3 N m/rad, f0 ≈ 8.12 Hz [C sizing.json].

`EscapementSolver` has no gravity/pan/tilt terms [S].

**0.5 deg bias for alpha_max is a study assumption [T], not a locked main target.** Locked OPEN item remains D-37 (any orientation + 0.25 mm).

`α_max = θ_bias * K / I ≈ 1300 deg/s^2` under that study assumption [C].

Gravity COM bias on the balance already ~0.55 deg vs the 0.5 deg study budget [C]. Inertial load at alpha_max with 2 mm residual is << 1 g [C]. Moving-head motion still conflicts with treating D-37 as a static hang checklist → **D-N14**. Do not retune EscapementSolver.

---

## 8. Slip ring

Capsule on pan axis: Orbex 312M2-1200 or SenRing SNM012A-12 [S]. Drivers in the base; diode power / sense / interlock through the ring [T]. Cable wrap rejected for 540 deg.

---

## 9. Mass and volume (honest)

| Item | Predicted | Tag |
| --- | --- | --- |
| Bare head exterior | 0.125 L | [C] |
| Bare head mass (lumped) | about 0.33 kg | [A/C] |
| Yoke + base + motors | about 0.52 kg | [A] |
| Full mover mass | about 0.85 kg | [A] |
| Envelope above clamp | 149 x 149 x 160 mm ≈ **3.57 L** | [C] |
| Envelope including under-hung pan motor | ≈ **4.81 L** | [C] |
| Current fixed tube | 3.17 L | [C] |

**Why not smaller than 3.17 L:** the head is 110 mm long with CM ~14 mm off mid. Pan XY is floored by the long-end sweep (~72 mm radius + margin → ~149 mm). Height needs bridge drop clearance for 270 deg (~65 mm) plus the long end above the axis. That physics floor sits near or slightly above the current fixed tube. Run 5's 7.17 L was wasted plate and an oversized fork, not this floor.

---

## 10. DMX (virtual map proposal)

| Ch | Name | Notes |
| --- | --- | --- |
| 1-4 | Torque, curb, brake, intensity | existing |
| 5-6 | Pan, pan fine | 0..540 deg |
| 7-8 | Tilt, tilt fine | 0..270 deg |
| 9 | Move speed / accel scale | within alpha_max |
| 10 | Zone / blackout-on-move | blank while moving |

Virtual only. No RDM here.

---

## 11. CAD / renders

- `models/moving_head_yoke.py` → `models/generated/moving_head_yoke.step/.stl` and `parts/mover/`
- `scripts/mover_clearance_check.py` → `mover_clearance_report.json`
- Renders: `05_mover_hero.png`, `06_mover_drive_cutaway.png`, `07_mover_scale_compare.png`; head explode `02_exploded.png`

---

## 12. Unverified

- All motor/driver/slip-ring prices and exact suffix SKUs.
- Weighed CM (lumped model only).
- FEA for 0.25 mm; oscillator Q; belt efficiency.
- Any variance / interlock / MPE path for a moving laser head.
