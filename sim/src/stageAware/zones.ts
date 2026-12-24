import { dot, length, normalize, scale, sub } from "./pose";
import type { Aabb, HalfSpace, KeepOut, Ray3, Vec3 } from "./types";

function rayPoint(ray: Ray3, t: number): Vec3 {
  return {
    x: ray.origin.x + ray.direction.x * t,
    y: ray.origin.y + ray.direction.y * t,
    z: ray.origin.z + ray.direction.z * t,
  };
}

/**
 * Ray vs AABB. Returns smallest t >= 0 in [0, maxLength] if hit, else null.
 * Slab method.
 */
export function rayHitsAabb(ray: Ray3, box: Aabb, maxLength: number): number | null {
  const dir = ray.direction;
  const o = ray.origin;
  let tMin = 0;
  let tMax = maxLength;

  const dims: Array<"x" | "y" | "z"> = ["x", "y", "z"];
  for (const d of dims) {
    const origin = o[d];
    const direction = dir[d];
    const minB = box.min[d];
    const maxB = box.max[d];
    if (Math.abs(direction) < 1e-15) {
      if (origin < minB || origin > maxB) return null;
      continue;
    }
    let t1 = (minB - origin) / direction;
    let t2 = (maxB - origin) / direction;
    if (t1 > t2) {
      const tmp = t1;
      t1 = t2;
      t2 = tmp;
    }
    tMin = Math.max(tMin, t1);
    tMax = Math.min(tMax, t2);
    if (tMin > tMax) return null;
  }
  if (tMax < 0) return null;
  const t = tMin >= 0 ? tMin : tMax;
  if (t < 0 || t > maxLength) return null;
  return t;
}

/** Ray vs half-space n·x >= c. Hit if the ray enters the forbidden side within maxLength. */
export function rayHitsHalfSpace(ray: Ray3, plane: HalfSpace, maxLength: number): number | null {
  const n = normalize(plane.normal);
  const denom = dot(n, ray.direction);
  const side0 = dot(n, ray.origin) - plane.c;

  // Already inside keep-out at origin
  if (side0 >= -1e-12) return 0;

  if (Math.abs(denom) < 1e-15) return null; // parallel, staying outside
  const t = -side0 / denom;
  if (t < 0 || t > maxLength) return null;
  // Crossing into the keep-out when denom > 0 (moving along +n)
  if (denom <= 0) return null;
  return t;
}

export function rayHitsKeepOut(ray: Ray3, volume: KeepOut, maxLength: number): number | null {
  const dirLen = length(ray.direction);
  if (!(dirLen > 0) || !(maxLength > 0)) return null;
  const unit: Ray3 = { origin: ray.origin, direction: normalize(ray.direction) };
  if (volume.kind === "aabb") return rayHitsAabb(unit, volume, maxLength);
  return rayHitsHalfSpace(unit, volume, maxLength);
}

/** True if any keep-out is hit. */
export function rayHitsAny(ray: Ray3, volumes: readonly KeepOut[], maxLength: number): boolean {
  for (const v of volumes) {
    if (rayHitsKeepOut(ray, v, maxLength) !== null) return true;
  }
  return false;
}

/** Audience-height half-space: beams must stay above yMin (keep-out is y < yMin). */
export function audienceHeightKeepOut(yMinM: number): HalfSpace {
  // Forbidden region: -Y · x >= -yMin  <=>  y <= yMin
  return { kind: "halfspace", normal: { x: 0, y: -1, z: 0 }, c: -yMinM };
}

export function boxKeepOut(min: Vec3, max: Vec3): Aabb {
  return { kind: "aabb", min, max };
}

/** Sample a pan/tilt sweep and report first blanking hit index, or -1. */
export function firstBlankAlongSweep(
  origins: readonly Vec3[],
  directions: readonly Vec3[],
  volumes: readonly KeepOut[],
  maxLength: number,
): number {
  const n = Math.min(origins.length, directions.length);
  for (let i = 0; i < n; i++) {
    if (rayHitsAny({ origin: origins[i], direction: directions[i] }, volumes, maxLength)) return i;
  }
  return -1;
}

export function pointOnRay(ray: Ray3, t: number): Vec3 {
  return rayPoint({ origin: ray.origin, direction: normalize(ray.direction) }, t);
}

export function offsetOrigin(origin: Vec3, delta: Vec3): Vec3 {
  return { x: origin.x + delta.x, y: origin.y + delta.y, z: origin.z + delta.z };
}

export function scaleDirection(dir: Vec3, s: number): Vec3 {
  return scale(dir, s);
}

export function toward(from: Vec3, to: Vec3): Vec3 {
  return sub(to, from);
}
