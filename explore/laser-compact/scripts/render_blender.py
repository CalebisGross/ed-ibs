"""
Blender headless renders, pass 3b.

Fixes: AgX/Filmic exposure, mesh-bisect half-section (boolean was a no-op on
hollow STLs), axial explode with ghost chassis + separated internals, in-frame
legend + mm scale bar, beam drawn through Dove prism.

  blender --background --python explore/laser-compact/scripts/render_blender.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "models" / "generated" / "parts_manifest.json"
GHOST = ROOT / "models" / "generated" / "current_tube_ghost.stl"
OUT = ROOT / "renders"
OUT.mkdir(parents=True, exist_ok=True)
RES = 1800

COLOR_OVERRIDE = {
    "chassis": (0.22, 0.26, 0.32),
    "rear_bulkhead": (0.18, 0.20, 0.24),
    "front_bulkhead": (0.18, 0.20, 0.24),
    "laser_CPS635": (0.85, 0.10, 0.10),
    "laser_CPS520": (0.10, 0.70, 0.20),
    "laser_CPS450": (0.15, 0.30, 0.90),
    "adapter_CPS635": (0.12, 0.12, 0.14),
    "adapter_CPS520": (0.12, 0.12, 0.14),
    "adapter_CPS450": (0.12, 0.12, 0.14),
    "dove_prism": (0.45, 0.85, 0.95),
    "dove_carrier": (0.20, 0.55, 0.40),
    "balance_ring": (0.25, 0.50, 0.85),
    "flexure_leaves": (0.75, 0.78, 0.82),
    "flexure_anchor_ring": (0.35, 0.38, 0.45),
    "escape_wheel": (0.90, 0.65, 0.10),
    "bearing_1": (0.95, 0.75, 0.10),
    "bearing_2": (0.95, 0.75, 0.10),
    "optical_barrel": (0.50, 0.52, 0.56),
    "heat_pad_placeholder": (0.90, 0.40, 0.10),
    "combiner_placeholder": (0.65, 0.20, 0.75),
    "indexer_placeholder": (0.95, 0.55, 0.05),
    "pallet_placeholder": (0.85, 0.35, 0.35),
    "electronics_placeholder": (0.10, 0.65, 0.50),
    "exit_optic_placeholder": (0.40, 0.75, 0.90),
    "window_placeholder": (0.70, 0.88, 0.95),
}

# Skip these name prefixes when half-sectioning / exploding mesh ops
SKIP_PREFIXES = ("legend", "scale", "leader", "beam", "txt", "section", "Cam", "sun", "fill", "rim")


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


def make_mat(name, rgb, metallic=0.35, roughness=0.42, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.4
    if alpha < 0.999:
        mat.blend_method = "BLEND"
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def import_stl(path: Path, name: str, color):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    rgb = COLOR_OVERRIDE.get(name, tuple(color))
    metal = 0.55 if name in {"chassis", "optical_barrel", "bearing_1", "bearing_2"} else 0.28
    rough = 0.32 if "laser" in name else 0.45
    if "placeholder" in name:
        metal, rough = 0.05, 0.55
    if name == "dove_prism":
        metal, rough = 0.0, 0.08
    mat = make_mat(name + "_mat", rgb, metallic=metal, roughness=rough)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def apply_mm_to_m(obj):
    obj.scale = (0.001, 0.001, 0.001)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.make_single_user(type="SELECTED_OBJECTS", object=True, obdata=True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.select_set(False)


def setup_world():
    world = bpy.data.worlds.new("World") if "World" not in bpy.data.worlds else bpy.data.worlds["World"]
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.10, 0.11, 0.13, 1.0)
    bg.inputs["Strength"].default_value = 0.30
    nt.links.new(bg.outputs[0], out.inputs[0])


def add_lights():
    def sun(name, rot, energy):
        data = bpy.data.lights.new(name=name, type="SUN")
        data.energy = energy
        data.angle = math.radians(18)
        data.color = (1.0, 0.98, 0.95)
        obj = bpy.data.objects.new(name=name, object_data=data)
        bpy.context.collection.objects.link(obj)
        obj.rotation_euler = Euler(rot, "XYZ")
        return obj

    def area(name, loc, energy, size):
        data = bpy.data.lights.new(name=name, type="AREA")
        data.energy = energy
        data.size = size
        data.color = (0.95, 0.97, 1.0)
        obj = bpy.data.objects.new(name=name, object_data=data)
        bpy.context.collection.objects.link(obj)
        obj.location = loc
        direction = Vector((0.0, 0.0, 0.055)) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return obj

    sun("sun_key", (math.radians(50), math.radians(10), math.radians(25)), 1.5)
    area("fill", (-0.18, -0.12, 0.16), 6.0, 0.45)
    area("rim", (0.12, 0.22, 0.08), 3.5, 0.28)


def add_camera(loc, look_at, lens=50):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.001
    cam_data.clip_end = 20.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = loc
    cam.rotation_euler = (Vector(look_at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def add_beam_through_prism(prism_z0_m, prism_z1_m, z0=0.004, z1=0.108):
    """Segmented emission beam on axis: into prism, through prism, out to window."""
    segments = [
        ("beam_in", z0, prism_z0_m, 0.0009, (1.0, 0.25, 0.08), 5.0),
        ("beam_in_prism", prism_z0_m, prism_z1_m, 0.0013, (1.0, 0.55, 0.15), 9.0),
        ("beam_out", prism_z1_m, z1, 0.0009, (1.0, 0.20, 0.05), 5.0),
    ]
    objs = []
    for name, a, b, r, col, strength in segments:
        depth = b - a
        if depth <= 0:
            continue
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=(0, 0, (a + b) / 2))
        beam = bpy.context.active_object
        beam.name = name
        mat = bpy.data.materials.new(name + "_mat")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        emit = nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = (*col, 1.0)
        emit.inputs["Strength"].default_value = strength
        links.new(emit.outputs[0], out.inputs[0])
        beam.data.materials.append(mat)
        objs.append(beam)
    return objs


def add_text(body, loc, size=0.0038, name=None, align="LEFT"):
    bpy.ops.object.text_add(location=loc)
    txt = bpy.context.active_object
    if name:
        txt.name = name
    txt.data.body = body
    txt.data.size = size
    txt.data.align_x = align
    txt.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    txt.data.materials.append(make_mat("txtmat_" + (name or body[:8]), (0.95, 0.95, 0.92), metallic=0.0, roughness=0.9))
    return txt


def add_legend(origin=(0.040, -0.010, 0.100)):
    """Compact legend kept inside typical camera frames (right side)."""
    entries = [
        ("Lasers (CPS)", (0.85, 0.10, 0.10)),
        ("Dove / carrier", (0.45, 0.85, 0.95)),
        ("Balance / flex", (0.25, 0.50, 0.85)),
        ("Escapement", (0.90, 0.65, 0.10)),
        ("Bearings", (0.95, 0.75, 0.10)),
        ("Placeholders", (0.95, 0.55, 0.05)),
        ("Chassis", (0.22, 0.26, 0.32)),
        ("Beam path", (1.0, 0.25, 0.08)),
    ]
    x0, y0, z0 = origin
    add_text("Legend", (x0, y0, z0 + 0.007), size=0.0036, name="legend_title")
    for i, (label, rgb) in enumerate(entries):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x0 + 0.002, y0, z0 - i * 0.0065))
        sw = bpy.context.active_object
        sw.name = f"legend_swatch_{i}"
        sw.scale = (0.0040, 0.0025, 0.0022)
        sw.data.materials.append(make_mat(f"leg_{i}", rgb, metallic=0.25, roughness=0.4))
        add_text(label, (x0 + 0.007, y0 - 0.001, z0 - i * 0.0065 - 0.001), size=0.0028, name=f"legend_txt_{i}")


def add_scale_bar(z=-0.008, y=-0.028, x0=-0.025):
    """50 mm scale bar in model meters."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x0 + 0.025, y, z))
    bar = bpy.context.active_object
    bar.name = "scale_bar_50mm"
    bar.scale = (0.025, 0.0010, 0.0007)
    bar.data.materials.append(make_mat("scalebar", (0.95, 0.95, 0.9), metallic=0.0, roughness=0.8))
    for i in range(6):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x0 + i * 0.010, y, z + 0.0010))
        tick = bpy.context.active_object
        tick.name = f"scale_tick_{i}"
        tick.scale = (0.00035, 0.0010, 0.0013)
        tick.data.materials.append(make_mat(f"tick_{i}", (0.95, 0.95, 0.9), metallic=0.0, roughness=0.8))
    add_text("0", (x0 - 0.001, y - 0.002, z + 0.0025), size=0.0026, name="scale_0")
    add_text("50 mm", (x0 + 0.038, y - 0.002, z + 0.0025), size=0.0026, name="scale_50")


