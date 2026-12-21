# Firmware Architecture Specifications

This directory is reserved for controller architecture notes and formal specifications only.

Nothing in this repo drives real DMX, lasers, or actuators. No C, C++, Rust, Python, or microcontroller firmware code is placed in `firmware/`. All numbers are targets `[T]`, calculations `[C]`, or cited sources `[S]`. Nothing here is hardware-validated or safety-certified.

## Documents

- [architecture-overview.md](architecture-overview.md): dual-configuration (`baseline-cob-56` and `compact-laser-38`) controller domains, parameter sourcing from `DeviceSpec`, and links to the 5 TLC-verified TLA+ models.
- [timing-and-sensing-budgets.md](timing-and-sensing-budgets.md): quantitative timing, quantization, and bandwidth budgets for the AS5048A encoder, optical zero-crossing + voice-coil latch, DMX512-A frame rate, Omron EE-SX672A homing sensors, and ST LSM6DSO IMU.
- [dmx-personality-reconciliation.md](dmx-personality-reconciliation.md): comparison of 4-ch minimal, 8-ch baseline, 13/15-ch compact mover, and 18-ch stage-aware DMX maps while keeping D-35, D-N16, and D-N17 OPEN.
- [safety-interlock-architecture.md](safety-interlock-architecture.md): hardware-first dual-channel E-stop and blanking concept, lost-homing/IMU/keep-out blanking, and explicit IEC 60825-1 / FDA CDRH variance caveat.
