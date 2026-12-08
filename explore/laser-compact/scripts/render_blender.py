"""
Blender headless renders, pass 3c.

Fixes: true 50 mm scale bar in the section plane, per-laser beams into the
staggered dichroic combiner then on-axis through Dove, leader endpoints on
named parts, full-frame explode and scale-compare.

  blender --background --python explore/laser-compact/scripts/render_blender.py
"""

from __future__ import annotations

import json
import math
import sys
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
    "combiner_bay": (0.45, 0.15, 0.55),
    "fold_CPS635": (0.55, 0.55, 0.60),
    "fold_CPS520": (0.55, 0.55, 0.60),
    "fold_CPS450": (0.55, 0.55, 0.60),
    "dichroic_635": (0.75, 0.20, 0.20),
    "dichroic_DMLP550": (0.20, 0.70, 0.35),
    "dichroic_DMLP490": (0.25, 0.35, 0.85),
    "indexer_placeholder": (0.95, 0.55, 0.05),
    "pallet_placeholder": (0.85, 0.35, 0.35),
    "electronics_placeholder": (0.10, 0.65, 0.50),
    "exit_optic_placeholder": (0.40, 0.75, 0.90),
    "window_placeholder": (0.70, 0.88, 0.95),
}

SKIP_PREFIXES = (
    "legend", "scale", "leader", "beam", "txt", "section", "Cam", "sun", "fill", "rim", "ref_"
)

# Triad + inject heights must match compact_laser_fixture.py
TRIAD_R_MM = 7.505553499465135
LASER_SPECS = [
    # name, ang_deg, inject_z_mm, rgb
    ("CPS635", 0.0, 47.0, (1.0, 0.15, 0.10)),
    ("CPS520", 120.0, 51.0, (0.15, 0.95, 0.25)),
    ("CPS450", 240.0, 55.0, (0.25, 0.40, 1.0)),
]
LASER_Z0_MM = 4.0
LASER_L_MM = 40.0
CHASSIS_OD_MM = 38.10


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
    if "placeholder" in name or name == "combiner_bay":
        metal, rough = 0.05, 0.55
    if name.startswith("dichroic") or name.startswith("fold_"):
        metal, rough = 0.85, 0.12
    if name == "dove_prism":
        metal, rough = 0.0, 0.08
    alpha = 0.22 if name == "combiner_bay" else 1.0
    mat = make_mat(name + "_mat", rgb, metallic=metal, roughness=rough, alpha=alpha)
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

    sun("sun_key", (math.radians(50), math.radians(10), math.radians(25)), 1.5)
    area("fill", (-0.18, -0.12, 0.16), 6.0, 0.45)
    area("rim", (0.12, 0.22, 0.08), 3.5, 0.28)


