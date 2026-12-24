import { describe, expect, it } from "vitest";
import {
  BORE_DIAMETER_M,
  DT_S,
  GRAVITY_SHIFT_TARGET_M,
  I_ANNULUS_KG_M2,
  K_BASE_N_M_PER_RAD,
  L0_M,
  L_MIN_M,
  MASS_KG,
  R_INNER_M,
  R_OUTER_M,
  SOURCE_AMPLITUDE_TARGET_DEG,
  SOURCE_BLANK_DEG,
  SOURCE_ENDURANCE_MPA,
  SOURCE_FACET_COUNT,
  SOURCE_FACET_TILT_DEG,
  SOURCE_LEAF_COUNT,
  SOURCE_LIFT_DEG,
  SOURCE_Q,
  SOURCE_TOOTH_COUNT,
  SOURCE_YOUNG_TI_PA,
} from "../src/physics/constants";
import {
  GENERATED_ENGINEERING_SPECS,
  NOT_CLAIMED_NOTICE,
  getBaselineSummary,
  getCompactSummary,
  getOpenDecisions,
} from "../src/engineering/deviceSpec";

describe("generated engineering artifacts", () => {
  it("matches baseline physics constants from sim/src/physics/constants.ts", () => {
    const base = getBaselineSummary();
    expect(base.configId).toBe("baseline-cob-56");
    expect(base.dtS).toBe(DT_S);
    expect(base.massKg).toBe(MASS_KG);
    expect(base.rOuterM).toBe(R_OUTER_M);
    expect(base.rInnerM).toBe(R_INNER_M);
    expect(base.clearBoreMm).toBe(BORE_DIAMETER_M * 1000);
    expect(base.ringInertiaKgM2).toBeCloseTo(I_ANNULUS_KG_M2, 8);
    expect(base.kBaseNmPerRad).toBe(K_BASE_N_M_PER_RAD);
    expect(base.l0M).toBe(L0_M);
    expect(base.lMinSpecM).toBe(L_MIN_M);
    expect(base.sourceQ).toBe(SOURCE_Q);
    expect(base.sourceLiftDeg).toBe(SOURCE_LIFT_DEG);
    expect(base.sourceBlankDeg).toBe(SOURCE_BLANK_DEG);
    expect(base.sourceFacetTiltDeg).toBe(SOURCE_FACET_TILT_DEG);
    expect(base.sourceAmplitudeTargetDeg).toBe(SOURCE_AMPLITUDE_TARGET_DEG);
    expect(base.sourceEnduranceMpa).toBe(SOURCE_ENDURANCE_MPA);
    expect(base.sourceYoungTiPa).toBe(SOURCE_YOUNG_TI_PA);
    expect(base.sourceToothCount).toBe(SOURCE_TOOTH_COUNT);
    expect(base.sourceFacetCount).toBe(SOURCE_FACET_COUNT);
    expect(base.sourceLeafCount).toBe(SOURCE_LEAF_COUNT);
    expect(base.gravityShiftTargetM).toBe(GRAVITY_SHIFT_TARGET_M);
    expect(base.f0Hz).toBeCloseTo(8.001, 2);
    expect(base.undrivenBlankDurationS).toBeCloseTo(0.004652, 5);
  });

  it("exposes compact laser ~25x volume reduction and mover disturbance metrics", () => {
    const compact = getCompactSummary();
    expect(compact.configId).toBe("compact-laser-38");
    expect(compact.clearBoreMm).toBe(6);
    expect(compact.chassisOdMm).toBeCloseTo(38.1, 4);
    expect(compact.chassisLenMm).toBe(110);
    expect(compact.volumeRatioVsBaseline).toBeGreaterThan(20);
    expect(compact.moverAlphaMaxDegS2).toBeGreaterThan(0);
    expect(compact.doveDiagonalMm).toBeCloseTo(Math.SQRT2 * 5, 4);
  });

  it("preserves OPEN baseline and D-N1..D-N18 compact decisions without resolving them", () => {
    const open = getOpenDecisions();
    for (const id of ["D-21", "D-26", "D-30", "D-31", "D-33", "D-34", "D-35", "D-36", "D-37", "D-39"]) {
      expect(open.baseline).toContain(id);
    }
    expect(open.compact).toHaveLength(18);
    for (let i = 1; i <= 18; i++) {
      expect(open.compact).toContain(`D-N${i}`);
    }
    expect(open.totalOpen).toBe(open.baseline.length + open.compact.length);
  });

  it("carries explicit not-hardware-validated provenance notices", () => {
    expect(GENERATED_ENGINEERING_SPECS.provenanceNote.toLowerCase()).toContain("not hardware-validated");
    expect(NOT_CLAIMED_NOTICE.toLowerCase()).toContain("not hardware-validated");
    expect(GENERATED_ENGINEERING_SPECS.provenanceNote).not.toContain("\u2014");
  });
});
