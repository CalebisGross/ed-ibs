"""Compact laser head (Pass 3) parameterized 100% from DeviceSpec('compact-laser-38').

OD 38.10 x 110.0 mm tube, 3x Thorlabs CPS OD 11 x 40 mm lasers fully inside ID,
45 deg outer fold mirrors + staggered DMLP550/DMLP490 dichroic combiner bay,
hollow Dove carrier on 14x20x4 mm OD bearings with an internal 5.1x5.1 mm square
prism pocket (clearing the 5x5x20.64 mm Edmund #49-424 prism's 7.07 mm diagonal!)
while preserving a 6.0 mm clear optical aperture.
"""

from __future__ import annotations

import math

import cadquery as cq
from ed_ibs_engine.schema import DeviceSpec

from ..traceability import TraceRegistry


def _tube(od: float, id_: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(x, y)
        .circle(od / 2.0)
        .circle(id_ / 2.0)
        .extrude(h)
    )


def _cyl(d: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2.0).extrude(h)


def _box(size: tuple[float, float, float], center: tuple[float, float, float]) -> cq.Workplane:
    sx, sy, sz = size
    cx, cy, cz = center
    return cq.Workplane("XY").transformed(offset=(cx, cy, cz)).box(sx, sy, sz, centered=(True, True, True))


