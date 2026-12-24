"""Rotation-invariant inner-wire width measurement for DFM pre-flight.

Circular holes use the exact OCCT diameter. Convex non-circular cutouts use
the minimum Feret (caliper) width. Non-convex cutouts use the narrowest
sustained neck, waist, or channel on the medial-axis ridge of the cutout
interior. Isolated corner samples and tapering tips such as a crescent are
ignored so the reported width stays the characteristic opening. All measures
are rotation-invariant.
"""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.GeomAbs import GeomAbs_Circle
from OCP.TopAbs import TopAbs_EDGE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from scipy import ndimage

_SAMPLE_STEP_MM = 0.05
_CIRCLE_RADIUS_TOL_MM = 1e-4
_CIRCLE_CENTER_TOL_MM = 1e-3
_FULL_CIRCLE_ANGLE_TOL_RAD = 1e-3
_CONVEX_AREA_REL_TOL = 0.02
_INSCRIBED_GRID = 48
_RASTER_PITCH_MM = 0.04
_RASTER_PAD_PX = 4
_MIN_RIDGE_COMPONENT_PX = 4
_NEAR_MIN_BAND_MM = 0.25
_FLAT_WIDTH_SPAN_MM = 0.50
_SUSTAINED_MIN_COUNT = 10
_SUSTAINED_MIN_EXTENT_MM = 0.55
_TIP_MEDIAN_FRACTION = 0.35
_NECK_INSCRIBED_GAP_MM = 0.30
_CHANNEL_PLATEAU_MM = 0.30
_LOBE_WAIST_GAP_MM = 1.00
_LOW_OUTLIER_FRACTION = 0.55
_LOW_OUTLIER_MIN_COUNT = 8
_LOW_OUTLIER_MIN_EXTENT_MM = 0.35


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


