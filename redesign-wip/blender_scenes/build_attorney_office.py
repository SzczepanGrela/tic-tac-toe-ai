"""
Build and render Scene #1: Biuro Mecenasa (attorney-office) in Blender 4.5 Cycles HIP.

Units: 1 Blender Unit = 1 meter. Desk top sits at Z = 0.0.
Outputs into:
  ../ttt-redesign-preview/assets/scenes/attorney/
    - scene-light.webp (2560x1500)
    - scene-dark.webp  (2560x1500)
    - preview.webp     (440x258)
    - tool-exec-pencil.webp
    - tool-fountain-pen.webp
    - tool-burgundy-pen.webp
    - tool-office-eraser.webp
    - scene-meta.json
"""

import argparse
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "ttt-redesign-preview", "assets", "scenes", "attorney")
)
os.makedirs(OUT_DIR, exist_ok=True)

RENDER_W = 2560
RENDER_H = 1500
PREVIEW_W = 440
PREVIEW_H = 258
HERO_SAMPLES = 128
TOOL_SAMPLES = 96

CAM_LOC = Vector((0.0, -0.255, 0.870))
CAM_TARGET = Vector((0.0, 0.005, 0.012))
CAM_LENS_MM = 40.0
CAM_SENSOR_MM = 36.0

# Logical frontend overlay panes
LEFT_LOGICAL_W = 520
LEFT_LOGICAL_H = 730
RIGHT_LOGICAL_W = 520
RIGHT_LOGICAL_H = 730

# Exact 3D bounds of playable left & right panes
LEFT_PANE_RECT = {
    "x0": -0.214,
    "x1": -0.019,
    "y0": -0.132,
    "y1": 0.142,
    "z": 0.0085,
}
RIGHT_PANE_RECT = {
    "x0": 0.020,
    "x1": 0.215,
    "y0": -0.132,
    "y1": 0.142,
    "z": 0.0138,
}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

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
        print("Cycles GPU enabled via HIP:", [d.name for d in prefs.devices if d.use])
    else:
        prefs.compute_device_type = "NONE"
        scene.cycles.device = "CPU"
        print("Cycles HIP GPU not found; falling back to CPU.")

    scene.cycles.samples = HERO_SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.15

    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 92
    scene.render.image_settings.color_mode = "RGB"

    world = bpy.data.worlds.new("OfficeWorld")
    world.use_nodes = True
    scene.world = world
    return scene


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_smooth(obj, smooth=True):
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = smooth


def add_bevel(obj, width=0.0012, segments=3):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(28)
    mod.harden_normals = False
    return mod


def add_subsurf(obj, levels=2):
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    return mod


