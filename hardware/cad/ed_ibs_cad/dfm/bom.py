"""Structured CSV/JSON BOM generators for baseline-cob-56 and compact-laser-38."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from ed_ibs_engine.schema import DeviceSpec


def build_baseline_bom(spec: DeviceSpec) -> list[dict[str, Any]]:
    ch = spec.chassis
    return [
        {"part_id": "ED-01", "name": "Main Optical Chassis", "material": "6061-T6", "thickness_mm": 10.0, "qty": 1, "process": "Lathe/Mill or Extrusion", "decision_id": "D-39", "status": "OPEN (round OD120x10 vs square 150x150)"},
        {"part_id": "ED-02-100", "name": "Front Optical Bulkhead Plate", "material": "6061-T6", "thickness_mm": ch.bulkhead_thickness_mm.num if ch.bulkhead_thickness_mm else 12.0, "qty": 1, "process": "Laser blank + CNC finish", "decision_id": "D-02", "status": "WORKING (design file only)"},
        {"part_id": "ED-02-200", "name": "Rear Optical Bulkhead Plate", "material": "6061-T6", "thickness_mm": ch.bulkhead_thickness_mm.num if ch.bulkhead_thickness_mm else 12.0, "qty": 1, "process": "Laser blank + CNC finish", "decision_id": "D-02", "status": "WORKING (design file only)"},
        {"part_id": "ED-03", "name": "Remontoire & Gear Sub-Plate", "material": "7075-T6", "thickness_mm": ch.subplate_thickness_mm.num if ch.subplate_thickness_mm else 8.0, "qty": 1, "process": "Waterjet/CNC precision bore", "decision_id": "D-40", "status": "WORKING (7.00 H7; count 4/7/10 OPEN)"},
        {"part_id": "ED-04", "name": "Crossed-Flexure Balance Cage", "material": "Ti-6Al-4V Gr5", "thickness_mm": 14.0, "qty": 1, "process": "Wire EDM + 3-axis mill", "decision_id": "D-08", "status": "WORKING (envelope OPEN)"},
        {"part_id": "ED-05", "name": "15-Tooth Club Escape Wheel", "material": "C36000 / Si3N4", "thickness_mm": 1.2, "qty": 1, "process": "Wire EDM + lap", "decision_id": "D-42", "status": "WORKING (crest clipped to OD 14.80)"},
        {"part_id": "ED-06", "name": "Pallet Fork Carrier", "material": "Ti-6Al-4V Gr5", "thickness_mm": 2.0, "qty": 1, "process": "Wire EDM", "decision_id": "D-10", "status": "WORKING placeholder"},
        {"part_id": "ED-07", "name": "Coaxial Dove Prism Carrier", "material": "7075-T6 (working)", "thickness_mm": 120.0, "qty": 1, "process": "CNC lathe", "decision_id": "D-02", "status": "WORKING (56 mm bore)"},
        {"part_id": "ED-08", "name": "Transit Lock Cam & Yoke", "material": "4140 Steel", "thickness_mm": 6.0, "qty": 1, "process": "CNC mill + HT", "decision_id": "D-17", "status": "WORKING placeholder"},
        {"part_id": "ED-09", "name": "Magnetic Hysteresis Slip-Clutch Hub", "material": "303 SS / Delrin", "thickness_mm": 10.0, "qty": 1, "process": "CNC lathe/mill", "decision_id": "D-12", "status": "WORKING (re-size torque per D-12)"},
        {"part_id": "ED-10A/B", "name": "Yoke Side Arms (pair)", "material": "6061-T6", "thickness_mm": 6.0, "qty": 2, "process": "Waterjet/Laser (0.25 in note)", "decision_id": "D-41", "status": "WORKING (cut-part pilot)"},
        {"part_id": "ED-10C", "name": "Yoke Top Mounting Block", "material": "6061-T6", "thickness_mm": 20.0, "qty": 1, "process": "Waterjet/CNC billet (0.75 in note)", "decision_id": "D-41", "status": "WORKING (added line per D-41)"},
        {"part_id": "ED-11", "name": "Side Access Hatches", "material": "OPEN_UNSPECIFIED", "thickness_mm": "OPEN", "qty": "OPEN", "process": "Sheet cut TBD", "decision_id": "D-43", "status": "WORKING placeholder; sub-items OPEN"},
        {"part_id": "HR-01", "name": "Main Carrier Bearings (61813-2RZ / KA025)", "material": "Bearing steel", "thickness_mm": 10.0, "qty": 2, "process": "COTS", "decision_id": "D-02", "status": "WORKING (2RS excluded D-38)"},
        {"part_id": "HR-02", "name": "Gear Train Bearings (3x7x3 mm)", "material": "440C SS", "thickness_mm": 3.0, "qty": 10, "process": "COTS", "decision_id": "D-40", "status": "Qty 10 vs 4 BP / 7 MAN OPEN"},
        {"part_id": "HR-03", "name": "Nivaflex Remontoire Ribbon", "material": "Nivaflex 45/18", "thickness_mm": 0.08, "qty": 1, "process": "Horological strip", "decision_id": "D-12", "status": "Working 0.08x4.0x177 mm"},
        {"part_id": "HR-04", "name": "Synthetic Ruby Pallet Stones", "material": "Al2O3 ruby", "thickness_mm": 0.6, "qty": 2, "process": "COTS", "decision_id": "D-10", "status": "Source ref"},
        {"part_id": "HR-05", "name": "Maxon DCX 22 S + GPX 22 HP", "material": "Motor/Gearhead", "thickness_mm": 22.0, "qty": 1, "process": "COTS", "decision_id": "D-30", "status": "D-30 backlash OPEN"},
        {"part_id": "HR-06", "name": "10 mm Linear Trim Stepper Actuator", "material": "COTS", "thickness_mm": 10.0, "qty": 1, "process": "COTS", "decision_id": "D-05", "status": "WORKING (covers 9.22 mm travel)"},
        {"part_id": "HR-07", "name": "AMS AS5048A Magnetic Encoder", "material": "IC + magnet", "thickness_mm": 3.0, "qty": 1, "process": "COTS", "decision_id": "D-20", "status": "100 kHz PID conflict flagged"},
        {"part_id": "OPT-01", "name": "Citizen CLU048-1818C4 150 W COB", "material": "LED module", "thickness_mm": 4.0, "qty": 1, "process": "COTS", "decision_id": "D-15", "status": "WORKING (D-28 boost thermal unchecked)"},
        {"part_id": "OPT-02", "name": "Thorlabs ACL50832U-A f60 Asphere", "material": "Glass", "thickness_mm": 14.0, "qty": 1, "process": "COTS", "decision_id": "D-15", "status": "Lens schedule conflict flagged"},
        {"part_id": "OPT-03", "name": "N-BK7 Dove Prism 25x25 mm", "material": "N-BK7", "thickness_mm": 25.0, "qty": 1, "process": "COTS", "decision_id": "D-31", "status": "OPEN length 106.1/103.18/105.68"},
        {"part_id": "OPT-04", "name": "Thorlabs BS013 50:50 Cube", "material": "N-BK7", "thickness_mm": 25.4, "qty": 1, "process": "COTS", "decision_id": "D-15", "status": "Source ref"},
        {"part_id": "OPT-05", "name": "Edmund #49-283 75 mm f150 Doublet", "material": "Glass", "thickness_mm": 20.0, "qty": 1, "process": "COTS", "decision_id": "D-15", "status": "75 vs 25 mm vignette flagged"},
    ]


def build_compact_bom(spec: DeviceSpec) -> list[dict[str, Any]]:
    return [
        {"part_id": "C-TUBE", "name": "1.500 in x 0.049 in Wall Tube", "material": "6061-T6", "thickness_mm": 1.245, "qty": 1, "process": "COTS cut", "decision_id": "D-N10", "status": "OPEN"},
        {"part_id": "C-L1", "name": "Thorlabs CPS635 635 nm 4.5 mW", "material": "Diode module", "thickness_mm": 11.0, "qty": 1, "process": "COTS", "decision_id": "D-N9", "status": "OPEN Class 3R stand-in"},
        {"part_id": "C-L2", "name": "Thorlabs CPS520 520 nm 4.5 mW", "material": "Diode module", "thickness_mm": 11.0, "qty": 1, "process": "COTS", "decision_id": "D-N9", "status": "OPEN Class 3R stand-in"},
        {"part_id": "C-L3", "name": "Thorlabs CPS450 450 nm 4.5 mW", "material": "Diode module", "thickness_mm": 11.0, "qty": 1, "process": "COTS", "decision_id": "D-N9", "status": "OPEN Class 3R stand-in"},
        {"part_id": "C-D1", "name": "DMLP490-class Longpass Dichroic", "material": "Glass", "thickness_mm": 1.0, "qty": 1, "process": "COTS", "decision_id": "D-N1", "status": "UNVERIFIED_PN"},
        {"part_id": "C-D2", "name": "DMLP550-class Longpass Dichroic", "material": "Glass", "thickness_mm": 1.0, "qty": 1, "process": "COTS", "decision_id": "D-N1", "status": "UNVERIFIED_PN"},
        {"part_id": "C-P1", "name": "Edmund #49-424 5x5x20.64 Dove", "material": "N-BK7", "thickness_mm": 5.0, "qty": 1, "process": "COTS", "decision_id": "D-N1", "status": "OPEN"},
        {"part_id": "C-F1", "name": "McMaster 5747T31 0.005 in Ti Shim", "material": "Ti Grade 2", "thickness_mm": 0.127, "qty": 1, "process": "COTS shim", "decision_id": "D-N4", "status": "OPEN Gr2 vs Gr5"},
        {"part_id": "C-MT1", "name": "Moons AM14HS50A0-01 NEMA14 Pan", "material": "Stepper", "thickness_mm": 35.0, "qty": 1, "process": "COTS", "decision_id": "D-N14", "status": "OPEN"},
        {"part_id": "C-MT2", "name": "Moons AM11HS5008-01 NEMA11 Tilt", "material": "Stepper", "thickness_mm": 28.0, "qty": 1, "process": "COTS", "decision_id": "D-N14", "status": "OPEN"},
        {"part_id": "C-SR1", "name": "Orbex 312M2-1200 Slip Ring 12x2A", "material": "Capsule", "thickness_mm": 12.4, "qty": 1, "process": "COTS", "decision_id": "D-N14", "status": "OPEN"},
        {"part_id": "C-HS1/2", "name": "Omron EE-SX672A Home Sensors", "material": "Optical slot", "thickness_mm": 12.0, "qty": 2, "process": "COTS", "decision_id": "D-N17", "status": "OPEN"},
        {"part_id": "C-IMU1", "name": "ST LSM6DSO IMU Breakout (4517)", "material": "PCB", "thickness_mm": 3.0, "qty": 1, "process": "COTS", "decision_id": "D-N17", "status": "OPEN"},
        {"part_id": "C-BASE", "name": "Mover Base Plate 100x100x10 mm", "material": "6061-T6", "thickness_mm": 10.0, "qty": 1, "process": "Waterjet/CNC", "decision_id": "D-N14", "status": "OPEN"},
        {"part_id": "C-YOKE", "name": "Yoke Bridge & Arms (8/10 mm)", "material": "6061-T6", "thickness_mm": 10.0, "qty": 1, "process": "Waterjet/CNC", "decision_id": "D-N14", "status": "OPEN"},
    ]


def write_bom_files(rows: list[dict[str, Any]], out_dir: Path, stem: str) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"{stem}.csv"
    json_path = out_dir / f"{stem}.json"
    fields = ["part_id", "name", "material", "thickness_mm", "qty", "process", "decision_id", "status"]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    json_path.write_text(
        json.dumps(
            {
                "notice": "Design files only. Not machine-ready, validated, or certified.",
                "item_count": len(rows),
                "items": rows,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return {"csv": str(csv_path), "json": str(json_path)}
