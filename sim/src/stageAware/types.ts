/** Stage-awareness types for the compact laser mover explore. Simulation only. */

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

/** Fixture patch in stage coordinates (meters, radians). */
export interface FixturePatch {
  position: Vec3;
  /** Rotation about stage +Y (heading). */
  yawRad: number;
  /** Rotation about stage +X after yaw. */
  pitchRad: number;
  /** Rotation about stage +Z after yaw+pitch. */
  rollRad: number;
}

export interface PanTilt {
  /** Pan about fixture +Z, radians. */
  panRad: number;
  /** Tilt about fixture +X, radians. */
  tiltRad: number;
}

export type HangClass = "upright" | "inverted" | "side" | "unknown";

export interface IkResult {
  pose: PanTilt;
  alternate: PanTilt | null;
  singular: boolean;
  outOfRange: boolean;
  /** Chosen candidate index: 0 primary, 1 alternate, -1 none. */
  chosen: number;
}

export interface Aabb {
  kind: "aabb";
  min: Vec3;
  max: Vec3;
}

/** Half-space n·x >= c (points on the normal side are keep-out). */
export interface HalfSpace {
  kind: "halfspace";
  normal: Vec3;
  c: number;
}

export type KeepOut = Aabb | HalfSpace;

export interface Ray3 {
  origin: Vec3;
  direction: Vec3; // need not be unit; tests normalize
}

export interface BlankInput {
  ray: Ray3;
  keepOuts: readonly KeepOut[];
  maxLengthM: number;
  homingLost: boolean;
  imuPatchDisagree: boolean;
  homingActive: boolean;
  zoneEnableArmed: boolean;
}

export interface BlankResult {
  blank: boolean;
  reasons: string[];
}

/** Study ranges matching PAN-TILT.md (radians). */
export const PAN_MIN = (-270 * Math.PI) / 180;
export const PAN_MAX = (270 * Math.PI) / 180;
export const TILT_MIN = (-135 * Math.PI) / 180;
export const TILT_MAX = (135 * Math.PI) / 180;

/** Singularity threshold on |sin(tilt)| [T]. */
export const SINGULAR_SIN_EPS = 1e-3;

/** IMU vs patch disagreement threshold (rad) [T]. */
export const IMU_PATCH_DISAGREE_RAD = (5 * Math.PI) / 180;