def add_camera(loc, look_at, lens=50, ortho_scale=None):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.001
    cam_data.clip_end = 20.0
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = loc
    cam.rotation_euler = (Vector(look_at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def emission_mat(name, rgb, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*rgb, 1.0)
    emit.inputs["Strength"].default_value = strength
    links.new(emit.outputs[0], out.inputs[0])
    return mat


def add_beam_segment(name, p0, p1, radius, rgb, strength=6.0):
    """Cylinder from p0 to p1 (meters)."""
    p0 = Vector(p0)
    p1 = Vector(p1)
    direction = p1 - p0
    length = direction.length
    if length < 1e-6:
        return None
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, location=(p0 + p1) / 2)
    beam = bpy.context.active_object
    beam.name = name
    beam.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    beam.data.materials.append(emission_mat(name + "_mat", rgb, strength))
    return beam


def add_optical_beams(prism_z0_m, prism_z1_m, window_z_m=0.108, include_cut_laser=True):
    """
    Per-laser: aperture -> outer fold -> on-axis dichroic, then combined +Z
    through Dove to the exit window. Beams are never half-sectioned.
    """
    objs = []
    aperture_z = (LASER_Z0_MM + LASER_L_MM) * 0.001
    r_beam = 0.00115  # ~1.15 mm radius so doglegs read clearly
    for tag, ang, z_inj_mm, rgb in LASER_SPECS:
        if (not include_cut_laser) and ang > 180:
            continue
        rad = math.radians(ang)
        lx = TRIAD_R_MM * 0.001 * math.cos(rad)
        ly = TRIAD_R_MM * 0.001 * math.sin(rad)
        z_inj = z_inj_mm * 0.001
        # Start just above the housing so the ray is not buried in the CPS mesh
        z_start = aperture_z + 0.0008
        objs.append(add_beam_segment(f"beam_{tag}_out", (lx, ly, z_start), (lx, ly, z_inj), r_beam, rgb, 9.0))
        objs.append(add_beam_segment(f"beam_{tag}_radial", (lx, ly, z_inj), (0.0, 0.0, z_inj), r_beam, rgb, 9.0))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r_beam * 1.8, location=(lx, ly, z_inj))
        sph = bpy.context.active_object
        sph.name = f"beam_{tag}_fold_pt"
        sph.data.materials.append(emission_mat(f"beam_{tag}_fold_mat", rgb, 10.0))
        objs.append(sph)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r_beam * 1.5, location=(0.0, 0.0, z_inj))
        sph2 = bpy.context.active_object
        sph2.name = f"beam_{tag}_axis_pt"
        sph2.data.materials.append(emission_mat(f"beam_{tag}_axis_mat", rgb, 8.0))
        objs.append(sph2)
        z_next = min(z_inj + 0.0038, 0.056)
        objs.append(add_beam_segment(f"beam_{tag}_up", (0.0, 0.0, z_inj), (0.0, 0.0, z_next), r_beam * 0.95, rgb, 7.0))

    z_comb = 0.056
    combined = (1.0, 0.55, 0.15)
    objs.append(add_beam_segment("beam_combined_in", (0, 0, z_comb), (0, 0, prism_z0_m), 0.00115, combined, 7.0))
    objs.append(add_beam_segment("beam_combined_prism", (0, 0, prism_z0_m), (0, 0, prism_z1_m), 0.00135, (1.0, 0.70, 0.25), 10.0))
    objs.append(add_beam_segment("beam_combined_out", (0, 0, prism_z1_m), (0, 0, window_z_m), 0.00115, combined, 7.0))
    return [o for o in objs if o is not None]
def add_text(body, loc, size=0.0038, name=None, align="LEFT"):
    bpy.ops.object.text_add(location=loc)
    txt = bpy.context.active_object
    if name:
        txt.name = name
    txt.data.body = body
    txt.data.size = size
    txt.data.align_x = align
    txt.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    txt.data.materials.append(
        make_mat("txtmat_" + (name or body[:8]), (0.95, 0.95, 0.92), metallic=0.0, roughness=0.9)
    )
    return txt


def add_legend(origin=(0.040, -0.010, 0.085)):
    entries = [
        ("Lasers (CPS)", (0.85, 0.10, 0.10)),
        ("Dove / carrier", (0.45, 0.85, 0.95)),
        ("Balance / flex", (0.25, 0.50, 0.85)),
        ("Escapement", (0.90, 0.65, 0.10)),
        ("Bearings", (0.95, 0.75, 0.10)),
        ("Dichroics", (0.25, 0.35, 0.85)),
        ("Chassis", (0.22, 0.26, 0.32)),
        ("Beam path", (1.0, 0.45, 0.12)),
    ]
    x0, y0, z0 = origin
    add_text("Legend", (x0, y0, z0 + 0.006), size=0.0032, name="legend_title")
    for i, (label, rgb) in enumerate(entries):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x0 + 0.002, y0, z0 - i * 0.0058))
        sw = bpy.context.active_object
        sw.name = f"legend_swatch_{i}"
        sw.scale = (0.0036, 0.0022, 0.0020)
        sw.data.materials.append(make_mat(f"leg_{i}", rgb, metallic=0.25, roughness=0.4))
        add_text(label, (x0 + 0.0065, y0 - 0.001, z0 - i * 0.0058 - 0.0008), size=0.0025, name=f"legend_txt_{i}")


