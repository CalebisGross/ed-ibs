import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import {
  DT_S,
  I_ANNULUS_KG_M2,
  K_BASE_N_M_PER_RAD,
  SOURCE_Q,
} from "../src/physics/constants";
import {
  advanceToTime,
  createInitialState,
  step,
  type SolverParams,
  type SolverState,
} from "../src/physics/EscapementSolver";
import {
  energyBalanceTorque,
  referenceBaselineDamping,
} from "../src/physics/referenceModel";
import { degToRad } from "../src/physics/units";

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");

interface DumpState {
  t: number;
  step: number;
  theta: number;
  omega: number;
  validBeats: number;
  rawCrossings: number;
  lastBlankDuration: number | null;
  blankEventCount: number;
  lastHalfPeriod: number | null;
  prevHalfPeriod: number | null;
  beatError: number | null;
  mechAngle: number;
  opticalAngle: number;
}

interface DumpCase {
  final: DumpState;
  samples: DumpState[];
}

function freeParams(): SolverParams {
  return {
    inertia: I_ANNULUS_KG_M2,
    stiffness: K_BASE_N_M_PER_RAD,
    c0: 0,
    cEddy: 0,
    torqueMagnitude: 0,
    liftHalfAngle: degToRad(3.5),
    blankHalfAngle: degToRad(2.1),
    unlockAmplitude: degToRad(3.5),
    toothCount: 15,
    omegaEpsilon: 1e-6,
  };
}

function snapshot(state: SolverState): DumpState {
  return {
    t: state.t,
    step: state.step,
    theta: state.theta,
    omega: state.omega,
    validBeats: state.validBeats,
    rawCrossings: state.rawCrossings,
    lastBlankDuration: state.lastBlankDuration,
    blankEventCount: state.blankEventCount,
    lastHalfPeriod: state.lastHalfPeriod,
    prevHalfPeriod: state.prevHalfPeriod,
    beatError: state.beatError,
    mechAngle: state.mechAngle,
    opticalAngle: state.opticalAngle,
  };
}

function runTsCase(
  params: SolverParams,
  theta0: number,
  omega0: number,
  tTarget: number,
  sampleEvery: number,
): DumpCase {
  let state = createInitialState(theta0, omega0, params.blankHalfAngle);
  const samples = [snapshot(state)];
  const targetStep = Math.floor(tTarget / DT_S + 1e-12);
  while (state.step < targetStep) {
    state = step(state, params, DT_S);
    if (sampleEvery > 0 && (state.step % sampleEvery === 0 || state.step === targetStep)) {
      samples.push(snapshot(state));
    }
  }
  const checked = advanceToTime(createInitialState(theta0, omega0, params.blankHalfAngle), params, tTarget, DT_S);
  expect(checked.step).toBe(state.step);
  expect(checked.theta).toBe(state.theta);
  expect(checked.omega).toBe(state.omega);
  return { final: snapshot(state), samples };
}

function pythonEnv(): NodeJS.ProcessEnv {
  return {
    ...process.env,
    PYTHONPATH: [path.join(repoRoot, "hardware/engine"), process.env.PYTHONPATH ?? ""]
      .filter(Boolean)
      .join(path.delimiter),
  };
}

function resolvePython(): string {
  const candidates: string[] = [];
  if (process.env.ED_IBS_ENGINEERING_PYTHON) candidates.push(process.env.ED_IBS_ENGINEERING_PYTHON);
  if (process.env.HOME) {
    candidates.push(path.join(process.env.HOME, ".local/share/ed-ibs/engineering-venv/bin/python"));
  }
  candidates.push("python3");
  for (const py of candidates) {
    const probe = spawnSync(py, ["-c", "import ed_ibs_engine.escapement_parity_dump"], {
      encoding: "utf8",
      env: pythonEnv(),
    });
    if (probe.status === 0) return py;
  }
  throw new Error(
    "Live Python EscapementSolver dump is required for TS parity. Install python3 and set PYTHONPATH=hardware/engine.",
  );
}

