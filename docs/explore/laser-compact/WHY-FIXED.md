# WHY FIXED: why touring lasers stay fixed-mount

Exploration on `explore/laser-compact`. This is analysis and design reasoning, not a safety approval, variance filing, or hardware measurement. Labels: [S] sourced, [C] calculated, [A] assumed / reasoning, [T] study choice.

Caleb's LDI note (Dec 2026): every laser fixture on the floor was fixed-mount, and nobody could explain why. This note lists first-principles reasons, then how a motorized moving-head compact laser variant could address each one as a design approach (not a claim that it is safe or variance-ready).

---

## 1. Internal galvo scanning already steers the beam

Modern show projectors put the beam on X/Y galvanometer mirrors and draw graphics or beam looks by scanning the pencil at tens of thousands of points per second [S Pangolin buyer guide; Pangolin "Inside the laser projector"]. ILDA-class scanners target about 30 kpps at 8 deg, with larger optical scan angles available on better heads [S Pangolin].

For that architecture, pan/tilt of the whole chassis is redundant for content drawing. A fixed chassis aims the projector once; the galvos do the rest. Moving-mirror "scanner" fixtures exist in conventional lighting, but graphics lasers standardized on internal galvos instead [S Pangolin; After Dark Theatre lighting guide contrasting movers vs scanners].

**How a moving head could address it (design approach):** Treat pan/tilt as a second, slow outer gimbal for beam looks and audience zones, while keeping a small internal Dove / facet time base (this ED-IBS compact study) or optional micro-galvos for fine content. Do not pretend yoke motors replace ILDA graphics bandwidth.

---

## 2. FDA / CDRH variance, audience scanning, and termination surfaces

US laser light shows that exceed Class IIIa / 5 mW demonstration limits need a CDRH variance under 21 CFR 1040.11(c) [S FDA Laser Light Shows page; Form FDA 3147]. Audience scanning (projection into audience or other uncontrolled areas) is a named effect on Form 3147 and in FDA reporting guides [S FDA Form 3147; FDA Reporting Guide for Laser Light Shows]. Scan-fail safeguards must keep audience exposure within Class I limits if scanning stops [S FDA Reporting Guide]. LDI 2025 exhibitor rules still require manufacturer variance documentation and treat audience scanning as a special, variance-authorized case [S LDI Laser and LILI Safety Requirements 2025].

A fixed mount makes the projector-to-audience geometry a static map: hard beam stops, termination surfaces, and masked zones can be surveyed once per hang. A moving head continuously changes where the optical axis points, so the same variance story must include motion limits, absolute position, and blanking tied to pose. That is harder paperwork and harder proof, not a physics prohibition [A reasoning from the variance forms above].

**How a moving head could address it (design approach):**

- Hard mechanical pan/tilt end stops inside the advertised software range.
- Absolute encoders on pan and tilt so pose is known after power loss.
- Position-based beam blanking / zone masks in the controller (virtual DMX "blackout on move" / zone channel).
- Scan-fail and motion-fail interlocks that blank diodes if encoder following error or galvo/scan watchdog trips.
- Documented termination surfaces and keep-out spheres that move with the head, filed as part of any future variance path.

None of the above is a safety certification. They are design hooks for a later variance conversation [T].

---

## 3. Diode / combiner alignment under shock and acceleration

Touring fixtures see truck vibration, truss bounce, and rapid moves. Multi-diode RGB combiners and dichroic stacks are alignment-sensitive. A fixed chassis avoids continuous inertial loading of those optics from pan/tilt accel [A]. Show movers already solve lamp/LED alignment under motion, but laser dichroics and fiber or free-space combiners are typically held to tighter angular tolerances than wash optics [A].

**How a moving head could address it (design approach):** Kinematic / hard-mounted optical seats (Thorlabs-style kinematic or monolithic blocks), accel-limited motion profiles (see PAN-TILT.md and `mover_oscillator_disturbance.py`), and potting or flexure-isolated combiner trays. Keep CPS modules on clamp collars with threadlocker. Re-check alignment after a shock test protocol (not done here).

