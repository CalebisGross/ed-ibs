"""Baseline remaining parts (ED-06..ED-09, ED-11 placeholder) and HR/OPT placeholders."""

from __future__ import annotations

import math

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


def build_remaining_baseline_parts(spec: DeviceSpec, trace: TraceRegistry | None = None) -> dict[str, cq.Workplane]:
    ch = spec.chassis
    if trace is not None:
        trace.add("ED-07", "carrier_id_mm", ch.carrier_id_mm.num, "mm", "T", "D-02 working 56 mm clear bore", "D-02")
        trace.add("ED-11", "hatch_placeholder", "OPEN", "spec", "T", "D-43 material/thickness/qty OPEN sub-items", "D-43")

    # ED-06 Pallet fork carrier (envelope placeholder with 1.5 mm pivot bore)
    ed06 = (
        cq.Workplane("XY")
        .box(16.0, 4.0, 2.0, centered=(True, True, False))
        .cut(cq.Workplane("XY").workplane(offset=-1.0).circle(0.75).extrude(4.0))
    )
    # ED-07 Coaxial Dove prism carrier (working 56 mm bore, 65 mm journal OD, 120 mm length)
    ed07 = (
        cq.Workplane("XY")
        .circle(ch.carrier_od_mm.num / 2.0)
        .circle(ch.carrier_id_mm.num / 2.0)
        .extrude(ch.carrier_length_mm.num)
    )
    # ED-08 Transit lock cam (eccentric lobe + Dia 8 mm journal)
    ed08 = (
        cq.Workplane("XY")
        .circle(12.0)
        .extrude(6.0)
        .union(cq.Workplane("XY").center(3.5, 0.0).circle(9.0).extrude(6.0))
        .cut(cq.Workplane("XY").workplane(offset=-1.0).circle(4.0).extrude(8.0))
    )
    # ED-09 Magnetic hysteresis slip-clutch hub (6x Dia 6 mm pockets on 22 mm PCD)
    ed09 = cq.Workplane("XY").circle(18.0).circle(4.0).extrude(10.0)
    for i in range(6):
        ang = math.radians(i * 60.0)
        ed09 = ed09.cut(
            cq.Workplane("XY")
            .workplane(offset=7.0)
            .center(11.0 * math.cos(ang), 11.0 * math.sin(ang))
            .circle(3.0)
            .extrude(4.0)
        )
    # ED-11 Side access hatches placeholder (D-43 WORKING; material/thickness/qty OPEN)
    ed11 = cq.Workplane("XY").box(70.0, 50.0, 3.0, centered=(True, True, False))

    # HR-01..HR-07 & OPT-01..OPT-05 representative envelopes (design placeholders only)
    hr01 = (
        cq.Workplane("XY")
        .circle(ch.carrier_bearing_od_mm.num / 2.0)
        .circle(ch.carrier_bearing_id_mm.num / 2.0)
        .extrude(ch.carrier_bearing_w_mm.num)
    )
    hr02 = cq.Workplane("XY").circle(3.5).circle(1.5).extrude(3.0)
    hr03 = cq.Workplane("XY").circle(10.0).circle(5.0).extrude(4.2)
    hr04 = cq.Workplane("XY").box(0.6, 1.2, 2.5, centered=(True, True, False))
    hr05 = cq.Workplane("XY").circle(11.0).extrude(50.0)  # Maxon DCX 22 S placeholder
    hr06 = cq.Workplane("XY").box(10.0, 10.0, 24.0, centered=(True, True, False))
    hr07 = cq.Workplane("XY").circle(3.0).extrude(3.0)

    opt01 = cq.Workplane("XY").circle(14.0).extrude(4.0)  # 150 W COB envelope
    opt02 = cq.Workplane("XY").circle(25.0).extrude(14.0) # OPT-02 50 mm asphere
    a = spec.optics.dove_aperture_mm.num
    L = spec.optics.dove_length_mm.num
    opt03 = (
        cq.Workplane("XZ")
        .polyline([(0.0, -a / 2.0), (L, -a / 2.0), (L - a, a / 2.0), (a, a / 2.0)])
        .close()
        .extrude(a / 2.0, both=True)
    )
    opt04 = cq.Workplane("XY").box(25.4, 25.4, 25.4, centered=(True, True, True))
    opt05 = cq.Workplane("XY").circle(37.5).extrude(20.0) # OPT-05 75 mm doublet

    return {
        "ed06_pallet_fork": ed06,
        "ed07_prism_carrier": ed07,
        "ed08_transit_cam": ed08,
        "ed09_slip_clutch": ed09,
        "ed11_hatch_placeholder": ed11,
        "hr01_carrier_bearing": hr01,
        "hr02_gear_bearing": hr02,
        "hr03_remontoire_spring": hr03,
        "hr04_pallet_stone": hr04,
        "hr05_winding_motor": hr05,
        "hr06_trim_actuator": hr06,
        "hr07_encoder_magnet": hr07,
        "opt01_cob_source": opt01,
        "opt02_collimator": opt02,
        "opt03_dove_prism": opt03,
        "opt04_cube_splitter": opt04,
        "opt05_output_lens": opt05,
    }
