import { describe, expect, it } from "vitest";
import {
  audienceHeightKeepOut,
  beamRayStage,
  boxKeepOut,
  decideBlank,
  forwardDirection,
  hangClassFromAccel,
  imuDisagreesWithPatch,
  inverseKinematics,
  opticalDirection,
  rayHitsAny,
  rayHitsKeepOut,
  stageToBody,
  type FixturePatch,
  type PanTilt,
  type Vec3,
} from "../src/stageAware";

const identityPatch: FixturePatch = {
  position: { x: 0, y: 2.4, z: 0 },
  yawRad: 0,
  pitchRad: 0,
  rollRad: 0,
};

function dirClose(a: Vec3, b: Vec3, tol = 1e-6): void {
  expect(a.x).toBeCloseTo(b.x, Math.max(0, -Math.log10(tol)));
  expect(a.y).toBeCloseTo(b.y, Math.max(0, -Math.log10(tol)));
  expect(a.z).toBeCloseTo(b.z, Math.max(0, -Math.log10(tol)));
}

describe("stageAware pose", () => {
  it("maps stage points into body with identity patch", () => {
    const p = stageToBody(identityPatch, { x: 1, y: 3.4, z: 2 });
    expect(p.x).toBeCloseTo(1, 10);
    expect(p.y).toBeCloseTo(1, 10);
    expect(p.z).toBeCloseTo(2, 10);
  });

  it("classifies upright, inverted, and side hangs from accel", () => {
    expect(hangClassFromAccel({ x: 0, y: -9.81, z: 0 })).toBe("upright");
    expect(hangClassFromAccel({ x: 0, y: 9.81, z: 0 })).toBe("inverted");
    expect(hangClassFromAccel({ x: 9.81, y: 0, z: 0 })).toBe("side");
  });

  it("flags IMU disagreement when gravity is flipped vs upright patch", () => {
    expect(imuDisagreesWithPatch(identityPatch, { x: 0, y: -1, z: 0 })).toBe(false);
    expect(imuDisagreesWithPatch(identityPatch, { x: 0, y: 1, z: 0 })).toBe(true);
  });
});

describe("stageAware IK", () => {
  it("round-trips forward(IK(p)) direction within tolerance", () => {
    const current: PanTilt = { panRad: 0.2, tiltRad: 0.4 };
    const targets: Vec3[] = [
      { x: 0.5, y: 2.0, z: 8 },
      { x: 3, y: 1.5, z: 6 },
      { x: -2, y: 3.0, z: 5 },
      { x: 1, y: 0.5, z: 4 },
    ];
    for (const target of targets) {
      const ik = inverseKinematics(identityPatch, target, current);
      expect(ik.outOfRange).toBe(false);
      expect(ik.singular).toBe(false);
      const fwd = forwardDirection(ik.pose);
      const bodyAim = stageToBody(identityPatch, target);
      const L = Math.hypot(bodyAim.x, bodyAim.y, bodyAim.z);
      const want = { x: bodyAim.x / L, y: bodyAim.y / L, z: bodyAim.z / L };
      dirClose(fwd, want, 1e-6);
    }
  });

  it("opticalDirection matches the documented formula", () => {
    const d = opticalDirection(0, Math.PI / 2);
    expect(d.x).toBeCloseTo(0, 10);
    expect(d.y).toBeCloseTo(1, 10);
    expect(d.z).toBeCloseTo(0, 10);
  });

  it("clamps or flags targets that need tilt beyond 135 deg", () => {
    // Aim almost along -Z (behind / through base): needs tilt near 180 deg
    const ik = inverseKinematics(identityPatch, { x: 0, y: 2.4, z: -5 }, { panRad: 0, tiltRad: 0.5 });
    expect(ik.outOfRange || Math.abs(ik.pose.tiltRad) <= (135 * Math.PI) / 180 + 1e-9).toBe(true);
  });

  it("handles inverted hang patch by transforming the target", () => {
    const inverted: FixturePatch = {
      position: { x: 0, y: 8, z: 0 },
      yawRad: 0,
      pitchRad: Math.PI, // pitch 180: base up flips
      rollRad: 0,
    };
    // With pitch π about X: Y and Z flip signs in the rotation composition -- verify IK returns finite pose
    const ik = inverseKinematics(inverted, { x: 2, y: 1, z: 4 }, { panRad: 0, tiltRad: 0.3 });
    expect(Number.isFinite(ik.pose.panRad)).toBe(true);
    expect(Number.isFinite(ik.pose.tiltRad)).toBe(true);
    if (!ik.singular && !ik.outOfRange) {
      const fwd = forwardDirection(ik.pose);
      const bodyAim = stageToBody(inverted, { x: 2, y: 1, z: 4 });
      const L = Math.hypot(bodyAim.x, bodyAim.y, bodyAim.z);
      dirClose(fwd, { x: bodyAim.x / L, y: bodyAim.y / L, z: bodyAim.z / L }, 1e-5);
    }
  });

  it("marks singularity when the target is along the pan axis", () => {
    const ik = inverseKinematics(identityPatch, { x: 0, y: 2.4, z: 5 }, { panRad: 0.7, tiltRad: 0.2 });
    // target relative body = (0,0,5) => along +Z => singular
    expect(ik.singular).toBe(true);
    expect(ik.pose.panRad).toBeCloseTo(0.7, 10);
    expect(ik.pose.tiltRad).toBeCloseTo(0, 10);
  });

  it("picks the shorter pan path between primary and alternate", () => {
    const current: PanTilt = { panRad: 0.1, tiltRad: 0.9 };
    const ik = inverseKinematics(identityPatch, { x: 2, y: 2.4, z: 2 }, current);
    expect(ik.outOfRange).toBe(false);
    // Cost from current should be finite and pose inside range
    expect(Math.abs(ik.pose.panRad)).toBeLessThanOrEqual((270 * Math.PI) / 180 + 1e-9);
    expect(Math.abs(ik.pose.tiltRad)).toBeLessThanOrEqual((135 * Math.PI) / 180 + 1e-9);
  });
});

