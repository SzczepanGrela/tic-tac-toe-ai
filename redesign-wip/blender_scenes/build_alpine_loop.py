"""
Build and render TRUE 3D seamless Alpine winter landscape video loop
for Scene #4 v4 (`alpine-train`) on AMD Radeon RX 9070 (HIP + HIP-RT).

Features:
  - Exact same camera as `build_alpine_train.py` v4:
      CAM_LOC=(-0.26, -0.78, 1.18), CAM_TARGET=(0.04, 0.18, 1.13), 20mm
  - Border-cropped directly to the transparent window rect (u in [0.39, 1.0], v in [0, 1])
    -> exact 976x938 output at 24 fps, 120 frames = 5.0 s seamless loop at 86.4 km/h.
  - Strictly periodic PERIOD_Y = 120.0 m tile repeated 4x (-120, 0, +120, +240 m):
      * Continuous snowy valley & forested hillside terrain (C-inf periodic harmonics)
      * Dramatic distant faceted 3D Alpine mountain range with aerial Mist haze
      * 3D overhead H-beam catenary masts, cantilevers, insulators & sagging wires
      * 3D wooden snow-fence following terrain
      * ~150 instanced 3D multi-tier snow-capped spruce trees per tile (shared meshes!)
      * 2 grounded 3D Swiss wooden chalets per tile (balconies, chimneys, warm glowing windows)
      * 1 3D arched stone Landwasser viaduct per tile (5 tapered piers + night lanterns)
  - Cycles 3D motion blur (shutter=0.42) + painterly ANISOTROPIC Kuwahara gouache pass.
  - Both crisp winter daylight (`light`) and starry moonlit alpine night (`dark`).
"""

import argparse
import math
import os
import random
import subprocess
import sys
import bpy
import bmesh
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "ttt-redesign-preview", "assets", "scenes", "alpine")
)
os.makedirs(OUT_DIR, exist_ok=True)

# Exact match to build_alpine_train.py v4 camera!
CAM_LOC = Vector((-0.26, -0.78, 1.18))
CAM_TARGET = Vector((0.04, 0.18, 1.13))
CAM_LENS_MM = 20.0
CAM_SENSOR_MM = 36.0

FULL_W = 1440
FULL_H = 844
BORDER_X0 = 1.0 - 878.0 / 1440.0
BORDER_X1 = 1.00

PERIOD_Y = 120.0
TILE_OFFSETS = (-120.0, 0.0, 120.0, 240.0)
FPS = 24
NUM_FRAMES = 96  # 4.0 s seamless loop -> 30 m/s = 108 km/h!


# ---------------------------------------------------------------------------
# Helpers & Materials
# ---------------------------------------------------------------------------

