"""
Blender headless renders for the scaled laser-compact study (pass 2b).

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


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.meshes):
        if block.users == 0:
            bpy.data.meshes.remove(block)
    for block in list(bpy.data.materials):
        if block.users == 0:
            bpy.data.materials.remove(block)
    for block in list(bpy.data.curves):
        if block.users == 0:
            bpy.data.curves.remove(block)


def make_mat(name, rgb, alpha=1.0, metallic=0.1, roughness=0.4):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.3
    if alpha < 0.999:
        mat.blend_method = "BLEND"
        mat.show_transparent_back = False
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def import_stl(path: Path, name: str, color, alpha=1.0, metallic=0.15):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    mat = make_mat(name + "_mat", color, alpha=alpha, metallic=metallic)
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
    world = bpy.data.worlds["World"]
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.78, 0.80, 0.84, 1.0)
    bg.inputs[1].default_value = 0.4


def add_lights():
    def area(name, loc, energy, size):
        data = bpy.data.lights.new(name=name, type="AREA")
        data.energy = energy
        data.size = size
        data.color = (1.0, 0.98, 0.95)
        obj = bpy.data.objects.new(name=name, object_data=data)
        bpy.context.collection.objects.link(obj)
        obj.location = loc
        direction = Vector((0.0, 0.0, 0.05)) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return obj

    area("key", (0.16, -0.20, 0.18), 25.0, 0.35)
    area("fill", (-0.18, 0.12, 0.14), 8.0, 0.40)
    area("rim", (0.04, 0.22, 0.08), 6.0, 0.25)


def add_camera(loc, look_at, lens=50):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.001
    cam_data.clip_end = 10.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = loc
    direction = Vector(look_at) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam


def add_beam(z0=0.004, z1=0.100, radius=0.0012):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2)
    )
    beam = bpy.context.active_object
    beam.name = "beam_path"
    # emissive-ish via principled emission if available, else bright red
    mat = bpy.data.materials.new("beam_mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.0, 0.15, 0.05, 1.0)
    emit.inputs["Strength"].default_value = 4.0
    links.new(emit.outputs[0], out.inputs[0])
    beam.data.materials.append(mat)
    return beam


def add_text(body, loc, size=0.0045):
    bpy.ops.object.text_add(location=loc)
    txt = bpy.context.active_object
    txt.data.body = body
    txt.data.size = size
    txt.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    txt.data.materials.append(make_mat("txt", (0.05, 0.05, 0.07), metallic=0.0, roughness=0.8))
    return txt


def add_legend(origin=(-0.055, -0.045, 0.115)):
    entries = [
        ("Lasers (CPS)", (0.90, 0.18, 0.18)),
        ("Dove prism / carrier", (0.55, 0.82, 0.95)),
        ("Balance / flexures", (0.45, 0.58, 0.82)),
        ("Escapement", (0.88, 0.70, 0.22)),
        ("Bearings / shaft", (0.92, 0.78, 0.18)),
        ("Placeholders", (0.95, 0.55, 0.12)),
        ("Chassis", (0.35, 0.38, 0.42)),
        ("Beam path", (1.0, 0.15, 0.05)),
    ]
    x0, y0, z0 = origin
    add_text("Subsystem legend", (x0 - 0.002, y0, z0 + 0.008), size=0.004)
    for i, (label, rgb) in enumerate(entries):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x0, y0, z0 - i * 0.0075))
        sw = bpy.context.active_object
        sw.scale = (0.005, 0.0035, 0.0028)
        sw.data.materials.append(make_mat(f"leg_{i}", rgb, metallic=0.0, roughness=0.55))
        add_text(label, (x0 + 0.008, y0 - 0.0015, z0 - i * 0.0075 - 0.001), size=0.0036)


def add_callouts():
    # Simple floating labels near subsystems
    labels = [
        ("CPS lasers", (-0.02, -0.03, 0.02)),
        ("Dove + carrier", (0.02, -0.025, 0.055)),
        ("Balance ring", (0.025, -0.02, 0.07)),
        ("Exit window", (0.01, -0.02, 0.095)),
    ]
    for body, loc in labels:
        add_text(body, loc, size=0.0033)


def half_section(objs):
    for obj in list(objs):
        if obj.type != "MESH":
            continue
        if obj.name in {"beam_path"} or obj.name.startswith("legend") or obj.name.startswith("txt"):
            continue
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.bisect(
            plane_co=(0, 0, 0),
            plane_no=(0, 1, 0),
            clear_inner=True,
            clear_outer=False,
        )
        bpy.ops.object.mode_set(mode="OBJECT")
        obj.select_set(False)


def configure_render(path: Path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 128
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.2
    scene.eevee.use_bloom = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.6
    scene.view_settings.gamma = 1.0
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    bpy.ops.render.render(write_still=True)


def load_assembly():
    clear_scene()
    setup_world()
    add_lights()
    manifest = json.loads(MANIFEST.read_text())
    objs = []
    for p in manifest["parts"]:
        stl = ROOT / p["stl"]
        if not stl.exists():
            continue
        # Chassis opaque metal, not ghost
        alpha = 1.0
        metallic = 0.35 if p["name"] in {"chassis", "optical_barrel", "shaft"} else 0.12
        obj = import_stl(stl, p["name"], p["color"], alpha=alpha, metallic=metallic)
        apply_mm_to_m(obj)
        objs.append(obj)
    return objs, manifest


def render_cutaway():
    objs, _ = load_assembly()
    half_section(objs)
    add_beam()
    add_legend()
    add_callouts()
    add_text("Isometric half-section [modeled]", (-0.04, -0.05, 0.125), 0.0048)
    add_camera((0.11, -0.13, 0.09), (0.0, 0.0, 0.05), lens=48)
    configure_render(OUT / "01_half_section_cutaway.png")


def render_exploded():
    objs, _ = load_assembly()
    groups = {
        "laser": (1.6, 0.0),
        "adapter": (1.4, 0.0),
        "heat": (1.0, -0.01),
        "combiner": (1.1, 0.008),
        "optical": (0.3, 0.01),
        "shaft": (0.2, 0.012),
        "bearing": (0.5, 0.015),
        "dove": (0.8, 0.02),
        "balance": (1.0, 0.028),
        "flexure": (1.2, 0.032),
        "escape": (1.5, 0.03),
        "pallet": (1.7, 0.032),
        "indexer": (1.4, 0.02),
        "electronics": (2.0, 0.01),
        "exit": (0.6, 0.04),
        "window": (0.6, 0.045),
        "front": (0.4, 0.048),
        "rear": (0.4, -0.004),
        "chassis": (0.0, 0.0),
    }
    for obj in objs:
        radial, dz = 0.0, 0.0
        for key, val in groups.items():
            if key in obj.name:
                radial, dz = val
                break
        me = obj.data
        if me.vertices:
            verts = [obj.matrix_world @ v.co for v in me.vertices]
            cx = sum(v.x for v in verts) / len(verts)
            cy = sum(v.y for v in verts) / len(verts)
            obj.location.x += cx * radial
            obj.location.y += cy * radial
            obj.location.z += dz
    add_legend(origin=(-0.07, -0.05, 0.14))
    add_text("Exploded view [modeled]", (-0.04, -0.06, 0.15), 0.005)
    add_camera((0.16, -0.16, 0.11), (0.0, 0.0, 0.05), lens=42)
    configure_render(OUT / "02_exploded.png")


def render_side_section_beam():
    objs, _ = load_assembly()
    half_section(objs)
    add_beam(z0=0.004, z1=0.102, radius=0.0013)
    add_legend(origin=(-0.06, -0.01, 0.112))
    add_callouts()
    add_text("Side section + beam path [modeled]", (-0.04, -0.02, 0.122), 0.0045)
    add_camera((0.0, -0.20, 0.052), (0.0, 0.0, 0.052), lens=50)
    configure_render(OUT / "03_side_section_beam.png")


def render_scale_compare():
    objs, _ = load_assembly()
    if GHOST.exists():
        ghost = import_stl(GHOST, "current_tube_ghost", (0.62, 0.64, 0.68), alpha=0.35, metallic=0.05)
        apply_mm_to_m(ghost)
        ghost.location.x = 0.11
    for obj in objs:
        obj.location.x -= 0.04
    add_legend(origin=(-0.09, -0.07, 0.16))
    add_text("Scale: study OD31.75x105 vs current OD120x280 [C]", (-0.06, -0.09, 0.18), 0.0042)
    add_text("study", (-0.05, -0.04, -0.01), 0.004)
    add_text("current", (0.09, -0.04, -0.01), 0.004)
    add_camera((0.08, -0.32, 0.14), (0.04, 0.0, 0.08), lens=35)
    configure_render(OUT / "04_scale_compare.png")


def main():
    render_cutaway()
    render_exploded()
    render_side_section_beam()
    render_scale_compare()
    print("Renders written to", OUT)


if __name__ == "__main__":
    main()
