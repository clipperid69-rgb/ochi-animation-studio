"""Scene uji pipeline render EEVEE.

Karakter balok membulat sederhana yang memantul di atas tanah,
dengan matahari senja dan kamera statis. Dipakai untuk mengukur
kecepatan render GitHub Actions, bukan scene produksi.

Env yang dibaca:
  FRAME_START, FRAME_END  rentang frame yang dirender job ini
  OUTPUT_DIR              folder output PNG
"""
import math
import os

import bpy

# --- reset scene ---
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.fps = 30
scene.eevee.taa_render_samples = 4
scene.view_settings.view_transform = "Standard"
scene.frame_start = int(os.environ.get("FRAME_START", "1"))
scene.frame_end = int(os.environ.get("FRAME_END", "30"))
output_dir = os.environ.get("OUTPUT_DIR", "frames")
os.makedirs(output_dir, exist_ok=True)
scene.render.filepath = os.path.join(output_dir, "frame_")
scene.render.image_settings.file_format = "PNG"

# --- dunia: langit senja ---
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.98, 0.55, 0.30, 1.0)
bg.inputs[1].default_value = 0.6


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    return mat


# --- tanah ---
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
ground = bpy.context.object
ground.data.materials.append(material("Tanah", (0.35, 0.55, 0.45)))

# --- karakter balok membulat ---
bpy.ops.mesh.primitive_cube_add(size=1.4, location=(0, 0, 0.9))
hero = bpy.context.object
hero.name = "Hero"
bevel = hero.modifiers.new("Bevel", "BEVEL")
bevel.width = 0.18
bevel.segments = 4
subdiv = hero.modifiers.new("Subdiv", "SUBSURF")
subdiv.levels = 2
subdiv.render_levels = 2
hero.data.materials.append(material("HeroMat", (0.10, 0.55, 0.60)))

# mata sederhana: dua bola kecil di muka
for x in (-0.28, 0.28):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(x, -0.68, 1.15))
    eye = bpy.context.object
    eye.parent = hero
    eye.matrix_parent_inverse = hero.matrix_world.inverted()
    eye.data.materials.append(material("Mata", (0.05, 0.05, 0.08)))

# --- animasi pantul dengan squash & stretch sederhana ---
for frame in range(1, 31):
    t = (frame - 1) / 29.0
    bounce = abs(math.sin(t * math.pi * 3))
    hero.location.z = 0.9 + bounce * 0.9
    squash = 1.0 - 0.18 * (1.0 - bounce)
    hero.scale = (1.0 / math.sqrt(squash), 1.0 / math.sqrt(squash), squash)
    hero.rotation_euler.z = math.sin(t * math.pi * 2) * 0.15
    hero.keyframe_insert("location", frame=frame)
    hero.keyframe_insert("scale", frame=frame)
    hero.keyframe_insert("rotation_euler", frame=frame)

# --- matahari senja ---
bpy.ops.object.light_add(type="SUN", location=(5, -4, 8))
sun = bpy.context.object
sun.data.energy = 3.5
sun.data.color = (1.0, 0.72, 0.45)
sun.rotation_euler = (math.radians(55), math.radians(10), math.radians(35))

# --- kamera ---
bpy.ops.object.camera_add(location=(0, -8.5, 2.6))
camera = bpy.context.object
camera.rotation_euler = (math.radians(82), 0, 0)
scene.camera = camera

print(f"Scene uji siap: frame {scene.frame_start}-{scene.frame_end} -> {output_dir}")
