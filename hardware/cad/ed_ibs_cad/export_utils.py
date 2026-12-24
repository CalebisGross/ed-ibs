"""STEP AP242 and real-entity 2D DXF (LINE/ARC/CIRCLE) export helpers using OCCT and ezdxf."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import cadquery as cq
import ezdxf
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Line
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def solid_volume_mm3(shape_or_wp: Any) -> float:
    shape = shape_or_wp.val().wrapped if hasattr(shape_or_wp, "val") else shape_or_wp
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return float(props.Mass())


def intersection_volume_mm3(a: cq.Workplane, b: cq.Workplane) -> float:
    sa = a.val().wrapped
    sb = b.val().wrapped
    common = BRepAlgoAPI_Common(sa, sb)
    common.Build()
    if not common.IsDone():
        raise RuntimeError("BRepAlgoAPI_Common failed during interference check")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(common.Shape(), props)
    return max(0.0, float(props.Mass()))


def export_step_ap242(wp_or_compound: Any, path: Path) -> Path:
    """Export a CadQuery Workplane/Shape/Assembly to STEP AP242."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(wp_or_compound, "toCompound"):
        shape = wp_or_compound.toCompound().wrapped
    elif hasattr(wp_or_compound, "val"):
        shape = wp_or_compound.val().wrapped
    else:
        shape = wp_or_compound

    writer = STEPControl_Writer()
    Interface_Static.SetCVal_s("write.step.schema", "AP242DIS")
    Interface_Static.SetCVal_s("write.step.product.name", path.stem)
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    writer.Transfer(shape, STEPControl_AsIs)
    status = writer.Write(str(path))
    if status != IFSelect_RetDone:
        raise RuntimeError(f"STEP AP242 write failed for {path} (status={status})")
    return path


def export_planar_face_dxf(
    wp: cq.Workplane,
    normal_axis: str,
    take_max: bool,
    path: Path,
) -> dict[str, Any]:
    """Project the extreme planar face perpendicular to normal_axis into a 2D mm DXF.

    Emits real LINE, ARC, and CIRCLE entities only (zero meshes / polylines).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    axis_idx = {"X": 0, "Y": 1, "Z": 2}[normal_axis.upper()]
    sel_str = f">{normal_axis.upper()}" if take_max else f"<{normal_axis.upper()}"
    face = wp.faces(sel_str).val()

    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()

    def proj2d(p3: tuple[float, float, float]) -> tuple[float, float]:
        if axis_idx == 2:
            return (p3[0], p3[1])
        if axis_idx == 1:
            return (p3[0], p3[2])
        return (p3[1], p3[2])

    counts = {"LINE": 0, "CIRCLE": 0, "ARC": 0, "SKIPPED": 0}
    seen_circles: list[tuple[float, float, float]] = []

    exp = TopExp_Explorer(face.wrapped, TopAbs_EDGE)
    while exp.More():
        edge = TopoDS.Edge_s(exp.Current())
        adaptor = BRepAdaptor_Curve(edge)
        ctype = adaptor.GetType()
        u0 = adaptor.FirstParameter()
        u1 = adaptor.LastParameter()
        if ctype == GeomAbs_Line:
            p0 = adaptor.Value(u0)
            p1 = adaptor.Value(u1)
            a = proj2d((p0.X(), p0.Y(), p0.Z()))
            b = proj2d((p1.X(), p1.Y(), p1.Z()))
            if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-6:
                msp.add_line(a, b)
                counts["LINE"] += 1
        elif ctype == GeomAbs_Circle:
            circ = adaptor.Circle()
            loc = circ.Location()
            cx, cy = proj2d((loc.X(), loc.Y(), loc.Z()))
            r = float(circ.Radius())
            span = abs(u1 - u0)
            if span >= 2.0 * math.pi - 1e-4:
                if not any(math.hypot(cx - ox, cy - oy) < 1e-3 and abs(r - or_) < 1e-3 for ox, oy, or_ in seen_circles):
                    msp.add_circle((cx, cy), r)
                    seen_circles.append((cx, cy, r))
                    counts["CIRCLE"] += 1
            else:
                p0 = adaptor.Value(u0)
                p1 = adaptor.Value(u1)
                pm = adaptor.Value(0.5 * (u0 + u1))
                x0, y0 = proj2d((p0.X(), p0.Y(), p0.Z()))
                x1, y1 = proj2d((p1.X(), p1.Y(), p1.Z()))
                xm, ym = proj2d((pm.X(), pm.Y(), pm.Z()))
                a0 = math.degrees(math.atan2(y0 - cy, x0 - cx)) % 360.0
                a1 = math.degrees(math.atan2(y1 - cy, x1 - cx)) % 360.0
                am = math.degrees(math.atan2(ym - cy, xm - cx)) % 360.0
                # Determine CCW orientation in the projected 2D plane
                def in_ccw_span(ang: float, start: float, end: float) -> bool:
                    s = (ang - start) % 360.0
                    e = (end - start) % 360.0
                    return s <= e + 1e-6
                if in_ccw_span(am, a0, a1):
                    msp.add_arc((cx, cy), r, a0, a1)
                else:
                    msp.add_arc((cx, cy), r, a1, a0)
                counts["ARC"] += 1
        else:
            counts["SKIPPED"] += 1
        exp.Next()

    doc.saveas(str(path))
    return {"path": str(path), "entities": counts, "total": counts["LINE"] + counts["CIRCLE"] + counts["ARC"]}
