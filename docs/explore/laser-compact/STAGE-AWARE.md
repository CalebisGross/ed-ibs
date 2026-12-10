# STAGE AWARENESS for the compact laser mover

Exploration on `explore/laser-compact`. **Design / simulation only.** No real DMX, laser, or actuator control talks to hardware. Numbers and sensors are modeled or datasheet-cited. This is **not** a certified laser-safety system. FDA/CDRH variance treatment for a moving-aim laser remains **unverified**.

Related: [PAN-TILT.md](./PAN-TILT.md), [WHY-FIXED.md](./WHY-FIXED.md), code under `sim/src/stageAware/`.

---

## 1. Absolute position (homing)

### 1.1 Parts (catalog)

| Axis | Sensor | Mount (Run 6 yoke) | URL | Price | Checked |
| --- | --- | --- | --- | --- | --- |
| Pan | Omron EE-SX672A photomicrosensor (slot, NPN) | Fixed flag on pan flange; sensor body on fixed base next to pan column | https://www.ia.omron.com/product/item/ee_sx672a/ | price unverified | 2026-12-10 |
| Tilt | Omron EE-SX672A (second unit) | Flag on tilt shaft outboard of drive arm; sensor on drive-arm outer face | same | price unverified | 2026-12-10 |
| Alt | Honeywell SS495A1 ratiometric Hall + NdFeB magnet | Same mechanical stations if optical slot is blocked by dust | Hall: Digi-Key / Honeywell SS495 family | price unverified | 2026-12-10 |

Encoders (Moons AM-series -E1000D, already in BOM as MT3) provide incremental count after home. Homing establishes the absolute zero; encoders track thereafter [T].

### 1.2 Homing sequence (design)

1. Blank diodes (virtual blackout-on-move / zone channel high) [T].
2. Slow-seek pan toward the index until the pan slot sensor rising edge; back off and approach at crawl for the latch edge [T].
3. Slow-seek tilt to its index the same way [T].
4. Set software zero; clear `homingLost` [T].
5. If either sensor is missing for longer than a watchdog after motion commanded, set `homingLost` and blank [T].

### 1.3 Repeatability assumption

**Assumption [A], not measured:** optical-slot edge + crawl approach repeats within **±0.05 deg** at the load shaft after 5:1 reduction (sensor flag jitter ±0.1 mm at ~40 mm radius ≈ 0.14 deg motor-side, /5 ≈ 0.03 deg load-side, rounded up to 0.05 deg). Touring shock, belt backlash, and thermal drift are **not** included. Treat as a study assumption until a fixture is measured.

---

## 2. Orientation sense (IMU)

### 2.1 Part

| Item | Part | Notes | URL | Price | Checked |
| --- | --- | --- | --- | --- | --- |
| IMU | ST LSM6DSO (Adafruit LSM6DSOX breakout 4517 as lab stand-in) | 3-axis accel + gyro; mount on fixed base underside, clear of pan motor | https://www.st.com/en/mems-and-sensors/lsm6dso.html ; breakout https://www.adafruit.com/product/4517 | breakout about 15 USD list on Adafruit page; treat unverified for production | 2026-12-10 |
| Alt | Bosch BMI270 | Similar class | Bosch BMI270 product page | price unverified | 2026-12-10 |

### 2.2 Datasheet accuracy (labeled)

From ST LSM6DSO datasheet (typical, not a guarantee for this fixture) [S]:

- Accelerometer FS ±2 g: sensitivity about 0.061 mg/LSB; zero-g level change vs temperature about ±0.1 mg/°C typical class (see DS).
- **Study use [A]:** hang class (upright / inverted / side) from the gravity vector when |a| ≈ 1 g and the fixture is not accelerating. Static tilt estimate from accel alone about **±1 deg** in quiet conditions [A, order-of-magnitude from consumer IMU practice], worse under vibration. Gyro aids short-term rate; absolute hang still keyed off gravity.

### 2.3 Hang classes

| Class | Gravity in base frame (Y = base "up") | Use |
| --- | --- | --- |
| Upright | ≈ (0, −1, 0) g | Floor / sit |
| Inverted | ≈ (0, +1, 0) g | Truss hang |
| Side | dominant ±X or ±Z | Odd clamp; warn |

Patch yaw/pitch/roll is the operator entry. IMU compares measured gravity to the gravity implied by the patch. If angular disagreement exceeds a threshold (study default **5 deg** [T]), set `imuPatchDisagree` and blank [T].

---

## 3. Patch model

Operator enters fixture pose in **stage coordinates** (same handedness as `sim/src/stage/stageGeometry.ts`: +X stage right, +Y up, +Z toward the cyclorama / throw):

```
patch = {
  position: { x, y, z }   // meters, fixture origin ≈ aperture / tilt-axis station
  yawRad, pitchRad, rollRad
}
```

Optional IMU correction: replace pitch/roll (and hang class) with filtered accel estimate when `|a|−1g|` is small and rates are low [T]. Yaw remains operator/patch (accel cannot observe heading about gravity) [S].

Code: `sim/src/stageAware/pose.ts`.

---

## 4. Inverse kinematics

Fixture body (matches Run 6 CAD intent):

- Pan about local +Z (base up when upright).
- Tilt about local +X through predicted head CM.
- At tilt = 0, optical axis is along +Z (parallel to pan). That is the **singularity**: pan does not change aim.

Optical direction in body after pan φ and tilt θ:

`dir = (−sin(φ)·sin(θ), cos(φ)·sin(θ), cos(θ))`

### 4.1 IK from stage target XYZ

