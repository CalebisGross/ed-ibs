---- MODULE dmx_stage_interlock ----
\* Formal control-state model for ED-IBS DMX personalities (4/8/15/18-ch),
\* Omron EE-SX672A pan/tilt homing, ST LSM6DSO IMU hang-sense disagreement,
\* stage-coordinate keep-out zones, show-mode zone bypass prohibition,
\* dual-channel E-stop, and raw vs stage_xyz aiming (D-35, D-N16, D-N17).
\*
\* Architecture model only. Not hardware validation or safety certification.

VARIABLES
  personality,
  homing,
  imu,
  zone,
  showMode,
  zoneBypass,
  aimMode,
  estop,
  beam

vars == <<personality, homing, imu, zone, showMode, zoneBypass, aimMode, estop, beam>>

Personalities == {"4ch", "8ch", "15ch", "18ch"}
HomingStates == {"unhomed", "homing", "homed", "lost_home"}
ImuStates == {"unverified", "agree", "disagree", "fault"}
ZoneStates == {"clear", "in_zone"}
ShowModes == {"setup", "show"}
AimModes == {"raw_pt", "stage_xyz"}
EstopStates == {"clear", "tripped"}
BeamStates == {"lit", "blanked"}

PoseTrusted == homing = "homed" /\ imu = "agree"

CanUnblank ==
  /\ estop = "clear"
  /\ homing = "homed"
  /\ imu = "agree"
  /\ (zone = "clear" \/ (showMode = "setup" /\ zoneBypass = TRUE))

TypeOK ==
  /\ personality \in Personalities
  /\ homing \in HomingStates
  /\ imu \in ImuStates
  /\ zone \in ZoneStates
  /\ showMode \in ShowModes
  /\ zoneBypass \in {FALSE, TRUE}
  /\ aimMode \in AimModes
  /\ estop \in EstopStates
  /\ beam \in BeamStates

Init ==
  /\ personality = "18ch"
  /\ homing = "unhomed"
  /\ imu = "unverified"
  /\ zone = "clear"
  /\ showMode = "setup"
  /\ zoneBypass = FALSE
  /\ aimMode = "raw_pt"
  /\ estop = "clear"
  /\ beam = "blanked"

\* Switch DMX personality (D-35 / D-N16 / D-N17 OPEN options); blanks beam safely on switch.
SetPersonality(p) ==
  /\ p \in Personalities
  /\ p # personality
  /\ personality' = p
  /\ beam' = "blanked"
  /\ aimMode' = IF p = "18ch" THEN aimMode ELSE "raw_pt"
  /\ UNCHANGED <<homing, imu, zone, showMode, zoneBypass, estop>>

\* Omron EE-SX672A pan/tilt homing sequence.
StartHoming ==
  /\ estop = "clear"
  /\ homing \in {"unhomed", "lost_home"}
  /\ homing' = "homing"
  /\ beam' = "blanked"
  /\ aimMode' = "raw_pt"
  /\ UNCHANGED <<personality, imu, zone, showMode, zoneBypass, estop>>

CompleteHoming ==
  /\ homing = "homing"
  /\ homing' = "homed"
  /\ UNCHANGED <<personality, imu, zone, showMode, zoneBypass, aimMode, estop, beam>>

LoseHoming ==
  /\ homing = "homed"
  /\ homing' = "lost_home"
  /\ beam' = "blanked"
  /\ aimMode' = "raw_pt"
  /\ UNCHANGED <<personality, imu, zone, showMode, zoneBypass, estop>>

\* ST LSM6DSO IMU hang-sense verification (5.0 deg disagreement target threshold).
ImuAgree ==
  /\ imu # "agree"
  /\ imu' = "agree"
  /\ UNCHANGED <<personality, homing, zone, showMode, zoneBypass, aimMode, estop, beam>>

ImuDisagree ==
  /\ imu # "disagree"
  /\ imu' = "disagree"
  /\ beam' = "blanked"
  /\ aimMode' = "raw_pt"
  /\ UNCHANGED <<personality, homing, zone, showMode, zoneBypass, estop>>

ImuFault ==
  /\ imu # "fault"
  /\ imu' = "fault"
  /\ beam' = "blanked"
  /\ aimMode' = "raw_pt"
  /\ UNCHANGED <<personality, homing, zone, showMode, zoneBypass, estop>>

