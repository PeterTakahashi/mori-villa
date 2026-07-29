"""World, sun, render configuration and the camera set."""
import math

import bpy

# Time-of-day presets.
#   hdri / hdri_rot  captured sky and its yaw in degrees
#   sun              a matching Sun lamp, in W/m². The HDRI alone gives soft,
#                    correct ambient but a noisy, mushy sun; a lamp aimed the
#                    same way restores crisp shadows for a fraction of the cost.
#   world            multiplier on the HDRI
PRESETS = {
    "dawn": dict(hdri="kloofendal_misty_morning_puresky", hdri_rot=40,
                 elevation=7.0, rotation=100.0, sun=1.6, sun_tint=(1.0, 0.84, 0.66),
                 air=1.9, dust=2.4, ozone=1.4, world=1.0, exposure=0.15,
                 interior=0.7, mist=0.0045, mist_tint=(0.72, 0.78, 0.80)),
    "day": dict(hdri="kloppenheim_06_puresky", hdri_rot=150,
                elevation=52.0, rotation=150.0, sun=2.6, sun_tint=(1.0, 0.96, 0.90),
                air=1.0, dust=0.8, ozone=1.0, world=1.0, exposure=-0.2,
                interior=0.45, mist=0.0008, mist_tint=(0.70, 0.78, 0.82)),
    "golden": dict(hdri="evening_road_01_puresky", hdri_rot=250,
                   elevation=6.5, rotation=256.0, sun=3.4, sun_tint=(1.0, 0.66, 0.34),
                   air=2.2, dust=2.4, ozone=1.2, world=1.6, exposure=0.10,
                   interior=1.0, mist=0.0011, mist_tint=(0.66, 0.52, 0.42)),
    "night": dict(hdri="evening_road_01_puresky", hdri_rot=300,
                  elevation=-4.5, rotation=300.0, sun=0.10, sun_tint=(0.62, 0.74, 1.0),
                  air=1.4, dust=0.7, ozone=1.0, world=0.30, exposure=0.55,
                  interior=1.0, mist=0.0022, mist_tint=(0.10, 0.14, 0.20)),
}


def setup_world(preset_name="golden"):
    """Captured HDRI sky.

    An analytic sky model is a smooth gradient with a disc in it; a photographed
    sky has cloud structure, and that structure is what puts uneven, directional
    light on every surface and colours the shadows. Swapping the model for a
    real capture is the single largest step toward a photographic image."""
    from . import assets

    p = PRESETS[preset_name]
    world = bpy.data.worlds.new("sky") if bpy.context.scene.world is None else bpy.context.scene.world
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (400, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (200, 0)
    bg.inputs["Strength"].default_value = p["world"]

    hdri = p.get("hdri")
    if hdri:
        try:
            path = assets.hdri_path(hdri)
        except FileNotFoundError:
            path = None
        if path:
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.location = (-120, 0)
            env.image = bpy.data.images.load(path, check_existing=True)
            mapping = nt.nodes.new("ShaderNodeMapping")
            mapping.location = (-340, 0)
            mapping.inputs["Rotation"].default_value = (0, 0, math.radians(p["hdri_rot"]))
            coord = nt.nodes.new("ShaderNodeTexCoord")
            coord.location = (-540, 0)
            nt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
            nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
            nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
            # Importance-sample the bright sun region rather than firing rays
            # blindly at a 4K map.
            world.cycles.sample_map_resolution = 2048
            return world

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-100, 0)
    # Blender 5 renamed Nishita to the multiple-scattering atmosphere model.
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(p["elevation"])
    sky.sun_rotation = math.radians(p["rotation"])
    sky.air_density = p["air"]
    sky.aerosol_density = p["dust"]
    sky.ozone_density = p["ozone"]
    sky.ground_albedo = 0.12
    # The sun disc is sampled by a real Sun lamp instead — far less noise.
    sky.sun_disc = False
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def setup_sun(preset_name="golden"):
    p = PRESETS[preset_name]
    data = bpy.data.lights.new("sun", type="SUN")
    data.energy = p["sun"]
    data.color = p["sun_tint"]
    # A wider disc than the real 0.53° softens contact shadows and denoises fast.
    data.angle = math.radians(1.6)
    obj = bpy.data.objects.new("sun", data)
    bpy.context.scene.collection.objects.link(obj)

    el = math.radians(p["elevation"])
    az = math.radians(p["rotation"])
    obj.rotation_euler = (math.pi / 2 - el, 0.0, az)
    obj.location = (0, 0, 60)
    return obj


