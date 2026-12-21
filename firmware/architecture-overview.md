# Controller Architecture Overview

Status: Architecture specification only. Nothing in this repo drives real DMX, lasers, or actuators. Not hardware-validated or safety-certified.

## Purpose and single source of truth

This specification outlines a unified controller architecture concept capable of supervising both physical ED-IBS configurations defined in `hardware/engine/configs/`:

- `baseline-cob-56`: 56 mm clear bore `[T]` (D-02), 150 W COB source `[S]`, 25x25 mm Dove prism `[S]` (D-13), Ti-6Al-4V crossed-flexure cage `[S]` (ED-04), 15-tooth club escapement `[T]` (ED-05), Nivaflex remontoire `[S]` (HR-03), spring-swing indexer + Maxon DCX 22 S / GPX 22 drive `[S]` (HR-05).
- `compact-laser-38`: OD 38.1 x 110 mm head `[T]` (~0.125 L `[C]`), 6 mm clear bore `[T]` (D-N1), 635/520/450 nm RGB dichroic-combiner diodes `[S]` (D-N8/D-N9), and optional pan/tilt moving-head yoke `[T]` (D-N14) with Omron EE-SX672A home sensors `[S]` and ST LSM6DSO IMU `[S]` (D-N17).

Control-relevant parameters (frequency bands, blanking window, remontoire torque band, indexer step time, backlash target, homing repeatability, and IMU disagreement threshold) flow downstream from `DeviceSpec` (`schema_version = "1.0.0"`) and are exported to TypeScript via `sim/src/engineering/generatedSpecs.ts` without duplicating constants across firmware specs.

## Four isolated control domains

1. **Hardware safety interlock chain (autonomous, non-MCU)**:
   - Dual-channel E-stop input, enclosure/key switch, and hardware beam-blanking/source-kill gate.
   - Cuts optical emitter drive independently of microcontroller firmware execution or DMX loss.
   - See [safety-interlock-architecture.md](safety-interlock-architecture.md).

2. **Fast oscillator & blanking timing domain**:
   - Reads optical zero-crossing sensor for phase reference and blanking-gate synchronization (`4.652 ms` `[C]` undriven harmonic blank at 18 deg and reference frequency; `2.2 ms` `[S]` source claim remains in conflict).
   - Evaluates AS5048A magnetic angle telemetry within its actual internal sampling limit rather than an unverified 100 kHz PID claim `[S]`.
   - Supervises voice-coil latch release timing during the 15 ms `[T]` indexer half-cycle step (D-07/D-20/D-22).

3. **Indexer, remontoire, and drive-train supervisor**:
   - Enforces the D-30 backlash/elastic-windup settle gate before authorizing latch release (D-30 remains OPEN).
   - Monitors remontoire torque/wind band (working 2.8e-3 N*m nominal, 4.2e-3 N*m clutch slip `[C]` vs blueprint 0.12 N*m `[S]`).
   - Enforces transit-lock (D-23) and power-cut reserve policy (D-33/D-34: source-off on mains loss, at most one reserve step when unlocked).

4. **DMX512-A parser & stage-aware supervisor (compact mover option)**:
   - Decodes the active DMX personality (D-35, D-N16, D-N17 remain OPEN).
   - Evaluates pan/tilt homing validity (Omron EE-SX672A) and IMU hang-sense agreement (ST LSM6DSO, 5.0 deg `[T]` disagreement threshold).
   - Runs pure geometric pose, inverse kinematics, and keep-out zone checks matching `sim/src/stageAware/`.

## Formal statechart linkage

Each domain maps directly to a TLC-verified TLA+ model under `docs/statecharts/` checked by `bash scripts/check-statecharts.sh`:

- `escapement.tla` (74 distinct states, hold invariants intact) and `simrun.tla` (320 distinct states, hold invariants intact): reduced RK4 oscillator step and session power latch.
- `indexer_remontoire.tla` (41 distinct states): cock/release/latch interlock, remontoire starvation guard, D-30 backlash settle gate, and fault lockout.
- `power_cut_blanking.tla` (30 distinct states): mains loss and E-stop source kill, 1-step reserve bound, transit lock drive prevention, and DMX spiral mains requirement.
- `dmx_stage_interlock.tla` (800 distinct states): 4/8/15/18-ch personalities, homing loss blanking, IMU disagreement/fault blanking, keep-out zone enforcement, show-mode bypass ban, and `stage_xyz` pose trust requirement.

## Explicit exclusions (Not claimed)

- No PCB schematic, MCU selection lock, RTOS implementation, or motor-driver sizing sign-off is claimed.
- No hardware validation, thermal soak, EMC compliance, or laser safety certification is claimed.
- All OPEN decisions (`D-21, D-26, D-30, D-31, D-33..D-37, D-39`, `D-N1..D-N18`) remain OPEN for Caleb Gross.
