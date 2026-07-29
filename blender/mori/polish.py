"""
The passes that decide whether a correct render reads as a photograph.

Everything here operates on a scene that is already built: it upgrades the
vendor foliage shaders, hangs height-falloff haze in the air, and puts a camera
back in front of the lens in the compositor. None of it is about accuracy — it
is about the specific ways a real photograph is *worse* than a clean render.
"""
import math

import bpy

FOLIAGE_HINTS = ("leaf", "leaves", "needle", "branch", "foliage", "stem")


def _is_foliage(mat) -> bool:
    name = mat.name.lower()
    if any(h in name for h in FOLIAGE_HINTS):
        return True
    # vendor materials are sometimes just "Material.003"; fall back to the
    # texture filenames feeding them
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                if any(h in n.image.name.lower() for h in FOLIAGE_HINTS):
                    return True
    return False


def upgrade_foliage(strength=0.32):
    """Add a translucent lobe to every leaf/needle shader.

    Imported tree materials are diffuse with an alpha cutout. Real foliage
    passes light: a canopy lit from behind glows, and that glow is most of what
    tells the eye it is looking at a living tree rather than green cardboard.
    """
    touched = 0
    for mat in bpy.data.materials:
        if not mat.use_nodes or not _is_foliage(mat):
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out is None or not out.inputs["Surface"].links:
            continue
        surface = out.inputs["Surface"].links[0].from_socket
        src = surface.node
        if src.type == "MIX_SHADER" and src.label == "foliage_mix":
            continue

        # feed the translucent lobe the same albedo the surface uses
        base = None
        if "Base Color" in src.inputs and src.inputs["Base Color"].links:
            base = src.inputs["Base Color"].links[0].from_socket

        trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
        trans.location = (src.location.x, src.location.y - 320)
        if base:
            nt.links.new(base, trans.inputs["Color"])
        else:
            trans.inputs["Color"].default_value = (0.28, 0.42, 0.16, 1.0)

        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.label = "foliage_mix"
        mix.location = (src.location.x + 240, src.location.y)
        mix.inputs[0].default_value = strength
        nt.links.new(surface, mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

        # leaves are waxy, not chalk
        if "Roughness" in src.inputs and not src.inputs["Roughness"].links:
            src.inputs["Roughness"].default_value = 0.42
        if "Specular IOR Level" in src.inputs:
            src.inputs["Specular IOR Level"].default_value = 0.6
        mat.use_backface_culling = False
        touched += 1
    print(f"[polish] foliage shaders upgraded: {touched}", flush=True)
    return touched


def add_atmosphere(density=0.004, tint=(0.68, 0.74, 0.78), top=48.0, ground=-16.0):
    """Height-falloff haze.

    A uniform fog box greys everything equally. Real air is stratified, so
    distant trees at ground level wash out while the canopy against the sky
    stays contrasty — that gradient is aerial perspective, and without it a
    forest reads as a flat green wall.
    """
    from .build import MeshBuilder

    mb = MeshBuilder()
    mb.add_box(-260, 260, -260, 260, ground, top)
    obj = mb.to_object("atmosphere", None, bpy.context.scene.collection)
    obj.visible_shadow = False
    obj.visible_camera = True

    mat = bpy.data.materials.new("atmosphere")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    scatter = nt.nodes.new("ShaderNodeVolumeScatter")
    scatter.location = (240, 0)
    scatter.inputs["Color"].default_value = (*tint, 1.0)
    scatter.inputs["Anisotropy"].default_value = 0.55

    # density falls off with height
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (-620, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-440, 0)
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 0)
    e = ramp.color_ramp.elements
    e[0].position = 0.0
    e[0].color = (1, 1, 1, 1)
    e[1].position = 0.42
    e[1].color = (0.06, 0.06, 0.06, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.location = (-60, -40)
    mul.inputs[1].default_value = density
    nt.links.new(ramp.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs[0], scatter.inputs["Density"])
    nt.links.new(scatter.outputs["Volume"], out.inputs["Volume"])
    obj.data.materials.append(mat)
    return obj


def _set_socket(node, name, value):
    """Blender 5 turned most compositor node settings into input sockets, and
    the names differ per build. Set what exists, ignore the rest."""
    sock = node.inputs.get(name)
    if sock is None:
        return False
    try:
        sock.default_value = value
        return True
    except (TypeError, ValueError):
        return False


def setup_compositor(scene, grain=0.013, aberration=0.0020, vignette=0.22,
                     glare_threshold=1.5):
    """Put a lens and a sensor in front of the render.

    A Cycles beauty pass is optically perfect and nothing real ever is. Highlight
    bloom, a little lateral chromatic aberration, corner falloff and film grain
    are the cheapest, most reliable way to stop an image reading as CG.
    """
    existing = bpy.data.node_groups.get("MORI_post")
    if existing:
        bpy.data.node_groups.remove(existing)
    nt = bpy.data.node_groups.new("MORI_post", "CompositorNodeTree")
    nt.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
    nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = nt

    gin = nt.nodes.new("NodeGroupInput")
    gin.location = (-1000, 0)
    node = gin.outputs[0]

    if glare_threshold is not None:
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.location = (-780, 0)
        _set_socket(glare, "Type", "Bloom") or _set_socket(glare, "Type", "Fog Glow")
        _set_socket(glare, "Quality", "High")
        _set_socket(glare, "Threshold", glare_threshold)
        _set_socket(glare, "Strength", 0.16)
        _set_socket(glare, "Size", 0.62)
        nt.links.new(node, glare.inputs["Image"])
        node = glare.outputs[0]

    if aberration > 0:
        lens = nt.nodes.new("CompositorNodeLensdist")
        lens.location = (-560, 0)
        _set_socket(lens, "Dispersion", aberration)
        _set_socket(lens, "Fit", True)
        if lens.inputs.get("Image") is not None:
            nt.links.new(node, lens.inputs["Image"])
            node = lens.outputs[0]

    if vignette > 0:
        ellipse = nt.nodes.new("CompositorNodeEllipseMask")
        ellipse.location = (-780, -360)
        _set_socket(ellipse, "Size", (1.30, 1.40))
        _set_socket(ellipse, "Value", 1.0)
        blur = nt.nodes.new("CompositorNodeBlur")
        blur.location = (-560, -360)
        _set_socket(blur, "Size", 0.28)
        _set_socket(blur, "Type", "Gaussian")
        mask_out = ellipse.outputs[0]
        if blur.inputs.get("Image") is not None:
            nt.links.new(mask_out, blur.inputs["Image"])
            mask_out = blur.outputs[0]
        darken = nt.nodes.new("ShaderNodeMix")
        darken.data_type = "RGBA"
        darken.blend_type = "MULTIPLY"
        darken.location = (-320, -140)
        darken.inputs["Factor"].default_value = vignette
        nt.links.new(node, darken.inputs[6])
        nt.links.new(mask_out, darken.inputs[7])
        node = darken.outputs[2]

    if grain > 0:
        coords = nt.nodes.new("CompositorNodeImageCoordinates")
        coords.location = (-780, -660)
        scale = nt.nodes.new("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        scale.location = (-600, -660)
        scale.inputs["Scale"].default_value = 1600.0
        noise = nt.nodes.new("ShaderNodeTexWhiteNoise")
        noise.noise_dimensions = "2D"
        noise.location = (-420, -660)
        nt.links.new(coords.outputs[0], scale.inputs[0])
        nt.links.new(scale.outputs["Vector"], noise.inputs["Vector"])
        mixg = nt.nodes.new("ShaderNodeMix")
        mixg.data_type = "RGBA"
        mixg.blend_type = "OVERLAY"
        mixg.location = (-120, -80)
        mixg.inputs["Factor"].default_value = grain
        nt.links.new(node, mixg.inputs[6])
        nt.links.new(noise.outputs["Color"], mixg.inputs[7])
        node = mixg.outputs[2]

    gout = nt.nodes.new("NodeGroupOutput")
    gout.location = (160, 0)
    nt.links.new(node, gout.inputs[0])
    return nt


def dirty_edges(materials, amount=0.35):
    """Lift roughness and darken albedo on geometric edges.

    Every arris in the model is mathematically perfect. Real concrete and steel
    chip, collect dust and lose their sheen exactly there, and a pointiness-
    driven mask is the cheapest way to say so.
    """
    for mat in materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        if any(n.label == "wear" for n in nt.nodes):
            continue
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        geo.label = "wear"
        geo.location = (-1100, -560)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-900, -560)
        e = ramp.color_ramp.elements
        e[0].position = 0.42
        e[0].color = (0, 0, 0, 1)
        e[1].position = 0.62
        e[1].color = (1, 1, 1, 1)
        nt.links.new(geo.outputs["Pointiness"], ramp.inputs["Fac"])

        if bsdf.inputs["Roughness"].links:
            src = bsdf.inputs["Roughness"].links[0].from_socket
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "FLOAT"
            mix.location = (-700, -560)
            mix.inputs[0].default_value = amount
            nt.links.new(src, mix.inputs[2])
            mix.inputs[3].default_value = 0.92
            nt.links.new(ramp.outputs["Color"], mix.inputs[0])
            nt.links.new(mix.outputs[0], bsdf.inputs["Roughness"])
        else:
            base = bsdf.inputs["Roughness"].default_value
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "FLOAT"
            mix.location = (-700, -560)
            mix.inputs[2].default_value = base
            mix.inputs[3].default_value = min(1.0, base + 0.28)
            nt.links.new(ramp.outputs["Color"], mix.inputs[0])
            nt.links.new(mix.outputs[0], bsdf.inputs["Roughness"])
    return len(materials)


def sun_through_canopy(sun_obj, softness=1.1):
    """Tighten the sun disc so the canopy throws readable dapple.

    A wide disc denoises fast but smears every shadow the trees cast; at forest
    scale that erases the light patches on the ground, which is the first thing
    the eye checks."""
    if sun_obj and sun_obj.data:
        sun_obj.data.angle = math.radians(softness)
    return sun_obj
