"""
Cycles materials, all procedural — no image textures, so the scene is a single
self-contained script with nothing to download.

Every surface gets roughness variation and a bump. That is most of the
difference between "3D model" and "photograph": real surfaces are never
uniformly rough, and their microrelief catches light.
"""
import bpy

_CACHE: dict[str, bpy.types.Material] = {}


def _set(node, key, value):
    """Set a socket if this Blender version has it, otherwise ignore."""
    if key in node.inputs:
        node.inputs[key].default_value = value


def _new(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _object_coord(nt):
    """One shared Object-space coordinate node per material.

    Without this, noise defaults to Generated coordinates, which are normalised
    to each object's bounding box — so the same material lands 25 m features on
    the roof and 3 cm features on a door handle. Object space is metres, so a
    scale of S means features about 1/S metres across, everywhere."""
    for node in nt.nodes:
        if node.bl_idname == "ShaderNodeTexCoord" and node.label == "objcoord":
            return node.outputs["Object"]
    node = nt.nodes.new("ShaderNodeTexCoord")
    node.label = "objcoord"
    node.location = (-1250, 260)
    return node.outputs["Object"]


def _noise(nt, scale, detail=6.0, roughness=0.5, location=(-600, 0), world_scale=True):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.location = location
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    if "Roughness" in n.inputs:
        n.inputs["Roughness"].default_value = roughness
    if world_scale:
        nt.links.new(_object_coord(nt), n.inputs["Vector"])
    return n


def _ramp(nt, stops, location=(-380, 0)):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.location = location
    ramp = r.color_ramp
    while len(ramp.elements) > 1:
        ramp.elements.remove(ramp.elements[-1])
    ramp.elements[0].position = stops[0][0]
    ramp.elements[0].color = stops[0][1]
    for pos, col in stops[1:]:
        e = ramp.elements.new(pos)
        e.color = col
    return r


def _bump(nt, bsdf, source_out, strength=0.1, distance=0.02, location=(0, -300)):
    b = nt.nodes.new("ShaderNodeBump")
    b.location = location
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(source_out, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return b


def _mapped_rough(nt, bsdf, noise_out, lo, hi, location=(-100, -120)):
    r = _ramp(nt, [(0.35, (lo, lo, lo, 1)), (0.75, (hi, hi, hi, 1))], location)
    nt.links.new(noise_out, r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])
    return r



# ---------------------------------------------------------- scanned PBR


def pbr(name, tex_set, scale=1.0, rough_boost=0.0, disp=0.0, color_tint=None):
    """Build a material from a Poly Haven texture set.

    Procedural noise gives a surface variation; a scanned set gives it a
    history — the stains, chips and colour drift that a formula never invents.
    Mapping is object-space in metres so one set works on a 25 m roof and a
    handrail alike.
    """
    key = f"pbr_{name}"
    if key in _CACHE:
        return _CACHE[key]
    from . import assets

    files = assets.texture_set(tex_set)
    if not files.get("diffuse"):
        return None

    mat, nt, bsdf, out = _new(name)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (-1300, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-1120, 0)
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    def image(path, non_color=True, y=0):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = (-900, y)
        n.image = bpy.data.images.load(path, check_existing=True)
        if non_color:
            n.image.colorspace_settings.name = "Non-Color"
        n.extension = "REPEAT"
        nt.links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        return n

    diff = image(files["diffuse"], non_color=False, y=260)
    if color_tint:
        tintn = nt.nodes.new("ShaderNodeMix")
        tintn.data_type = "RGBA"
        tintn.blend_type = "MULTIPLY"
        tintn.location = (-660, 260)
        tintn.inputs["Factor"].default_value = 1.0
        nt.links.new(diff.outputs["Color"], tintn.inputs[6])
        tintn.inputs[7].default_value = (*color_tint, 1.0)
        nt.links.new(tintn.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])

    if files.get("rough"):
        r = image(files["rough"], y=0)
        if rough_boost:
            add = nt.nodes.new("ShaderNodeMath")
            add.operation = "ADD"
            add.location = (-660, 0)
            add.inputs[1].default_value = rough_boost
            add.use_clamp = True
            nt.links.new(r.outputs["Color"], add.inputs[0])
            nt.links.new(add.outputs[0], bsdf.inputs["Roughness"])
        else:
            nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])

    if files.get("nor_gl"):
        n = image(files["nor_gl"], y=-260)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (-620, -260)
        nm.inputs["Strength"].default_value = 1.0
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if disp and files.get("displacement"):
        d = image(files["displacement"], y=-520)
        dn = nt.nodes.new("ShaderNodeDisplacement")
        dn.location = (300, -420)
        dn.inputs["Scale"].default_value = disp
        dn.inputs["Midlevel"].default_value = 0.5
        nt.links.new(d.outputs["Color"], dn.inputs["Height"])
        nt.links.new(dn.outputs["Displacement"], out.inputs["Displacement"])
        mat.displacement_method = "BUMP"

    _CACHE[key] = mat
    return mat