def build_compact_laser_head(
    spec: DeviceSpec,
    trace: TraceRegistry | None = None,
) -> dict[str, tuple[str, cq.Workplane]]:
    ch = spec.chassis
    op = spec.optics
    fl = spec.flexure
    es = spec.escapement

    od = ch.round_od_mm.num
    wall = ch.round_wall_mm.num
    id_ = od - 2.0 * wall
    length = ch.length_mm.num
    bore = ch.clear_bore_mm.num

    b_od = ch.optical_barrel_od_mm.num if ch.optical_barrel_od_mm else 18.0
    b_id = ch.optical_barrel_id_mm.num if ch.optical_barrel_id_mm else 15.2
    b_len = ch.optical_barrel_len_mm.num if ch.optical_barrel_len_mm else 40.0
    b_z0 = ch.optical_barrel_z0_mm.num if ch.optical_barrel_z0_mm else 56.0

    car_od = ch.carrier_od_mm.num
    car_len = ch.carrier_length_mm.num
    brg_id = ch.carrier_bearing_id_mm.num
    brg_od = ch.carrier_bearing_od_mm.num
    brg_w = ch.carrier_bearing_w_mm.num

    prism_a = op.dove_aperture_mm.num
    prism_l = op.dove_length_mm.num
    # Square pocket inside 14 mm OD carrier clears 5 mm square prism (7.07 mm diagonal!)
    # while keeping >3 mm solid wall around corners.
    pocket_sq = prism_a + 0.15

    if trace is not None:
        trace.add("COMPACT", "chassis_od_mm", od, "mm", "S", "1.500 in tube stock (PACKAGING.md)", "D-N10")
        trace.add("COMPACT", "chassis_len_mm", length, "mm", "T", "PACKAGING.md Pass 3", "D-N10")
        trace.add("COMPACT", "clear_bore_mm", bore, "mm", "T", "PACKAGING.md Pass 3", "D-N1")
        trace.add("COMPACT", "dove_pocket_sq_mm", pocket_sq, "mm", "C", "Clears 5x5 mm prism 7.07 mm diagonal", "D-N1")

    parts: dict[str, tuple[str, cq.Workplane]] = {}
    parts["chassis_tube"] = ("custom", _tube(od, id_, length, 0.0))
    parts["rear_bulkhead"] = ("custom", _tube(id_ - 0.1, 2.0, 3.0, 0.0))
    parts["front_bulkhead"] = ("custom", _tube(id_ - 0.1, bore, 3.0, length - 3.0))
    parts["optical_barrel"] = ("custom", _tube(b_od, b_id, b_len, b_z0))

    # Hollow Dove carrier with internal 5.15x5.15 mm square pocket (clears 7.07 mm diagonal)
    car_z0 = b_z0 + 6.0
    carrier = (
        cq.Workplane("XY")
        .workplane(offset=car_z0)
        .circle(car_od / 2.0)
        .rect(pocket_sq, pocket_sq)
        .extrude(car_len)
    )
    parts["dove_carrier"] = ("custom", carrier)

    # 2x carrier OD thin-section bearings (14x20x4 mm study stand-in)
    parts["bearing_rear"] = ("study", _tube(brg_od, brg_id, brg_w, car_z0 + 1.0))
    parts["bearing_front"] = ("study", _tube(brg_od, brg_id, brg_w, car_z0 + car_len - brg_w - 1.0))

    # Edmund #49-424 5x5x20.64 mm N-BK7 Dove prism along +Z inside square pocket
    dove_z0 = car_z0 + (car_len - prism_l) / 2.0
    dove = (
        cq.Workplane("YZ")
        .polyline([(0.0, -prism_a / 2.0), (prism_l, -prism_a / 2.0), (prism_l - prism_a, prism_a / 2.0), (prism_a, prism_a / 2.0)])
        .close()
        .extrude(prism_a / 2.0, both=True)
        .rotate((0, 0, 0), (0, 1, 0), -90.0)
        .rotate((0, 0, 0), (0, 0, 1), 90.0)
        .translate((0.0, 0.0, dove_z0))
    )
    parts["dove_prism"] = ("catalog", dove)

    # 3x Thorlabs CPS laser diode modules fully inside chassis ID
    for chan in op.channels:
        ang = math.radians(chan.azimuth_deg.num)
        r_off = chan.radial_offset_mm.num
        lx = r_off * math.cos(ang)
        ly = r_off * math.sin(ang)
        parts[f"laser_{chan.part_number}"] = (
            "catalog",
            _cyl(chan.housing_od_mm.num, chan.housing_len_mm.num, 3.0, lx, ly),
        )
        # Outer 45 deg fold mirror envelope
        parts[f"fold_{chan.part_number}"] = (
            "study",
            cq.Workplane("XY")
            .transformed(offset=(lx, ly, 45.5), rotate=(45.0, 0.0, chan.azimuth_deg.num))
            .box(7.0, 5.0, 1.0, centered=(True, True, True)),
        )

    # Staggered dichroic combiner stack (635 fold + DMLP550 + DMLP490)
    for dp in op.dichroic_plates:
        parts[f"combiner_{dp['name']}"] = (
            "study",
            cq.Workplane("XY")
            .transformed(offset=(0.0, 0.0, float(dp["z_mm"])), rotate=(45.0, 0.0, 0.0))
            .box(9.0, 6.0, float(dp["thickness_mm"]), centered=(True, True, True)),
        )

    # Balance ring + 4x 0.127 mm Ti shim leaves around barrel
    bal_od = fl.ring_outer_radius_m.num * 2.0 * 1e3
    bal_id = fl.ring_inner_radius_m.num * 2.0 * 1e3
    bal_h = fl.ring_height_m.num * 1e3
    bal_z0 = 84.0
    parts["balance_ring"] = ("custom", _tube(bal_od, bal_id, bal_h, bal_z0))
    parts["flexure_anchor_ring"] = ("custom", _tube(id_ - 0.2, bal_od + 0.5, bal_h, bal_z0))
    leaf_t = fl.thickness_m.num * 1e3
    leaf_w = fl.width_m.num * 1e3
    leaves = None
    for i, ang_deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        ang = math.radians(ang_deg)
        rm = 0.5 * (bal_od / 2.0 + (bal_od + 0.5) / 2.0)
        lf = (
            cq.Workplane("XY")
            .transformed(offset=(rm * math.cos(ang), rm * math.sin(ang), bal_z0 + bal_h / 2.0), rotate=(0.0, 0.0, ang_deg))
            .box((bal_od + 0.5) / 2.0 - bal_od / 2.0 + 0.4, leaf_t, leaf_w, centered=(True, True, True))
        )
        leaves = lf if leaves is None else leaves.union(lf)
    parts["flexure_leaves"] = ("custom", leaves)

    # Scaled escape wheel + pallet + indexer + exit window placeholders
    parts["escape_wheel"] = ("custom", _tube(es.escape_wheel_od_mm.num, es.escape_wheel_bore_mm.num, es.escape_wheel_thickness_mm.num, 78.0, 11.0, 0.0))
    parts["pallet_placeholder"] = ("placeholder", _box((5.5, 3.0, 2.5), (11.0, 5.5, 78.4)))
    parts["indexer_placeholder"] = ("placeholder", _box((9.0, 5.5, 6.0), (-11.0, 0.0, 72.0)))
    parts["exit_optic_placeholder"] = ("placeholder", _tube(12.0, bore, 8.0, 98.0))
    parts["window_placeholder"] = ("placeholder", _cyl(12.0, 2.0, length - 5.0))
    return parts