\* Keep-out zone entry/exit.
EnterKeepOutZone ==
  /\ zone = "clear"
  /\ zone' = "in_zone"
  /\ beam' = "blanked"
  /\ UNCHANGED <<personality, homing, imu, showMode, zoneBypass, aimMode, estop>>

ExitKeepOutZone ==
  /\ zone = "in_zone"
  /\ zone' = "clear"
  /\ UNCHANGED <<personality, homing, imu, showMode, zoneBypass, aimMode, estop, beam>>

\* Show mode clears any setup-only zone bypass and re-blanks if currently in a zone.
EnterShowMode ==
  /\ showMode = "setup"
  /\ showMode' = "show"
  /\ zoneBypass' = FALSE
  /\ beam' = IF zone = "in_zone" THEN "blanked" ELSE beam
  /\ UNCHANGED <<personality, homing, imu, zone, aimMode, estop>>

EnterSetupMode ==
  /\ showMode = "show"
  /\ showMode' = "setup"
  /\ UNCHANGED <<personality, homing, imu, zone, zoneBypass, aimMode, estop, beam>>

EnableZoneBypassInSetup ==
  /\ showMode = "setup"
  /\ zoneBypass = FALSE
  /\ zoneBypass' = TRUE
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, aimMode, estop, beam>>

DisableZoneBypass ==
  /\ zoneBypass = TRUE
  /\ zoneBypass' = FALSE
  /\ beam' = IF zone = "in_zone" THEN "blanked" ELSE beam
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, aimMode, estop>>

\* Aim mode: stage_xyz requires 18ch personality and trusted pose (homed + IMU agree).
SelectStageXyzAim ==
  /\ personality = "18ch"
  /\ PoseTrusted
  /\ aimMode = "raw_pt"
  /\ aimMode' = "stage_xyz"
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, zoneBypass, estop, beam>>

SelectRawPtAim ==
  /\ aimMode = "stage_xyz"
  /\ aimMode' = "raw_pt"
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, zoneBypass, estop, beam>>

\* Dual-channel E-stop.
TripEstop ==
  /\ estop = "clear"
  /\ estop' = "tripped"
  /\ beam' = "blanked"
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, zoneBypass, aimMode>>

ResetEstop ==
  /\ estop = "tripped"
  /\ estop' = "clear"
  /\ beam' = "blanked"
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, zoneBypass, aimMode>>

\* Beam unblank / blank controls.
UnblankBeam ==
  /\ beam = "blanked"
  /\ CanUnblank
  /\ beam' = "lit"
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, zoneBypass, aimMode, estop>>

BlankBeam ==
  /\ beam = "lit"
  /\ beam' = "blanked"
  /\ UNCHANGED <<personality, homing, imu, zone, showMode, zoneBypass, aimMode, estop>>

Next ==
  \/ \E p \in Personalities : SetPersonality(p)
  \/ StartHoming
  \/ CompleteHoming
  \/ LoseHoming
  \/ ImuAgree
  \/ ImuDisagree
  \/ ImuFault
  \/ EnterKeepOutZone
  \/ ExitKeepOutZone
  \/ EnterShowMode
  \/ EnterSetupMode
  \/ EnableZoneBypassInSetup
  \/ DisableZoneBypass
  \/ SelectStageXyzAim
  \/ SelectRawPtAim
  \/ TripEstop
  \/ ResetEstop
  \/ UnblankBeam
  \/ BlankBeam

Spec == Init /\ [][Next]_vars

\* ---- Hold invariants ----

BlankOnUnhomedOrLostHoming ==
  (homing # "homed") => (beam = "blanked")

BlankOnImuDisagreementOrFault ==
  (imu \in {"disagree", "fault"}) => (beam = "blanked")

BlankOnKeepOutViolation ==
  (zone = "in_zone" /\ (showMode = "show" \/ zoneBypass = FALSE)) => (beam = "blanked")

BlankOnEstop ==
  (estop = "tripped") => (beam = "blanked")

NoStageXyzAimWithoutTrustedPose ==
  (aimMode = "stage_xyz") => (PoseTrusted /\ personality = "18ch")

ShowModeForbidsSilentZoneBypass ==
  (showMode = "show") => (zoneBypass = FALSE)

====