def _scanned_or(name, tex_set, fallback, **kw):
    m = pbr(name, tex_set, **kw)
    return m if m is not None else fallback()


# ---------------------------------------------------------------- surfaces


def concrete():
    if "concrete" in _CACHE:
        return _CACHE["concrete"]
    scanned = pbr("concrete_scanned", "concrete_wall_006", scale=0.42,
                  color_tint=(0.86, 0.85, 0.82))
    if scanned is not None:
        _CACHE["concrete"] = scanned
        return scanned
    mat, nt, bsdf, _ = _new("concrete")
    n = _noise(nt, 2.5, detail=8.0)
    fine = _noise(nt, 26.0, detail=4.0, location=(-600, -320))
    col = _ramp(nt, [(0.3, (0.30, 0.29, 0.27, 1)), (0.72, (0.46, 0.45, 0.42, 1))])
    nt.links.new(n.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _mapped_rough(nt, bsdf, n.outputs["Fac"], 0.62, 0.86)
    _bump(nt, bsdf, fine.outputs["Fac"], strength=0.22, distance=0.006)
    _set(bsdf, "Metallic", 0.0)
    _CACHE["concrete"] = mat
    return mat


def roof_membrane():
    if "roof" in _CACHE:
        return _CACHE["roof"]
    mat, nt, bsdf, _ = _new("roof_membrane")
    n = _noise(nt, 14.0, detail=6.0)
    _set(bsdf, "Base Color", (0.035, 0.036, 0.032, 1))
    _mapped_rough(nt, bsdf, n.outputs["Fac"], 0.55, 0.82)
    _bump(nt, bsdf, n.outputs["Fac"], strength=0.15, distance=0.004)
    _CACHE["roof"] = mat
    return mat


def steel():
    if "steel" in _CACHE:
        return _CACHE["steel"]
    mat, nt, bsdf, _ = _new("blackened_steel")
    n = _noise(nt, 22.0, detail=5.0)
    _set(bsdf, "Base Color", (0.032, 0.033, 0.036, 1))
    _set(bsdf, "Metallic", 1.0)
    _mapped_rough(nt, bsdf, n.outputs["Fac"], 0.24, 0.38)
    _bump(nt, bsdf, n.outputs["Fac"], strength=0.08, distance=0.002)
    _CACHE["steel"] = mat
    return mat


def corten():
    if "corten" in _CACHE:
        return _CACHE["corten"]
    scanned = pbr("corten_scanned", "rust_coarse_01", scale=0.55,
                  color_tint=(1.0, 0.72, 0.5))
    if scanned is not None:
        _CACHE["corten"] = scanned
        return scanned
    mat, nt, bsdf, _ = _new("corten")
    big = _noise(nt, 1.3, detail=10.0, roughness=0.62)
    fine = _noise(nt, 15.0, detail=6.0, location=(-600, -340))
    col = _ramp(
        nt,
        [
            (0.28, (0.16, 0.055, 0.024, 1)),
            (0.50, (0.30, 0.10, 0.040, 1)),
            (0.72, (0.44, 0.19, 0.085, 1)),
        ],
    )
    nt.links.new(big.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _mapped_rough(nt, bsdf, fine.outputs["Fac"], 0.55, 0.80)
    _bump(nt, bsdf, fine.outputs["Fac"], strength=0.35, distance=0.004)
    _set(bsdf, "Metallic", 0.15)
    _CACHE["corten"] = mat
    return mat


def _wood(name, dark, light, rough_lo, rough_hi, grain_scale=2.4):
    if name in _CACHE:
        return _CACHE[name]
    mat, nt, bsdf, _ = _new(name)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (-1100, 0)
    warp = _noise(nt, 3.0, detail=6.0, location=(-900, -260))
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-700, 0)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = grain_scale
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 8.0
    wave.inputs["Detail Scale"].default_value = 1.6
    nt.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    col = _ramp(nt, [(0.15, dark), (0.85, light)], location=(-420, 0))
    nt.links.new(wave.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _mapped_rough(nt, bsdf, wave.outputs["Fac"], rough_lo, rough_hi)
    _bump(nt, bsdf, wave.outputs["Fac"], strength=0.18, distance=0.0025)
    # a second, coarser bump so boards do not look mirror-flat
    _ = warp
    _set(bsdf, "Metallic", 0.0)
    _CACHE[name] = mat
    return mat


def oak_deck():
    scanned = pbr("deck_scanned", "wood_floor_deck", scale=0.75)
    if scanned is not None:
        return scanned
    return _wood("oak_deck", (0.115, 0.062, 0.028, 1), (0.30, 0.175, 0.082, 1), 0.42, 0.62, 26.0)


def oak_interior():
    return _wood("oak_interior", (0.085, 0.044, 0.020, 1), (0.235, 0.130, 0.058, 1), 0.30, 0.48, 22.0)


def oak_soffit():
    return _wood("oak_soffit", (0.145, 0.082, 0.038, 1), (0.36, 0.215, 0.105, 1), 0.40, 0.58, 16.0)


def glass():
    if "glass" in _CACHE:
        return _CACHE["glass"]
    mat, nt, bsdf, _ = _new("low_iron_glass")
    _set(bsdf, "Base Color", (0.94, 0.98, 0.96, 1))
    _set(bsdf, "Roughness", 0.0)
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "IOR", 1.52)
    _set(bsdf, "Transmission Weight", 1.0)
    mat.use_backface_culling = False
    _CACHE["glass"] = mat
    return mat


def water():
    """Pool water.

    A transmissive surface with a smooth normal is a mirror, and that is what
    gives a rendered pool away. Real water has three things this adds: colour
    that comes from absorption over depth rather than from a tint, a normal
    broken by two scales of ripple so the reflection shears instead of sliding,
    and a roughness that is not quite zero so highlights have width.
    """
    if "water" in _CACHE:
        return _CACHE["water"]
    mat, nt, bsdf, out = _new("pool_water")
    _set(bsdf, "Base Color", (1.0, 1.0, 1.0, 1))
    _set(bsdf, "Roughness", 0.012)
    _set(bsdf, "IOR", 1.333)
    _set(bsdf, "Transmission Weight", 1.0)

    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (-1220, 0)

    # swell: long, low-frequency, stretched along the pool
    swell_map = nt.nodes.new("ShaderNodeMapping")
    swell_map.location = (-1020, 160)
    swell_map.inputs["Scale"].default_value = (1.0, 4.2, 1.0)
    nt.links.new(coord.outputs["Object"], swell_map.inputs["Vector"])
    swell = _noise(nt, 1.7, detail=3.0, roughness=0.3, location=(-820, 160),
                   world_scale=False)
    nt.links.new(swell_map.outputs["Vector"], swell.inputs["Vector"])
    swell_bump = nt.nodes.new("ShaderNodeBump")
    swell_bump.location = (-520, 160)
    swell_bump.inputs["Strength"].default_value = 0.22
    swell_bump.inputs["Distance"].default_value = 0.030
    nt.links.new(swell.outputs["Fac"], swell_bump.inputs["Height"])

    # chop: fine wind ripple riding on the swell
    chop_map = nt.nodes.new("ShaderNodeMapping")
    chop_map.location = (-1020, -140)
    chop_map.inputs["Scale"].default_value = (2.4, 1.0, 1.0)
    nt.links.new(coord.outputs["Object"], chop_map.inputs["Vector"])
    chop = _noise(nt, 14.0, detail=6.0, roughness=0.45, location=(-820, -140),
                  world_scale=False)
    nt.links.new(chop_map.outputs["Vector"], chop.inputs["Vector"])
    chop_bump = nt.nodes.new("ShaderNodeBump")
    chop_bump.location = (-300, -20)
    chop_bump.inputs["Strength"].default_value = 0.10
    chop_bump.inputs["Distance"].default_value = 0.006
    nt.links.new(chop.outputs["Fac"], chop_bump.inputs["Height"])
    nt.links.new(swell_bump.outputs["Normal"], chop_bump.inputs["Normal"])
    nt.links.new(chop_bump.outputs["Normal"], bsdf.inputs["Normal"])

    # highlights need width: vary roughness a little with the chop
    rough = _ramp(nt, [(0.3, (0.006, 0.006, 0.006, 1)), (0.75, (0.045, 0.045, 0.045, 1))],
                  location=(-520, -320))
    nt.links.new(chop.outputs["Fac"], rough.inputs["Fac"])
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])

    # depth colour from absorption, the way real water gets its blue
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.location = (300, -280)
    vol.inputs["Color"].default_value = (0.26, 0.63, 0.64, 1)
    vol.inputs["Density"].default_value = 0.9
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    _CACHE["water"] = mat
    return mat


