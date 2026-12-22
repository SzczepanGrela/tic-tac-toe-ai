"""
Build and render Scene #4 v2: Europejski / Polski przedział InterCity zimą (alpine-train)
in Blender 4.5 LTS Cycles using the UNIFIED Gouache + Soft Sepia Ink pipeline.

Major v2 architectural redesign:
  - Seated window-seat 3/4 diagonal POV (NOT straight-on corridor wall!) looking
    forward-right across the compartment toward the opposite row of vis-à-vis seats
    and the angled panoramic window.
  - Unmistakable InterCity compartment props:
      * Pair of ergonomic navy-slate upholstered seats with crisp cream headrest covers
        (antimacassars), side bolsters, contoured armrests & steel pedestals.
      * Overhead brushed-aluminum tubular luggage rack with folded travel bag & 2 reading lamps.
      * Fixed walnut-laminate window table with aluminum rim, stainless flip-out rail trash bin,
        230V/USB outlet, ceramic cocoa mug (steam UV exported), and localized PL/EN ticket card.
      * Gathered burgundy pleated rail curtain, window pull-down sash bar & roller-blind valance.
  - True geometric rounded-rect window cutout on exterior wall x = 0.0 (alpha = 0 inside,
    alpha = 255 everywhere across the compartment interior).
  - Localized smaller rightPane patch on the window glass in true 3D perspective (leaving
    crisp clear glass around top/sides so speeding Alps & catenary poles shine outside!).

Outputs into ../ttt-redesign-preview/assets/scenes/alpine/:
  - gouache-light.webp (2560x1500 RGBA)
  - gouache-dark.webp  (2560x1500 RGBA)
  - gouache-preview.webp (440x258 RGB composited with Alps + catenary mast!)
  - scene-meta.json (v2 with 3-layer parallax strips, condensationMap, breathClouds, windowCorners)
"""

import argparse
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Euler, Vector
from bpy_extras.object_utils import world_to_camera_view

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "ttt-redesign-preview", "assets", "scenes", "alpine")
)
CROP_DIR = os.path.join(SCRIPT_DIR, "alpine_crops")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(CROP_DIR, exist_ok=True)

RENDER_W = 2560
RENDER_H = 1500
PREVIEW_W = 440
PREVIEW_H = 258
HERO_SAMPLES = 64

# Close-to-glass seated passenger POV: head right beside the window (26 cm from x=0),
# looking diagonally forward-right across the near condensation patch & opposite seats.
# (+Y = forward travel direction toward opposite seats, +X = right toward window wall x=0, +Z = up)
CAM_LOC = Vector((-0.26, -0.78, 1.18))
CAM_TARGET = Vector((0.04, 0.18, 1.13))
CAM_LENS_MM = 20.0
CAM_SENSOR_MM = 36.0

# 100% symmetric compartment (bulkheads at y = -1.12 and y = +1.12) and symmetric window cutout
# (1.76 m wide, exact 24 cm pillar on BOTH ends!) extending continuously past our cheek!
WIN_Y0 = -0.88
WIN_Y1 = 0.88
WIN_Z0 = 0.78
WIN_Z1 = 1.76
WIN_R = 0.078
WALL_THICK = 0.11

# Even closer physical play patch beside our near hand (~16-18 cm closer than v3, ~5.0% of window area!)
# Leaves the far & middle window wide open for the real 3D Alpine video loop!
RIGHT_LOGICAL_W = 480
RIGHT_LOGICAL_H = 500
PLAY_Y0 = -0.58
PLAY_Y1 = -0.20
PLAY_Z0 = 1.06
PLAY_Z1 = 1.285
PLAY_X = -0.002

# Compact upright foreground UI zone (clears opposite seat headrests cleanly!)
LEFT_LOGICAL_W = 420
LEFT_LOGICAL_H = 540

# Symmetric fixed window table centered on y = 0.0
TABLE_Z_TOP = 0.745
TABLE_X0 = -0.46
TABLE_X1 = 0.00
TABLE_Y0 = -0.25
TABLE_Y1 = 0.25

# Freestyle exclusions: flat walls/floor/ceiling, diffusers, sip hole, curtain creases
EXCLUDE_EXACT = {
    "CarriageFloor",
    "CarriageCeiling",
    "BulkheadUpper",
    "BulkheadLower",
    "RearBulkhead",
    "CupLidSipHole",
    "LampBulb_0",
    "LampBulb_1",
}
EXCLUDE_PREFIXES = (
    "CurtainFold_",
    "RackBar_",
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
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 8

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.15

    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 92
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True

    world = bpy.data.worlds.new("InterCityWorld")
    world.use_nodes = True
    scene.world = world
    return scene


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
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


def add_bevel(obj, width=0.004, segments=2, angle_deg=30.0):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.harden_normals = False
    return mod


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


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
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


# ---------------------------------------------------------------------------
# Painterly Gouache Materials (Constant Physical Colors in Light & Dark)
# ---------------------------------------------------------------------------

def make_pbr_mat(name, color_hex, roughness=0.64, spec=0.16, metallic=0.0, emission_hex=None, emission_strength=0.0):
    mat, _, bsdf, _ = new_mat(name)
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = srgb_to_linear(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_noise_mat(name, c0, c1, scale_vec=(3.0, 3.0, 3.0), noise_scale=3.2, rough=0.72, spec=0.14, bump_str=0.045):
    mat, nt, bsdf, _ = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale_vec
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.56
    noise.inputs["Distortion"].default_value = 0.25
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = srgb_to_linear(c0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = srgb_to_linear(c1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    if bump_str > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def stylize_materials_gouache():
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
            if any(k in mname for k in ("Aluminum", "Chrome", "Steel", "Brass")):
                n.inputs["Metallic"].default_value = 0.40
                n.inputs["Roughness"].default_value = 0.44
                n.inputs["Specular IOR Level"].default_value = 0.30
            elif "Rubber" in mname:
                n.inputs["Metallic"].default_value = 0.0
                n.inputs["Roughness"].default_value = 0.82
                n.inputs["Specular IOR Level"].default_value = 0.12
            elif "Fabric" in mname or "Curtain" in mname or "Carpet" in mname or "Bag" in mname:
                n.inputs["Roughness"].default_value = 0.86
                n.inputs["Specular IOR Level"].default_value = 0.10
            elif "Ceramic" in mname:
                n.inputs["Roughness"].default_value = 0.48
                n.inputs["Specular IOR Level"].default_value = 0.22
            else:
                if not n.inputs["Roughness"].is_linked:
                    n.inputs["Roughness"].default_value = max(0.52, min(0.84, n.inputs["Roughness"].default_value))
                n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.18)


# ---------------------------------------------------------------------------
# Geometry Helpers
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


def make_lathe(name, col, profile_rz, segs=36, mat=None, center=(0, 0, 0), rot_euler=(0, 0, 0)):
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * s / segs), r * math.sin(2 * math.pi * s / segs), z)) for s in range(segs)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        if len(a) == 1 and len(b) > 1:
            for s in range(segs):
                bm.faces.new((a[0], b[(s + 1) % segs], b[s]))
        elif len(a) > 1 and len(b) == 1:
            for s in range(segs):
                bm.faces.new((a[s], a[(s + 1) % segs], b[0]))
        elif len(a) > 1 and len(b) > 1:
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((a[s], a[sn], b[sn], b[s]))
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
    add_edge_split(obj, 38.0)
    return obj


