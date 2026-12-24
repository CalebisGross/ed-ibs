"""Machine-readable decision ledger for D-01..D-43 (baseline) and D-N1..D-N18 (compact laser).

Does NOT modify any decision status. Cross-checks BASELINE_DECISIONS against the
actual '## Decision index' tables in docs/gemini-revision-deviations.md,
docs/requirements-matrix.md, and docs/decisions-and-deviations.md.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]

BASELINE_DECISIONS: dict[str, dict[str, str]] = {
    "D-01": {"status": "WORKING", "topic": "Beat frequency target 4-20 Hz; modeled ring-only 8.00-11.46 Hz; BP/MAN 1-60 Hz"},
    "D-02": {"status": "WORKING", "topic": "Clear bore 56 mm target vs BP 47.00 mm / 28.20 mm seat / 6807 ID 35 mm"},
    "D-03": {"status": "WORKING", "topic": "Amplitude +/-18 deg target vs BP +/-12 deg; stress floor L=8.78 mm at 510 MPa"},
    "D-04": {"status": "WORKING", "topic": "Blade thickness 0.25 mm min vs BP/MAN 0.18 mm"},
    "D-05": {"status": "WORKING", "topic": "Tuning travel 18.0-8.5 mm (stress floor 8.78 mm) vs fixed 12 mm span"},
    "D-06": {"status": "WORKING", "topic": "DMX map: 4-ch app vs 8-ch MAN (BP Ch1 vs MAN Ch3) vs 13/15-ch proposal"},
    "D-07": {"status": "WORKING", "topic": "Prism motion: spring-swing indexer + release-only escapement vs continuous rotation"},
    "D-08": {"status": "WORKING", "topic": "ED-04 envelope: BP 68/52 vs MAN 85/30; 12 mm span in 5 mm annulus; blade crosses bore; 5 vs 6 mm sep"},
    "D-09": {"status": "WORKING", "topic": "Hard-stop gap: 0.05 mm vs 0.08 mm"},
    "D-10": {"status": "WORKING", "topic": "ED-05 geometry: OD 14.8 vs m0.45 PD 6.75; root dia vs r; spokes cut root; 15 beats/rev vs 30/rev"},
    "D-11": {"status": "WORKING", "topic": "ED-03 train collides with 85 mm bearing housing; 130x130 plate vs 102 mm ID tube"},
    "D-12": {"status": "WORKING", "topic": "Remontoire torque: working 2.8e-3 / 4.2e-3 N*m vs BP 0.12 / 0.18 N*m and 0.08x1.2x180 ribbon"},
    "D-13": {"status": "RESOLVED", "topic": "Prism fit geometry inside 56 mm bore (35.36 mm diag, 10.32 mm radial room)"},
    "D-14": {"status": "SUPERSEDED", "topic": "Stiffness vs frequency (carrier oscillating with ring 2.64-3.84 Hz); superseded by D-01"},
    "D-15": {"status": "WORKING", "topic": "Beam divergence >=2.4 deg target vs unreachable <0.25 mrad COB claim and 75 vs 25 mm beam"},
    "D-16": {"status": "OUT_OF_SCOPE", "topic": "Hardware certificates: proof load (5x tare vs 5x SWL), IP54, Class 3R vs IEC 62471, rigging"},
    "D-17": {"status": "WORKING", "topic": "Touring hardware as modeled features"},
    "D-18": {"status": "WORKING", "topic": "Cage type: optional slow carousel; true tourbillon not adopted"},
    "D-19": {"status": "WORKING", "topic": "Star pattern rotation as DMX rate and park"},
    "D-20": {"status": "WORKING", "topic": "Electric release: stationary optical sensor + voice-coil latch"},
    "D-21": {"status": "OPEN", "topic": "Step time (15 ms), dual optical path, and continuous rotation + strobe"},
    "D-22": {"status": "WORKING", "topic": "Light prism carrier (KA025 class)"},
    "D-23": {"status": "WORKING", "topic": "Power-cut 15 s decay is powered DMX effect; real mains loss cuts source dark"},
    "D-24": {"status": "WORKING", "topic": "Carousel park: add driven winding ring"},
    "D-25": {"status": "WORKING", "topic": "Step timing default: pattern center, zero crossing fallback"},
    "D-26": {"status": "OPEN", "topic": "Smear tolerance (look test needed; 0.25 spot placeholder)"},
    "D-27": {"status": "WORKING", "topic": "Remaining blanking: DMX blank depth control"},
    "D-28": {"status": "WORKING", "topic": "LED driver: constant current, fast PWM, lit-time boost"},
    "D-29": {"status": "DROPPED", "topic": "Raw Smear DMX look"},
    "D-30": {"status": "OPEN", "topic": "Gearhead backlash (1.2 deg GPX) & elastic windup vs 0.1 deg cock-hold at reversing torque"},
    "D-31": {"status": "OPEN", "topic": "Prism length: 106.1 mm (#45-942) vs 103.18 mm (#45-403) vs 105.68 mm (#49-429)"},
    "D-32": {"status": "WORKING", "topic": "Flicker reduction at step rate"},
    "D-33": {"status": "OPEN", "topic": "Blanking duration: solver 4.652 ms vs spec claim 2.2 ms"},
    "D-34": {"status": "OPEN", "topic": "Hold-Q decay: Q~350 retains ~34% at 15 s vs dead-center stop"},
    "D-35": {"status": "OPEN", "topic": "Optical bias 15 deg vs dead-center pinspot"},
    "D-36": {"status": "OPEN", "topic": "Impulse timing: directional-lift-zone-drive vs zero-velocity conjunction"},
    "D-37": {"status": "OPEN", "topic": "All-orientation 0.25 mm gravity shift unpassed"},
    "D-38": {"status": "WORKING", "topic": "Contact-seal (2RS) bearings excluded"},
    "D-39": {"status": "OPEN", "topic": "Chassis envelope: BP square 150x150 mm vs MAN round OD 120x10 mm tube"},
    "D-40": {"status": "WORKING", "topic": "ED-03 pockets: 7.00 mm H7 vs MAN 10.00 mm; count 4 BP vs 7 MAN vs 10 BOM unresolved"},
    "D-41": {"status": "WORKING", "topic": "ED-10 yoke: add BOM line for 20.00 mm top block alongside 6.00 mm side plates"},
    "D-42": {"status": "WORKING", "topic": "ED-05 crest vertex clipped to 14.80 mm OD (OpenSCAD vertex at r~7.67 mm vs 7.40 mm)"},
    "D-43": {"status": "WORKING", "topic": "ED-11 side access hatches placeholder; material, thickness, qty remain OPEN"},
}

COMPACT_DECISIONS: dict[str, dict[str, str]] = {
    "D-N1": {"status": "OPEN", "topic": "56 mm clear bore vs 6 mm compact laser bore / dual SKU"},
    "D-N2": {"status": "OPEN", "topic": "Frequency band 4-20 Hz vs compact study 7.52-9.95 Hz (f0 ~8.12 Hz)"},
    "D-N3": {"status": "OPEN", "topic": "Any orientation + 0.25 mm gravity shift (D-37) on compact variant"},
    "D-N4": {"status": "OPEN", "topic": "Amplitude +/-18 deg and 0.127 mm Grade 2 Ti shim vs Grade 5 / 0.25 mm min"},
    "D-N5": {"status": "OPEN", "topic": "Prism motion D-07 scaled 15 ms spring-swing vs micro servo vs D-21"},
    "D-N6": {"status": "OPEN", "topic": "Timing B / blanking with sharp laser pencil smear"},
    "D-N7": {"status": "OPEN", "topic": "Divergence D-15 (>=2.4 deg) vs ~0.02 deg laser pencil"},
    "D-N8": {"status": "OPEN", "topic": "Source / DMX map (COB vs RGB diode modules)"},
    "D-N9": {"status": "OPEN", "topic": "Output power and US laser regulation (Class 3R 4.5 mW vs 3B/4 variance)"},
    "D-N10": {"status": "OPEN", "topic": "Chassis envelope D-39 vs OD 38.1 x 110 mm round tube"},
    "D-N11": {"status": "OPEN", "topic": "Carousel / tourbillon features in compact volume budget"},
    "D-N12": {"status": "OPEN", "topic": "Dead-center pinspot / power cut with sharp laser"},
    "D-N13": {"status": "OPEN", "topic": "Custom horological identity parts vs COTS movement/crystal"},
    "D-N14": {"status": "OPEN", "topic": "Motorized pan/tilt moving head vs D-37 and alpha_max ~1300 deg/s^2"},
    "D-N15": {"status": "OPEN", "topic": "DMX map with pan/tilt channels"},
    "D-N16": {"status": "OPEN", "topic": "Stage awareness (patch + IK + stage keep-outs) vs fixed mount variance"},
    "D-N17": {"status": "OPEN", "topic": "Homing (Omron EE-SX672A) / IMU (LSM6DSO) parts and repeatability"},
    "D-N18": {"status": "OPEN", "topic": "Virtual DMX aim mode (raw pan/tilt vs stage XYZ + zone enable)"},
}

DECISION_DOC_PATHS = (
    "docs/gemini-revision-deviations.md",
    "docs/requirements-matrix.md",
    "docs/decisions-and-deviations.md",
)


def parse_decision_index(markdown_text: str) -> dict[str, str]:
    lines = markdown_text.splitlines()
    start = next((i for i, ln in enumerate(lines) if re.match(r"^## Decision index\s*$", ln)), None)
    if start is None:
        return {}
    found: dict[str, str] = {}
    started = False
    header_done = False
    for ln in lines[start + 1 :]:
        if re.match(r"^##\s+", ln):
            break
        if not ln.strip().startswith("|"):
            if started:
                break
            continue
        started = True
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if all(re.match(r"^:?-{3,}:?$", c) for c in cells):
            continue
        if not header_done:
            header_done = True
            continue
        if len(cells) >= 2 and re.match(r"^D-\d{2,}$", cells[0]):
            found[cells[0]] = cells[1]
    return found


def load_repo_decision_indices(repo_root: Path = REPO_ROOT) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for rel in DECISION_DOC_PATHS:
        p = repo_root / rel
        if p.exists():
            out[rel] = parse_decision_index(p.read_text(encoding="utf-8"))
    return out


def verify_decision_sync(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    indices = load_repo_decision_indices(repo_root)
    mismatches: list[str] = []
    for rel, idx in indices.items():
        for did, meta in BASELINE_DECISIONS.items():
            if did not in idx:
                mismatches.append(f"{rel}: missing {did}")
            elif idx[did] != meta["status"]:
                mismatches.append(f"{rel}: {did} status={idx[did]} vs ledger={meta['status']}")
        for did in idx:
            if did not in BASELINE_DECISIONS:
                mismatches.append(f"{rel}: extra ID {did} not in ledger")
    return {
        "in_sync": len(mismatches) == 0,
        "docs_checked": list(indices.keys()),
        "baseline_count": len(BASELINE_DECISIONS),
        "compact_count": len(COMPACT_DECISIONS),
        "mismatches": mismatches,
    }