function runPythonDump(payload: unknown): { cases: Record<string, DumpCase> } {
  const py = resolvePython();
  const result = spawnSync(py, ["-m", "ed_ibs_engine.escapement_parity_dump"], {
    encoding: "utf8",
    input: JSON.stringify(payload),
    env: pythonEnv(),
  });
  if (result.status !== 0) {
    throw new Error(`Python parity dump failed (${result.status}): ${result.stderr || result.stdout}`);
  }
  return JSON.parse(result.stdout) as { cases: Record<string, DumpCase> };
}

function expectClose(actual: number | null, expected: number | null, label: string): void {
  if (actual === null || expected === null) {
    expect(actual, label).toBe(expected);
    return;
  }
  expect(Math.abs(actual - expected), label).toBeLessThan(1e-9);
}

function compareCase(tsCase: DumpCase, pyCase: DumpCase, name: string): void {
  expect(tsCase.samples.length, `${name} sample count`).toBe(pyCase.samples.length);
  for (let i = 0; i < tsCase.samples.length; i += 1) {
    const a = tsCase.samples[i];
    const b = pyCase.samples[i];
    expect(a.step, `${name} sample ${i} step`).toBe(b.step);
    expectClose(a.t, b.t, `${name} sample ${i} t`);
    expectClose(a.theta, b.theta, `${name} sample ${i} theta`);
    expectClose(a.omega, b.omega, `${name} sample ${i} omega`);
    expect(a.validBeats, `${name} sample ${i} validBeats`).toBe(b.validBeats);
    expect(a.rawCrossings, `${name} sample ${i} rawCrossings`).toBe(b.rawCrossings);
    expect(a.blankEventCount, `${name} sample ${i} blankEventCount`).toBe(b.blankEventCount);
    expectClose(a.lastBlankDuration, b.lastBlankDuration, `${name} sample ${i} lastBlankDuration`);
    expectClose(a.lastHalfPeriod, b.lastHalfPeriod, `${name} sample ${i} lastHalfPeriod`);
    expectClose(a.prevHalfPeriod, b.prevHalfPeriod, `${name} sample ${i} prevHalfPeriod`);
    expectClose(a.mechAngle, b.mechAngle, `${name} sample ${i} mechAngle`);
    expectClose(a.opticalAngle, b.opticalAngle, `${name} sample ${i} opticalAngle`);
  }
}

describe("live TypeScript vs Python RK4 EscapementSolver parity", () => {
  it("matches free, decaying, and driven trajectories within 1e-9", () => {
    const amp = degToRad(18);
    const free = freeParams();
    const decay: SolverParams = { ...free, c0: referenceBaselineDamping(SOURCE_Q) };
    const driven: SolverParams = {
      ...decay,
      torqueMagnitude: energyBalanceTorque({
        stiffness: free.stiffness,
        q: SOURCE_Q,
        liftHalfRad: free.liftHalfAngle,
        amplitudeRad: amp,
      }),
    };
    const sampleEvery = 400;
    const tsCases = {
      free: runTsCase(free, amp, 0, 0.5, sampleEvery),
      decay: runTsCase(decay, amp, 0, 15, sampleEvery),
      driven: runTsCase(driven, amp, 0, 2, sampleEvery),
    };
    const py = runPythonDump({
      dt: DT_S,
      sampleEvery,
      cases: {
        free: { params: free, theta0: amp, omega0: 0, tTarget: 0.5 },
        decay: { params: decay, theta0: amp, omega0: 0, tTarget: 15 },
        driven: { params: driven, theta0: amp, omega0: 0, tTarget: 2 },
      },
    });
    compareCase(tsCases.free, py.cases.free, "free");
    compareCase(tsCases.decay, py.cases.decay, "decay");
    compareCase(tsCases.driven, py.cases.driven, "driven");
    expect(tsCases.free.final.lastBlankDuration).not.toBeNull();
    expect(tsCases.driven.final.validBeats).toBeGreaterThan(0);
  });
});