def look_at(obj, target):
    direction = Vector(target) - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def srgb_to_linear(hex_or_rgb):
    if isinstance(hex_or_rgb, str):
        h = hex_or_rgb.lstrip("#")
        rgb = tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    else:
        rgb = hex_or_rgb[:3]

    def ch(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (ch(rgb[0]), ch(rgb[1]), ch(rgb[2]), 1.0)


# ---------------------------------------------------------------------------
# Procedural Material Builders
# ---------------------------------------------------------------------------

def new_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def add_tex_coord(nt, x=-800):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (x, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (x + 180, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return tc, mp


def make_mahogany_mat(name="MahoganyDesk", scale_vec=(2.4, 22.0, 2.0), base_a="#36140c", base_b="#210a05", coat=0.32):
    mat, nt, bsdf, _ = new_mat(name)
    _, mp = add_tex_coord(nt, -950)
    mp.inputs["Scale"].default_value = scale_vec

    noise1 = nt.nodes.new("ShaderNodeTexNoise")
    noise1.location = (-560, 120)
    noise1.inputs["Scale"].default_value = 7.0
    noise1.inputs["Detail"].default_value = 10.0
    noise1.inputs["Roughness"].default_value = 0.65
    noise1.inputs["Distortion"].default_value = 0.28
    nt.links.new(mp.outputs["Vector"], noise1.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-360, 180)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 7.5
    wave.inputs["Distortion"].default_value = 2.6
    wave.inputs["Detail"].default_value = 6.0
    wave.inputs["Detail Scale"].default_value = 2.2
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    mix_val = nt.nodes.new("ShaderNodeMath")
    mix_val.operation = "MULTIPLY_ADD"
    mix_val.location = (-160, 160)
    nt.links.new(wave.outputs["Fac"], mix_val.inputs[0])
    mix_val.inputs[1].default_value = 0.42
    nt.links.new(noise1.outputs["Fac"], mix_val.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-10, 220)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = srgb_to_linear(base_b)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = srgb_to_linear(base_a)
    nt.links.new(mix_val.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    rough_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rough_ramp.location = (-10, -20)
    rough_ramp.color_ramp.elements[0].position = 0.2
    rough_ramp.color_ramp.elements[0].color = (0.26, 0.26, 0.26, 1.0)
    rough_ramp.color_ramp.elements[1].position = 0.9
    rough_ramp.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1.0)
    nt.links.new(noise1.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -220)
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.16
    return mat


def make_leather_mat(name, col_a, col_b, scale=180.0, strength=0.14, rough_min=0.38, rough_max=0.56):
    mat, nt, bsdf, _ = new_mat(name)
    _, mp = add_tex_coord(nt, -920)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-560, 140)
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value = scale
    vor.inputs["Smoothness"].default_value = 0.75
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -100)
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-200, 120)
    mix.inputs["A"].default_value = srgb_to_linear(col_a)
    mix.inputs["B"].default_value = srgb_to_linear(col_b)
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.location = (-200, -120)
    rr.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    rr.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)
    nt.links.new(vor.outputs["Distance"], rr.inputs["Fac"])
    nt.links.new(rr.outputs["Color"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -240)
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    return mat


def make_silk_endpaper_mat(name="EmeraldSilkEndpaper", dark_mode=False):
    mat, nt, bsdf, _ = new_mat(name)
    _, mp = add_tex_coord(nt, -920)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-560, 160)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 210.0
    wave.inputs["Distortion"].default_value = 1.4
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -80)
    noise.inputs["Scale"].default_value = 12.0
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeMath")
    comb.operation = "MULTIPLY_ADD"
    comb.location = (-320, 120)
    nt.links.new(wave.outputs["Fac"], comb.inputs[0])
    comb.inputs[1].default_value = 0.45
    nt.links.new(noise.outputs["Fac"], comb.inputs[2])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-100, 140)
    if dark_mode:
        mix.inputs["A"].default_value = srgb_to_linear("#071a12")
        mix.inputs["B"].default_value = srgb_to_linear("#0e281d")
    else:
        mix.inputs["A"].default_value = srgb_to_linear("#0d2c1e")
        mix.inputs["B"].default_value = srgb_to_linear("#16432f")
    nt.links.new(comb.outputs["Value"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Sheen Weight"].default_value = 0.12 if dark_mode else 0.42
    bsdf.inputs["Sheen Roughness"].default_value = 0.48
    bsdf.inputs["Sheen Tint"].default_value = srgb_to_linear("#2d5442" if dark_mode else "#8fc6a6")

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -220)
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_metal_mat(name, hex_col, metallic=1.0, rough=0.22, aniso=0.25):
    mat, _, bsdf, _ = new_mat(name)
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Anisotropic"].default_value = aniso
    return mat


def make_glossy_lacquer_mat(name, hex_col, rough=0.14):
    mat, _, bsdf, _ = new_mat(name)
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(hex_col)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    return mat


def make_ledger_paper_mat(name="CreamLedgerPaper", dark_mode=False):
    """Cotton-rag ledger paper with crisp horizontal ruling lines & double vertical left margin."""
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1250, 0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1040, 120)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Paper fiber micro-texture
    fiber = nt.nodes.new("ShaderNodeTexNoise")
    fiber.location = (-820, -240)
    fiber.inputs["Scale"].default_value = 260.0
    fiber.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], fiber.inputs["Vector"])

    base_mix = nt.nodes.new("ShaderNodeMix")
    base_mix.data_type = "RGBA"
    base_mix.location = (-520, -180)
    if dark_mode:
        base_mix.inputs["A"].default_value = srgb_to_linear("#141820")
        base_mix.inputs["B"].default_value = srgb_to_linear("#1a1f28")
    else:
        base_mix.inputs["A"].default_value = srgb_to_linear("#f1e7d2")
        base_mix.inputs["B"].default_value = srgb_to_linear("#f9f2e2")
    nt.links.new(fiber.outputs["Fac"], base_mix.inputs["Factor"])

    # Horizontal ruling lines (9.2 mm spacing relative to local object coords)
    # Local Y spans [-0.150, +0.150]. Only rule inside [-0.132, +0.130].
    ymod_mul = nt.nodes.new("ShaderNodeMath")
    ymod_mul.operation = "MODULO"
    ymod_mul.location = (-820, 260)
    nt.links.new(sep.outputs["Y"], ymod_mul.inputs[0])
    ymod_mul.inputs[1].default_value = 0.0092

    line_abs = nt.nodes.new("ShaderNodeMath")
    line_abs.operation = "ABSOLUTE"
    line_abs.location = (-640, 260)
    nt.links.new(ymod_mul.outputs["Value"], line_abs.inputs[0])

    line_lt = nt.nodes.new("ShaderNodeMath")
    line_lt.operation = "LESS_THAN"
    line_lt.location = (-460, 260)
    nt.links.new(line_abs.outputs["Value"], line_lt.inputs[0])
    line_lt.inputs[1].default_value = 0.00042

    # Mask top header area (y < 0.132) & bottom margin (y > -0.136)
    y_top_ok = nt.nodes.new("ShaderNodeMath")
    y_top_ok.operation = "LESS_THAN"
    y_top_ok.location = (-640, 120)
    nt.links.new(sep.outputs["Y"], y_top_ok.inputs[0])
    y_top_ok.inputs[1].default_value = 0.132

    y_bot_ok = nt.nodes.new("ShaderNodeMath")
    y_bot_ok.operation = "GREATER_THAN"
    y_bot_ok.location = (-640, 0)
    nt.links.new(sep.outputs["Y"], y_bot_ok.inputs[0])
    y_bot_ok.inputs[1].default_value = -0.136

    x_ok = nt.nodes.new("ShaderNodeMath")
    x_ok.operation = "GREATER_THAN"
    x_ok.location = (-640, -100)
    nt.links.new(sep.outputs["X"], x_ok.inputs[0])
    x_ok.inputs[1].default_value = -0.102

    x_max_ok = nt.nodes.new("ShaderNodeMath")
    x_max_ok.operation = "LESS_THAN"
    x_max_ok.location = (-640, -180)
    nt.links.new(sep.outputs["X"], x_max_ok.inputs[0])
    x_max_ok.inputs[1].default_value = 0.109

    mask1 = nt.nodes.new("ShaderNodeMath")
    mask1.operation = "MULTIPLY"
    mask1.location = (-460, 80)
    nt.links.new(y_top_ok.outputs["Value"], mask1.inputs[0])
    nt.links.new(y_bot_ok.outputs["Value"], mask1.inputs[1])

    mask2 = nt.nodes.new("ShaderNodeMath")
    mask2.operation = "MULTIPLY"
    mask2.location = (-320, 120)
    nt.links.new(mask1.outputs["Value"], mask2.inputs[0])
    nt.links.new(line_lt.outputs["Value"], mask2.inputs[1])

    mask3 = nt.nodes.new("ShaderNodeMath")
    mask3.operation = "MULTIPLY"
    mask3.location = (-200, 140)
    nt.links.new(mask2.outputs["Value"], mask3.inputs[0])
    nt.links.new(x_ok.outputs["Value"], mask3.inputs[1])

    mask4 = nt.nodes.new("ShaderNodeMath")
    mask4.operation = "MULTIPLY"
    mask4.location = (-100, 140)
    nt.links.new(mask3.outputs["Value"], mask4.inputs[0])
    nt.links.new(x_max_ok.outputs["Value"], mask4.inputs[1])

    # Vertical double red margin line on OUTER (right) edge of ledger page (local x ~ +0.086)
    dx_margin = nt.nodes.new("ShaderNodeMath")
    dx_margin.operation = "SUBTRACT"
    dx_margin.location = (-640, 420)
    nt.links.new(sep.outputs["X"], dx_margin.inputs[0])
    dx_margin.inputs[1].default_value = 0.086

    dx_abs = nt.nodes.new("ShaderNodeMath")
    dx_abs.operation = "ABSOLUTE"
    dx_abs.location = (-460, 420)
    nt.links.new(dx_margin.outputs["Value"], dx_abs.inputs[0])

    margin_hit = nt.nodes.new("ShaderNodeMath")
    margin_hit.operation = "LESS_THAN"
    margin_hit.location = (-280, 420)
    nt.links.new(dx_abs.outputs["Value"], margin_hit.inputs[0])
    margin_hit.inputs[1].default_value = 0.00055

    # Mix rule lines onto paper
    mix_rule = nt.nodes.new("ShaderNodeMix")
    mix_rule.data_type = "RGBA"
    mix_rule.location = (-20, 80)
    nt.links.new(mask4.outputs["Value"], mix_rule.inputs["Factor"])
    nt.links.new(base_mix.outputs["Result"], mix_rule.inputs["A"])
    mix_rule.inputs["B"].default_value = srgb_to_linear("#303744" if dark_mode else "#a9b7c4")

    mix_margin = nt.nodes.new("ShaderNodeMix")
    mix_margin.data_type = "RGBA"
    mix_margin.location = (95, 80)
    nt.links.new(margin_hit.outputs["Value"], mix_margin.inputs["Factor"])
    nt.links.new(mix_rule.outputs["Result"], mix_margin.inputs["A"])
    mix_margin.inputs["B"].default_value = srgb_to_linear("#632c34" if dark_mode else "#c96c6c")
    nt.links.new(mix_margin.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.78
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (20, -240)
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(fiber.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_page_edges_mat(name="PageBlockEdges", dark_mode=False):
    """Layered paper leaves striations along right and bottom edges of the book block."""
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-720, 80)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-500, 120)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 120.0
    wave.inputs["Distortion"].default_value = 1.2
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-120, 80)
    if dark_mode:
        mix.inputs["A"].default_value = srgb_to_linear("#0f1319")
        mix.inputs["B"].default_value = srgb_to_linear("#1c212b")
    else:
        mix.inputs["A"].default_value = srgb_to_linear("#ddd3bf")
        mix.inputs["B"].default_value = srgb_to_linear("#f3ecdc")
    nt.links.new(wave.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.72
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -180)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_artwork_image(width=512, height=640):
    """Create a classical architectural pediment & coastal sunset engraving texture cleanly."""
    img = bpy.data.images.new("FrameArtwork", width=width, height=height, alpha=False)
    pixels = [0.0] * (width * height * 4)
    for y in range(height):
        ny = y / (height - 1)  # 0 bottom .. 1 top
        for x in range(width):
            nx = x / (width - 1)
            # Warm sepia parchment sky gradient
            r = 0.88 - 0.14 * ny + 0.03 * math.sin(nx * 18.0) * math.cos(ny * 12.0)
            g = 0.82 - 0.16 * ny
            b = 0.71 - 0.17 * ny

            # Distant softly layered hills
            h1 = 0.34 + 0.055 * math.sin(nx * 6.5 + 0.6) + 0.02 * math.cos(nx * 14.0)
            h2 = 0.24 + 0.040 * math.sin(nx * 5.2 + 2.1)
            if ny < h1:
                r, g, b = 0.56, 0.50, 0.43
            if ny < h2:
                r, g, b = 0.34, 0.29, 0.24

            # Classical portico / columns silhouette at left-center
            cx = (nx - 0.48)
            in_steps = abs(cx) < 0.28 and 0.18 <= ny <= 0.22
            in_pediment = abs(cx) < 0.27 and 0.46 <= ny <= 0.57 and (ny - 0.46) < (0.11 * (1.0 - abs(cx) / 0.27))
            in_architrave = abs(cx) < 0.26 and 0.43 <= ny <= 0.465
            in_col = False
            for col_c in (-0.21, -0.105, 0.0, 0.105, 0.21):
                if abs(nx - (0.48 + col_c)) < 0.017 and 0.22 <= ny <= 0.43:
                    in_col = True
                    # Fluting shading
                    shade = 0.55 + 0.45 * math.cos((nx - (0.48 + col_c)) / 0.017 * 1.3)
                    r, g, b = 0.22 * shade + 0.08, 0.19 * shade + 0.07, 0.16 * shade + 0.06
                    break
            if in_steps or in_pediment or in_architrave:
                r, g, b = 0.18, 0.15, 0.13

            # Fine engraving hatch lines & border rule
            hatch = 0.96 + 0.04 * math.sin(y * 1.4 + x * 0.35)
            r, g, b = r * hatch, g * hatch, b * hatch
            if abs(nx - 0.06) < 0.004 or abs(nx - 0.94) < 0.004 or abs(ny - 0.05) < 0.004 or abs(ny - 0.95) < 0.004:
                r, g, b = 0.25, 0.20, 0.16

            idx = (y * width + x) * 4
            pixels[idx] = max(0.0, min(1.0, r))
            pixels[idx + 1] = max(0.0, min(1.0, g))
            pixels[idx + 2] = max(0.0, min(1.0, b))
            pixels[idx + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


# ---------------------------------------------------------------------------
# Geometry Builders
# ---------------------------------------------------------------------------

def make_box(name, size_xyz, loc_xyz, mat, col, bevel_w=0.0012, segs=2, rot_deg=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size_xyz, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc_xyz
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    if bevel_w > 0:
        add_bevel(obj, bevel_w, segs)
    return obj


def build_desk_and_blotter(col, dark_mode=False):
    if dark_mode:
        mahogany_mat = make_mahogany_mat(base_a="#2b120b", base_b="#140704")
        blotter_mat = make_leather_mat(
            "GreenLeatherBlotter", "#092116", "#05140d", scale=190.0, strength=0.14, rough_min=0.40, rough_max=0.58
        )
        gold_mat = make_metal_mat("AntiqueGoldFoil", "#c49c44", metallic=1.0, rough=0.26, aniso=0.3)
    else:
        mahogany_mat = make_mahogany_mat()
        blotter_mat = make_leather_mat(
            "GreenLeatherBlotter", "#123826", "#0b2418", scale=190.0, strength=0.14, rough_min=0.40, rough_max=0.58
        )
        gold_mat = make_metal_mat("AntiqueGoldFoil", "#d8b052", metallic=1.0, rough=0.26, aniso=0.3)

    # Mahogany desk surface (Z top = 0)
    make_box("MahoganyDesk", (1.60, 1.00, 0.03), (0.0, 0.0, -0.015), mahogany_mat, col, bevel_w=0.002)

    # Green leather blotter (Z = 0 .. 0.0045)
    make_box("LeatherBlotter", (0.72, 0.43, 0.0045), (0.0, 0.005, 0.00225), blotter_mat, col, bevel_w=0.0014, segs=3)

    # Gold-foil rectangular border inlaid along blotter perimeter
    bw, bh = 0.704, 0.414
    t = 0.0014
    for name, sx, sy, px, py in [
        ("BlotterGoldTop", bw, t, 0.0, 0.005 + bh / 2),
        ("BlotterGoldBot", bw, t, 0.0, 0.005 - bh / 2),
        ("BlotterGoldL", t, bh, -bw / 2, 0.005),
        ("BlotterGoldR", t, bh, bw / 2, 0.005),
    ]:
        make_box(name, (sx, sy, 0.0005), (px, py, 0.00455), gold_mat, col, bevel_w=0.0001)


def build_open_folio(col, dark_mode=False):
    if dark_mode:
        burgundy_leather = make_leather_mat(
            "BurgundyCalfskin", "#2e0a11", "#1c0509", scale=230.0, strength=0.16, rough_min=0.34, rough_max=0.52
        )
        emerald_silk = make_silk_endpaper_mat(dark_mode=True)
        gold_mat = make_metal_mat("GoldTooling", "#c49c44", metallic=1.0, rough=0.25, aniso=0.3)
        cream_card = make_leather_mat("IvoryCard", "#9b907d", "#897e6c", scale=420.0, strength=0.04, rough_min=0.72, rough_max=0.82)
        ribbon_mat = make_glossy_lacquer_mat("BurgundyRibbon", "#4f0d17", rough=0.42)
    else:
        burgundy_leather = make_leather_mat(
            "BurgundyCalfskin", "#4a121b", "#310a10", scale=230.0, strength=0.16, rough_min=0.34, rough_max=0.52
        )
        emerald_silk = make_silk_endpaper_mat(dark_mode=False)
        gold_mat = make_metal_mat("GoldTooling", "#dcb254", metallic=1.0, rough=0.25, aniso=0.3)
        cream_card = make_leather_mat("IvoryCard", "#efe4cc", "#e2d4b8", scale=420.0, strength=0.04, rough_min=0.68, rough_max=0.78)
        ribbon_mat = make_glossy_lacquer_mat("BurgundyRibbon", "#7c1522", rough=0.36)
    ledger_mat = make_ledger_paper_mat("CreamLedgerPaper", dark_mode=dark_mode)
    edges_mat = make_page_edges_mat("PageBlockEdges", dark_mode=dark_mode)

    cy = 0.005
    z_base = 0.0045
    board_t = 0.0034

    # Left & right slim burgundy hardcover boards
    make_box("FolioBoardLeft", (0.219, 0.320, board_t), (-0.1205, cy, z_base + board_t / 2), burgundy_leather, col, bevel_w=0.0012, segs=3)
    make_box("FolioBoardRight", (0.219, 0.320, board_t), (0.1205, cy, z_base + board_t / 2), burgundy_leather, col, bevel_w=0.0012, segs=3)
    # Recessed spine leather strip & hinge
    make_box("FolioSpine", (0.024, 0.320, 0.0030), (0.0, cy, z_base + 0.0015), burgundy_leather, col, bevel_w=0.0010, segs=3)

    # Full Left Inside Endpaper (emerald moire silk, showing inner leather turn-in border around it)
    z_end = z_base + board_t
    make_box("LeftInsideEndpaper", (0.204, 0.298, 0.0005), (-0.1165, cy, z_end + 0.00025), emerald_silk, col, bevel_w=0.0002)

    # Recessed gold-foil border frame inside left endpaper
    fw, fh, ft = 0.197, 0.291, 0.0012
    for n, sx, sy, px, py in [
        ("EndGoldT", fw, ft, -0.1165, cy + fh / 2),
        ("EndGoldB", fw, ft, -0.1165, cy - fh / 2),
        ("EndGoldL", ft, fh, -0.1165 - fw / 2, cy),
        ("EndGoldR", ft, fh, -0.1165 + fw / 2, cy),
    ]:
        make_box(n, (sx, sy, 0.0004), (px, py, z_end + 0.0006), gold_mat, col, bevel_w=0.0001)

    # Diagonal Leather Corner Pocket at bottom-left of inside cover (watertight outward-normal prism)
    bm = bmesh.new()
    z_p0 = z_end + 0.0005
    z_p1 = z_end + 0.0018
    b0 = bm.verts.new((-0.219, cy - 0.149, z_p0))
    b1 = bm.verts.new((-0.105, cy - 0.149, z_p0))
    b2 = bm.verts.new((-0.219, cy - 0.048, z_p0))
    t0 = bm.verts.new((-0.219, cy - 0.149, z_p1))
    t1 = bm.verts.new((-0.105, cy - 0.149, z_p1))
    t2 = bm.verts.new((-0.219, cy - 0.048, z_p1))
    bm.faces.new((b0, b2, b1))
    bm.faces.new((t0, t1, t2))
    bm.faces.new((b0, b1, t1, t0))
    bm.faces.new((b1, b2, t2, t1))
    bm.faces.new((b2, b0, t0, t2))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pocket_mesh = bpy.data.meshes.new("LeftCornerPocket")
    bm.to_mesh(pocket_mesh)
    bm.free()
    pocket_obj = bpy.data.objects.new("LeftCornerPocket", pocket_mesh)
    link_obj(pocket_obj, col)
    pocket_obj.data.materials.append(burgundy_leather)
    set_smooth(pocket_obj, True)
    add_bevel(pocket_obj, 0.0004, 2)

    # Diagonal gold fillet line along pocket mouth
    make_box(
        "PocketGoldFillet",
        (0.146, 0.0014, 0.0004),
        (-0.162, cy - 0.0985, z_p1 + 0.00015),
        gold_mat,
        col,
        bevel_w=0.0001,
        rot_deg=(0, 0, -41.54),
    )

    # Ivory visiting card tucked cleanly inside pocket (lower corner hidden beneath pocket top!)
    make_box(
        "VisitingCard",
        (0.084, 0.052, 0.00035),
        (-0.161, cy - 0.097, z_end + 0.0010),
        cream_card,
        col,
        bevel_w=0.00015,
        rot_deg=(0, 0, 14.0),
    )

    # Slim silk headbands (kapitałka) tucked neatly inside top & bottom of spine gutter
    for suf, py in [("Top", cy + 0.149), ("Bot", cy - 0.149)]:
        make_box(f"Headband{suf}", (0.0055, 0.0022, 0.0022), (-0.0035, py, z_end + 0.0011), gold_mat, col, bevel_w=0.0004)

    # Flat horizontal 3D burgundy satin ribbon bookmark emerging cleanly from UNDER the bottom spine,
    # draping smoothly OVER the cover edge (no clipping), and lying completely flat on the green leather blotter.
    ctrl_pts = [
        (0.0045,  cy - 0.144,  z_end + 0.00035),
        (0.0055,  cy - 0.151,  z_end + 0.00050),
        (0.0075,  cy - 0.1595, z_end + 0.00075),
        (0.0092,  cy - 0.1620, z_end - 0.00025),
        (0.0115,  cy - 0.1665, 0.00485),
        (0.0168,  cy - 0.1780, 0.00478),
        (0.0222,  cy - 0.1890, 0.00478),
        (0.0272,  cy - 0.1980, 0.00478),
    ]

    def catmull_rom(pts, segs):
        out = []
        ext = [pts[0]] + list(pts) + [pts[-1]]
        n = len(pts) - 1
        for i in range(segs + 1):
            t = (i / segs) * n
            k = min(n - 1, int(t))
            u = t - k
            u2 = u * u
            u3 = u2 * u
            p0, p1, p2, p3 = [Vector(ext[j]) for j in (k, k + 1, k + 2, k + 3)]
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * u
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
            )
            out.append(pos)
        return out

    rib_segs = 28
    rib_half_w = 0.0037
    rib_half_t = 0.000225
    centerline = catmull_rom(ctrl_pts, rib_segs)

    bm_rib = bmesh.new()
    top_rows = []
    bot_rows = []
    for i, c in enumerate(centerline):
        if i == 0:
            tan = (centerline[1] - centerline[0]).normalized()
        elif i == len(centerline) - 1:
            tan = (centerline[-1] - centerline[-2]).normalized()
        else:
            tan = (centerline[i + 1] - centerline[i - 1]).normalized()
        side = Vector((tan.y, -tan.x, 0.0))
        if side.length < 1e-6:
            side = Vector((1.0, 0.0, 0.0))
        else:
            side.normalize()
        up = side.cross(tan).normalized()
        if up.z < 0:
            up = -up
        # Subtle swallowtail V-notch cutout at the final silk tip
        notch = 0.0035 if i == len(centerline) - 1 else 0.0
        p_l = c - side * rib_half_w
        p_m = c - tan * notch
        p_r = c + side * rib_half_w
        top_rows.append([
            bm_rib.verts.new(p_l + up * rib_half_t),
            bm_rib.verts.new(p_m + up * rib_half_t),
            bm_rib.verts.new(p_r + up * rib_half_t),
        ])
        bot_rows.append([
            bm_rib.verts.new(p_l - up * rib_half_t),
            bm_rib.verts.new(p_m - up * rib_half_t),
            bm_rib.verts.new(p_r - up * rib_half_t),
        ])

    for i in range(rib_segs):
        for j in range(2):
            bm_rib.faces.new((top_rows[i][j], top_rows[i][j + 1], top_rows[i + 1][j + 1], top_rows[i + 1][j]))
            bm_rib.faces.new((bot_rows[i][j], bot_rows[i + 1][j], bot_rows[i + 1][j + 1], bot_rows[i][j + 1]))
        # Left & right thin silk edges
        bm_rib.faces.new((bot_rows[i][0], top_rows[i][0], top_rows[i + 1][0], bot_rows[i + 1][0]))
        bm_rib.faces.new((top_rows[i][2], bot_rows[i][2], bot_rows[i + 1][2], top_rows[i + 1][2]))
    # Start cap & swallowtail end cap
    for j in range(2):
        bm_rib.faces.new((bot_rows[0][j], bot_rows[0][j + 1], top_rows[0][j + 1], top_rows[0][j]))
        bm_rib.faces.new((top_rows[-1][j], top_rows[-1][j + 1], bot_rows[-1][j + 1], bot_rows[-1][j]))

    bm_rib.normal_update()
    bmesh.ops.recalc_face_normals(bm_rib, faces=bm_rib.faces)
    ribbon_mesh = bpy.data.meshes.new("BookmarkRibbonMesh")
    bm_rib.to_mesh(ribbon_mesh)
    bm_rib.free()
    ribbon_obj = bpy.data.objects.new("BookmarkRibbon", ribbon_mesh)
    link_obj(ribbon_obj, col)
    ribbon_obj.data.materials.append(ribbon_mat)
    set_smooth(ribbon_obj, True)
    rib_split = ribbon_obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    rib_split.use_edge_angle = True
    rib_split.split_angle = math.radians(38.0)

    # Right Side — Slim Realistic Cream Ruled Ledger Page Block (gentle spine curve + crisp vertical edges + EdgeSplit)
    nx = 32
    ny = 16
    x_min_w, x_max_w = -0.002, 0.220
    y_min_w, y_max_w = cy - 0.150, cy + 0.150
    xc = 0.109
    z_bot = z_end
    z_top_flat = 0.0136

    bm = bmesh.new()
    top_grid = []
    bot_grid = []

    def page_top_z(wx):
        if wx < 0.028:
            u = max(0.0, min(1.0, (wx - x_min_w) / (0.028 - x_min_w)))
            ease = 1.0 - math.pow(1.0 - u, 2.2)
            return 0.0104 + (z_top_flat - 0.0104) * ease
        if wx > 0.215:
            u = min(1.0, (wx - 0.215) / (x_max_w - 0.215))
            return z_top_flat - 0.00022 * (u * u)
        return z_top_flat

    for iy in range(ny + 1):
        row_t = []
        row_b = []
        fy = iy / ny
        wy = y_min_w + (y_max_w - y_min_w) * fy
        for ix in range(nx + 1):
            tx = ix / nx
            if tx < 0.45:
                wx = x_min_w + (0.044 - x_min_w) * (tx / 0.45)
            else:
                wx = 0.044 + (x_max_w - 0.044) * ((tx - 0.45) / 0.55)
            wtz = page_top_z(wx)
            wx_bot = wx
            wy_bot = wy
            row_t.append(bm.verts.new((wx - xc, wy - cy, wtz)))
            row_b.append(bm.verts.new((wx_bot - xc, wy_bot - cy, z_bot)))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    top_faces = []
    edge_faces = []
    for iy in range(ny):
        for ix in range(nx):
            f_top = bm.faces.new((top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]))
            f_top.material_index = 0
            top_faces.append(f_top)
            f_bot = bm.faces.new((bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]))
            f_bot.material_index = 1

    # Perimeter walls (visible layered fanned paper leaves!)
    for ix in range(nx):
        f_b = bm.faces.new((bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1], top_grid[0][ix]))
        f_b.material_index = 1
        f_t = bm.faces.new((top_grid[ny][ix], top_grid[ny][ix + 1], bot_grid[ny][ix + 1], bot_grid[ny][ix]))
        f_t.material_index = 1
    for iy in range(ny):
        f_r = bm.faces.new((bot_grid[iy][nx], top_grid[iy][nx], top_grid[iy + 1][nx], bot_grid[iy + 1][nx]))
        f_r.material_index = 1
        f_l = bm.faces.new((top_grid[iy][0], bot_grid[iy][0], bot_grid[iy + 1][0], top_grid[iy + 1][0]))
        f_l.material_index = 1

    bm.normal_update()
    page_mesh = bpy.data.meshes.new("LedgerPageBlock")
    bm.to_mesh(page_mesh)
    bm.free()

    page_obj = bpy.data.objects.new("LedgerPageBlock", page_mesh)
    link_obj(page_obj, col)
    page_obj.location = (xc, cy, 0.0)
    page_obj.data.materials.append(ledger_mat)
    page_obj.data.materials.append(edges_mat)
    set_smooth(page_obj, True)
    edge_split = page_obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    edge_split.use_edge_angle = True
    edge_split.split_angle = math.radians(32.0)
    return page_obj