def add_leader(label, part_point, text_point, size=0.0030):
    p0 = Vector(part_point)
    p1 = Vector(text_point)
    mid = (p0 + p1) / 2
    length = (p1 - p0).length
    if length < 1e-6:
        return
    bpy.ops.mesh.primitive_cylinder_add(radius=0.00022, depth=length, location=mid)
    line = bpy.context.active_object
    line.name = f"leader_{label[:20]}"
    direction = p1 - p0
    line.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    line.data.materials.append(make_mat("leader_" + label[:12], (0.9, 0.9, 0.85), metallic=0.0, roughness=0.7))
    add_text(label, (text_point[0], text_point[1], text_point[2]), size=size)


def world_centroid(obj):
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    if not verts:
        return Vector((0, 0, 0))
    return sum(verts, Vector((0, 0, 0))) / len(verts)


def half_section_bisect(objs, keep_positive_y=True):
    """
    True half-section via mesh bisect. Boolean DIFFERENCE is a no-op on these
    hollow CadQuery STLs in Blender 4.0; bisect with fill works.
    """
    for obj in list(objs):
        if obj.type != "MESH":
            continue
        if any(obj.name.startswith(p) for p in SKIP_PREFIXES):
            continue
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.bisect(
            plane_co=(0.0, 0.0, 0.0),
            plane_no=(0.0, 1.0, 0.0),
            clear_inner=keep_positive_y,   # remove -Y
            clear_outer=not keep_positive_y,
            use_fill=True,
        )
        bpy.ops.object.mode_set(mode="OBJECT")
        obj.select_set(False)


