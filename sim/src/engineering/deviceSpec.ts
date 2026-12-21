/**
 * Typed read-only facade over the generated ED-IBS engineering snapshot.
 * Pure TypeScript module decoupled from any UI or 3D viewer code.
 */

import {
  GENERATED_ENGINEERING_SPECS,
  type GeneratedEngineeringSpecs,
} from "./generatedSpecs";

export { GENERATED_ENGINEERING_SPECS };
export type { GeneratedEngineeringSpecs };

export const NOT_CLAIMED_NOTICE =
  "Theoretical [T]/[C]/[S] design numbers only. Not hardware-validated, not machine-ready CAD, and not safety-certified.";

export type BaselineEngineeringSummary = GeneratedEngineeringSpecs["baselineCob56"];
export type CompactEngineeringSummary = GeneratedEngineeringSpecs["compactLaser38"];
export type AuditSummary = GeneratedEngineeringSpecs["auditSummary"];

export function getBaselineSummary(): BaselineEngineeringSummary {
  return GENERATED_ENGINEERING_SPECS.baselineCob56;
}

export function getCompactSummary(): CompactEngineeringSummary {
  return GENERATED_ENGINEERING_SPECS.compactLaser38;
}

export function getOpenDecisions(): {
  baseline: readonly string[];
  compact: readonly string[];
  totalOpen: number;
} {
  return {
    baseline: GENERATED_ENGINEERING_SPECS.openBaselineDecisions,
    compact: GENERATED_ENGINEERING_SPECS.openCompactDecisions,
    totalOpen: GENERATED_ENGINEERING_SPECS.auditSummary.open_decisions_count,
  };
}