def setup_mist(preset_name="golden"):
    """Height-stratified haze — see polish.add_atmosphere."""
    from . import polish

    p = PRESETS[preset_name]
    if p["mist"] <= 0:
        return None
    return polish.add_atmosphere(density=p["mist"] * 3.2, tint=p["mist_tint"])


def _legacy_mist(preset_name="golden"):
    p = PRESETS[preset_name]
    if p["mist"] <= 0:
        return None
    from .build import MeshBuilder

    mb = MeshBuilder()
    mb.add_box(-150, 150, -150, 150, -14, 34)
    obj = mb.to_object("haze", None, bpy.context.scene.collection)

    mat = bpy.data.materials.new("haze")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    scatter = nt.nodes.new("ShaderNodeVolumeScatter")
    scatter.location = (200, 0)
    scatter.inputs["Color"].default_value = (*p["mist_tint"], 1.0)
    scatter.inputs["Density"].default_value = p["mist"]
    scatter.inputs["Anisotropy"].default_value = 0.45
    nt.links.new(scatter.outputs["Volume"], out.inputs["Volume"])
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    return obj


def setup_render(width=1920, height=1080, samples=192, denoise=True):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15

    cy = scene.cycles
    cy.device = "GPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.01
    cy.use_denoising = denoise
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
        cy.denoising_use_gpu = True
    except Exception:
        pass
    cy.max_bounces = 10
    cy.diffuse_bounces = 4
    cy.glossy_bounces = 6
    cy.transmission_bounces = 10
    cy.transparent_max_bounces = 10
    cy.volume_bounces = 2
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.2
    cy.use_fast_gi = False
    cy.sample_clamp_indirect = 12.0
    # Haze is a single thin homogeneous volume; big steps cost nothing visually
    # and volumetrics are otherwise the most expensive thing in the frame.
    cy.volume_step_rate = 8.0
    cy.volume_max_steps = 256

    # AgX is Blender's filmic-photographic view transform — much closer to a
    # camera than Standard, and it keeps highlights from going to paper white.
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = 0.0

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    gpu = [d for d in prefs.devices if d.type == "METAL"]
    for d in prefs.devices:
        d.use = (d.type == "METAL") if gpu else True
    print(f"[cycles] device={cy.device} using={[d.name for d in prefs.devices if d.use]}",
          flush=True)
    return scene


def set_exposure(preset_name):
    bpy.context.scene.view_settings.exposure = PRESETS[preset_name]["exposure"]


def scale_interior_lights(preset_name):
    """Dim the emissive strips in daylight, drive them hard at night."""
    from . import mats
    k = PRESETS[preset_name]["interior"]
    for name, base in (("lamp_warm", 78.0), ("lamp_soft", 16.0), ("ember", 45.0)):
        mat = bpy.data.materials.get(name)
        if not mat or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "EMISSION":
                node.inputs["Strength"].default_value = base * (0.08 + k * 1.1)
    _ = mats


def add_camera(name, location, look_at, lens=35.0, fstop=5.6, focus_offset=0.0):
    from mathutils import Vector

    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 0.05
    data.clip_end = 2000.0
    data.dof.use_dof = True
    data.dof.aperture_fstop = fstop
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location

    direction = Vector(look_at) - Vector(location)
    data.dof.focus_distance = max(0.5, direction.length + focus_offset)
    # -Z forward, +Y up
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj
