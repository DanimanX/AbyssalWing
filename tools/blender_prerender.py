#!/usr/bin/env python3
"""
Blender Headless Pre-Renderer for Abyssal Wing (Darius Gaiden 1994/1995 Pre-Rendered 3D Pipeline).
Run with:
    blender -b --python tools/blender_prerender.py
Imports the procedural 3D models from assets/models/*.obj, configures studio 3-point
arcade metallic lighting + orthographic side camera + transparent film, and pre-renders
multi-frame animated sprite sheets ready for zero-3D-cost playback on PortMaster H700!
"""

import math
import os
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "assets", "models")
OUT_DIR = os.path.join(ROOT, "assets", "sprites", "blender_frames")
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene(res_x, res_y, ortho_scale):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # Orthographic camera along +Z looking at origin
    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, 0.0, 8.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera = cam_obj

    # Classic 90s Silicon Graphics 3-point high-contrast metallic arcade lighting
    for name, loc, energy, col in [
        ("KeyLight", (-3.0, 5.0, 6.0), 4.5, (1.0, 0.96, 0.92)),
        ("RimCyan", (4.0, -3.5, 4.0), 2.8, (0.35, 0.85, 1.0)),
        ("FillRed", (-4.0, -4.0, 3.0), 1.8, (1.0, 0.35, 0.30)),
    ]:
        ldata = bpy.data.lights.new(name, type="SUN")
        ldata.energy = energy
        ldata.color = col
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        lobj.location = loc


def import_obj(path):
    bpy.ops.wm.obj_import(filepath=path)
    return bpy.context.selected_objects


def render_silver_hawk_roll():
    reset_scene(128, 80, 3.1)
    objs = import_obj(os.path.join(MODEL_DIR, "silver_hawk.obj"))
    angles = [-28, -14, 0, 14, 28]
    for idx, deg in enumerate(angles):
        for o in objs:
            o.rotation_euler = (math.radians(deg), 0.0, 0.0)
        bpy.context.scene.render.filepath = os.path.join(OUT_DIR, f"silver_hawk_f{idx}.png")
        bpy.ops.render.render(write_still=True)


def render_boss_frames(prefix, ortho_scale):
    for f in range(4):
        reset_scene(256, 160, ortho_scale)
        import_obj(os.path.join(MODEL_DIR, f"{prefix}_f{f}.obj"))
        bpy.context.scene.render.filepath = os.path.join(OUT_DIR, f"{prefix}_f{f}.png")
        bpy.ops.render.render(write_still=True)


def render_orb_spin():
    reset_scene(64, 64, 2.2)
    objs = import_obj(os.path.join(MODEL_DIR, "power_orb_3d.obj"))
    for f in range(8):
        for o in objs:
            o.rotation_euler = (math.radians(22), math.radians(f * 45), 0.0)
        bpy.context.scene.render.filepath = os.path.join(OUT_DIR, f"orb_f{f}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_silver_hawk_roll()
    for bname, sc in [
        ("boss_coelacanth", 4.6),
        ("boss_leviathan", 5.0),
        ("boss_kraken", 4.4),
        ("boss_lobster", 4.8),
        ("boss_anemone", 4.0),
        ("boss_manta", 4.8),
    ]:
        render_boss_frames(bname, sc)
    render_orb_spin()
    print("Blender pre-rendering complete!")
