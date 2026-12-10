"""
Blender renders for the Run 6 compact moving-head yoke.

  blender --background --python explore/laser-compact/scripts/render_mover.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "models" / "generated" / "mover_manifest.json"
GHOST = ROOT / "models" / "generated" / "current_tube_ghost.stl"
OUT = ROOT / "renders"
OUT.mkdir(parents=True, exist_ok=True)
RES = 1800

COLORS = {
    "mover_base": (0.22, 0.24, 0.28),
    "pan_bearing_post": (0.40, 0.42, 0.45),
    "pan_flange": (0.35, 0.38, 0.42),
    "slip_ring": (0.85, 0.65, 0.15),
    "pan_motor_NEMA14": (0.15, 0.45, 0.80),
    "tilt_motor_NEMA11": (0.15, 0.65, 0.35),
    "pan_home_sensor": (0.85, 0.25, 0.15),
    "tilt_home_sensor": (0.85, 0.25, 0.15),
    "pan_home_flag": (0.9, 0.9, 0.2),
    "tilt_home_flag": (0.9, 0.9, 0.2),
    "imu_breakout": (0.2, 0.7, 0.85),
    "pan_pulley_motor": (0.55, 0.55, 0.58),
    "pan_pulley_column": (0.55, 0.55, 0.58),
    "tilt_pulley_motor": (0.55, 0.55, 0.58),
    "tilt_pulley_shaft": (0.55, 0.55, 0.58),
    "yoke_arm_pos": (0.32, 0.34, 0.38),
    "yoke_arm_neg": (0.32, 0.34, 0.38),
    "yoke_bridge": (0.32, 0.34, 0.38),
    "tilt_shaft": (0.75, 0.75, 0.78),
    "head_envelope": (0.28, 0.32, 0.40),
    "head_bore_hint": (0.45, 0.85, 0.95),
}


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def make_mat(name, rgb, metallic=0.35, roughness=0.42, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if alpha < 0.999:
        mat.blend_method = "BLEND"
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def import_stl(path, name, color):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    rgb = COLORS.get(name, tuple(color))
    metal = 0.55 if "motor" in name or "shaft" in name else 0.3
    rough = 0.35
    if "head_bore" in name:
        metal, rough = 0.0, 0.1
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
    bg.inputs["Strength"].default_value = 0.32
    nt.links.new(bg.outputs[0], out.inputs[0])


def add_lights():
    data = bpy.data.lights.new("sun", type="SUN")
    data.energy = 1.6
    data.angle = math.radians(18)
    obj = bpy.data.objects.new("sun", data)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = Euler((math.radians(50), math.radians(15), math.radians(20)), "XYZ")
    for name, loc, e in (("fill", (-0.25, -0.2, 0.25), 7.0), ("rim", (0.2, 0.25, 0.15), 4.0)):
        d = bpy.data.lights.new(name, type="AREA")
        d.energy = e
        d.size = 0.4
        o = bpy.data.objects.new(name, d)
        bpy.context.collection.objects.link(o)
        o.location = loc


def add_camera(loc, look_at, ortho_scale=None, lens=40):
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


def add_text(body, loc, size=0.006):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.active_object
    t.data.body = body
    t.data.size = size
    t.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    t.data.materials.append(make_mat("txt", (0.95, 0.95, 0.92), 0.0, 0.9))


def add_scale_bar(x0=-0.04, y=0.0, z=-0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x0 + 0.025, y, z))
    bar = bpy.context.active_object
    bar.scale = (0.050, 0.0015, 0.0012)
    bpy.context.view_layer.objects.active = bar
    bar.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bar.select_set(False)
    bar.data.materials.append(make_mat("sbar", (0.95, 0.95, 0.9), 0.0, 0.8))
    add_text("50 mm", (x0 + 0.052, y - 0.002, z + 0.004), size=0.004)


def configure_render(path: Path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 128
    scene.eevee.use_gtao = True
    scene.eevee.use_bloom = False
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = -0.3
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def load_mover():
    clear_scene()
    setup_world()
    add_lights()
    man = json.loads(MANIFEST.read_text())
    objs = []
    by = {}
    for p in man["parts"]:
        stl = ROOT / p["stl"]
        if not stl.exists():
            continue
        o = import_stl(stl, p["name"], p["color"])
        apply_mm_to_m(o)
        objs.append(o)
        by[p["name"]] = o
    return objs, by, man


def half_section(objs, axis="Y"):
    for obj in objs:
        if obj.type != "MESH":
            continue
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        if axis == "X":
            bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True, clear_outer=False, use_fill=True)
        else:
            bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True, clear_outer=False, use_fill=True)
        bpy.ops.object.mode_set(mode="OBJECT")


def render_hero():
    objs, by, man = load_mover()
    lay = man["layout_mm"]
    z_tilt = lay["z_tilt"] * 0.001
    add_text("Compact mover [modeled] pan 540 / tilt 270", (-0.07, -0.06, 0.22), size=0.0055)
    add_text("Pan motor under base; tilt motor on arm -Y face", (-0.07, -0.06, 0.205), size=0.0038)
    add_scale_bar(x0=-0.04, z=-0.07)
    # Frame includes under-hung pan motor
    add_camera((0.28, -0.34, 0.08), (0.0, 0.0, 0.06), ortho_scale=0.36)
    configure_render(OUT / "05_mover_hero.png")


def render_drive_cutaway():
    objs, by, man = load_mover()
    lay = man["layout_mm"]
    half_section(objs, axis="Y")
    if "head_envelope" in by:
        by["head_envelope"].data.materials[0].blend_method = "BLEND"
        by["head_envelope"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.35
    add_text("Drive cutaway [modeled]", (-0.075, -0.05, 0.22), size=0.0055)
    add_text("Bridge clearance = sweep R + 3 mm margin", (-0.075, -0.05, 0.205), size=0.0035)
    # Labels placed in open space (not behind solids)
    zt = lay["z_tilt"] * 0.001
    add_text("NEMA14 pan (under base)", (0.030, -0.04, -0.040), size=0.0030)
    add_text("slip ring", (-0.062, -0.04, 0.008), size=0.0030)
    add_text("yoke bridge", (-0.062, -0.04, 0.022), size=0.0030)
    add_text("tilt through predicted CM", (-0.078, -0.04, zt), size=0.0030)
    add_text("NEMA11 tilt (arm -Y)", (0.072, -0.05, zt - 0.030), size=0.0030)
    add_scale_bar(x0=-0.04, z=-0.080)
    add_camera((0.12, -0.50, 0.05), (0.03, 0.0, 0.04), ortho_scale=0.38)
    configure_render(OUT / "06_mover_drive_cutaway.png")


def render_scale_compare():
    objs, by, man = load_mover()
    # Shift mover right of center-left so it is not cropped
    # Keep mover fully in frame: small left shift only
    for o in objs:
        o.location.x += 0.00  # centered
    if GHOST.exists():
        g = import_stl(GHOST, "current_tube_ghost", [0.55, 0.57, 0.60])
        apply_mm_to_m(g)
        g.data.materials[0].blend_method = "BLEND"
        g.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.28
        g.location.x = 0.18
    env = man["envelope_mm"]
    add_text(
        f"Scale: mover {env['w']:.0f}x{env['d']:.0f}x{env['h_above_clamp']:.0f} mm vs current OD120x280 [C]",
        (-0.18, -0.06, 0.28),
        size=0.0038,
    )
    add_text(f"mover {env['volume_L_above_clamp']} L above clamp", (-0.12, -0.05, -0.11), size=0.0035)
    add_text("current 3.17 L", (0.12, -0.05, -0.11), size=0.0035)
    add_scale_bar(x0=-0.08, z=-0.13)
    add_camera((0.06, -0.85, 0.07), (0.06, 0.0, 0.07), ortho_scale=0.64)
    configure_render(OUT / "07_mover_scale_compare.png")


def render_sensors():
    objs, by, man = load_mover()
    lay = man["layout_mm"]
    add_text("Stage-aware sensors [modeled]", (-0.08, -0.05, 0.22), size=0.0055)
    add_text("Pan/tilt EE-SX homes + LSM6DSO under base", (-0.08, -0.05, 0.205), size=0.0035)
    add_text("pan home EE-SX", (0.02, -0.04, 0.035), size=0.0030)
    add_text("tilt home EE-SX", (0.045, -0.04, lay["z_tilt"] * 0.001 + 0.01), size=0.0030)
    add_text("IMU LSM6DSO", (-0.070, -0.04, -0.050), size=0.0030)
    add_scale_bar(x0=-0.04, z=-0.075)
    add_camera((0.30, -0.36, 0.06), (0.0, 0.0, 0.05), ortho_scale=0.36)
    configure_render(OUT / "08_stage_aware_sensors.png")


def main():
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = a.split("=", 1)[1]
    jobs = {
        "05": render_hero,
        "06": render_drive_cutaway,
        "07": render_scale_compare,
        "08": render_sensors,
    }
    if only:
        for k in only.split(","):
            jobs[k]()
    else:
        render_hero()
        render_drive_cutaway()
        render_scale_compare()
        render_sensors()
    print("Mover renders written to", OUT)


if __name__ == "__main__":
    main()
