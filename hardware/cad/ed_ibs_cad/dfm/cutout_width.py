"""Rotation-invariant inner-wire width measurement for DFM pre-flight.

Circular holes use the exact OCCT diameter. Convex non-circular cutouts use
the minimum Feret (caliper) width. Non-convex cutouts such as crescents use
the inscribed-circle diameter, because min Feret overstates a thin curved
sliver. All three measures are rotation-invariant.
"""

from __future__ import annotations

import math
from typing import Iterable

from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.GeomAbs import GeomAbs_Circle
from OCP.TopAbs import TopAbs_EDGE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

_SAMPLE_STEP_MM = 0.05
_CIRCLE_RADIUS_TOL_MM = 1e-4
_CIRCLE_CENTER_TOL_MM = 1e-3
_FULL_CIRCLE_ANGLE_TOL_RAD = 1e-3
_CONVEX_AREA_REL_TOL = 0.02
_INSCRIBED_GRID = 48


def _project_xy(point, axis: str) -> tuple[float, float]:
    if axis == "Z":
        return (float(point.X()), float(point.Y()))
    if axis == "Y":
        return (float(point.X()), float(point.Z()))
    return (float(point.Y()), float(point.Z()))


def _edge_length_mm(adaptor: BRepAdaptor_Curve) -> float:
    u0 = adaptor.FirstParameter()
    u1 = adaptor.LastParameter()
    n = 16
    length = 0.0
    prev = adaptor.Value(u0)
    for i in range(1, n + 1):
        cur = adaptor.Value(u0 + (u1 - u0) * i / n)
        length += math.sqrt(
            (cur.X() - prev.X()) ** 2 + (cur.Y() - prev.Y()) ** 2 + (cur.Z() - prev.Z()) ** 2
        )
        prev = cur
    return length


def sample_wire_points_2d(wire, axis: str) -> list[tuple[float, float]]:
    """Discretize an OCCT wire into ordered 2D points in the plate plane."""
    points: list[tuple[float, float]] = []
    explorer = BRepTools_WireExplorer(wire)
    while explorer.More():
        edge = TopoDS.Edge_s(explorer.Current())
        adaptor = BRepAdaptor_Curve(edge)
        u0 = adaptor.FirstParameter()
        u1 = adaptor.LastParameter()
        length = max(_edge_length_mm(adaptor), _SAMPLE_STEP_MM)
        n = max(8, int(math.ceil(length / _SAMPLE_STEP_MM)))
        samples = []
        for i in range(n + 1):
            p = adaptor.Value(u0 + (u1 - u0) * i / n)
            samples.append(_project_xy(p, axis))
        if edge.Orientation() == TopAbs_REVERSED:
            samples.reverse()
        for xy in samples:
            if not points or math.dist(points[-1], xy) > 1e-9:
                points.append(xy)
        explorer.Next()
    if len(points) >= 2 and math.dist(points[0], points[-1]) <= 1e-9:
        points = points[:-1]
    return points


def circular_hole_diameter_mm(wire) -> float | None:
    """Return exact diameter when the inner wire is one complete circular hole."""
    radii: list[float] = []
    centers: list[tuple[float, float, float]] = []
    total_angle = 0.0
    explorer = TopExp_Explorer(wire, TopAbs_EDGE)
    saw_edge = False
    while explorer.More():
        saw_edge = True
        edge = TopoDS.Edge_s(explorer.Current())
        adaptor = BRepAdaptor_Curve(edge)
        if adaptor.GetType() != GeomAbs_Circle:
            return None
        circle = adaptor.Circle()
        radii.append(float(circle.Radius()))
        loc = circle.Location()
        centers.append((float(loc.X()), float(loc.Y()), float(loc.Z())))
        total_angle += abs(float(adaptor.LastParameter()) - float(adaptor.FirstParameter()))
        explorer.Next()
    if not saw_edge or not radii:
        return None
    if max(radii) - min(radii) > _CIRCLE_RADIUS_TOL_MM:
        return None
    c0 = centers[0]
    for c in centers[1:]:
        if math.dist(c0, c) > _CIRCLE_CENTER_TOL_MM:
            return None
    if abs(total_angle - 2.0 * math.pi) > _FULL_CIRCLE_ANGLE_TOL_RAD:
        return None
    return 2.0 * radii[0]


def _cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def convex_hull(points: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
    """Andrew monotone chain. Returns hull vertices in counter-clockwise order."""
    uniq = sorted(set(points))
    if len(uniq) <= 2:
        return uniq
    lower: list[tuple[float, float]] = []
    for p in uniq:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(uniq):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def polygon_area(points: list[tuple[float, float]]) -> float:
    if len(points) < 3:
        return 0.0
    acc = 0.0
    n = len(points)
    for i in range(n):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % n]
        acc += x0 * y1 - x1 * y0
    return abs(acc) * 0.5


