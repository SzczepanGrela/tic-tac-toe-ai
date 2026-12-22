"""
Build and render Scene #2: Biurko z tabletem (tablet-desk) — Starbucks-style Café Table
in Blender 4.5 Cycles HIP using the unified Gouache + Ink contour pipeline.

Units: 1 Blender Unit = 1 meter. Café walnut tabletop sits at Z = 0.0.
Outputs into:
  ../ttt-redesign-preview/assets/scenes/tablet/
    - gouache-light.webp (2560x1500)
    - gouache-dark.webp  (2560x1500)
    - gouache-preview.webp (440x258)
    - tool-gouache-stylus.webp (120x720, transparent RGBA)
    - scene-meta.json

Diagnostic 1:1 PNG crops saved into:
  ./tablet_crops/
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
    os.path.join(SCRIPT_DIR, "..", "ttt-redesign-preview", "assets", "scenes", "tablet")
)
CROP_DIR = os.path.join(SCRIPT_DIR, "tablet_crops")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(CROP_DIR, exist_ok=True)

RENDER_W = 2560
RENDER_H = 1500
PREVIEW_W = 440
PREVIEW_H = 258
HERO_SAMPLES = 96
TOOL_SAMPLES = 64

CAM_LOC = Vector((0.0, -0.205, 0.678))
CAM_TARGET = Vector((0.0, 0.004, 0.008))
CAM_LENS_MM = 40.0
CAM_SENSOR_MM = 36.0

# Logical frontend overlay panes (exact match to CSS #spread-left / #spread-right)
LEFT_LOGICAL_W = 440
LEFT_LOGICAL_H = 680
RIGHT_LOGICAL_W = 520
RIGHT_LOGICAL_H = 680

# iPad sits directly on the warm café tabletop (no felt mat)
TABLE_TOP_Z = 0.0
IPAD_THICK = 0.0066
IPAD_TOP_Z = TABLE_TOP_Z + IPAD_THICK  # 0.0066
SCREEN_Z = IPAD_TOP_Z + 0.0001         # 0.0067
PANE_Z = SCREEN_Z + 0.0002             # 0.0069

LEFT_PANE_RECT = {
    "x0": -0.1465,
    "x1": -0.0135,
    "y0": -0.1035,
    "y1": 0.1035,
    "z": PANE_Z,
}
RIGHT_PANE_RECT = {
    "x0": -0.0115,
    "x1": 0.1465,
    "y0": -0.1035,
    "y1": 0.1035,
    "z": PANE_Z,
}

# Freestyle exclusions (flat wood table, screen, tiny emblems, translucent liquid/ice/lenses, icing)
EXCLUDE_EXACT = {
    "CafeDesk",
    "ScreenSurface",
    "CameraLensDot",
    "CameraLensRing",
    "StylusPadDetail",
    "MatchaLiquid",
    "MatchaEmblemOuter",
    "MatchaEmblemInner",
    "MatchaCupRimLip",
    "MatchaLidCenter",
    "VaseOpeningHole",
}
EXCLUDE_PREFIXES = (
    "IceCube_",
    "GlassesLens_",
    "IcingRibbon_",
    "IcingGlaze_",
)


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
    scene.cycles.transparent_max_bounces = 10

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.18

    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 92
    scene.render.image_settings.color_mode = "RGB"

    world = bpy.data.worlds.new("CafeWorld")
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


def add_edge_split(obj, angle_deg=35.0):
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(angle_deg)
    return mod


def add_bevel(obj, width=0.001, segments=3, angle_deg=28.0):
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


def add_tex_coord(nt, x=-860):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (x, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (x + 180, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return tc, mp


# ---------------------------------------------------------------------------
# Mesh Helpers
# ---------------------------------------------------------------------------

def rounded_rect_pts(x0, x1, y0, y1, r, segs=8):
    r = min(r, (x1 - x0) * 0.49, (y1 - y0) * 0.49)
    corners = [
        (x1 - r, y1 - r, 0.0),
        (x0 + r, y1 - r, math.pi * 0.5),
        (x0 + r, y0 + r, math.pi),
        (x1 - r, y0 + r, math.pi * 1.5),
    ]
    pts = []
    for cx, cy, start_a in corners:
        for i in range(segs + 1):
            a = start_a + (math.pi * 0.5) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def make_rounded_slab(name, col, x0, x1, y0, y1, z0, z1, r=0.012, segs=10, mat=None, chamfer=0.0, edge_split_deg=35.0):
    bm = bmesh.new()
    pts = rounded_rect_pts(x0, x1, y0, y1, r, segs=segs)
    n = len(pts)

    if chamfer > 0.0 and chamfer * 2 < (z1 - z0):
        pts_in = rounded_rect_pts(
            x0 + chamfer, x1 - chamfer, y0 + chamfer, y1 - chamfer, max(0.0005, r - chamfer), segs=segs
        )
        rings = [
            (pts_in, z0),
            (pts, z0 + chamfer),
            (pts, z1 - chamfer),
            (pts_in, z1),
        ]
    else:
        rings = [(pts, z0), (pts, z1)]

    ring_verts = [[bm.verts.new((px, py, z)) for px, py in r_pts] for r_pts, z in rings]
    for k in range(len(ring_verts) - 1):
        a, b = ring_verts[k], ring_verts[k + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((a[i], a[ni], b[ni], b[i]))

    bm.faces.new(list(reversed(ring_verts[0])))
    bm.faces.new(ring_verts[-1])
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
    add_edge_split(obj, edge_split_deg)
    return obj


def make_rounded_frame_ring(name, col, ox0, ox1, oy0, oy1, orad, ix0, ix1, iy0, iy1, irad, z0, z1, segs=10, mat=None):
    bm = bmesh.new()
    outer = rounded_rect_pts(ox0, ox1, oy0, oy1, orad, segs=segs)
    inner = rounded_rect_pts(ix0, ix1, iy0, iy1, irad, segs=segs)
    n = len(outer)

    ob = [bm.verts.new((x, y, z0)) for x, y in outer]
    ot = [bm.verts.new((x, y, z1)) for x, y in outer]
    ib = [bm.verts.new((x, y, z0)) for x, y in inner]
    it = [bm.verts.new((x, y, z1)) for x, y in inner]

    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ob[i], ob[ni], ot[ni], ot[i]))
        bm.faces.new((it[i], it[ni], ib[ni], ib[i]))
        bm.faces.new((ot[i], ot[ni], it[ni], it[i]))
        bm.faces.new((ib[i], ib[ni], ob[ni], ob[i]))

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
    add_edge_split(obj, 34.0)
    return obj


def make_lathe(name, col, profile_rz, segs=48, mat=None, center=(0.0, 0.0, 0.0), edge_split_deg=36.0):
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
                bm.faces.new((ra[0], rb[(i + 1) % segs], rb[i]))
        elif len(ra) > 1 and len(rb) == 1:
            for i in range(segs):
                bm.faces.new((ra[i], ra[(i + 1) % segs], rb[0]))
        elif len(ra) > 1 and len(rb) > 1:
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    add_edge_split(obj, edge_split_deg)
    return obj


def make_tube_along_points(name, col, pts, radii, segs=14, mat=None, closed_caps=True, scale_xy=(1.0, 1.0), edge_split_deg=44.0):
    """Sweep smooth circular/elliptical tube along a 3D polyline."""
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    sx, sy = scale_xy

    prev_up = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(pts):
        pos = Vector(p)
        if i == 0:
            tangent = (Vector(pts[1]) - pos).normalized()
        elif i == n_pts - 1:
            tangent = (pos - Vector(pts[-2])).normalized()
        else:
            tangent = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()

        if abs(tangent.dot(prev_up)) > 0.94:
            ref = Vector((1.0, 0.0, 0.0))
        else:
            ref = prev_up
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()
        prev_up = up

        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ring = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            offset = side * (math.cos(a) * r * sx) + up * (math.sin(a) * r * sy)
            ring.append(bm.verts.new(pos + offset))
        rings.append(ring)

    for k in range(n_pts - 1):
        ra, rb = rings[k], rings[k + 1]
        for j in range(segs):
            nj = (j + 1) % segs
            bm.faces.new((ra[j], ra[nj], rb[nj], rb[j]))

    if closed_caps:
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
    add_edge_split(obj, edge_split_deg)
    return obj


def make_cylinder_between(name, col, p0, p1, r0, r1=None, segs=24, mat=None, hollow_r=None):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    length = diff.length
    mid = (v0 + v1) * 0.5

    bm = bmesh.new()
    if hollow_r is not None and hollow_r > 0:
        z0, z1 = -length * 0.5, length * 0.5
        ob = [bm.verts.new((r0 * math.cos(2 * math.pi * i / segs), r0 * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
        ot = [bm.verts.new((r1 * math.cos(2 * math.pi * i / segs), r1 * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
        ib = [bm.verts.new((hollow_r * math.cos(2 * math.pi * i / segs), hollow_r * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
        it = [bm.verts.new((hollow_r * math.cos(2 * math.pi * i / segs), hollow_r * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((ob[i], ob[ni], ot[ni], ot[i]))
            bm.faces.new((it[i], it[ni], ib[ni], ib[i]))
            bm.faces.new((ot[i], ot[ni], it[ni], it[i]))
            bm.faces.new((ib[i], ib[ni], ob[ni], ob[i]))
    else:
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length
        )
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = mid
    obj.rotation_euler = diff.normalized().to_track_quat("Z", "Y").to_euler()
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    add_edge_split(obj, 38.0)
    return obj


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
    set_smooth(obj, False)
    if bevel_w > 0.0:
        add_bevel(obj, bevel_w, 2)
    return obj


# ---------------------------------------------------------------------------
# Procedural Materials (Café Walnut, Clear Cup, Matcha, Pastry, Eucalyptus)
# ---------------------------------------------------------------------------

def make_simple_matte(name, color_hex, roughness=0.72, spec=0.14, metallic=0.0, emission_hex=None, emission_strength=0.0, coat=0.0):
    mat, _, bsdf, _ = new_mat(name)
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = srgb_to_linear(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def enforce_matte_gouache_materials():
    """Global painterly matte gouache pass: kill glossy clearcoat & mirror reflections."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        mname = mat.name.split(".")[0]
        for n in mat.node_tree.nodes:
            if n.type != "BSDF_PRINCIPLED":
                continue
            n.inputs["Coat Weight"].default_value = 0.0
            n.inputs["Coat Roughness"].default_value = 0.6
            n.inputs["Anisotropic"].default_value = 0.0
            if mname in ("CafeDesk", "CinnamonBunShader", "KraftNapkin"):
                n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.08)
            elif mname in ("IpadScreenMat",):
                n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.05)
                n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, 0.88)
            elif mname in ("SunglassesLensG15", "SpaceSilverAlu", "IpadButtonAlu", "SunglassesRivet"):
                n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.16)
            else:
                n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.12)