def ghost_chassis(obj, alpha=0.18):
    """Keep chassis as a faint shell so internals read."""
    if obj is None:
        return
    mat = obj.data.materials[0] if obj.data.materials else make_mat("ghost_ch", (0.22, 0.26, 0.32))
    mat.blend_method = "BLEND"
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.55


def configure_render(path: Path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 128
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.15
    scene.eevee.use_bloom = False
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.35
    scene.view_settings.gamma = 1.0
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    bpy.ops.render.render(write_still=True)


def load_assembly(include_electronics=True):
    clear_scene()
    setup_world()
    add_lights()
    manifest = json.loads(MANIFEST.read_text())
    objs = []
    by_name = {}
    for p in manifest["parts"]:
        if not include_electronics and p["name"] == "electronics_placeholder":
            continue
        stl = ROOT / p["stl"]
        if not stl.exists():
            continue
        obj = import_stl(stl, p["name"], p["color"])
        apply_mm_to_m(obj)
        objs.append(obj)
        by_name[p["name"]] = obj
    return objs, by_name, manifest


def prism_z_range_m(by_name):
    obj = by_name.get("dove_prism")
    if obj is None:
        return 0.0587, 0.0793
    zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    return min(zs), max(zs)


def render_cutaway():
    objs, by_name, _ = load_assembly(include_electronics=False)
    half_section_bisect(objs, keep_positive_y=True)
    # Soften chassis shell so colored internals dominate
    if "chassis" in by_name:
        ghost_chassis(by_name["chassis"], alpha=0.28)
    z0, z1 = prism_z_range_m(by_name)
    add_beam_through_prism(z0, z1, z0=0.004, z1=0.107)
    # Legend and scale kept close to axis so they stay inside the frame
    add_legend(origin=(0.028, -0.020, 0.100))
    add_scale_bar(z=0.002, y=-0.032, x0=-0.018)
    add_leader("CPS lasers", (0.008, 0.006, 0.024), (0.022, -0.022, 0.020))
    add_leader("Dove prism", (0.002, 0.003, 0.069), (0.022, -0.022, 0.069))
    add_leader("Balance ring", (0.014, 0.005, 0.069), (0.022, -0.022, 0.082))
    add_leader("Bearings", (0.007, 0.004, 0.055), (0.022, -0.022, 0.052))
    # Escape wheel sits near z~40 mm above lasers
    add_leader("Escapement", (0.004, 0.004, 0.042), (0.022, -0.022, 0.042))
    add_leader("Exit window", (0.004, 0.003, 0.106), (0.022, -0.022, 0.106))
    add_text("Half-section cutaway [modeled]", (-0.020, -0.034, 0.118), size=0.0034)
    # Pull back + wider FOV so legend/scale stay in frame
    add_camera((0.045, -0.175, 0.055), (0.005, 0.0, 0.055), lens=40)
    configure_render(OUT / "01_half_section_cutaway.png")


def render_exploded():
    objs, by_name, _ = load_assembly(include_electronics=True)

    # Ghost + half-cut chassis so it never hides the stack
    if "chassis" in by_name:
        half_section_bisect([by_name["chassis"]], keep_positive_y=True)
        ghost_chassis(by_name["chassis"], alpha=0.14)

    # Fixed axial explode order (bottom -> top) with large gaps
    order = [
        "electronics_placeholder",
        "rear_bulkhead",
        "laser_CPS635",
        "laser_CPS520",
        "laser_CPS450",
        "adapter_CPS635",
        "adapter_CPS520",
        "adapter_CPS450",
        "heat_pad_placeholder",
        "combiner_placeholder",
        "indexer_placeholder",
        "pallet_placeholder",
        "escape_wheel",
        "flexure_anchor_ring",
        "flexure_leaves",
        "bearing_1",
        "dove_carrier",
        "dove_prism",
        "balance_ring",
        "bearing_2",
        "optical_barrel",
        "exit_optic_placeholder",
        "window_placeholder",
        "front_bulkhead",
    ]

    gap = 0.016  # 16 mm between slots
    cursor = -0.005
    placed = set()
    for name in order:
        obj = by_name.get(name)
        if obj is None:
            continue
        c = world_centroid(obj)
        obj.location.z += cursor - c.z
        # Radial push for off-axis / lasers
        if name.startswith("laser_") or name.startswith("adapter_"):
            radial = math.hypot(c.x, c.y)
            if radial > 1e-6:
                push = 0.018
                obj.location.x += (c.x / radial) * push
                obj.location.y += (c.y / radial) * push
        if name == "electronics_placeholder":
            obj.location.x += 0.045
            obj.location.y -= 0.01
        if name == "dove_prism":
            obj.location.x += 0.022
        if name == "balance_ring":
            obj.location.x -= 0.018
        if name == "escape_wheel":
            obj.location.x += 0.020
        placed.add(name)
        cursor += gap

    # Chassis stays near mid-height as faint reference shell (not in order)
    if "chassis" in by_name:
        ch = by_name["chassis"]
        c = world_centroid(ch)
        ch.location.z += 0.08 - c.z
        ch.location.x -= 0.035

    add_legend(origin=(0.062, -0.040, 0.22))
    add_scale_bar(z=-0.025, y=-0.055, x0=-0.005)
    add_text("Exploded view [modeled]", (-0.01, -0.055, 0.30), size=0.0040)

    def tip(name, fallback):
        obj = by_name.get(name)
        if obj is None:
            return fallback
        c = world_centroid(obj)
        return (c.x, c.y, c.z)

    add_leader("Lasers", tip("laser_CPS635", (0.03, 0.0, 0.03)), (0.055, -0.035, tip("laser_CPS635", (0, 0, 0.03))[2]))
    add_leader("Combiner", tip("combiner_placeholder", (0, 0, 0.07)), (0.055, -0.035, tip("combiner_placeholder", (0, 0, 0.07))[2]))
    add_leader("Escapement", tip("escape_wheel", (0.02, 0, 0.12)), (0.055, -0.035, tip("escape_wheel", (0, 0, 0.12))[2]))
    add_leader("Dove + carrier", tip("dove_carrier", (0, 0, 0.16)), (0.055, -0.035, tip("dove_carrier", (0, 0, 0.16))[2]))
    add_leader("Balance", tip("balance_ring", (-0.02, 0, 0.18)), (0.055, -0.035, tip("balance_ring", (0, 0, 0.18))[2] + 0.01))
    add_leader("Exit / window", tip("window_placeholder", (0, 0, 0.26)), (0.055, -0.035, tip("window_placeholder", (0, 0, 0.26))[2]))

    add_camera((0.20, -0.28, 0.14), (0.02, 0.0, 0.12), lens=35)
    configure_render(OUT / "02_exploded.png")


def render_side_section_beam():
    objs, by_name, _ = load_assembly(include_electronics=False)
    half_section_bisect(objs, keep_positive_y=True)
    if "chassis" in by_name:
        ghost_chassis(by_name["chassis"], alpha=0.22)
    z0, z1 = prism_z_range_m(by_name)
    add_beam_through_prism(z0, z1, z0=0.004, z1=0.107)
    add_legend(origin=(0.026, -0.018, 0.100))
    add_scale_bar(z=0.002, y=-0.030, x0=-0.020)
    add_leader("Beam through Dove", (0.0, 0.0015, (z0 + z1) / 2), (0.020, -0.022, (z0 + z1) / 2))
    add_leader("CPS lasers", (0.008, 0.005, 0.024), (0.020, -0.022, 0.024))
    add_leader("Hollow carrier", (0.005, 0.004, 0.060), (0.020, -0.022, 0.048))
    add_leader("Exit window", (0.003, 0.002, 0.106), (0.020, -0.022, 0.106))
    add_text("Side section + beam through Dove [modeled]", (-0.022, -0.032, 0.118), size=0.0032)
    # Pull back so legend + 50 mm scale bar stay in frame
    add_camera((0.015, -0.195, 0.055), (0.0, 0.0, 0.055), lens=42)
    configure_render(OUT / "03_side_section_beam.png")


def render_scale_compare():
    objs, by_name, _ = load_assembly(include_electronics=False)
    # Half-section the study so size + internals both read
    half_section_bisect(objs, keep_positive_y=True)
    if "chassis" in by_name:
        ghost_chassis(by_name["chassis"], alpha=0.30)
    if GHOST.exists():
        ghost = import_stl(GHOST, "current_tube_ghost", [0.55, 0.57, 0.60])
        apply_mm_to_m(ghost)
        mat = ghost.data.materials[0]
        mat.blend_method = "BLEND"
        mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.28
        ghost.location.x = 0.10
    for obj in objs:
        obj.location.x -= 0.055
    add_legend(origin=(-0.100, -0.055, 0.145))
    add_scale_bar(z=-0.022, y=-0.075, x0=-0.070)
    add_text("Scale: study OD38.1x110 vs current OD120x280 [C]", (-0.070, -0.080, 0.175), size=0.0036)
    add_text("study", (-0.065, -0.045, -0.018), size=0.0036)
    add_text("current", (0.085, -0.045, -0.018), size=0.0036)
    add_camera((0.04, -0.38, 0.12), (0.02, 0.0, 0.07), lens=32)
    configure_render(OUT / "04_scale_compare.png")


def main():
    only = None
    import sys
    for a in sys.argv:
        if a.startswith("--only="):
            only = a.split("=", 1)[1]
    jobs = {
        "01": render_cutaway,
        "02": render_exploded,
        "03": render_side_section_beam,
        "04": render_scale_compare,
    }
    if only:
        for key in only.split(","):
            jobs[key]()
    else:
        render_cutaway()
        render_exploded()
        render_side_section_beam()
        render_scale_compare()
    print("Renders written to", OUT)


if __name__ == "__main__":
    main()