def rounded_rect_2d(y0, y1, z0, z1, r, per_corner=14):
    r = min(r, (y1 - y0) * 0.45, (z1 - z0) * 0.45)
    corners = [
        (y1 - r, z1 - r, 0.0, math.pi * 0.5),
        (y0 + r, z1 - r, math.pi * 0.5, math.pi),
        (y0 + r, z0 + r, math.pi, math.pi * 1.5),
        (y1 - r, z0 + r, math.pi * 1.5, math.pi * 2.0),
    ]
    pts = []
    for cy, cz, a0, a1 in corners:
        for i in range(per_corner):
            a = a0 + (a1 - a0) * (i / per_corner)
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def project_to_rect(py, pz, cy, cz, oy0, oy1, oz0, oz1):
    dy, dz = py - cy, pz - cz
    ts = []
    if dy > 1e-8:
        ts.append((oy1 - cy) / dy)
    elif dy < -1e-8:
        ts.append((oy0 - cy) / dy)
    if dz > 1e-8:
        ts.append((oz1 - cz) / dz)
    elif dz < -1e-8:
        ts.append((oz0 - cz) / dz)
    t = min(ts)
    return (cy + dy * t, cz + dz * t)


def make_yz_rounded_ring(name, col, inner_pts, pad_out, x_in, x_out, mat, bevel_edges=False):
    n = len(inner_pts)
    bm = bmesh.new()
    v_ii, v_io, v_oi, v_oo = [], [], [], []
    for i in range(n):
        yp, zp = inner_pts[(i - 1) % n]
        yn, zn = inner_pts[(i + 1) % n]
        ty, tz = yn - yp, zn - zp
        tl = math.hypot(ty, tz) or 1.0
        ny, nz = tz / tl, -ty / tl
        y, z = inner_pts[i]
        yo, zo = y + ny * pad_out, z + nz * pad_out
        v_ii.append(bm.verts.new((x_in, y, z)))
        v_io.append(bm.verts.new((x_in, yo, zo)))
        v_oi.append(bm.verts.new((x_out, y, z)))
        v_oo.append(bm.verts.new((x_out, yo, zo)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_ii[i], v_io[i], v_io[ni], v_ii[ni]))
        bm.faces.new((v_oi[ni], v_oo[ni], v_oo[i], v_oi[i]))
        bm.faces.new((v_ii[ni], v_oi[ni], v_oi[i], v_ii[i]))
        bm.faces.new((v_io[i], v_oo[i], v_oo[ni], v_io[ni]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    if bevel_edges:
        add_bevel(obj, 0.0028, 2, angle_deg=35.0)
    else:
        add_edge_split(obj, 42.0)
    return obj


# ---------------------------------------------------------------------------
# Compartment Architecture & Props (PKP IC / SBB / ÖBB InterCity Style)
# ---------------------------------------------------------------------------

def build_compartment_shell(col):
    wall_cream = make_noise_mat("RailWallCream", "#d9d2c4", "#e6dfd2", scale_vec=(1.8, 2.2, 2.0), rough=0.66, spec=0.14, bump_str=0.025)
    wall_lower = make_noise_mat("RailWallTaupe", "#9f9486", "#b3a89a", scale_vec=(2.2, 2.2, 2.0), rough=0.68, spec=0.14, bump_str=0.03)
    walnut = make_noise_mat("RailWalnutTrim", "#633f28", "#8b5d3b", scale_vec=(1.5, 6.0, 2.0), rough=0.56, spec=0.16, bump_str=0.035)
    carpet = make_noise_mat("RailCarpetNavy", "#252d39", "#343e4e", scale_vec=(14.0, 14.0, 4.0), rough=0.90, spec=0.08, bump_str=0.06)
    alu = make_pbr_mat("WindowAluminum", "#b9c2cb", roughness=0.42, spec=0.30, metallic=0.82)
    rubber = make_pbr_mat("WindowRubberGasket", "#24292e", roughness=0.82, spec=0.12)
    chrome = make_pbr_mat("RailChrome", "#d0d6dc", roughness=0.32, spec=0.34, metallic=0.88)
    curtain_mat = make_noise_mat("RailCurtainBurgundy", "#5b2a2d", "#7a3b3e", scale_vec=(3.0, 2.0, 6.0), rough=0.88, spec=0.08, bump_str=0.05)
    brass = make_pbr_mat("RailBrass", "#c49c52", roughness=0.40, spec=0.30, metallic=0.84)

    # 1. Right exterior carriage wall x=0.0 with TRUE geometric rounded-rect window cutout!
    bay_y0, bay_y1 = WIN_Y0 - 0.14, WIN_Y1 + 0.14
    bay_z0, bay_z1 = 0.0, 2.45
    cy = (WIN_Y0 + WIN_Y1) * 0.5
    cz = (WIN_Z0 + WIN_Z1) * 0.5
    hole_pts = rounded_rect_2d(WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1, WIN_R, per_corner=16)
    # Build watertight outer ring on exact rectangle [bay_y0, bay_y1] x [bay_z0, bay_z1]
    # including corner vertices whenever straight window edges skip past top/bottom corners!
    outer_pts = [project_to_rect(py, pz, cy, cz, bay_y0, bay_y1, bay_z0, bay_z1) for py, pz in hole_pts]

    def _rect_side(oy, oz):
        if abs(oy - bay_y1) < 1e-4:
            return 0  # right (Y1)
        if abs(oz - bay_z1) < 1e-4:
            return 1  # top (Z1)
        if abs(oy - bay_y0) < 1e-4:
            return 2  # left (Y0)
        return 3  # bottom (Z0)

    _ccw_corners = [
        (bay_y1, bay_z1),  # after side 0 (Y1) -> side 1 (Z1)
        (bay_y0, bay_z1),  # after side 1 (Z1) -> side 2 (Y0)
        (bay_y0, bay_z0),  # after side 2 (Y0) -> side 3 (Z0)
        (bay_y1, bay_z0),  # after side 3 (Z0) -> side 0 (Y1)
    ]

    bm = bmesh.new()
    v_ii, v_io, v_oi, v_oo = [], [], [], []
    for (py, pz), (oy, oz) in zip(hole_pts, outer_pts):
        v_ii.append(bm.verts.new((0.0, py, pz)))
        v_io.append(bm.verts.new((0.0, oy, oz)))
        v_oi.append(bm.verts.new((WALL_THICK, py, pz)))
        v_oo.append(bm.verts.new((WALL_THICK, oy, oz)))
    n = len(hole_pts)
    for i in range(n):
        ni = (i + 1) % n
        s0 = _rect_side(*outer_pts[i])
        s1 = _rect_side(*outer_pts[ni])
        # Build inner reveal & base quad
        bm.faces.new((v_ii[ni], v_oi[ni], v_oi[i], v_ii[i]))
        if s0 == s1:
            bm.faces.new((v_ii[i], v_io[i], v_io[ni], v_ii[ni]))
            bm.faces.new((v_oi[ni], v_oo[ni], v_oo[i], v_oi[i]))
            bm.faces.new((v_io[i], v_oo[i], v_oo[ni], v_io[ni]))
        else:
            # Walk CCW outer rectangle corners between s0 and s1 so top/bottom wall is 100% solid!
            chain_in = [v_io[i]]
            chain_out = [v_oo[i]]
            cur = s0
            while cur != s1:
                c_y, c_z = _ccw_corners[cur]
                chain_in.append(bm.verts.new((0.0, c_y, c_z)))
                chain_out.append(bm.verts.new((WALL_THICK, c_y, c_z)))
                cur = (cur + 1) % 4
            chain_in.append(v_io[ni])
            chain_out.append(v_oo[ni])
            # Bridge inner hole edge to corner chain via a clean triangle fan
            bm.faces.new((v_ii[i], chain_in[0], chain_in[1], v_ii[ni]))
            bm.faces.new((v_oi[ni], chain_out[1], chain_out[0], v_oi[i]))
            for k in range(1, len(chain_in) - 1):
                bm.faces.new((v_ii[ni], chain_in[k], chain_in[k + 1]))
                bm.faces.new((v_oi[ni], chain_out[k + 1], chain_out[k]))
            for k in range(len(chain_in) - 1):
                bm.faces.new((chain_in[k], chain_out[k], chain_out[k + 1], chain_in[k + 1]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_w = bpy.data.meshes.new("ExteriorWallBayMesh")
    bm.to_mesh(m_w)
    bm.free()
    wall_bay = bpy.data.objects.new("ExteriorWallBay", m_w)
    link_obj(wall_bay, col)
    wall_bay.data.materials.append(wall_cream)

    # Solid side slabs meeting the window bay flush with ZERO coplanar overlap (prevents black Cycles Z-fighting!)
    make_box("ExteriorWallNear", col, (WALL_THICK, 0.80, bay_z1), center=(WALL_THICK * 0.5, bay_y0 - 0.40, bay_z1 * 0.5), mat=wall_cream)
    make_box("ExteriorWallFar", col, (WALL_THICK, 0.60, bay_z1), center=(WALL_THICK * 0.5, bay_y1 + 0.30, bay_z1 * 0.5), mat=wall_cream)
    # Lower taupe dado paneling along window wall below sill
    make_box("ExteriorDado", col, (0.012, 2.30, 0.74), center=(-0.005, 0.0, 0.37), mat=wall_lower)
    make_box("ExteriorWalnutStrip", col, (0.018, 2.30, 0.032), center=(-0.008, 0.0, 0.755), mat=walnut, bevel_w=0.003)

    # Symmetric bulkheads at y = +1.12 (front) and y = -1.12 (behind camera), left aisle wall (x = -2.4), floor & ceiling
    # Terminated flush at x = 0.0 so zero coplanar faces overlap ExteriorWallBay / ExteriorWallFar!
    make_box("BulkheadUpper", col, (2.55, 0.08, 1.75), center=(-1.275, 1.16, 1.63), mat=wall_cream)
    make_box("BulkheadLower", col, (2.55, 0.08, 0.76), center=(-1.275, 1.16, 0.38), mat=wall_lower)
    make_box("BulkheadWalnutStrip", col, (2.55, 0.022, 0.034), center=(-1.275, 1.11, 0.76), mat=walnut, bevel_w=0.003)
    make_box("RearBulkhead", col, (2.55, 0.08, 2.50), center=(-1.275, -1.16, 1.25), mat=wall_lower)
    make_box("CarriageFloor", col, (2.55, 2.40, 0.04), center=(-1.275, 0.0, -0.02), mat=carpet)
    make_box("CarriageCeiling", col, (2.55, 2.40, 0.08), center=(-1.275, 0.0, 2.24), mat=wall_cream)
    make_box("AisleWallBack", col, (0.06, 2.40, 2.50), center=(-2.48, 0.0, 1.20), mat=wall_lower)

    # Window rubber gasket + brushed aluminum inner sash bezel (clean flat normals, zero ripple)
    gasket_obj = make_yz_rounded_ring("WindowRubberGasket", col, hole_pts, pad_out=0.022, x_in=-0.008, x_out=WALL_THICK + 0.004, mat=rubber)
    set_smooth(gasket_obj, False)
    alu_pts = rounded_rect_2d(WIN_Y0 - 0.020, WIN_Y1 + 0.020, WIN_Z0 - 0.020, WIN_Z1 + 0.020, WIN_R + 0.016, per_corner=16)
    make_yz_rounded_ring("WindowAluminumFrame", col, alu_pts, pad_out=0.026, x_in=-0.020, x_out=0.008, mat=alu, bevel_edges=True)

    # Symmetric top roller-blind valance box + slender chrome pull-down window sash handle
    make_box("RollerBlindValance", col, (0.065, 1.84, 0.072), center=(-0.032, 0.0, 1.825), mat=wall_cream, bevel_w=0.005)
    make_box("RollerBlindTrim", col, (0.016, 1.84, 0.012), center=(-0.062, 0.0, 1.792), mat=alu)
    make_box("WindowSashHandle", col, (0.024, 0.16, 0.014), center=(-0.014, 0.0, 1.735), mat=chrome, bevel_w=0.003)

    # Subtle sculpted pleated burgundy rail curtain gathered neatly at the far window edge
    for i in range(5):
        fy = 0.82 + i * 0.036
        fx = -0.042 - (0.018 if i % 2 == 0 else 0.004)
        rad = 0.026 if i % 2 == 0 else 0.020
        make_lathe(
            f"CurtainFold_{i}", col,
            [(0.0, 0.0), (rad * 1.15, 0.04), (rad * 0.72, 0.36), (rad * 1.05, 0.72), (rad * 0.96, 1.04), (0.0, 1.06)],
            segs=16, mat=curtain_mat, center=(fx, fy, 0.74),
        )
    # Brass tie-back band wrapping cleanly around gathered burgundy pleats
    make_box("CurtainTieBack", col, (0.068, 0.215, 0.028), center=(-0.056, 0.90, 1.10), mat=brass, bevel_w=0.004)

    # Brushed-aluminum coat hook on far window pillar
    make_box("CoatHookBase", col, (0.012, 0.042, 0.068), center=(-0.006, 1.055, 1.54), mat=alu, bevel_w=0.002)
    make_box("CoatHookPeg", col, (0.056, 0.012, 0.014), center=(-0.034, 1.055, 1.545), mat=chrome, bevel_w=0.003)


def build_single_intercity_seat(col, tag, cx):
    """Ergonomic PKP IC / ÖBB / SBB navy-slate compartment seat facing -Y."""
    fabric = make_noise_mat("SeatFabricNavy", "#243b57", "#345172", scale_vec=(12.0, 12.0, 12.0), rough=0.88, spec=0.10, bump_str=0.055)
    bolster = make_noise_mat("SeatFabricBolster", "#1c2e45", "#29405e", scale_vec=(12.0, 12.0, 12.0), rough=0.88, spec=0.10, bump_str=0.055)
    headrest = make_noise_mat("SeatAntimacassarCream", "#ebe4d6", "#f7f3ea", scale_vec=(8.0, 8.0, 8.0), rough=0.86, spec=0.08, bump_str=0.03)
    arm_dark = make_pbr_mat("SeatArmCharcoal", "#2b3036", roughness=0.68, spec=0.16)
    walnut = make_noise_mat("RailWalnutTrim", "#633f28", "#8b5d3b", scale_vec=(2.0, 6.0, 2.0), rough=0.56, spec=0.16, bump_str=0.03)
    steel = make_pbr_mat("SeatSteelFrame", "#424a54", roughness=0.46, spec=0.28, metallic=0.68)

    seat_w = 0.50
    seat_y = 0.78
    # Steel pedestal base resting cleanly on floor z=0
    make_box(f"SeatPedestal_{tag}", col, (0.34, 0.28, 0.36), center=(cx, seat_y + 0.04, 0.18), mat=steel, bevel_w=0.008)
    # Sculpted seat cushion
    make_box(f"SeatCushion_{tag}", col, (seat_w, 0.48, 0.12), center=(cx, seat_y - 0.03, 0.42), mat=fabric, bevel_w=0.028)
    # Gently reclined lumbar backrest
    recline = math.radians(-10.0)
    make_box(f"SeatBack_{tag}", col, (seat_w, 0.13, 0.74), center=(cx, seat_y + 0.20, 0.80), rot_euler=(recline, 0.0, 0.0), mat=fabric, bevel_w=0.026)
    # Padded side bolsters along backrest edges
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        make_box(f"SeatBolster_{tag}_{side}", col, (0.085, 0.165, 0.68), center=(cx + sgn * 0.225, seat_y + 0.175, 0.80), rot_euler=(recline, 0.0, 0.0), mat=bolster, bevel_w=0.024)
    # Crisp cream fabric antimacassar headrest cover draped over upper backrest!
    make_box(f"SeatHeadrestCover_{tag}", col, (0.34, 0.150, 0.25), center=(cx, seat_y + 0.232, 1.055), rot_euler=(recline, 0.0, 0.0), mat=headrest, bevel_w=0.016)
    # Sculpted dark charcoal armrests with satin walnut cap
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        ax = cx + sgn * 0.272
        make_box(f"SeatArmPost_{tag}_{side}", col, (0.042, 0.06, 0.21), center=(ax, seat_y + 0.08, 0.54), mat=arm_dark, bevel_w=0.008)
        make_box(f"SeatArmRest_{tag}_{side}", col, (0.058, 0.36, 0.036), center=(ax, seat_y + 0.01, 0.648), mat=arm_dark, bevel_w=0.010)
        make_box(f"SeatArmCap_{tag}_{side}", col, (0.050, 0.31, 0.012), center=(ax, seat_y + 0.00, 0.668), mat=walnut, bevel_w=0.004)


def build_luggage_rack_and_lamps(col, dark_mode=False):
    alu = make_pbr_mat("RackAluminum", "#bec6ce", roughness=0.40, spec=0.30, metallic=0.82)
    brass = make_pbr_mat("LampBrass", "#c8a052", roughness=0.40, spec=0.30, metallic=0.84)
    bulb_str = 24.0 if dark_mode else 1.5
    bulb = make_pbr_mat("LampBulb", "#fff0c8", roughness=0.32, emission_hex="#ffd282", emission_strength=bulb_str)
    bag_mat = make_noise_mat("BagOliveCanvas", "#4f5e4b", "#657660", scale_vec=(8.0, 8.0, 8.0), rough=0.88, spec=0.08, bump_str=0.05)
    leather = make_noise_mat("BagLeatherStrap", "#5e3b24", "#7b4f32", scale_vec=(6.0, 6.0, 6.0), rough=0.62, spec=0.16, bump_str=0.03)

    rack_z = 1.80
    # Side & center mounting brackets on opposite bulkhead y=+1.12
    for i, bx in enumerate((-1.42, -0.72, -0.06)):
        make_box(f"RackBracketArm_{i}", col, (0.032, 0.56, 0.028), center=(bx, 0.84, rack_z), mat=alu, bevel_w=0.005)
        make_box(f"RackBracketStrut_{i}", col, (0.026, 0.032, 0.24), center=(bx, 1.09, rack_z - 0.12), mat=alu, bevel_w=0.004)
        make_box(f"RackBracketLip_{i}", col, (0.030, 0.034, 0.095), center=(bx, 0.57, rack_z + 0.035), mat=alu, bevel_w=0.005)

    # 5 parallel brushed-aluminum tubular rack bars
    for i in range(5):
        by = 0.59 + i * 0.115
        make_lathe(
            f"RackBar_{i}", col,
            [(0.011, 0.0), (0.011, 1.48)],
            segs=16, mat=alu, center=(-1.50, by, rack_z + 0.015), rot_euler=(0.0, math.pi * 0.5, 0.0),
        )

    # Compact olive canvas travel bag resting naturally on the rack
    make_box("TravelBagBody", col, (0.46, 0.27, 0.20), center=(-0.60, 0.84, rack_z + 0.125), rot_euler=(0.0, 0.0, math.radians(6.0)), mat=bag_mat, bevel_w=0.042)
    make_box("TravelBagStrapL", col, (0.028, 0.28, 0.21), center=(-0.72, 0.83, rack_z + 0.125), rot_euler=(0.0, 0.0, math.radians(6.0)), mat=leather, bevel_w=0.006)
    make_box("TravelBagStrapR", col, (0.028, 0.28, 0.21), center=(-0.48, 0.85, rack_z + 0.125), rot_euler=(0.0, 0.0, math.radians(6.0)), mat=leather, bevel_w=0.006)

    # Two individual InterCity reading spotlights mounted under the luggage rack above seats
    for idx, lx in enumerate((-0.38, -0.94)):
        make_box(f"LampMount_{idx}", col, (0.064, 0.088, 0.028), center=(lx, 1.02, rack_z - 0.032), mat=alu, bevel_w=0.005)
        make_lathe(
            f"LampBody_{idx}", col,
            [(0.0, 0.0), (0.026, 0.0), (0.028, 0.048), (0.020, 0.062), (0.0, 0.062)],
            segs=20, mat=brass, center=(lx, 1.00, rack_z - 0.046), rot_euler=(math.radians(24.0), 0.0, 0.0),
        )
        make_lathe(
            f"LampBulb_{idx}", col,
            [(0.0, 0.0), (0.020, 0.0), (0.018, 0.006), (0.0, 0.006)],
            segs=16, mat=bulb, center=(lx, 0.99, rack_z - 0.088), rot_euler=(math.radians(24.0), 0.0, 0.0),
        )


def build_table_and_props(col):
    walnut = make_noise_mat("TableWalnut", "#744b2f", "#9e6d48", scale_vec=(1.8, 4.2, 1.5), rough=0.56, spec=0.18, bump_str=0.03)
    alu = make_pbr_mat("TableAluminumRim", "#bcc4cc", roughness=0.40, spec=0.30, metallic=0.82)
    steel = make_pbr_mat("TrashBinSteel", "#9aa2aa", roughness=0.44, spec=0.28, metallic=0.78)
    dark_trim = make_pbr_mat("OutletCharcoal", "#2c3138", roughness=0.68, spec=0.14)
    cup_white = make_pbr_mat("CupPaperWhite", "#f4f0e8", roughness=0.76, spec=0.12)
    sleeve_kraft = make_noise_mat("CupKraftSleeve", "#9b6c43", "#b88659", scale_vec=(26.0, 26.0, 4.0), rough=0.86, spec=0.10, bump_str=0.06)
    sleeve_seam = make_pbr_mat("CupKraftSeam", "#7a5130", roughness=0.84, spec=0.10)
    lid_white = make_pbr_mat("CupLidWhite", "#f8f6f2", roughness=0.46, spec=0.22)
    sip_dark = make_pbr_mat("CupLidSipHole", "#2b1e16", roughness=0.85, spec=0.08)

    tw = TABLE_X1 - TABLE_X0
    td = TABLE_Y1 - TABLE_Y0
    cx = (TABLE_X0 + TABLE_X1) * 0.5
    cy = (TABLE_Y0 + TABLE_Y1) * 0.5
    make_box("WindowTableTop", col, (tw, td, 0.028), center=(cx, cy, TABLE_Z_TOP - 0.014), mat=walnut, bevel_w=0.008)
    # Brushed-aluminum rail table rim around outer edge
    make_box("TableRimFront", col, (tw, 0.010, 0.032), center=(cx, TABLE_Y0, TABLE_Z_TOP - 0.014), mat=alu, bevel_w=0.002)
    make_box("TableRimLeft", col, (0.010, td, 0.032), center=(TABLE_X0, cy, TABLE_Z_TOP - 0.014), mat=alu, bevel_w=0.002)
    make_box("TableSupportBracket", col, (0.36, 0.042, 0.055), center=(-0.22, cy, TABLE_Z_TOP - 0.055), mat=steel, bevel_w=0.004)

    # Classic stainless-steel flip-out rail trash bin underneath window table
    make_box("TrashBinBody", col, (0.11, 0.24, 0.22), center=(-0.055, cy, 0.54), mat=steel, bevel_w=0.008)
    make_box("TrashBinLip", col, (0.032, 0.22, 0.018), center=(-0.105, cy, 0.648), mat=alu, bevel_w=0.003)
    # 230V / USB rail power outlet plate tucked under window sill forward of table
    make_box("OutletPlate", col, (0.016, 0.11, 0.072), center=(-0.008, 0.48, 0.63), mat=dark_trim, bevel_w=0.003)
    make_box("OutletRing", col, (0.018, 0.042, 0.042), center=(-0.010, 0.455, 0.63), mat=alu, bevel_w=0.004)

    # Classic white-and-brown disposable paper to-go coffee cup (no ticket!)
    mx, my = -0.175, 0.145
    base_z = TABLE_Z_TOP
    cup_prof = [
        (0.0, 0.0),
        (0.029, 0.0),
        (0.030, 0.004),
        (0.043, 0.114),
        (0.0445, 0.117),
        (0.0445, 0.120),
        (0.0415, 0.120),
        (0.041, 0.114),
        (0.0, 0.114),
    ]
    make_lathe("CoffeeCupBody", col, cup_prof, segs=40, mat=cup_white, center=(mx, my, base_z))

    # Corrugated brown kraft cardboard heat sleeve wrapping middle of cone
    sleeve_prof = [
        (0.0342, 0.034),
        (0.0352, 0.0355),
        (0.0418, 0.0865),
        (0.0408, 0.088),
        (0.0398, 0.0865),
        (0.0332, 0.0355),
    ]
    make_lathe("CoffeeCupSleeve", col, sleeve_prof, segs=40, mat=sleeve_kraft, center=(mx, my, base_z))
    # Subtle dark kraft overlapping seam line facing away-left
    make_box("CoffeeCupSleeveSeam", col, (0.004, 0.006, 0.052), center=(mx - 0.037, my + 0.008, base_z + 0.061), rot_euler=(0.0, math.radians(-6.8), math.radians(-12.0)), mat=sleeve_seam)

    # White snap-on plastic dome lid with stepped drinking rim
    lid_prof = [
        (0.0440, 0.114),
        (0.0462, 0.1155),
        (0.0462, 0.1255),
        (0.0448, 0.127),
        (0.0435, 0.127),
        (0.0412, 0.1355),
        (0.0385, 0.136),
        (0.0355, 0.1325),
        (0.0, 0.132),
    ]
    make_lathe("CoffeeCupLid", col, lid_prof, segs=40, mat=lid_white, center=(mx, my, base_z))
    # Small dark oval sip hole on near-passenger edge of lid
    make_lathe("CupLidSipHole", col, [(0.0, 0.0), (0.0065, 0.0), (0.0065, 0.0018), (0.0, 0.0018)], segs=18, mat=sip_dark, center=(mx - 0.012, my - 0.033, base_z + 0.1355))

    return (mx - 0.012, my - 0.033, base_z + 0.138)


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


def add_area_light(col, name, loc, target, energy, color_hex, size_x, size_y=None):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.color = srgb_to_linear(color_hex)[:3]
    ld.shape = "RECTANGLE" if size_y is not None else "SQUARE"
    ld.size = size_x
    if size_y is not None:
        ld.size_y = size_y
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    look_at(obj, target)
    link_obj(obj, col)
    return obj


def setup_lighting(scene, light_col, dark_mode=False):
    clear_col(light_col)
    bg = scene.world.node_tree.nodes.get("Background")
    if dark_mode:
        # Cozy night InterCity: warm overhead reading lamps pooling onto opposite seat & table,
        # cool alpine twilight streaming softly in from the angled window!
        add_area_light(light_col, "SpotWindowSeat", (-0.38, 0.86, 1.66), (-0.36, 0.48, 0.72), 28.0, "#ffcf88", 0.34, 0.34)
        add_area_light(light_col, "SpotMiddleSeat", (-0.94, 0.86, 1.66), (-0.86, 0.68, 0.86), 24.0, "#ffcf88", 0.34, 0.34)
        add_area_light(light_col, "NightWindowMoon", (0.95, 0.0, 1.48), (-0.52, 0.32, 0.95), 42.0, "#8eb4ea", 1.55, 0.95)
        if bg:
            bg.inputs["Color"].default_value = srgb_to_linear("#121a28")
            bg.inputs["Strength"].default_value = 0.05
        scene.view_settings.exposure = -0.32
    else:
        # Crisp winter morning sunlight streaming through the symmetric window
        add_area_light(light_col, "AlpineWinSun", (1.25, 0.0, 1.72), (-0.65, 0.45, 0.88), 275.0, "#f2f7ff", 1.65, 1.0)
        add_area_light(light_col, "CabinCeilingFill", (-0.80, -0.25, 2.08), (-0.42, 0.50, 0.85), 95.0, "#fff0dc", 1.6, 1.4)
        add_area_light(light_col, "BounceWarm", (-1.10, -0.45, 1.10), (-0.15, 0.45, 0.95), 46.0, "#f8ebd6", 1.1, 0.9)
        if bg:
            bg.inputs["Color"].default_value = srgb_to_linear("#c8d6e6")
            bg.inputs["Strength"].default_value = 0.12
        scene.view_settings.exposure = -0.14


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


def configure_freestyle(scene, dark_mode=False):
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    fs = scene.view_layers[0].freestyle_settings
    fs.as_render_pass = True
    fs.crease_angle = math.radians(122.0)
    fs.use_culling = True
    while fs.linesets:
        fs.linesets.remove(fs.linesets[0])
    ls = fs.linesets.new("GouacheInk")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_contour = True
    ls.select_external_contour = True
    ls.edge_type_combination = "OR"
    excl = rebuild_freestyle_exclude(scene)
    excl.hide_render = False
    ls.select_by_collection = True
    ls.collection = excl
    ls.collection_negation = "EXCLUSIVE"
    st = ls.linestyle
    st.color = (0.016, 0.012, 0.010)
    st.alpha = 0.56 if dark_mode else 0.72
    st.thickness = 2.2
    st.thickness_position = "CENTER"
    st.caps = "ROUND"
    st.chaining = "PLAIN"
    st.use_chaining = True
    while st.geometry_modifiers:
        st.geometry_modifiers.remove(st.geometry_modifiers[0])
    gm = st.geometry_modifiers.new("InkWobble", "SPATIAL_NOISE")
    gm.amplitude = 0.44
    gm.scale = 34.0
    gm.octaves = 2
    gm.smooth = True


def setup_gouache_compositor(scene, kuwahara_size=3.4, kuwahara_mix=0.46):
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
# Projection, Scene Meta v2, Preview Composite & Crops
# ---------------------------------------------------------------------------

def project_uv(scene, cam, pt):
    co = world_to_camera_view(scene, cam, Vector(pt))
    return [round(float(co.x), 6), round(float(1.0 - co.y), 6)]


def project_quad_corners(scene, cam_obj, obj_name):
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        return None
    mw = obj.matrix_world
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    x0, x1 = min(xs), max(xs)
    y_val = min(ys)
    z0, z1 = min(zs), max(zs)
    pts = [
        mw @ Vector((x0, y_val, z1)),
        mw @ Vector((x1, y_val, z1)),
        mw @ Vector((x1, y_val, z0)),
        mw @ Vector((x0, y_val, z0)),
    ]
    return [project_uv(scene, cam_obj, p) for p in pts]


def export_scene_meta(scene, cam_obj, mug_steam_pt):
    bpy.context.view_layer.update()

    # Window video bounding box matches build_alpine_loop.py border crop exactly (u in [0.390, 1.000], v in [0, 1])
    p_far_top = project_uv(scene, cam_obj, (0.0, WIN_Y1, WIN_Z1))
    p_far_bot = project_uv(scene, cam_obj, (0.0, WIN_Y1, WIN_Z0))
    u0 = 0.39
    u1 = 1.0
    v0 = 0.0
    v1 = 1.0
    print(f"  far window edge u: top={p_far_top[0]:.4f}, bot={p_far_bot[0]:.4f} (must be > {u0})")

    # Small physical play patch right beside our near hand in true 3D perspective!
    p_near_top = project_uv(scene, cam_obj, (PLAY_X, PLAY_Y0, PLAY_Z1))
    p_far_pt = project_uv(scene, cam_obj, (PLAY_X, PLAY_Y1, PLAY_Z1))
    p_far_pb = project_uv(scene, cam_obj, (PLAY_X, PLAY_Y1, PLAY_Z0))
    p_near_bot = project_uv(scene, cam_obj, (PLAY_X, PLAY_Y0, PLAY_Z0))
    if p_far_pt[0] < p_near_top[0]:
        right_corners = [p_far_pt, p_near_top, p_near_bot, p_far_pb]
    else:
        right_corners = [p_near_top, p_far_pt, p_far_pb, p_near_bot]

    # Compact upright leftPane foreground UI zone (clears opposite seat headrest!)
    left_corners = [
        [0.018, 0.028],
        [0.238, 0.028],
        [0.238, 0.511],
        [0.018, 0.511],
    ]

    steam_uv = project_uv(scene, cam_obj, mug_steam_pt)

    meta = {
        "id": "alpine",
        "width": RENDER_W,
        "height": RENDER_H,
        "safeBox": {"uMin": 0.015, "uMax": 0.985, "vMin": 0.02, "vMax": 0.98},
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
        "window": {
            "u0": round(u0, 6),
            "v0": round(v0, 6),
            "u1": round(u1, 6),
            "v1": round(v1, 6),
            "radiusPx": 0,
            "videoLight": "/assets/scenes/alpine/alpine-loop-light.mp4?v=1",
            "videoDark": "/assets/scenes/alpine/alpine-loop-dark.mp4?v=1",
            "posterLight": "/assets/scenes/alpine/alpine-poster-light.webp?v=1",
            "posterDark": "/assets/scenes/alpine/alpine-poster-dark.webp?v=1",
            "condensationMap": "/assets/scenes/alpine/condensation-patch.webp?v=4",
            "breathCloud1": "/assets/scenes/alpine/breath-cloud-1.webp?v=2",
            "breathCloud2": "/assets/scenes/alpine/breath-cloud-2.webp?v=2",
        },
        "mugSteam": {"u": steam_uv[0], "v": steam_uv[1]},
        "notices": [],
        "tools": {},
    }
    meta_path = os.path.join(OUT_DIR, "scene-meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"Wrote {meta_path}")
    print(f"  window bbox=({u0:.3f},{v0:.3f})..({u1:.3f},{v1:.3f})")
    print(f"  rightPane={right_corners}")
    print(f"  steam={steam_uv}")


def composite_preview_thumbnail(light_path):
    import numpy as np
    fg_img = bpy.data.images.load(light_path, check_existing=False)
    fg_img.scale(PREVIEW_W, PREVIEW_H)
    fg = np.array(fg_img.pixels[:], dtype=np.float32).reshape((PREVIEW_H, PREVIEW_W, 4))
    bpy.data.images.remove(fg_img)

    meta_path = os.path.join(OUT_DIR, "scene-meta.json")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    win = meta["window"]
    wx0 = max(0, int(win["u0"] * PREVIEW_W))
    wx1 = min(PREVIEW_W, int(win["u1"] * PREVIEW_W))
    wy_top = max(0, int(win["v0"] * PREVIEW_H))
    wy_bot = min(PREVIEW_H, int(win["v1"] * PREVIEW_H))
    by0 = PREVIEW_H - wy_bot
    by1 = PREVIEW_H - wy_top
    ww = max(1, wx1 - wx0)
    wh = max(1, by1 - by0)

    poster_path = os.path.join(OUT_DIR, "alpine-poster-light.webp")
    if os.path.exists(poster_path):
        im = bpy.data.images.load(poster_path, check_existing=False)
        im.scale(ww, wh)
        vista = np.array(im.pixels[:], dtype=np.float32).reshape((wh, ww, 4))[:, :, :3]
        bpy.data.images.remove(im)
    else:
        def load_crop(fn, u_start=0.25):
            im = bpy.data.images.load(os.path.join(OUT_DIR, fn), check_existing=False)
            sw, sh = im.size
            src = np.array(im.pixels[:], dtype=np.float32).reshape((sh, sw, 4))
            bpy.data.images.remove(im)
            cw = min(sw, max(1, int(round(sh * (ww / wh)))))
            x0 = int(round(u_start * (sw - cw))) if sw > cw else 0
            sub = src[:, x0 : x0 + cw, :]
            ys = np.clip((np.arange(wh) * sh / wh).astype(np.int32), 0, sh - 1)
            xs = np.clip((np.arange(ww) * cw / ww).astype(np.int32), 0, cw - 1)
            return sub[ys[:, None], xs[None, :], :]
        far = load_crop("alpine-far-light.webp", 0.25)
        mid = load_crop("alpine-mid-light.webp", 0.44)
        vista = mid[:, :, :3] * mid[:, :, 3:4] + far[:, :, :3] * (1.0 - mid[:, :, 3:4])

    bg = np.full((PREVIEW_H, PREVIEW_W, 3), 0.16, dtype=np.float32)
    bg[by0:by1, wx0:wx1, :] = vista
    fa = fg[:, :, 3:4]
    out_rgb = fg[:, :, :3] * fa + bg * (1.0 - fa)
    out_rgba = np.concatenate([np.clip(out_rgb, 0.0, 1.0), np.ones((PREVIEW_H, PREVIEW_W, 1), dtype=np.float32)], axis=2)

    out_img = bpy.data.images.new("AlpinePreviewV4", width=PREVIEW_W, height=PREVIEW_H, alpha=False)
    out_img.pixels[:] = out_rgba.ravel().tolist()
    prev_path = os.path.join(OUT_DIR, "gouache-preview.webp")
    out_img.filepath_raw = prev_path
    out_img.file_format = "WEBP"
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"Saved preview thumbnail: {prev_path}")


def save_crops(src_path, tag):
    img = bpy.data.images.load(src_path, check_existing=False)
    w, h = img.size
    pixels = list(img.pixels)
    crops = {
        "v2_seats_rack": (0.00, 0.00, 0.56, 0.85),
        "v2_table_props": (0.28, 0.58, 0.86, 1.00),
    }
    for cname, (u0, v0, u1, v1) in crops.items():
        x0, x1 = max(0, int(u0 * w)), min(w, int(u1 * w))
        y_top, y_bot = max(0, int(v0 * h)), min(h, int(v1 * h))
        bl_y0, bl_y1 = h - y_bot, h - y_top
        cw, ch = x1 - x0, bl_y1 - bl_y0
        if cw <= 0 or ch <= 0:
            continue
        out_img = bpy.data.images.new(f"crop_{cname}", width=cw, height=ch, alpha=True)
        row_buf = [0.0] * (cw * ch * 4)
        for row in range(ch):
            src_start = ((bl_y0 + row) * w + x0) * 4
            dst_start = (row * cw) * 4
            row_buf[dst_start : dst_start + cw * 4] = pixels[src_start : src_start + cw * 4]
        out_img.pixels[:] = row_buf
        out_path = os.path.join(CROP_DIR, f"{tag}_{cname}.png")
        out_img.filepath_raw = out_path
        out_img.file_format = "PNG"
        out_img.save()
        bpy.data.images.remove(out_img)
    bpy.data.images.remove(img)
    print(f"Saved {len(crops)} crops for {tag}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", default="light,dark")
    parser.add_argument("--samples", type=int, default=HERO_SAMPLES)
    parser.add_argument("--no-crops", action="store_true")
    args = parser.parse_args(argv)
    modes = {m.strip().lower() for m in args.modes.split(",") if m.strip()}

    scene = reset_scene()
    comp_col = get_or_create_collection("Compartment")
    light_col = get_or_create_collection("Lighting")
    cam_col = get_or_create_collection("MainCam")
    cam_obj = setup_main_camera(scene, cam_col)

    def build_compartment(dark_mode):
        clear_col(comp_col)
        purge_unused_materials()
        build_compartment_shell(comp_col)
        build_single_intercity_seat(comp_col, "Window", -0.38)
        build_single_intercity_seat(comp_col, "Middle", -0.94)
        build_luggage_rack_and_lamps(comp_col, dark_mode=dark_mode)
        steam_pt = build_table_and_props(comp_col)
        stylize_materials_gouache()
        setup_lighting(scene, light_col, dark_mode=dark_mode)
        return steam_pt

    if "light" in modes:
        steam_pt = build_compartment(dark_mode=False)
        export_scene_meta(scene, cam_obj, steam_pt)
        configure_freestyle(scene, dark_mode=False)
        setup_gouache_compositor(scene, kuwahara_size=3.4, kuwahara_mix=0.46)
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.cycles.samples = args.samples
        scene.render.resolution_x = RENDER_W
        scene.render.resolution_y = RENDER_H
        light_path = os.path.join(OUT_DIR, "gouache-light.webp")
        scene.render.filepath = light_path
        bpy.ops.render.render(write_still=True)
        composite_preview_thumbnail(light_path)
        if not args.no_crops:
            save_crops(light_path, "light")

    if "dark" in modes:
        build_compartment(dark_mode=True)
        configure_freestyle(scene, dark_mode=True)
        setup_gouache_compositor(scene, kuwahara_size=3.4, kuwahara_mix=0.46)
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.cycles.samples = args.samples
        scene.render.resolution_x = RENDER_W
        scene.render.resolution_y = RENDER_H
        dark_path = os.path.join(OUT_DIR, "gouache-dark.webp")
        scene.render.filepath = dark_path
        bpy.ops.render.render(write_still=True)
        if not args.no_crops:
            save_crops(dark_path, "dark")

    print("InterCity train compartment v2 build complete.")


if __name__ == "__main__":
    main()