def _solid_bar(name, x0, x1, y, z, height, depth, rgb, emit=0.0):
    """Axis-aligned bar from x0..x1 in meters. Built from a cube with applied scale."""
    length = x1 - x0
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, y, z))
    bar = bpy.context.active_object
    bar.name = name
    bar.scale = (length, depth, height)
    bpy.context.view_layer.objects.active = bar
    bar.select_set(True)
    bpy.ops.object.make_single_user(type="SELECTED_OBJECTS", object=True, obdata=True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bar.select_set(False)
    if emit > 0:
        bar.data.materials.append(emission_mat(name + "_mat", rgb, emit))
    else:
        bar.data.materials.append(make_mat(name + "_mat", rgb, metallic=0.0, roughness=0.85))
    return bar


def add_scale_bar(z=-0.008, y=0.0, x0=-0.025, length_mm=50.0):
    """
    True-length bars in the section plane (y=0).
    Longer white bar = 50 mm. Shorter cyan bar = chassis OD 38.1 mm.
    Ortho views make the length ratio match the chassis diameter.
    """
    length_m = length_mm * 0.001
    od_m = CHASSIS_OD_MM * 0.001
    assert length_m > od_m
    _solid_bar("scale_bar_50mm", x0, x0 + length_m, y, z, height=0.0020, depth=0.0018, rgb=(1.0, 1.0, 0.92), emit=2.5)
    add_text("0", (x0 - 0.003, y - 0.001, z + 0.004), size=0.0026, name="scale_0")
    add_text(f"{int(length_mm)} mm scale", (x0 + length_m + 0.002, y - 0.001, z + 0.004), size=0.0025, name="scale_50")
    _solid_bar("ref_chassis_od_bar", x0, x0 + od_m, y, z + 0.0045, height=0.0016, depth=0.0016, rgb=(0.25, 0.85, 1.0), emit=3.0)
    add_text("OD 38.1 mm (shorter)", (x0 + od_m + 0.002, y - 0.001, z + 0.007), size=0.0023, name="scale_od")


def add_leader(label, part_point, text_point, size=0.0028, align="LEFT"):
    p0 = Vector(part_point)
    p1 = Vector(text_point)
    mid = (p0 + p1) / 2
    length = (p1 - p0).length
    if length < 1e-6:
        return
    bpy.ops.mesh.primitive_cylinder_add(radius=0.00018, depth=length, location=mid)
    line = bpy.context.active_object
    line.name = f"leader_{label[:20]}"
    line.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler()
    line.data.materials.append(make_mat("leader_" + label[:12], (0.9, 0.9, 0.85), metallic=0.0, roughness=0.7))
    add_text(label, (text_point[0], text_point[1], text_point[2]), size=size, align=align)


def world_centroid(obj):
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    if not verts:
        return Vector((0, 0, 0))
    return sum(verts, Vector((0, 0, 0))) / len(verts)


def tip_of(by_name, name, fallback):
    obj = by_name.get(name)
    if obj is None:
        return Vector(fallback)
    return world_centroid(obj)


def half_section_bisect(objs, keep_positive_y=True):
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
            clear_inner=keep_positive_y,
            clear_outer=not keep_positive_y,
            use_fill=True,
        )
        bpy.ops.object.mode_set(mode="OBJECT")
        obj.select_set(False)


def ghost_chassis(obj, alpha=0.18):
    if obj is None:
        return
    mat = obj.data.materials[0]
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
        return 0.062, 0.082
    zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    return min(zs), max(zs)


