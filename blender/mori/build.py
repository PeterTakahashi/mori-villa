"""
Mesh construction helpers.

Everything is accumulated into a MeshBuilder and emitted as one object per
material. Fewer, bigger meshes keep Cycles' BVH build fast and the outliner
readable.
"""
import math

import bpy
from mathutils import Vector


class MeshBuilder:
    def __init__(self):
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[list[int]] = []
        self.smooth: list[bool] = []
        # Per-face UVs, only used by the foliage cards. None means "no UV".
        self.uvs: list[list[tuple[float, float]] | None] = []

    # ---------------------------------------------------------------- prims

    def add_box(self, x0, x1, y0, y1, z0, z1):
        """Axis-aligned box by extents."""
        i = len(self.verts)
        self.verts += [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        quads = [
            [0, 3, 2, 1], [4, 5, 6, 7],
            [0, 1, 5, 4], [1, 2, 6, 5],
            [2, 3, 7, 6], [3, 0, 4, 7],
        ]
        for q in quads:
            self.faces.append([i + k for k in q])
            self.smooth.append(False)
            self.uvs.append(None)
        return self

    def add_box_centred(self, cx, cy, cz, w, d, h):
        return self.add_box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, cz - h / 2, cz + h / 2)

    def add_tube(self, p0, p1, r0, r1, segments=8, smooth=True, cap=True):
        """Tapered tube between two points — trunks, branches, needles, posts."""
        a = Vector(p0)
        b = Vector(p1)
        axis = b - a
        length = axis.length
        if length < 1e-6:
            return self
        axis = axis / length
        # any vector not parallel to the axis
        ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
        u = axis.cross(ref).normalized()
        v = axis.cross(u)

        base = len(self.verts)
        for k in range(segments):
            t = 2 * math.pi * k / segments
            off = u * math.cos(t) + v * math.sin(t)
            self.verts.append(tuple(a + off * r0))
        for k in range(segments):
            t = 2 * math.pi * k / segments
            off = u * math.cos(t) + v * math.sin(t)
            self.verts.append(tuple(b + off * r1))
        for k in range(segments):
            n = (k + 1) % segments
            self.faces.append([base + k, base + n, base + segments + n, base + segments + k])
            self.smooth.append(smooth)
            self.uvs.append(None)
        if cap:
            if r0 > 1e-5:
                self.faces.append([base + k for k in range(segments)][::-1])
                self.smooth.append(False)
                self.uvs.append(None)
            if r1 > 1e-5:
                self.faces.append([base + segments + k for k in range(segments)])
                self.smooth.append(False)
                self.uvs.append(None)
        return self

    def add_cylinder_z(self, cx, cy, z0, z1, r, segments=16, r_top=None, smooth=True):
        return self.add_tube((cx, cy, z0), (cx, cy, z1), r, r if r_top is None else r_top,
                             segments, smooth)

    def add_quad(self, p0, p1, p2, p3, smooth=False, uv=True):
        i = len(self.verts)
        self.verts += [tuple(p0), tuple(p1), tuple(p2), tuple(p3)]
        self.faces.append([i, i + 1, i + 2, i + 3])
        self.smooth.append(smooth)
        self.uvs.append([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)] if uv else None)
        return self

    def add_grid(self, x0, x1, y0, y1, nx, ny, height):
        """Displaced plane. `height(x, y)` returns z."""
        base = len(self.verts)
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny
            for i in range(nx + 1):
                x = x0 + (x1 - x0) * i / nx
                self.verts.append((x, y, height(x, y)))
        for j in range(ny):
            for i in range(nx):
                a = base + j * (nx + 1) + i
                self.faces.append([a, a + 1, a + nx + 2, a + nx + 1])
                self.smooth.append(True)
                self.uvs.append(None)
        return self

    # --------------------------------------------------------------- output

    def to_object(self, name, material=None, collection=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.validate(verbose=False)
        for poly, s in zip(mesh.polygons, self.smooth):
            poly.use_smooth = s
        if any(u is not None for u in self.uvs):
            layer = mesh.uv_layers.new(name="UVMap")
            for poly, uv in zip(mesh.polygons, self.uvs):
                coords = uv or [(0.0, 0.0)] * len(poly.loop_indices)
                for li, c in zip(poly.loop_indices, coords):
                    layer.data[li].uv = c
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        if material is not None:
            mesh.materials.append(material)
        (collection or bpy.context.scene.collection).objects.link(obj)
        return obj

    def __len__(self):
        return len(self.faces)


def instance(proto, name, location, rotation_z=0.0, scale=1.0, collection=None):
    """Linked duplicate — Cycles stores the geometry once and instances it."""
    obj = bpy.data.objects.new(name, proto.data)
    obj.location = location
    obj.rotation_euler = (0.0, 0.0, rotation_z)
    if isinstance(scale, (int, float)):
        obj.scale = (scale, scale, scale)
    else:
        obj.scale = scale
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def new_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col
