"""
External asset loading.

Trees are appended once from their source .blend, joined into a single mesh
per species (they ship as trunk + stems + leaves objects), and then instanced.
One object per tree instead of five keeps 3,000 trees manageable.

Sources — all downloaded, none redistributed in this repo:
  conifer / conifer_young / birch   TurboSquid via Envato Elements
  spruce_small                      Creasheeps via Envato Elements
  hdri_* , tex_*                    Poly Haven (CC0)
"""
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A3D = os.path.join(ROOT, "assets", "3d")
HDRI = os.path.join(ROOT, "assets", "hdri")
TEX = os.path.join(ROOT, "assets", "textures")

# name -> (blend path, objects to keep, nominal height in metres)
TREES = {
    "conifer": (
        os.path.join(A3D, "conifer2", "[BLEND] pine_tree_v2", "pine_tree_v2.blend"),
        ("pine_tree_v2_trunk", "pine_tree_v2_stems_1", "pine_tree_v2_stems_2",
         "pine_tree_v2_stems_3", "pine_tree_v2_leaves"),
        15.6,
    ),
    "conifer_young": (
        os.path.join(A3D, "pine", "[BLEND] pine_tree_low_poly", "pine_tree_low_poly.blend"),
        ("pine_tree_trunk", "pine_tree_branch"),
        4.58,
    ),
    "birch": (
        os.path.join(A3D, "birch", "[BLEND] birch_tree", "birch_tree.blend"),
        ("birch_tree_trunk", "birch_tree_stems_1", "birch_tree_stems_2",
         "birch_tree_stems_3", "birch_tree_leaves"),
        13.91,
    ),
    "spruce_small": (
        os.path.join(A3D, "sapling", "Spruce Tree .blend"),
        ("tree.001", "leaves.001"),
        1.85,
    ),
}

_LOADED: dict[str, object] = {}


def _join(objects, name):
    """Merge a multi-object tree into one mesh, keeping all its materials."""
    objects = [o for o in objects if o and o.type == "MESH"]
    if not objects:
        return None
    if len(objects) == 1:
        objects[0].name = name
        return objects[0]
    target = objects[0]
    with bpy.context.temp_override(
        active_object=target,
        selected_editable_objects=objects,
        selected_objects=objects,
        object=target,
    ):
        bpy.ops.object.join()
    target.name = name
    return target


_TEX_INDEX: dict[str, str] | None = None


def _texture_index() -> dict[str, str]:
    """basename -> absolute path, over everything under assets/3d.

    The vendor .blend files reference their maps by a path relative to the
    original author's disk. Appending into a fresh scene leaves those dangling,
    so every image is re-pointed by filename to the copy we actually unzipped."""
    global _TEX_INDEX
    if _TEX_INDEX is not None:
        return _TEX_INDEX
    index: dict[str, str] = {}
    for base, _dirs, files in os.walk(A3D):
        # prefer the highest-detail copy: skip LOD and billboard folders
        low = "LOD" in base or "BILLBOARD" in base
        for f in files:
            if os.path.splitext(f)[1].lower() not in (".jpg", ".png", ".tga", ".exr"):
                continue
            if f not in index or not low:
                index.setdefault(f, os.path.join(base, f))
                if not low:
                    index[f] = os.path.join(base, f)
    _TEX_INDEX = index
    return index


def relink_images():
    """Point every unresolved image datablock at the file we have on disk."""
    index = _texture_index()
    fixed, missing = 0, []
    for img in bpy.data.images:
        if img.source != "FILE":
            continue
        current = bpy.path.abspath(img.filepath)
        if current and os.path.exists(current):
            continue
        # image names can carry Blender's .001 duplicate suffix
        stem = os.path.basename(img.filepath) or img.name
        for candidate in (stem, img.name, img.name.rsplit(".", 1)[0]):
            hit = index.get(candidate)
            if hit:
                img.filepath = hit
                img.reload()
                fixed += 1
                break
        else:
            missing.append(img.name)
    if missing:
        print(f"[assets] unresolved textures: {missing}", flush=True)
    return fixed


def load_tree(kind: str, collection=None):
    """Append a species once and return a hidden prototype object."""
    if kind in _LOADED:
        return _LOADED[kind]
    path, keep, _ = TREES[kind]
    if not os.path.exists(path):
        raise FileNotFoundError(f"{kind}: {path}")

    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in keep]
    linked = []
    scene_col = collection or bpy.context.scene.collection
    for o in dst.objects:
        if o is None:
            continue
        scene_col.objects.link(o)
        o.location = (0, 0, 0)
        o.rotation_euler = (0, 0, 0)
        linked.append(o)

    proto = _join(linked, f"proto_{kind}")
    if proto is None:
        raise RuntimeError(f"{kind}: nothing to join")
    # Drop the origin to the base of the trunk so instances sit on the ground.
    bpy.context.view_layer.update()
    lowest = min((proto.matrix_world @ v.co).z for v in proto.data.vertices)
    for v in proto.data.vertices:
        v.co.z -= lowest
    proto.data.update()

    relink_images()
    proto.hide_render = True
    proto.hide_viewport = True
    _LOADED[kind] = proto
    return proto


