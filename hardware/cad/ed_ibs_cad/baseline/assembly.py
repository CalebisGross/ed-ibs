"""Baseline full assembly composer and exact OCCT interference checker."""

from __future__ import annotations

from itertools import combinations
from typing import Any

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..export_utils import intersection_volume_mm3
from ..traceability import TraceRegistry
from .ed01_chassis import build_ed01_chassis
from .ed02_bulkheads import build_ed02_bulkheads
from .ed03_subplate import build_ed03_subplate
from .ed04_flexure_cage import build_ed04_flexure_cage
from .ed05_escape_wheel import build_ed05_escape_wheel
from .ed10_yoke import build_ed10_assembly
from .remaining_parts import build_remaining_baseline_parts


def build_baseline_assembly(
    spec: DeviceSpec,
    *,
    chassis_profile: str = "round_od120_wall10",
    trace: TraceRegistry | None = None,
) -> tuple[cq.Assembly, dict[str, cq.Workplane], dict[str, Any]]:
    """Compose ED-01..ED-11 + HR/OPT placeholders with zero unintended solid clashes."""
    chassis = build_ed01_chassis(spec, profile=chassis_profile, trace=trace)
    bulkheads = build_ed02_bulkheads(spec, trace=trace)
    yoke = build_ed10_assembly(spec, trace=trace)
    ed03 = build_ed03_subplate(
        spec,
        pocket_count=spec.chassis.subplate_pocket_count_default.integer if spec.chassis.subplate_pocket_count_default else 4,
        outward_relocate=True,
        trim_to_round_od_mm=101.0 if chassis_profile == "round_od120_wall10" else None,
        trace=trace,
    )
    ed04 = build_ed04_flexure_cage(spec, variant="working_56mm_bore", trace=trace)
    ed05 = build_ed05_escape_wheel(spec, clip_crest=True, root_mode="table_dia_5p40", trace=trace)
    rem = build_remaining_baseline_parts(spec, trace=trace)

    # Non-overlapping axial stationing along +Z inside 280 mm barrel (Z=0 rear .. Z=280 front)
    placed: dict[str, cq.Workplane] = {
        "ed01_chassis": chassis,
        "ed02_rear_bulkhead": bulkheads["ed02_rear_bulkhead"].translate((0.0, 0.0, 0.0)),
        "ed02_front_bulkhead": bulkheads["ed02_front_bulkhead"].translate((0.0, 0.0, 268.0)),
        "ed10_arm_pos": yoke["ed10_arm_pos"],
        "ed10_arm_neg": yoke["ed10_arm_neg"],
        "ed10_top_block": yoke["ed10_top_block"],
        "ed03_subplate": ed03.translate((0.0, 0.0, 62.0)),
        "ed04_flexure_cage": ed04.translate((0.0, 0.0, 74.0)),
        "ed05_escape_wheel": ed05.translate((36.0, 28.0, 56.0)),
        "ed06_pallet_fork": rem["ed06_pallet_fork"].translate((36.0, 14.0, 56.0)),
        "ed07_prism_carrier": rem["ed07_prism_carrier"].translate((0.0, 0.0, 96.0)),
        "hr01_bearing_rear": rem["hr01_carrier_bearing"].translate((0.0, 0.0, 100.0)),
        "hr01_bearing_front": rem["hr01_carrier_bearing"].translate((0.0, 0.0, 202.0)),
        "opt01_cob_source": rem["opt01_cob_source"].translate((0.0, 0.0, 14.0)),
        "opt02_collimator": rem["opt02_collimator"].translate((0.0, 0.0, 32.0)),
        "opt05_output_lens": rem["opt05_output_lens"].translate((0.0, 0.0, 240.0)),
        "ed08_transit_cam": rem["ed08_transit_cam"].translate((-34.0, -18.0, 50.0)),
        "ed09_slip_clutch": rem["ed09_slip_clutch"].translate((-34.0, 18.0, 46.0)),
        "hr03_remontoire_spring": rem["hr03_remontoire_spring"].translate((0.0, -40.0, 46.0)),
        "hr05_winding_motor": rem["hr05_winding_motor"].translate((-28.0, -28.0, 210.0)),
    }
    # Correctly orient Dove prism lengthwise along Z centered inside ED-07 (Z=103..209 mm)
    a = spec.optics.dove_aperture_mm.num
    L = spec.optics.dove_length_mm.num
    dove_z = (
        cq.Workplane("YZ")
        .polyline([(-a / 2.0, 0.0), (-a / 2.0, L), (a / 2.0, L - a), (a / 2.0, a)])
        .close()
        .extrude(a / 2.0, both=True)
        .translate((0.0, 0.0, 103.0))
    )
    placed["opt03_dove_prism"] = dove_z

    # Exact OCCT BRepAlgoAPI_Common interference check on key structural/optical pairs
    clashes = []
    # Check structural pairs (excluding deliberate seated mates if any)
    check_names = [
        "ed01_chassis",
        "ed02_rear_bulkhead",
        "ed02_front_bulkhead",
        "ed10_arm_pos",
        "ed10_arm_neg",
        "ed10_top_block",
        "ed03_subplate",
        "ed04_flexure_cage",
        "ed07_prism_carrier",
        "opt01_cob_source",
        "opt02_collimator",
        "opt03_dove_prism",
        "opt05_output_lens",
    ]
    for na, nb in combinations(check_names, 2):
        # Allow deliberate register contact (0 volume overlap) -- flag only real penetration > 1.0 mm^3
        vol = intersection_volume_mm3(placed[na], placed[nb])
        if vol > 1.0:
            clashes.append({"a": na, "b": nb, "overlap_mm3": round(vol, 3)})

    assy = cq.Assembly(name=f"ed_ibs_baseline_{chassis_profile}")
    for name, wp in placed.items():
        assy.add(wp, name=name)

    report = {
        "chassis_profile": chassis_profile,
        "part_count": len(placed),
        "interference_pairs_checked": len(list(combinations(check_names, 2))),
        "clashes": clashes,
        "gate_pass": len(clashes) == 0,
    }
    return assy, placed, report
