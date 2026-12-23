# stageAware TypeScript reference

`sim/src/stageAware/` is the TypeScript reference for compact-laser stage pose, inverse kinematics, keep-out zones, and blank decisions (`D-N16` / `D-N17` OPEN).

It is intentionally kept as the executable companion to:

- `docs/statecharts/dmx_stage_interlock.tla` (hold-only TLC model)
- `firmware/` Markdown architecture specs for keep-out, homing, and IMU disagreement
- `sim/tests/stageAware.test.ts`

It is not wired into the simulator UI or 3D Stage viewer. Nothing here drives hardware, DMX, or lasers. The module is simulation-only geometry and interlock logic for issue `#21` / `explore/laser-compact`.