---

## 4. Thermal

High-power solid-state lasers dump heat into a chassis that is often fan-cooled and hung still so ducting and chimney paths stay predictable [A]. Moving heads add motor heat in the base and yoke and change convection as orientation changes [A]. This compact study uses CPS-class ~4.5 mW modules with small electrical load [S Thorlabs CPS pages in BOM], so thermal is milder than multi-watt show lasers, but motors and drivers still add dissipation.

**How a moving head could address it (design approach):** Put drivers in the base (larger surface), use the slip-ring budget for diode power only, and keep the head's thermal pad path from pass 3. Derate continuous pan/tilt duty so motor I^2R stays inside catalog limits [T].

---

## 5. Cost, mass, and product category

A fixed laser projector is a rectangular box plus clamp: no yoke castings, no slip ring, no pan/tilt motors, no absolute encoders. Moving heads add those bill-of-materials lines and failure modes. The market already sells "laser moving heads" as entertainment fixtures, usually DMX beam effects rather than ILDA graphics engines [A industry observation]. Pure graphics vendors stayed on fixed mounts because galvos + variance + cost already define the product [A].

**How a moving head could address it (design approach):** Accept a higher SKU cost for remote aim. Keep the optical head at OD 38.1 x 110 mm so the yoke stays small (PAN-TILT.md). Use catalog NEMA11/14 steppers and a capsule slip ring instead of custom frameless motors [T].

---

## 6. Escapement / oscillator coupling (ED-IBS specific)

This fixture is not only a laser box. It carries a flexure oscillator (study f0 about 8.12 Hz [C]). Pan/tilt angular acceleration couples into that 1-DOF time base as a disturbance torque, and continuous reorientation exercises the "any orientation + 0.25 mm radial shift" target [S D-37 OPEN]. `EscapementSolver.ts` does not model gravity or base motion [S code]. See PAN-TILT.md section on oscillator interaction and DECISIONS-NEEDED D-N12.

**How a moving head could address it (design approach):** Hard accel caps, S-curve profiles that keep spectral content away from f0, tilt about the head CM, and blanking while coarse moves run. Do not retune EscapementSolver constants to hide the conflict.

---

## 7. Summary table

| Reason | Source class | Moving-head design approach |
| --- | --- | --- |
| Galvos already aim | [S] Pangolin | Slow outer gimbal + fine optical time base |
| Variance / audience geometry | [S] FDA 3147, reporting guide, LDI 2025 | Absolute pose, zone blanking, hard stops, motion-fail blank |
| Alignment under accel | [A] | Kinematic mounts, accel limits |
| Thermal | [A] + [S] CPS power | Drivers in base; low head dissipation |
| Cost / mass | [A] | Small head, catalog motors, capsule slip ring |
| Oscillator disturbance | [C/A] this repo | Accel envelope; list D-37 conflict openly |

---

## Sources (checked 2026-12-08)

- FDA, "Laser Light Shows", https://www.fda.gov/radiation-emitting-products/home-business-and-entertainment-products/laser-light-shows
- FDA Form 3147 (04/24), https://www.fda.gov/media/72256/download
- FDA, Reporting Guide for Laser Light Shows and Displays, https://www.fda.gov/media/72658/download
- FDA Laser Notice 55, https://www.fda.gov/regulatory-information/search-fda-guidance-documents/procedures-renewal-and-amendment-certain-laser-light-show-variances-laser-notice-55
- LDI Laser and LILI Safety Requirements (2025 update), https://www.lasershowsafety.info/resources/LDI/LDI_Requirements-2025-update---PM05.pdf
- Pangolin, "Which Laser Show Projector Is Right for You?", https://pangolin.com/blogs/news/the-ultimate-laser-show-projector-purchasing-guide
- Pangolin legacy, "Inside the laser projector", https://pangolinlegacy.com/resguide03.htm