def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    def ch(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (ch(rgb[0]), ch(rgb[1]), ch(rgb[2]), 1.0)


def make_mat(name, color_hex, rough=0.78, spec=0.14, metallic=0.0, emit_hex=None, emit_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(color_hex)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    if emit_hex and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = srgb_to_linear(emit_hex)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat


def make_noise_mat(name, c0, c1, scale=2.5, rough=0.80, spec=0.12):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = srgb_to_linear(c0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = srgb_to_linear(c1)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def terrain_z(x, y):
    """Strictly periodic C-inf terrain along Y (period = 120 m)."""
    a = 2.0 * math.pi * (y / PERIOD_Y)
    # Trackbed gravel shoulder near x = 1.4..5.8
    if x <= 5.8:
        t = max(0.0, (x - 1.4) / 4.4)
        return -1.32 - 0.14 * t + 0.03 * math.sin(2.0 * a)
    # Smooth snowy meadow valley across x = 5.8..52
    if x <= 52.0:
        u = (x - 5.8) / 46.2
        base = -1.46 - 2.3 * math.sin(u * math.pi * 0.85) + 4.8 * (u ** 2.2)
        wave = (
            1.4 * math.sin(a + 0.4 * u * 6.0)
            + 0.75 * math.cos(2.0 * a + 1.1)
            + 0.35 * math.sin(3.0 * a - 0.6)
        ) * (0.25 + 0.75 * u)
        return base + wave
    # Undulating forested hillside rising toward distant mountains x = 52..175
    u = (x - 52.0) / 123.0
    base = 3.3 + 31.0 * (u ** 1.35)
    hill = (
        6.5 * math.sin(a + 1.8 * u)
        + 4.2 * math.cos(2.0 * a + 0.6 - 2.5 * u)
        + 2.4 * math.sin(3.0 * a + 1.4)
    ) * (0.45 + 0.55 * u)
    return base + hill


def peak_z(x, y):
    """Strictly periodic dramatic Alpine ridge mesh x in [168, 305]."""
    a = 2.0 * math.pi * (y / PERIOD_Y)
    u = max(0.0, min(1.0, (x - 168.0) / 137.0))
    env = math.sin(u * math.pi * 0.82) ** 0.72
    r1 = abs(math.sin(1.0 * a + 0.35 + 2.2 * u))
    r2 = abs(math.sin(2.0 * a - 0.80 + 3.8 * u))
    r3 = abs(math.cos(3.0 * a + 1.15 - 1.9 * u))
    ridged = (1.0 - r1) * 0.56 + (1.0 - r2) * 0.28 + (1.0 - r3) * 0.16
    base = terrain_z(168.0, y) * (1.0 - u) + 12.0 * u
    return base + env * (26.0 + 96.0 * (ridged ** 1.15))


def link_to(obj, col, parent=None):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent


# ---------------------------------------------------------------------------
# Reset Scene, GPU (AMD RX 9070 HIP + HIP-RT), Camera & Sky
# ---------------------------------------------------------------------------

def reset_and_configure(samples=24, dark_mode=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.render.engine = "CYCLES"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "HIP"
    if hasattr(prefs, "use_hiprt"):
        prefs.use_hiprt = True
    prefs.get_devices()
    hip_used = False
    for dev in prefs.devices:
        if dev.type == "HIP":
            dev.use = True
            hip_used = True
        else:
            dev.use = False
    if hip_used:
        scene.cycles.device = "GPU"
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = True
        print("Loop GPU enabled via HIP:", [d.name for d in prefs.devices if d.use])
    else:
        prefs.compute_device_type = "NONE"
        scene.cycles.device = "CPU"
        print("Loop falling back to CPU.")

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 2

    scene.render.resolution_x = FULL_W
    scene.render.resolution_y = FULL_H
    scene.render.resolution_percentage = 100
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x = BORDER_X0
    scene.render.border_max_x = BORDER_X1
    scene.render.border_min_y = 0.0
    scene.render.border_max_y = 1.0
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = NUM_FRAMES

    # True Cycles 3D motion blur!
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.35 if dark_mode else -0.10

    # Mist pass for soft Alpine winter aerial perspective
    scene.view_layers[0].use_pass_mist = True
    world = bpy.data.worlds.new("AlpineLoopWorld")
    world.use_nodes = True
    scene.world = world
    world.mist_settings.use_mist = True
    world.mist_settings.start = 52.0
    world.mist_settings.depth = 235.0
    world.mist_settings.falloff = "QUADRATIC"

    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if not dark_mode:
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = srgb_to_linear("#c4dcf2")
        e_mid = ramp.color_ramp.elements.new(0.14)
        e_mid.color = srgb_to_linear("#6da9e4")
        ramp.color_ramp.elements[-1].position = 0.36
        ramp.color_ramp.elements[-1].color = srgb_to_linear("#2a66ba")
        bg.inputs["Strength"].default_value = 1.65
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    else:
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = srgb_to_linear("#182c50")
        e_mid = ramp.color_ramp.elements.new(0.16)
        e_mid.color = srgb_to_linear("#0a1732")
        ramp.color_ramp.elements[-1].position = 0.38
        ramp.color_ramp.elements[-1].color = srgb_to_linear("#040916")
        bg.inputs["Strength"].default_value = 1.05
        # Procedural crisp starry sky above horizon!
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 165.0
        star_ramp = nt.nodes.new("ShaderNodeValToRGB")
        star_ramp.color_ramp.elements[0].position = 0.0
        star_ramp.color_ramp.elements[0].color = (3.4, 3.6, 4.2, 1.0)
        star_ramp.color_ramp.elements[1].position = 0.072
        star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        # Mask stars softly above horizon z > 0.04
        zmask = nt.nodes.new("ShaderNodeMapRange")
        zmask.inputs["From Min"].default_value = 0.04
        zmask.inputs["From Max"].default_value = 0.14
        star_mul = nt.nodes.new("ShaderNodeMath")
        star_mul.operation = "MULTIPLY"
        mix_sky = nt.nodes.new("ShaderNodeMixRGB")
        mix_sky.blend_type = "ADD"
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], star_ramp.inputs["Fac"])
        nt.links.new(sep.outputs["Z"], zmask.inputs["Value"])
        nt.links.new(star_ramp.outputs["Color"], mix_sky.inputs[2])
        nt.links.new(zmask.outputs["Result"], mix_sky.inputs["Fac"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix_sky.inputs[1])
        nt.links.new(mix_sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Camera (exact match to compartment scene!)
    cam_data = bpy.data.cameras.new("LoopCam")
    cam_data.lens = CAM_LENS_MM
    cam_data.sensor_width = CAM_SENSOR_MM
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.1
    cam_data.clip_end = 600.0
    cam_obj = bpy.data.objects.new("LoopCam", cam_data)
    cam_obj.location = CAM_LOC.copy()
    cam_obj.rotation_euler = (CAM_TARGET - CAM_LOC).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Directional Sun / Moonlight
    sun_d = bpy.data.lights.new("AlpineSun", type="SUN")
    if not dark_mode:
        sun_d.energy = 4.4
        sun_d.color = srgb_to_linear("#fff4e4")[:3]
        sun_d.angle = math.radians(1.6)
        sun_o = bpy.data.objects.new("AlpineSun", sun_d)
        sun_o.rotation_euler = Euler((math.radians(56.0), math.radians(-18.0), math.radians(-48.0)), "XYZ")
    else:
        sun_d.energy = 0.85
        sun_d.color = srgb_to_linear("#90b5eb")[:3]
        sun_d.angle = math.radians(2.8)
        sun_o = bpy.data.objects.new("AlpineSun", sun_d)
        sun_o.rotation_euler = Euler((math.radians(52.0), math.radians(22.0), math.radians(-62.0)), "XYZ")
    scene.collection.objects.link(sun_o)

    # Painterly gouache + aerial Mist haze compositor (matches interior compartment style!)
    scene.use_nodes = True
    cnt = scene.node_tree
    cnt.nodes.clear()
    rl = cnt.nodes.new("CompositorNodeRLayers")
    mist_mix = cnt.nodes.new("CompositorNodeMixRGB")
    mist_mix.blend_type = "MIX"
    mist_mix.inputs[2].default_value = srgb_to_linear("#162848" if dark_mode else "#cfe0ef")
    mist_mul = cnt.nodes.new("CompositorNodeMath")
    mist_mul.operation = "MULTIPLY"
    mist_mul.inputs[1].default_value = 0.56 if not dark_mode else 0.44
    kuw = cnt.nodes.new("CompositorNodeKuwahara")
    kuw.variation = "ANISOTROPIC"
    kuw.inputs["Size"].default_value = 2.8
    kuw.inputs["Uniformity"].default_value = 4
    kuw.inputs["Sharpness"].default_value = 0.55
    kuw.inputs["Eccentricity"].default_value = 1.45
    g_mix = cnt.nodes.new("CompositorNodeMixRGB")
    g_mix.blend_type = "MIX"
    g_mix.inputs["Fac"].default_value = 0.40
    comp = cnt.nodes.new("CompositorNodeComposite")

    cnt.links.new(rl.outputs["Mist"], mist_mul.inputs[0])
    cnt.links.new(mist_mul.outputs["Value"], mist_mix.inputs["Fac"])
    cnt.links.new(rl.outputs["Image"], mist_mix.inputs[1])
    cnt.links.new(mist_mix.outputs["Image"], kuw.inputs["Image"])
    cnt.links.new(mist_mix.outputs["Image"], g_mix.inputs[1])
    cnt.links.new(kuw.outputs["Image"], g_mix.inputs[2])
    cnt.links.new(g_mix.outputs["Image"], comp.inputs["Image"])

    return scene


# ---------------------------------------------------------------------------
# Reusable 3D Asset Mesh Builders (Shared Datablocks for Fast GPU BVH!)
# ---------------------------------------------------------------------------

def build_terrain_mesh(name, x_vals, ny, z_func):
    bm = bmesh.new()
    nx = len(x_vals)
    grid = []
    for j in range(ny + 1):
        y = (j / ny) * PERIOD_Y
        row = [bm.verts.new((x, y, z_func(x, y))) for x in x_vals]
        grid.append(row)
    for j in range(ny):
        for i in range(nx - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = (x_vals[0] < 100.0)
    return mesh


def build_spruce_mesh(variant_idx, mats):
    """Multi-tier low-poly snow-capped alpine spruce tree (origin at trunk base z=0)."""
    bm = bmesh.new()
    rng = random.Random(300 + variant_idx)
    h = 1.0
    # Trunk
    res_t = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.075, radius2=0.045, depth=0.22)
    bmesh.ops.translate(bm, verts=res_t["verts"], vec=(0, 0, 0.11))
    for f in bm.faces:
        f.material_index = 2

    tiers = 4
    for i in range(tiers):
        t = i / tiers
        z0 = 0.15 + t * 0.54 + rng.uniform(-0.02, 0.02)
        th = 0.36 * (1.0 - t * 0.42) * rng.uniform(0.92, 1.10)
        r = (0.31 - t * 0.18) * rng.uniform(0.90, 1.12)
        f_before = len(bm.faces)
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=9, radius1=r, radius2=0.015, depth=th)
        bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, z0 + th * 0.5))
        bmesh.ops.rotate(bm, verts=res["verts"], matrix=Euler((0, 0, rng.uniform(0, 6.28))).to_matrix())
        bm.faces.ensure_lookup_table()
        for f in list(bm.faces)[f_before:]:
            f.material_index = 0
        # Snow cap tuft sitting cleanly on top half of tier
        fs_before = len(bm.faces)
        res_s = bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=True, segments=9, radius1=r * 0.70, radius2=0.012, depth=th * 0.60)
        bmesh.ops.translate(bm, verts=res_s["verts"], vec=(0, 0, z0 + th * 0.72))
        bmesh.ops.rotate(bm, verts=res_s["verts"], matrix=Euler((0, 0, rng.uniform(0, 6.28))).to_matrix())
        bm.faces.ensure_lookup_table()
        for f in list(bm.faces)[fs_before:]:
            f.material_index = 1

    bm.normal_update()
    mesh = bpy.data.meshes.new(f"SpruceMesh_{variant_idx}")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def add_box_to_bm(bm, size_xyz, center, mat_idx=0, rot_euler=(0, 0, 0)):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    for v in verts:
        v.co.x *= size_xyz[0]
        v.co.y *= size_xyz[1]
        v.co.z *= size_xyz[2]
    bmesh.ops.rotate(bm, verts=verts, matrix=Euler(rot_euler).to_matrix())
    bmesh.ops.translate(bm, verts=verts, vec=center)
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def build_chalet_mesh(mats):
    """3D Swiss wooden chalet with deep stone foundation, pitched snow roof, chimney & warm windows."""
    bm = bmesh.new()
    # [0]=wood_wall, [1]=wood_dark, [2]=snow_roof, [3]=stone_base, [4]=window_glow
    add_box_to_bm(bm, (6.2, 7.6, 3.6), (0, 0, -1.2), mat_idx=3)  # deep foundation sunk into slope
    add_box_to_bm(bm, (5.8, 7.2, 3.8), (0, 0, 2.3), mat_idx=0)   # log cabin body
    # Balcony ledge
    add_box_to_bm(bm, (6.5, 1.0, 0.22), (0, -3.7, 2.6), mat_idx=1)
    add_box_to_bm(bm, (6.5, 0.16, 0.95), (0, -4.15, 3.1), mat_idx=1)
    add_box_to_bm(bm, (0.95, 6.6, 0.22), (-3.25, 0, 2.6), mat_idx=1)
    add_box_to_bm(bm, (0.16, 6.6, 0.95), (-3.65, 0, 3.1), mat_idx=1)
    # Pitched overhanging snow roof (two thick tilted slabs!)
    add_box_to_bm(bm, (4.6, 8.8, 0.42), (-1.85, 0, 5.25), mat_idx=1, rot_euler=(0, math.radians(-28), 0))
    add_box_to_bm(bm, (4.7, 8.9, 0.28), (-1.82, 0, 5.56), mat_idx=2, rot_euler=(0, math.radians(-28), 0))
    add_box_to_bm(bm, (4.6, 8.8, 0.42), (1.85, 0, 5.25), mat_idx=1, rot_euler=(0, math.radians(28), 0))
    add_box_to_bm(bm, (4.7, 8.9, 0.28), (1.82, 0, 5.56), mat_idx=2, rot_euler=(0, math.radians(28), 0))
    # Chimney
    add_box_to_bm(bm, (0.85, 0.85, 2.4), (1.4, 1.6, 6.2), mat_idx=3)
    # Glowing amber windows on camera-facing (-X) and approach (-Y) walls!
    for wy in (-1.9, 0.0, 1.9):
        add_box_to_bm(bm, (0.16, 1.05, 1.05), (-2.94, wy, 1.6), mat_idx=4)
        add_box_to_bm(bm, (0.16, 1.05, 1.05), (-2.94, wy, 3.35), mat_idx=4)
    for wx in (-1.5, 1.5):
        add_box_to_bm(bm, (1.05, 0.16, 1.05), (wx, -3.64, 1.6), mat_idx=4)
        add_box_to_bm(bm, (1.05, 0.16, 1.05), (wx, -3.64, 3.35), mat_idx=4)
    add_box_to_bm(bm, (1.0, 0.16, 0.9), (0, -3.64, 4.7), mat_idx=4)

    bm.normal_update()
    mesh = bpy.data.meshes.new("ChaletMesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def build_viaduct_mesh(mats):
    """3D arched stone Landwasser viaduct spanning 36 m along Y."""
    bm = bmesh.new()
    # [0]=stone_lit, [1]=stone_dark, [2]=snow_top, [3]=lantern_glow
    num_arches = 4
    span_y = 36.0
    pitch = span_y / num_arches
    deck_z = 9.5
    # Parapet deck & snow cap
    add_box_to_bm(bm, (5.2, span_y + 4.0, 1.6), (0, span_y * 0.5, deck_z), mat_idx=0)
    add_box_to_bm(bm, (5.5, span_y + 4.2, 0.45), (0, span_y * 0.5, deck_z + 1.0), mat_idx=2)
    add_box_to_bm(bm, (0.45, span_y + 4.0, 0.75), (-2.4, span_y * 0.5, deck_z + 1.15), mat_idx=1)
    # 5 tall tapered stone piers extending deeply into valley floor
    for i in range(num_arches + 1):
        py = i * pitch
        add_box_to_bm(bm, (4.8, 2.2, 18.0), (0, py, deck_z - 9.4), mat_idx=0)
        if i in (1, 2, 3):
            add_box_to_bm(bm, (0.42, 0.42, 0.48), (-2.45, py, deck_z + 1.9), mat_idx=3)
    # Solid arch spandrel segments bridging piers cleanly
    for i in range(num_arches):
        cy = (i + 0.5) * pitch
        for side in (-1.0, 1.0):
            add_box_to_bm(bm, (4.6, 2.1, 2.8), (0, cy + side * 2.55, deck_z - 2.2), mat_idx=1, rot_euler=(side * math.radians(24), 0, 0))
            add_box_to_bm(bm, (4.6, 2.1, 1.6), (0, cy + side * 1.15, deck_z - 1.2), mat_idx=1, rot_euler=(side * math.radians(8), 0, 0))
    bm.normal_update()
    mesh = bpy.data.meshes.new("ViaductMesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def build_catenary_mast_mesh(mats):
    """3D trackside electric catenary mast with H-beam profile, cantilever & insulators."""
    bm = bmesh.new()
    # [0]=steel_mast, [1]=wire_dark, [2]=insulator_white, [3]=plaque_cream
    add_box_to_bm(bm, (0.20, 0.20, 7.6), (0, 0, 2.1), mat_idx=0)
    add_box_to_bm(bm, (0.28, 0.06, 7.6), (0, 0, 2.1), mat_idx=0)
    # Cantilever arms pointing toward rail line (-X)
    add_box_to_bm(bm, (2.2, 0.06, 0.07), (-1.1, 0, 4.35), mat_idx=0, rot_euler=(0, math.radians(-10), 0))
    add_box_to_bm(bm, (2.1, 0.05, 0.06), (-1.05, 0, 3.25), mat_idx=0, rot_euler=(0, math.radians(6), 0))
    # White ribbed insulators
    for ix in (-0.38, -0.58, -0.78):
        add_box_to_bm(bm, (0.09, 0.14, 0.16), (ix, 0, 4.22), mat_idx=2)
    # Small mileage number plaque facing camera
    add_box_to_bm(bm, (0.05, 0.28, 0.44), (-0.13, 0, 1.45), mat_idx=3)
    bm.normal_update()
    mesh = bpy.data.meshes.new("CatenaryMastMesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def build_catenary_wires_mesh(wire_mat):
    """Continuous sagging parabolic messenger + contact wires across one 120 m tile (4 x 30 m spans)."""
    bm = bmesh.new()
    mast_x = 4.0
    wx = mast_x - 1.95
    span = 30.0
    segs = 60
    r = 0.022
    # Two continuous square-section wires (super fast raytrace!)
    for is_mess in (False, True):
        prev_ring = None
        for s in range(segs + 1):
            y = (s / segs) * PERIOD_Y
            local = ((y - 15.0) % span) / span
            if is_mess:
                z = 4.55 - 4.0 * local * (1.0 - local) * 0.55
            else:
                z = 3.36
            ring = [
                bm.verts.new((wx - r, y, z - r)),
                bm.verts.new((wx + r, y, z - r)),
                bm.verts.new((wx + r, y, z + r)),
                bm.verts.new((wx - r, y, z + r)),
            ]
            if prev_ring is not None:
                for k in range(4):
                    kn = (k + 1) % 4
                    bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
            prev_ring = ring
    bm.normal_update()
    mesh = bpy.data.meshes.new("CatenaryWiresMesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(wire_mat)
    return mesh


def build_tile_contents(col, parent, dark_mode=False):
    # Materials tuned for crisp gouache contrast in both daylight & starry night
    snow_mat = make_noise_mat("AlpineSnow", "#dce6f0" if not dark_mode else "#2d3f59", "#f4f7fb" if not dark_mode else "#4a6282", scale=0.06, rough=0.84, spec=0.14)
    ballast_mat = make_noise_mat("TrackBallast", "#6b655e" if not dark_mode else "#212630", "#d6e0ea" if not dark_mode else "#465872", scale=1.4, rough=0.92, spec=0.08)
    peak_mat = make_noise_mat("AlpinePeakRock", "#4c627b" if not dark_mode else "#1f2e47", "#dfe9f3" if not dark_mode else "#5b7494", scale=0.04, rough=0.88, spec=0.12)
    pine_dark = make_mat("SpruceDark", "#122d24" if not dark_mode else "#0a171c", rough=0.90)
    pine_snow = make_mat("SpruceSnow", "#eef4fa" if not dark_mode else "#526985", rough=0.84)
    bark_mat = make_mat("SpruceBark", "#3e2b1d" if not dark_mode else "#1b1412", rough=0.92)
    wood_wall = make_mat("ChaletWood", "#8e5e38" if not dark_mode else "#35261e", rough=0.80)
    wood_dark = make_mat("ChaletDark", "#4f321e" if not dark_mode else "#1d1614", rough=0.82)
    stone_mat = make_mat("ViaductStone", "#9a958d" if not dark_mode else "#39414f", rough=0.86)
    stone_dark = make_mat("ViaductShade", "#726e68" if not dark_mode else "#252b36", rough=0.88)
    win_emit = 24.0 if dark_mode else 1.4
    win_mat = make_mat("ChaletWindowGlow", "#ffce70", rough=0.35, emit_hex="#ffc962", emit_str=win_emit)
    mast_mat = make_mat("CatenarySteel", "#3e4650" if not dark_mode else "#232a36", rough=0.46, metallic=0.72)
    wire_mat = make_mat("CatenaryWire", "#20242a" if not dark_mode else "#10141c", rough=0.55)
    ins_mat = make_mat("InsulatorWhite", "#e4e8ee" if not dark_mode else "#6a7b92", rough=0.45)
    plaque_mat = make_mat("MastPlaque", "#f2efe6" if not dark_mode else "#5d697a", rough=0.68)
    fence_mat = make_mat("SnowFenceWood", "#543f2d" if not dark_mode else "#211b19", rough=0.88)

    # Shared mesh datablocks
    x_terr = [1.4, 2.8, 4.4, 5.8, 8.5, 13.0, 19.0, 27.0, 36.0, 46.0, 56.0, 72.0, 92.0, 118.0, 146.0, 175.0]
    terr_mesh = build_terrain_mesh("TerrainTileMesh", x_terr, 36, terrain_z)
    terr_mesh.materials.append(snow_mat)

    x_peak = [168.0, 186.0, 206.0, 228.0, 252.0, 278.0, 305.0]
    peak_mesh = build_terrain_mesh("PeakTileMesh", x_peak, 32, peak_z)
    peak_mesh.materials.append(peak_mat)

    spruce_meshes = [build_spruce_mesh(i, [pine_dark, pine_snow, bark_mat]) for i in range(3)]
    chalet_mesh = build_chalet_mesh([wood_wall, wood_dark, pine_snow, stone_mat, win_mat])
    viaduct_mesh = build_viaduct_mesh([stone_mat, stone_dark, pine_snow, win_mat])
    mast_mesh = build_catenary_mast_mesh([mast_mat, wire_mat, ins_mat, plaque_mat])
    wires_mesh = build_catenary_wires_mesh(wire_mat)

    # Precompute deterministic forest layout inside one 120 m tile (avoids chalet & viaduct footprints)
    rng = random.Random(4242)
    trees = []
    for _ in range(155):
        band = rng.random()
        if band < 0.25:
            tx = rng.uniform(7.2, 18.0)
            sc = rng.uniform(5.2, 8.6)
        elif band < 0.65:
            tx = rng.uniform(18.0, 62.0)
            sc = rng.uniform(6.4, 11.2)
        else:
            tx = rng.uniform(62.0, 138.0)
            sc = rng.uniform(8.8, 14.8)
        ty = rng.uniform(0.0, PERIOD_Y)
        # Keep clear scenic sightlines to both 3D Swiss chalets & arched Landwasser viaduct!
        if tx < 24.0 and ((14.0 < ty < 38.0) or (44.0 < ty < 96.0)):
            continue
        if (abs(tx - 24.0) < 7.5 and abs(ty - 28.0) < 8.5) or (abs(tx - 36.0) < 7.5 and abs(ty - 88.0) < 8.5):
            continue
        if abs(tx - 50.0) < 5.5 and 42.0 < ty < 90.0:
            continue
        trees.append((tx, ty, terrain_z(tx, ty) - 0.35, sc, rng.uniform(0.0, 6.28), rng.randrange(3)))

    # Wooden snow-fence posts & rails combined into one mesh per tile
    bm_f = bmesh.new()
    for fy in range(0, int(PERIOD_Y), 3):
        fz = terrain_z(5.6, float(fy))
        add_box_to_bm(bm_f, (0.14, 0.14, 1.35), (5.6, float(fy), fz + 0.50), mat_idx=0)
    for rz in (0.45, 0.90):
        add_box_to_bm(bm_f, (0.06, PERIOD_Y, 0.10), (5.52, PERIOD_Y * 0.5, terrain_z(5.6, 0.0) + rz), mat_idx=0)
    bm_f.normal_update()
    fence_mesh = bpy.data.meshes.new("SnowFenceMesh")
    bm_f.to_mesh(fence_mesh)
    bm_f.free()
    fence_mesh.materials.append(fence_mat)

    # Snow-dusted track gravel strip mesh (narrowed to x in [1.4, 4.2] so snow meadow meets fence cleanly)
    ballast_mesh = build_terrain_mesh("BallastMesh", [1.4, 2.8, 4.2], 12, lambda x, y: terrain_z(x, y) + 0.03)
    ballast_mesh.materials.append(ballast_mat)

    for ti, y_off in enumerate(TILE_OFFSETS):
        t_obj = bpy.data.objects.new(f"Terrain_{ti}", terr_mesh)
        t_obj.location = (0, y_off, 0)
        link_to(t_obj, col, parent)

        b_obj = bpy.data.objects.new(f"Ballast_{ti}", ballast_mesh)
        b_obj.location = (0, y_off, 0)
        link_to(b_obj, col, parent)

        p_obj = bpy.data.objects.new(f"Peaks_{ti}", peak_mesh)
        p_obj.location = (0, y_off, 0)
        link_to(p_obj, col, parent)

        f_obj = bpy.data.objects.new(f"Fence_{ti}", fence_mesh)
        f_obj.location = (0, y_off, 0)
        link_to(f_obj, col, parent)

        w_obj = bpy.data.objects.new(f"Wires_{ti}", wires_mesh)
        w_obj.location = (0, y_off, 0)
        link_to(w_obj, col, parent)

        for mi, my in enumerate((15.0, 45.0, 75.0, 105.0)):
            m_obj = bpy.data.objects.new(f"Mast_{ti}_{mi}", mast_mesh)
            m_obj.location = (4.0, y_off + my, 0.0)
            link_to(m_obj, col, parent)

        for ci, (cx, cy, yaw) in enumerate(((24.0, 28.0, 0.14), (36.0, 88.0, -0.18))):
            c_obj = bpy.data.objects.new(f"Chalet_{ti}_{ci}", chalet_mesh)
            c_obj.location = (cx, y_off + cy, terrain_z(cx, cy))
            c_obj.rotation_euler = Euler((0, 0, yaw))
            link_to(c_obj, col, parent)

        v_obj = bpy.data.objects.new(f"Viaduct_{ti}", viaduct_mesh)
        v_obj.location = (50.0, y_off + 46.0, 0.0)
        link_to(v_obj, col, parent)

        for k, (tx, ty, tz, sc, rot, var) in enumerate(trees):
            so = bpy.data.objects.new(f"Spruce_{ti}_{k}", spruce_meshes[var])
            so.location = (tx, y_off + ty, tz)
            so.scale = (sc * 0.72, sc * 0.72, sc)
            so.rotation_euler = Euler((0, 0, rot))
            link_to(so, col, parent)

    # Crescent moon orb floating softly far in the dark night sky (not moving with tiles)
    if dark_mode:
        bm_m = bmesh.new()
        bmesh.ops.create_uvsphere(bm_m, u_segments=20, v_segments=12, radius=10.5)
        mm = bpy.data.meshes.new("MoonOrb")
        bm_m.to_mesh(mm)
        bm_m.free()
        mm.materials.append(make_mat("MoonGlow", "#eef4ff", emit_hex="#e6effe", emit_str=6.5))
        moon = bpy.data.objects.new("MoonOrb", mm)
        moon.location = (185.0, 145.0, 118.0)
        col.objects.link(moon)


def setup_loop_animation(scene, mover):
    mover.location = (0.0, 0.0, 0.0)
    mover.keyframe_insert(data_path="location", index=1, frame=1)
    mover.location = (0.0, -PERIOD_Y, 0.0)
    mover.keyframe_insert(data_path="location", index=1, frame=NUM_FRAMES + 1)
    if mover.animation_data and mover.animation_data.action:
        act = mover.animation_data.action
        for fc in getattr(act, "fcurves", []):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def encode_mp4(frames_dir, out_mp4):
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-c:v", "libx264",
        "-crf", "23",
        "-preset", "medium",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        out_mp4,
    ]
    print("Encoding:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    size_kb = os.path.getsize(out_mp4) // 1024
    print(f"Saved video: {out_mp4} ({size_kb} KB)")


def save_poster_from_png(src_png, out_webp):
    subprocess.run(
        ["ffmpeg", "-y", "-i", src_png, "-c:v", "libwebp", "-quality", "86", out_webp],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"Saved poster: {out_webp} ({os.path.getsize(out_webp)//1024} KB)")


def run_mode(mode, samples, f_start, f_end, encode=True):
    dark_mode = (mode == "dark")
    scene = reset_and_configure(samples=samples, dark_mode=dark_mode)
    col = bpy.data.collections.new("AlpineWorld")
    scene.collection.children.link(col)
    mover = bpy.data.objects.new("LoopMover", None)
    col.objects.link(mover)
    build_tile_contents(col, mover, dark_mode=dark_mode)
    setup_loop_animation(scene, mover)

    frames_dir = f"/tmp/alpine_loop_{mode}"
    os.makedirs(frames_dir, exist_ok=True)
    scene.frame_start = f_start
    scene.frame_end = f_end
    scene.render.filepath = os.path.join(frames_dir, "frame_")
    bpy.ops.render.render(animation=True)

    f1_png = os.path.join(frames_dir, f"frame_{f_start:04d}.png")
    if os.path.exists(f1_png):
        save_poster_from_png(f1_png, os.path.join(OUT_DIR, f"alpine-poster-{mode}.webp"))

    if encode and f_start == 1 and f_end == NUM_FRAMES:
        out_mp4 = os.path.join(OUT_DIR, f"alpine-loop-{mode}.mp4")
        encode_mp4(frames_dir, out_mp4)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", default="light,dark")
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--frames", default=f"1,{NUM_FRAMES}")
    parser.add_argument("--no-encode", action="store_true")
    args = parser.parse_args(argv)
    f0, f1 = [int(v) for v in args.frames.split(",")]
    for m in [x.strip().lower() for x in args.modes.split(",") if x.strip()]:
        run_mode(m, args.samples, f0, f1, encode=not args.no_encode)
    print("3D alpine loop build complete.")


if __name__ == "__main__":
    main()
