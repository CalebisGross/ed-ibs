# DECISIONS-NEEDED: compact laser vs locked targets

Exploration only. Main locked targets were not edited in the decision log or spec. No EscapementSolver constant was retuned. Each row is for Caleb.

**Scaling approval (Caleb, Dec 7, 2026):** for this laser-compact variant only, parts may be resized to realistic manufacturable dimensions (bore, ring, flexures, escape wheel, prism, chassis, etc.). Pass 3 uses a 6 mm clear bore and a Ø38.10 x 110 mm chassis with a hollow Dove carrier on OD bearings (no on-axis shaft). That is a variant choice on this branch, not a silent rewrite of main.

Format: conflict, why it bites a laser-compact layout, options (no silent pick).

---

## D-N1. 56 mm clear bore (D-02 / LEDGER)

- **Conflict:** A few-millimeter laser + 5 mm Dove does not need a 56 mm bore for etendue [C FIRST-PRINCIPLES]. Keeping 56 mm erases most of the packaging win.
- **Study action under Dec 7 approval:** option 2 for this branch only (6 mm clear bore).
- **Options still open for product identity:**
  1. Keep 56 mm as product identity; laser is just the source swap.
  2. Adopt a small bore (this study) for a new SKU.
  3. Dual: small laser insert inside a 56 mm mechanical identity tube.

## D-N2. Frequency band 4 to 20 Hz (D-01)

- **Conflict:** Main's reference law still cannot span 4 to 20 Hz at the large I [S SA/VR]. The scaled study picks a new I and leaf set.
- **Study landing [C sizing_math pass 3]:** f0 ≈ 8.12 Hz; curb ≈ 7.52 to 9.95 Hz. Inside 4 to 20 Hz, but not down to 4 Hz.
- **Options:**
  1. Accept a compact SKU band near 8 to 10 Hz.
  2. Soften leaves / raise I further to reach lower frequencies.
  3. Keep 4 to 20 Hz aspirational and say the compact SKU only covers part of it.

## D-N3. Any orientation + 0.25 mm gravity shift (D-37 OPEN)

- **Conflict:** A lighter, smaller ring and carrier change the shift budget. The target is already unpassed on the large design [S].
- **Options:**
  1. Keep 0.25 mm and size bearings/structure until analysis says pass (FEA next).
  2. Relax the number for a compact SKU.
  3. Restrict mounting orientations (previously rejected for the main line) [S LEDGER].

## D-N4. Amplitude +/-18 deg and leaf thickness (D-03, D-04)

- **Conflict:** Main minimum leaf thickness is 0.25 mm [T D-04]. Scaled study uses 0.005 in (0.127 mm) Ti shim [S 5747T31] so K matches the small I. Listing shim is Grade 2, not Grade 5 [S].
- **Study action under Dec 7 approval:** thinner leaves for this variant; stress at L0 ≈ 190 MPa [C].
- **Options:**
  1. Keep Grade 5 custom leaves at the thinner gauge.
  2. Accept Grade 2 shim for prototypes only.
  3. Reduce amplitude on the compact SKU.

## D-N5. Prism motion D-07 (15 ms spring-swing indexer)

- **Conflict:** A 5 mm Dove on a tiny carrier drops inertia a lot [C scaling], so indexer torque falls, but the architecture choice (release-only escapement) is still a product decision.
- **Options:**
  1. Keep D-07 scaled down.
  2. Beat-locked micro servo (WR1 option).
  3. D-21 continuous rotation + laser gate (still OPEN).

## D-N6. Timing B / blanking (D-25, D-27, D-33)

- **Conflict:** Timing B without blanking relied on >= 2.4 deg divergence to hide smear [S FS]. A raw laser pencil makes smear a sharp streak, so skipping blanking gets worse.
- **Options:**
  1. Keep Timing B and add engineered divergence (diffuser/DOE) to hold D-15.
  2. Electronically blank the diode during the step.
  3. Keep mechanical blanking.
  4. Revisit D-33 with laser timing on purpose (do not retune the existing solver claim).

## D-N7. Divergence D-15 (>= 2.4 deg)

- **Conflict:** Diode modules are naturally ~0.02 deg class [C order]. Stage haze pencils may want narrow beams instead.
- **Options:**
  1. Keep D-15 and force divergence optics.
  2. Drop D-15 for a laser SKU and accept pencil aesthetics.
  3. DMX-selectable divergence.

## D-N8. Source / DMX map (D-06, D-28, spec Ch4)

- **Conflict:** Spec Pane 4 says "Phosphor-Laser Source" while the package picked a COB [S GT C31]. A true multi-diode laser head wants per-color drive, blanking, and interlocks beyond the four-fader app.
- **Options:**
  1. Keep sim four faders; treat laser map as docs only.
  2. Extend the working 15-channel proposal with laser channels.
  3. Separate laser fixture personality / profile.

## D-N9. Output power and US regulation

- **Conflict:** CPS-class 4.5 mW is catalog Class 3R [S Thorlabs]. Touring brightness in haze often wants Class 3B/4, which needs FDA/CDRH variance for US light shows [S FDA].
- **Options:**
  1. Ship an alignment / studio Class 3R pencil product.
  2. Commit to a variance path for a bright touring head.
  3. LED primary + laser accent (hybrid).

## D-N10. Chassis envelope D-39

- **Conflict:** Compact study assumes a round Ø40 tube [T]. Main line still has square vs round OPEN [S D-39].
- **Options:**
  1. Round pencil head.
  2. Square mini extrusion for accessory ecosystem.
  3. Keep large envelope externally, compact insert internally.

