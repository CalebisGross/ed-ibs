import { bodyToStage, directionBodyToStage, normalize, stageToBody } from "./pose";
import {
  PAN_MAX,
  PAN_MIN,
  SINGULAR_SIN_EPS,
  TILT_MAX,
  TILT_MIN,
  type FixturePatch,
  type IkResult,
  type PanTilt,
  type Vec3,
} from "./types";

/**
 * Optical axis in fixture body after pan φ (about +Z) and tilt θ (about +X).
 * At θ = 0 the axis is +Z (parallel to pan): singularity for pan.
 */
export function opticalDirection(panRad: number, tiltRad: number): Vec3 {
  const sP = Math.sin(panRad);
  const cP = Math.cos(panRad);
  const sT = Math.sin(tiltRad);
  const cT = Math.cos(tiltRad);
  return { x: -sP * sT, y: cP * sT, z: cT };
}

/** Optional small galvo offset in head frame. */
export function applyGalvo(dir: Vec3, galvoXRad: number, galvoYRad: number): Vec3 {
  const z = normalize(dir);
  const tmp = Math.abs(z.z) < 0.9 ? { x: 0, y: 0, z: 1 } : { x: 1, y: 0, z: 0 };
  const x = normalize({
    x: tmp.y * z.z - tmp.z * z.y,
    y: tmp.z * z.x - tmp.x * z.z,
    z: tmp.x * z.y - tmp.y * z.x,
  });
  const y = {
    x: z.y * x.z - z.z * x.y,
    y: z.z * x.x - z.x * x.z,
    z: z.x * x.y - z.y * x.x,
  };
  return normalize({
    x: z.x + galvoXRad * x.x + galvoYRad * y.x,
    y: z.y + galvoXRad * x.y + galvoYRad * y.y,
    z: z.z + galvoXRad * x.z + galvoYRad * y.z,
  });
}

function wrapPi(a: number): number {
  let x = a;
  while (x <= -Math.PI) x += 2 * Math.PI;
  while (x > Math.PI) x -= 2 * Math.PI;
  return x;
}

function wrapToNear(value: number, reference: number): number {
  let x = value;
  while (x - reference > Math.PI) x -= 2 * Math.PI;
  while (x - reference < -Math.PI) x += 2 * Math.PI;
  const candidates = [x, x + 2 * Math.PI, x - 2 * Math.PI];
  let best = x;
  let bestCost = Infinity;
  for (const c of candidates) {
    if (c < PAN_MIN - 1e-9 || c > PAN_MAX + 1e-9) continue;
    const cost = Math.abs(c - reference);
    if (cost < bestCost) {
      bestCost = cost;
      best = c;
    }
  }
  return best;
}

function inPanTiltRange(p: PanTilt): boolean {
  return (
    p.panRad >= PAN_MIN - 1e-9 &&
    p.panRad <= PAN_MAX + 1e-9 &&
    p.tiltRad >= TILT_MIN - 1e-9 &&
    p.tiltRad <= TILT_MAX + 1e-9
  );
}

function pathCost(from: PanTilt, to: PanTilt): number {
  return Math.abs(wrapPi(to.panRad - from.panRad)) + Math.abs(to.tiltRad - from.tiltRad);
}

export function inverseKinematicsBody(dirIn: Vec3, current: PanTilt): IkResult {
  const dir = normalize(dirIn);
  if (dir.x === 0 && dir.y === 0 && dir.z === 0) {
    return { pose: current, alternate: null, singular: true, outOfRange: false, chosen: -1 };
  }

  const z = Math.min(1, Math.max(-1, dir.z));
  const tiltAbs = Math.acos(z);
  const sinT = Math.sin(tiltAbs);

  if (sinT < SINGULAR_SIN_EPS) {
    let tiltRad = z >= 0 ? 0 : TILT_MAX;
    const pose = { panRad: current.panRad, tiltRad };
    return {
      pose,
      alternate: null,
      singular: true,
      outOfRange: !inPanTiltRange(pose),
      chosen: 0,
    };
  }

  const pan0 = Math.atan2(-dir.x, dir.y);
  const primary: PanTilt = { panRad: wrapToNear(pan0, current.panRad), tiltRad: tiltAbs };
  const alternate: PanTilt = {
    panRad: wrapToNear(pan0 + Math.PI, current.panRad),
    tiltRad: -tiltAbs,
  };

  const candidates: PanTilt[] = [];
  const consider = (p: PanTilt) => {
    if (inPanTiltRange(p)) candidates.push(p);
    for (const shift of [2 * Math.PI, -2 * Math.PI]) {
      const q = { panRad: p.panRad + shift, tiltRad: p.tiltRad };
      if (inPanTiltRange(q)) candidates.push(q);
    }
  };
  consider(primary);
  consider(alternate);

  if (candidates.length === 0) {
    return {
      pose: {
        panRad: Math.min(PAN_MAX, Math.max(PAN_MIN, primary.panRad)),
        tiltRad: Math.min(TILT_MAX, Math.max(TILT_MIN, primary.tiltRad)),
      },
      alternate: inPanTiltRange(alternate) ? alternate : null,
      singular: false,
      outOfRange: true,
      chosen: -1,
    };
  }

  let best = candidates[0];
  let bestIdx = 0;
  let bestCost = pathCost(current, best);
  for (let i = 1; i < candidates.length; i++) {
    const cost = pathCost(current, candidates[i]);
    if (cost < bestCost - 1e-12) {
      best = candidates[i];
      bestCost = cost;
      bestIdx = i;
    }
  }

  return {
    pose: best,
    alternate: inPanTiltRange(alternate) ? alternate : null,
    singular: false,
    outOfRange: false,
    chosen: bestIdx,
  };
}

/** Aim optical axis from fixture origin toward a stage-space target. */
export function inverseKinematics(patch: FixturePatch, targetStage: Vec3, current: PanTilt): IkResult {
  return inverseKinematicsBody(stageToBody(patch, targetStage), current);
}

export function forwardDirection(pose: PanTilt): Vec3 {
  return opticalDirection(pose.panRad, pose.tiltRad);
}

export function beamRayStage(
  patch: FixturePatch,
  pose: PanTilt,
  galvoXRad = 0,
  galvoYRad = 0,
): { origin: Vec3; direction: Vec3 } {
  const dirBody = applyGalvo(opticalDirection(pose.panRad, pose.tiltRad), galvoXRad, galvoYRad);
  return {
    origin: bodyToStage(patch, { x: 0, y: 0, z: 0 }),
    direction: directionBodyToStage(patch, dirBody),
  };
}