def build_banker_lamp(col, dark_mode=False, lamp_side="left"):
    brass = make_metal_mat("LampBrass", "#d4a942", metallic=1.0, rough=0.22, aniso=0.25)
    chain_brass = make_metal_mat("ChainBrass", "#c49635", metallic=1.0, rough=0.28)
    washer_mat = make_leather_mat("LampPivotWasher", "#f2eee4", "#e3ddd0", scale=360.0, strength=0.03, rough_min=0.70, rough_max=0.80)

    # Translucent cased emerald-glass dome shade (illuminated naturally from within by the bulb)
    shade_mat, nt, bsdf, _ = new_mat("EmeraldGlassShade")
    bsdf.inputs["Base Color"].default_value = srgb_to_linear("#0b582e")
    bsdf.inputs["Roughness"].default_value = 0.09
    bsdf.inputs["Transmission Weight"].default_value = 0.72
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    bsdf.inputs["Emission Color"].default_value = srgb_to_linear("#0a5e32")
    bsdf.inputs["Emission Strength"].default_value = 0.10 if dark_mode else 0.0

    liner_mat, _, l_bsdf, _ = new_mat("WhiteEnamelLiner")
    l_bsdf.inputs["Base Color"].default_value = srgb_to_linear("#f7efe0")
    l_bsdf.inputs["Roughness"].default_value = 0.25
    l_bsdf.inputs["Emission Color"].default_value = srgb_to_linear("#ffe3b0")
    l_bsdf.inputs["Emission Strength"].default_value = 1.8 if dark_mode else 0.08

    bulb_mat, _, b_bsdf, _ = new_mat("BankerBulb")
    b_bsdf.inputs["Base Color"].default_value = srgb_to_linear("#fff4d6")
    b_bsdf.inputs["Emission Color"].default_value = srgb_to_linear("#ffd280")
    b_bsdf.inputs["Emission Strength"].default_value = 46.0 if dark_mode else 5.0

    # Seated flush on green leather blotter (z = 0.0045), 100% inside viewport & clear of folio and pencil
    is_right = lamp_side == "right"
    bx, by, bz = (0.298, 0.078, 0.0045) if is_right else (-0.298, 0.102, 0.0045)

    # Weighted spun domed stepped base + turned baluster pedestal collar (ref: Bankerslamp_Hochformat_2022)
    bm = bmesh.new()
    profile = [
        (0.054, 0.000),
        (0.056, 0.002),
        (0.056, 0.010),
        (0.052, 0.013),
        (0.043, 0.020),
        (0.029, 0.029),
        (0.017, 0.037),
        (0.013, 0.041),
        (0.0155, 0.045),
        (0.0145, 0.049),
        (0.0145, 0.078),
        (0.0160, 0.080),
        (0.0105, 0.086),
        (0.0115, 0.090),
        (0.0075, 0.094),
        (0.0001, 0.094),
    ]
    segs = 56
    rings = []
    for r, z in profile:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((rings[k][i], rings[k][ni], rings[k + 1][ni], rings[k + 1][i]))
    bm.faces.new(rings[0][::-1])
    bm.normal_update()
    base_mesh = bpy.data.meshes.new("BankerBase")
    bm.to_mesh(base_mesh)
    bm.free()
    base_obj = bpy.data.objects.new("BankerBase", base_mesh)
    link_obj(base_obj, col)
    base_obj.location = (bx, by, bz)
    base_obj.data.materials.append(brass)
    set_smooth(base_obj, True)

    # Straight vertical brass riser column rising cleanly behind the shade
    z_hub = 0.178
    col_z0 = bz + 0.092
    col_h = z_hub - col_z0 + 0.004
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0054, depth=col_h, location=(bx, by, col_z0 + col_h * 0.5))
    column = bpy.context.active_object
    column.name = "LampColumn"
    link_obj(column, col)
    column.data.materials.append(brass)
    set_smooth(column, True)

    # Horizontal U-yoke pivot cantilevered forward toward the open notebook
    yaw_rad = math.radians(126.0 if is_right else -126.0)
    fwd_vec = Vector((-math.sin(yaw_rad), math.cos(yaw_rad), 0.0))
    arm_reach = 0.040

    head_empty = bpy.data.objects.new("LampHeadPivot", None)
    link_obj(head_empty, col)
    head_empty.location = (bx + arm_reach * fwd_vec.x, by + arm_reach * fwd_vec.y, z_hub)
    head_empty.rotation_euler = (0.0, 0.0, yaw_rad)
    head_mat = Matrix.Translation(head_empty.location) @ head_empty.rotation_euler.to_matrix().to_4x4()

    # Turned top knuckle T-hub at column apex (0, -arm_reach, 0 in head_empty local space)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0092, depth=0.018, location=(0.0, -arm_reach, 0.0))
    hub = bpy.context.active_object
    hub.name = "LampYokeHub"
    link_obj(hub, col)
    hub.rotation_euler = (0.0, math.radians(90.0), 0.0)
    hub.parent = head_empty
    hub.data.materials.append(brass)
    set_smooth(hub, True)
    add_bevel(hub, 0.0010, 2)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.0062, location=(0.0, -arm_reach, 0.0085))
    top_cap = bpy.context.active_object
    top_cap.name = "LampTopFinial"
    link_obj(top_cap, col)
    top_cap.scale = (1.0, 1.0, 1.35)
    top_cap.parent = head_empty
    top_cap.data.materials.append(brass)
    set_smooth(top_cap, True)

    # Crisp horizontal rectangular tubular brass U-yoke bracket (ref: Bankers_lamp_by_Rob_Pongsajapan)
    yoke_x = 0.084
    yoke_back = -arm_reach
    yoke_curve = bpy.data.curves.new("LampYokeBracket", type="CURVE")
    yoke_curve.dimensions = "3D"
    yoke_curve.bevel_depth = 0.0036
    yoke_curve.bevel_resolution = 8
    ysp = yoke_curve.splines.new("BEZIER")
    ypts = [
        (-yoke_x, 0.0, 0.0),
        (-yoke_x, yoke_back + 0.010, 0.0),
        (-yoke_x + 0.010, yoke_back, 0.0),
        (0.0, yoke_back, 0.0),
        (yoke_x - 0.010, yoke_back, 0.0),
        (yoke_x, yoke_back + 0.010, 0.0),
        (yoke_x, 0.0, 0.0),
    ]
    ysp.bezier_points.add(len(ypts) - 1)
    for i, p in enumerate(ypts):
        bp = ysp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    yoke_obj = bpy.data.objects.new("LampYokeBracket", yoke_curve)
    link_obj(yoke_obj, col)
    yoke_obj.parent = head_empty
    yoke_obj.data.materials.append(brass)

    # Authentic side pivot hardware: white insulating washer + slim yoke collar + small turned pivot cap nut
    for sign, suffix in ((-1.0, "L"), (1.0, "R")):
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0085, depth=0.0022, location=(sign * 0.0775, 0, 0))
        washer = bpy.context.active_object
        washer.name = f"LampPivotWasher_{suffix}"
        link_obj(washer, col)
        washer.rotation_euler = (0.0, math.radians(90.0), 0.0)
        washer.parent = head_empty
        washer.data.materials.append(washer_mat)
        set_smooth(washer, True)

        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.0056, depth=0.0080, location=(sign * 0.0825, 0, 0))
        collar = bpy.context.active_object
        collar.name = f"LampPivotCollar_{suffix}"
        link_obj(collar, col)
        collar.rotation_euler = (0.0, math.radians(90.0), 0.0)
        collar.parent = head_empty
        collar.data.materials.append(brass)
        set_smooth(collar, True)

        # Compact turned brass pivot cap nut (lathe profile matching Bankerslamp_Hochformat_2022)
        bm_f = bmesh.new()
        fin_prof = [
            (0.0001, 0.000),
            (0.0062, 0.000),
            (0.0062, 0.0025),
            (0.0040, 0.0035),
            (0.0052, 0.0055),
            (0.0042, 0.0078),
            (0.0001, 0.0086),
        ]
        frings = []
        fsegs = 24
        for rr, xx in fin_prof:
            fr = []
            for ii in range(fsegs):
                aa = 2.0 * math.pi * ii / fsegs
                fr.append(bm_f.verts.new((sign * (0.084 + xx), rr * math.cos(aa), rr * math.sin(aa))))
            frings.append(fr)
        for k in range(len(frings) - 1):
            for ii in range(fsegs):
                ni = (ii + 1) % fsegs
                if sign > 0:
                    bm_f.faces.new((frings[k][ii], frings[k][ni], frings[k + 1][ni], frings[k + 1][ii]))
                else:
                    bm_f.faces.new((frings[k][ii], frings[k + 1][ii], frings[k + 1][ni], frings[k][ni]))
        bm_f.normal_update()
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        fin_m = bpy.data.meshes.new(f"ShadeFinialMesh_{suffix}")
        bm_f.to_mesh(fin_m)
        bm_f.free()
        fin_obj = bpy.data.objects.new(f"ShadeFinial_{suffix}", fin_m)
        link_obj(fin_obj, col)
        fin_obj.parent = head_empty
        fin_obj.data.materials.append(brass)
        set_smooth(fin_obj, True)

    # Independent tilting pivot for the blown-glass shade alone (horizontal U-yoke stays level)
    shade_tilt = bpy.data.objects.new("ShadeTiltPivot", None)
    link_obj(shade_tilt, col)
    shade_tilt.parent = head_empty
    shade_tilt.rotation_euler = (math.radians(10.0), 0.0, 0.0)

    def build_dome_shell(name, rx, ry_front, ry_back, rz, z_bot, mat, invert_norm=False):
        def spow(val, p):
            return math.copysign(abs(val) ** p, val) if abs(val) > 1e-8 else 0.0

        bm_d = bmesh.new()
        n_phi = 32
        n_theta = 80
        e2 = 0.45  # rounded-rectangle footprint fullness
        rings_d = []
        for ip in range(n_phi):
            phi = (math.pi * 0.492) * (ip / (n_phi - 1))
            c_phi = math.cos(phi)
            s_phi = math.sin(phi)
            # Linear cos(phi) near apex eliminates ridge pinching; gentle flared skirt at phi=0
            horiz = c_phi * (1.0 + 0.05 * (1.0 - s_phi))
            row_d = []
            for it in range(n_theta):
                theta = 2.0 * math.pi * it / n_theta
                ct = math.cos(theta)
                st = math.sin(theta)
                px = rx * horiz * spow(ct, e2)
                ry = 0.5 * (ry_front + ry_back) + 0.5 * (ry_front - ry_back) * st
                py = ry * horiz * spow(st, e2) + 0.005
                pz = z_bot + rz * (s_phi ** 0.78)
                row_d.append(bm_d.verts.new((px, py, pz)))
            rings_d.append(row_d)
        top_v = bm_d.verts.new((0.0, 0.005, z_bot + rz))
        for ip in range(n_phi - 1):
            for it in range(n_theta):
                nit = (it + 1) % n_theta
                if not invert_norm:
                    bm_d.faces.new((rings_d[ip][it], rings_d[ip][nit], rings_d[ip + 1][nit], rings_d[ip + 1][it]))
                else:
                    bm_d.faces.new((rings_d[ip][it], rings_d[ip + 1][it], rings_d[ip + 1][nit], rings_d[ip][nit]))
        for it in range(n_theta):
            nit = (it + 1) % n_theta
            if not invert_norm:
                bm_d.faces.new((rings_d[-1][it], rings_d[-1][nit], top_v))
            else:
                bm_d.faces.new((rings_d[-1][nit], rings_d[-1][it], top_v))
        bm_d.normal_update()
        mesh_d = bpy.data.meshes.new(name + "Mesh")
        bm_d.to_mesh(mesh_d)
        bm_d.free()
        obj_d = bpy.data.objects.new(name, mesh_d)
        link_obj(obj_d, col)
        obj_d.parent = shade_tilt
        obj_d.data.materials.append(mat)
        set_smooth(obj_d, True)
        return obj_d

    # Outer emerald blown-glass hood (15.6 cm wide, smooth dome shoulders, level rim)
    shade_obj = build_dome_shell("EmeraldGlassShade", 0.078, 0.046, 0.036, 0.054, -0.020, shade_mat, invert_norm=False)
    solid = shade_obj.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.0020
    solid.offset = -1.0

    # Inner fused white opal milk-glass reflector casing (tucked cleanly inside outer rim)
    liner_obj = build_dome_shell("WhiteEnamelLiner", 0.0730, 0.0408, 0.0318, 0.0485, -0.0160, liner_mat, invert_norm=True)
    in_solid = liner_obj.modifiers.new("Solidify", "SOLIDIFY")
    in_solid.thickness = 0.0008
    in_solid.offset = 1.0

    # Glowing bulb inside shade (non-shadow-casting so internal spotlight clears cleanly)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.010, depth=0.062, location=(0, 0.005, 0.004))
    bulb = bpy.context.active_object
    bulb.name = "BankerBulbMesh"
    link_obj(bulb, col)
    bulb.rotation_euler = (0.0, math.radians(90.0), 0.0)
    bulb.parent = shade_tilt
    bulb.data.materials.append(bulb_mat)
    bulb.visible_shadow = False
    set_smooth(bulb, True)

    # Delicate vertical brass beaded pull-chain hanging cleanly in the open green blotter zone
    tilt_mat = head_mat @ Euler((math.radians(10.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    chain_local_x = -0.042 if is_right else 0.042
    chain_top_w = tilt_mat @ Vector((chain_local_x, 0.036, -0.016))
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.0024, depth=0.004, location=(chain_top_w.x, chain_top_w.y, chain_top_w.z))
    grommet = bpy.context.active_object
    grommet.name = "LampChainGrommet"
    link_obj(grommet, col)
    grommet.data.materials.append(brass)
    set_smooth(grommet, True)

    cord_len = 0.084
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=10,
        radius=0.0009,
        depth=cord_len,
        location=(chain_top_w.x, chain_top_w.y, chain_top_w.z - cord_len * 0.5),
    )
    cord = bpy.context.active_object
    cord.name = "LampChainCord"
    link_obj(cord, col)
    cord.data.materials.append(chain_brass)
    set_smooth(cord, True)

    for i in range(25):
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=10,
            ring_count=8,
            radius=0.0017,
            location=(chain_top_w.x, chain_top_w.y, chain_top_w.z - 0.002 - i * 0.0033),
        )
        bead = bpy.context.active_object
        bead.name = f"ChainBead_{i}"
        link_obj(bead, col)
        bead.data.materials.append(chain_brass)
        set_smooth(bead, True)

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=14,
        ring_count=10,
        radius=0.0040,
        location=(chain_top_w.x, chain_top_w.y, chain_top_w.z - 0.088),
    )
    acorn = bpy.context.active_object
    acorn.name = "ChainAcorn"
    link_obj(acorn, col)
    acorn.scale = (1.0, 1.0, 1.45)
    acorn.data.materials.append(brass)
    set_smooth(acorn, True)

    # Soft spotlight tucked inside shade opening casting warm glow across ledger folio
    light_w = tilt_mat @ Vector((0.0, 0.008, -0.016))
    lamp_data = bpy.data.lights.new("BankerDeskLight", type="SPOT")
    lamp_data.spot_size = math.radians(136.0)
    lamp_data.spot_blend = 0.88
    lamp_data.shadow_soft_size = 0.030
    lamp_data.color = srgb_to_linear("#ffbe6b")[:3]
    lamp_data.energy = 24.0 if dark_mode else 3.5
    lamp_obj = bpy.data.objects.new("BankerDeskLight", lamp_data)
    link_obj(lamp_obj, col)
    lamp_obj.location = (light_w.x, light_w.y, light_w.z)
    look_at(lamp_obj, (-0.04, -0.01, 0.01) if is_right else (0.04, -0.01, 0.01))