def tree_height(kind: str) -> float:
    return TREES[kind][2]


# glTF props from Sketchfab. name -> (path, real size in metres, axis)
# 'len' normalises the longest horizontal axis, 'height' normalises Z.
GLTF_PROPS = {
    # Tesla Cybertruck by Sketcher (CC-BY-4.0)
    "cybertruck": (os.path.join(A3D, "cybertruck", "scene.gltf"), 5.88, "len"),
    # Super Charger Tesla [FREE] by codexito (CC-BY-4.0)
    "supercharger": (os.path.join(A3D, "supercharger", "scene.gltf"), 1.95, "height"),
}


# Interior pieces. name -> (path, importer, target size in metres, axis)
FURNITURE = {
    # Realistic Sofa Model 010 — Kalakriti25, Envato
    "sofa": (os.path.join(A3D, "sofa", "GLB.glb"), "gltf", 2.44, "len"),
    # Dining Table — Kalakriti25, Envato
    "dining": (os.path.join(A3D, "dining", "FBX.fbx"), "fbx", 2.65, "len"),
}


def load_furniture(name, collection=None, location=(0, 0, 0), rotation_z=0.0):
    """Import a furniture asset, normalise it to metres and stand it on a
    given floor height. Boxes with sharp corners read as CAD; a scanned sofa
    has sag, seams and fabric sheen that no primitive will fake."""
    path, importer, real_size, axis = FURNITURE[name]
    if not os.path.exists(path):
        raise FileNotFoundError(f"{name}: {path}")
    before = set(bpy.data.objects)
    if importer == "gltf":
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.import_scene.fbx(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == "MESH" and o.data.vertices]
    if not meshes:
        return None, []
    roots = [o for o in added if o.parent is None] or added[:1]
    root = roots[0]
    root.name = f"furn_{name}"
    bpy.context.view_layer.update()

    lo, hi = _vertex_bounds(meshes)
    longest = (hi[2] - lo[2]) if axis == "height" else max(hi[0] - lo[0], hi[1] - lo[1])
    if real_size and longest > 1e-6:
        s = real_size / longest
        root.scale = tuple(c * s for c in root.scale)
        bpy.context.view_layer.update()
        lo, hi = _vertex_bounds(meshes)

    root.rotation_euler = (root.rotation_euler[0], root.rotation_euler[1],
                           root.rotation_euler[2] + rotation_z)
    root.location = (location[0] - (lo[0] + hi[0]) / 2,
                     location[1] - (lo[1] + hi[1]) / 2,
                     location[2] - lo[2] + root.location.z)
    bpy.context.view_layer.update()
    if collection is not None:
        for o in added:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            collection.objects.link(o)
    relink_images()
    return root, added


def _vertex_bounds(objects):
    """True AABB from evaluated vertices — object bound_box corners lie about
    the extent once parents carry rotations."""
    lo = [1e18] * 3
    hi = [-1e18] * 3
    for o in objects:
        mw = o.matrix_world
        for v in o.data.vertices:
            w = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    return lo, hi


def load_gltf_prop(name: str, collection=None):
    """Import a Sketchfab glTF once, normalise it to metres, and sit it on z=0.

    Returns the root empty; instance it by duplicating the root's children or
    simply by moving the root, since these props appear once or twice."""
    path, real_size, axis = GLTF_PROPS[name]
    if not os.path.exists(path):
        raise FileNotFoundError(f"{name}: {path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == "MESH" and o.data.vertices]
    roots = [o for o in added if o.parent is None] or added[:1]
    root = roots[0]
    root.name = f"prop_{name}"
    bpy.context.view_layer.update()

    lo, hi = _vertex_bounds(meshes)
    if real_size:
        longest = (hi[2] - lo[2]) if axis == "height" else max(hi[0] - lo[0], hi[1] - lo[1])
        if longest > 1e-6:
            s = real_size / longest
            root.scale = tuple(c * s for c in root.scale)
            bpy.context.view_layer.update()
            lo, hi = _vertex_bounds(meshes)
    root.location.z -= lo[2]
    bpy.context.view_layer.update()

    if collection is not None:
        for o in added:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            collection.objects.link(o)
    relink_images()
    return root, added


def hdri_path(name: str) -> str:
    for ext in (".exr", ".hdr"):
        p = os.path.join(HDRI, name + ext)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"HDRI {name} not found in {HDRI}")


def texture_set(name: str) -> dict[str, str]:
    """{map_name: path} for a Poly Haven set already on disk."""
    d = os.path.join(TEX, name)
    if not os.path.isdir(d):
        return {}
    out = {}
    for f in os.listdir(d):
        stem, ext = os.path.splitext(f)
        if ext.lower() in (".jpg", ".png", ".exr"):
            out[stem.lower()] = os.path.join(d, f)
    return out


def reset():
    """Forget cached prototypes — call whenever the scene is wiped."""
    global _TEX_INDEX
    _LOADED.clear()
    _TEX_INDEX = None
