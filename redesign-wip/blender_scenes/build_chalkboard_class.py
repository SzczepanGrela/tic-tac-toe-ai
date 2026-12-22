"""
Build and render Scene #3 v3: Polska szkoła — tablica tryptyk i kreda (chalkboard-class)
in Blender 4.5 LTS Cycles using the UNIFIED Gouache + Soft Sepia Ink pipeline matching
attorney-office and tablet-desk.

Key v3 upgrades:
  - Unified painterly gouache shader pass (no glossy CGI clearcoat, brushed satin metals)
  - Identical physical wall, oil lamperia & green tryptyk colors in Light AND Dark mode
    (Dark mode achieved purely via warm fluorescent lamp + dim cool moonlight)
  - Blank 3D corkboard notices & chalk-box front + projected corners in scene-meta.json
    for live localized PL/EN mix-blend-mode: multiply overlays
  - Ergonomic Polish school drawer cabinets (horizontal bow pull handles + keyhole lock)
  - Rebuilt authentic high-mounted Polish school bell (left column, z=2.085, cable gland,
    stepped ABS housing, shallow brushed-nickel gong with air gap, oval striker paddle)
  - Symmetric right-column UTC wall clock (x=1.135, aligned over globe & drawer cabinet)

Prerequisites:
  python3 generate_chalkboard_textures.py

Outputs into ../ttt-redesign-preview/assets/scenes/chalkboard/:
  - gouache-light.webp (2560x1500)
  - gouache-dark.webp  (2560x1500)
  - gouache-preview.webp (440x258)
  - tool-gouache-{white-chalk,blue-chalk,coral-chalk,chalk-sponge}.webp (RGBA)
  - scene-meta.json (includes live UTC clock + localized notice projections)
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
TEX_DIR = os.path.join(SCRIPT_DIR, "textures_chalkboard")
OUT_DIR = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "ttt-redesign-preview", "assets", "scenes", "chalkboard")
)
CROP_DIR = os.path.join(SCRIPT_DIR, "chalkboard_crops")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(CROP_DIR, exist_ok=True)

RENDER_W = 2560
RENDER_H = 1500
PREVIEW_W = 440
PREVIEW_H = 258
HERO_SAMPLES = 64
TOOL_SAMPLES = 48

# Wall elevation camera (visible wall at Y=0: X in [-1.42, +1.42], Z in [0.61, 2.27])
CAM_LOC = Vector((0.0, -3.55, 1.44))
CAM_TARGET = Vector((0.0, 0.0, 1.44))
CAM_LENS_MM = 45.0
CAM_SENSOR_MM = 36.0

# Logical frontend overlay panes — isotropic 1:1 Polish tryptyk wings (ratio 0.7206)
LEFT_LOGICAL_W = 490
LEFT_LOGICAL_H = 680
RIGHT_LOGICAL_W = 490
RIGHT_LOGICAL_H = 680

# Closed Polish green ceramic tryptyk chalkboard (158 x 107 cm outer frame)
BOARD_X0 = -0.790
BOARD_X1 = 0.790
BOARD_Z0 = 0.970
BOARD_Z1 = 2.040
BOARD_SURF_Y = -0.0440
PANE_Y = -0.0445

LEFT_PANE_RECT = {
    "x0": -0.752,
    "x1": -0.024,
    "z0": 1.005,
    "z1": 2.015,
    "y": PANE_Y,
}
RIGHT_PANE_RECT = {
    "x0": 0.024,
    "x1": 0.752,
    "z0": 1.005,
    "z1": 2.015,
    "y": PANE_Y,
}

# Wall & Polish oil-painted lamperia (strictly below chalk trough bottom at z=0.925)
LAMPERIA_Z = 0.890
TROUGH_FLOOR_TOP_Z = 0.933
CABINET_TOP_Z = 0.890

# Symmetric right-column UTC wall clock (aligned above right drawer cabinet & globe at x=1.135)
CLOCK_X = 1.135
CLOCK_Z = 1.660
CLOCK_OUTER_R = 0.145
CLOCK_DIAL_R = 0.128
CLOCK_DIAL_Y = -0.018

# Left-column corkboard (shifted slightly down to give clean room for high-mounted school bell)
CORK_X0, CORK_X1 = -1.360, -0.880
CORK_Z0, CORK_Z1 = 1.330, 1.900

# High-mounted authentic Polish school bell (upper-left architectural bay, out of reach, clear of toolbar)
BELL_X = -1.120
BELL_Z = 2.095

# Freestyle exclusions: flat walls/boards/papers, globe texture sphere, organic foliage, tiny fasteners.
# Bell dome, tryptyk frame, cabinets, drawer reveals, corkboard frame, ceramic pot, clock bezel,
# and globe base/meridian RECEIVE soft sepia gouache contours!
EXCLUDE_EXACT = {
    "WallPlaster",
    "WallLamperia",
    "LamperiaStripe",
    "LamperiaTrim",
    "BoardBackPanel",
    "BoardSurfaceL",
    "BoardSurfaceR",
    "CorkSurface",
    "ClockDial",
    "ClockGlass",
    "ClockPivotPin",
    "LampDiffuser",
    "EarthGlobeSphere",
    "PotSoil",
    "ChalkBoxFront",
    "BellScrewHead",
    "BellScrewSlotH",
    "BellScrewSlotV",
    "BellStarWasher",
    "BellStrikerRod",
    "BellStrikerPaddle",
    "CabGapTop_L",
    "CabGapMid_L",
    "CabGapTop_R",
    "CabGapMid_R",
}
EXCLUDE_PREFIXES = (
    "SansevieriaLeaf_",
    "Notice_",
    "PushPin_",
    "BoxChalk_",
    "HingeScrew_",
    "CornerCap_",
    "RubberBumper_",
    "BellScrew_",
    "CabPullPost_",
)


# ---------------------------------------------------------------------------
# Scene & Helper Utilities
# ---------------------------------------------------------------------------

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
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.18

    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 92
    scene.render.image_settings.color_mode = "RGB"

    world = bpy.data.worlds.new("PolishClassWorld")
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


def clear_col(col):
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def purge_unused_materials():
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_smooth(obj, smooth=True):
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_edge_split(obj, angle_deg=36.0):
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(angle_deg)
    return mod


def add_bevel(obj, width=0.0015, segments=2, angle_deg=28.0):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.harden_normals = False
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


def new_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def load_image_tex(filename, colorspace="sRGB"):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"Missing texture: {path}. Run `python3 generate_chalkboard_textures.py` first."
        )
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


# ---------------------------------------------------------------------------
# Mesh Builders
# ---------------------------------------------------------------------------

def make_box(name, col, size_xyz, center=(0, 0, 0), rot_euler=(0, 0, 0), mat=None, bevel_w=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size_xyz[0]
        v.co.y *= size_xyz[1]
        v.co.z *= size_xyz[2]
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, bevel_w > 0.0)
    if bevel_w > 0.0:
        add_bevel(obj, bevel_w, 2)
    return obj


def make_front_quad(name, col, x0, x1, z0, z1, y, mat=None, rot_y=0.0):
    """Vertical plane facing -Y (toward camera) with exact [0..1] upright UV mapping."""
    cx = (x0 + x1) * 0.5
    cz = (z0 + z1) * 0.5
    hw = (x1 - x0) * 0.5
    hh = (z1 - z0) * 0.5

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    face = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((cx, y, cz))
    obj.rotation_euler = Euler((0.0, rot_y, 0.0), "XYZ")
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    return obj


def make_front_disc(name, col, radius, y, center_xz=(0.0, 0.0), segs=64, mat=None):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    verts = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        verts.append(bm.verts.new((radius * math.cos(a), 0.0, radius * math.sin(a))))
    face = bm.faces.new(verts)
    for loop in face.loops:
        co = loop.vert.co
        loop[uv_layer].uv = (0.5 + co.x / (2.0 * radius), 0.5 + co.z / (2.0 * radius))
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((center_xz[0], y, center_xz[1]))
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    return obj


def make_cyl(name, col, radius, depth, center=(0, 0, 0), rot_euler=(0, 0, 0), segs=32, mat=None, edge_split_deg=38.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth
    )
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    if edge_split_deg:
        add_edge_split(obj, edge_split_deg)
    return obj


def make_lathe(name, col, profile_rz, segs=48, mat=None, center=(0.0, 0.0, 0.0), rot_euler=(0.0, 0.0, 0.0), edge_split_deg=38.0):
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        if len(ra) == 1 and len(rb) > 1:
            for i in range(segs):
                bm.faces.new((ra[0], rb[i], rb[(i + 1) % segs]))
        elif len(ra) > 1 and len(rb) == 1:
            for i in range(segs):
                bm.faces.new((ra[i], rb[0], ra[(i + 1) % segs]))
        elif len(ra) > 1 and len(rb) > 1:
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((ra[i], rb[i], rb[ni], ra[ni]))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    if edge_split_deg:
        add_edge_split(obj, edge_split_deg)
    return obj


def make_tube_along_points(name, col, pts, radii, segs=12, mat=None, cap=True):
    bm = bmesh.new()
    if isinstance(radii, (int, float)):
        radii = [float(radii)] * len(pts)
    n = len(pts)
    vecs = [Vector(p) for p in pts]
    rings = []
    prev_n = None
    for i, p in enumerate(vecs):
        if i == 0:
            t = (vecs[1] - vecs[0]).normalized()
        elif i == n - 1:
            t = (vecs[-1] - vecs[-2]).normalized()
        else:
            t = (vecs[i + 1] - vecs[i - 1]).normalized()
        if prev_n is None:
            ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
            nn = t.cross(ref).normalized()
        else:
            nn = prev_n - t * prev_n.dot(t)
            if nn.length < 1e-6:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
                nn = t.cross(ref)
            nn.normalize()
        prev_n = nn
        bb = t.cross(nn).normalized()
        r = radii[i]
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(p + (nn * math.cos(a) + bb * math.sin(a)) * r))
        rings.append(ring)

    for k in range(n - 1):
        ra, rb = rings[k], rings[k + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((ra[s], rb[s], rb[ns], ra[ns]))
    if cap and len(rings) >= 2:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


# ---------------------------------------------------------------------------
# Materials + Unified Painterly Gouache Stylization Pass
# ---------------------------------------------------------------------------

def make_pbr_mat(name, color_hex, roughness=0.55, spec=0.22, metallic=0.0,
                 subsurface=0.0, emission_hex=None, emission_strength=0.0):
    mat, _, bsdf, _ = new_mat(name)
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    if subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Scale"].default_value = 0.010
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = srgb_to_linear(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_paper_mat(name, color_hex, roughness=0.82, bump_strength=0.018):
    mat, nt, bsdf, _ = new_mat(name)
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.12

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, -160)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-400, -160)
    noise.inputs["Scale"].default_value = 140.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["UV"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-100, -160)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_image_mat(name, filename, roughness=0.72, spec=0.16):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 80)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-360, 80)
    tex.image = load_image_tex(filename, "sRGB")
    tex.extension = "EXTEND"
    tex.interpolation = "Linear"
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def make_plaster_wall_mat(name, col_a, col_b):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-920, 0)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-600, 180)
    n_macro.inputs["Scale"].default_value = 2.6
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.location = (-600, -140)
    n_micro.inputs["Scale"].default_value = 58.0
    n_micro.inputs["Detail"].default_value = 6.0
    n_micro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-200, 160)
    mix.inputs["A"].default_value = srgb_to_linear(col_a)
    mix.inputs["B"].default_value = srgb_to_linear(col_b)
    nt.links.new(n_macro.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Specular IOR Level"].default_value = 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-60, -160)
    bump.inputs["Strength"].default_value = 0.032
    bump.inputs["Distance"].default_value = 0.0010
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_oil_lamperia_mat(name, col_a, col_b):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-940, 0)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-620, 200)
    n_macro.inputs["Scale"].default_value = 3.2
    n_macro.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_stipple = nt.nodes.new("ShaderNodeTexNoise")
    n_stipple.location = (-620, -120)
    n_stipple.inputs["Scale"].default_value = 165.0
    n_stipple.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_stipple.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-220, 180)
    mix.inputs["A"].default_value = srgb_to_linear(col_a)
    mix.inputs["B"].default_value = srgb_to_linear(col_b)
    nt.links.new(n_macro.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.50
    bsdf.inputs["Specular IOR Level"].default_value = 0.20

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -190)
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.0007
    nt.links.new(n_stipple.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_beech_wood_mat(name, col_a="#d2b487", col_b="#bc9869", bands_dir="Z", scale_xyz=(1.4, 2.0, 11.0)):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-800, 0)
    mp.inputs["Scale"].default_value = scale_xyz
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-560, 160)
    wave.wave_type = "BANDS"
    wave.bands_direction = bands_dir
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 5.5
    wave.inputs["Distortion"].default_value = 2.8
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -100)
    noise.inputs["Scale"].default_value = 16.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeMath")
    comb.operation = "MULTIPLY_ADD"
    comb.location = (-340, 120)
    nt.links.new(wave.outputs["Fac"], comb.inputs[0])
    comb.inputs[1].default_value = 0.28
    nt.links.new(noise.outputs["Fac"], comb.inputs[2])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-120, 140)
    mix.inputs["A"].default_value = srgb_to_linear(col_a)
    mix.inputs["B"].default_value = srgb_to_linear(col_b)
    nt.links.new(comb.outputs["Value"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.60
    bsdf.inputs["Specular IOR Level"].default_value = 0.16

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -190)
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_chalkboard_ceramic_mat(name="ChalkboardCeramic"):
    """Constant bottle-green Polish ceramic chalkboard with soft wet-sponge chalk streaks."""
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-800, 0)
    mp.inputs["Scale"].default_value = (1.6, 1.0, 2.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_wipe = nt.nodes.new("ShaderNodeTexNoise")
    n_wipe.location = (-560, 200)
    n_wipe.inputs["Scale"].default_value = 3.8
    n_wipe.inputs["Detail"].default_value = 6.0
    n_wipe.inputs["Roughness"].default_value = 0.62
    n_wipe.inputs["Distortion"].default_value = 1.1
    nt.links.new(mp.outputs["Vector"], n_wipe.inputs["Vector"])

    n_dust = nt.nodes.new("ShaderNodeTexNoise")
    n_dust.location = (-560, -40)
    n_dust.inputs["Scale"].default_value = 22.0
    n_dust.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n_dust.inputs["Vector"])

    ramp_wipe = nt.nodes.new("ShaderNodeValToRGB")
    ramp_wipe.location = (-320, 200)
    ramp_wipe.color_ramp.elements[0].position = 0.36
    ramp_wipe.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_wipe.color_ramp.elements[1].position = 0.80
    ramp_wipe.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(n_wipe.outputs["Fac"], ramp_wipe.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-80, 180)
    mix.inputs["A"].default_value = srgb_to_linear("#16422e")
    mix.inputs["B"].default_value = srgb_to_linear("#3b6451")
    nt.links.new(ramp_wipe.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.66
    bsdf.inputs["Specular IOR Level"].default_value = 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -240)
    bump.inputs["Strength"].default_value = 0.016
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(n_dust.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_cork_mat(name="CorkBacking"):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-620, 180)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 180.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-200, 160)
    mix.inputs["A"].default_value = srgb_to_linear("#9e7246")
    mix.inputs["B"].default_value = srgb_to_linear("#be9362")
    nt.links.new(vor.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Specular IOR Level"].default_value = 0.12

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -190)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0010
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_sansevieria_leaf_mat(name="SansevieriaLeaf"):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-840, -120)
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-840, 180)
    mp.inputs["Scale"].default_value = (1.8, 12.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-600, 200)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 2.6
    wave.inputs["Distortion"].default_value = 6.2
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    ramp_band = nt.nodes.new("ShaderNodeValToRGB")
    ramp_band.location = (-340, 200)
    ramp_band.color_ramp.elements[0].position = 0.30
    ramp_band.color_ramp.elements[0].color = srgb_to_linear("#1d4527")
    ramp_band.color_ramp.elements[1].position = 0.78
    ramp_band.color_ramp.elements[1].color = srgb_to_linear("#5d8255")
    nt.links.new(wave.outputs["Fac"], ramp_band.inputs["Fac"])

    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.location = (-620, -140)
    sub.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], sub.inputs[0])

    absv = nt.nodes.new("ShaderNodeMath")
    absv.operation = "ABSOLUTE"
    absv.location = (-460, -140)
    nt.links.new(sub.outputs["Value"], absv.inputs[0])

    edge_ramp = nt.nodes.new("ShaderNodeValToRGB")
    edge_ramp.location = (-280, -140)
    edge_ramp.color_ramp.elements[0].position = 0.35
    edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    edge_ramp.color_ramp.elements[1].position = 0.43
    edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(absv.outputs["Value"], edge_ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-40, 120)
    mix.inputs["B"].default_value = srgb_to_linear("#b6b858")
    nt.links.new(edge_ramp.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(ramp_band.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.54
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    bsdf.inputs["Subsurface Weight"].default_value = 0.08
    bsdf.inputs["Subsurface Scale"].default_value = 0.008
    return mat


def make_soil_mat(name="PottingSoil"):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-560, 120)
    n1.inputs["Scale"].default_value = 95.0
    n1.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (-200, 120)
    mix.inputs["A"].default_value = srgb_to_linear("#261b14")
    mix.inputs["B"].default_value = srgb_to_linear("#453224")
    nt.links.new(n1.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.10

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -180)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_clock_glass_mat(name="ClockGlass"):
    mat, nt, bsdf, out = new_mat(name)
    bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.16

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (200, 220)
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-180, 260)
    lw.inputs["Blend"].default_value = 0.22

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (20, 320)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.01, 0.01, 0.01, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.10, 0.10, 0.10, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (460, 100)
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (260, 360)
    sh_mix = nt.nodes.new("ShaderNodeMixShader")
    sh_mix.location = (680, 120)
    out.location = (900, 120)
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_mix.inputs["Fac"])
    nt.links.new(mix.outputs["Shader"], sh_mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], sh_mix.inputs[2])
    nt.links.new(sh_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_earth_globe_mat(name="EarthGlobeMat"):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 80)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-360, 80)
    tex.image = load_image_tex("earth_globe_map.png", "sRGB")
    tex.extension = "REPEAT"
    tex.interpolation = "Linear"
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.50
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    return mat


def stylize_materials_gouache():
    """
    Unified painterly gouache material pass matching attorney-office & tablet-desk:
    - Strip photorealistic clearcoat & anisotropic mirror glare globally
    - Convert harsh CGI metals into hand-painted brushed satin gouache metal
    - Keep non-metal roughness in the rich illustrated sweet spot (0.48-0.78)
    """
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        mname = mat.name.split(".")[0]
        for n in mat.node_tree.nodes:
            if n.type == "BUMP":
                n.inputs["Strength"].default_value *= 0.65
                continue
            if n.type != "BSDF_PRINCIPLED":
                continue

            n.inputs["Coat Weight"].default_value = 0.0
            n.inputs["Coat Roughness"].default_value = 0.55
            n.inputs["Anisotropic"].default_value = 0.0

            if mname == "GlobeBrassMeridian":
                n.inputs["Metallic"].default_value = 0.36
                n.inputs["Roughness"].default_value = 0.48
                n.inputs["Specular IOR Level"].default_value = 0.28
            elif mname == "BellDomeChrome":
                n.inputs["Metallic"].default_value = 0.34
                n.inputs["Roughness"].default_value = 0.54
                n.inputs["Specular IOR Level"].default_value = 0.22
            elif mname in ("BellHousingABS", "BellConduitPVC"):
                n.inputs["Roughness"].default_value = 0.74
                n.inputs["Specular IOR Level"].default_value = 0.12
            elif n.inputs["Metallic"].default_value > 0.5:
                # Hand-painted brushed satin aluminum / nickel / steel
                n.inputs["Metallic"].default_value = 0.42
                n.inputs["Roughness"].default_value = 0.44
                n.inputs["Specular IOR Level"].default_value = 0.30
            elif "WallLamperia" in mname:
                n.inputs["Roughness"].default_value = 0.50
                n.inputs["Specular IOR Level"].default_value = 0.20
            elif "EarthGlobe" in mname:
                n.inputs["Roughness"].default_value = 0.50
                n.inputs["Specular IOR Level"].default_value = 0.18
            elif "SansevieriaLeaf" in mname:
                n.inputs["Roughness"].default_value = 0.54
                n.inputs["Specular IOR Level"].default_value = 0.18
            elif "CeramicPot" in mname or "CeramicSaucer" in mname:
                n.inputs["Roughness"].default_value = 0.52
                n.inputs["Specular IOR Level"].default_value = 0.18
            elif "ChalkboardCeramic" in mname:
                n.inputs["Roughness"].default_value = 0.68
                n.inputs["Specular IOR Level"].default_value = 0.14
            else:
                if not n.inputs["Roughness"].is_linked:
                    n.inputs["Roughness"].default_value = max(0.50, min(0.86, n.inputs["Roughness"].default_value))
                n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.18)


# ---------------------------------------------------------------------------
# Classroom Architecture & Prop Builders
# ---------------------------------------------------------------------------

def build_room_walls(col):
    """Constant physical Polish classroom wall colors in BOTH Light and Dark modes."""
    plaster_mat = make_plaster_wall_mat("WallPlaster", "#ddd5c6", "#e7e0d2")
    lamp_mat = make_oil_lamperia_mat("WallLamperia", "#a99679", "#b7a488")
    trim_mat = make_pbr_mat("LamperiaTrim", "#6f5f49", roughness=0.56, spec=0.18)

    make_front_quad("WallPlaster", col, -2.4, 2.4, LAMPERIA_Z, 2.75, 0.0, mat=plaster_mat)
    make_front_quad("WallLamperia", col, -2.4, 2.4, 0.15, LAMPERIA_Z, 0.0, mat=lamp_mat)
    make_box("LamperiaTrim", col, (4.8, 0.014, 0.018), center=(0.0, -0.007, LAMPERIA_Z + 0.002), mat=trim_mat, bevel_w=0.002)
    make_front_quad("LamperiaStripe", col, -2.4, 2.4, LAMPERIA_Z - 0.018, LAMPERIA_Z - 0.007, -0.001, mat=trim_mat)


def build_tryptyk_chalkboard(col):
    alu_mat = make_pbr_mat("AnodizedAlu", "#bfc5cc", roughness=0.40, spec=0.35, metallic=0.72)
    alu_dark_mat = make_pbr_mat("AnodizedAluDark", "#8f98a2", roughness=0.44, spec=0.32, metallic=0.70)
    cap_mat = make_pbr_mat("PlasticCornerCap", "#2d3237", roughness=0.56, spec=0.18)
    hinge_mat = make_pbr_mat("HingeSteel", "#78808a", roughness=0.40, spec=0.36, metallic=0.78)
    board_mat = make_chalkboard_ceramic_mat("ChalkboardCeramic")

    make_box(
        "BoardBackPanel",
        col,
        (BOARD_X1 - BOARD_X0, 0.022, BOARD_Z1 - BOARD_Z0),
        center=((BOARD_X0 + BOARD_X1) * 0.5, -0.011, (BOARD_Z0 + BOARD_Z1) * 0.5),
        mat=alu_dark_mat,
    )

    fw = 0.022
    mid_w = 0.013
    seam = 0.0014
    wing_y0, wing_y1 = -0.044, -0.023
    wing_yc = (wing_y0 + wing_y1) * 0.5
    wing_d = wing_y1 - wing_y0
    stile_h = (BOARD_Z1 - BOARD_Z0) - 2.0 * fw
    z_mid = (BOARD_Z0 + BOARD_Z1) * 0.5

    def build_wing(tag, outer_x, inner_x):
        x_min, x_max = min(outer_x, inner_x), max(outer_x, inner_x)
        w, xc = x_max - x_min, (x_min + x_max) * 0.5
        if outer_x < inner_x:
            sx0, sx1 = outer_x + fw - 0.002, inner_x - mid_w + 0.002
        else:
            sx0, sx1 = inner_x + mid_w - 0.002, outer_x - fw + 0.002
        make_front_quad(f"BoardSurface{tag}", col, sx0, sx1, BOARD_Z0 + fw - 0.002, BOARD_Z1 - fw + 0.002, BOARD_SURF_Y + 0.003, mat=board_mat)
        make_box(f"WingTop_{tag}", col, (w, wing_d, fw), center=(xc, wing_yc, BOARD_Z1 - fw * 0.5), mat=alu_mat, bevel_w=0.0012)
        make_box(f"WingBot_{tag}", col, (w, wing_d, fw), center=(xc, wing_yc, BOARD_Z0 + fw * 0.5), mat=alu_mat, bevel_w=0.0012)
        outer_cx = outer_x + fw * 0.5 if outer_x < inner_x else outer_x - fw * 0.5
        inner_cx = inner_x - mid_w * 0.5 if outer_x < inner_x else inner_x + mid_w * 0.5
        make_box(f"WingOuterStile_{tag}", col, (fw, wing_d, stile_h), center=(outer_cx, wing_yc, z_mid), mat=alu_mat, bevel_w=0.0012)
        make_box(f"WingInnerStile_{tag}", col, (mid_w, wing_d, stile_h), center=(inner_cx, wing_yc, z_mid), mat=alu_mat, bevel_w=0.0010)
        for ctag, cz in (("T", BOARD_Z1 - fw * 0.5), ("B", BOARD_Z0 + fw * 0.5)):
            make_box(f"CornerCap_{tag}_{ctag}", col, (fw + 0.004, wing_d + 0.002, fw + 0.004), center=(outer_cx, wing_yc - 0.0006, cz), mat=cap_mat, bevel_w=0.0022)
        for btag, bz in (("T", BOARD_Z1 - 0.011), ("B", BOARD_Z0 + 0.011)):
            make_cyl(f"RubberBumper_{tag}_{btag}", col, 0.0038, 0.003, center=(inner_cx, wing_y0 - 0.001, bz), rot_euler=(math.pi * 0.5, 0, 0), segs=16, mat=cap_mat)

    build_wing("L", BOARD_X0, -seam)
    build_wing("R", BOARD_X1, +seam)

    for side, hx, sgn in (("L", BOARD_X0 - 0.004, -1.0), ("R", BOARD_X1 + 0.004, 1.0)):
        for htag, hz in (("Lo", 1.20), ("Hi", 1.82)):
            make_cyl(f"TryptykHingeBarrel_{side}_{htag}", col, 0.0075, 0.072, center=(hx + sgn * 0.006, -0.028, hz), segs=24, mat=hinge_mat)
            make_box(f"TryptykHingeLeaf_{side}_{htag}", col, (0.024, 0.004, 0.064), center=(hx - sgn * 0.010, -0.045, hz), mat=hinge_mat, bevel_w=0.0008)
            for sc_i, sc_z in enumerate((hz - 0.018, hz + 0.018)):
                make_cyl(f"HingeScrew_{side}_{htag}_{sc_i}", col, 0.0028, 0.0025, center=(hx - sgn * 0.012, -0.0475, sc_z), rot_euler=(math.pi * 0.5, 0, 0), segs=12, mat=alu_dark_mat)

    tw = BOARD_X1 - BOARD_X0 + 0.024
    make_box("ChalkTroughBase", col, (tw, 0.088, 0.008), center=(0.0, -0.062, 0.929), mat=alu_mat, bevel_w=0.001)
    make_box("ChalkTroughBack", col, (tw, 0.008, 0.042), center=(0.0, -0.022, 0.946), mat=alu_dark_mat, bevel_w=0.001)
    make_box("ChalkTroughLip", col, (tw, 0.008, 0.024), center=(0.0, -0.102, 0.938), mat=alu_mat, bevel_w=0.0014)
    for eside, ex in (("L", -tw * 0.5 - 0.002), ("R", tw * 0.5 + 0.002)):
        make_box(f"ChalkTroughCap_{eside}", col, (0.006, 0.090, 0.026), center=(ex, -0.062, 0.939), mat=cap_mat, bevel_w=0.002)

    # Blank cardboard chalk box front (localized PL/EN artwork applied via multiply overlay!)
    bx, by, bz = -0.59, -0.066, TROUGH_FLOOR_TOP_Z
    bw, bd, bh = 0.094, 0.056, 0.066
    box_body_mat = make_pbr_mat("ChalkBoxCardboard", "#ece6d8", roughness=0.78, spec=0.12)
    box_front_mat = make_paper_mat("ChalkBoxBlankFront", "#f2ece0", roughness=0.76, bump_strength=0.012)
    t_wall = 0.003
    make_front_quad("ChalkBoxFront", col, bx - bw * 0.5, bx + bw * 0.5, bz, bz + bh, by - bd * 0.5, mat=box_front_mat)
    make_box("ChalkBoxBack", col, (bw, t_wall, bh), center=(bx, by + bd * 0.5 - t_wall * 0.5, bz + bh * 0.5), mat=box_body_mat)
    make_box("ChalkBoxLeft", col, (t_wall, bd, bh), center=(bx - bw * 0.5 + t_wall * 0.5, by, bz + bh * 0.5), mat=box_body_mat)
    make_box("ChalkBoxRight", col, (t_wall, bd, bh), center=(bx + bw * 0.5 - t_wall * 0.5, by, bz + bh * 0.5), mat=box_body_mat)
    make_box("ChalkBoxBottom", col, (bw, bd, t_wall), center=(bx, by, bz + t_wall * 0.5), mat=box_body_mat)

    chalk_colors = ("#f4f1ea", "#82c4ee", "#f29a91", "#f1d46e", "#f4f1ea", "#94cc9a", "#82c4ee")
    for i, hex_c in enumerate(chalk_colors):
        cx = bx - 0.032 + i * 0.0106
        cy = by + (0.006 if i % 2 == 0 else -0.005)
        cmat = make_pbr_mat(f"BoxChalkMat_{i}", hex_c, roughness=0.86, spec=0.10)
        make_cyl(f"BoxChalk_{i}", col, 0.0046, 0.076, center=(cx, cy, bz + 0.041), rot_euler=(0.04, (i - 3) * 0.035, 0), segs=14, mat=cmat)


def build_overhead_lamp(col, dark_mode=False):
    housing_mat = make_pbr_mat("LampHousingEnamel", "#e8e6e0", roughness=0.50, spec=0.18)
    bracket_mat = make_pbr_mat("LampBracketSteel", "#b4bac0", roughness=0.40, spec=0.35, metallic=0.78)
    diff_em = 4.2 if dark_mode else 0.70
    diff_col = "#ffe4b5" if dark_mode else "#f8f6f0"
    diff_mat = make_pbr_mat("LampDiffuserMat", "#fff8eb", roughness=0.50, spec=0.16, emission_hex=diff_col, emission_strength=diff_em)

    for side, bx in (("L", -0.34), ("R", 0.34)):
        make_box(f"LampWallPlate_{side}", col, (0.044, 0.008, 0.064), center=(bx, -0.004, 2.155), mat=bracket_mat, bevel_w=0.001)
        make_box(f"LampBracketArm_{side}", col, (0.014, 0.188, 0.014), center=(bx, -0.094, 2.155), mat=bracket_mat, bevel_w=0.0012)

    make_box("LampHoodTop", col, (1.12, 0.092, 0.022), center=(0.0, -0.186, 2.148), rot_euler=(math.radians(22), 0, 0), mat=housing_mat, bevel_w=0.003)
    make_box("LampHoodFrontLip", col, (1.12, 0.014, 0.044), center=(0.0, -0.228, 2.132), rot_euler=(math.radians(22), 0, 0), mat=housing_mat, bevel_w=0.002)
    for eside, ex in (("L", -0.556), ("R", 0.556)):
        make_box(f"LampHoodCap_{eside}", col, (0.012, 0.094, 0.042), center=(ex, -0.186, 2.136), rot_euler=(math.radians(22), 0, 0), mat=bracket_mat, bevel_w=0.002)

    make_cyl("LampDiffuser", col, 0.016, 1.08, center=(0.0, -0.182, 2.126), rot_euler=(0, math.pi * 0.5, 0), segs=24, mat=diff_mat)


def build_corkboard(col):
    """Left wall: corkboard with BLANK lit paper sheets (PL/EN graphics multiplied live in HTML)."""
    x0, x1, z0, z1 = CORK_X0, CORK_X1, CORK_Z0, CORK_Z1
    fw = 0.022
    xc, zc = (x0 + x1) * 0.5, (z0 + z1) * 0.5
    w, h = x1 - x0, z1 - z0
    fd = 0.024
    fy = -0.012

    frame_h_mat = make_beech_wood_mat("CorkFrameH", "#c6a478", "#a88254", bands_dir="Z", scale_xyz=(1.2, 2.0, 12.0))
    frame_v_mat = make_beech_wood_mat("CorkFrameV", "#c6a478", "#a88254", bands_dir="X", scale_xyz=(12.0, 2.0, 1.2))
    cork_mat = make_cork_mat()

    make_front_quad("CorkSurface", col, x0 + fw - 0.002, x1 - fw + 0.002, z0 + fw - 0.002, z1 - fw + 0.002, -0.011, mat=cork_mat)
    make_box("CorkFrameTop", col, (w, fd, fw), center=(xc, fy, z1 - fw * 0.5), mat=frame_h_mat, bevel_w=0.0014)
    make_box("CorkFrameBot", col, (w, fd, fw), center=(xc, fy, z0 + fw * 0.5), mat=frame_h_mat, bevel_w=0.0014)
    stile_h = h - 2.0 * fw
    make_box("CorkFrameL", col, (fw, fd, stile_h), center=(x0 + fw * 0.5, fy, zc), mat=frame_v_mat, bevel_w=0.0014)
    make_box("CorkFrameR", col, (fw, fd, stile_h), center=(x1 - fw * 0.5, fy, zc), mat=frame_v_mat, bevel_w=0.0014)

    # Blank cream/yellow paper sheets mapped live via homography + mix-blend-mode: multiply
    plan_mat = make_paper_mat("NoticePlanBlank", "#f7f4ec", roughness=0.82)
    wzory_mat = make_paper_mat("NoticeWzoryBlank", "#f5f2e8", roughness=0.82)
    dyz_mat = make_paper_mat("NoticeDyzBlank", "#f6e8a6", roughness=0.84)

    make_front_quad("Notice_Plan", col, -1.318, -0.932, 1.594, 1.871, -0.016, mat=plan_mat, rot_y=math.radians(-1.1))
    make_front_quad("Notice_Wzory", col, -1.314, -1.111, 1.358, 1.584, -0.015, mat=wzory_mat, rot_y=math.radians(1.5))
    make_front_quad("Notice_Dyzurni", col, -1.088, -0.930, 1.396, 1.554, -0.017, mat=dyz_mat, rot_y=math.radians(-2.4))

    # Colored plastic push-pins positioned strictly inside top clear margins
    pins = [
        (-1.288, 1.859, "#c83b32"),
        (-0.962, 1.859, "#c83b32"),
        (-1.212, 1.576, "#2f6aa8"),
        (-1.009, 1.545, "#d8a82e"),
    ]
    for i, (px, pz, pcol) in enumerate(pins):
        pmat = make_pbr_mat(f"PushPinMat_{i}", pcol, roughness=0.50, spec=0.22)
        make_cyl(f"PushPin_{i}", col, 0.0058, 0.007, center=(px, -0.020, pz), rot_euler=(math.pi * 0.5, 0, 0), segs=18, mat=pmat)


def build_cabinets(col):
    """
    Ergonomically accurate Polish school drawer cabinets (szafki z szufladami):
    - Full 54 cm width cleanly framed at x in [-1.41, -0.87] and [+0.87, +1.41]
    - Two stacked horizontal drawers with crisp 3.5 mm dark reveal gaps
    - ONE centered horizontal arched bow pull handle (uchwyt pałąkowy) per drawer
    - Small round chrome keyhole lock cylinder (zamek patentowy) on top drawer upper-right
    """
    cab_h_mat = make_beech_wood_mat("CabinetBeechTop", "#cfb080", "#b89563", bands_dir="Z", scale_xyz=(1.4, 2.0, 10.0))
    cab_v_mat = make_beech_wood_mat("CabinetBeechFront", "#c9a878", "#b28d5b", bands_dir="Z", scale_xyz=(1.4, 2.0, 10.0))
    cab_body_mat = make_beech_wood_mat("CabinetBeechBody", "#bf9c6c", "#a78353", bands_dir="X", scale_xyz=(10.0, 2.0, 1.2))
    handle_mat = make_pbr_mat("CabinetHandleSteel", "#c0c7ce", roughness=0.40, spec=0.36, metallic=0.80)
    gap_mat = make_pbr_mat("CabinetRevealDark", "#3a2d1e", roughness=0.80, spec=0.08)

    for tag, x0, x1 in (("L", -1.410, -0.870), ("R", 0.870, 1.410)):
        xc = (x0 + x1) * 0.5
        w = x1 - x0  # 0.540 m
        # Countertop (2.4 cm thick, slight overhang)
        make_box(f"CabinetTop_{tag}", col, (w + 0.016, 0.382, 0.024), center=(xc, -0.191, CABINET_TOP_Z - 0.012), mat=cab_h_mat, bevel_w=0.002)
        # Main carcass slightly recessed behind drawer fronts
        make_box(f"CabinetBody_{tag}", col, (w, 0.340, 0.510), center=(xc, -0.170, 0.611), mat=cab_body_mat, bevel_w=0.0016)

        # Recessed reveal strips creating crisp dark shadow gaps around each drawer
        make_front_quad(f"CabGapTop_{tag}", col, x0 + 0.010, x1 - 0.010, 0.860, 0.866, -0.342, mat=gap_mat)
        make_front_quad(f"CabGapMid_{tag}", col, x0 + 0.010, x1 - 0.010, 0.710, 0.718, -0.342, mat=gap_mat)

        # Two stacked horizontal drawer fronts
        drawer_w = w - 0.032  # 0.508 m
        for dtag, dz0, dz1 in (("Top", 0.718, 0.860), ("Bot", 0.568, 0.710)):
            dzc = (dz0 + dz1) * 0.5
            dh = dz1 - dz0
            make_box(f"CabDrawer_{tag}_{dtag}", col, (drawer_w, 0.018, dh), center=(xc, -0.351, dzc), mat=cab_v_mat, bevel_w=0.0018)
            # Centered horizontal ergonomic bow pull handle (uchwyt pałąkowy)
            bar_y = -0.382
            half_span = 0.062  # 12.4 cm wide pull
            make_cyl(f"CabPullBar_{tag}_{dtag}", col, 0.0046, half_span * 2.0 + 0.010, center=(xc, bar_y, dzc), rot_euler=(0.0, math.pi * 0.5, 0.0), segs=18, mat=handle_mat)
            for ptag, px_off in (("a", -half_span), ("b", +half_span)):
                make_cyl(f"CabPullPost_{tag}_{dtag}_{ptag}", col, 0.0042, 0.024, center=(xc + px_off, -0.371, dzc), rot_euler=(math.pi * 0.5, 0.0, 0.0), segs=14, mat=handle_mat)


def build_sansevieria(col):
    """Left cabinet: ceramic-potted Sansevieria (wężownica), trimmed cleanly below corkboard (z <= 1.25 m)."""
    px, py, pz = -1.14, -0.185, CABINET_TOP_Z

    pot_mat = make_pbr_mat("CeramicPotCream", "#d8c7b2", roughness=0.52, spec=0.18)
    saucer_mat = make_pbr_mat("CeramicSaucer", "#c2a88f", roughness=0.52, spec=0.18)
    soil_mat = make_soil_mat()
    leaf_mat = make_sansevieria_leaf_mat()

    saucer_prof = [(0.0, 0.0), (0.068, 0.0), (0.078, 0.004), (0.085, 0.020), (0.081, 0.022), (0.072, 0.008), (0.0, 0.008)]
    make_lathe("PotSaucer", col, saucer_prof, segs=48, mat=saucer_mat, center=(px, py, pz))

    pot_prof = [
        (0.0, 0.008), (0.060, 0.008), (0.065, 0.022), (0.083, 0.132),
        (0.090, 0.142), (0.088, 0.156), (0.079, 0.156), (0.076, 0.144), (0.073, 0.124), (0.0, 0.124),
    ]
    make_lathe("CeramicPot", col, pot_prof, segs=48, mat=pot_mat, center=(px, py, pz))

    soil_prof = [(0.0, 0.136), (0.035, 0.133), (0.064, 0.128), (0.078, 0.124), (0.078, 0.118), (0.0, 0.118)]
    make_lathe("PotSoil", col, soil_prof, segs=36, mat=soil_mat, center=(px, py, pz))

    leaf_specs = [
        (  0.0,  7.0, 0.295, 0.042, 0.018,  14.0, 0.012,  15.0),
        (170.0,  9.0, 0.280, 0.040, 0.020, -18.0, 0.014, 185.0),
        ( 78.0, 12.0, 0.268, 0.039, 0.022,  20.0, 0.016,  80.0),
        (262.0, 11.0, 0.258, 0.038, 0.022, -15.0, 0.018, 255.0),
        ( 38.0, 16.0, 0.246, 0.036, 0.028,  24.0, 0.026,  42.0),
        (132.0, 17.0, 0.236, 0.036, 0.026, -22.0, 0.028, 130.0),
        (218.0, 16.0, 0.228, 0.035, 0.028,  18.0, 0.030, 222.0),
        (312.0, 18.0, 0.216, 0.034, 0.030, -26.0, 0.028, 315.0),
        ( 16.0, 22.0, 0.198, 0.032, 0.034,  16.0, 0.038,  10.0),
        (196.0, 23.0, 0.188, 0.032, 0.032, -20.0, 0.040, 198.0),
        (106.0, 24.0, 0.178, 0.030, 0.035,  14.0, 0.036, 108.0),
    ]

    for idx, (yaw_d, tilt_d, h, w_max, curve_out, twist_d, r_off, a_off_d) in enumerate(leaf_specs):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        rows, cols = 16, 5
        grid = []
        base_x = r_off * math.cos(math.radians(a_off_d))
        base_y = r_off * math.sin(math.radians(a_off_d))
        rot_z = Matrix.Rotation(math.radians(yaw_d), 3, "Z")

        for r in range(rows + 1):
            t = r / rows
            if t < 0.08:
                w_fac = 0.52 + (t / 0.08) * 0.26
            elif t < 0.42:
                w_fac = 0.78 + math.sin((t - 0.08) / 0.34 * math.pi * 0.5) * 0.22
            else:
                w_fac = max(0.0, math.cos((t - 0.42) / 0.58 * math.pi * 0.5)) ** 0.85
            half_w = 0.5 * w_max * max(0.012, w_fac)

            local_z = t * h
            out_y = math.sin(math.radians(tilt_d)) * local_z + curve_out * (t ** 2.1)
            sway_x = 0.007 * math.sin(t * math.pi * 1.4 + idx)
            tw = math.radians(twist_d * t)
            ct, st = math.cos(tw), math.sin(tw)

            row_v = []
            for c in range(cols):
                u = c / (cols - 1)
                xn = (u - 0.5) * 2.0
                lx = xn * half_w
                ly = -(xn * xn) * half_w * 0.28
                tx = lx * ct - ly * st + sway_x
                ty = lx * st + ly * ct + out_y
                pt = rot_z @ Vector((tx, ty, local_z)) + Vector((px + base_x, py + base_y, pz + 0.124))
                row_v.append((bm.verts.new(pt), u, t))
            grid.append(row_v)

        for r in range(rows):
            for c in range(cols - 1):
                v00, u00, t00 = grid[r][c]
                v10, u10, t10 = grid[r][c + 1]
                v11, u11, t11 = grid[r + 1][c + 1]
                v01, u01, t01 = grid[r + 1][c]
                f = bm.faces.new((v00, v10, v11, v01))
                for loop, uv in zip(f.loops, ((u00, t00), (u10, t10), (u11, t11), (u01, t01))):
                    loop[uv_layer].uv = uv

        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"SansevieriaLeaf_{idx}Mesh")
        bm.to_mesh(mesh)
        bm.free()

        obj = bpy.data.objects.new(f"SansevieriaLeaf_{idx}", mesh)
        link_obj(obj, col)
        obj.data.materials.append(leaf_mat)
        set_smooth(obj, True)
        sol = obj.modifiers.new("Solidify", type="SOLIDIFY")
        sol.thickness = 0.0038
        sol.offset = 0.0


def build_wall_clock(col):
    """Symmetric right-column quartz clock (hands-free — LIVE UTC hands rendered in SVG overlay)."""
    bezel_mat = make_pbr_mat("ClockBezelMetal", "#34393f", roughness=0.42, spec=0.34, metallic=0.68)
    inner_mat = make_pbr_mat("ClockInnerTrim", "#c6ccd2", roughness=0.42, spec=0.34, metallic=0.72)
    dial_mat = make_image_mat("ClockDialMat", "polish_clock_dial.png", roughness=0.74, spec=0.14)
    glass_mat = make_clock_glass_mat()
    pin_mat = make_pbr_mat("ClockPinMat", "#25292e", roughness=0.40, spec=0.35, metallic=0.75)

    bezel_prof = [
        (CLOCK_OUTER_R - 0.018, -0.022), (CLOCK_OUTER_R, -0.022), (CLOCK_OUTER_R, 0.016),
        (CLOCK_OUTER_R - 0.006, 0.022), (CLOCK_DIAL_R + 0.003, 0.022), (CLOCK_DIAL_R - 0.001, 0.014),
        (CLOCK_DIAL_R - 0.001, 0.002), (CLOCK_OUTER_R - 0.018, 0.002),
    ]
    make_lathe("ClockBezel", col, bezel_prof, segs=64, mat=bezel_mat, center=(CLOCK_X, -0.018, CLOCK_Z), rot_euler=(math.pi * 0.5, 0.0, 0.0), edge_split_deg=36.0)

    ring_prof = [
        (CLOCK_DIAL_R + 0.0005, 0.018), (CLOCK_DIAL_R + 0.0045, 0.020),
        (CLOCK_DIAL_R + 0.0045, 0.015), (CLOCK_DIAL_R + 0.0005, 0.015),
    ]
    make_lathe("ClockInnerRing", col, ring_prof, segs=64, mat=inner_mat, center=(CLOCK_X, -0.018, CLOCK_Z), rot_euler=(math.pi * 0.5, 0.0, 0.0))

    make_front_disc("ClockDial", col, CLOCK_DIAL_R, CLOCK_DIAL_Y, center_xz=(CLOCK_X, CLOCK_Z), segs=64, mat=dial_mat)
    make_cyl("ClockPivotPin", col, 0.0045, 0.006, center=(CLOCK_X, CLOCK_DIAL_Y - 0.003, CLOCK_Z), rot_euler=(math.pi * 0.5, 0, 0), segs=18, mat=pin_mat)
    make_front_disc("ClockGlass", col, CLOCK_DIAL_R + 0.001, -0.036, center_xz=(CLOCK_X, CLOCK_Z), segs=64, mat=glass_mat)


def build_polish_school_bell(col):
    """
    Authentic compact high-mounted Polish wall-mounted electric school bell (dzwonek czaszowy):
    - Scaled ~0.78x (gong dome Ø11.2 cm, housing ~7.4x5.6 cm)
    - Matte, slightly wall-paint-aged off-white housing & conduit (#d6cec0 / #cfc7b8)
    - Muted matte brushed nickel-steel gong dome (#a4aaaf) on acoustic wall air-gap stand-off
    """
    bx, bz = BELL_X, BELL_Z
    s = 0.78
    box_mat = make_pbr_mat("BellHousingABS", "#d6cec0", roughness=0.74, spec=0.12)
    conduit_mat = make_pbr_mat("BellConduitPVC", "#cfc7b8", roughness=0.74, spec=0.12)
    gland_mat = make_pbr_mat("BellCableGland", "#9a9e9b", roughness=0.68, spec=0.14)
    nickel_mat = make_pbr_mat("BellDomeChrome", "#a4aaaf", roughness=0.54, spec=0.22, metallic=0.34)
    screw_mat = make_pbr_mat("BellScrewChrome", "#b4bac0", roughness=0.46, spec=0.28, metallic=0.46)
    slot_mat = make_pbr_mat("BellScrewSlot", "#404448", roughness=0.68, spec=0.12)
    mount_mat = make_pbr_mat("BellStandOff", "#565a5d", roughness=0.62, spec=0.16, metallic=0.40)

    # Slim matte cable conduit running straight up to top of frame + rubber cable gland
    make_box("BellConduit", col, (0.0085, 0.007, 0.24), center=(bx, -0.0035, bz + 0.068 * s + 0.120), mat=conduit_mat, bevel_w=0.0012)
    make_cyl("BellGland", col, 0.0078 * s, 0.013 * s, center=(bx, -0.010 * s, bz + 0.088 * s), segs=18, mat=gland_mat)

    # Wall mounting flange / backplate flush on y=0
    make_box("BellBackplate", col, (0.102 * s, 0.007, 0.090 * s), center=(bx, -0.0035, bz + 0.036 * s), mat=gland_mat, bevel_w=0.0012)

    # Crisp stepped molded ABS coil housing
    bm = bmesh.new()
    pts_xz = [
        (-0.044 * s, 0.000 * s),
        ( 0.044 * s, 0.000 * s),
        ( 0.047 * s, 0.056 * s),
        ( 0.043 * s, 0.068 * s),
        ( 0.018 * s, 0.072 * s),
        (-0.018 * s, 0.072 * s),
        (-0.043 * s, 0.068 * s),
        (-0.047 * s, 0.056 * s),
    ]
    vb = [bm.verts.new((bx + x, -0.005, bz + 0.010 * s + z)) for x, z in pts_xz]
    vf = [bm.verts.new((bx + x, -0.042 * s, bz + 0.010 * s + z)) for x, z in pts_xz]
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vf)
    n = len(pts_xz)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((vb[i], vb[ni], vf[ni], vf[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("BellHousingMesh")
    bm.to_mesh(mesh)
    bm.free()
    housing = bpy.data.objects.new("BellHousing", mesh)
    link_obj(housing, col)
    housing.data.materials.append(box_mat)
    set_smooth(housing, True)
    add_bevel(housing, 0.0018, 2)

    # Side screw-access notches
    for side, sx in (("L", -0.045 * s), ("R", 0.045 * s)):
        make_box(f"BellScrew_Notch_{side}", col, (0.008 * s, 0.016 * s, 0.010 * s), center=(bx + sx, -0.022 * s, bz + 0.054 * s), mat=slot_mat, bevel_w=0.0007)

    # Compact shallower muted matte brushed-nickel gong dome (Ø11.2 cm)
    dome_cx, dome_cz = bx, bz - 0.036 * s
    dome_r = 0.072 * s  # ~0.0562 m
    dome_depth = 0.034 * s
    dome_back_y = -0.011
    make_cyl("BellMountPost", col, 0.014 * s, 0.018, center=(dome_cx, -0.006, dome_cz), rot_euler=(math.pi * 0.5, 0, 0), segs=24, mat=mount_mat)

    prof = []
    steps = 20
    for i in range(steps + 1):
        t = i / steps
        ang = t * math.pi * 0.50
        prof.append((dome_r * math.sin(ang), dome_depth * math.cos(ang)))
    prof.append((dome_r, -0.0018))
    prof.append((dome_r - 0.0026, -0.0018))
    make_lathe(
        "BellDome", col, prof, segs=64, mat=nickel_mat,
        center=(dome_cx, dome_back_y, dome_cz),
        rot_euler=(math.pi * 0.5, 0.0, 0.0), edge_split_deg=52.0,
    )

    # Properly scaled central pan-head Phillips screw + subtle washer
    apex_y = dome_back_y - dome_depth
    make_cyl("BellStarWasher", col, 0.0064 * s, 0.0016, center=(dome_cx, apex_y - 0.0005, dome_cz), rot_euler=(math.pi * 0.5, 0, 0), segs=18, mat=slot_mat)
    make_cyl("BellScrewHead", col, 0.0048 * s, 0.0032, center=(dome_cx, apex_y - 0.0020, dome_cz), rot_euler=(math.pi * 0.5, 0, 0), segs=24, mat=screw_mat)
    make_box("BellScrewSlotH", col, (0.0054 * s, 0.0012, 0.0010), center=(dome_cx, apex_y - 0.0036, dome_cz), mat=slot_mat)
    make_box("BellScrewSlotV", col, (0.0010, 0.0012, 0.0054 * s), center=(dome_cx, apex_y - 0.0036, dome_cz), mat=slot_mat)

    # Angled steel striker rod + flattened oval teardrop hammer paddle
    striker_pts = [
        (bx + 0.044 * s, -0.022 * s, bz + 0.022 * s),
        (bx + 0.072 * s, -0.026 * s, bz + 0.008 * s),
        (bx + 0.088 * s, -0.028 * s, bz - 0.012 * s),
        (bx + 0.086 * s, -0.028 * s, bz - 0.026 * s),
    ]
    make_tube_along_points("BellStrikerRod", col, striker_pts, 0.0018, segs=10, mat=nickel_mat)
    bm_p = bmesh.new()
    bmesh.ops.create_uvsphere(bm_p, u_segments=20, v_segments=12, radius=1.0)
    for v in bm_p.verts:
        v.co.x *= 0.0058 * s
        v.co.y *= 0.0040 * s
        v.co.z *= 0.0088 * s
    m_p = bpy.data.meshes.new("BellStrikerPaddleMesh")
    bm_p.to_mesh(m_p)
    bm_p.free()
    paddle = bpy.data.objects.new("BellStrikerPaddle", m_p)
    paddle.location = Vector(striker_pts[-1])
    paddle.rotation_euler = Euler((0.0, math.radians(-16), 0.0), "XYZ")
    link_obj(paddle, col)
    paddle.data.materials.append(nickel_mat)
    set_smooth(paddle, True)


def build_earth_globe(col):
    gx, gy = 1.135, -0.185
    base_z = CABINET_TOP_Z
    r_globe = 0.132
    r_arc = r_globe + 0.014
    stem_h = 0.056
    tilt_rad = math.radians(23.5)
    center = Vector((gx, gy, base_z + stem_h + r_arc))

    base_mat = make_pbr_mat("GlobeBaseWalnut", "#4e3322", roughness=0.52, spec=0.18)
    brass_mat = make_pbr_mat("GlobeBrassMeridian", "#c59d52", roughness=0.46, spec=0.30, metallic=0.84)
    earth_mat = make_earth_globe_mat()

    base_prof = [
        (0.0, 0.0), (0.088, 0.0), (0.088, 0.008), (0.080, 0.018), (0.068, 0.022),
        (0.044, 0.028), (0.022, 0.036), (0.013, 0.044), (0.013, stem_h - 0.006),
        (0.019, stem_h - 0.002), (0.019, stem_h + 0.005), (0.0, stem_h + 0.005),
    ]
    make_lathe("GlobeBase", col, base_prof, segs=48, mat=base_mat, center=(gx, gy, base_z))
    make_cyl("GlobeMountCollar", col, 0.012, 0.016, center=(gx, gy, center.z - r_arc + 0.001), segs=28, mat=brass_mat)
    make_box("GlobeMountFork", col, (0.018, 0.014, 0.016), center=(gx, gy, center.z - r_arc + 0.004), mat=brass_mat, bevel_w=0.0018)

    rot_tilt = Matrix.Rotation(tilt_rad, 3, "Y")
    arc_segs = 44
    hw, ht = 0.0055, 0.0032
    bm_a = bmesh.new()
    rings = []
    for i in range(arc_segs + 1):
        th = math.pi * (i / arc_segs)
        radial = rot_tilt @ Vector((math.sin(th), 0.0, math.cos(th)))
        y_dir = Vector((0.0, 1.0, 0.0))
        p_mid = center + radial * r_arc
        rings.append((
            bm_a.verts.new(p_mid - radial * ht - y_dir * hw),
            bm_a.verts.new(p_mid + radial * ht - y_dir * hw),
            bm_a.verts.new(p_mid + radial * ht + y_dir * hw),
            bm_a.verts.new(p_mid - radial * ht + y_dir * hw),
        ))
    for i in range(arc_segs):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm_a.faces.new((a[k], a[nk], b[nk], b[k]))
    bm_a.faces.new(list(reversed(rings[0])))
    bm_a.faces.new(rings[-1])
    bm_a.normal_update()
    bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces)
    m_arc = bpy.data.meshes.new("GlobeMeridianArcMesh")
    bm_a.to_mesh(m_arc)
    bm_a.free()
    arc_obj = bpy.data.objects.new("GlobeMeridianArc", m_arc)
    link_obj(arc_obj, col)
    arc_obj.data.materials.append(brass_mat)
    set_smooth(arc_obj, True)
    add_edge_split(arc_obj, 34.0)

    for ptag, sgn in (("North", 1.0), ("South", -1.0)):
        axis_dir = rot_tilt @ Vector((0.0, 0.0, sgn))
        pin_center = center + axis_dir * (r_globe + (r_arc - r_globe) * 0.5)
        pin_rot = axis_dir.to_track_quat("Z", "Y").to_euler()
        make_cyl(f"GlobeAxisPin_{ptag}", col, 0.0042, (r_arc - r_globe) + 0.008, center=pin_center, rot_euler=pin_rot, segs=18, mat=brass_mat)
        cap_center = center + axis_dir * (r_globe + 0.001)
        make_cyl(f"GlobePoleCap_{ptag}", col, 0.011, 0.006, center=cap_center, rot_euler=pin_rot, segs=24, mat=brass_mat)

    u_seg, v_seg = 64, 32
    lon_center = math.radians(18.0)
    bm_s = bmesh.new()
    uv_layer = bm_s.loops.layers.uv.new("UVMap")
    v_grid = []
    for iv in range(v_seg + 1):
        v_frac = iv / v_seg
        lat = -math.pi * 0.5 + math.pi * v_frac
        cl, sl = math.cos(lat), math.sin(lat)
        row = []
        for iu in range(u_seg + 1):
            u_frac = iu / u_seg
            lon = -math.pi + 2.0 * math.pi * u_frac
            rel_lon = lon - lon_center
            local_p = Vector((r_globe * cl * math.sin(rel_lon), -r_globe * cl * math.cos(rel_lon), r_globe * sl))
            row.append((bm_s.verts.new(center + (rot_tilt @ local_p)), u_frac, v_frac))
        v_grid.append(row)

    for iv in range(v_seg):
        for iu in range(u_seg):
            v00, u00, t00 = v_grid[iv][iu]
            v10, u10, t10 = v_grid[iv][iu + 1]
            v11, u11, t11 = v_grid[iv + 1][iu + 1]
            v01, u01, t01 = v_grid[iv + 1][iu]
            f = bm_s.faces.new((v00, v10, v11, v01))
            for loop, uv in zip(f.loops, ((u00, t00), (u10, t10), (u11, t11), (u01, t01))):
                loop[uv_layer].uv = uv

    bmesh.ops.remove_doubles(bm_s, verts=bm_s.verts, dist=1e-6)
    bm_s.normal_update()
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    m_sph = bpy.data.meshes.new("EarthGlobeSphereMesh")
    bm_s.to_mesh(m_sph)
    bm_s.free()
    globe = bpy.data.objects.new("EarthGlobeSphere", m_sph)
    link_obj(globe, col)
    globe.data.materials.append(earth_mat)
    set_smooth(globe, True)


# ---------------------------------------------------------------------------
# Tool Sprites
# ---------------------------------------------------------------------------

def build_tool_chalk(col, name, hex_color):
    mat = make_pbr_mat(f"{name}Mat", hex_color, roughness=0.86, spec=0.10)
    prof = [
        (0.0, 0.0), (0.0046, 0.0012), (0.0056, 0.0055),
        (0.0058, 0.0880), (0.0054, 0.0908), (0.0, 0.0920),
    ]
    make_lathe(name, col, prof, segs=24, mat=mat, rot_euler=(-math.pi * 0.5, 0.0, 0.0), edge_split_deg=42.0)


def build_tool_chalk_sponge(col):
    top_mat = make_pbr_mat("SpongeTopOchre", "#c9a252", roughness=0.84, spec=0.12)
    pad_mat = make_pbr_mat("SpongeWipePad", "#32373c", roughness=0.90, spec=0.08)
    band_mat = make_pbr_mat("SpongeMidBond", "#8b6d3c", roughness=0.78, spec=0.14)
    make_box("SpongeTop", col, (0.128, 0.056, 0.022), center=(0.0, 0.006, 0.018), mat=top_mat, bevel_w=0.004)
    make_box("SpongeBond", col, (0.126, 0.054, 0.006), center=(0.0, 0.000, 0.006), mat=band_mat, bevel_w=0.001)
    make_box("SpongePad", col, (0.128, 0.056, 0.016), center=(0.0, -0.006, -0.004), mat=pad_mat, bevel_w=0.003)


# ---------------------------------------------------------------------------
# Camera, Lighting, Unified Gouache Freestyle & Kuwahara Compositor
# ---------------------------------------------------------------------------

def setup_main_camera(scene, col):
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = CAM_LENS_MM
    cam_data.sensor_width = CAM_SENSOR_MM
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.dof.use_dof = False
    cam_data.clip_start = 0.05
    cam_data.clip_end = 25.0
    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    cam_obj.location = CAM_LOC.copy()
    look_at(cam_obj, CAM_TARGET)
    link_obj(cam_obj, col)
    scene.camera = cam_obj
    return cam_obj


def setup_tool_camera(scene, col, span_x, span_y, center_y):
    cam_data = bpy.data.cameras.new("ToolOrthoCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "VERTICAL"
    cam_data.ortho_scale = span_y
    cam = bpy.data.objects.new("ToolOrthoCam", cam_data)
    cam.location = Vector((0.0, center_y, 0.35))
    cam.rotation_euler = (0.0, 0.0, 0.0)
    link_obj(cam, col)
    scene.camera = cam
    return cam


def add_area_light(col, name, loc, target, energy, color_hex, size_x, size_y=None):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.color = srgb_to_linear(color_hex)[:3]
    if size_y is not None:
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
    else:
        ld.shape = "SQUARE"
        ld.size = size_x
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    look_at(obj, target)
    link_obj(obj, col)
    return obj


def setup_lighting(scene, light_col, dark_mode=False):
    clear_col(light_col)
    bg = scene.world.node_tree.nodes.get("Background")

    if dark_mode:
        # Evening classroom with CONSTANT warm-cream plaster wall: warm fluorescent bar + soft moonlight
        add_area_light(light_col, "BoardFluoBar", (0.0, -0.22, 2.09), (0.0, 0.0, 1.42), 56.0, "#ffd596", 1.12, 0.14)
        add_area_light(light_col, "MoonWindow", (-3.1, -1.7, 2.20), (0.15, 0.0, 1.32), 36.0, "#8eb4e2", 1.8, 1.9)
        add_area_light(light_col, "NightRimBounce", (2.8, -2.4, 1.48), (-0.1, 0.0, 1.35), 14.0, "#a8bdd6", 2.3, 1.9)
        if bg:
            bg.inputs["Color"].default_value = srgb_to_linear("#161d28")
            bg.inputs["Strength"].default_value = 0.055
        scene.view_settings.exposure = -0.56
    else:
        # Warm morning sunlit classroom window key from left + cool sky fill from right
        add_area_light(light_col, "ClassWindowKey", (-3.2, -1.6, 2.30), (0.25, 0.0, 1.32), 540.0, "#ffebd0", 1.5, 1.8)
        add_area_light(light_col, "ClassSkyFill", (3.0, -2.2, 1.85), (-0.1, 0.0, 1.35), 92.0, "#c8ddf2", 2.4, 1.8)
        if bg:
            bg.inputs["Color"].default_value = srgb_to_linear("#c4ced8")
            bg.inputs["Strength"].default_value = 0.10
        scene.view_settings.exposure = -0.18


def should_exclude_freestyle(obj):
    if obj.type not in ("MESH", "CURVE"):
        return False
    if obj.name in EXCLUDE_EXACT:
        return True
    return any(obj.name.startswith(p) for p in EXCLUDE_PREFIXES)


def rebuild_freestyle_exclude(scene):
    col = bpy.data.collections.get("FreestyleExclude")
    if col is None:
        col = bpy.data.collections.new("FreestyleExclude")
        scene.collection.children.link(col)
    for o in list(col.objects):
        col.objects.unlink(o)
    for o in scene.objects:
        if should_exclude_freestyle(o):
            col.objects.link(o)
    return col


def configure_freestyle(scene, dark_mode=False, is_tool=False):
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    fs = scene.view_layers[0].freestyle_settings
    fs.as_render_pass = not is_tool
    fs.crease_angle = math.radians(124.0)
    fs.use_culling = True

    while fs.linesets:
        fs.linesets.remove(fs.linesets[0])

    ls = fs.linesets.new("GouacheInk")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_contour = True
    ls.select_external_contour = True
    ls.select_edge_mark = False
    ls.select_material_boundary = False
    ls.edge_type_combination = "OR"

    excl = rebuild_freestyle_exclude(scene)
    if not is_tool:
        excl.hide_render = False
        ls.select_by_collection = True
        ls.collection = excl
        ls.collection_negation = "EXCLUSIVE"
    else:
        excl.hide_render = True
        ls.select_by_collection = False

    st = ls.linestyle
    st.color = (0.016, 0.012, 0.010)
    st.alpha = 0.56 if dark_mode else 0.72
    st.thickness = 1.35 if is_tool else 2.2
    st.thickness_position = "CENTER"
    st.caps = "ROUND"
    st.chaining = "PLAIN"
    st.use_chaining = True

    while st.geometry_modifiers:
        st.geometry_modifiers.remove(st.geometry_modifiers[0])
    if not is_tool:
        gm = st.geometry_modifiers.new("InkWobble", "SPATIAL_NOISE")
        gm.amplitude = 0.46
        gm.scale = 34.0
        gm.octaves = 2
        gm.smooth = True


def setup_gouache_compositor(scene, enabled=True, kuwahara_size=3.4, kuwahara_mix=0.48):
    if not enabled:
        scene.use_nodes = False
        return
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.location = (-520, 120)

    kuw = nt.nodes.new("CompositorNodeKuwahara")
    kuw.location = (-220, 220)
    kuw.variation = "ANISOTROPIC"
    kuw.inputs["Size"].default_value = float(kuwahara_size)
    kuw.inputs["Uniformity"].default_value = 4
    kuw.inputs["Sharpness"].default_value = 0.55
    kuw.inputs["Eccentricity"].default_value = 1.50
    nt.links.new(rl.outputs["Image"], kuw.inputs["Image"])

    mix = nt.nodes.new("CompositorNodeMixRGB")
    mix.location = (20, 180)
    mix.blend_type = "MIX"
    mix.inputs["Fac"].default_value = kuwahara_mix
    nt.links.new(rl.outputs["Image"], mix.inputs[1])
    nt.links.new(kuw.outputs["Image"], mix.inputs[2])

    over = nt.nodes.new("CompositorNodeAlphaOver")
    over.location = (260, 140)
    over.premul = 0.0
    nt.links.new(mix.outputs["Image"], over.inputs[1])
    nt.links.new(rl.outputs["Freestyle"], over.inputs[2])

    comp = nt.nodes.new("CompositorNodeComposite")
    comp.location = (500, 140)
    nt.links.new(over.outputs["Image"], comp.inputs["Image"])


# ---------------------------------------------------------------------------
# Projection, Scene Meta (with Live UTC Clock & Localized PL/EN Notices)
# ---------------------------------------------------------------------------

def project_uv(scene, cam, pt):
    co = world_to_camera_view(scene, cam, Vector(pt))
    return [round(float(co.x), 6), round(float(1.0 - co.y), 6)]


def project_quad_corners(scene, cam_obj, obj_name):
    """Return exact projected [TL, TR, BR, BL] UV corners of a make_front_quad object."""
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        return None
    mw = obj.matrix_world
    xs = [v.co.x for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    # Local [TL, TR, BR, BL]
    pts = [
        mw @ Vector((x0, 0.0, z1)),
        mw @ Vector((x1, 0.0, z1)),
        mw @ Vector((x1, 0.0, z0)),
        mw @ Vector((x0, 0.0, z0)),
    ]
    return [project_uv(scene, cam_obj, p) for p in pts]


def export_scene_meta(scene, cam_obj):
    bpy.context.view_layer.update()
    lp, rp = LEFT_PANE_RECT, RIGHT_PANE_RECT
    left_corners = [
        project_uv(scene, cam_obj, (lp["x0"], lp["y"], lp["z1"])),
        project_uv(scene, cam_obj, (lp["x1"], lp["y"], lp["z1"])),
        project_uv(scene, cam_obj, (lp["x1"], lp["y"], lp["z0"])),
        project_uv(scene, cam_obj, (lp["x0"], lp["y"], lp["z0"])),
    ]
    right_corners = [
        project_uv(scene, cam_obj, (rp["x0"], rp["y"], rp["z1"])),
        project_uv(scene, cam_obj, (rp["x1"], rp["y"], rp["z1"])),
        project_uv(scene, cam_obj, (rp["x1"], rp["y"], rp["z0"])),
        project_uv(scene, cam_obj, (rp["x0"], rp["y"], rp["z0"])),
    ]

    p_a = project_uv(scene, cam_obj, (0.0, -0.068, TROUGH_FLOOR_TOP_Z))
    p_b = project_uv(scene, cam_obj, (0.10, -0.068, TROUGH_FLOOR_TOP_Z))
    px_per_m = (p_b[0] - p_a[0]) * RENDER_W / 0.10

    c_mid = project_uv(scene, cam_obj, (CLOCK_X, CLOCK_DIAL_Y, CLOCK_Z))
    c_right = project_uv(scene, cam_obj, (CLOCK_X + CLOCK_DIAL_R, CLOCK_DIAL_Y, CLOCK_Z))
    c_top = project_uv(scene, cam_obj, (CLOCK_X, CLOCK_DIAL_Y, CLOCK_Z + CLOCK_DIAL_R))
    rx_px = round(abs(c_right[0] - c_mid[0]) * RENDER_W, 2)
    ry_px = round(abs(c_mid[1] - c_top[1]) * RENDER_H, 2)

    notices = [
        {
            "id": "plan",
            "logicalWidth": 640,
            "logicalHeight": 460,
            "srcPl": "/assets/scenes/chalkboard/notice-plan-pl.webp?v=3",
            "srcEn": "/assets/scenes/chalkboard/notice-plan-en.webp?v=3",
            "corners": project_quad_corners(scene, cam_obj, "Notice_Plan"),
        },
        {
            "id": "wzory",
            "logicalWidth": 520,
            "logicalHeight": 640,
            "srcPl": "/assets/scenes/chalkboard/notice-wzory-pl.webp?v=3",
            "srcEn": "/assets/scenes/chalkboard/notice-wzory-en.webp?v=3",
            "corners": project_quad_corners(scene, cam_obj, "Notice_Wzory"),
        },
        {
            "id": "dyzurni",
            "logicalWidth": 360,
            "logicalHeight": 360,
            "srcPl": "/assets/scenes/chalkboard/notice-dyzurni-pl.webp?v=3",
            "srcEn": "/assets/scenes/chalkboard/notice-dyzurni-en.webp?v=3",
            "corners": project_quad_corners(scene, cam_obj, "Notice_Dyzurni"),
        },
        {
            "id": "chalk-box",
            "logicalWidth": 512,
            "logicalHeight": 256,
            "srcPl": "/assets/scenes/chalkboard/chalk-box-pl.webp?v=3",
            "srcEn": "/assets/scenes/chalkboard/chalk-box-en.webp?v=3",
            "corners": project_quad_corners(scene, cam_obj, "ChalkBoxFront"),
        },
    ]

    def chalk_entry(tool_id, tip_x, angle_deg):
        uv = project_uv(scene, cam_obj, (tip_x, -0.068, TROUGH_FLOOR_TOP_Z + 0.005))
        disp_h = round(0.112 * px_per_m, 2)
        disp_w = round(disp_h * (96.0 / 360.0), 2)
        return {
            "sprite": f"/assets/scenes/chalkboard/tool-gouache-{tool_id}.webp?v=3",
            "tipU": uv[0],
            "tipV": uv[1],
            "angleDeg": angle_deg,
            "spriteW": 96,
            "spriteH": 360,
            "displayW": disp_w,
            "displayH": disp_h,
            "tipAnchorX": 0.50,
            "tipAnchorY": 0.929,
        }

    sp_uv = project_uv(scene, cam_obj, (0.47, -0.068, TROUGH_FLOOR_TOP_Z + 0.015))
    sp_h = round(0.088 * px_per_m, 2)
    sp_w = round(sp_h * (280.0 / 132.0), 2)

    meta = {
        "id": "chalkboard",
        "width": RENDER_W,
        "height": RENDER_H,
        "safeBox": {"uMin": 0.03, "uMax": 0.97, "vMin": 0.03, "vMax": 0.97},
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
        "clock": {
            "centerU": c_mid[0],
            "centerV": c_mid[1],
            "rxPx": rx_px,
            "ryPx": ry_px,
            "mode": "utc",
        },
        "notices": notices,
        "tools": {
            "white-chalk": chalk_entry("white-chalk", -0.22, 88.8),
            "blue-chalk": chalk_entry("blue-chalk", -0.04, 91.0),
            "coral-chalk": chalk_entry("coral-chalk", 0.14, 89.2),
            "chalk-sponge": {
                "sprite": "/assets/scenes/chalkboard/tool-gouache-chalk-sponge.webp?v=3",
                "tipU": sp_uv[0],
                "tipV": sp_uv[1],
                "angleDeg": -0.8,
                "spriteW": 280,
                "spriteH": 132,
                "displayW": sp_w,
                "displayH": sp_h,
                "tipAnchorX": 0.50,
                "tipAnchorY": 0.50,
            },
        },
    }
    meta_path = os.path.join(OUT_DIR, "scene-meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"Wrote {meta_path} (px_per_m={px_per_m:.2f}, clock=({c_mid[0]:.4f},{c_mid[1]:.4f}, r={rx_px}x{ry_px}), notices={len(notices)})")


def save_crops(src_path, tag):
    img = bpy.data.images.load(src_path, check_existing=False)
    w, h = img.size
    pixels = list(img.pixels)
    crops = {
        "bell_high_left": (0.01, 0.00, 0.21, 0.24),
        "corkboard": (0.01, 0.20, 0.22, 0.60),
        "sansevieria_cabinet": (0.00, 0.54, 0.22, 1.00),
        "clock_only": (0.79, 0.20, 0.99, 0.54),
        "globe_cabinet": (0.78, 0.54, 1.00, 1.00),
        "tryptyk_center": (0.19, 0.10, 0.56, 0.42),
    }
    for cname, (u0, v0, u1, v1) in crops.items():
        x0, x1 = max(0, int(u0 * w)), min(w, int(u1 * w))
        y_top, y_bot = max(0, int(v0 * h)), min(h, int(v1 * h))
        bl_y0, bl_y1 = h - y_bot, h - y_top
        cw, ch = x1 - x0, bl_y1 - bl_y0
        if cw <= 0 or ch <= 0:
            continue
        out_img = bpy.data.images.new(f"crop_{cname}", width=cw, height=ch, alpha=False)
        row_buf = [0.0] * (cw * ch * 4)
        for row in range(ch):
            src_row_start = ((bl_y0 + row) * w + x0) * 4
            dst_row_start = (row * cw) * 4
            row_buf[dst_row_start : dst_row_start + cw * 4] = pixels[src_row_start : src_row_start + cw * 4]
        out_img.pixels[:] = row_buf
        out_path = os.path.join(CROP_DIR, f"{tag}_{cname}.png")
        out_img.filepath_raw = out_path
        out_img.file_format = "PNG"
        out_img.save()
        bpy.data.images.remove(out_img)
    bpy.data.images.remove(img)
    print(f"Saved {len(crops)} crops for {tag} into {CROP_DIR}")


# ---------------------------------------------------------------------------
# Main Render Pipeline
# ---------------------------------------------------------------------------

def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", default="light,dark,tools")
    parser.add_argument("--samples", type=int, default=HERO_SAMPLES)
    parser.add_argument("--no-crops", action="store_true")
    args = parser.parse_args(argv)
    modes = {m.strip().lower() for m in args.modes.split(",") if m.strip()}

    scene = reset_scene()
    room_col = get_or_create_collection("RoomScene")
    light_col = get_or_create_collection("Lighting")
    cam_col = get_or_create_collection("MainCam")
    tools_col = get_or_create_collection("ToolsStudio")
    tools_col.hide_render = True

    cam_obj = setup_main_camera(scene, cam_col)

    def build_full_room(dark_mode):
        clear_col(room_col)
        purge_unused_materials()
        build_room_walls(room_col)
        build_tryptyk_chalkboard(room_col)
        build_overhead_lamp(room_col, dark_mode=dark_mode)
        build_corkboard(room_col)
        build_cabinets(room_col)
        build_sansevieria(room_col)
        build_wall_clock(room_col)
        build_polish_school_bell(room_col)
        build_earth_globe(room_col)
        stylize_materials_gouache()
        setup_lighting(scene, light_col, dark_mode=dark_mode)

    if "light" in modes:
        build_full_room(dark_mode=False)
        export_scene_meta(scene, cam_obj)
        configure_freestyle(scene, dark_mode=False, is_tool=False)
        setup_gouache_compositor(scene, enabled=True, kuwahara_size=3.4, kuwahara_mix=0.48)
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        scene.cycles.samples = args.samples
        scene.render.resolution_x = RENDER_W
        scene.render.resolution_y = RENDER_H
        light_path = os.path.join(OUT_DIR, "gouache-light.webp")
        scene.render.filepath = light_path
        bpy.ops.render.render(write_still=True)

        scene.render.resolution_x = PREVIEW_W
        scene.render.resolution_y = PREVIEW_H
        scene.cycles.samples = min(32, args.samples)
        setup_gouache_compositor(scene, enabled=True, kuwahara_size=2.0, kuwahara_mix=0.40)
        scene.render.filepath = os.path.join(OUT_DIR, "gouache-preview.webp")
        bpy.ops.render.render(write_still=True)

        if not args.no_crops:
            save_crops(light_path, "light")

    if "dark" in modes:
        build_full_room(dark_mode=True)
        configure_freestyle(scene, dark_mode=True, is_tool=False)
        setup_gouache_compositor(scene, enabled=True, kuwahara_size=3.4, kuwahara_mix=0.48)
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        scene.cycles.samples = args.samples
        scene.render.resolution_x = RENDER_W
        scene.render.resolution_y = RENDER_H
        dark_path = os.path.join(OUT_DIR, "gouache-dark.webp")
        scene.render.filepath = dark_path
        bpy.ops.render.render(write_still=True)

        if not args.no_crops:
            save_crops(dark_path, "dark")

    if "tools" in modes:
        room_col.hide_render = True
        excl = bpy.data.collections.get("FreestyleExclude")
        if excl:
            excl.hide_render = True
        tools_col.hide_render = False
        setup_gouache_compositor(scene, enabled=False)
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.cycles.samples = TOOL_SAMPLES

        clear_col(light_col)
        add_area_light(light_col, "ToolKey", (-0.18, -0.10, 0.35), (0.0, 0.04, 0.0), 8.5, "#fff2dc", 0.38, 0.38)
        add_area_light(light_col, "ToolFill", (0.20, 0.14, 0.28), (0.0, 0.04, 0.0), 3.6, "#cfe2f5", 0.45, 0.45)

        for tool_id, hex_c in (
            ("white-chalk", "#f5f2eb"),
            ("blue-chalk", "#84c7f0"),
            ("coral-chalk", "#f29c94"),
        ):
            clear_col(tools_col)
            purge_unused_materials()
            build_tool_chalk(tools_col, tool_id, hex_c)
            stylize_materials_gouache()
            setup_tool_camera(scene, tools_col, span_x=0.0298, span_y=0.112, center_y=0.048)
            configure_freestyle(scene, dark_mode=False, is_tool=True)
            scene.view_settings.exposure = -0.05
            scene.render.resolution_x = 96
            scene.render.resolution_y = 360
            scene.render.filepath = os.path.join(OUT_DIR, f"tool-gouache-{tool_id}.webp")
            bpy.ops.render.render(write_still=True)

        clear_col(tools_col)
        purge_unused_materials()
        build_tool_chalk_sponge(tools_col)
        stylize_materials_gouache()
        setup_tool_camera(scene, tools_col, span_x=0.186, span_y=0.088, center_y=0.0)
        configure_freestyle(scene, dark_mode=False, is_tool=True)
        scene.view_settings.exposure = -0.05
        scene.render.resolution_x = 280
        scene.render.resolution_y = 132
        scene.render.filepath = os.path.join(OUT_DIR, "tool-gouache-chalk-sponge.webp")
        bpy.ops.render.render(write_still=True)

    print("Chalkboard classroom v3 gouache build complete.")


if __name__ == "__main__":
    main()
