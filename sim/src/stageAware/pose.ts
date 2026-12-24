import {
  IMU_PATCH_DISAGREE_RAD,
  type FixturePatch,
  type HangClass,
  type Vec3,
} from "./types";

export function vec(x: number, y: number, z: number): Vec3 {
  return { x, y, z };
}

export function add(a: Vec3, b: Vec3): Vec3 {
  return { x: a.x + b.x, y: a.y + b.y, z: a.z + b.z };
}

export function sub(a: Vec3, b: Vec3): Vec3 {
  return { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z };
}

export function scale(a: Vec3, s: number): Vec3 {
  return { x: a.x * s, y: a.y * s, z: a.z * s };
}

export function dot(a: Vec3, b: Vec3): number {
  return a.x * b.x + a.y * b.y + a.z * b.z;
}

export function cross(a: Vec3, b: Vec3): Vec3 {
  return {
    x: a.y * b.z - a.z * b.y,
    y: a.z * b.x - a.x * b.z,
    z: a.x * b.y - a.y * b.x,
  };
}

export function length(a: Vec3): number {
  return Math.hypot(a.x, a.y, a.z);
}

export function normalize(a: Vec3): Vec3 {
  const L = length(a);
  if (!(L > 0)) return { x: 0, y: 0, z: 0 };
  return scale(a, 1 / L);
}

/** Row-major 3x3. */
export type Mat3 = readonly [number, number, number, number, number, number, number, number, number];

export function mulMatVec(m: Mat3, v: Vec3): Vec3 {
  return {
    x: m[0] * v.x + m[1] * v.y + m[2] * v.z,
    y: m[3] * v.x + m[4] * v.y + m[5] * v.z,
    z: m[6] * v.x + m[7] * v.y + m[8] * v.z,
  };
}

export function transpose(m: Mat3): Mat3 {
  return [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
}

function rotX(a: number): Mat3 {
  const c = Math.cos(a);
  const s = Math.sin(a);
  return [1, 0, 0, 0, c, -s, 0, s, c];
}

function rotY(a: number): Mat3 {
  const c = Math.cos(a);
  const s = Math.sin(a);
  return [c, 0, s, 0, 1, 0, -s, 0, c];
}

function rotZ(a: number): Mat3 {
  const c = Math.cos(a);
  const s = Math.sin(a);
  return [c, -s, 0, s, c, 0, 0, 0, 1];
}

function mulMat(a: Mat3, b: Mat3): Mat3 {
  const r: number[] = [];
  for (let i = 0; i < 3; i++) {
    for (let j = 0; j < 3; j++) {
      r.push(a[i * 3 + 0] * b[0 * 3 + j] + a[i * 3 + 1] * b[1 * 3 + j] + a[i * 3 + 2] * b[2 * 3 + j]);
    }
  }
  return r as unknown as Mat3;
}

/**
 * Body-from-stage rotation: R = Rz(roll) * Rx(pitch) * Ry(yaw) applied to stage vectors
 * to get body, so stage_from_body = R^T... We store stageFromBody so
 * p_stage = position + stageFromBody * p_body.
 */
export function stageFromBodyMatrix(patch: FixturePatch): Mat3 {
  // Intrinsic yaw (Y), then pitch (X), then roll (Z): R = Rz(roll) Rx(pitch) Ry(yaw)
  return mulMat(rotZ(patch.rollRad), mulMat(rotX(patch.pitchRad), rotY(patch.yawRad)));
}

export function bodyFromStageMatrix(patch: FixturePatch): Mat3 {
  return transpose(stageFromBodyMatrix(patch));
}

export function stageToBody(patch: FixturePatch, pStage: Vec3): Vec3 {
  return mulMatVec(bodyFromStageMatrix(patch), sub(pStage, patch.position));
}

export function bodyToStage(patch: FixturePatch, pBody: Vec3): Vec3 {
  return add(patch.position, mulMatVec(stageFromBodyMatrix(patch), pBody));
}

export function directionBodyToStage(patch: FixturePatch, dBody: Vec3): Vec3 {
  return mulMatVec(stageFromBodyMatrix(patch), dBody);
}

/** Gravity in stage is (0, -1, 0). Transform to body for comparison with IMU. */
export function expectedGravityBody(patch: FixturePatch): Vec3 {
  return normalize(mulMatVec(bodyFromStageMatrix(patch), vec(0, -1, 0)));
}

/**
 * Classify hang from a measured specific-force / accel vector in the base body frame.
 * Quiet-fixture assumption: vector ≈ −g_body when upright (gravity pulls toward −Y).
 */
export function hangClassFromAccel(accelBody: Vec3): HangClass {
  const g = normalize(accelBody);
  if (length(accelBody) < 1e-6) return "unknown";
  const ax = Math.abs(g.x);
  const ay = Math.abs(g.y);
  const az = Math.abs(g.z);
  if (ay >= ax && ay >= az) {
    return g.y < 0 ? "upright" : "inverted";
  }
  return "side";
}

/**
 * True when measured gravity direction disagrees with the patch by more than the study threshold.
 * accelBody should point the same way as specific force sensing (−g when still); we compare
 * normalize(accel) to expectedGravityBody (also −g in body when upright).
 */
export function imuDisagreesWithPatch(patch: FixturePatch, accelBody: Vec3, thresholdRad = IMU_PATCH_DISAGREE_RAD): boolean {
  const measured = normalize(accelBody);
  const expected = expectedGravityBody(patch);
  if (length(measured) < 1e-9 || length(expected) < 1e-9) return true;
  const c = Math.min(1, Math.max(-1, dot(measured, expected)));
  return Math.acos(c) > thresholdRad;
}