def make_clear_shadow_glass_mat(name, tint_hex="#eef6f0", roughness=0.46, ior=1.46, min_opac=0.02, max_opac=0.30):
    """Soft painterly matte-satin Fresnel transparency (zero white mirror rectangles, zero black shadows)."""
    mat, nt, bsdf, out = new_mat(name)
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(tint_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    bsdf.inputs["Coat Weight"].default_value = 0.0
    bsdf.inputs["Transmission Weight"].default_value = 0.0

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (200, 240)
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-120, 320)
    lw.inputs["Blend"].default_value = 0.28

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (120, 400)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (min_opac, min_opac, min_opac, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (max_opac, max_opac, max_opac, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    mix_body = nt.nodes.new("ShaderNodeMixShader")
    mix_body.location = (440, 100)
    nt.links.new(ramp.outputs["Color"], mix_body.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_body.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_body.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (420, 320)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (660, 120)
    out.location = (880, 120)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_body.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_sunglasses_lens_mat(name="SunglassesLensG15"):
    """Matte-satin smoked G-15 green-charcoal sunglasses lens (zero harsh glare)."""
    mat, nt, bsdf, out = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-520, 140)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-340, 140)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Gentle tonal gradient across the smoked lens (painted illustration look)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-120, 160)
    ramp.color_ramp.elements[0].position = -0.06
    ramp.color_ramp.elements[0].color = srgb_to_linear("#18221e")
    ramp.color_ramp.elements[1].position = 0.06
    ramp.color_ramp.elements[1].color = srgb_to_linear("#26342e")
    nt.links.new(sep.outputs["X"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.50
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    bsdf.inputs["Coat Weight"].default_value = 0.0

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (200, 260)
    trans.inputs["Color"].default_value = srgb_to_linear("#2a3631")

    mix_body = nt.nodes.new("ShaderNodeMixShader")
    mix_body.location = (440, 80)
    mix_body.inputs["Fac"].default_value = 0.82
    nt.links.new(trans.outputs["BSDF"], mix_body.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_body.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (420, 300)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (660, 120)
    out.location = (880, 120)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_body.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_cinnamon_bun_mat(name="CinnamonBunShader"):
    """100% matte hand-baked bakery shader: caramelized grooves + crusty mottling + multi-scale crumb bump."""
    mat, nt, bsdf, _ = new_mat(name)
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.location = (-1160, 220)
    attr.attribute_name = "SpiralMask"

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-960, 220)
    nt.links.new(attr.outputs["Color"], sep.inputs["Color"])

    _, mp = add_tex_coord(nt, -1180)
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)

    # Coarse oven-browning mottling
    noise_coarse = nt.nodes.new("ShaderNodeTexNoise")
    noise_coarse.location = (-820, -40)
    noise_coarse.inputs["Scale"].default_value = 88.0
    noise_coarse.inputs["Detail"].default_value = 7.0
    noise_coarse.inputs["Roughness"].default_value = 0.68
    noise_coarse.inputs["Distortion"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise_coarse.inputs["Vector"])

    # Fine porous crumb & baked sugar grain
    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.location = (-820, -280)
    noise_fine.inputs["Scale"].default_value = 340.0
    noise_fine.inputs["Detail"].default_value = 10.0
    noise_fine.inputs["Roughness"].default_value = 0.78
    nt.links.new(mp.outputs["Vector"], noise_fine.inputs["Vector"])

    mix_r = nt.nodes.new("ShaderNodeMath")
    mix_r.operation = "MULTIPLY_ADD"
    mix_r.location = (-620, 180)
    nt.links.new(noise_coarse.outputs["Fac"], mix_r.inputs[0])
    mix_r.inputs[1].default_value = 0.28
    nt.links.new(sep.outputs["Red"], mix_r.inputs[2])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.location = (-390, 220)
    col_ramp.color_ramp.interpolation = "EASE"
    e0 = col_ramp.color_ramp.elements[0]
    e1 = col_ramp.color_ramp.elements[1]
    e0.position = 0.18
    e0.color = srgb_to_linear("#2c1104")  # deep caramelized cinnamon-sugar crease
    e1.position = 0.98
    e1.color = srgb_to_linear("#d49452")  # toasted golden brioche crest
    em1 = col_ramp.color_ramp.elements.new(0.36)
    em1.color = srgb_to_linear("#4e200a")
    em2 = col_ramp.color_ramp.elements.new(0.58)
    em2.color = srgb_to_linear("#944f1c")
    em3 = col_ramp.color_ramp.elements.new(0.78)
    em3.color = srgb_to_linear("#bd7433")
    nt.links.new(mix_r.outputs["Value"], col_ramp.inputs["Fac"])

    # Outer oven-baked crust darkening + fine crumb mottling
    crust_ramp = nt.nodes.new("ShaderNodeValToRGB")
    crust_ramp.location = (-390, -20)
    crust_ramp.color_ramp.elements[0].position = 0.74
    crust_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    crust_ramp.color_ramp.elements[1].position = 0.98
    crust_ramp.color_ramp.elements[1].color = (0.68, 0.46, 0.30, 1.0)
    nt.links.new(sep.outputs["Green"], crust_ramp.inputs["Fac"])

    mult1 = nt.nodes.new("ShaderNodeMix")
    mult1.data_type = "RGBA"
    mult1.blend_type = "MULTIPLY"
    mult1.location = (-120, 160)
    mult1.inputs["Factor"].default_value = 1.0
    nt.links.new(col_ramp.outputs["Color"], mult1.inputs["A"])
    nt.links.new(crust_ramp.outputs["Color"], mult1.inputs["B"])

    crumb_ramp = nt.nodes.new("ShaderNodeValToRGB")
    crumb_ramp.location = (-390, -240)
    crumb_ramp.color_ramp.elements[0].position = 0.25
    crumb_ramp.color_ramp.elements[0].color = (0.80, 0.72, 0.65, 1.0)
    crumb_ramp.color_ramp.elements[1].position = 0.78
    crumb_ramp.color_ramp.elements[1].color = (1.06, 1.02, 0.96, 1.0)
    nt.links.new(noise_fine.outputs["Fac"], crumb_ramp.inputs["Fac"])

    mult2 = nt.nodes.new("ShaderNodeMix")
    mult2.data_type = "RGBA"
    mult2.blend_type = "MULTIPLY"
    mult2.location = (60, 140)
    mult2.inputs["Factor"].default_value = 0.70
    nt.links.new(mult1.outputs["Result"], mult2.inputs["A"])
    nt.links.new(crumb_ramp.outputs["Color"], mult2.inputs["B"])
    nt.links.new(mult2.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 0.0

    # Multi-scale baked crust bump
    bump_sum = nt.nodes.new("ShaderNodeMath")
    bump_sum.operation = "MULTIPLY_ADD"
    bump_sum.location = (-140, -340)
    nt.links.new(noise_coarse.outputs["Fac"], bump_sum.inputs[0])
    bump_sum.inputs[1].default_value = 0.68
    nt.links.new(noise_fine.outputs["Fac"], bump_sum.inputs[2])

    # Subtle hand-drizzled vanilla cream-cheese glaze painted directly onto the crown & upper spiral
    # (zero floating tissue/tape geometry, zero pinch point!)
    rot_m = nt.nodes.new("ShaderNodeMapping")
    rot_m.location = (-1020, 480)
    rot_m.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-26.0))
    nt.links.new(mp.outputs["Vector"], rot_m.inputs["Vector"])

    # Parallel hand-drizzled glaze bands warped organically by coarse oven noise
    drizzle_wave = nt.nodes.new("ShaderNodeTexWave")
    drizzle_wave.location = (-780, 480)
    drizzle_wave.wave_type = "BANDS"
    drizzle_wave.bands_direction = "X"
    drizzle_wave.wave_profile = "SIN"
    drizzle_wave.inputs["Scale"].default_value = 26.0
    drizzle_wave.inputs["Distortion"].default_value = 4.2
    drizzle_wave.inputs["Detail"].default_value = 4.0
    drizzle_wave.inputs["Detail Scale"].default_value = 1.6
    nt.links.new(rot_m.outputs["Vector"], drizzle_wave.inputs["Vector"])

    # Restrict glaze organically to top crown (u < 0.78) so caramelized outer crust stays crisp
    u_mask = nt.nodes.new("ShaderNodeValToRGB")
    u_mask.location = (-620, 680)
    u_mask.color_ramp.elements[0].position = 0.42
    u_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    u_mask.color_ramp.elements[1].position = 0.76
    u_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Green"], u_mask.inputs["Fac"])

    drizzle_ramp = nt.nodes.new("ShaderNodeValToRGB")
    drizzle_ramp.location = (-500, 480)
    drizzle_ramp.color_ramp.interpolation = "EASE"
    drizzle_ramp.color_ramp.elements[0].position = 0.62
    drizzle_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    drizzle_ramp.color_ramp.elements[1].position = 0.80
    drizzle_ramp.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    nt.links.new(drizzle_wave.outputs["Fac"], drizzle_ramp.inputs["Fac"])

    # Combine drizzle bands with soft glaze pool fade over center crest
    icing_fac = nt.nodes.new("ShaderNodeMath")
    icing_fac.operation = "MULTIPLY"
    icing_fac.location = (-220, 560)
    nt.links.new(drizzle_ramp.outputs["Color"], icing_fac.inputs[0])
    nt.links.new(u_mask.outputs["Color"], icing_fac.inputs[1])

    icing_mix = nt.nodes.new("ShaderNodeMix")
    icing_mix.data_type = "RGBA"
    icing_mix.blend_type = "MIX"
    icing_mix.location = (180, 180)
    icing_mix.inputs["B"].default_value = srgb_to_linear("#eee6d4")
    nt.links.new(icing_fac.outputs["Value"], icing_mix.inputs["Factor"])
    nt.links.new(mult2.outputs["Result"], icing_mix.inputs["A"])
    nt.links.new(icing_mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Slightly soften dough bump where icing coats the pastry
    bump_mask = nt.nodes.new("ShaderNodeMath")
    bump_mask.operation = "SUBTRACT"
    bump_mask.location = (-140, -140)
    bump_mask.inputs[0].default_value = 1.0
    nt.links.new(icing_fac.outputs["Value"], bump_mask.inputs[1])

    bump_atten = nt.nodes.new("ShaderNodeMath")
    bump_atten.operation = "MULTIPLY"
    bump_atten.location = (-20, -240)
    nt.links.new(bump_sum.outputs["Value"], bump_atten.inputs[0])
    nt.links.new(bump_mask.outputs["Value"], bump_atten.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (120, -300)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.0016
    nt.links.new(bump_atten.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_cafe_walnut_mat(name="CafeDesk"):
    """Wide-plank warm café walnut-oak tabletop (zero zebra stripes, soft matte satin)."""
    mat, nt, bsdf, _ = new_mat(name)
    tc, mp = add_tex_coord(nt, -1180)
    mp.inputs["Scale"].default_value = (0.9, 4.2, 1.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-740, 140)
    noise.inputs["Scale"].default_value = 4.6
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.60
    noise.inputs["Distortion"].default_value = 0.38
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-540, 220)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 1.6
    wave.inputs["Distortion"].default_value = 4.2
    wave.inputs["Detail"].default_value = 5.0
    wave.inputs["Detail Scale"].default_value = 1.8
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    # Wide planks (~3.5 vertically across viewport) with subtle plank-to-plank shade hash
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-980, -260)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    mul_p = nt.nodes.new("ShaderNodeMath")
    mul_p.operation = "MULTIPLY"
    mul_p.location = (-800, -260)
    mul_p.inputs[1].default_value = 8.8
    nt.links.new(sep.outputs["Y"], mul_p.inputs[0])

    # Plank ID subtle warm shade variation
    flr = nt.nodes.new("ShaderNodeMath")
    flr.operation = "FLOOR"
    flr.location = (-620, -400)
    nt.links.new(mul_p.outputs["Value"], flr.inputs[0])

    wt = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wt.noise_dimensions = "1D"
    wt.location = (-440, -400)
    nt.links.new(flr.outputs["Value"], wt.inputs["W"])

    tint_ramp = nt.nodes.new("ShaderNodeValToRGB")
    tint_ramp.location = (-220, -400)
    tint_ramp.color_ramp.elements[0].position = 0.0
    tint_ramp.color_ramp.elements[0].color = (0.86, 0.84, 0.82, 1.0)
    tint_ramp.color_ramp.elements[1].position = 1.0
    tint_ramp.color_ramp.elements[1].color = (1.06, 1.03, 0.99, 1.0)
    nt.links.new(wt.outputs["Value"], tint_ramp.inputs["Fac"])

    frac = nt.nodes.new("ShaderNodeMath")
    frac.operation = "FRACT"
    frac.location = (-620, -240)
    nt.links.new(mul_p.outputs["Value"], frac.inputs[0])

    sub_mid = nt.nodes.new("ShaderNodeMath")
    sub_mid.operation = "SUBTRACT"
    sub_mid.location = (-440, -240)
    sub_mid.inputs[1].default_value = 0.5
    nt.links.new(frac.outputs["Value"], sub_mid.inputs[0])

    abs_p = nt.nodes.new("ShaderNodeMath")
    abs_p.operation = "ABSOLUTE"
    abs_p.location = (-260, -240)
    nt.links.new(sub_mid.outputs["Value"], abs_p.inputs[0])

    seam_ramp = nt.nodes.new("ShaderNodeValToRGB")
    seam_ramp.location = (-80, -240)
    seam_ramp.color_ramp.elements[0].position = 0.484
    seam_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    seam_ramp.color_ramp.elements[1].position = 0.499
    seam_ramp.color_ramp.elements[1].color = (0.64, 0.58, 0.52, 1.0)
    nt.links.new(abs_p.outputs["Value"], seam_ramp.inputs["Fac"])

    mix_grain = nt.nodes.new("ShaderNodeMath")
    mix_grain.operation = "MULTIPLY_ADD"
    mix_grain.location = (-300, 160)
    nt.links.new(wave.outputs["Fac"], mix_grain.inputs[0])
    mix_grain.inputs[1].default_value = 0.34
    nt.links.new(noise.outputs["Fac"], mix_grain.inputs[2])

    oak_ramp = nt.nodes.new("ShaderNodeValToRGB")
    oak_ramp.location = (-80, 200)
    e0 = oak_ramp.color_ramp.elements[0]
    e1 = oak_ramp.color_ramp.elements[1]
    e0.position = 0.20
    e0.color = srgb_to_linear("#5c3d25")
    e1.position = 0.90
    e1.color = srgb_to_linear("#8a603e")
    em = oak_ramp.color_ramp.elements.new(0.54)
    em.color = srgb_to_linear("#7a5335")
    nt.links.new(mix_grain.outputs["Value"], oak_ramp.inputs["Fac"])

    mult_plank = nt.nodes.new("ShaderNodeMix")
    mult_plank.data_type = "RGBA"
    mult_plank.blend_type = "MULTIPLY"
    mult_plank.location = (60, 120)
    mult_plank.inputs["Factor"].default_value = 1.0
    nt.links.new(oak_ramp.outputs["Color"], mult_plank.inputs["A"])
    nt.links.new(tint_ramp.outputs["Color"], mult_plank.inputs["B"])

    mult_seam = nt.nodes.new("ShaderNodeMix")
    mult_seam.data_type = "RGBA"
    mult_seam.blend_type = "MULTIPLY"
    mult_seam.location = (180, 140)
    mult_seam.inputs["Factor"].default_value = 1.0
    nt.links.new(mult_plank.outputs["Result"], mult_seam.inputs["A"])
    nt.links.new(seam_ramp.outputs["Color"], mult_seam.inputs["B"])
    nt.links.new(mult_seam.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Specular IOR Level"].default_value = 0.09
    bsdf.inputs["Coat Weight"].default_value = 0.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -90)
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_matcha_liquid_mat(name="MatchaLiquid"):
    """Earthy ceremonial matcha green layered vertically on the side and marbled with creamy oat-milk wisps on top."""
    mat, nt, bsdf, _ = new_mat(name)
    tc, mp = add_tex_coord(nt, -1240)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-900, 280)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Side vertical gradient: creamy oat milk at bottom blending upward into earthy matcha
    sub_z = nt.nodes.new("ShaderNodeMath")
    sub_z.operation = "SUBTRACT"
    sub_z.location = (-720, 280)
    sub_z.inputs[1].default_value = 0.020
    nt.links.new(sep.outputs["Z"], sub_z.inputs[0])

    mul_z = nt.nodes.new("ShaderNodeMath")
    mul_z.operation = "MULTIPLY"
    mul_z.location = (-560, 280)
    mul_z.inputs[1].default_value = 10.5
    nt.links.new(sub_z.outputs["Value"], mul_z.inputs[0])

    mp.inputs["Scale"].default_value = (28.0, 28.0, 20.0)
    noise_m = nt.nodes.new("ShaderNodeTexNoise")
    noise_m.location = (-760, -20)
    noise_m.inputs["Scale"].default_value = 2.0
    noise_m.inputs["Detail"].default_value = 8.0
    noise_m.inputs["Roughness"].default_value = 0.64
    noise_m.inputs["Distortion"].default_value = 2.8
    nt.links.new(mp.outputs["Vector"], noise_m.inputs["Vector"])

    swirl_mix = nt.nodes.new("ShaderNodeMath")
    swirl_mix.operation = "MULTIPLY_ADD"
    swirl_mix.location = (-360, 160)
    nt.links.new(noise_m.outputs["Fac"], swirl_mix.inputs[0])
    swirl_mix.inputs[1].default_value = 0.85
    nt.links.new(mul_z.outputs["Value"], swirl_mix.inputs[2])

    side_ramp = nt.nodes.new("ShaderNodeValToRGB")
    side_ramp.location = (-140, 220)
    side_ramp.color_ramp.interpolation = "EASE"
    e0 = side_ramp.color_ramp.elements[0]
    e1 = side_ramp.color_ramp.elements[1]
    e0.position = 0.42
    e0.color = srgb_to_linear("#e2dbc3")
    e1.position = 1.15
    e1.color = srgb_to_linear("#3e6a2a")
    em1 = side_ramp.color_ramp.elements.new(0.68)
    em1.color = srgb_to_linear("#99b277")
    em2 = side_ramp.color_ramp.elements.new(0.92)
    em2.color = srgb_to_linear("#56863d")
    nt.links.new(swirl_mix.outputs["Value"], side_ramp.inputs["Fac"])

    # Dedicated top-surface organic cloud-like oat-milk marbling wisps (zero bullseye rings!)
    top_noise = nt.nodes.new("ShaderNodeTexNoise")
    top_noise.location = (-760, -280)
    top_noise.inputs["Scale"].default_value = 1.45
    top_noise.inputs["Detail"].default_value = 5.5
    top_noise.inputs["Roughness"].default_value = 0.56
    top_noise.inputs["Distortion"].default_value = 3.2
    nt.links.new(mp.outputs["Vector"], top_noise.inputs["Vector"])

    top_ramp = nt.nodes.new("ShaderNodeValToRGB")
    top_ramp.location = (-340, -240)
    top_ramp.color_ramp.interpolation = "EASE"
    te0 = top_ramp.color_ramp.elements[0]
    te1 = top_ramp.color_ramp.elements[1]
    te0.position = 0.34
    te0.color = srgb_to_linear("#3e6b29")  # rich ceremonial matcha green
    te1.position = 0.74
    te1.color = srgb_to_linear("#cdd6b4")  # gentle creamy oat-milk cloud wisps
    tem = top_ramp.color_ramp.elements.new(0.56)
    tem.color = srgb_to_linear("#649147")
    nt.links.new(top_noise.outputs["Fac"], top_ramp.inputs["Fac"])

    # Mask top face cleanly via Geometry Normal.Z
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, 480)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-380, 480)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    top_mask = nt.nodes.new("ShaderNodeValToRGB")
    top_mask.location = (-160, 480)
    top_mask.color_ramp.elements[0].position = 0.55
    top_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    top_mask.color_ramp.elements[1].position = 0.82
    top_mask.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)
    nt.links.new(sep_n.outputs["Z"], top_mask.inputs["Fac"])

    final_mix = nt.nodes.new("ShaderNodeMix")
    final_mix.data_type = "RGBA"
    final_mix.blend_type = "MIX"
    final_mix.location = (80, 160)
    nt.links.new(top_mask.outputs["Color"], final_mix.inputs["Factor"])
    nt.links.new(side_ramp.outputs["Color"], final_mix.inputs["A"])
    nt.links.new(top_ramp.outputs["Color"], final_mix.inputs["B"])
    nt.links.new(final_mix.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    bsdf.inputs["Subsurface Weight"].default_value = 0.0
    bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def make_kraft_napkin_mat(name="KraftNapkin"):
    mat, nt, bsdf, _ = new_mat(name)
    _, mp = add_tex_coord(nt, -820)
    mp.inputs["Scale"].default_value = (130.0, 130.0, 130.0)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.location = (-460, 120)
    n.inputs["Scale"].default_value = 2.4
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-80, 160)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = srgb_to_linear("#ab8256")
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = srgb_to_linear("#c59c70")
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.06

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -120)
    bump.inputs["Strength"].default_value = 0.032
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_pastry_mat(name="CinnamonPastry"):
    mat, nt, bsdf, _ = new_mat(name)
    _, mp = add_tex_coord(nt, -820)
    mp.inputs["Scale"].default_value = (65.0, 65.0, 65.0)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.location = (-460, 120)
    n.inputs["Scale"].default_value = 2.8
    n.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-80, 160)
    e0 = ramp.color_ramp.elements[0]
    e1 = ramp.color_ramp.elements[1]
    e0.position = 0.25
    e0.color = srgb_to_linear("#9e5a26")
    e1.position = 0.86
    e1.color = srgb_to_linear("#d2904d")
    em = ramp.color_ramp.elements.new(0.55)
    em.color = srgb_to_linear("#bd793a")
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -120)
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_tortoiseshell_mat(name="TortoiseshellFrame"):
    mat, nt, bsdf, _ = new_mat(name)
    _, mp = add_tex_coord(nt, -820)
    mp.inputs["Scale"].default_value = (95.0, 95.0, 95.0)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-460, 120)
    vor.inputs["Scale"].default_value = 2.8
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-80, 160)
    e0 = ramp.color_ramp.elements[0]
    e1 = ramp.color_ramp.elements[1]
    e0.position = 0.22
    e0.color = srgb_to_linear("#3b2012")
    e1.position = 0.78
    e1.color = srgb_to_linear("#8f5222")
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    return mat