1. Transform target into fixture body via patch inverse.
2. `dir = normalize(target_body − aperture_body)` (aperture ≈ origin in this study).
3. `θ = acos(clamp(dir.z, −1, 1))`.
4. If `|sin(θ)| < ε` (study ε = 1e-3 rad ≈ 0.057 deg): **singularity**. Keep previous pan; set tilt to 0 or π per dir.z sign; flag `singular`.
5. Else `φ = atan2(−dir.x, dir.y)`.
6. Alternate solution: `θ2 = −θ`, `φ2 = φ + π` (wrap).
7. Pick the candidate inside pan ∈ [−270, +270] deg and tilt ∈ [−135, +135] deg that minimizes `|Δφ| + |Δθ|` from the current pose (shortest path) [T].
8. If none fit range, clamp and flag `outOfRange`.

Forward(IK(p)) round-trips direction within tolerance in unit tests.

Code: `sim/src/stageAware/ik.ts`.

---

## 5. Stage-space safety zones (design concept only)

### 5.1 What this is / is not

**This is a design concept for the explore branch.** It is **not** certified. It is **not** Pangolin BAM or PASS. It does **not** authorize audience scanning. FDA/CDRH variance for a **moving-aim** laser is **unverified**.

### 5.2 Keep-out geometry (user-configurable)

| Primitive | Meaning | Example |
| --- | --- | --- |
| Axis-aligned box | Stage AABB | Set piece, console, mirror ball bbox |
| Half-space | `n·x >= c` | Audience plane: keep beams above `y = y_min` |

**3 m / 2.5 m rule as geometry [T]:** Pangolin's public safety page states a US federal practice that beams stay at least **3 m (10 ft)** above the highest audience standing point unless a special audience-scanning variance applies ([pangolin.com laser show safety](https://pangolin.com/pages/laser-show-safety)). Some venues and older show practice cite **2.5 m** as a related clearance figure. In this design both are **user-configurable half-spaces** (`y >= yMin`), not hard-coded law. The operator owns the number and the variance path.

### 5.3 Every-tick blank test

Each control tick (sim frame) [T]:

1. Build beam ray in stage: origin = fixture aperture from patch + pose; direction = `R_patch · R_pan_tilt · galvo_dir` (galvo = small additional deflection in head frame; study default 0 or a test offset).
2. For each keep-out volume, if the ray intersects the volume within a max length (throw), **blank**.
3. Also blank if `homingLost`, or `imuPatchDisagree`, or homing sequence active, or zone enable channel is off while zones are required by show mode [T].

Code: `sim/src/stageAware/zones.ts`, `blank.ts`.

### 5.4 Relation to Pangolin BAM / PASS

| | This explore design | Pangolin BAM | Pangolin PASS |
| --- | --- | --- | --- |
| Frame | **Stage** volumes, transformed by fixture pose + pan/tilt every tick | **Scanner / projection** attenuation map in the projector’s scan field ([BAM FAQ on Pangolin safety page](https://pangolin.com/pages/laser-show-safety)) | Hardware path monitoring scanner velocity, size, power, horizon ([PASS overview](https://pangolinlegacy.com/PASS/index.htm)) |
| Moving head | Required: zones move in beam frame as the yoke moves | Typically fixed relative to a fixed projector’s scan | Projector-internal; does not replace stage keep-outs for a mover |
| Mechanism | Software ray vs box/half-space + interlocks (sim only here) | Software attenuation zones in show content | Analog/redundant hardware interrupt of color/blanking |
| Certification | **None** (design concept) | Product feature in Pangolin software | Patented hardware; variance still required for audience scanning |

Difference in one line: BAM/PASS act in the **scanner / projector** world; this design tracks **stage keep-outs through a moving pan/tilt + patch**, and blanks when a geometric ray would enter those volumes or when pose trust is lost.

---

## 6. Virtual DMX (extends PAN-TILT map)

Virtual only. No RDM. No hardware output.

| Ch | Name | Notes |
| --- | --- | --- |
| 1-4 | Torque, curb, brake, intensity | existing |
| 5-8 | Pan, pan fine, tilt, tilt fine | raw aim when Aim mode = raw |
| 9 | Move speed / accel scale | within study alpha_max |
| 10 | Zone / blackout-on-move | high forces blank while moving / homing |
| 11 | Aim mode | 0 = raw pan/tilt, high = stage XYZ target |
| 12-17 | Target X/Y/Z coarse + fine | 16-bit per axis, mapped to stage meters |
| 18 | Zone enable | low = zones armed (blank on hit); high = zones bypass **forbidden in show mode** [T]; sim warns |

### Failure behavior

| Condition | Action |
| --- | --- |
| Homing lost | Blank; refuse stage-XYZ aim until re-home |
| IMU vs patch disagree | Blank; keep last trusted pose |
| Ray ∩ keep-out | Blank for that tick (and latch optional) |
| Singularity | Hold pan; approach tilt; do not spin |
| Out of range | Clamp; flag; blank if clamp would enter a zone |

---

## 7. CAD hooks

Run 6 yoke gets placeholder solids for: pan index flag + EE-SX body (under deck), tilt index flag + EE-SX body (outboard drive arm), LSM6DSO breakout under base. See `moving_head_yoke.py`. Swept clearance gate still passes (>= 3 mm: tilt min ~6.8 mm, pan min ~3.6 mm) [C]. Sensor hero render `08_stage_aware_sensors.png` was **skipped** in the cloud VM (Blender aborted without libEGL); CAD STEP/STL still updated.

---

## 8. Unverified / honest limits

- No FDA/CDRH variance work for moving-aim lasers.
- No photometric MPE or scan-fail hardware.
- Homing repeatability and IMU static accuracy are assumptions / datasheet class, not fixture measurements.
- Galvo model here is a unit vector offset only; not a full ILDA scanner.
- Zone math is geometric blanking in sim; not a certified safety function.