def build_inkwell(col, lamp_side="left"):
    # Thick cut-glass inkwell at (-0.318, -0.028, 0.0045)
    glass_mat, _, g_bsdf, _ = new_mat("CutGlass")
    g_bsdf.inputs["Base Color"].default_value = (0.93, 0.96, 0.98, 1.0)
    g_bsdf.inputs["Roughness"].default_value = 0.04
    g_bsdf.inputs["Transmission Weight"].default_value = 0.92
    g_bsdf.inputs["IOR"].default_value = 1.52

    ink_mat = make_glossy_lacquer_mat("BlueBlackInk", "#070d1c", rough=0.05)
    brass = make_metal_mat("InkBrass", "#d4a842", metallic=1.0, rough=0.22)

    ix, iy, iz = (0.328, -0.108, 0.0045) if lamp_side == "right" else (-0.318, -0.028, 0.0045)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.025, depth=0.036, location=(ix, iy, iz + 0.018))
    body = bpy.context.active_object
    body.name = "InkwellGlass"
    link_obj(body, col)
    body.rotation_euler = (0, 0, math.radians(22.5))
    body.data.materials.append(glass_mat)
    add_bevel(body, 0.0022, 2)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.017, depth=0.020, location=(ix, iy, iz + 0.014))
    pool = bpy.context.active_object
    pool.name = "InkPool"
    link_obj(pool, col)
    pool.data.materials.append(ink_mat)
    set_smooth(pool, True)

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.014, depth=0.008, location=(ix, iy, iz + 0.038))
    collar = bpy.context.active_object
    collar.name = "InkwellCollar"
    link_obj(collar, col)
    collar.data.materials.append(brass)
    set_smooth(collar, True)
    add_bevel(collar, 0.001, 2)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=0.0135, location=(ix, iy, iz + 0.041))
    cap = bpy.context.active_object
    cap.name = "InkwellCap"
    link_obj(cap, col)
    cap.scale = (1.0, 1.0, 0.55)
    cap.data.materials.append(brass)
    set_smooth(cap, True)

    # Brass ball finial on top of lid
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.0036, location=(ix, iy, iz + 0.050))
    knob = bpy.context.active_object
    knob.name = "InkwellKnob"
    link_obj(knob, col)
    knob.data.materials.append(brass)
    set_smooth(knob, True)


