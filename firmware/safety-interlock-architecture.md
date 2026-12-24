# Hardware Safety-Interlock Architecture Specification

Status: Architecture concept only. Nothing in this repo drives real DMX, lasers, or actuators. This document is NOT a safety certificate, NOT a functional safety rating (ISO 13849 / IEC 61508), and NOT regulatory approval.

## Core principle: hardware-first blanking and source kill

Software loops, DMX commands, and microcontroller watchdogs MUST NOT be the sole barrier preventing unintended optical emission or unsafe motion. The interlock architecture separates **safety gating (hardware)** from **control/effects (firmware)**.

## Interlock layers

| Layer | Trigger condition | Action | Independent of MCU? | Formal model |
| --- | --- | --- | --- | --- |
| Dual-channel E-stop | Either E-stop contact opens | Drops emitter supply rail and motor enable via latched safety relay / hardware gate | Yes (hardware) | `power_cut_blanking.tla`, `dmx_stage_interlock.tla` |
| Mains loss (D-33/D-34) | AC/DC rail undervoltage | Immediately kills source and blanks beam; allows at most 1 reserve indexer step if transit lock open | Yes (rail drop + interlock) | `power_cut_blanking.tla` |
| Key switch / remote interlock | Key OFF or remote interlock loop open | Disables laser diode drivers (required class interlock concept for Class 3B/4) | Yes (hardware series loop) | Conceptual hardware requirement |
| Transit lock (D-23) | Mechanical lock engaged | Prevents motor drive, disables DMX spiral, forces beam blanked | Hybrid (switch + logic) | `power_cut_blanking.tla` |
| Homing fault (D-N17) | Omron EE-SX672A unhomed or lost home | Blanks beam, forces `aimMode = "raw_pt"`, blocks `stage_xyz` | Firmware + hardware enable watchdog | `dmx_stage_interlock.tla` |
| IMU disagreement / fault (D-N17) | ST LSM6DSO tilt disagrees > 5.0 deg `[T]` or comms fault | Blanks beam, forces `aimMode = "raw_pt"`, blocks `stage_xyz` | Firmware + hardware enable watchdog | `dmx_stage_interlock.tla` |
| Keep-out zone violation (D-N17) | Beam ray enters configured keep-out volume (`sim/src/stageAware/`) | Blanks beam unless `showMode = "setup"` with explicit zone bypass; silent bypass forbidden in `showMode = "show"` | Firmware + hardware enable watchdog | `dmx_stage_interlock.tla` |
| Indexer / remontoire fault | Latch sensor fault, overshoot, or starved remontoire | Locks latch, blanks beam, enters latched fault lockout until explicit reset | Firmware + latched blank gate | `indexer_remontoire.tla` |
| MCU watchdog timeout | Heartbeat missing (> 20 ms `[T]`) | External window watchdog de-asserts hardware emitter enable | Yes (external watchdog IC) | Conceptual hardware requirement |

## Dual-channel E-stop and blanking concept

- Two independent normally-closed (NC) channels feed a safety-relay / dual-FET high-side disconnect for the optical emitter supply and actuator bridge enables.
- A single stuck-closed contact, shorted wire, or hung MCU cannot keep the emitter energized when the other channel opens.
- Reset from E-stop, mains restoration, or fault lockout MUST keep the beam `"blanked"` until an explicit, fault-free unblank command occurs (verified in `power_cut_blanking.tla`, `indexer_remontoire.tla`, and `dmx_stage_interlock.tla`).
- Note on power-cut coast-down: Even with the source killed immediately (`source = "off"`), the high-Q (`Q ~ 350` `[T]`) balance ring continues oscillating (`decay15sAmpRatio ~ 0.344` `[C]` at 15 s). Unpowered mechanical coast-down is harmless optically only while the source remains strictly off.

## Laser classification and FDA CDRH variance caveat

For `compact-laser-38` (RGB diodes, e.g., 3x 4.5 mW `[S]` Thorlabs CPS635/CPS520/CPS450 = 13.5 mW combined `[C]` before combiner/prism losses):

- **IEC 60825-1**: Combined accessible emission above 5 mW visible (400 to 700 nm `[S]`) exceeds Class 3R and enters **Class 3B** territory (exact classification depends on measured output power, pulse/scan modulation, and aperture per IEC 60825-1; calculations in `hardware/engine/ed_ibs_engine/solvers/optics.py` are teaching/calculation-only).
- **FDA CDRH (21 CFR 1040.10 / 1040.11, US public audience scanning)**: Any laser light show / projection product exceeding Class IIIa (5 mW `[S]`) offered for US commerce or public display requires FDA CDRH accession/reporting and a **laser light show variance** (plus qualified Laser Safety Officer oversight, scan-fail safeguards, physical key switch, remote interlock, emission indicator, beam attenuator, and warning labels).
- **Audience exposure**: Do NOT project collimated beams into audiences or reflective surfaces. Moving-head failure (belt slip, missed step, home-flag bend) can freeze a stationary beam; mechanical/optical scan-fail detection and keep-out zones are software aids, NOT substitutes for certified variance hardware.
- **Open decision D-N18 / variance path**: Caleb decides between keeping strictly below 5 mW `[S]` Class 3R (studio/dev), pursuing a full touring variance + LSO path, or reverting to a hybrid LED/COB source.

## Explicit non-claims

- No hardware MPE, NOHD, or Class 3R/3B measurement has been performed.
- No SIL / PL / UL / CE / FDA CDRH compliance is claimed.