def window_z_m(by_name):
    obj = by_name.get("window_placeholder")
    if obj is None:
        return 0.108
    return world_centroid(obj).z


def render_cutaway():
    objs, by_name, _ = load_assembly(include_electronics=False)
    half_section_bisect(objs, keep_positive_y=True)
    if "chassis" in by_name:
        ghost_chassis(by_name["chassis"], alpha=0.22)
    # Hide bay shell so dichroics + dogleg beams stay visible
    if "combiner_bay" in by_name:
        by_name["combiner_bay"].hide_render = True
        by_name["combiner_bay"].hide_viewport = True

    z0, z1 = prism_z_range_m(by_name)
    add_optical_beams(z0, z1, window_z_m(by_name), include_cut_laser=True)

    # Legend lower-right; exit callout stays on the left
    add_legend(origin=(0.034, -0.015, 0.048))
    add_scale_bar(z=-0.012, y=0.0, x0=-0.025, length_mm=50.0)

    esc = tip_of(by_name, "escape_wheel", (0.012, 0.004, 0.082))
    dove = tip_of(by_name, "dove_prism", (0.0, 0.002, 0.072))
    bal = tip_of(by_name, "balance_ring", (0.014, 0.004, 0.068))
    brg = tip_of(by_name, "bearing_1", (0.008, 0.003, 0.060))
    win = tip_of(by_name, "window_placeholder", (0.0, 0.002, 0.106))
    las635 = tip_of(by_name, "laser_CPS635", (0.008, 0.0, 0.024))
    las520 = tip_of(by_name, "laser_CPS520", (-0.004, 0.006, 0.024))
    dich = tip_of(by_name, "dichroic_DMLP550", (0.0, 0.002, 0.051))

    # Left-side callouts for lasers; right-side for optics (avoids legend clash)
    add_leader("CPS635", (las635.x, 0.003, las635.z), (-0.030, -0.012, 0.020), size=0.0025)
    add_leader("CPS520", (las520.x, max(las520.y, 0.003), las520.z), (-0.030, -0.012, 0.032), size=0.0025)
    add_leader("CPS450 in cut half", (0.004, 0.002, 0.026), (-0.030, -0.012, 0.010), size=0.0023)
    # Point at the radial dogleg from CPS635 into the axis
    add_leader("635 dogleg", (0.004, 0.003, 0.047), (0.028, -0.012, 0.040), size=0.0024)
    add_leader("Combiner", (dich.x, 0.003, dich.z), (0.028, -0.012, 0.050), size=0.0025)
    # Escapement sits high on the barrel (+X); keep leader away from lasers
    add_leader("Escapement", (max(esc.x, 0.010), 0.004, max(esc.z, 0.078)), (0.028, -0.012, 0.086), size=0.0025)
    add_leader("Bearings", (brg.x, max(brg.y, 0.002), brg.z), (0.028, -0.012, 0.058), size=0.0025)
    add_leader("Dove prism", (dove.x, 0.003, dove.z), (0.028, -0.012, dove.z), size=0.0025)
    add_leader("Balance ring", (bal.x, max(bal.y, 0.002), bal.z), (-0.030, -0.012, bal.z), size=0.0025)
    add_leader("Exit window", (win.x, 0.003, win.z), (-0.030, -0.012, 0.102), size=0.0025)

    add_text("Half-section cutaway [modeled]", (-0.030, -0.020, 0.122), size=0.0030)
    # Orthographic: 50 mm bar and OD 38.1 must share true scale
    add_camera((0.0, -0.25, 0.050), (0.0, 0.0, 0.050), lens=50, ortho_scale=0.145)
    configure_render(OUT / "01_half_section_cutaway.png")

