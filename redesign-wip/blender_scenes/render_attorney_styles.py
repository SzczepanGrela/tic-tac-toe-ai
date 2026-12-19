"""
Render 3 stylized illustrations of Scene #1 (Biuro Mecenasa / attorney-office)
using the exact same 3D geometry, desk layout, and camera framing as
build_attorney_office.py (so scene-meta.json homography remains 100% identical):

  1. gouache : Painterly gouache / matte book illustration + soft sepia Freestyle ink contours + subtle Anisotropic Kuwahara
  2. cel     : Crisp EEVEE Next Ligne-Claire 3-4 band cel-shading + uniform ink contours
  3. matte   : Soft velvety matte tabletop diorama with zero glossy glare and zero outlines

Usage:
  blender --background --factory-startup --python render_attorney_styles.py -- --styles gouache,cel,matte
"""

import argparse
import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_attorney_office as base  # noqa: E402


EXCLUDE_EXACT = {
    "MahoganyDesk",
    "PocketGoldFillet",
    "FrameGlassPane",
    "BankerBulbMesh",
    "WhiteEnamelLiner",
    "SaucerGoldRim",
    "CupGoldRim",
    "EspressoLiquid",
    "NavySlit",
    "BurgSlit",
    "BookmarkRibbon",
    "HeadbandTop",
    "HeadbandBot",
}
EXCLUDE_PREFIXES = (
    "BlotterGold",
    "EndGold",
    "TrayBrass_",
    "ChainBead_",
)


def parse_args():
    argv = []
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1 :]
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--styles",
        default="gouache,cel,matte",
        help="Comma-separated list of styles: gouache,cel,matte",
    )
    parser.add_argument(
        "--modes",
        default="light,dark,tools",
        help="Comma-separated list of outputs: light,dark,tools",
    )
    parser.add_argument(
        "--lamp-side",
        choices=["left", "right"],
        default="left",
        help="Which side the banker's lamp stands on: left or right",
    )
    args = parser.parse_args(argv)
    styles = [s.strip().lower() for s in args.styles.split(",") if s.strip()]
    modes = {m.strip().lower() for m in args.modes.split(",") if m.strip()}
    return styles, modes, args.lamp_side


def should_exclude_from_freestyle(obj):
    if obj.type != "MESH" and obj.type != "CURVE":
        return False
    if obj.name in EXCLUDE_EXACT:
        return True
    return any(obj.name.startswith(p) for p in EXCLUDE_PREFIXES)


def rebuild_freestyle_exclude_collection(scene):
    col_name = "FreestyleExclude"
    col = bpy.data.collections.get(col_name)
    if col is None:
        col = bpy.data.collections.new(col_name)
        scene.collection.children.link(col)
    for o in list(col.objects):
        col.objects.unlink(o)
    for o in scene.objects:
        if should_exclude_from_freestyle(o):
            col.objects.link(o)
    return col


def hide_frame_glass():
    fg = bpy.data.objects.get("FrameGlassPane")
    if fg:
        fg.hide_render = True
        fg.hide_viewport = True


def remap_ramp_values(ramp_node, new_min, new_max):
    for el in ramp_node.color_ramp.elements:
        v = el.color[0]
        mapped = new_min + v * (new_max - new_min)
        el.color = (mapped, mapped, mapped, 1.0)


def trace_connected_ramps(sock):
    found = []
    if not sock.is_linked:
        return found
    for link in sock.links:
        node = link.from_node
        if node.type == "VALTORGB":
            found.append(node)
        else:
            for inp in node.inputs:
                if inp.is_linked:
                    found.extend(trace_connected_ramps(inp))
    return found