def load_frame_landscape_image():
    photo_path = os.path.join(SCRIPT_DIR, "frame_landscape.jpg")
    if os.path.isfile(photo_path):
        img = bpy.data.images.load(photo_path, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        img.reload()
        return img
    return make_artwork_image()


def build_photo_frame(col, lamp_side="left"):
    frame_wood = make_mahogany_mat("FrameWalnut", scale_vec=(6.0, 1.5, 1.5), base_a="#4c2013", base_b="#260e07", coat=0.4)
    velvet_back = make_leather_mat("FrameVelvetBack", "#2c1414", "#1b0b0b", scale=360.0, strength=0.06, rough_min=0.84, rough_max=0.92)
    brass = make_metal_mat("FrameBrassHinge", "#d4a842", metallic=1.0, rough=0.25)
    gold_mat = make_metal_mat("FrameGoldFillet", "#d8b052", metallic=1.0, rough=0.25)
    mat_paper = make_leather_mat("FrameMatBoard", "#f4ecd9", "#ebe0c6", scale=350.0, strength=0.04, rough_min=0.72, rough_max=0.82)

    # Artwork texture shader
    art_img = load_frame_landscape_image()
    art_mat, nt, bsdf, _ = new_mat("FrameEngraving")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-280, 80)
    tex.image = art_img
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.65

    # Glass pane
    glass_mat, _, g_bsdf, _ = new_mat("FrameGlass")
    g_bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    g_bsdf.inputs["Roughness"].default_value = 0.015
    g_bsdf.inputs["Transmission Weight"].default_value = 0.96
    g_bsdf.inputs["IOR"].default_value = 1.48
    g_bsdf.inputs["Specular IOR Level"].default_value = 0.35

    # Standing tabletop easel pivot on blotter, angled inward & upright
    is_right = lamp_side == "right"
    tilt_deg = 56.0
    pivot = bpy.data.objects.new("PhotoFramePivot", None)
    link_obj(pivot, col)
    pivot.location = (-0.314 if is_right else 0.318, 0.122 if is_right else 0.114, 0.0045)
    pivot.rotation_euler = (math.radians(tilt_deg), 0.0, math.radians(22.0 if is_right else -22.0))

    fw, fh = 0.078, 0.094
    rim = 0.010
    ft = 0.011
    iw, ih = fw - rim * 2, fh - rim * 2

    def add_child_box(name, size_xyz, loc_xyz, mat, bw=0.0006):
        obj = make_box(name, size_xyz, loc_xyz, mat, col, bevel_w=bw, segs=2)
        obj.parent = pivot
        return obj

    # Single watertight 45-degree mitered walnut moulding with stepped inner rabbet
    ox, oy0, oy1 = fw * 0.5, 0.0, fh
    ix, iy0, iy1 = iw * 0.5, rim, fh - rim
    sx, sy0, sy1 = ix + 0.0030, iy0 - 0.0030, iy1 + 0.0030

    bm = bmesh.new()
    corners_xy = [
        ((-ox, oy0), (-sx, sy0), (-ix, iy0)),
        ((ox, oy0), (sx, sy0), (ix, iy0)),
        ((ox, oy1), (sx, sy1), (ix, iy1)),
        ((-ox, oy1), (-sx, sy1), (-ix, iy1)),
    ]
    rings = []
    for p_out, p_step, p_in in corners_xy:
        ring = [
            bm.verts.new((p_out[0], p_out[1], 0.0)),
            bm.verts.new((p_out[0], p_out[1], ft)),
            bm.verts.new((p_step[0], p_step[1], ft)),
            bm.verts.new((p_step[0], p_step[1], 0.0086)),
            bm.verts.new((p_in[0], p_in[1], 0.0086)),
            bm.verts.new((p_in[0], p_in[1], 0.0)),
        ]
        rings.append(ring)
    n_prof = len(rings[0])
    for c in range(4):
        nc = (c + 1) % 4
        for p in range(n_prof):
            np_idx = (p + 1) % n_prof
            bm.faces.new((rings[c][p], rings[nc][p], rings[nc][np_idx], rings[c][np_idx]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mould_m = bpy.data.meshes.new("FrameMouldingMesh")
    bm.to_mesh(mould_m)
    bm.free()
    mould_obj = bpy.data.objects.new("FrameMoulding", mould_m)
    link_obj(mould_obj, col)
    mould_obj.parent = pivot
    mould_obj.data.materials.append(frame_wood)
    set_smooth(mould_obj, False)
    add_bevel(mould_obj, 0.0007, 2)

    # Velvet backing nested strictly inside frame outer bounds
    add_child_box("FrameBack", (fw - 0.004, fh - 0.004, 0.003), (0, fh * 0.5, 0.0015), velvet_back, 0.0004)

    # Tapered walnut rear easel kickstand touching exact blotter plane Z = 0.0045
    y_hinge = 0.064
    y_foot = 0.028
    z_foot = -y_foot * math.tan(math.radians(tilt_deg))
    leg_dir = Vector((0.0, y_foot - y_hinge, z_foot)).normalized()
    leg_n = Vector((0.0, leg_dir.z, -leg_dir.y)).normalized() * 0.0021
    hw_top = 0.011
    hw_bot = 0.007

    bm_leg = bmesh.new()
    top_c = Vector((0.0, y_hinge, 0.0))
    bot_c = Vector((0.0, y_foot, z_foot))
    v_t = [
        bm_leg.verts.new((-hw_top, top_c.y - leg_n.y, top_c.z - leg_n.z)),
        bm_leg.verts.new((hw_top, top_c.y - leg_n.y, top_c.z - leg_n.z)),
        bm_leg.verts.new((hw_top, top_c.y + leg_n.y, top_c.z + leg_n.z)),
        bm_leg.verts.new((-hw_top, top_c.y + leg_n.y, top_c.z + leg_n.z)),
    ]
    v_b = [
        bm_leg.verts.new((-hw_bot, bot_c.y - leg_n.y, bot_c.z - leg_n.z)),
        bm_leg.verts.new((hw_bot, bot_c.y - leg_n.y, bot_c.z - leg_n.z)),
        bm_leg.verts.new((hw_bot, bot_c.y + leg_n.y, bot_c.z + leg_n.z)),
        bm_leg.verts.new((-hw_bot, bot_c.y + leg_n.y, bot_c.z + leg_n.z)),
    ]
    bm_leg.faces.new(v_t[::-1])
    bm_leg.faces.new(v_b)
    for k in range(4):
        nk = (k + 1) % 4
        bm_leg.faces.new((v_t[k], v_t[nk], v_b[nk], v_b[k]))
    bm_leg.normal_update()
    bmesh.ops.recalc_face_normals(bm_leg, faces=bm_leg.faces)
    leg_m = bpy.data.meshes.new("FrameEaselLegMesh")
    bm_leg.to_mesh(leg_m)
    bm_leg.free()
    leg_obj = bpy.data.objects.new("FrameEaselLeg", leg_m)
    link_obj(leg_obj, col)
    leg_obj.parent = pivot
    leg_obj.data.materials.append(frame_wood)
    add_bevel(leg_obj, 0.0005, 2)

    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.0022, depth=0.022, location=(0.0, y_hinge, -0.0012))
    hinge_obj = bpy.context.active_object
    hinge_obj.name = "FrameEaselHinge"
    link_obj(hinge_obj, col)
    hinge_obj.rotation_euler = (0.0, math.radians(90.0), 0.0)
    hinge_obj.parent = pivot
    hinge_obj.data.materials.append(brass)
    set_smooth(hinge_obj, True)

    # Cream mat, gold fillet, engraving, and glass pane centered accurately at fh * 0.5
    add_child_box("FrameMat", (iw + 0.002, ih + 0.002, 0.001), (0, fh * 0.5, 0.0066), mat_paper, 0.0002)
    add_child_box("FrameGold", (iw * 0.78 + 0.003, ih * 0.78 + 0.003, 0.0012), (0, fh * 0.5, 0.0070), gold_mat, 0.0002)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, fh * 0.5, 0.0077))
    art = bpy.context.active_object
    art.name = "FrameArtPlane"
    link_obj(art, col)
    art.scale = (iw * 0.74, ih * 0.74, 1.0)
    art.parent = pivot
    art.data.materials.append(art_mat)

    add_child_box("FrameGlassPane", (iw, ih, 0.0012), (0, fh * 0.5, 0.0092), glass_mat, 0.0001)


def build_pen_tray(col, lamp_side="left"):
    """Carved solid walnut twin-groove tray (left empty for overlay pens)."""
    walnut = make_mahogany_mat("TrayWalnut", scale_vec=(1.2, 8.0, 1.0), base_a="#542815", base_b="#2b1207", coat=0.35)
    felt = make_leather_mat("TrayFelt", "#113222", "#0a2015", scale=320.0, strength=0.09, rough_min=0.78, rough_max=0.90)
    brass = make_metal_mat("TrayBrass", "#d4a842", metallic=1.0, rough=0.25)

    is_right = lamp_side == "right"
    tx, ty, tz = (0.264, -0.098, 0.0045) if is_right else (0.290, -0.064, 0.0045)
    rot = 2.5

    # Build solid tray with two sculpted flutes along Y
    nx, ny = 36, 12
    w, l, h = 0.052, 0.178, 0.011
    bm = bmesh.new()
    top_g = []
    bot_g = []
    for iy in range(ny + 1):
        py = -l / 2 + l * (iy / ny)
        row_t = []
        row_b = []
        for ix in range(nx + 1):
            px = -w / 2 + w * (ix / nx)
            pz = h
            if abs(py) < l / 2 - 0.010:
                for gx in (-0.0115, 0.0115):
                    dist = abs(px - gx)
                    if dist < 0.0078:
                        u = dist / 0.0078
                        pz -= 0.0052 * (1.0 - u * u)
            row_t.append(bm.verts.new((px, py, pz)))
            row_b.append(bm.verts.new((px, py, 0.0)))
        top_g.append(row_t)
        bot_g.append(row_b)

    for iy in range(ny):
        for ix in range(nx):
            f_t = bm.faces.new((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]))
            px_mid = -w / 2 + w * ((ix + 0.5) / nx)
            py_mid = -l / 2 + l * ((iy + 0.5) / ny)
            in_groove = abs(py_mid) < l / 2 - 0.011 and (abs(px_mid + 0.0115) < 0.0072 or abs(px_mid - 0.0115) < 0.0072)
            f_t.material_index = 1 if in_groove else 0
            f_b = bm.faces.new((bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1]))
            f_b.material_index = 0

    for ix in range(nx):
        bm.faces.new((bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1], top_g[0][ix])).material_index = 0
        bm.faces.new((top_g[ny][ix], top_g[ny][ix + 1], bot_g[ny][ix + 1], bot_g[ny][ix])).material_index = 0
    for iy in range(ny):
        bm.faces.new((bot_g[iy][nx], top_g[iy][nx], top_g[iy + 1][nx], bot_g[iy + 1][nx])).material_index = 0
        bm.faces.new((top_g[iy][0], bot_g[iy][0], bot_g[iy + 1][0], top_g[iy + 1][0])).material_index = 0

    bm.normal_update()
    mesh = bpy.data.meshes.new("WalnutPenTray")
    bm.to_mesh(mesh)
    bm.free()

    tray = bpy.data.objects.new("WalnutPenTray", mesh)
    link_obj(tray, col)
    tray.location = (tx, ty, tz)
    tray.rotation_euler = (0, 0, math.radians(rot))
    tray.data.materials.append(walnut)
    tray.data.materials.append(felt)
    set_smooth(tray, True)
    add_bevel(tray, 0.0012, 2)

    # Small brass end bands
    for py in (-l / 2 + 0.004, l / 2 - 0.004):
        b = make_box(f"TrayBrass_{py:+.3f}", (w - 0.004, 0.0022, 0.0008), (0, py, h + 0.0002), brass, col, 0.0001)
        b.parent = tray


