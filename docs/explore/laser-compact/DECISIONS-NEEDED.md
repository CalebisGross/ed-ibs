# DECISIONS-NEEDED: compact laser vs locked targets

Exploration only. No locked target was changed. No constant was retuned. Each row is for Caleb.

Format: conflict, why it bites a laser-compact layout, options (no silent pick).

---

## D-N1. 56 mm clear bore (D-02 / LEDGER)

- **Conflict:** A few-millimeter laser + 5 mm Dove does not need a 56 mm bore for etendue [C FIRST-PRINCIPLES]. Keeping 56 mm erases most of the packaging win.
- **Options:**
  1. Keep 56 mm as product identity; laser is just the source swap.
  2. Adopt a small bore (study uses ~5 to 11 mm optical clear) for a new SKU.
  3. Dual: small laser insert inside a 56 mm mechanical identity tube.

## D-N2. Frequency band 4 to 20 Hz (D-01)

- **Conflict:** Still unreachable with the reference stiffness law at the current I [S SA/VR]. Shrinking I helps the absolute K values but not the 25:1 ratio demand [C].
- **Options:**
  1. Keep 4 to 20 Hz as aspirational; ship modeled band only (today's pattern).
  2. Narrow the compact SKU band on purpose.
  3. Fund auxiliary springs / new oscillator architecture (already an approved direction, still unproven) [S LEDGER].

## D-N3. Any orientation + 0.25 mm gravity shift (D-37 OPEN)

- **Conflict:** A lighter, smaller ring and carrier change the shift budget. The target is already unpassed on the large design [S].
- **Options:**
  1. Keep 0.25 mm and size bearings/structure until analysis says pass (FEA next).
  2. Relax the number for a compact SKU.
  3. Restrict mounting orientations (previously rejected for the main line) [S LEDGER].

## D-N4. Amplitude +/-18 deg and 0.25 mm leaf minimum (D-03, D-04)

- **Conflict:** Stress formula still couples t, L, theta [S]. Compact leaves cut from 0.010 in Grade 2 Ti shim (McMaster 5747T35) are Grade 2, not Grade 5 [S listing]. Spec material is Ti-6Al-4V [S].
- **Options:**
  1. Keep Grade 5 custom leaves; shim stock is prototype only.
  2. Re-specify Grade 2 for compact prototype stress allowables.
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

---

## Top decisions to make first

1. Is the compact laser a new small-bore SKU, or a source swap inside the 56 mm identity?
2. Brightness / laser class (3R vs variance-class touring)?
3. Keep D-15 wide divergence, or embrace pencils?
4. Keep D-07 indexer architecture when inertia shrinks?
5. Remote PSU brick vs integral power?