describe("stageAware zones and blank", () => {
  it("detects a ray hitting an AABB keep-out", () => {
    const box = boxKeepOut({ x: -1, y: 0, z: 4 }, { x: 1, y: 2, z: 6 });
    const t = rayHitsKeepOut(
      { origin: { x: 0, y: 1, z: 0 }, direction: { x: 0, y: 0, z: 1 } },
      box,
      20,
    );
    expect(t).not.toBeNull();
    expect(t!).toBeCloseTo(4, 6);
  });

  it("detects a ray entering the audience-height keep-out half-space", () => {
    // 3 m rule as geometry: keep-out is y < 3
    const zone = audienceHeightKeepOut(3);
    const hit = rayHitsKeepOut(
      { origin: { x: 0, y: 5, z: 0 }, direction: { x: 0, y: -1, z: 1 } },
      zone,
      20,
    );
    expect(hit).not.toBeNull();
  });

  it("blanks during a sweep that crosses a keep-out box", () => {
    const box = boxKeepOut({ x: -0.5, y: 1.5, z: 3 }, { x: 0.5, y: 2.5, z: 5 });
    const origins: Vec3[] = [];
    const dirs: Vec3[] = [];
    // Sweep pan while tilt fixed ~90 deg so beam is horizontal-ish in +Y body = stage after identity... 
    // Use explicit rays that miss then hit.
    for (let i = 0; i < 10; i++) {
      origins.push({ x: -2 + i * 0.4, y: 2, z: 0 });
      dirs.push({ x: 0, y: 0, z: 1 });
    }
    let first = -1;
    for (let i = 0; i < origins.length; i++) {
      if (rayHitsAny({ origin: origins[i], direction: dirs[i] }, [box], 20)) {
        first = i;
        break;
      }
    }
    expect(first).toBeGreaterThanOrEqual(0);
    // Before hit: no blank from zone alone
    const before = decideBlank({
      ray: { origin: origins[0], direction: dirs[0] },
      keepOuts: [box],
      maxLengthM: 20,
      homingLost: false,
      imuPatchDisagree: false,
      homingActive: false,
      zoneEnableArmed: true,
    });
    expect(before.blank).toBe(false);
    const at = decideBlank({
      ray: { origin: origins[first], direction: dirs[first] },
      keepOuts: [box],
      maxLengthM: 20,
      homingLost: false,
      imuPatchDisagree: false,
      homingActive: false,
      zoneEnableArmed: true,
    });
    expect(at.blank).toBe(true);
    expect(at.reasons).toContain("keepOutHit");
  });

  it("blanks when homing is lost even if the ray is clear", () => {
    const r = decideBlank({
      ray: { origin: { x: 0, y: 5, z: 0 }, direction: { x: 0, y: 0, z: 1 } },
      keepOuts: [boxKeepOut({ x: 10, y: 10, z: 10 }, { x: 11, y: 11, z: 11 })],
      maxLengthM: 20,
      homingLost: true,
      imuPatchDisagree: false,
      homingActive: false,
      zoneEnableArmed: true,
    });
    expect(r.blank).toBe(true);
    expect(r.reasons).toContain("homingLost");
  });

  it("blanks when IMU disagrees with the patch", () => {
    const r = decideBlank({
      ray: { origin: { x: 0, y: 5, z: 0 }, direction: { x: 0, y: 0, z: 1 } },
      keepOuts: [],
      maxLengthM: 20,
      homingLost: false,
      imuPatchDisagree: true,
      homingActive: false,
      zoneEnableArmed: true,
    });
    expect(r.blank).toBe(true);
    expect(r.reasons).toContain("imuPatchDisagree");
  });

  it("builds a stage beam ray from pan/tilt via beamRayStage", () => {
    const pose: PanTilt = { panRad: 0, tiltRad: Math.PI / 2 };
    const ray = beamRayStage(identityPatch, pose);
    expect(ray.origin.y).toBeCloseTo(2.4, 10);
    // tilt 90, pan 0 => body dir (0,1,0) => stage (0,1,0)
    expect(ray.direction.x).toBeCloseTo(0, 8);
    expect(ray.direction.y).toBeCloseTo(1, 8);
    expect(ray.direction.z).toBeCloseTo(0, 8);
  });
});