def make_eucalyptus_leaf_mat(name="EucalyptusLeaf"):
    mat, nt, bsdf, _ = new_mat(name)
    _, mp = add_tex_coord(nt, -760)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.location = (-420, 120)
    n.inputs["Scale"].default_value = 24.0
    n.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-120, 140)
    e0 = ramp.color_ramp.elements[0]
    e1 = ramp.color_ramp.elements[1]
    e0.position = 0.25
    e0.color = srgb_to_linear("#5b8473")
    e1.position = 0.85
    e1.color = srgb_to_linear("#86ae9b")
    em = ramp.color_ramp.elements.new(0.56)
    em.color = srgb_to_linear("#6f9986")
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    bsdf.inputs["Subsurface Weight"].default_value = 0.0
    return mat


def make_ipad_screen_image(dark_mode=False):
    """Crisp 1465x1035 split-view iPadOS canvas texture (true OLED Dark Mode in dark_mode)."""
    w, h = 1465, 1035
    img_name = "IpadScreenCafeDark" if dark_mode else "IpadScreenCafeLight"
    if img_name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[img_name])
    img = bpy.data.images.new(img_name, width=w, height=h, alpha=False, float_buffer=False)

    if dark_mode:
        sidebar_rgb = (0x14 / 255.0, 0x1a / 255.0, 0x26 / 255.0)
        divider_rgb = (0x2a / 255.0, 0x36 / 255.0, 0x4c / 255.0)
        canvas_rgb = (0x0c / 255.0, 0x11 / 255.0, 0x1b / 255.0)
        dot_rgb = (0x28 / 255.0, 0x37 / 255.0, 0x50 / 255.0)
    else:
        sidebar_rgb = (0xee / 255.0, 0xf2 / 255.0, 0xf7 / 255.0)
        divider_rgb = (0xd0 / 255.0, 0xd8 / 255.0, 0xe4 / 255.0)
        canvas_rgb = (0xf8 / 255.0, 0xfa / 255.0, 0xfc / 255.0)
        dot_rgb = (0xbc / 255.0, 0xc8 / 255.0, 0xd8 / 255.0)

    split_x = int(round(w * (0.134 / 0.293)))
    div_half = 3
    dot_pitch = 40

    pixels = [0.0] * (w * h * 4)
    row_buf = []
    for x in range(w):
        if x < split_x - div_half:
            row_buf.extend((*sidebar_rgb, 1.0))
        elif x <= split_x + div_half:
            row_buf.extend((*divider_rgb, 1.0))
        else:
            row_buf.extend((*canvas_rgb, 1.0))

    row_len = w * 4
    for y in range(h):
        off = y * row_len
        pixels[off : off + row_len] = row_buf

    cv_r, cv_g, cv_b = canvas_rgb
    dt_r, dt_g, dt_b = dot_rgb
    dot_r2 = 5.2
    for cy in range(38, h - 28, dot_pitch):
        for cx in range(split_x + 36, w - 28, dot_pitch):
            for dy in range(-3, 4):
                yy = cy + dy
                if yy < 0 or yy >= h:
                    continue
                for dx in range(-3, 4):
                    d2 = dx * dx + dy * dy
                    if d2 > dot_r2:
                        continue
                    xx = cx + dx
                    if xx <= split_x + div_half or xx >= w:
                        continue
                    alpha = max(0.0, min(1.0, (math.sqrt(dot_r2) - math.sqrt(d2)) * 1.15))
                    idx = (yy * w + xx) * 4
                    pixels[idx] = cv_r * (1.0 - alpha) + dt_r * alpha
                    pixels[idx + 1] = cv_g * (1.0 - alpha) + dt_g * alpha
                    pixels[idx + 2] = cv_b * (1.0 - alpha) + dt_b * alpha

    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def make_ipad_screen_mat(dark_mode=False):
    mat, nt, bsdf, _ = new_mat("IpadScreenMat")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-360, 120)
    tex.image = make_ipad_screen_image(dark_mode=dark_mode)
    tex.extension = "EXTEND"

    if dark_mode:
        # Scale down diffuse Base Color (0.10x) so warm overhead light does NOT wash dark OLED screen brown
        dim = nt.nodes.new("ShaderNodeMix")
        dim.data_type = "RGBA"
        dim.blend_type = "MULTIPLY"
        dim.location = (-80, 180)
        dim.inputs["Factor"].default_value = 1.0
        dim.inputs["B"].default_value = (0.10, 0.10, 0.10, 1.0)
        nt.links.new(tex.outputs["Color"], dim.inputs["A"])
        nt.links.new(dim.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.40
        bsdf.inputs["Specular IOR Level"].default_value = 0.04
    else:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.14
        bsdf.inputs["Specular IOR Level"].default_value = 0.05

    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


# ---------------------------------------------------------------------------
# Scene Geometry Builders
# ---------------------------------------------------------------------------

def build_cafe_desk(col):
    wood_mat = make_cafe_walnut_mat("CafeDesk")
    return make_box("CafeDesk", col, (1.40, 1.00, 0.028), center=(0.0, 0.0, -0.014), mat=wood_mat)


def build_ipad_pro(col, dark_mode=False):
    alu_mat = make_simple_matte("SpaceSilverAlu", "#b8bec8", roughness=0.46, spec=0.28, metallic=0.38)
    bezel_mat = make_simple_matte("IpadBezelGlass", "#14171d", roughness=0.56, spec=0.16)
    btn_mat = make_simple_matte("IpadButtonAlu", "#9ea5b1", roughness=0.48, spec=0.26, metallic=0.38)
    pad_mat = make_simple_matte("StylusMagPad", "#2c313a", roughness=0.68, spec=0.10)
    cam_ring_mat = make_simple_matte("CameraRing", "#2c323c", roughness=0.42, spec=0.22)
    cam_dot_mat = make_simple_matte("CameraDot", "#080b12", roughness=0.32, spec=0.28)
    screen_mat = make_ipad_screen_mat(dark_mode=dark_mode)

    make_rounded_slab(
        "IpadChassis", col, -0.156, 0.156, -0.113, 0.113, TABLE_TOP_Z, IPAD_TOP_Z,
        r=0.014, segs=12, mat=alu_mat, chamfer=0.0010, edge_split_deg=34.0
    )
    make_rounded_frame_ring(
        "IpadBezelFrame", col, -0.1535, 0.1535, -0.1105, 0.1105, 0.012,
        -0.1465, 0.1465, -0.1035, 0.1035, 0.006,
        IPAD_TOP_Z - 0.0002, IPAD_TOP_Z + 0.00025, segs=12, mat=bezel_mat
    )

    bm = bmesh.new()
    pts = rounded_rect_pts(-0.1465, 0.1465, -0.1035, 0.1035, 0.006, segs=10)
    verts = [bm.verts.new((px, py, SCREEN_Z)) for px, py in pts]
    face = bm.faces.new(verts)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop in face.loops:
        co = loop.vert.co
        loop[uv_layer].uv = ((co.x + 0.1465) / 0.2930, (co.y + 0.1035) / 0.2070)
    bm.normal_update()
    mesh = bpy.data.meshes.new("ScreenSurfaceMesh")
    bm.to_mesh(mesh)
    bm.free()
    scr = bpy.data.objects.new("ScreenSurface", mesh)
    link_obj(scr, col)
    scr.data.materials.append(screen_mat)
    set_smooth(scr, False)

    make_box("IpadVolUp", col, (0.014, 0.0022, 0.0026), center=(-0.122, 0.1136, TABLE_TOP_Z + 0.0033), mat=btn_mat, bevel_w=0.0004)
    make_box("IpadVolDown", col, (0.014, 0.0022, 0.0026), center=(-0.104, 0.1136, TABLE_TOP_Z + 0.0033), mat=btn_mat, bevel_w=0.0004)
    make_box("IpadPowerBtn", col, (0.0022, 0.018, 0.0026), center=(-0.1566, 0.088, TABLE_TOP_Z + 0.0033), mat=btn_mat, bevel_w=0.0004)
    make_box("StylusPadDetail", col, (0.0012, 0.056, 0.0024), center=(0.1562, 0.0, TABLE_TOP_Z + 0.0033), mat=pad_mat, bevel_w=0.0003)

    make_lathe("CameraLensRing", col, [(0.0, 0.0), (0.0023, 0.0), (0.0023, 0.00018), (0.0, 0.00018)], segs=24, mat=cam_ring_mat, center=(0.0, 0.1070, IPAD_TOP_Z + 0.00022))
    make_lathe("CameraLensDot", col, [(0.0, 0.0), (0.0013, 0.0), (0.0013, 0.00020), (0.0, 0.00020)], segs=20, mat=cam_dot_mat, center=(0.0, 0.1070, IPAD_TOP_Z + 0.00028))


def make_soft_ice_chunk(name, col, center, size_xyz, rot_euler, seed, mat):
    """Smoothly beveled translucent ice cube (zero mirror glare, zero opaque white balls)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=min(sx, sy, sz) * 0.24,
        segments=3,
        profile=0.58,
        affect="EDGES",
        clamp_overlap=True,
    )
    for v in bm.verts:
        nx, ny, nz = v.co.x / sx, v.co.y / sy, v.co.z / sz
        wob = 1.0 + 0.055 * math.sin(nx * 5.2 + seed) * math.cos(ny * 4.8 - seed * 0.6)
        v.co.x *= wob
        v.co.y *= wob
        v.co.z *= (1.0 + 0.04 * math.sin(nz * 5.0 + seed * 1.4))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    link_obj(obj, col)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def build_iced_matcha_cup(col):
    """Starbucks-inspired matte-gouache clear Iced Matcha Latte cup (no logo, zero mirror glare)."""
    cup_mat = make_clear_shadow_glass_mat("IcedCupPlastic", "#eef6f0", roughness=0.46, min_opac=0.02, max_opac=0.28)
    lid_mat = make_clear_shadow_glass_mat("IcedLidPlastic", "#f4f8f5", roughness=0.44, min_opac=0.0, max_opac=0.14)
    ice_mat = make_clear_shadow_glass_mat("IceCubeGlass", "#d8efe0", roughness=0.42, min_opac=0.06, max_opac=0.26)
    matcha_mat = make_matcha_liquid_mat("MatchaLiquid")
    straw_mat = make_simple_matte("StarbucksGreenStraw", "#006a45", roughness=0.68, spec=0.12)
    emblem_green = make_simple_matte("MatchaEmblemGreen", "#006a45", roughness=0.72, spec=0.10)
    emblem_white = make_simple_matte("MatchaEmblemWhite", "#f0ede4", roughness=0.78, spec=0.08)

    cx, cy = 0.232, 0.074
    # Crystal-clear tapered cup (h = 0.118m, thick clear plastic bottom 0.0..0.008m, 2.6cm clear headroom!)
    cup_prof = [
        (0.0, 0.0),
        (0.0285, 0.0),
        (0.0298, 0.003),
        (0.0422, 0.115),
        (0.0434, 0.1165),
        (0.0434, 0.1182),
        (0.0406, 0.1182),
        (0.0398, 0.114),
        (0.0276, 0.008),
        (0.0, 0.008),
    ]
    make_lathe("MatchaCupBody", col, cup_prof, segs=56, mat=cup_mat, center=(cx, cy, 0.0), edge_split_deg=38.0)

    # Subtle embossed horizontal rings on cup wall (classic iced café cup detail)
    for idx_r, zr in enumerate((0.032, 0.056, 0.080)):
        rr = 0.0298 + (0.0422 - 0.0298) * ((zr - 0.003) / 0.112)
        make_lathe(
            f"IceCube_CupRing{idx_r}",
            col,
            [(rr - 0.0002, zr - 0.0006), (rr + 0.0005, zr), (rr - 0.0002, zr + 0.0006)],
            segs=56,
            mat=cup_mat,
            center=(cx, cy, 0.0),
        )

    # Layered iced matcha liquid core (z = 0.0085 .. 0.092m -> visible clear base & headroom!)
    liq_prof = [
        (0.0, 0.0085),
        (0.0262, 0.0085),
        (0.0368, 0.0918),
        (0.0225, 0.0920),
        (0.0, 0.0916),
    ]
    make_lathe("MatchaLiquid", col, liq_prof, segs=56, mat=matcha_mat, center=(cx, cy, 0.0), edge_split_deg=42.0)

    # 6 softly beveled translucent ice cubes partially submerged in marbled matcha
    chunks = [
        ((-0.015, 0.011, 0.0888), (0.0175, 0.0160, 0.0125), (0.32, -0.26, 0.42), 1.1),
        ((0.013, 0.013, 0.0894), (0.0165, 0.0155, 0.0118), (-0.28, 0.24, 1.18), 2.7),
        ((-0.013, -0.013, 0.0890), (0.0170, 0.0158, 0.0122), (0.24, 0.30, 0.85), 4.2),
        ((0.015, -0.011, 0.0885), (0.0158, 0.0148, 0.0115), (-0.22, -0.28, 2.05), 5.8),
        ((-0.001, 0.002, 0.0902), (0.0150, 0.0142, 0.0108), (0.20, 0.36, -0.58), 7.3),
        ((0.002, -0.019, 0.0882), (0.0142, 0.0136, 0.0105), (-0.34, 0.14, 1.62), 9.1),
    ]
    for i, (off, sizes, rot, sd) in enumerate(chunks):
        make_soft_ice_chunk(
            f"IceCube_{i}", col, (cx + off[0], cy + off[1], off[2]), sizes, rot, sd, ice_mat
        )

    # Subtle snap-on sip lid rim (open center with zero veil over the drink!)
    lid_prof = [
        (0.0398, 0.1162),
        (0.0442, 0.1162),
        (0.0445, 0.1186),
        (0.0440, 0.1204),
        (0.0402, 0.1206),
        (0.0395, 0.1194),
        (0.0395, 0.1170),
        (0.0398, 0.1162),
    ]
    make_lathe("MatchaCupRimLip", col, lid_prof, segs=56, mat=lid_mat, center=(cx, cy, 0.0), edge_split_deg=34.0)

    def make_wall_disc(name, r_disc, face_ang_rad, z_mid, mat, radial_bias=0.0005):
        bm = bmesh.new()
        segs = 32
        z_bot, z_top = 0.003, 0.115
        r_bot, r_top = 0.0298, 0.0422

        def map_pt(u_tan, v_z):
            zz = z_mid + v_z
            t = max(0.0, min(1.0, (zz - z_bot) / (z_top - z_bot)))
            rr = r_bot + (r_top - r_bot) * t + radial_bias
            ang = face_ang_rad + u_tan / rr
            return Vector((cx + rr * math.cos(ang), cy + rr * math.sin(ang), zz))

        c_v = bm.verts.new(map_pt(0.0, 0.0))
        ring = [bm.verts.new(map_pt(r_disc * math.cos(2 * math.pi * i / segs), r_disc * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
        for i in range(segs):
            bm.faces.new((c_v, ring[i], ring[(i + 1) % segs]))
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name + "Mesh")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        link_obj(obj, col)
        obj.data.materials.append(mat)
        set_smooth(obj, True)
        return obj

    emblem_ang = math.radians(-128.0)
    make_wall_disc("MatchaEmblemWhite", 0.0155, emblem_ang, 0.064, emblem_white, radial_bias=0.0006)
    make_wall_disc("MatchaEmblemOuter", 0.0132, emblem_ang, 0.064, emblem_green, radial_bias=0.0009)

    make_cylinder_between(
        "MatchaStraw",
        col,
        (cx - 0.005, cy - 0.003, 0.024),
        (cx + 0.014, cy + 0.010, 0.168),
        0.0034,
        0.0034,
        segs=24,
        mat=straw_mat,
        hollow_r=0.0024,
    )


def build_cinnamon_roll_on_napkin(col):
    """Organic hand-baked yeast-dough cinnamon roll (112x112 irregular spiral) with painted cream-cheese drizzle."""
    napkin_mat = make_kraft_napkin_mat("KraftNapkin")
    bun_mat = make_cinnamon_bun_mat("CinnamonBunShader")

    cx, cy = 0.238, -0.072
    nap_yaw = math.radians(14.0)
    nap_h = 0.0016

    nap = make_rounded_slab(
        "KraftNapkin", col, -0.053, 0.053, -0.053, 0.053, 0.0, nap_h,
        r=0.004, segs=6, mat=napkin_mat, chamfer=0.0006, edge_split_deg=34.0
    )
    nap.location = Vector((cx, cy, 0.0))
    nap.rotation_euler = Euler((0.0, 0.0, nap_yaw), "XYZ")

    def outer_r(theta):
        # Multi-harmonic irregular hand-baked outer contour
        return 0.0378 * (
            1.0
            + 0.055 * math.sin(2.0 * theta + 0.5)
            + 0.032 * math.cos(3.0 * theta - 1.1)
            + 0.018 * math.sin(5.0 * theta + 2.0)
            + 0.011 * math.cos(7.0 * theta - 0.4)
        )

    def eval_bun(r, theta):
        R = outer_r(theta)
        u = max(0.0, min(1.0, r / R))
        lx, ly = r * math.cos(theta), r * math.sin(theta)
        # Organic hand-rolled wobble in spiral phase (5 incommensurate harmonics)
        phase_wob = (
            0.095 * math.sin(2.0 * theta + u * 5.2 + 0.3)
            + 0.062 * math.cos(3.0 * theta - u * 4.1 + 1.4)
            + 0.042 * math.sin(5.0 * theta + u * 7.5 - 0.7)
            + 0.028 * math.sin(lx * 145.0 + ly * 112.0)
            + 0.022 * math.cos(lx * 210.0 - ly * 175.0)
        )
        s = (2.85 * u - theta / (2.0 * math.pi) + phase_wob) % 1.0
        ridge = math.pow(max(0.0, math.sin(math.pi * s)), 0.72)
        atten = 1.0 - max(0.0, (u - 0.85) / 0.15) ** 1.6
        if u < 0.87:
            dome = 0.0242 - 0.0046 * (u / 0.87) ** 1.8
        else:
            sk = (u - 0.87) / 0.13
            dome = 0.0196 * math.sqrt(max(0.0, 1.0 - sk * sk))
        # Fine bumpy baked-crust unevenness (±1.1mm pillowy blisters)
        blister = (
            0.00065 * math.sin(lx * 185.0 + 0.4) * math.cos(ly * 165.0 - 0.9)
            + 0.00045 * math.sin((lx + ly) * 290.0 + 1.7)
        ) * atten
        h_val = nap_h + dome + 0.0050 * ridge * atten + blister
        return h_val, ridge, u

    def cinnamon_height_xy(lx, ly):
        return eval_bun(math.hypot(lx, ly), math.atan2(ly, lx))[0]

    n_r, n_t = 112, 112
    bm = bmesh.new()
    v_center = bm.verts.new((cx, cy, eval_bun(0.0, 0.0)[0]))
    rings = []
    ring_meta = []
    for ri in range(1, n_r + 1):
        u = (ri / n_r) ** 0.96
        ring, meta_row = [], []
        for ti in range(n_t):
            theta = 2.0 * math.pi * ti / n_t
            rr = u * outer_r(theta)
            hz, ridge, u_val = eval_bun(rr, theta)
            if ri == n_r:
                hz = nap_h - 0.00025
            ring.append(bm.verts.new((cx + rr * math.cos(theta), cy + rr * math.sin(theta), hz)))
            meta_row.append((ridge, u_val))
        rings.append(ring)
        ring_meta.append(meta_row)

    v_bot = bm.verts.new((cx, cy, nap_h))
    color_layer = bm.loops.layers.color.new("SpiralMask")

    for ti in range(n_t):
        nti = (ti + 1) % n_t
        f = bm.faces.new((v_center, rings[0][ti], rings[0][nti]))
        f.loops[0][color_layer] = (0.0, 0.0, 1.0, 1.0)
        f.loops[1][color_layer] = (ring_meta[0][ti][0], ring_meta[0][ti][1], 1.0, 1.0)
        f.loops[2][color_layer] = (ring_meta[0][nti][0], ring_meta[0][nti][1], 1.0, 1.0)

    for ri in range(n_r - 1):
        ra, rb = rings[ri], rings[ri + 1]
        ma, mb = ring_meta[ri], ring_meta[ri + 1]
        for ti in range(n_t):
            nti = (ti + 1) % n_t
            f = bm.faces.new((ra[ti], rb[ti], rb[nti], ra[nti]))
            f.loops[0][color_layer] = (ma[ti][0], ma[ti][1], 1.0, 1.0)
            f.loops[1][color_layer] = (mb[ti][0], mb[ti][1], 1.0, 1.0)
            f.loops[2][color_layer] = (mb[nti][0], mb[nti][1], 1.0, 1.0)
            f.loops[3][color_layer] = (ma[nti][0], ma[nti][1], 1.0, 1.0)

    outer_ring = rings[-1]
    for ti in range(n_t):
        nti = (ti + 1) % n_t
        f = bm.faces.new((v_bot, outer_ring[nti], outer_ring[ti]))
        for lp in f.loops:
            lp[color_layer] = (0.7, 1.0, 1.0, 1.0)

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("CinnamonBunMesh")
    bm.to_mesh(mesh)
    bm.free()

    bun_obj = bpy.data.objects.new("CinnamonRollDough", mesh)
    link_obj(bun_obj, col)
    bun_obj.data.materials.append(bun_mat)
    set_smooth(bun_obj, True)


def make_eucalyptus_leaf(name, col, radius_xy, mat, loc, rot_euler):
    """Thin slightly cupped round silvery-sage eucalyptus leaf."""
    bm = bmesh.new()
    segs = 18
    c_v = bm.verts.new((0.0, 0.0, -0.0008))
    ring = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        px = radius_xy[0] * math.cos(a)
        py = radius_xy[1] * math.sin(a)
        cup = 0.0014 * ((math.cos(a) ** 2) * 0.4 + 0.6)
        ring.append(bm.verts.new((px, py, cup)))
    for i in range(segs):
        bm.faces.new((c_v, ring[i], ring[(i + 1) % segs]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Give subtle physical thickness via solidify modifier
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    link_obj(obj, col)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.0009
    return obj


def build_eucalyptus_bud_vase(col):
    vase_glaze = make_simple_matte("VaseCreamGlaze", "#ded6c8", roughness=0.72, spec=0.14)
    vase_foot = make_simple_matte("VaseTerracottaFoot", "#bc896b", roughness=0.86, spec=0.08)
    hole_mat = make_simple_matte("VaseOpening", "#2a221c", roughness=0.92, spec=0.05)
    stem_mat = make_simple_matte("EucalyptusStem", "#586048", roughness=0.82, spec=0.10)
    leaf_mat = make_eucalyptus_leaf_mat("EucalyptusLeaf")

    cx, cy = -0.228, 0.072
    # Unglazed terracotta foot band
    make_lathe(
        "VaseFoot",
        col,
        [(0.0, 0.0), (0.0235, 0.0), (0.0255, 0.004), (0.0295, 0.014), (0.0, 0.014)],
        segs=44,
        mat=vase_foot,
        center=(cx, cy, 0.0),
        edge_split_deg=35.0,
    )
    # Matte cream-sand stoneware bottle/bud vase
    vase_prof = [
        (0.0, 0.014),
        (0.0295, 0.014),
        (0.0325, 0.032),
        (0.0305, 0.050),
        (0.0180, 0.068),
        (0.0115, 0.078),
        (0.0122, 0.085),
        (0.0108, 0.0865),
        (0.0086, 0.0865),
        (0.0082, 0.072),
        (0.0, 0.070),
    ]
    make_lathe("VaseBody", col, vase_prof, segs=44, mat=vase_glaze, center=(cx, cy, 0.0), edge_split_deg=36.0)
    make_lathe("VaseOpeningHole", col, [(0.0, 0.080), (0.0083, 0.080), (0.0083, 0.074), (0.0, 0.074)], segs=24, mat=hole_mat, center=(cx, cy, 0.0))

    # 2 graceful thin curving woody stems with airy silvery-sage leaves
    stem_a = [
        (cx - 0.001, cy + 0.001, 0.076),
        (cx + 0.008, cy - 0.008, 0.104),
        (cx + 0.022, cy - 0.022, 0.128),
        (cx + 0.038, cy - 0.034, 0.146),
        (cx + 0.050, cy - 0.044, 0.156),
    ]
    stem_b = [
        (cx - 0.002, cy + 0.002, 0.076),
        (cx - 0.010, cy + 0.008, 0.104),
        (cx - 0.020, cy + 0.016, 0.126),
        (cx - 0.028, cy + 0.022, 0.140),
    ]
    make_tube_along_points("EucStemA", col, stem_a, [0.0020, 0.0018, 0.0016, 0.0014, 0.0012], segs=8, mat=stem_mat)
    make_tube_along_points("EucStemB", col, stem_b, [0.0019, 0.0017, 0.0015, 0.0013], segs=8, mat=stem_mat)

    leaves = [
        # (center, rx_ry, rot_euler)
        ((cx + 0.010, cy - 0.015, 0.112), (0.0115, 0.0105), (0.28, -0.20, 0.4)),
        ((cx + 0.018, cy + 0.001, 0.118), (0.0120, 0.0108), (-0.22, 0.28, 1.3)),
        ((cx + 0.026, cy - 0.031, 0.134), (0.0128, 0.0112), (0.34, 0.12, -0.5)),
        ((cx + 0.034, cy - 0.014, 0.139), (0.0120, 0.0110), (-0.18, -0.30, 0.9)),
        ((cx + 0.042, cy - 0.041, 0.149), (0.0110, 0.0100), (0.25, 0.20, 2.0)),
        ((cx + 0.053, cy - 0.044, 0.158), (0.0098, 0.0090), (0.15, -0.24, 0.7)),
        ((cx - 0.010, cy + 0.018, 0.112), (0.0112, 0.0102), (0.26, 0.18, 1.2)),
        ((cx - 0.020, cy + 0.006, 0.118), (0.0116, 0.0106), (-0.28, -0.22, -0.4)),
        ((cx - 0.021, cy + 0.025, 0.131), (0.0114, 0.0102), (0.22, -0.26, 2.2)),
        ((cx - 0.028, cy + 0.014, 0.136), (0.0108, 0.0098), (-0.20, 0.30, 0.5)),
        ((cx - 0.033, cy + 0.026, 0.144), (0.0096, 0.0088), (0.18, 0.18, -1.0)),
        ((cx + 0.004, cy + 0.006, 0.104), (0.0105, 0.0096), (-0.30, 0.14, 0.2)),
    ]
    for i, (loc, rxy, rot) in enumerate(leaves):
        make_eucalyptus_leaf(f"EucLeaf_{i}", col, rxy, leaf_mat, loc, rot)


def build_folded_glasses(col):
    """Matte-satin dark tortoiseshell/espresso sunglasses with smoked G-15 lenses (zero harsh glare)."""
    frame_mat = make_simple_matte("SunglassesFrame", "#241711", roughness=0.66, spec=0.12, coat=0.0)
    silver_mat = make_simple_matte("SunglassesRivet", "#aeb6be", roughness=0.56, spec=0.16, metallic=0.30)
    lens_mat = make_sunglasses_lens_mat("SunglassesLensG15")

    cx, cy = -0.236, -0.015
    yaw = math.radians(74.0)
    rot_m = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()

    def to_world(lx, ly, lz):
        return Vector((cx, cy, 0.0)) + rot_m @ Vector((lx, ly, lz))

    def build_rim(name, ox):
        segs = 44
        pts = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rx = 0.0235 * math.cos(a)
            # Wayfarer/panto subtle flat brow + rounded cheek curve
            ry = (0.0205 if math.sin(a) < 0 else 0.0170) * math.sin(a)
            pts.append(to_world(ox + rx, ry, 0.0046))
        pts.append(pts[0])
        make_tube_along_points(name, col, pts, 0.0028, segs=12, mat=frame_mat, closed_caps=False)

        bm = bmesh.new()
        cv = bm.verts.new(to_world(ox, 0.0, 0.0046))
        ring = [bm.verts.new(p) for p in pts[:-1]]
        for i in range(segs):
            bm.faces.new((cv, ring[i], ring[(i + 1) % segs]))
        bm.normal_update()
        mesh = bpy.data.meshes.new(name + "LensMesh")
        bm.to_mesh(mesh)
        bm.free()
        lens = bpy.data.objects.new(f"GlassesLens_{name}", mesh)
        link_obj(lens, col)
        lens.data.materials.append(lens_mat)
        set_smooth(lens, True)

    build_rim("GlassesRimL", -0.031)
    build_rim("GlassesRimR", 0.031)

    # Classic keyhole-style dark acetate brow bridge
    bridge_pts = [
        to_world(-0.009, 0.008, 0.0052),
        to_world(0.0, 0.010, 0.0062),
        to_world(0.009, 0.008, 0.0052),
    ]
    make_tube_along_points("GlassesBridge", col, bridge_pts, 0.0024, segs=10, mat=frame_mat)

    # Folded slim sunglasses arms with brushed silver corner rivets
    t_left = [
        to_world(-0.055, 0.010, 0.0054),
        to_world(-0.051, 0.012, 0.0098),
        to_world(-0.010, 0.010, 0.0132),
        to_world(0.040, 0.005, 0.0144),
        to_world(0.058, -0.002, 0.0132),
    ]
    t_right = [
        to_world(0.055, 0.010, 0.0054),
        to_world(0.050, 0.012, 0.0088),
        to_world(0.006, 0.003, 0.0104),
        to_world(-0.040, -0.007, 0.0100),
        to_world(-0.057, -0.014, 0.0088),
    ]
    make_tube_along_points("GlassesTempleL", col, t_left, [0.0020, 0.0020, 0.0019, 0.0020, 0.0024], segs=10, mat=frame_mat)
    make_tube_along_points("GlassesTempleR", col, t_right, [0.0020, 0.0020, 0.0019, 0.0020, 0.0024], segs=10, mat=frame_mat)
    make_box("GlassesHingeL", col, (0.0052, 0.0036, 0.0034), center=to_world(-0.055, 0.010, 0.0050), rot_euler=(0, 0, yaw), mat=silver_mat, bevel_w=0.0005)
    make_box("GlassesHingeR", col, (0.0052, 0.0036, 0.0034), center=to_world(0.055, 0.010, 0.0050), rot_euler=(0, 0, yaw), mat=silver_mat, bevel_w=0.0005)


# ---------------------------------------------------------------------------
# Tool Sprite: Matte-White Magnetic Stylus
# ---------------------------------------------------------------------------

def build_tool_stylus(col):
    body_mat = make_simple_matte("StylusMatteWhite", "#f0f3f7", roughness=0.58, spec=0.18)
    nib_mat = make_simple_matte("StylusTipGray", "#929dad", roughness=0.66, spec=0.16)
    band_mat = make_simple_matte("StylusSilverRing", "#c3cad5", roughness=0.44, spec=0.30, metallic=0.42)

    def make_y_lathe(name, prof_ry, mat, flat_facet=False):
        bm = bmesh.new()
        segs = 32
        rings = []
        for r, y in prof_ry:
            if r <= 1e-6:
                rings.append([bm.verts.new((0.0, y, 0.0))])
            else:
                ring = []
                for i in range(segs):
                    a = 2.0 * math.pi * i / segs
                    px = r * math.cos(a)
                    pz = r * math.sin(a)
                    if flat_facet and 0.024 <= y <= 0.146 and px > r * 0.86:
                        if y < 0.038:
                            u = (y - 0.024) / 0.014
                        elif y > 0.132:
                            u = (0.146 - y) / 0.014
                        else:
                            u = 1.0
                        blend = u * u * (3.0 - 2.0 * u)
                        px = px * (1.0 - blend) + (r * 0.86) * blend
                    ring.append(bm.verts.new((px, y, pz)))
                rings.append(ring)

        for k in range(len(rings) - 1):
            ra, rb = rings[k], rings[k + 1]
            if len(ra) == 1 and len(rb) > 1:
                for i in range(segs):
                    bm.faces.new((ra[0], rb[i], rb[(i + 1) % segs]))
            elif len(ra) > 1 and len(rb) == 1:
                for i in range(segs):
                    bm.faces.new((ra[i], rb[0], ra[(i + 1) % segs]))
            else:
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
        link_obj(obj, col)
        obj.data.materials.append(mat)
        set_smooth(obj, True)
        add_edge_split(obj, 40.0)
        return obj

    make_y_lathe("StylusNib", [(0.0, 0.0), (0.0009, 0.0006), (0.0018, 0.0050), (0.0, 0.0050)], nib_mat)
    make_y_lathe(
        "StylusBody",
        [
            (0.0, 0.0049), (0.0018, 0.0049), (0.0044, 0.0172), (0.0044, 0.0240),
            (0.0044, 0.0310), (0.0044, 0.0380), (0.0044, 0.1320), (0.0044, 0.1390),
            (0.0044, 0.1460), (0.0044, 0.1595), (0.0041, 0.1628), (0.0031, 0.1650),
            (0.0016, 0.1658), (0.0, 0.1660),
        ],
        body_mat,
        flat_facet=True,
    )
    make_y_lathe("StylusRing", [(0.0, 0.1558), (0.00448, 0.1558), (0.00448, 0.1580), (0.0, 0.1580)], band_mat)


# ---------------------------------------------------------------------------
# Camera, Lighting, Freestyle, Compositor
# ---------------------------------------------------------------------------

def setup_main_camera(scene, col):
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = CAM_LENS_MM
    cam_data.sensor_width = CAM_SENSOR_MM
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.dof.use_dof = False
    cam_data.clip_start = 0.01
    cam_data.clip_end = 10.0

    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    cam_obj.location = CAM_LOC.copy()
    look_at(cam_obj, CAM_TARGET)
    link_obj(cam_obj, col)
    scene.camera = cam_obj
    return cam_obj


def setup_tool_camera(scene, col, span_y, center_y):
    cam_data = bpy.data.cameras.new("ToolOrthoCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "VERTICAL"
    cam_data.ortho_scale = span_y

    cam = bpy.data.objects.new("ToolOrthoCam", cam_data)
    cam.location = Vector((0.0, center_y, 0.45))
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


def add_spot_light(col, name, loc, target, energy, color_hex, spot_deg, blend, soft_size):
    ld = bpy.data.lights.new(name=name, type="SPOT")
    ld.energy = energy
    ld.color = srgb_to_linear(color_hex)[:3]
    ld.spot_size = math.radians(spot_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = soft_size
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    look_at(obj, target)
    link_obj(obj, col)
    return obj


def setup_lighting(scene, light_col, dark_mode=False):
    clear_col(light_col)
    bg = scene.world.node_tree.nodes.get("Background")

    if dark_mode:
        # Cozy evening café: warm Edison-bulb overhead pendant pool + moody corners (left/right props legible)
        add_spot_light(
            light_col,
            "CafePendantLight",
            (-0.04, 0.03, 0.48),
            (0.01, -0.01, 0.01),
            energy=36.0,
            color_hex="#ffba66",
            spot_deg=78.0,
            blend=0.88,
            soft_size=0.060,
        )
        add_area_light(light_col, "MoonWindow", (0.64, 0.34, 0.72), (0.0, 0.0, 0.01), 2.1, "#7095cc", 0.95)
        add_area_light(light_col, "DeskAmbientBounce", (-0.52, -0.36, 0.65), (0.0, 0.0, 0.01), 1.0, "#90a6c2", 1.30)
        if bg:
            bg.inputs["Color"].default_value = srgb_to_linear("#070b16")
            bg.inputs["Strength"].default_value = 0.024
        scene.view_settings.exposure = -0.78
    else:
        # Warm directional morning café side-window key from top-left + cool bottom-right fill
        add_area_light(light_col, "WindowKey", (-0.78, 0.34, 0.54), (0.05, -0.02, 0.01), 44.0, "#ffe8c8", 0.58, 0.44)
        add_area_light(light_col, "CoolSkyFill", (0.70, -0.36, 0.66), (-0.02, 0.0, 0.02), 6.0, "#bcd2ea", 1.45)
        if bg:
            bg.inputs["Color"].default_value = srgb_to_linear("#b2bfcf")
            bg.inputs["Strength"].default_value = 0.10
        scene.view_settings.exposure = -0.22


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
    st.color = (0.016, 0.014, 0.018)
    st.alpha = 0.70 if dark_mode else 0.84
    st.thickness = 1.35 if is_tool else 2.9
    st.thickness_position = "CENTER"
    st.caps = "ROUND"
    st.chaining = "PLAIN"
    st.use_chaining = True

    while st.geometry_modifiers:
        st.geometry_modifiers.remove(st.geometry_modifiers[0])
    if not is_tool:
        gm = st.geometry_modifiers.new("InkWobble", "SPATIAL_NOISE")
        gm.amplitude = 0.55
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
# Projection, UV Bounds & Crops
# ---------------------------------------------------------------------------

def project_uv(scene, cam, pt):
    co = world_to_camera_view(scene, cam, Vector(pt))
    return [round(float(co.x), 6), round(float(1.0 - co.y), 6)]


def export_scene_meta(scene, cam_obj):
    lp, rp = LEFT_PANE_RECT, RIGHT_PANE_RECT
    left_corners = [
        project_uv(scene, cam_obj, (lp["x0"], lp["y1"], lp["z"])),
        project_uv(scene, cam_obj, (lp["x1"], lp["y1"], lp["z"])),
        project_uv(scene, cam_obj, (lp["x1"], lp["y0"], lp["z"])),
        project_uv(scene, cam_obj, (lp["x0"], lp["y0"], lp["z"])),
    ]
    right_corners = [
        project_uv(scene, cam_obj, (rp["x0"], rp["y1"], rp["z"])),
        project_uv(scene, cam_obj, (rp["x1"], rp["y1"], rp["z"])),
        project_uv(scene, cam_obj, (rp["x1"], rp["y0"], rp["z"])),
        project_uv(scene, cam_obj, (rp["x0"], rp["y0"], rp["z"])),
    ]

    tip_world = (0.174, -0.098, TABLE_TOP_Z + 0.0044)
    tail_world = (0.174, 0.068, TABLE_TOP_Z + 0.0044)
    tip_uv = project_uv(scene, cam_obj, tip_world)
    tail_uv = project_uv(scene, cam_obj, tail_world)
    dx_px = (tail_uv[0] - tip_uv[0]) * RENDER_W
    dy_px = (tail_uv[1] - tip_uv[1]) * RENDER_H
    length_px = math.hypot(dx_px, dy_px)
    angle_deg = math.degrees(math.atan2(dx_px, -dy_px))

    display_h = round(length_px / (0.166 / 0.180), 2)
    display_w = round(display_h * (120.0 / 720.0), 2)

    meta = {
        "id": "tablet",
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
        "tools": {
            "stylus": {
                "sprite": "/assets/scenes/tablet/tool-gouache-stylus.webp?v=2",
                "tipU": tip_uv[0],
                "tipV": tip_uv[1],
                "tailU": tail_uv[0],
                "tailV": tail_uv[1],
                "angleDeg": round(angle_deg, 2),
                "lengthPx": round(length_px, 2),
                "spriteW": 120,
                "spriteH": 720,
                "displayW": display_w,
                "displayH": display_h,
                "tipAnchorX": 0.50,
                "tipAnchorY": 0.96,
            }
        },
    }

    out_path = os.path.join(OUT_DIR, "scene-meta.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("EXPORTED_META", out_path, json.dumps(meta["tools"]["stylus"]))
    return meta


def print_uv_bounds(scene, cam_obj):
    bpy.context.view_layer.update()
    groups = {
        "MATCHA": ("MatchaCupBody", "MatchaCupRimLip", "MatchaStraw"),
        "CINNAMON": ("KraftNapkin", "CinnamonRollDough"),
        "GLASSES": ("GlassesRimL", "GlassesRimR", "GlassesTempleL"),
        "IPAD": ("IpadChassis", "IpadBezelFrame", "ScreenSurface"),
    }
    for label, names in groups.items():
        u_vals, v_vals = [], []
        for nm in names:
            obj = bpy.data.objects.get(nm)
            if obj and obj.type == "MESH":
                mw = obj.matrix_world
                for v in obj.data.vertices:
                    uv = project_uv(scene, cam_obj, mw @ v.co)
                    u_vals.append(uv[0])
                    v_vals.append(uv[1])
        if u_vals:
            print(f"UV_BOUNDS_{label} u=[{min(u_vals):.4f},{max(u_vals):.4f}] v=[{min(v_vals):.4f},{max(v_vals):.4f}]")


def save_crops(img_path, prefix="light"):
    img = bpy.data.images.load(img_path, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = list(img.pixels[:])
    bpy.data.images.remove(img)

    crops = {
        "matcha": (0.76, 0.02, 0.99, 0.44),
        "cinnamon": (0.77, 0.56, 0.99, 0.92),
        "glasses": (0.03, 0.34, 0.21, 0.78),
    }

    for cname, (u0, v0, u1, v1) in crops.items():
        x0, x1 = max(0, int(u0 * w)), min(w, int(u1 * w))
        y_top, y_bot = int((1.0 - v0) * h), int((1.0 - v1) * h)
        y0, y1 = max(0, min(y_bot, y_top)), min(h, max(y_bot, y_top))
        cw, ch = x1 - x0, y1 - y0
        if cw <= 0 or ch <= 0:
            continue
        out_img = bpy.data.images.new(f"crop_{cname}", width=cw, height=ch, alpha=False)
        out_px = [0.0] * (cw * ch * 4)
        for row in range(ch):
            src_off = ((y0 + row) * w + x0) * 4
            dst_off = row * cw * 4
            out_px[dst_off : dst_off + cw * 4] = buf[src_off : src_off + cw * 4]
        out_img.pixels.foreach_set(out_px)
        out_img.filepath_raw = os.path.join(CROP_DIR, f"{prefix}_{cname}.png")
        out_img.file_format = "PNG"
        out_img.save()
        bpy.data.images.remove(out_img)
    print("SAVED_CROPS", prefix, CROP_DIR)


def build_scene_props(desk_col, swap_col, dark_mode=False):
    clear_col(desk_col)
    clear_col(swap_col)
    purge_unused_materials()
    build_cafe_desk(desk_col)
    build_iced_matcha_cup(desk_col)
    build_cinnamon_roll_on_napkin(desk_col)
    build_folded_glasses(desk_col)
    build_ipad_pro(swap_col, dark_mode=dark_mode)
    enforce_matte_gouache_materials()


def parse_args():
    argv = []
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1 :]
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", default="light,dark,tools,crops")
    return parser.parse_args(argv)


def main():
    args = parse_args()
    modes = {m.strip().lower() for m in args.modes.split(",") if m.strip()}
    scene = reset_scene()

    desk_col = get_or_create_collection("DeskScene")
    swap_col = get_or_create_collection("ModeSwap")
    light_col = get_or_create_collection("Lighting")
    cam_col = get_or_create_collection("MainCam")
    tools_col = get_or_create_collection("ToolsStudio")
    tools_col.hide_render = True

    cam_obj = setup_main_camera(scene, cam_col)
    light_path = os.path.join(OUT_DIR, "gouache-light.webp")
    dark_path = os.path.join(OUT_DIR, "gouache-dark.webp")

    if "light" in modes or "meta" in modes:
        build_scene_props(desk_col, swap_col, dark_mode=False)
        setup_lighting(scene, light_col, dark_mode=False)
        configure_freestyle(scene, dark_mode=False, is_tool=False)
        setup_gouache_compositor(scene, enabled=True, kuwahara_size=2.4, kuwahara_mix=0.36)
        print_uv_bounds(scene, cam_obj)
        export_scene_meta(scene, cam_obj)

        if "light" in modes:
            scene.render.film_transparent = False
            scene.render.image_settings.color_mode = "RGB"
            scene.render.resolution_x = RENDER_W
            scene.render.resolution_y = RENDER_H
            scene.cycles.samples = HERO_SAMPLES
            scene.render.filepath = light_path
            bpy.ops.render.render(write_still=True)

            scene.render.resolution_x = PREVIEW_W
            scene.render.resolution_y = PREVIEW_H
            scene.cycles.samples = 48
            setup_gouache_compositor(scene, enabled=True, kuwahara_size=1.8, kuwahara_mix=0.34)
            scene.render.filepath = os.path.join(OUT_DIR, "gouache-preview.webp")
            bpy.ops.render.render(write_still=True)

    if "dark" in modes:
        build_scene_props(desk_col, swap_col, dark_mode=True)
        setup_lighting(scene, light_col, dark_mode=True)
        configure_freestyle(scene, dark_mode=True, is_tool=False)
        setup_gouache_compositor(scene, enabled=True, kuwahara_size=2.4, kuwahara_mix=0.36)
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        scene.render.resolution_x = RENDER_W
        scene.render.resolution_y = RENDER_H
        scene.cycles.samples = HERO_SAMPLES
        scene.render.filepath = dark_path
        bpy.ops.render.render(write_still=True)

    if "tools" in modes:
        for c in (desk_col, swap_col):
            c.hide_render = True
        excl = bpy.data.collections.get("FreestyleExclude")
        if excl:
            excl.hide_render = True
        tools_col.hide_render = False
        clear_col(tools_col)
        purge_unused_materials()

        build_tool_stylus(tools_col)
        setup_lighting(scene, light_col, dark_mode=False)
        scene.view_settings.exposure = -0.10
        configure_freestyle(scene, dark_mode=False, is_tool=True)
        setup_gouache_compositor(scene, enabled=False)
        setup_tool_camera(scene, tools_col, 0.180, 0.0828)

        scene.render.resolution_x = 120
        scene.render.resolution_y = 720
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.quality = 94
        scene.cycles.samples = TOOL_SAMPLES
        scene.render.filepath = os.path.join(OUT_DIR, "tool-gouache-stylus.webp")
        bpy.ops.render.render(write_still=True)

    if "crops" in modes:
        if os.path.exists(light_path):
            save_crops(light_path, "light")
        if os.path.exists(dark_path):
            save_crops(dark_path, "dark")

    print("TABLET_CAFE_SCENE_COMPLETE", OUT_DIR)


if __name__ == "__main__":
    main()