def build_espresso_set(col, lamp_side="left"):
    """Bone-china saucer, espresso cup, crema liquid, and sterling silver spoon."""
    porcelain, _, p_bsdf, _ = new_mat("IvoryPorcelain")
    p_bsdf.inputs["Base Color"].default_value = srgb_to_linear("#f5f0e4")
    p_bsdf.inputs["Roughness"].default_value = 0.08
    p_bsdf.inputs["Subsurface Weight"].default_value = 0.14
    p_bsdf.inputs["Subsurface Scale"].default_value = 0.006
    p_bsdf.inputs["Coat Weight"].default_value = 0.85
    p_bsdf.inputs["Coat Roughness"].default_value = 0.03

    gold_rim = make_metal_mat("PorcelainGold", "#ddb452", metallic=1.0, rough=0.18)
    silver = make_metal_mat("SterlingSilver", "#e2e7ee", metallic=1.0, rough=0.14)

    # Espresso crema procedural shader: dark roasted heart + organic hazelnut crema ring + micro-foam grain
    crema_mat, nt, c_bsdf, _ = new_mat("EspressoCrema")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1320, 0)

    sep_xy = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_xy.location = (-1120, 220)
    nt.links.new(tc.outputs["Object"], sep_xy.inputs["Vector"])

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (-940, 220)
    nt.links.new(sep_xy.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep_xy.outputs["Y"], comb_xy.inputs["Y"])

    r_len = nt.nodes.new("ShaderNodeVectorMath")
    r_len.operation = "LENGTH"
    r_len.location = (-760, 220)
    nt.links.new(comb_xy.outputs["Vector"], r_len.inputs[0])

    r_norm = nt.nodes.new("ShaderNodeMath")
    r_norm.operation = "DIVIDE"
    r_norm.location = (-580, 220)
    r_norm.inputs[1].default_value = 0.0246
    nt.links.new(r_len.outputs["Value"], r_norm.inputs[0])

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.location = (-1060, -20)
    noise_macro.inputs["Scale"].default_value = 52.0
    noise_macro.inputs["Detail"].default_value = 5.0
    noise_macro.inputs["Roughness"].default_value = 0.58
    noise_macro.inputs["Distortion"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])

    noise_micro = nt.nodes.new("ShaderNodeTexNoise")
    noise_micro.location = (-1060, -280)
    noise_micro.inputs["Scale"].default_value = 240.0
    noise_micro.inputs["Detail"].default_value = 8.0
    noise_micro.inputs["Roughness"].default_value = 0.65
    noise_micro.inputs["Distortion"].default_value = 0.15
    nt.links.new(tc.outputs["Object"], noise_micro.inputs["Vector"])

    macro_sub = nt.nodes.new("ShaderNodeMath")
    macro_sub.operation = "SUBTRACT"
    macro_sub.location = (-840, -20)
    macro_sub.inputs[1].default_value = 0.5
    nt.links.new(noise_macro.outputs["Fac"], macro_sub.inputs[0])

    macro_amp = nt.nodes.new("ShaderNodeMath")
    macro_amp.operation = "MULTIPLY"
    macro_amp.location = (-680, -20)
    macro_amp.inputs[1].default_value = 0.40
    nt.links.new(macro_sub.outputs["Value"], macro_amp.inputs[0])

    micro_sub = nt.nodes.new("ShaderNodeMath")
    micro_sub.operation = "SUBTRACT"
    micro_sub.location = (-840, -220)
    micro_sub.inputs[1].default_value = 0.5
    nt.links.new(noise_micro.outputs["Fac"], micro_sub.inputs[0])

    micro_amp = nt.nodes.new("ShaderNodeMath")
    micro_amp.operation = "MULTIPLY"
    micro_amp.location = (-680, -220)
    micro_amp.inputs[1].default_value = 0.16
    nt.links.new(micro_sub.outputs["Value"], micro_amp.inputs[0])

    noise_sum = nt.nodes.new("ShaderNodeMath")
    noise_sum.operation = "ADD"
    noise_sum.location = (-500, -100)
    nt.links.new(macro_amp.outputs["Value"], noise_sum.inputs[0])
    nt.links.new(micro_amp.outputs["Value"], noise_sum.inputs[1])

    crema_mask = nt.nodes.new("ShaderNodeMath")
    crema_mask.operation = "ADD"
    crema_mask.use_clamp = True
    crema_mask.location = (-340, 120)
    nt.links.new(r_norm.outputs["Value"], crema_mask.inputs[0])
    nt.links.new(noise_sum.outputs["Value"], crema_mask.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-160, 180)
    ramp.color_ramp.interpolation = "EASE"
    c_e0 = ramp.color_ramp.elements[0]
    c_e1 = ramp.color_ramp.elements[1]
    c_e0.position = 0.0
    c_e0.color = srgb_to_linear("#1a0903")
    c_e1.position = 1.0
    c_e1.color = srgb_to_linear("#cc8846")
    c_m1 = ramp.color_ramp.elements.new(0.48)
    c_m1.color = srgb_to_linear("#2e1206")
    c_m2 = ramp.color_ramp.elements.new(0.72)
    c_m2.color = srgb_to_linear("#6a3312")
    c_m3 = ramp.color_ramp.elements.new(0.88)
    c_m3.color = srgb_to_linear("#a85f25")
    nt.links.new(crema_mask.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], c_bsdf.inputs["Base Color"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.location = (-160, -80)
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.35
    rough_map.inputs["From Max"].default_value = 0.90
    rough_map.inputs["To Min"].default_value = 0.30
    rough_map.inputs["To Max"].default_value = 0.56
    nt.links.new(crema_mask.outputs["Value"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], c_bsdf.inputs["Roughness"])

    foam_bump = nt.nodes.new("ShaderNodeBump")
    foam_bump.location = (-160, -300)
    foam_bump.inputs["Strength"].default_value = 0.06
    foam_bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(noise_micro.outputs["Fac"], foam_bump.inputs["Height"])
    nt.links.new(foam_bump.outputs["Normal"], c_bsdf.inputs["Normal"])

    c_bsdf.inputs["Specular IOR Level"].default_value = 0.24
    c_bsdf.inputs["Coat Weight"].default_value = 0.14
    c_bsdf.inputs["Coat Roughness"].default_value = 0.22

    is_right = lamp_side == "right"
    ex, ey, ez = (-0.312, 0.004, 0.0045) if is_right else (-0.310, -0.124, 0.0045)
    coffee_on_left = ex < 0.0
    pivot = bpy.data.objects.new("EspressoPivot", None)
    link_obj(pivot, col)
    pivot.location = (ex, ey, ez)

    def lathe_obj(name, profile, segs, mat, loc=(0, 0, 0)):
        bm = bmesh.new()
        rings = []
        for r, z in profile:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)
        for k in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((rings[k][i], rings[k][ni], rings[k + 1][ni], rings[k + 1][i]))
        bm.normal_update()
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        link_obj(o, col)
        o.location = loc
        o.parent = pivot
        o.data.materials.append(mat)
        set_smooth(o, True)
        return o

    # Saucer profile (outer r=0.048m, height 0.012m)
    saucer_prof = [
        (0.0005, 0.0012),
        (0.021, 0.0010),
        (0.027, 0.0018),
        (0.047, 0.0105),
        (0.048, 0.0112),
        (0.0465, 0.0115),
        (0.028, 0.0032),
        (0.022, 0.0028),
        (0.0005, 0.0026),
    ]
    lathe_obj("EspressoSaucer", saucer_prof, 64, porcelain)

    # Gold trim ring on saucer
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0455, minor_radius=0.0005, major_segments=64, minor_segments=10, location=(0, 0, 0.0112))
    s_gold = bpy.context.active_object
    s_gold.name = "SaucerGoldRim"
    link_obj(s_gold, col)
    s_gold.parent = pivot
    s_gold.data.materials.append(gold_rim)
    set_smooth(s_gold, True)

    # Cup profile (resting in saucer well z=0.0028, height 0.050m, rim r=0.028m)
    cup_prof = [
        (0.0005, 0.000),
        (0.017, 0.000),
        (0.022, 0.012),
        (0.0265, 0.032),
        (0.0285, 0.050),
        (0.0275, 0.0512),
        (0.0255, 0.050),
        (0.0225, 0.026),
        (0.0155, 0.006),
        (0.0005, 0.0045),
    ]
    lathe_obj("EspressoCup", cup_prof, 64, porcelain, loc=(0, 0, 0.0028))

    bpy.ops.mesh.primitive_torus_add(major_radius=0.0276, minor_radius=0.00055, major_segments=64, minor_segments=10, location=(0, 0, 0.0535))
    c_gold = bpy.context.active_object
    c_gold.name = "CupGoldRim"
    link_obj(c_gold, col)
    c_gold.parent = pivot
    c_gold.data.materials.append(gold_rim)
    set_smooth(c_gold, True)

    # Curved porcelain ear handle (+X side, angled nicely)
    h_curve = bpy.data.curves.new("CupHandleCurve", type="CURVE")
    h_curve.dimensions = "3D"
    h_curve.bevel_depth = 0.0028
    h_curve.bevel_resolution = 6
    hsp = h_curve.splines.new("BEZIER")
    hpts = [
        (0.026, 0.0, 0.044),
        (0.041, 0.0, 0.042),
        (0.040, 0.0, 0.025),
        (0.022, 0.0, 0.018),
    ]
    hsp.bezier_points.add(len(hpts) - 1)
    for i, p in enumerate(hpts):
        hsp.bezier_points[i].co = p
        hsp.bezier_points[i].handle_left_type = "AUTO"
        hsp.bezier_points[i].handle_right_type = "AUTO"
    handle_obj = bpy.data.objects.new("EspressoHandle", h_curve)
    link_obj(handle_obj, col)
    handle_obj.rotation_euler = (0, 0, math.radians(162.0 if coffee_on_left else 18.0))
    handle_obj.parent = pivot
    handle_obj.data.materials.append(porcelain)

    # Espresso liquid with subtle concave meniscus hugging inner porcelain wall (closed center — no pinhole)
    liquid_prof = [
        (0.0000, 0.0430),
        (0.0120, 0.0430),
        (0.0205, 0.04305),
        (0.0226, 0.04325),
        (0.0238, 0.04370),
        (0.02465, 0.04435),
        (0.02465, 0.0410),
        (0.0000, 0.0410),
    ]
    liq = lathe_obj("EspressoLiquid", liquid_prof, 64, crema_mat)
    bm_liq = bmesh.new()
    bm_liq.from_mesh(liq.data)
    bmesh.ops.remove_doubles(bm_liq, verts=bm_liq.verts, dist=0.0001)
    bm_liq.normal_update()
    bmesh.ops.recalc_face_normals(bm_liq, faces=bm_liq.faces)
    bm_liq.to_mesh(liq.data)
    bm_liq.free()

    # Sculpted 8.3 cm sterling silver demitasse spoon resting naturally on saucer crescent
    spoon_pivot = bpy.data.objects.new("SpoonPivot", None)
    link_obj(spoon_pivot, col)
    spoon_pivot.parent = pivot
    spoon_pivot.location = (0.0234, -0.0205, 0.0) if coffee_on_left else (-0.0234, -0.0205, 0.0)
    spoon_pivot.rotation_euler = (0.0, 0.0, math.radians(150.0 if coffee_on_left else 210.0))

    bm_sp = bmesh.new()
    stations = [
        (-0.038, 0.0012, 0.0114, 0.0000),
        (-0.034, 0.0046, 0.0114, 0.0014),
        (-0.028, 0.0066, 0.0108, 0.0022),
        (-0.022, 0.0044, 0.0105, 0.0013),
        (-0.016, 0.0020, 0.0106, 0.0002),
        (-0.006, 0.0014, 0.0110, -0.0001),
        (0.006,  0.0018, 0.0115, -0.0002),
        (0.018,  0.0025, 0.0120, -0.0003),
        (0.029,  0.0031, 0.0124, -0.0003),
        (0.038,  0.0036, 0.0128, -0.0003),
        (0.042,  0.0026, 0.0130, -0.0001),
        (0.045,  0.0010, 0.0131, 0.0000),
    ]
    nu = 9
    bank_slope = -0.22 if coffee_on_left else 0.22
    sp_grid = []
    for s_pos, half_w, z_base, dish in stations:
        row = []
        for iu in range(nu):
            u = -1.0 + 2.0 * (iu / (nu - 1))
            w_val = u * half_w
            z_off = -dish * (1.0 - u * u) + bank_slope * w_val
            row.append(bm_sp.verts.new((w_val, s_pos, z_base + z_off)))
        sp_grid.append(row)
    for is_i in range(len(stations) - 1):
        for iu in range(nu - 1):
            bm_sp.faces.new((
                sp_grid[is_i][iu],
                sp_grid[is_i][iu + 1],
                sp_grid[is_i + 1][iu + 1],
                sp_grid[is_i + 1][iu],
            ))
    bm_sp.normal_update()
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    sp_mesh = bpy.data.meshes.new("EspressoSpoonMesh")
    bm_sp.to_mesh(sp_mesh)
    bm_sp.free()
    spoon_obj = bpy.data.objects.new("EspressoSpoon", sp_mesh)
    link_obj(spoon_obj, col)
    spoon_obj.parent = spoon_pivot
    spoon_obj.data.materials.append(silver)
    set_smooth(spoon_obj, True)
    sp_solid = spoon_obj.modifiers.new("Solidify", "SOLIDIFY")
    sp_solid.thickness = 0.0012
    sp_solid.offset = 0.0
    add_subsurf(spoon_obj, levels=2)


def setup_lighting(col, dark_mode=False, lamp_side="left"):
    # Remove old lights in col
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # Keep identical room lighting orientation between Lewa and Prawa for true 1:1 comparison
    sx = 1.0

    world = bpy.context.scene.world
    wn = world.node_tree.nodes
    bg = wn.get("Background")
    if bg:
        if dark_mode:
            bg.inputs["Color"].default_value = srgb_to_linear("#0e131c")
            bg.inputs["Strength"].default_value = 0.22
        else:
            bg.inputs["Color"].default_value = srgb_to_linear("#dfe4ea")
            bg.inputs["Strength"].default_value = 0.45

    if dark_mode:
        # Cool moonlight fill from opposite upper window + Banker lamp warm tungsten bulb is main key!
        key_data = bpy.data.lights.new("MoonWindow", type="AREA")
        key_data.size = 0.85
        key_data.color = srgb_to_linear("#9bb8e8")[:3]
        key_data.energy = 8.0
        key = bpy.data.objects.new("MoonWindow", key_data)
        link_obj(key, col)
        key.location = (0.70 * sx, 0.40, 0.92)
        look_at(key, (0.0, 0.0, 0.02))

        fill_data = bpy.data.lights.new("DeskAmbientBounce", type="AREA")
        fill_data.size = 1.2
        fill_data.color = srgb_to_linear("#ffd49a")[:3]
        fill_data.energy = 8.5
        fill = bpy.data.objects.new("DeskAmbientBounce", fill_data)
        link_obj(fill, col)
        fill.location = (-0.15 * sx, -0.32, 0.72)
        look_at(fill, (0.08 * sx, 0.0, 0.02))
    else:
        # Soft sunlit window from opposite upper corner + gentle cool skylight fill + warm desk lamp accent
        key_data = bpy.data.lights.new("WindowKey", type="AREA")
        key_data.shape = "RECTANGLE"
        key_data.size = 0.85
        key_data.size_y = 0.65
        key_data.color = srgb_to_linear("#fff4e4")[:3]
        key_data.energy = 52.0
        key = bpy.data.objects.new("WindowKey", key_data)
        link_obj(key, col)
        key.location = (0.58 * sx, 0.34, 0.88)
        look_at(key, (-0.02 * sx, 0.0, 0.02))

        fill_data = bpy.data.lights.new("CoolSkyFill", type="AREA")
        fill_data.size = 1.15
        fill_data.color = srgb_to_linear("#d6e4f5")[:3]
        fill_data.energy = 16.0
        fill = bpy.data.objects.new("CoolSkyFill", fill_data)
        link_obj(fill, col)
        fill.location = (-0.52 * sx, -0.28, 0.78)
        look_at(fill, (0.02 * sx, 0.0, 0.02))


