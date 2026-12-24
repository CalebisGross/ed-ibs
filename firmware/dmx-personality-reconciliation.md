# DMX512-A Personality Reconciliation

Status: Architecture comparison only. Decisions **D-35** (DMX spiral / baseline map), **D-N16** (compact laser DMX personality), and **D-N17** (stage-aware channel allocation) remain **OPEN** for Caleb Gross. Nothing in this repo drives real DMX, lasers, or actuators.

## Channel map reconciliation

| Channel role | 4-ch minimal (stub) | 8-ch baseline (`user-specification.md` / D-35) | 13/15-ch compact mover (`explore/laser-compact`) | 18-ch stage-aware (`sim/src/stageAware/`) |
| --- | --- | --- | --- | --- |
| Master dimmer / intensity | Ch 1 | Ch 1 | Ch 1 | Ch 1 |
| Oscillator frequency (coarse) | Ch 2 | Ch 2 (8-bit, 0.063 to 0.24 Hz/step `[C]`) | Ch 2 | Ch 2 |
| Oscillator frequency (fine, 16-bit) | - | OPEN (recommended `[T]`) | Ch 3 (optional 15-ch) | Ch 3 |
| Spiral / beat mode / shutter-blank | Ch 3 | Ch 3 (D-35 mains-gated `[T]`) | Ch 4 | Ch 4 |
| Indexer phase / pattern select | Ch 4 | Ch 4 | Ch 5 | Ch 5 |
| RGB channel mix (R / G / B) | - | Ch 5..7 (Cyan/Magenta/Gold or RGB) | Ch 6..8 (635/520/450 nm) | Ch 6..8 |
| Aux / strobe / control / reset | - | Ch 8 (fault reset / safe mode) | Ch 9 | Ch 9 |
| Pan coarse / fine (16-bit, 540 deg) | - | - | Ch 10..11 | Ch 10..11 |
| Tilt coarse / fine (16-bit, 270 deg) | - | - | Ch 12..13 | Ch 12..13 |
| Pan/tilt speed | - | - | Ch 14 (15-ch) | Ch 14 |
| Aim mode (`raw_pt` vs `stage_xyz`) | - | - | - | Ch 15 |
| Stage target X / Y / Z (or coarse/control) | - | - | Ch 15 (mode/control) | Ch 16..18 (conceptual; 16-bit requires RDM/sACN/Art-Net or extended map) |

## Reconciliation notes and open choices for Caleb

1. **8-bit vs 16-bit frequency (D-35 / D-N16 OPEN)**: An 8-bit DMX slot cannot approach the +/-0.01% `[S]` frequency stability claim (see [timing-and-sensing-budgets.md](timing-and-sensing-budgets.md)). Any personality intending fine beat locking should allocate coarse + fine (16-bit) slots.
2. **Safe personality switching**: As modeled in `docs/statecharts/dmx_stage_interlock.tla`, switching between `4ch`, `8ch`, `15ch`, and `18ch` MUST atomically blank the beam and revert `aimMode` to `"raw_pt"` when leaving `18ch`.
3. **Stage-aware `stage_xyz` addressing (D-N17 OPEN)**: Packing 3D stage coordinates (X, Y, Z) at sub-centimeter precision across 10 m stage spaces requires 6 slots (16-bit x 3) if transmitted over DMX512-A, pushing a full stage-aware personality past 18 slots (e.g., 21 to 24 slots) or moving target coordinates to Art-Net/sACN/RDM while keeping DMX at 18 slots.
4. **Control/reset channel protection**: Reset, homing trigger, and setup-only zone bypass commands must require a held value window (e.g., 2 to 5 s `[T]`) and must NOT silently bypass keep-out zones in show mode (`ShowModeForbidsSilentZoneBypass` invariant in `dmx_stage_interlock.tla`).
5. **DMX loss behavior**: Loss of valid DMX signal (e.g., timeout > 1.0 to 2.5 s `[T]`) defaults to safe hold-blanking or operator-configured blackout for laser SKUs; it never enables autonomous unblanking.
