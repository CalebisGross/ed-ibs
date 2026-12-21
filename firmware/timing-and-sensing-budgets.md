# Timing, Quantization, and Sensing Budgets

Status: Theoretical timing and bandwidth budget only (`[T]` target, `[C]` calculation, `[S]` cited source). Nothing in this repo drives real DMX, lasers, or actuators.

## 1. AS5048A Magnetic Rotary Encoder vs 100 kHz PID Conflict

The source hardware review (`docs/hardware-docs-review.md` and `hardware/engine/generated/conflict-audit.md`) flags a conflict between a 100 kHz `[S]` closed-loop PID claim and the ams AS5048A 14-bit SPI encoder datasheet characteristics:

| Metric | Value | Tag | Note |
| --- | --- | --- | --- |
| Claimed PID loop rate | 100 kHz (10 us period) | `[S]` | From source hardware documents; exceeds sensor update |
| AS5048A internal update rate | ~10 kHz to 11.2 kHz (~89 us period) | `[S]` | Typical internal DSP angle sample rate; exact datasheet timing must be re-checked before PCB lock |
| SPI resolution | 14-bit (16,384 counts/rev, 0.02197 deg/LSB) | `[S]`/`[C]` | `360 / 16384 = 0.02197 deg` |
| Single 16-bit SPI read at 10 MHz clock | 1.6 us wire time (~2 to 4 us w/ CS setup/hold) | `[C]` | Polling faster than ~10 kHz only returns repeated stale samples |
| Oversampling margin | ~8.9x to 10x slower sensor than 100 kHz claim | `[C]` | PID derivative term suffers step-and-hold aliasing if clocked above sensor update |

Design implication (for Caleb's review): Do not clock a derivative-heavy PID loop at 100 kHz off AS5048A angle updates. Run digital feedback at or below the sensor's actual new-sample rate (~10 kHz `[S]` max), or pair an analog/optical phase sensor with a faster incremental encoder if > 10 kHz control bandwidth is ever required.

## 2. Optical Zero-Crossing Sensor and Voice-Coil Latch Latency

| Metric | Value | Tag | Note |
| --- | --- | --- | --- |
| Working reference frequency `f0` (baseline) | 8.001 Hz (period 124.98 ms, half-period 62.49 ms) | `[C]` | `DeviceSpec('baseline-cob-56')` |
| Undriven harmonic blank window (18 deg amp, 2.1 deg blank) | 4.652 ms | `[C]` | `sim/src/physics/EscapementSolver` parity; source claim 2.2 ms `[S]` disagrees |
| Indexer nominal half-cycle step (D-07/D-20/D-22) | 15.0 ms | `[T]` | Peak spring-swing latch load ~25.8 N `[C]` (~26 N target `[T]`) |
| Optical slot sensor response (e.g., EE-SX672A class) | tens of microseconds typical | `[S]` | Re-verify exact rise/fall and pull-up RC on selected part |
| MCU GPIO interrupt + debounce budget | 50 us to 200 us | `[T]` | < 4.3% of 4.652 ms `[C]` blank window |
| Voice-coil actuator mechanical transit budget | 1.0 ms to 3.0 ms | `[T]` | Must fit inside blank/dark window (`26.1%` to `39.4%` `[C]` dark fraction for indexer) with margin |
| Total blank-entry budget (sensor + logic + emitter gate) | <= 0.25 ms | `[T]` | Leaves > 4.4 ms `[C]` margin inside 4.652 ms window; emitter cut is hardware-gated |

Note: If hardware test ever proves latch transit time exceeds the harmonic blank window, the optical shutter/emitter blank must be widened explicitly rather than running unblanked motion.

## 3. DMX512-A Frame Rate and Frequency Quantization

| Metric | Value | Tag | Note |
| --- | --- | --- | --- |
| DMX512-A wire rate | 250 kbit/s (44 us/slot) | `[S]` | ANSI E1.11 |
| Full 512-slot frame rate | ~44 Hz max (~22.7 ms period) | `[C]`/`[S]` | Asynchronous to 8 Hz `[C]` oscillator (period 125 ms) |
| 8-bit frequency channel over 60 Hz span | 0.235 Hz/LSB (~0.24 Hz/step) | `[C]` | Conflicts with +/-0.01% `[S]` frequency stability claim (`+/-0.0008 Hz` at 8 Hz) |
| 8-bit frequency channel over 4 to 20 Hz span (16 Hz) | 0.0627 Hz/LSB (0.78% at 8 Hz) | `[C]` | Still 78x coarser than +/-0.01% `[S]` |
| 16-bit coarse + fine over 16 Hz span (65,535 steps) | 0.000244 Hz/LSB (0.0031% at 8 Hz) | `[C]` | Resolves quantization conflict if D-35 / D-N16 adopts 16-bit frequency |
| 16-bit pan (540 deg span) | 0.00824 deg/LSB | `[C]` | Fine enough relative to 0.05 deg `[T]` home repeatability |
| 16-bit tilt (270 deg span) | 0.00412 deg/LSB | `[C]` | Fine enough relative to 0.05 deg `[T]` home repeatability |

Recommendation for Caleb (decisions D-35 / D-N16 remain OPEN): Adopt 16-bit coarse + fine channels for frequency and pan/tilt whenever precision positioning or beat-lock stability is desired.

## 4. Home Sensors and IMU Polling (`compact-laser-38` Mover Option, D-N17)

| Sensor | Parameter | Value | Tag | Note |
| --- | --- | --- | --- | --- |
| Omron EE-SX672A (x2, pan & tilt home) | Target repeatability | 0.05 deg | `[T]` | Requires stiff flag & low-backlash edge capture; optical sensor alone does not guarantee belt accuracy |
| Omron EE-SX672A | Edge capture latency | < 100 us (timer IC / IRQ) | `[T]` | Avoid software-only polling during fast pan/tilt slews |
| ST LSM6DSO IMU (I2C/SPI) | Output data rate (ODR) | 104 Hz to 416 Hz (2.4 to 9.6 ms) | `[S]` | Sufficient for hang-orientation verification and static bump detection |
| ST LSM6DSO IMU | Disagreement threshold | 5.0 deg | `[T]` | Triggers `imu = "disagree"` blanking in `dmx_stage_interlock.tla` |
| ST LSM6DSO IMU | Watchdog / comms timeout | 50 ms (5 to 20 missed samples) | `[T]` | Triggers `imu = "fault"` blanking if bus stalls |
| Stage-aware keep-out evaluation | Update cadence | Per DMX frame (<= 22.7 ms) + per motor step batch | `[T]` | Pure TS reference logic in `sim/src/stageAware/` |
