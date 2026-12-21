---- MODULE power_cut_blanking ----
EXTENDS Naturals
\* Formal control-state model for ED-IBS mains loss, E-stop, source-off blanking,
\* 1-step reserve, Q ~ 350 coast-down, DMX spiral interlock, and transit lock
\* (D-23, D-33, D-34, D-35).
\*
\* Architecture model only. Not hardware validation or safety certification.

VARIABLES
  mains,
  estop,
  reserve,
  transitLock,
  osc,
  dmxSpiral,
  source,
  beam,
  postCutSteps

vars == <<mains, estop, reserve, transitLock, osc, dmxSpiral, source, beam, postCutSteps>>

TypeOK ==
  /\ mains \in {"on", "lost"}
  /\ estop \in {"clear", "tripped"}
  /\ reserve \in {"charged", "spent"}
  /\ transitLock \in {"open", "locked"}
  /\ osc \in {"driven", "coasting", "stopped"}
  /\ dmxSpiral \in {"off", "active"}
  /\ source \in {"lit", "off"}
  /\ beam \in {"lit", "blanked"}
  /\ postCutSteps \in 0..1

Init ==
  /\ mains = "on"
  /\ estop = "clear"
  /\ reserve = "charged"
  /\ transitLock = "open"
  /\ osc = "driven"
  /\ dmxSpiral = "off"
  /\ source = "lit"
  /\ beam = "lit"
  /\ postCutSteps = 0

\* Mains loss immediately kills source, blanks beam, disables DMX spiral,
\* and drops oscillator into coast-down (if it was moving).
LoseMains ==
  /\ mains = "on"
  /\ mains' = "lost"
  /\ source' = "off"
  /\ beam' = "blanked"
  /\ dmxSpiral' = "off"
  /\ osc' = IF osc = "driven" THEN "coasting" ELSE osc
  /\ UNCHANGED <<estop, reserve, transitLock, postCutSteps>>

\* Dual-channel E-stop immediately kills source, drive, beam, and DMX spiral.
TripEstop ==
  /\ estop = "clear"
  /\ estop' = "tripped"
  /\ source' = "off"
  /\ beam' = "blanked"
  /\ dmxSpiral' = "off"
  /\ osc' = IF osc = "driven" THEN "coasting" ELSE osc
  /\ UNCHANGED <<mains, reserve, transitLock, postCutSteps>>

\* After mains loss, at most one reserve indexer step may occur when transit lock is open.
UseReserveStep ==
  /\ mains = "lost"
  /\ reserve = "charged"
  /\ postCutSteps = 0
  /\ transitLock = "open"
  /\ reserve' = "spent"
  /\ postCutSteps' = 1
  /\ UNCHANGED <<mains, estop, transitLock, osc, dmxSpiral, source, beam>>

\* Oscillator coasts down to stop (source remains off if mains lost or E-stop tripped).
CoastToStop ==
  /\ osc = "coasting"
  /\ osc' = "stopped"
  /\ UNCHANGED <<mains, estop, reserve, transitLock, dmxSpiral, source, beam, postCutSteps>>

\* Engage or release transit lock (D-23); engaging stops drive and blanks beam.
EngageTransitLock ==
  /\ transitLock = "open"
  /\ transitLock' = "locked"
  /\ osc' = IF osc = "driven" THEN "coasting" ELSE osc
  /\ dmxSpiral' = "off"
  /\ beam' = "blanked"
  /\ UNCHANGED <<mains, estop, reserve, source, postCutSteps>>

ReleaseTransitLock ==
  /\ transitLock = "locked"
  /\ osc = "stopped"
  /\ transitLock' = "open"
  /\ UNCHANGED <<mains, estop, reserve, osc, dmxSpiral, source, beam, postCutSteps>>

\* DMX spiral effect (D-35): allowed only when mains on, E-stop clear, transit lock open.
EnableDmxSpiral ==
  /\ mains = "on"
  /\ estop = "clear"
  /\ transitLock = "open"
  /\ dmxSpiral = "off"
  /\ dmxSpiral' = "active"
  /\ osc' = "driven"
  /\ UNCHANGED <<mains, estop, reserve, transitLock, source, beam, postCutSteps>>

DisableDmxSpiral ==
  /\ dmxSpiral = "active"
  /\ dmxSpiral' = "off"
  /\ UNCHANGED <<mains, estop, reserve, transitLock, osc, source, beam, postCutSteps>>

\* Unblank beam only when source is lit, mains on, E-stop clear, transit lock open.
UnblankBeam ==
  /\ mains = "on"
  /\ estop = "clear"
  /\ transitLock = "open"
  /\ source = "lit"
  /\ beam = "blanked"
  /\ beam' = "lit"
  /\ UNCHANGED <<mains, estop, reserve, transitLock, osc, dmxSpiral, source, postCutSteps>>

BlankBeam ==
  /\ beam = "lit"
  /\ beam' = "blanked"
  /\ UNCHANGED <<mains, estop, reserve, transitLock, osc, dmxSpiral, source, postCutSteps>>

\* Controlled power restoration keeps beam blanked until explicit UnblankBeam.
RestoreMains ==
  /\ mains = "lost"
  /\ mains' = "on"
  /\ reserve' = "charged"
  /\ postCutSteps' = 0
  /\ beam' = "blanked"
  /\ source' = IF estop = "clear" THEN "lit" ELSE "off"
  /\ UNCHANGED <<estop, transitLock, osc, dmxSpiral>>

ResetEstop ==
  /\ estop = "tripped"
  /\ estop' = "clear"
  /\ beam' = "blanked"
  /\ source' = IF mains = "on" THEN "lit" ELSE "off"
  /\ UNCHANGED <<mains, reserve, transitLock, osc, dmxSpiral, postCutSteps>>

\* Resume oscillator drive only when mains on, E-stop clear, and transit lock open.
ResumeDrive ==
  /\ mains = "on"
  /\ estop = "clear"
  /\ transitLock = "open"
  /\ osc # "driven"
  /\ osc' = "driven"
  /\ UNCHANGED <<mains, estop, reserve, transitLock, dmxSpiral, source, beam, postCutSteps>>

Next ==
  \/ LoseMains
  \/ TripEstop
  \/ UseReserveStep
  \/ CoastToStop
  \/ EngageTransitLock
  \/ ReleaseTransitLock
  \/ EnableDmxSpiral
  \/ DisableDmxSpiral
  \/ UnblankBeam
  \/ BlankBeam
  \/ RestoreMains
  \/ ResetEstop
  \/ ResumeDrive

Spec == Init /\ [][Next]_vars

\* ---- Hold invariants ----

MainsLossAlwaysKillsSource ==
  (mains = "lost") => (source = "off" /\ beam = "blanked")

EstopAlwaysKillsSource ==
  (estop = "tripped") => (source = "off" /\ beam = "blanked")

SourceOffMeansNoBeam ==
  (source = "off") => (beam = "blanked")

MainsLossAllowsAtMostOneStep ==
  (mains = "lost") => (postCutSteps <= 1)

TransitLockPreventsDrive ==
  (transitLock = "locked") => (osc # "driven" /\ dmxSpiral = "off" /\ beam = "blanked")

DmxSpiralRequiresMains ==
  (dmxSpiral = "active") => (mains = "on" /\ estop = "clear" /\ transitLock = "open")

====
