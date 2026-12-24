/**
 * TypeScript reference for compact stage-aware pose, IK, keep-out zones, and
 * blank decisions. Companion to dmx_stage_interlock.tla and firmware specs.
 * Not wired into the Stage viewer. Simulation only; D-N16/D-N17 remain OPEN.
 */
export * from "./types";
export * from "./pose";
export * from "./ik";
export * from "./zones";
export * from "./blank";