def _rasterize_polygon(polygon: list[tuple[float, float]], pitch: float = _RASTER_PITCH_MM) -> tuple[np.ndarray, float]:
    if len(polygon) < 3:
        raise ValueError("Need a closed polygon to rasterize a cutout")
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    nx = int(math.ceil((xmax - xmin) / pitch)) + 2 * _RASTER_PAD_PX
    ny = int(math.ceil((ymax - ymin) / pitch)) + 2 * _RASTER_PAD_PX
    if nx < 3 or ny < 3:
        raise ValueError("Cutout raster is too small to measure width")
    img = np.zeros((ny, nx), dtype=bool)
    n = len(polygon)
    for j in range(ny):
        y = ymin + (j - _RASTER_PAD_PX + 0.5) * pitch
        crossings: list[float] = []
        for i in range(n):
            x0, y0 = polygon[i]
            x1, y1 = polygon[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                crossings.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        crossings.sort()
        for left, right in zip(crossings[0::2], crossings[1::2]):
            i0 = int(math.floor((left - xmin) / pitch)) + _RASTER_PAD_PX
            i1 = int(math.ceil((right - xmin) / pitch)) + _RASTER_PAD_PX
            img[j, max(0, i0) : min(nx, i1)] = True
    if int(img.sum()) < 8:
        raise ValueError("Cutout raster produced too few interior samples")
    return img, pitch


def _medial_ridge_mask(dist: np.ndarray, interior: np.ndarray) -> np.ndarray:
    gy, gx = np.gradient(dist)
    mag = np.hypot(gx, gy)
    ny, nx = dist.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    ux = np.zeros_like(dist)
    uy = np.zeros_like(dist)
    nonzero = mag > 1e-9
    ux[nonzero] = gx[nonzero] / mag[nonzero]
    uy[nonzero] = gy[nonzero] / mag[nonzero]

    def _sample(shift_x: np.ndarray, shift_y: np.ndarray) -> np.ndarray:
        xi = np.clip(np.rint(xx + shift_x).astype(int), 0, nx - 1)
        yi = np.clip(np.rint(yy + shift_y).astype(int), 0, ny - 1)
        return dist[yi, xi]

    ridge = (
        interior
        & (dist >= _sample(ux, uy) - 1e-9)
        & (dist >= _sample(-ux, -uy) - 1e-9)
        & (dist > 0.0)
    )
    local_max = interior & (dist >= ndimage.maximum_filter(dist, size=3) - 1e-12) & (dist > 0.0)
    ridge = ridge | local_max
    if not bool(ridge.any()):
        raise ValueError("Failed to extract a medial-axis ridge for non-convex cutout width")
    return ridge


def _cleaned_ridge_mask(ridge: np.ndarray) -> np.ndarray:
    """Drop isolated ridge islands such as sharp outer-corner samples."""
    labeled, nlab = ndimage.label(ridge, structure=np.ones((3, 3), dtype=int))
    cleaned = np.zeros_like(ridge)
    for lab in range(1, nlab + 1):
        component = labeled == lab
        if int(component.sum()) >= _MIN_RIDGE_COMPONENT_PX:
            cleaned |= component
    if not bool(cleaned.any()):
        return ridge
    return cleaned


def _component_extent_mm(mask: np.ndarray, pitch: float) -> float:
    ys, xs = np.nonzero(mask)
    if ys.size == 0:
        return 0.0
    return math.hypot(float(ys.max() - ys.min()), float(xs.max() - xs.min())) * pitch


def _ridge_boundary_widths_mm(
    polygon: list[tuple[float, float]], ridge: np.ndarray, pitch: float
) -> np.ndarray:
    """Local opening width at ridge pixels, from exact distance to the sampled boundary."""
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    xmin = min(xs)
    ymin = min(ys)
    widths = np.zeros(ridge.shape, dtype=float)
    for y, x in zip(*np.nonzero(ridge)):
        px = xmin + (x - _RASTER_PAD_PX + 0.5) * pitch
        py = ymin + (y - _RASTER_PAD_PX + 0.5) * pitch
        widths[y, x] = 2.0 * min_distance_to_boundary((px, py), polygon)
    return widths


def _drop_unsustained_low_widths(ridge: np.ndarray, widths: np.ndarray, pitch: float) -> np.ndarray:
    """Remove short low-width ridge fragments that are not a neck or channel."""
    ridge_widths = widths[ridge]
    robust = float(np.percentile(ridge_widths, 20))
    low = ridge & (widths < _LOW_OUTLIER_FRACTION * max(robust, 1e-9))
    labeled, nlab = ndimage.label(low, structure=np.ones((3, 3), dtype=int))
    cleaned = ridge.copy()
    for lab in range(1, nlab + 1):
        component = labeled == lab
        if int(component.sum()) < _LOW_OUTLIER_MIN_COUNT or _component_extent_mm(component, pitch) < _LOW_OUTLIER_MIN_EXTENT_MM:
            cleaned[component] = False
    if not bool(cleaned.any()):
        return ridge
    return cleaned


def narrowest_channel_width_mm(polygon: list[tuple[float, float]]) -> float:
    """Narrowest sustained neck, waist, or channel width of a non-convex cutout."""
    interior, pitch = _rasterize_polygon(polygon)
    dist = ndimage.distance_transform_edt(interior) * pitch
    ridge = _cleaned_ridge_mask(_medial_ridge_mask(dist, interior))
    widths = _ridge_boundary_widths_mm(polygon, ridge, pitch)
    ridge = _drop_unsustained_low_widths(ridge, widths, pitch)
    ridge_widths = widths[ridge]
    ridge_min = float(ridge_widths.min())
    ridge_max = float(ridge_widths.max())
    ridge_median = float(np.median(ridge_widths))
    if (
        not math.isfinite(ridge_min)
        or ridge_min <= 0.0
        or not math.isfinite(ridge_max)
        or not math.isfinite(ridge_median)
    ):
        raise ValueError("Non-convex cutout produced a non-finite channel width")

    inscribed = inscribed_diameter_mm(polygon)
    if not math.isfinite(inscribed) or inscribed <= 0.0:
        raise ValueError("Non-convex cutout produced a non-finite inscribed width")

    # A nearly constant channel or waist reports that opening directly.
    if ridge_max - ridge_min <= _FLAT_WIDTH_SPAN_MM:
        return ridge_min

    near_min = ridge & (widths <= ridge_min + _NEAR_MIN_BAND_MM)
    linked = ndimage.binary_dilation(near_min, iterations=2) & ridge
    labeled, nlab = ndimage.label(linked, structure=np.ones((3, 3), dtype=int))
    best_count = 0
    best_extent = 0.0
    for lab in range(1, nlab + 1):
        component = (labeled == lab) & near_min
        if not bool(component.any()):
            continue
        best_count = max(best_count, int(component.sum()))
        best_extent = max(best_extent, _component_extent_mm(labeled == lab, pitch))
    sustained = best_count >= _SUSTAINED_MIN_COUNT or best_extent >= _SUSTAINED_MIN_EXTENT_MM
    # Crescent tips are much narrower than the median sliver width. A neck or
    # pointed waist stays near the median ridge opening even when the lobes are wide.
    tip_taper = ridge_min < _TIP_MEDIAN_FRACTION * ridge_median
    channel_plateau = (ridge_median - ridge_min) <= _CHANNEL_PLATEAU_MM
    lobe_waist = (inscribed - ridge_min) >= _LOBE_WAIST_GAP_MM
    if (
        sustained
        and not tip_taper
        and ridge_min < inscribed - _NECK_INSCRIBED_GAP_MM
        and (channel_plateau or lobe_waist)
    ):
        return ridge_min
    return inscribed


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
    return narrowest_channel_width_mm(samples)