def min_feret_diameter_mm(points: list[tuple[float, float]]) -> float:
    """Minimum caliper width of a point set (equals the convex-hull min Feret)."""
    hull = convex_hull(points)
    if len(hull) < 2:
        raise ValueError("Need at least two distinct sample points to measure cutout width")
    if len(hull) == 2:
        return math.dist(hull[0], hull[1])

    min_width = math.inf
    n = len(hull)
    for i in range(n):
        x0, y0 = hull[i]
        x1, y1 = hull[(i + 1) % n]
        dx = x1 - x0
        dy = y1 - y0
        length = math.hypot(dx, dy)
        if length <= 1e-15:
            continue
        nx = -dy / length
        ny = dx / length
        projections = [px * nx + py * ny for px, py in hull]
        width = max(projections) - min(projections)
        if width < min_width:
            min_width = width
    if not math.isfinite(min_width):
        raise ValueError("Failed to compute a finite minimum Feret diameter")
    return float(min_width)


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    x, y = point
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        intersects = ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-30) + xi)
        if intersects:
            inside = not inside
        j = i
    return inside


def _dist_point_to_segment(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    vx = b[0] - a[0]
    vy = b[1] - a[1]
    wx = p[0] - a[0]
    wy = p[1] - a[1]
    vv = vx * vx + vy * vy
    if vv <= 1e-30:
        return math.dist(p, a)
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / vv))
    return math.hypot(p[0] - (a[0] + t * vx), p[1] - (a[1] + t * vy))


def min_distance_to_boundary(point: tuple[float, float], polygon: list[tuple[float, float]]) -> float:
    n = len(polygon)
    best = math.inf
    for i in range(n):
        best = min(best, _dist_point_to_segment(point, polygon[i], polygon[(i + 1) % n]))
    return best


def inscribed_diameter_mm(polygon: list[tuple[float, float]]) -> float:
    """Diameter of a sampled maximum inscribed circle inside the polygon."""
    if len(polygon) < 3:
        raise ValueError("Need a closed polygon to measure inscribed width")
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    best_r = 0.0
    best_p: tuple[float, float] | None = None
    for i in range(_INSCRIBED_GRID + 1):
        x = xmin + (xmax - xmin) * i / _INSCRIBED_GRID
        for j in range(_INSCRIBED_GRID + 1):
            y = ymin + (ymax - ymin) * j / _INSCRIBED_GRID
            pt = (x, y)
            if not _point_in_polygon(pt, polygon):
                continue
            r = min_distance_to_boundary(pt, polygon)
            if r > best_r:
                best_r = r
                best_p = pt
    if best_p is None:
        # Degenerate sampling: fall back to centroid-like average of vertices.
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        best_p = (cx, cy)
        best_r = min_distance_to_boundary(best_p, polygon)

    # Local refinement around the best grid sample.
    span_x = max((xmax - xmin) / _INSCRIBED_GRID, 1e-6)
    span_y = max((ymax - ymin) / _INSCRIBED_GRID, 1e-6)
    for _ in range(6):
        improved = False
        for dx in (-span_x, 0.0, span_x):
            for dy in (-span_y, 0.0, span_y):
                cand = (best_p[0] + dx, best_p[1] + dy)
                if not _point_in_polygon(cand, polygon):
                    continue
                r = min_distance_to_boundary(cand, polygon)
                if r > best_r + 1e-12:
                    best_r = r
                    best_p = cand
                    improved = True
        span_x *= 0.5
        span_y *= 0.5
        if not improved and span_x < 1e-4 and span_y < 1e-4:
            break
    return 2.0 * best_r


def measure_inner_wire_width_mm(wire, axis: str) -> float:
    """Minimum cutout width of one inner wire, in millimetres."""
    diameter = circular_hole_diameter_mm(wire)
    if diameter is not None:
        return diameter
    samples = sample_wire_points_2d(wire, axis)
    if len(samples) < 3:
        raise ValueError("Inner wire produced too few samples for width measurement")
    feret = min_feret_diameter_mm(samples)
    area = polygon_area(samples)
    hull_area = polygon_area(convex_hull(samples))
    convex = hull_area <= 1e-12 or (hull_area - area) / hull_area <= _CONVEX_AREA_REL_TOL
    if convex:
        return feret
    return inscribed_diameter_mm(samples)
