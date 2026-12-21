---- MODULE indexer_remontoire ----
\* Formal control-state model for ED-IBS spring-swing indexer and remontoire
\* (D-07, D-20, D-22 15 ms step, cam-notch latch, remontoire band, D-30 lash
\* window, and fault lockout).
\*
\* Architecture model only. Not hardware validation or safety certification.

VARIABLES
  indexerState,
  latch,
  remontoire,
  lashWindow,
  beam,
  faultKind

vars == <<indexerState, latch, remontoire, lashWindow, beam, faultKind>>

IndexerStates == {"idle", "cocking", "cocked", "stepping", "settled", "fault"}
LatchStates == {"locked", "released"}
RemontoireBands == {"empty", "low", "nominal", "clutch_slip"}
LashWindows == {"settled", "within_lash"}
BeamStates == {"lit", "blanked"}
FaultKinds == {"none", "latch_fault", "overshoot_fault"}

TypeOK ==
  /\ indexerState \in IndexerStates
  /\ latch \in LatchStates
  /\ remontoire \in RemontoireBands
  /\ lashWindow \in LashWindows
  /\ beam \in BeamStates
  /\ faultKind \in FaultKinds

Init ==
  /\ indexerState = "idle"
  /\ latch = "locked"
  /\ remontoire = "empty"
  /\ lashWindow = "settled"
  /\ beam = "blanked"
  /\ faultKind = "none"

\* Remontoire winding transitions (nominal 2.8e-3 N*m, clutch slip 4.2e-3 N*m working).
WindRemontoire ==
  /\ indexerState # "fault"
  /\ remontoire \in {"empty", "low"}
  /\ remontoire' = IF remontoire = "empty" THEN "low" ELSE "nominal"
  /\ UNCHANGED <<indexerState, latch, lashWindow, beam, faultKind>>

SlipClutch ==
  /\ indexerState # "fault"
  /\ remontoire = "nominal"
  /\ remontoire' = "clutch_slip"
  /\ UNCHANGED <<indexerState, latch, lashWindow, beam, faultKind>>

\* Spring-swing cocking cycle (D-07 / D-20 / D-22).
BeginCock ==
  /\ faultKind = "none"
  /\ indexerState \in {"idle", "settled"}
  /\ remontoire \in {"nominal", "clutch_slip"}
  /\ latch = "locked"
  /\ indexerState' = "cocking"
  /\ UNCHANGED <<latch, remontoire, lashWindow, beam, faultKind>>

FinishCock ==
  /\ faultKind = "none"
  /\ indexerState = "cocking"
  /\ latch = "locked"
  /\ indexerState' = "cocked"
  /\ UNCHANGED <<latch, remontoire, lashWindow, beam, faultKind>>

\* D-30 backlash / elastic-windup settle gate.
EnterBacklash ==
  /\ faultKind = "none"
  /\ indexerState = "cocked"
  /\ lashWindow = "settled"
  /\ lashWindow' = "within_lash"
  /\ UNCHANGED <<indexerState, latch, remontoire, beam, faultKind>>

SettleBacklash ==
  /\ faultKind = "none"
  /\ lashWindow = "within_lash"
  /\ lashWindow' = "settled"
  /\ UNCHANGED <<indexerState, latch, remontoire, beam, faultKind>>

\* Atomic release: only when cocked, remontoire charged, lash settled, no fault.
\* Blanks beam and unlocks latch in the same transition.
ReleaseStep ==
  /\ faultKind = "none"
  /\ indexerState = "cocked"
  /\ remontoire \in {"nominal", "clutch_slip"}
  /\ lashWindow = "settled"
  /\ latch = "locked"
  /\ indexerState' = "stepping"
  /\ latch' = "released"
  /\ beam' = "blanked"
  /\ remontoire' = "low"
  /\ UNCHANGED <<lashWindow, faultKind>>

\* Step completes (15 ms nominal half-cycle): latch re-engages, beam stays blanked.
FinishStep ==
  /\ faultKind = "none"
  /\ indexerState = "stepping"
  /\ latch = "released"
  /\ indexerState' = "settled"
  /\ latch' = "locked"
  /\ beam' = "blanked"
  /\ UNCHANGED <<remontoire, lashWindow, faultKind>>

\* Unblank only when idle or settled, latch locked, and fault-free.
UnblankAfterSettle ==
  /\ faultKind = "none"
  /\ indexerState \in {"idle", "settled"}
  /\ latch = "locked"
  /\ beam = "blanked"
  /\ beam' = "lit"
  /\ UNCHANGED <<indexerState, latch, remontoire, lashWindow, faultKind>>

\* Any latch or overshoot fault immediately locks latch, blanks beam, and enters fault lockout.
TriggerFault(kind) ==
  /\ faultKind = "none"
  /\ kind \in {"latch_fault", "overshoot_fault"}
  /\ indexerState' = "fault"
  /\ latch' = "locked"
  /\ beam' = "blanked"
  /\ faultKind' = kind
  /\ UNCHANGED <<remontoire, lashWindow>>

\* Explicit operator/watchdog reset from fault lockout keeps beam blanked and latch locked.
ClearFaultReset ==
  /\ indexerState = "fault"
  /\ faultKind # "none"
  /\ indexerState' = "idle"
  /\ latch' = "locked"
  /\ beam' = "blanked"
  /\ faultKind' = "none"
  /\ lashWindow' = "settled"
  /\ UNCHANGED remontoire

Next ==
  \/ WindRemontoire
  \/ SlipClutch
  \/ BeginCock
  \/ FinishCock
  \/ EnterBacklash
  \/ SettleBacklash
  \/ ReleaseStep
  \/ FinishStep
  \/ UnblankAfterSettle
  \/ \E k \in {"latch_fault", "overshoot_fault"} : TriggerFault(k)
  \/ ClearFaultReset

Spec == Init /\ [][Next]_vars

\* ---- Hold invariants ----

NoReleaseWhileUnloadedOrFaulted ==
  (latch = "released") =>
    (indexerState = "stepping" /\ faultKind = "none" /\ remontoire # "empty" /\ lashWindow = "settled")

BeamBlankedDuringStepAndFault ==
  (indexerState \in {"stepping", "fault"}) => (beam = "blanked")

FaultLockoutEngagesLatchAndBlanks ==
  (faultKind # "none") =>
    (indexerState = "fault" /\ latch = "locked" /\ beam = "blanked")

BacklashBlocksRelease ==
  (lashWindow = "within_lash") => (latch = "locked")

StarvedRemontoireCannotRelease ==
  (remontoire = "empty") => (latch = "locked")

====