def render_exploded():
    """Clean axial explode in assembly order. No offset chassis block."""
    objs, by_name, _ = load_assembly(include_electronics=False)
    # Hide chassis / bay solids; explode is internals only
    for hide in ("chassis", "combiner_bay", "rear_bulkhead", "front_bulkhead"):
        if hide in by_name:
            by_name[hide].hide_render = True
            by_name[hide].hide_viewport = True

    # Axial groups bottom -> top (assembly order). Small radial spread only within a layer.
    stages = [
        (["laser_CPS635", "laser_CPS520", "laser_CPS450", "adapter_CPS635", "adapter_CPS520", "adapter_CPS450"], 0.010),
        (["fold_CPS635", "fold_CPS520", "fold_CPS450", "dichroic_635", "dichroic_DMLP550", "dichroic_DMLP490"], 0.008),
        (["escape_wheel", "pallet_placeholder", "indexer_placeholder"], 0.010),
        (["bearing_1", "dove_carrier", "dove_prism", "bearing_2"], 0.008),
        (["flexure_anchor_ring", "flexure_leaves", "balance_ring"], 0.008),
        (["optical_barrel", "exit_optic_placeholder", "window_placeholder"], 0.008),
    ]

    cursor = 0.02
    stage_z = []
    for names, gap in stages:
        present = [n for n in names if n in by_name]
        if not present:
            continue
        zs = [world_centroid(by_name[n]).z for n in present]
        z_mid = sum(zs) / len(zs)
        for n in present:
            obj = by_name[n]
            c = world_centroid(obj)
            obj.location.z += cursor - z_mid
            # keep near axis; tiny radial fan for co-planar lasers only
            if n.startswith("laser_") or n.startswith("adapter_"):
                radial = math.hypot(c.x, c.y)
                if radial > 1e-6:
                    obj.location.x += (c.x / radial) * 0.006
                    obj.location.y += (c.y / radial) * 0.006
        stage_z.append((present[0], cursor))
        cursor += gap + 0.018

    # Legend far right; leaders/text far left so neither overlaps geometry
    add_legend(origin=(0.055, -0.032, 0.155))
    add_scale_bar(z=-0.012, y=0.0, x0=-0.018, length_mm=50.0)
    add_text("Exploded view [modeled] axial assembly order", (-0.050, -0.045, cursor + 0.018), size=0.0034)

    label_plan = [
        ("laser_CPS635", "1 Lasers", 0.018),
        ("dichroic_DMLP550", "2 Combiner", 0.042),
        ("escape_wheel", "3 Escapement", 0.066),
        ("dove_carrier", "4 Dove+carrier", 0.092),
        ("balance_ring", "5 Balance/flex", 0.116),
        ("window_placeholder", "6 Exit/window", 0.140),
    ]
    for name, label, z_txt in label_plan:
        if name not in by_name:
            continue
        t = tip_of(by_name, name, (0, 0, z_txt))
        # RIGHT align so label text grows away from the stack
        add_leader(
            label,
            (min(t.x, 0.004), 0.003, t.z),
            (-0.022, -0.040, z_txt),
            size=0.0026,
            align="RIGHT",
        )

    z_cam = cursor * 0.48
    add_camera((0.0, -0.60, z_cam), (0.0, 0.0, z_cam), lens=35, ortho_scale=max(0.30, cursor * 1.05 + 0.06))
    configure_render(OUT / "02_exploded.png")