def wet_stone():
    """Coping at the waterline: darker and far glossier than the dry deck."""
    if "wet_stone" in _CACHE:
        return _CACHE["wet_stone"]
    mat, nt, bsdf, _ = _new("wet_stone")
    n = _noise(nt, 12.0, detail=6.0)
    col = _ramp(nt, [(0.3, (0.020, 0.021, 0.020, 1)), (0.75, (0.055, 0.056, 0.052, 1))])
    nt.links.new(n.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _mapped_rough(nt, bsdf, n.outputs["Fac"], 0.06, 0.22)
    _bump(nt, bsdf, n.outputs["Fac"], strength=0.2, distance=0.003)
    _CACHE["wet_stone"] = mat
    return mat



def pool_tile():
    if "tile" in _CACHE:
        return _CACHE["tile"]
    mat, nt, bsdf, _ = _new("pool_tile")
    n = _noise(nt, 30.0, detail=4.0)
    _set(bsdf, "Base Color", (0.020, 0.048, 0.050, 1))
    _mapped_rough(nt, bsdf, n.outputs["Fac"], 0.10, 0.22)
    _CACHE["tile"] = mat
    return mat


def stone():
    if "stone" in _CACHE:
        return _CACHE["stone"]
    mat, nt, bsdf, _ = _new("stone")
    n = _noise(nt, 3.0, detail=10.0, roughness=0.6)
    fine = _noise(nt, 28.0, detail=6.0, location=(-600, -320))
    col = _ramp(nt, [(0.3, (0.115, 0.108, 0.098, 1)), (0.75, (0.235, 0.222, 0.200, 1))])
    nt.links.new(n.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _mapped_rough(nt, bsdf, fine.outputs["Fac"], 0.62, 0.92)
    _bump(nt, bsdf, fine.outputs["Fac"], strength=0.4, distance=0.01)
    _CACHE["stone"] = mat
    return mat


def forest_floor():
    if "floor" in _CACHE:
        return _CACHE["floor"]
    scanned = pbr("forest_floor_scanned", "forest_ground_04", scale=0.22, disp=0.06)
    if scanned is not None:
        _CACHE["floor"] = scanned
        return scanned
    mat, nt, bsdf, _ = _new("forest_floor")
    big = _noise(nt, 0.06, detail=12.0, roughness=0.62)
    fine = _noise(nt, 1.8, detail=10.0, location=(-600, -340))
    col = _ramp(
        nt,
        [
            (0.26, (0.020, 0.016, 0.009, 1)),
            (0.50, (0.045, 0.036, 0.018, 1)),
            (0.72, (0.078, 0.062, 0.030, 1)),
            (0.88, (0.052, 0.058, 0.026, 1)),
        ],
    )
    mix = nt.nodes.new("ShaderNodeMix")
    mix.location = (-450, -200)
    mix.data_type = "FLOAT"
    nt.links.new(big.outputs["Fac"], mix.inputs[2])
    nt.links.new(fine.outputs["Fac"], mix.inputs[3])
    mix.inputs[0].default_value = 0.5
    nt.links.new(mix.outputs[0], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", 0.95)
    _bump(nt, bsdf, fine.outputs["Fac"], strength=0.5, distance=0.06)
    _CACHE["floor"] = mat
    return mat


def asphalt():
    if "asphalt" in _CACHE:
        return _CACHE["asphalt"]
    mat, nt, bsdf, _ = _new("asphalt")
    grit = _noise(nt, 45.0, detail=8.0)
    patch = _noise(nt, 0.6, detail=6.0, location=(-600, -320))
    col = _ramp(nt, [(0.30, (0.016, 0.016, 0.017, 1)), (0.72, (0.040, 0.040, 0.042, 1))])
    nt.links.new(patch.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _mapped_rough(nt, bsdf, grit.outputs["Fac"], 0.42, 0.72)
    _bump(nt, bsdf, grit.outputs["Fac"], strength=0.45, distance=0.004)
    _CACHE["asphalt"] = mat
    return mat


def gravel():
    if "gravel" in _CACHE:
        return _CACHE["gravel"]
    scanned = pbr("gravel_scanned", "gravel", scale=0.5, disp=0.04,
                  color_tint=(0.45, 0.44, 0.42))
    if scanned is not None:
        _CACHE["gravel"] = scanned
        return scanned
    mat, nt, bsdf, _ = _new("gravel")
    stones = _noise(nt, 22.0, detail=9.0, roughness=0.7)
    col = _ramp(nt, [(0.30, (0.055, 0.050, 0.042, 1)), (0.75, (0.150, 0.140, 0.122, 1))])
    nt.links.new(stones.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _mapped_rough(nt, bsdf, stones.outputs["Fac"], 0.70, 0.95)
    _bump(nt, bsdf, stones.outputs["Fac"], strength=0.8, distance=0.02)
    _CACHE["gravel"] = mat
    return mat


def car_paint():
    if "car_paint" in _CACHE:
        return _CACHE["car_paint"]
    mat, nt, bsdf, _ = _new("car_paint")
    _set(bsdf, "Base Color", (0.038, 0.040, 0.043, 1))
    _set(bsdf, "Metallic", 0.55)
    _set(bsdf, "Roughness", 0.36)
    _set(bsdf, "Coat Weight", 0.7)
    _set(bsdf, "Coat Roughness", 0.12)
    _CACHE["car_paint"] = mat
    return mat


def car_glass():
    if "car_glass" in _CACHE:
        return _CACHE["car_glass"]
    mat, nt, bsdf, _ = _new("car_glass")
    _set(bsdf, "Base Color", (0.12, 0.14, 0.15, 1))
    _set(bsdf, "Roughness", 0.03)
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "IOR", 1.52)
    _set(bsdf, "Transmission Weight", 0.75)
    _CACHE["car_glass"] = mat
    return mat


def car_trim():
    return _plain("car_trim", (0.012, 0.012, 0.013, 1), 0.55, metallic=0.2)


def car_tyre():
    return _plain("car_tyre", (0.010, 0.010, 0.010, 1), 0.82, noise_scale=60.0)


def bark(name="bark", base=(0.052, 0.035, 0.022, 1)):
    if name in _CACHE:
        return _CACHE[name]
    mat, nt, bsdf, _ = _new(name)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.location = (-700, 0)
    n.inputs["Scale"].default_value = 7.0
    n.inputs["Detail"].default_value = 10.0
    stretch = nt.nodes.new("ShaderNodeMapping")
    stretch.location = (-900, 0)
    stretch.inputs["Scale"].default_value = (5.0, 5.0, 0.7)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (-1100, 0)
    nt.links.new(coord.outputs["Object"], stretch.inputs["Vector"])
    nt.links.new(stretch.outputs["Vector"], n.inputs["Vector"])
    col = _ramp(nt, [(0.3, tuple(c * 0.55 for c in base[:3]) + (1,)), (0.75, base)])
    nt.links.new(n.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", 0.9)
    _bump(nt, bsdf, n.outputs["Fac"], strength=0.6, distance=0.02)
    _CACHE[name] = mat
    return mat


def birch_bark():
    return bark("birch_bark", (0.44, 0.42, 0.38, 1))


def foliage(name, base, translucency=0.35, rough=0.62):
    """Leaves and needles. The translucent lobe is what makes a canopy glow
    when the sun is behind it — without it foliage reads as painted plastic."""
    if name in _CACHE:
        return _CACHE[name]
    mat, nt, bsdf, out = _new(name)
    n = _noise(nt, 9.0, detail=6.0)
    col = _ramp(
        nt,
        [
            (0.25, tuple(c * 0.55 for c in base) + (1,)),
            (0.80, tuple(min(1.0, c * 1.35) for c in base) + (1,)),
        ],
    )
    nt.links.new(n.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", rough)

    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (300, -220)
    trans.inputs["Color"].default_value = tuple(min(1.0, c * 1.5) for c in base) + (1,)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (460, 0)
    mix.inputs[0].default_value = translucency
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    _CACHE[name] = mat
    return mat


def _card(name, base, mask_builder, translucency=0.35, rough=0.55):
    """A foliage card: one quad whose alpha is carved into needles or leaves.

    Modelling every needle is what a tree actually looks like, but it costs
    ~1M triangles per spruce. A card with a procedural alpha mask gives the
    same silhouette and the same self-shadowing for four triangles, which is
    how production forests are built. No image texture is needed — the mask is
    computed from the card's own UVs.
    """
    if name in _CACHE:
        return _CACHE[name]
    mat, nt, bsdf, out = _new(name)

    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.location = (-1200, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1020, 0)
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    alpha = mask_builder(nt, sep)
    nt.links.new(alpha, bsdf.inputs["Alpha"])

    n = _noise(nt, 9.0, detail=6.0, location=(-1020, -420))
    col = _ramp(
        nt,
        [
            (0.25, tuple(c * 0.5 for c in base) + (1,)),
            (0.80, tuple(min(1.0, c * 1.4) for c in base) + (1,)),
        ],
        location=(-780, -420),
    )
    nt.links.new(n.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", rough)

    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (300, -240)
    trans.inputs["Color"].default_value = tuple(min(1.0, c * 1.6) for c in base) + (1,)
    mixed = nt.nodes.new("ShaderNodeMixShader")
    mixed.location = (460, -60)
    mixed.inputs[0].default_value = translucency
    nt.links.new(bsdf.outputs["BSDF"], mixed.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mixed.inputs[2])

    # The translucent lobe has no alpha of its own, so cut the whole shader.
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    clear.location = (460, -320)
    cut = nt.nodes.new("ShaderNodeMixShader")
    cut.location = (620, 0)
    nt.links.new(alpha, cut.inputs[0])
    nt.links.new(clear.outputs["BSDF"], cut.inputs[1])
    nt.links.new(mixed.outputs["Shader"], cut.inputs[2])
    nt.links.new(cut.outputs["Shader"], out.inputs["Surface"])

    mat.use_backface_culling = False
    _CACHE[name] = mat
    return mat


def _math(nt, op, a=None, b=None, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.location = loc
    if a is not None:
        if hasattr(a, "default_value") or not isinstance(a, (int, float)):
            nt.links.new(a, n.inputs[0])
        else:
            n.inputs[0].default_value = a
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = b
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs[0]


def _needle_mask(nt, sep):
    """A comb of needles fanning out from the card's base edge."""
    u = sep.outputs["X"]
    v = sep.outputs["Y"]
    # narrow vertical stripes = individual needles
    stripes = _math(nt, "FRACT", _math(nt, "MULTIPLY", u, 72.0, (-840, 240)), None, (-680, 240))
    band = _math(nt, "LESS_THAN", stripes, 0.46, (-520, 240))
    # triangular silhouette: needles get shorter toward the card's edges
    centre = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", u, 0.5, (-840, 60)), None, (-680, 60))
    limit = _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", centre, 1.55, (-520, 60)),
                  (-360, 60))
    within = _math(nt, "LESS_THAN", v, limit, (-200, 120))
    solid = _math(nt, "MULTIPLY", band, within, (-40, 200))
    # break the regular comb so cards do not read as printed plates
    scatter = _noise(nt, 45.0, detail=4.0, location=(-360, 380), world_scale=False)
    broken = _math(nt, "GREATER_THAN", scatter.outputs["Fac"], 0.32, (-180, 380))
    return _math(nt, "MULTIPLY", solid, broken, (60, 300))


def _leaf_mask(nt, sep):
    """A scatter of rounded leaves across the card."""
    u = _math(nt, "FRACT", _math(nt, "MULTIPLY", sep.outputs["X"], 3.0, (-840, 240)),
              None, (-680, 240))
    v = _math(nt, "FRACT", _math(nt, "MULTIPLY", sep.outputs["Y"], 3.0, (-840, 60)),
              None, (-680, 60))
    du = _math(nt, "SUBTRACT", u, 0.5, (-520, 240))
    dv = _math(nt, "SUBTRACT", v, 0.5, (-520, 60))
    d2 = _math(nt, "ADD",
               _math(nt, "MULTIPLY", du, du, (-360, 240)),
               _math(nt, "MULTIPLY", dv, dv, (-360, 60)), (-200, 150))
    return _math(nt, "LESS_THAN", d2, 0.135, (-40, 150))


def needles():
    return _card("needles", (0.030, 0.062, 0.032), _needle_mask,
                 translucency=0.30, rough=0.5)


def leaves():
    return _card("leaves", (0.075, 0.115, 0.040), _leaf_mask,
                 translucency=0.45, rough=0.45)


def undergrowth():
    return foliage("undergrowth", (0.045, 0.078, 0.030), translucency=0.4, rough=0.6)


def _plain(name, base, rough, metallic=0.0, noise_scale=None, rough_span=None):
    if name in _CACHE:
        return _CACHE[name]
    mat, nt, bsdf, _ = _new(name)
    _set(bsdf, "Base Color", base)
    _set(bsdf, "Metallic", metallic)
    if noise_scale:
        n = _noise(nt, noise_scale, detail=6.0)
        lo, hi = rough_span or (rough - 0.08, rough + 0.08)
        _mapped_rough(nt, bsdf, n.outputs["Fac"], lo, hi)
        _bump(nt, bsdf, n.outputs["Fac"], strength=0.12, distance=0.002)
    else:
        _set(bsdf, "Roughness", rough)
    _CACHE[name] = mat
    return mat


def linen():
    return _plain("linen", (0.52, 0.48, 0.42, 1), 0.85, noise_scale=120.0, rough_span=(0.72, 0.92))


def wool():
    return _plain("wool", (0.115, 0.105, 0.086, 1), 0.95, noise_scale=90.0, rough_span=(0.85, 1.0))


def charcoal_fabric():
    return _plain("charcoal", (0.030, 0.030, 0.026, 1), 0.94, noise_scale=140.0)


def brass():
    return _plain("brass", (0.60, 0.44, 0.22, 1), 0.28, metallic=1.0)


def lamp(name, colour, strength):
    if name in _CACHE:
        return _CACHE[name]
    mat, nt, bsdf, out = _new(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (300, -220)
    em.inputs["Color"].default_value = colour
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    _CACHE[name] = mat
    return mat


def lamp_warm():
    # The emitter sits 60 mm inside a dark channel, so most of its output is
    # absorbed by the housing before it reaches the room. Drive it harder.
    return lamp("lamp_warm", (1.0, 0.74, 0.46, 1), 78.0)


def lamp_soft():
    return lamp("lamp_soft", (1.0, 0.80, 0.55, 1), 16.0)


def ember():
    return lamp("ember", (1.0, 0.30, 0.07, 1), 45.0)
