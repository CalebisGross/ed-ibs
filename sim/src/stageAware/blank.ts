import type { BlankInput, BlankResult } from "./types";
import { rayHitsAny } from "./zones";

/**
 * Combined blank decision for one tick.
 * Design concept only. Not a certified safety function.
 */
export function decideBlank(input: BlankInput): BlankResult {
  const reasons: string[] = [];

  if (input.homingActive) reasons.push("homingActive");
  if (input.homingLost) reasons.push("homingLost");
  if (input.imuPatchDisagree) reasons.push("imuPatchDisagree");

  if (input.zoneEnableArmed) {
    if (rayHitsAny(input.ray, input.keepOuts, input.maxLengthM)) {
      reasons.push("keepOutHit");
    }
  }

  return { blank: reasons.length > 0, reasons };
}