def render_side_section_beam():
    objs, by_name, _ = load_assembly(include_electronics=False)
    half_section_bisect(objs, keep_positive_y=True)
    if "chassis" in by_name:
        ghost_chassis(by_name["chassis"], alpha=0.20)
    if "combiner_bay" in by_name:
        by_name["combiner_bay"].hide_render = True
        by_name["combiner_bay"].hide_viewport = True

    z0, z1 = prism_z_range_m(by_name)
    add_optical_beams(z0, z1, window_z_m(by_name), include_cut_laser=True)

    add_legend(origin=(0.036, -0.015, 0.038))
    add_scale_bar(z=-0.012, y=0.0, x0=-0.025, length_mm=50.0)

    dove = tip_of(by_name, "dove_prism", (0, 0.002, 0.07))
    las635 = tip_of(by_name, "laser_CPS635", (0.008, 0.0, 0.024))
    las520 = tip_of(by_name, "laser_CPS520", (-0.004, 0.006, 0.024))
    car = tip_of(by_name, "dove_carrier", (0.005, 0.003, 0.065))
    win = tip_of(by_name, "window_placeholder", (0, 0.002, 0.106))
    dich = tip_of(by_name, "dichroic_DMLP550", (0, 0.002, 0.051))
    fold = tip_of(by_name, "fold_CPS635", (0.007, 0.0, 0.047))

    add_leader("CPS635", (las635.x, 0.003, las635.z), (-0.030, -0.012, 0.020), size=0.0024)
    add_leader("CPS520", (las520.x, max(las520.y, 0.003), las520.z), (-0.030, -0.012, 0.032), size=0.0024)
    add_leader("CPS450 in cut half", (0.004, 0.002, 0.026), (-0.030, -0.012, 0.010), size=0.0022)
    add_leader("635 dogleg", (0.004, 0.003, 0.047), (0.028, -0.012, 0.044), size=0.0024)
    add_leader("Dichroic stack", (dich.x, 0.003, dich.z), (0.028, -0.012, 0.054), size=0.0024)
    add_leader("Hollow carrier", (car.x, max(car.y, 0.002), car.z), (-0.030, -0.012, 0.062), size=0.0024)
    add_leader("Beam through Dove", (0.0, 0.003, dove.z), (-0.030, -0.012, dove.z), size=0.0024)
    add_leader("Exit window", (win.x, 0.003, win.z), (-0.030, -0.012, 0.100), size=0.0024)

    add_text("Side section + beam through Dove [modeled]", (-0.030, -0.020, 0.122), size=0.0028)
    add_camera((0.0, -0.25, 0.050), (0.0, 0.0, 0.050), lens=50, ortho_scale=0.145)
    configure_render(OUT / "03_side_section_beam.png")


def render_scale_compare():
    objs, by_name, _ = load_assembly(include_electronics=False)
    half_section_bisect(objs, keep_positive_y=True)
    if "chassis" in by_name:
        ghost_chassis(by_name["chassis"], alpha=0.28)

    # Same ground line z=0; side by side
    study_x = -0.110
    current_x = 0.110
    for obj in objs:
        obj.location.x += study_x

    if GHOST.exists():
        ghost = import_stl(GHOST, "current_tube_ghost", [0.55, 0.57, 0.60])
        apply_mm_to_m(ghost)
        mat = ghost.data.materials[0]
        mat.blend_method = "BLEND"
        mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.26
        # Ghost STL already starts at z=0; keep ground line shared
        ghost.location = (current_x, 0.0, 0.0)

    # Shared ground line graphic under both tubes
    _solid_bar("ground_line", -0.20, 0.20, 0.0, -0.001, height=0.0006, depth=0.0010, rgb=(0.8, 0.8, 0.75), emit=1.5)

    add_legend(origin=(-0.175, -0.040, 0.100))
    add_scale_bar(z=-0.018, y=0.0, x0=-0.155, length_mm=50.0)
    add_text("Scale: study OD38.1x110 vs current OD120x280 [C]", (-0.155, -0.050, 0.300), size=0.0030)
    add_text("study", (study_x - 0.015, -0.030, -0.022), size=0.0030)
    add_text("current", (current_x - 0.020, -0.030, -0.022), size=0.0030)

    # Orthographic: same scale, margin above 280 mm current tube, shared z=0 ground
    add_camera((0.0, -0.85, 0.140), (0.0, 0.0, 0.140), lens=35, ortho_scale=0.36)
    configure_render(OUT / "04_scale_compare.png")


def main():
    only = None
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
        for fn in jobs.values():
            fn()
    print("Renders written to", OUT)


if __name__ == "__main__":
    main()