def stylize_materials_matte(dark_mode=False, bump_scale=0.35, spec_level=0.14):
    """Strip harsh mirror/coat reflections from all scene materials into painted matte finishes."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
                break
        if bsdf is None:
            continue

        # Kill clearcoat & anisotropic mirror streaks globally
        bsdf.inputs["Coat Weight"].default_value = 0.0
        bsdf.inputs["Coat Roughness"].default_value = 0.5
        bsdf.inputs["Anisotropic"].default_value = 0.0
        bsdf.inputs["Specular IOR Level"].default_value = spec_level

        # Gentle bump attenuation to remove photographic grit
        for n in nt.nodes:
            if n.type == "BUMP":
                n.inputs["Strength"].default_value *= bump_scale

        mname = mat.name.split(".")[0]
        if mname == "CutGlass":
            # Soft painted frosted glass inkwell (softly reveals dark ink pool)
            bsdf.inputs["Transmission Weight"].default_value = 0.0
            bsdf.inputs["Alpha"].default_value = 0.44
            bsdf.inputs["Roughness"].default_value = 0.52
            bsdf.inputs["Specular IOR Level"].default_value = 0.16
            bsdf.inputs["Base Color"].default_value = base.srgb_to_linear("#cfe0e7")
            continue

        if mname == "EmeraldGlassShade":
            for n in list(nt.nodes):
                if n not in (bsdf,) and n.type != "OUTPUT_MATERIAL":
                    nt.nodes.remove(n)
            bsdf.inputs["Transmission Weight"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.54
            bsdf.inputs["Specular IOR Level"].default_value = 0.14
            bsdf.inputs["Base Color"].default_value = base.srgb_to_linear("#126237" if dark_mode else "#105832")

            tc = nt.nodes.new("ShaderNodeTexCoord")
            tc.location = (-760, 0)
            sub = nt.nodes.new("ShaderNodeVectorMath")
            sub.operation = "SUBTRACT"
            sub.location = (-580, 0)
            sub.inputs[1].default_value = (0.0, 0.008, 0.012)
            nt.links.new(tc.outputs["Object"], sub.inputs[0])

            mul = nt.nodes.new("ShaderNodeVectorMath")
            mul.operation = "MULTIPLY"
            mul.location = (-400, 0)
            mul.inputs[1].default_value = (1.0 / 0.082, 1.0 / 0.048, 1.0 / 0.042)
            nt.links.new(sub.outputs["Vector"], mul.inputs[0])

            vlen = nt.nodes.new("ShaderNodeVectorMath")
            vlen.operation = "LENGTH"
            vlen.location = (-220, 0)
            nt.links.new(mul.outputs["Vector"], vlen.inputs[0])

            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.location = (-40, 0)
            ramp.color_ramp.interpolation = "EASE"
            e0 = ramp.color_ramp.elements[0]
            e1 = ramp.color_ramp.elements[1]
            if dark_mode:
                e0.position = 0.0
                e0.color = base.srgb_to_linear("#26a458")
                e1.position = 1.0
                e1.color = base.srgb_to_linear("#07381c")
                em = ramp.color_ramp.elements.new(0.55)
                em.color = base.srgb_to_linear("#11703a")
                bsdf.inputs["Emission Strength"].default_value = 0.72
            else:
                e0.position = 0.0
                e0.color = base.srgb_to_linear("#1a7c42")
                e1.position = 1.0
                e1.color = base.srgb_to_linear("#083b1e")
                em = ramp.color_ramp.elements.new(0.60)
                em.color = base.srgb_to_linear("#105b30")
                bsdf.inputs["Emission Strength"].default_value = 0.05
            nt.links.new(vlen.outputs["Value"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
            continue

        if mname == "WhiteEnamelLiner":
            bsdf.inputs["Roughness"].default_value = 0.72
            bsdf.inputs["Specular IOR Level"].default_value = 0.08
            if dark_mode:
                bsdf.inputs["Base Color"].default_value = base.srgb_to_linear("#f6eedb")
                bsdf.inputs["Emission Color"].default_value = base.srgb_to_linear("#ffd280")
                bsdf.inputs["Emission Strength"].default_value = 1.6
            else:
                bsdf.inputs["Base Color"].default_value = base.srgb_to_linear("#f6eedb")
                bsdf.inputs["Emission Color"].default_value = base.srgb_to_linear("#fff2d9")
                bsdf.inputs["Emission Strength"].default_value = 0.08
            continue

        if mname == "BankerBulb":
            bsdf.inputs["Emission Strength"].default_value = 6.0 if dark_mode else 1.5
            continue

        if mname == "FrameEngraving":
            bsdf.inputs["Roughness"].default_value = 0.85
            bsdf.inputs["Specular IOR Level"].default_value = 0.05
            continue

        if mname == "FrameVelvetBack":
            bsdf.inputs["Roughness"].default_value = 0.90
            bsdf.inputs["Specular IOR Level"].default_value = 0.06
            continue

        if mname == "LampPivotWasher":
            bsdf.inputs["Roughness"].default_value = 0.78
            bsdf.inputs["Specular IOR Level"].default_value = 0.08
            bsdf.inputs["Base Color"].default_value = base.srgb_to_linear("#f2eee4")
            continue

        if mname == "SterlingSilver":
            bsdf.inputs["Metallic"].default_value = 0.44
            bsdf.inputs["Roughness"].default_value = 0.38
            bsdf.inputs["Specular IOR Level"].default_value = 0.36
            bsdf.inputs["Base Color"].default_value = base.srgb_to_linear("#95a2b0")
            continue

        if mname == "EspressoCrema":
            bsdf.inputs["Specular IOR Level"].default_value = 0.16
            bsdf.inputs["Coat Weight"].default_value = 0.08
            bsdf.inputs["Coat Roughness"].default_value = 0.26
            continue

        # Convert shiny metals (brass, gold, silver) into hand-painted antique ochre / bronze-brass
        metallic = bsdf.inputs["Metallic"].default_value
        if metallic > 0.5:
            bsdf.inputs["Metallic"].default_value = 0.34
            bsdf.inputs["Roughness"].default_value = 0.52
            bsdf.inputs["Specular IOR Level"].default_value = 0.28
            col = list(bsdf.inputs["Base Color"].default_value)
            mul_col = 0.58
            bsdf.inputs["Base Color"].default_value = (
                min(1.0, col[0] * mul_col),
                min(1.0, col[1] * mul_col * 0.92),
                min(1.0, col[2] * mul_col * 0.72),
                1.0,
            )
            continue

        # Remap roughness for wood, leather, porcelain, espresso, lacquer pens
        rough_sock = bsdf.inputs["Roughness"]
        if rough_sock.is_linked:
            ramps = trace_connected_ramps(rough_sock)
            for r in ramps:
                remap_ramp_values(r, 0.66, 0.86)
        else:
            min_r = 0.68
            if "Lacquer" in mname or "Ink" in mname or "Porcelain" in mname:
                min_r = 0.62
            elif "Paper" in mname or "Card" in mname or "Mat" in mname:
                min_r = 0.84
            rough_sock.default_value = max(rough_sock.default_value, min_r)

        if "Porcelain" in mname:
            bsdf.inputs["Subsurface Weight"].default_value = 0.04


def setup_soft_studio_lights(light_col, dark_mode=False, softness=1.0, lamp_side="left"):
    base.setup_lighting(light_col, dark_mode=dark_mode, lamp_side=lamp_side)
    # Remove Depth of Field blur in stylized renders so ink edges stay uniform and legible
    cam = bpy.data.objects.get("MainCamera")
    if cam and cam.data:
        cam.data.dof.use_dof = False

    for o in light_col.objects:
        if o.type != "LIGHT":
            continue
        ld = o.data
        if ld.type == "AREA":
            if not dark_mode and o.name == "WindowKey":
                o.location = (0.68, 0.36, 0.74)
                base.look_at(o, (-0.04, -0.01, 0.01))
                ld.size = 0.74
                ld.size_y = 0.56
                ld.color = base.srgb_to_linear("#ffefd8")[:3]
                ld.energy = 38.0
            elif not dark_mode and o.name == "CoolSkyFill":
                o.location = (-0.62, -0.30, 0.72)
                base.look_at(o, (0.02, 0.0, 0.02))
                ld.size = 1.35
                ld.color = base.srgb_to_linear("#c8dcf2")[:3]
                ld.energy = 7.5
            else:
                ld.size *= softness
                if ld.shape == "RECTANGLE":
                    ld.size_y *= softness
                if dark_mode and o.name == "MoonWindow":
                    ld.color = base.srgb_to_linear("#7898cc")[:3]
                    ld.energy = 2.0
                elif dark_mode and o.name == "DeskAmbientBounce":
                    ld.color = base.srgb_to_linear("#8a9eb8")[:3]
                    ld.energy = 1.0

    lamp_light = bpy.data.objects.get("BankerDeskLight")
    if lamp_light and lamp_light.type == "LIGHT":
        aim_pt = (-0.04, -0.01, 0.01) if lamp_side == "right" else (0.04, -0.01, 0.01)
        if dark_mode:
            lamp_light.data.color = base.srgb_to_linear("#ffbe6b")[:3]
            if lamp_light.data.type == "SPOT":
                lamp_light.data.spot_size = math.radians(136.0)
                lamp_light.data.spot_blend = 0.88
                lamp_light.data.shadow_soft_size = 0.030
            lamp_light.data.energy = 24.0
            base.look_at(lamp_light, aim_pt)
        else:
            if lamp_light.data.type == "SPOT":
                lamp_light.data.spot_size = math.radians(130.0)
                lamp_light.data.spot_blend = 0.85
                lamp_light.data.shadow_soft_size = 0.028
            lamp_light.data.energy = 1.2
            base.look_at(lamp_light, aim_pt)

    if dark_mode:
        bg = bpy.context.scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = base.srgb_to_linear("#050810")
            bg.inputs["Strength"].default_value = 0.03
    else:
        bg = bpy.context.scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = base.srgb_to_linear("#b8c2cf")
            bg.inputs["Strength"].default_value = 0.14


def configure_freestyle(
    scene,
    name="InkContour",
    color=(0.08, 0.045, 0.025),
    alpha=0.62,
    thickness=1.4,
    crease_deg=126.0,
    as_render_pass=True,
    noise_amp=0.0,
    use_exclude=True,
):
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    vl = scene.view_layers[0]
    fs = vl.freestyle_settings
    fs.as_render_pass = as_render_pass
    fs.crease_angle = math.radians(crease_deg)
    fs.use_culling = True

    while fs.linesets:
        fs.linesets.remove(fs.linesets[0])

    ls = fs.linesets.new(name)
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_contour = True
    ls.select_external_contour = True
    ls.select_edge_mark = False
    ls.select_material_boundary = False
    ls.edge_type_combination = "OR"

    excl_col = rebuild_freestyle_exclude_collection(scene)
    if use_exclude:
        excl_col.hide_render = False
        ls.select_by_collection = True
        ls.collection = excl_col
        ls.collection_negation = "EXCLUSIVE"
    else:
        excl_col.hide_render = True
        ls.select_by_collection = False

    st = ls.linestyle
    st.color = color
    st.alpha = alpha
    st.thickness = thickness
    st.thickness_position = "CENTER"
    st.caps = "ROUND"
    st.chaining = "PLAIN"
    st.use_chaining = True

    while st.geometry_modifiers:
        st.geometry_modifiers.remove(st.geometry_modifiers[0])
    if noise_amp > 0.0:
        gm = st.geometry_modifiers.new("InkWobble", "SPATIAL_NOISE")
        gm.amplitude = noise_amp
        gm.scale = 34.0
        gm.octaves = 2
        gm.smooth = True


def setup_gouache_compositor(scene, enabled=True, kuwahara_size=3.0, kuwahara_mix=0.52):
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


def convert_materials_to_cel(dark_mode=False, is_tool=False):
    """
    Replace Principled BSDF shading with crisp EEVEE Next ShaderToRGB 4-band
    Ligne-Claire cel shading while preserving each material's procedural albedo!
    """
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = None
        out = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
            elif n.type == "OUTPUT_MATERIAL":
                out = n
        if bsdf is None or out is None:
            continue

        mname = mat.name

        # Keep glowing bulb pure warm emissive
        if mname == "BankerBulb":
            em = nt.nodes.new("ShaderNodeEmission")
            em.location = (300, 0)
            em.inputs["Color"].default_value = base.srgb_to_linear("#ffdf94")
            em.inputs["Strength"].default_value = 3.5 if dark_mode else 1.4
            nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            continue

        # Preserve Base Color link or constant value from Principled BSDF
        base_sock = bsdf.inputs["Base Color"]
        base_link = base_sock.links[0].from_socket if base_sock.is_linked else None
        base_val = tuple(base_sock.default_value)

        # Tune painted colors for graphic-novel richness in cel mode
        if mname == "EmeraldGlassShade":
            base_link = None
            base_val = base.srgb_to_linear("#1d8a4e" if dark_mode else "#166e3f")
        elif mname == "CutGlass":
            base_link = None
            base_val = base.srgb_to_linear("#6f93a8" if dark_mode else "#b7d0dc")
        elif mname == "BlueBlackInk":
            base_link = None
            base_val = base.srgb_to_linear("#111b36")
        elif bsdf.inputs["Metallic"].default_value > 0.5 and base_link is None:
            # Lift metallic hues slightly so brass/silver pop crisply in cel illustration
            base_val = (
                min(1.0, base_val[0] * 1.15),
                min(1.0, base_val[1] * 1.12),
                min(1.0, base_val[2] * 1.08),
                1.0,
            )

        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.location = (-420, -240)
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        diff.inputs["Roughness"].default_value = 1.0

        s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        s2rgb.location = (-220, -240)
        nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

        bw = nt.nodes.new("ShaderNodeRGBToBW")
        bw.location = (-40, -240)
        nt.links.new(s2rgb.outputs["Color"], bw.inputs["Color"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (140, -240)
        cr = ramp.color_ramp
        cr.interpolation = "CONSTANT"

        if is_tool:
            # Clean 3-band comic cel shading on cylindrical tool sprites
            while len(cr.elements) > 2:
                cr.elements.remove(cr.elements[-1])
            cr.elements[0].position = 0.0
            cr.elements[0].color = (0.56, 0.55, 0.58, 1.0)
            cr.elements[1].position = 0.24
            cr.elements[1].color = (0.94, 0.94, 0.93, 1.0)
            e2 = cr.elements.new(0.72)
            e2.color = (1.12, 1.12, 1.10, 1.0)
        elif mname in ("CreamLedgerPaper", "FrameEngraving", "FrameMatBoard"):
            # Keep ruled paper & framed art crisp and uniform with only very soft stepped shadow
            while len(cr.elements) > 2:
                cr.elements.remove(cr.elements[-1])
            cr.elements[0].position = 0.0
            cr.elements[0].color = (0.72, 0.70, 0.68, 1.0) if not dark_mode else (0.52, 0.48, 0.44, 1.0)
            cr.elements[1].position = 0.16 if not dark_mode else 0.10
            cr.elements[1].color = (1.02, 1.01, 0.99, 1.0) if not dark_mode else (1.08, 1.00, 0.88, 1.0)
        elif dark_mode:
            while len(cr.elements) > 2:
                cr.elements.remove(cr.elements[-1])
            cr.elements[0].position = 0.0
            cr.elements[0].color = (0.30, 0.28, 0.34, 1.0)
            cr.elements[1].position = 0.09
            cr.elements[1].color = (0.52, 0.48, 0.45, 1.0)
            e2 = cr.elements.new(0.24)
            e2.color = (0.86, 0.78, 0.66, 1.0)
            e3 = cr.elements.new(0.55)
            e3.color = (1.12, 1.02, 0.86, 1.0)
        else:
            while len(cr.elements) > 2:
                cr.elements.remove(cr.elements[-1])
            cr.elements[0].position = 0.0
            cr.elements[0].color = (0.48, 0.46, 0.50, 1.0)
            cr.elements[1].position = 0.18
            cr.elements[1].color = (0.76, 0.74, 0.73, 1.0)
            e2 = cr.elements.new(0.42)
            e2.color = (1.00, 0.99, 0.97, 1.0)
            e3 = cr.elements.new(0.84)
            e3.color = (1.10, 1.09, 1.06, 1.0)

        nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])

        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.location = (400, -40)
        mul.inputs["Factor"].default_value = 1.0
        if base_link is not None:
            nt.links.new(base_link, mul.inputs["A"])
        else:
            mul.inputs["A"].default_value = base_val
        nt.links.new(ramp.outputs["Color"], mul.inputs["B"])

        em_color_src = mul.outputs["Result"]
        em_strength = 1.0
        if mname == "EmeraldGlassShade":
            em_strength = 1.48 if dark_mode else 1.08

        em = nt.nodes.new("ShaderNodeEmission")
        em.location = (610, -20)
        em.inputs["Strength"].default_value = em_strength
        nt.links.new(em_color_src, em.inputs["Color"])

        if mname == "CutGlass":
            # Translucent Ligne Claire inkwell showing ink core
            mat.surface_render_method = "BLENDED"
            trans = nt.nodes.new("ShaderNodeBsdfTransparent")
            trans.location = (610, 120)
            mix_sh = nt.nodes.new("ShaderNodeMixShader")
            mix_sh.location = (800, 40)
            mix_sh.inputs["Fac"].default_value = 0.56
            nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
            nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
            nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
        else:
            nt.links.new(em.outputs["Emission"], out.inputs["Surface"])


def build_base_desk_props(scene, lamp_side="left"):
    desk_col = base.get_or_create_collection("DeskScene")
    folio_col = base.get_or_create_collection("FolioDarkSwap")
    lamp_col = base.get_or_create_collection("LampGroup")
    light_col = base.get_or_create_collection("Lighting")
    cam_col = base.get_or_create_collection("MainCam")
    tools_col = base.get_or_create_collection("ToolsStudio")
    tools_col.hide_render = True

    base.build_desk_and_blotter(desk_col)
    base.build_photo_frame(desk_col, lamp_side=lamp_side)
    base.build_pen_tray(desk_col, lamp_side=lamp_side)
    base.build_espresso_set(desk_col, lamp_side=lamp_side)
    cam_obj = base.setup_main_camera(scene, cam_col)
    hide_frame_glass()
    return desk_col, folio_col, lamp_col, light_col, cam_col, tools_col, cam_obj


def clear_col(col):
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def purge_unused_materials():
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)


def render_style_gouache_or_matte(style_name, modes=None, lamp_side="left"):
    if modes is None:
        modes = {"light", "dark", "tools"}
    is_gouache = style_name == "gouache"
    out_prefix = f"{style_name}-right" if lamp_side == "right" else style_name
    scene = base.reset_scene()
    desk_col, folio_col, lamp_col, light_col, _, tools_col, cam_obj = build_base_desk_props(scene, lamp_side=lamp_side)

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"

    def apply_look(dark_mode, is_tool=False):
        scene.view_settings.exposure = -0.78 if (dark_mode and not is_tool) else (-0.18 if (is_gouache and not is_tool) else 0.18)
        stylize_materials_matte(
            dark_mode=dark_mode,
            bump_scale=0.30 if is_gouache else 0.42,
            spec_level=0.12 if is_gouache else 0.15,
        )
        setup_soft_studio_lights(light_col, dark_mode=dark_mode, softness=1.7 if is_gouache else 2.1, lamp_side=lamp_side)
        if is_gouache:
            configure_freestyle(
                scene,
                name="GouacheInk",
                color=(0.014, 0.007, 0.003),
                alpha=0.90 if not dark_mode else 0.72,
                thickness=1.8 if is_tool else 4.4,
                crease_deg=124.0,
                as_render_pass=not is_tool,
                noise_amp=0.0 if is_tool else 0.90,
                use_exclude=not is_tool,
            )
            setup_gouache_compositor(
                scene,
                enabled=not is_tool,
                kuwahara_size=4.0,
                kuwahara_mix=0.54,
            )
        else:
            scene.render.use_freestyle = False
            scene.use_nodes = False

    # 1. Light hero + preview
    if "light" in modes:
        clear_col(folio_col)
        clear_col(lamp_col)
        base.build_open_folio(folio_col, dark_mode=False)
        base.build_banker_lamp(lamp_col, dark_mode=False, lamp_side=lamp_side)
        hide_frame_glass()
        apply_look(dark_mode=False, is_tool=False)

        bpy.context.view_layer.update()
        for label, names in (
            ("PHOTO_FRAME_UV_BOUNDS", ("FrameMoulding", "FrameEaselLeg")),
            ("BANKER_LAMP_UV_BOUNDS", ("BankerBase", "LampYokeBracket", "EmeraldGlassShade", "ShadeFinial_L", "ShadeFinial_R", "ChainAcorn")),
        ):
            u_vals, v_vals = [], []
            for obj_name in names:
                obj = bpy.data.objects.get(obj_name)
                if obj and obj.type == "MESH":
                    mw = obj.matrix_world
                    for v in obj.data.vertices:
                        uv = base.project_uv(scene, cam_obj, mw @ v.co)
                        u_vals.append(uv[0])
                        v_vals.append(uv[1])
            if u_vals:
                print(
                    f"{label} uMin={min(u_vals):.4f} uMax={max(u_vals):.4f} "
                    f"vMin={min(v_vals):.4f} vMax={max(v_vals):.4f}"
                )

        base.export_scene_meta(scene, cam_obj, lamp_side=lamp_side)

        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        scene.cycles.samples = 96
        scene.render.resolution_x = base.RENDER_W
        scene.render.resolution_y = base.RENDER_H
        scene.render.filepath = os.path.join(base.OUT_DIR, f"{out_prefix}-light.webp")
        bpy.ops.render.render(write_still=True)

        scene.render.resolution_x = base.PREVIEW_W
        scene.render.resolution_y = base.PREVIEW_H
        scene.cycles.samples = 48
        if is_gouache:
            # Lighter Kuwahara for tiny thumbnail so details stay sharp
            setup_gouache_compositor(scene, enabled=True, kuwahara_size=2.0, kuwahara_mix=0.45)
        scene.render.filepath = os.path.join(base.OUT_DIR, f"{out_prefix}-preview.webp")
        bpy.ops.render.render(write_still=True)

    # 2. Dark hero (rebuild desk_col fresh with evening materials & nocturnal lighting)
    if "dark" in modes:
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        scene.render.resolution_x = base.RENDER_W
        scene.render.resolution_y = base.RENDER_H
        scene.cycles.samples = 96
        clear_col(desk_col)
        clear_col(folio_col)
        clear_col(lamp_col)
        purge_unused_materials()
        base.build_desk_and_blotter(desk_col, dark_mode=False)
        base.build_photo_frame(desk_col, lamp_side=lamp_side)
        base.build_pen_tray(desk_col, lamp_side=lamp_side)
        base.build_espresso_set(desk_col, lamp_side=lamp_side)
        base.build_open_folio(folio_col, dark_mode=False)
        base.build_banker_lamp(lamp_col, dark_mode=True, lamp_side=lamp_side)
        hide_frame_glass()
        apply_look(dark_mode=True, is_tool=False)
        scene.render.filepath = os.path.join(base.OUT_DIR, f"{out_prefix}-dark.webp")
        bpy.ops.render.render(write_still=True)

    if "tools" not in modes:
        return

    # 3. Tool sprites
    for c in (desk_col, folio_col, lamp_col):
        c.hide_render = True
    excl_col = bpy.data.collections.get("FreestyleExclude")
    if excl_col:
        excl_col.hide_render = True
    tools_col.hide_render = False

    def render_one_tool(fname, w, h, span_y, center_y, build_fn, cam_offset=(0.0, 0.0, 0.45), target_z=0.0, align_world_y=False):
        clear_col(tools_col)
        purge_unused_materials()
        build_fn(tools_col)
        apply_look(dark_mode=False, is_tool=True)
        base.setup_tool_camera(
            scene, tools_col, span_y, center_y,
            cam_offset=cam_offset, target_z=target_z, align_world_y=align_world_y
        )

        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.cycles.samples = 64
        scene.render.filepath = os.path.join(base.OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    if lamp_side == "right":
        render_one_tool(
            f"tool-{style_name}-office-eraser-right.webp", 340, 180, 0.038, 0.0,
            base.build_tool_office_eraser, cam_offset=(-0.152, -0.058, 0.420), target_z=0.0058, align_world_y=True
        )
    else:
        render_one_tool(f"tool-{style_name}-exec-pencil.webp", 120, 760, 0.188, 0.0865, base.build_tool_exec_pencil)
        render_one_tool(f"tool-{style_name}-fountain-pen.webp", 120, 720, 0.160, 0.0736, lambda c: base.build_tool_fountain_pen(c, "Navy", "#152b54"))
        render_one_tool(f"tool-{style_name}-burgundy-pen.webp", 120, 720, 0.160, 0.0736, lambda c: base.build_tool_fountain_pen(c, "Burg", "#6b1524"))


def render_style_cel():
    scene = base.reset_scene()
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 64
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = False
    if hasattr(scene.eevee, "use_bloom"):
        scene.eevee.use_bloom = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    desk_col, folio_col, lamp_col, light_col, _, tools_col, _ = build_base_desk_props(scene)

    def setup_cel_lights(dark_mode=False):
        setup_soft_studio_lights(light_col, dark_mode=dark_mode, softness=1.0)
        for o in light_col.objects:
            if o.type != "LIGHT":
                continue
            if not dark_mode:
                if o.name == "WindowKey":
                    o.data.energy = 26.0
                elif o.name == "CoolSkyFill":
                    o.data.energy = 10.0
            else:
                if o.name == "MoonWindow":
                    o.data.energy = 1.6
                elif o.name == "DeskAmbientBounce":
                    o.data.energy = 1.2
        lamp_light = bpy.data.objects.get("BankerDeskLight")
        if lamp_light and lamp_light.type == "LIGHT":
            lamp_light.data.energy = 22.0 if dark_mode else 1.4

        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Strength"].default_value = 0.04 if dark_mode else 0.28

    # 1. Light hero + preview
    clear_col(folio_col)
    clear_col(lamp_col)
    base.build_open_folio(folio_col, dark_mode=False)
    base.build_banker_lamp(lamp_col, dark_mode=False)
    hide_frame_glass()
    setup_cel_lights(dark_mode=False)
    convert_materials_to_cel(dark_mode=False, is_tool=False)
    configure_freestyle(
        scene,
        name="LigneClaireInk",
        color=(0.035, 0.022, 0.015),
        alpha=0.88,
        thickness=1.85,
        crease_deg=128.0,
        as_render_pass=False,
        noise_amp=0.0,
    )
    scene.use_nodes = False
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_x = base.RENDER_W
    scene.render.resolution_y = base.RENDER_H
    scene.render.filepath = os.path.join(base.OUT_DIR, "cel-light.webp")
    bpy.ops.render.render(write_still=True)

    scene.render.resolution_x = base.PREVIEW_W
    scene.render.resolution_y = base.PREVIEW_H
    scene.view_layers[0].freestyle_settings.linesets[0].linestyle.thickness = 0.9
    scene.render.filepath = os.path.join(base.OUT_DIR, "cel-preview.webp")
    bpy.ops.render.render(write_still=True)

    # 2. Dark hero
    scene.render.resolution_x = base.RENDER_W
    scene.render.resolution_y = base.RENDER_H
    clear_col(folio_col)
    clear_col(lamp_col)
    purge_unused_materials()
    # Rebuild desk materials fresh so dark cel ramps aren't stacked onto light emission trees
    clear_col(desk_col)
    base.build_desk_and_blotter(desk_col)
    base.build_photo_frame(desk_col)
    base.build_pen_tray(desk_col)
    base.build_espresso_set(desk_col)
    base.build_open_folio(folio_col, dark_mode=True)
    base.build_banker_lamp(lamp_col, dark_mode=True)
    hide_frame_glass()
    setup_cel_lights(dark_mode=True)
    convert_materials_to_cel(dark_mode=True, is_tool=False)
    configure_freestyle(
        scene,
        name="LigneClaireInkDark",
        color=(0.02, 0.014, 0.01),
        alpha=0.82,
        thickness=1.85,
        crease_deg=128.0,
        as_render_pass=False,
        noise_amp=0.0,
    )
    scene.render.filepath = os.path.join(base.OUT_DIR, "cel-dark.webp")
    bpy.ops.render.render(write_still=True)

    # 3. Cel Tool Sprites
    for c in (desk_col, folio_col, lamp_col):
        c.hide_render = True
    excl_col = bpy.data.collections.get("FreestyleExclude")
    if excl_col:
        excl_col.hide_render = True
    tools_col.hide_render = False
    setup_cel_lights(dark_mode=False)

    def render_cel_tool(fname, w, h, span_y, center_y, build_fn, cam_offset=(0.0, 0.0, 0.45), target_z=0.0, align_world_y=False):
        clear_col(tools_col)
        purge_unused_materials()
        build_fn(tools_col)
        convert_materials_to_cel(dark_mode=False, is_tool=True)
        configure_freestyle(
            scene,
            name="LigneClaireTool",
            color=(0.035, 0.022, 0.015),
            alpha=0.88,
            thickness=1.65,
            crease_deg=125.0,
            as_render_pass=False,
            noise_amp=0.0,
            use_exclude=False,
        )
        base.setup_tool_camera(
            scene, tools_col, span_y, center_y,
            cam_offset=cam_offset, target_z=target_z, align_world_y=align_world_y
        )

        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.filepath = os.path.join(base.OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    render_cel_tool("tool-cel-exec-pencil.webp", 120, 760, 0.188, 0.0865, base.build_tool_exec_pencil)
    render_cel_tool("tool-cel-fountain-pen.webp", 120, 720, 0.160, 0.0736, lambda c: base.build_tool_fountain_pen(c, "Navy", "#1b3973"))
    render_cel_tool("tool-cel-burgundy-pen.webp", 120, 720, 0.160, 0.0736, lambda c: base.build_tool_fountain_pen(c, "Burg", "#801b2e"))
    render_cel_tool(
        "tool-cel-office-eraser.webp", 340, 180, 0.038, 0.0,
        base.build_tool_office_eraser, cam_offset=(0.152, -0.058, 0.420), target_z=0.0058, align_world_y=True
    )


def main():
    styles, modes, lamp_side = parse_args()
    for st in styles:
        if st in ("gouache", "matte"):
            render_style_gouache_or_matte(st, modes=modes, lamp_side=lamp_side)
        elif st == "cel":
            render_style_cel()
        else:
            raise ValueError(f"Unknown style: {st}")
    print("STYLES_RENDER_COMPLETE:", ",".join(styles), "MODES:", ",".join(sorted(modes)), "LAMP_SIDE:", lamp_side)


if __name__ == "__main__":
    main()