## D-N11. Carousel / tourbillon features (D-18, D-19, D-24)

- **Conflict:** Optional carousel bearings and winding ring fight the volume budget.
- **Options:**
  1. Drop carousel on the compact SKU.
  2. Keep as a large-fixture-only feature.
  3. Redesign a micro carousel (likely poor trade).

## D-N12. Dead-center pinspot / power cut (D-23, D-34, D-35)

- **Conflict:** Facet bias still parks the rest spot off center [S]. Laser makes that parked pencil more obvious.
- **Options:**
  1. Keep powered DMX spiral effect (D-23).
  2. Add a park optic / shutter to a true center.
  3. Change Phi0 for the laser SKU (conflicts with spec geometry).

## D-N13. Off-the-shelf vs custom identity parts

- **Conflict:** Escapement wheel, pallet fork, crossed-flexure cage, and Dove carrier geometry are still custom even when tube/bearings/screws are COTS.
- **Options:**
  1. Accept those customs; COTS everything else (BOM path).
  2. Replace escapement with a commercial watch movement as time base only (big product change).
  3. Replace mechanical time base with a crystal + servo (loses the horological thesis).

## D-N14. Motorized pan/tilt moving head (Caleb LDI request)

- **Conflict:** Pan/tilt continuously reorients gravity on the flexure oscillator and couples angular acceleration into the 1-DOF time base. Locked D-37 (any orientation + 0.25 mm radial shift) is already OPEN on main [S]. `EscapementSolver` does not model base motion [S]. Predicted α_max ≈ 1300 deg/s^2 for a **0.5 deg study bias assumption** (not a locked target) at study I/K [C `mover_oscillator_disturbance.py`]. Faster entertainment mover profiles exceed that budget. FDA/CDRH variance geometry also gets harder with a moving optical axis [S WHY-FIXED.md].
- **Packaging (Run 6):** Compact yoke clears swept pan/tilt with >= 3 mm margin [C]. Envelope above clamp ≈ 3.57 L vs current fixed 3.17 L; long-end CM-shifted sweep sets the floor [C]. Tilt axis at lumped CM (offset -14 mm from mid) [A/C].
- **Study action:** Document the mover (WHY-FIXED.md, PAN-TILT.md, CAD yoke + swept check) with an accel-limited profile. Do **not** retune EscapementSolver constants.
- **Options:**
  1. Keep moving head; enforce α_max / S-curve / blackout-on-move; keep D-37 as a FEA gate.
  2. Keep moving head; relax D-37 for this SKU.
  3. Ship fixed-mount compact laser only; drop pan/tilt.
  4. Moving head without the escapement time base (different product).

## D-N15. DMX map with pan/tilt channels

- **Conflict:** App still has four virtual faders [S]. Mover needs pan/tilt/fine/speed/zone channels (PAN-TILT.md §8). Extends D-N8.
- **Options:**
  1. Docs-only personality (this explore).
  2. Add virtual faders in sim later (separate change).
  3. Separate mover personality vs laser-fixed personality.

## D-N16. Stage awareness (patch + IK + stage keep-outs)

- **Conflict:** A moving-aim laser needs pose trust (home + IMU) and stage-frame keep-outs. That is **not** the same as Pangolin BAM/PASS (scanner-frame / projector hardware). FDA/CDRH variance for moving-aim remains unverified [S STAGE-AWARE.md]. Geometric blanking in sim is a design concept, not a certified safety function.
- **Study action:** Document STAGE-AWARE.md; ship pure TS in `sim/src/stageAware/` with unit tests. Do **not** drive real DMX/laser hardware. Do **not** retune EscapementSolver.
- **Options:**
  1. Keep stage-XYZ aim + stage keep-outs as sim-only; operator owns variance.
  2. Require fixed-mount for any variance-class show; mover is effects-only / blanked.
  3. Pursue a formal variance path with third-party LSO (out of scope here).

## D-N17. Homing / IMU absolute pose for the mover

- **Conflict:** Without absolute home and hang sense, stage IK and keep-outs are untrusted. Homing repeatability (±0.05 deg) is an **assumption** [A]. IMU static tilt (~±1 deg class) is datasheet/practice [A/S], not measured on this fixture.
- **Options:**
  1. Omron EE-SX672A pan/tilt homes + LSM6DSO under base (STAGE-AWARE / CAD placeholders).
  2. Hall + magnet homes instead of optical slots.
  3. Absolute encoders on both axes (cost / slip-ring channels).

## D-N18. Virtual DMX aim mode (raw pan/tilt vs stage XYZ)

- **Conflict:** Extends D-N15 with aim mode, target X/Y/Z, zone enable. Zone bypass must not be silent in show mode [T STAGE-AWARE.md].
- **Options:**
  1. Docs + sim types only (this explore).
  2. Wire virtual faders in ConsolePane later.
  3. Separate personality for stage-aware mover vs fixed laser.

---

## Top decisions still open

1. Confirm the Dec 7 small-bore laser SKU as the product path (vs a 56 mm identity shell).
2. Brightness / laser class (3R vs variance-class touring).
3. Keep D-15 wide divergence, or embrace pencils.
4. Keep D-07 indexer architecture when inertia shrinks.
5. Remote PSU brick vs integral power (electronics already modeled as an outside placeholder).
6. Resolve leaf free-span vs radial gap (sizing L0=12 mm vs clipped CAD span).
7. Moving head vs fixed mount for the escapement laser SKU (D-N14).
8. Whether D-37 stays binding under continuous pan/tilt reorientation.
9. Stage awareness vs fixed-mount for variance-class shows (D-N16).
10. Homing / IMU part choice and measured repeatability (D-N17).