def setup_main_camera(scene, col):
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = CAM_LENS_MM
    cam_data.sensor_width = CAM_SENSOR_MM
    cam_data.clip_start = 0.05
    cam_data.clip_end = 10.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = (CAM_LOC - Vector((0.11, 0.005, 0.025))).length
    cam_data.dof.aperture_fstop = 9.0

    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    link_obj(cam_obj, col)
    cam_obj.location = CAM_LOC
    look_at(cam_obj, CAM_TARGET)
    scene.camera = cam_obj
    return cam_obj


# ---------------------------------------------------------------------------
# Separate Studio Tool Builders (Rendered Ortho Transparent WEBPs)
# ---------------------------------------------------------------------------

def build_tool_exec_pencil(col):
    wood_dark = make_mahogany_mat("PencilWalnut", scale_vec=(1.0, 12.0, 1.0), base_a="#3c1b0e", base_b="#1e0b05", coat=0.55)
    cedar = make_mahogany_mat("CedarCone", scale_vec=(3.0, 3.0, 8.0), base_a="#d7a872", base_b="#be8951", coat=0.05)
    graphite = make_metal_mat("GraphiteLead", "#202329", metallic=0.15, rough=0.38)
    brass = make_metal_mat("PencilBrass", "#d4a842", metallic=1.0, rough=0.22)
    eraser_cap = make_leather_mat("PencilEraserCap", "#c97b74", "#b3625b", scale=320.0, strength=0.05, rough_min=0.74, rough_max=0.84)

    # Tip at local (0, 0, 0), shaft grows up +Y to +0.172m!
    objs = []
    # Graphite lead tip: Y = 0.0 .. 0.0055
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.0, radius2=0.0012, depth=0.0055, location=(0, 0.00275, 0))
    lead = bpy.context.active_object
    lead.name = "ToolPencilLead"
    lead.rotation_euler = (math.radians(-90), 0, 0)
    lead.data.materials.append(graphite)
    objs.append(lead)

    # Shaved cedar cone: Y = 0.0055 .. 0.022 (crisp hexagonal facets rotated 18 deg)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.0012, radius2=0.0040, depth=0.0165, location=(0, 0.01375, 0))
    cone = bpy.context.active_object
    cone.name = "ToolPencilCone"
    cone.rotation_euler = (math.radians(-90), math.radians(18), 0)
    cone.data.materials.append(cedar)
    set_smooth(cone, False)
    objs.append(cone)

    # Hexagonal walnut barrel: Y = 0.022 .. 0.152 (flat-shaded facets for clear 3D reads)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0040, depth=0.130, location=(0, 0.087, 0))
    shaft = bpy.context.active_object
    shaft.name = "ToolPencilShaft"
    shaft.rotation_euler = (math.radians(-90), math.radians(18), 0)
    shaft.data.materials.append(wood_dark)
    set_smooth(shaft, False)
    add_bevel(shaft, 0.00022, 1)
    objs.append(shaft)

    # Slim brass collar ring below ferrule: Y = 0.147
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0041, minor_radius=0.00035, major_segments=32, minor_segments=8, location=(0, 0.147, 0))
    collar_ring = bpy.context.active_object
    collar_ring.name = "ToolPencilCollarRing"
    collar_ring.rotation_euler = (math.radians(90), 0, 0)
    collar_ring.data.materials.append(brass)
    set_smooth(collar_ring, True)
    objs.append(collar_ring)

    # Ribbed brass ferrule: Y = 0.152 .. 0.165
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0041, depth=0.013, location=(0, 0.1585, 0))
    ferr = bpy.context.active_object
    ferr.name = "ToolPencilFerrule"
    ferr.rotation_euler = (math.radians(-90), 0, 0)
    ferr.data.materials.append(brass)
    set_smooth(ferr, True)
    objs.append(ferr)

    for ry in (0.155, 0.1585, 0.162):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0041, minor_radius=0.0004, major_segments=32, minor_segments=8, location=(0, ry, 0))
        rib = bpy.context.active_object
        rib.rotation_euler = (math.radians(90), 0, 0)
        rib.data.materials.append(brass)
        objs.append(rib)

    # Vintage muted rose-terracotta rubber eraser nub: Y = 0.165 .. 0.176
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0038, depth=0.011, location=(0, 0.1705, 0))
    er = bpy.context.active_object
    er.name = "ToolPencilEraserNub"
    er.rotation_euler = (math.radians(-90), 0, 0)
    er.data.materials.append(eraser_cap)
    add_bevel(er, 0.0014, 3)
    objs.append(er)

    for o in objs:
        link_obj(o, col)
    return objs


def build_tool_fountain_pen(col, prefix, body_hex):
    lacquer = make_glossy_lacquer_mat(f"{prefix}Lacquer", body_hex, rough=0.10)
    section_mat = make_glossy_lacquer_mat(f"{prefix}Grip", "#13161b", rough=0.22)
    gold = make_metal_mat(f"{prefix}Gold", "#e0b858", metallic=1.0, rough=0.16, aniso=0.2)
    silver_tip = make_metal_mat(f"{prefix}IridiumTip", "#d8dfe8", metallic=1.0, rough=0.12)
    slit_mat = make_glossy_lacquer_mat(f"{prefix}Slit", "#0b0c0f", rough=0.5)

    # Tip at (0, 0, 0); body rises +Y up to ~0.146m
    objs = []

    # Sculpted triangular flat gold nib: Y = 0.0 .. 0.019
    bm = bmesh.new()
    v_tip = bm.verts.new((0.0, 0.0, 0.0))
    v_sl = bm.verts.new((-0.0034, 0.011, 0.0004))
    v_sr = bm.verts.new((0.0034, 0.011, 0.0004))
    v_bl = bm.verts.new((-0.0028, 0.019, 0.0008))
    v_br = bm.verts.new((0.0028, 0.019, 0.0008))
    v_mid = bm.verts.new((0.0, 0.011, 0.0014))
    bm.faces.new((v_tip, v_sl, v_mid))
    bm.faces.new((v_tip, v_mid, v_sr))
    bm.faces.new((v_sl, v_bl, v_mid))
    bm.faces.new((v_mid, v_br, v_sr))
    bm.faces.new((v_bl, v_br, v_mid))
    bm.normal_update()
    nib_m = bpy.data.meshes.new(f"{prefix}Nib")
    bm.to_mesh(nib_m)
    bm.free()
    nib = bpy.data.objects.new(f"{prefix}Nib", nib_m)
    nib.data.materials.append(gold)
    set_smooth(nib, True)
    solid = nib.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.0008
    objs.append(nib)

    # Nib iridium sphere & breather slit
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.00075, location=(0, 0.0006, 0.0004))
    tip_pt = bpy.context.active_object
    tip_pt.data.materials.append(silver_tip)
    objs.append(tip_pt)

    slit = make_box(f"{prefix}Slit", (0.0004, 0.0095, 0.0012), (0, 0.006, 0.0012), slit_mat, col, 0.0)
    objs.append(slit)

    # Nib black grip section + tapered collar: Y = 0.018 .. 0.038
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.0036, radius2=0.0052, depth=0.020, location=(0, 0.028, 0))
    grip = bpy.context.active_object
    grip.rotation_euler = (math.radians(-90), 0, 0)
    grip.data.materials.append(section_mat)
    set_smooth(grip, True)
    objs.append(grip)

    # Twin gold grip/barrel trim rings
    for ry, r in [(0.020, 0.0039), (0.038, 0.0056), (0.041, 0.0057), (0.122, 0.0053)]:
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.0006, major_segments=32, minor_segments=10, location=(0, ry, 0))
        ring = bpy.context.active_object
        ring.rotation_euler = (math.radians(90), 0, 0)
        ring.data.materials.append(gold)
        objs.append(ring)

    # Cigar-tapered fountain pen barrel: Y = 0.038 .. 0.146 (extra smooth dome profile)
    bm = bmesh.new()
    segs = 44
    prof = [
        (0.0052, 0.038),
        (0.0059, 0.056),
        (0.0060, 0.088),
        (0.0056, 0.118),
        (0.0051, 0.132),
        (0.0044, 0.138),
        (0.0036, 0.142),
        (0.0026, 0.1445),
        (0.0014, 0.1460),
        (0.0001, 0.1465),
    ]
    rings = []
    for r, py in prof:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), py, r * math.sin(a))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((rings[k][i], rings[k + 1][i], rings[k + 1][ni], rings[k][ni]))
    bm.normal_update()
    bar_m = bpy.data.meshes.new(f"{prefix}Barrel")
    bm.to_mesh(bar_m)
    bm.free()
    bar = bpy.data.objects.new(f"{prefix}Barrel", bar_m)
    bar.data.materials.append(lacquer)
    set_smooth(bar, True)
    objs.append(bar)

    # Gold clip along upper-right barrel shoulder (Y = 0.098 .. 0.140)
    clip = make_box(f"{prefix}Clip", (0.0022, 0.040, 0.0014), (0, 0.118, 0.0062), gold, col, 0.0004, 2)
    objs.append(clip)

    for o in objs:
        link_obj(o, col)
    return objs


def build_tool_office_eraser(col):
    vinyl = make_leather_mat("VinylWhite", "#f6f5f0", "#e6e4db", scale=420.0, strength=0.05, rough_min=0.58, rough_max=0.68)
    sleeve = make_glossy_lacquer_mat("BurgundySleeve", "#681924", rough=0.36)
    gold = make_metal_mat("EraserGoldBand", "#d8b052", metallic=1.0, rough=0.25)

    # Authentic 54 x 23 x 11.5 mm vinyl block resting on Z = 0..0.0115 with subtle worn working chamfer on -X
    bw, bd, bh = 0.054, 0.023, 0.0115
    hx, hy = bw * 0.5, bd * 0.5
    bm = bmesh.new()
    v_b0 = bm.verts.new((-hx, -hy, 0.0))
    v_b1 = bm.verts.new((hx, -hy, 0.0))
    v_b2 = bm.verts.new((hx, hy, 0.0))
    v_b3 = bm.verts.new((-hx, hy, 0.0))
    v_t0 = bm.verts.new((-hx + 0.0034, -hy, bh - 0.0026))
    v_t1 = bm.verts.new((hx, -hy, bh))
    v_t2 = bm.verts.new((hx, hy, bh))
    v_t3 = bm.verts.new((-hx + 0.0034, hy, bh - 0.0026))
    v_l0 = bm.verts.new((-hx, -hy, bh - 0.0054))
    v_l3 = bm.verts.new((-hx, hy, bh - 0.0054))
    bm.faces.new((v_b0, v_b3, v_b2, v_b1))
    bm.faces.new((v_t0, v_t1, v_t2, v_t3))
    bm.faces.new((v_l0, v_t0, v_t3, v_l3))
    bm.faces.new((v_b0, v_l0, v_l3, v_b3))
    bm.faces.new((v_b1, v_b2, v_t2, v_t1))
    bm.faces.new((v_b0, v_b1, v_t1, v_t0, v_l0))
    bm.faces.new((v_b2, v_b3, v_l3, v_t3, v_t2))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    body_m = bpy.data.meshes.new("ToolEraserBodyMesh")
    bm.to_mesh(body_m)
    bm.free()
    body_obj = bpy.data.objects.new("ToolEraserBody", body_m)
    link_obj(body_obj, col)
    body_obj.data.materials.append(vinyl)
    set_smooth(body_obj, False)
    add_bevel(body_obj, 0.0012, 3)

    def make_open_sleeve(name, x0, x1, oy, oz0, oz1, wall, mat, bevel_w):
        iy = oy - wall
        iz0 = oz0 + wall
        iz1 = oz1 - wall
        bm_s = bmesh.new()
        outer_0 = [bm_s.verts.new((x0, -oy, oz0)), bm_s.verts.new((x0, oy, oz0)), bm_s.verts.new((x0, oy, oz1)), bm_s.verts.new((x0, -oy, oz1))]
        outer_1 = [bm_s.verts.new((x1, -oy, oz0)), bm_s.verts.new((x1, oy, oz0)), bm_s.verts.new((x1, oy, oz1)), bm_s.verts.new((x1, -oy, oz1))]
        inner_0 = [bm_s.verts.new((x0, -iy, iz0)), bm_s.verts.new((x0, iy, iz0)), bm_s.verts.new((x0, iy, iz1)), bm_s.verts.new((x0, -iy, iz1))]
        inner_1 = [bm_s.verts.new((x1, -iy, iz0)), bm_s.verts.new((x1, iy, iz0)), bm_s.verts.new((x1, iy, iz1)), bm_s.verts.new((x1, -iy, iz1))]
        for k in range(4):
            nk = (k + 1) % 4
            bm_s.faces.new((outer_0[k], outer_1[k], outer_1[nk], outer_0[nk]))
            bm_s.faces.new((inner_0[nk], inner_1[nk], inner_1[k], inner_0[k]))
            bm_s.faces.new((outer_0[nk], outer_0[k], inner_0[k], inner_0[nk]))
            bm_s.faces.new((outer_1[k], outer_1[nk], inner_1[nk], inner_1[k]))
        bm_s.normal_update()
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        m_s = bpy.data.meshes.new(name + "Mesh")
        bm_s.to_mesh(m_s)
        bm_s.free()
        o_s = bpy.data.objects.new(name, m_s)
        link_obj(o_s, col)
        o_s.data.materials.append(mat)
        set_smooth(o_s, False)
        if bevel_w > 0:
            add_bevel(o_s, bevel_w, 2)
        return o_s

    sleeve_obj = make_open_sleeve("ToolEraserSleeve", -0.009, 0.020, 0.0124, -0.0007, 0.0123, 0.0010, sleeve, 0.00045)
    band_obj = make_open_sleeve("ToolEraserBand", -0.0060, -0.0034, 0.0127, -0.0010, 0.0126, 0.0005, gold, 0.00015)
    band_thin = make_open_sleeve("ToolEraserBandThin", -0.0020, -0.0011, 0.01265, -0.00095, 0.01255, 0.00045, gold, 0.0001)
    return [body_obj, sleeve_obj, band_obj, band_thin]


def setup_tool_camera(scene, col, span_y, center_y, cam_offset=(0.0, 0.0, 0.45), target_z=0.0, align_world_y=False):
    cam_data = bpy.data.cameras.new("ToolOrthoCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "VERTICAL"
    cam_data.ortho_scale = span_y

    cam = bpy.data.objects.new("ToolOrthoCam", cam_data)
    link_obj(cam, col)
    cam_loc = Vector((cam_offset[0], center_y + cam_offset[1], cam_offset[2]))
    target_pt = Vector((0.0, center_y, target_z))
    cam.location = cam_loc
    if align_world_y:
        z_axis = (cam_loc - target_pt).normalized()
        y_hint = Vector((0.0, 1.0, 0.0))
        x_axis = y_hint.cross(z_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        cam.rotation_euler = Matrix((x_axis, y_axis, z_axis)).transposed().to_euler()
    elif abs(cam_offset[0]) > 1e-5 or abs(cam_offset[1]) > 1e-5:
        look_at(cam, target_pt)
    else:
        cam.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera = cam
    return cam


def render_tool_sprite(scene, col, out_path, width, height, span_y, center_y, build_fn, cam_offset=(0.0, 0.0, 0.45), target_z=0.0, align_world_y=False):
    # Clear existing tool collection objects
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    build_fn(col)
    setup_tool_camera(scene, col, span_y, center_y, cam_offset=cam_offset, target_z=target_z, align_world_y=align_world_y)

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.quality = 94
    scene.cycles.samples = TOOL_SAMPLES
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)


def project_uv(scene, cam, pt):
    co = world_to_camera_view(scene, cam, Vector(pt))
    return [round(float(co.x), 6), round(float(1.0 - co.y), 6)]


def export_scene_meta(scene, cam_obj, lamp_side="left", out_path=None):
    """Export exact camera-projected scene-meta JSON for the given lamp_side ('left' or 'right')."""
    lp = LEFT_PANE_RECT
    rp = RIGHT_PANE_RECT
    left_corners = [
        project_uv(scene, cam_obj, (lp["x0"], lp["y1"], lp["z"])),  # TL
        project_uv(scene, cam_obj, (lp["x1"], lp["y1"], lp["z"])),  # TR
        project_uv(scene, cam_obj, (lp["x1"], lp["y0"], lp["z"])),  # BR
        project_uv(scene, cam_obj, (lp["x0"], lp["y0"], lp["z"])),  # BL
    ]
    right_corners = [
        project_uv(scene, cam_obj, (rp["x0"], rp["y1"], rp["z"])),  # TL
        project_uv(scene, cam_obj, (rp["x1"], rp["y1"], rp["z"])),  # TR
        project_uv(scene, cam_obj, (rp["x1"], rp["y0"], rp["z"])),  # BR
        project_uv(scene, cam_obj, (rp["x0"], rp["y0"], rp["z"])),  # BL
    ]

    # Compute resting poses for the 4 movable tools on the desk / inside the walnut tray
    def tool_meta_entry(sprite_name, tip_world, tail_world, w, h, ax, ay):
        tip_uv = project_uv(scene, cam_obj, tip_world)
        tail_uv = project_uv(scene, cam_obj, tail_world)
        dx_px = (tail_uv[0] - tip_uv[0]) * RENDER_W
        dy_px = (tail_uv[1] - tip_uv[1]) * RENDER_H
        length_px = math.hypot(dx_px, dy_px)
        angle_deg = math.degrees(math.atan2(dx_px, -dy_px))
        return {
            "sprite": f"/assets/scenes/attorney/{sprite_name}?v=1",
            "tipU": tip_uv[0],
            "tipV": tip_uv[1],
            "tailU": tail_uv[0],
            "tailV": tail_uv[1],
            "angleDeg": round(angle_deg, 2),
            "lengthPx": round(length_px, 2),
            "spriteW": w,
            "spriteH": h,
            "tipAnchorX": ax,
            "tipAnchorY": ay,
        }

    # Exact coordinates inside the blotter & walnut tray grooves
    z_blotter = 0.0085
    z_tray_groove = 0.0145
    if lamp_side == "right":
        tools_meta = {
            "exec-pencil": tool_meta_entry(
                "tool-exec-pencil.webp",
                (-0.240, -0.146, z_blotter),
                (-0.246, 0.024, z_blotter),
                120,
                760,
                0.50,
                0.96,
            ),
            "fountain-pen": tool_meta_entry(
                "tool-fountain-pen.webp",
                (0.256, -0.170, z_tray_groove),
                (0.249, -0.024, z_tray_groove),
                120,
                720,
                0.50,
                0.96,
            ),
            "burgundy-pen": tool_meta_entry(
                "tool-burgundy-pen.webp",
                (0.279, -0.170, z_tray_groove),
                (0.272, -0.024, z_tray_groove),
                120,
                720,
                0.50,
                0.96,
            ),
        }
    else:
        tools_meta = {
            "exec-pencil": tool_meta_entry(
                "tool-exec-pencil.webp",
                (-0.245, -0.126, z_blotter),
                (-0.249, 0.044, z_blotter),
                120,
                760,
                0.50,
                0.96,
            ),
            "fountain-pen": tool_meta_entry(
                "tool-fountain-pen.webp",
                (0.282, -0.136, z_tray_groove),
                (0.275, 0.010, z_tray_groove),
                120,
                720,
                0.50,
                0.96,
            ),
            "burgundy-pen": tool_meta_entry(
                "tool-burgundy-pen.webp",
                (0.305, -0.136, z_tray_groove),
                (0.298, 0.010, z_tray_groove),
                120,
                720,
                0.50,
                0.96,
            ),
        }

    meta = {
        "id": "attorney",
        "width": RENDER_W,
        "height": RENDER_H,
        "safeBox": {"uMin": 0.04, "uMax": 0.96, "vMin": 0.04, "vMax": 0.96},
        "leftPane": {
            "logicalWidth": LEFT_LOGICAL_W,
            "logicalHeight": LEFT_LOGICAL_H,
            "corners": left_corners,
        },
        "rightPane": {
            "logicalWidth": RIGHT_LOGICAL_W,
            "logicalHeight": RIGHT_LOGICAL_H,
            "corners": right_corners,
        },
        "tools": tools_meta,
    }

    if out_path is None:
        fname = "scene-meta-right.json" if lamp_side == "right" else "scene-meta.json"
        out_path = os.path.join(OUT_DIR, fname)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return out_path


def parse_args():
    argv = []
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1 :]
    parser = argparse.ArgumentParser()
    parser.add_argument("--meta-only", action="store_true", help="Only export scene-meta.json and exit")
    return parser.parse_args(argv)


def main():
    args = parse_args()
    scene = reset_scene()

    desk_col = get_or_create_collection("DeskScene")
    folio_col = get_or_create_collection("FolioDarkSwap")
    lamp_col = get_or_create_collection("LampGroup")
    light_col = get_or_create_collection("Lighting")
    cam_col = get_or_create_collection("MainCam")
    tools_col = get_or_create_collection("ToolsStudio")
    tools_col.hide_render = True

    build_desk_and_blotter(desk_col)
    build_photo_frame(desk_col)
    build_pen_tray(desk_col)
    build_espresso_set(desk_col)
    cam_obj = setup_main_camera(scene, cam_col)

    if not args.meta_only:
        # 1. Light Mode Hero Render
        build_open_folio(folio_col, dark_mode=False)
        build_banker_lamp(lamp_col, dark_mode=False)
        setup_lighting(light_col, dark_mode=False)

        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        scene.cycles.samples = HERO_SAMPLES
        light_path = os.path.join(OUT_DIR, "scene-light.webp")
        scene.render.filepath = light_path
        bpy.ops.render.render(write_still=True)

        # Preview thumbnail (440x258) straight from Light Mode scene
        scene.render.resolution_x = PREVIEW_W
        scene.render.resolution_y = PREVIEW_H
        scene.cycles.samples = 48
        scene.render.filepath = os.path.join(OUT_DIR, "preview.webp")
        bpy.ops.render.render(write_still=True)

        # Restore full hero resolution before Dark Mode render
        scene.render.resolution_x = RENDER_W
        scene.render.resolution_y = RENDER_H
        scene.cycles.samples = HERO_SAMPLES

        # 2. Dark Mode Hero Render (Banker's Lamp ON + Dark Evening Ledger)
        for col_clear in (folio_col, lamp_col):
            for o in list(col_clear.objects):
                bpy.data.objects.remove(o, do_unlink=True)
        build_open_folio(folio_col, dark_mode=True)
        build_banker_lamp(lamp_col, dark_mode=True)
        setup_lighting(light_col, dark_mode=True)
        scene.render.filepath = os.path.join(OUT_DIR, "scene-dark.webp")
        bpy.ops.render.render(write_still=True)
    else:
        build_open_folio(folio_col, dark_mode=False)
        build_banker_lamp(lamp_col, dark_mode=False)

    # Diagnostic UV check for standing PhotoFrame & Banker's Lamp bounds
    bpy.context.view_layer.update()
    for label, names in (
        ("PHOTO_FRAME_UV_BOUNDS", ("FrameMoulding", "FrameEaselLeg")),
        ("BANKER_LAMP_UV_BOUNDS", ("BankerBase", "EmeraldGlassShade", "ShadeFinial_L", "ShadeFinial_R", "ChainAcorn")),
    ):
        u_vals, v_vals = [], []
        for obj_name in names:
            obj = bpy.data.objects.get(obj_name)
            if obj and obj.type == "MESH":
                mw = obj.matrix_world
                for v in obj.data.vertices:
                    uv = project_uv(scene, cam_obj, mw @ v.co)
                    u_vals.append(uv[0])
                    v_vals.append(uv[1])
        if u_vals:
            print(
                f"{label} uMin={min(u_vals):.4f} uMax={max(u_vals):.4f} "
                f"vMin={min(v_vals):.4f} vMax={max(v_vals):.4f}"
            )

    # 3. Export exact camera-projected scene-meta.json before switching to ortho tool camera
    export_scene_meta(scene, cam_obj, lamp_side="left")

    if args.meta_only:
        print("BLENDER_ATTORNEY_META_ONLY", OUT_DIR)
        return

    # 4. Studio Transparent Tool Sprites
    for c in (desk_col, folio_col, lamp_col):
        c.hide_render = True
    tools_col.hide_render = False

    # Bright clean studio top-right lighting for tool sprites
    setup_lighting(light_col, dark_mode=False)

    # Pencil (120x760 -> span_y = 0.188m, center_y = 0.0865 -> tip at Y=0 maps to V = 0.96)
    render_tool_sprite(
        scene, tools_col, os.path.join(OUT_DIR, "tool-exec-pencil.webp"),
        120, 760, 0.188, 0.0865, build_tool_exec_pencil
    )
    # Navy fountain pen (120x720 -> span_y = 0.160m, center_y = 0.0736 -> tip at Y=0 maps to V = 0.96)
    render_tool_sprite(
        scene, tools_col, os.path.join(OUT_DIR, "tool-fountain-pen.webp"),
        120, 720, 0.160, 0.0736, lambda c: build_tool_fountain_pen(c, "Navy", "#0f1d38")
    )
    # Burgundy fountain pen (120x720)
    render_tool_sprite(
        scene, tools_col, os.path.join(OUT_DIR, "tool-burgundy-pen.webp"),
        120, 720, 0.160, 0.0736, lambda c: build_tool_fountain_pen(c, "Burg", "#520f1a")
    )
    # 3D vinyl office eraser rendered from exact MainCamera desk-parallax ray (zero roll skew)
    render_tool_sprite(
        scene, tools_col, os.path.join(OUT_DIR, "tool-office-eraser.webp"),
        340, 180, 0.038, 0.0, build_tool_office_eraser,
        cam_offset=(0.152, -0.058, 0.420), target_z=0.0058, align_world_y=True
    )

    print("BLENDER_ATTORNEY_COMPLETE", OUT_DIR)


if __name__ == "__main__":
    main()
