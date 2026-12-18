"""Shared cut-paper Blender geometry helpers for Chapter 03+ modular scripts."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import struct
import bpy

from parts import group, hinges  # noqa: F401

rim = 'efdbaf'


def get_paper_mat():
    mat = bpy.data.materials.get('paper')
    if mat is None:
        mat = bpy.data.materials.new('paper')
    return mat


def linear(hex_color):
    def channel(c):
        v = int(c, 16) / 255
        return v / 12.92 if v < .04045 else ((v + .055) / 1.055) ** 2.4
    return (*[channel(hex_color[i:i + 2]) for i in (0, 2, 4)], 1)


def oval(x, y, rx, ry, angle=0, steps=12):
    pts = []
    for i in range(steps):
        a = 2 * pi * i / steps
        u, v = rx * cos(a), ry * sin(a)
        pts.append((x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle)))
    return pts


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def stroke(points, width):
    left, right = [], []
    for i, (x, y) in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(i + 1, len(points) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        w = width / max(.0001, hypot(dx, dy)) / 2
        left.append((x - w * dy, y + w * dx))
        right.append((x + w * dy, y - w * dx))
    return left + right[::-1]


class Card:
    """Vertical XZ plane card + arbitrary 3D panel builder matching wharf.py / inn.py."""
    def __init__(self):
        self.vertices, self.faces, self.colors = [], [], []

    def face(self, indices, color):
        self.faces.append(indices)
        self.colors.append(linear(color))

    def add(self, pts, color, depth=0, thickness=0, edge_color=rim):
        n, start = len(pts), len(self.vertices)
        if sum(x * v - y * u for (x, y), (u, v) in zip(pts, pts[1:] + pts[:1])) < 0:
            pts = pts[::-1]
        self.vertices.extend((x, -depth, z) for x, z in pts)
        self.face(tuple(range(start, start + n)), color)
        if not thickness:
            return
        back = len(self.vertices)
        self.vertices.extend((x, thickness - depth, z) for x, z in pts)
        self.face(tuple(range(back + n - 1, back - 1, -1)), color)
        for i in range(n):
            j = (i + 1) % n
            self.face((start + i, back + i, back + j, start + j), edge_color)

    def profile(self, pts, color, thickness=.020, edge_color=rim):
        self.add(pts, color, thickness / 2, thickness, edge_color)

    def panel(self, pts, color):
        """Arbitrary 3D quad/polygon in Three.js (x, y_up, z_depth) -> Blender (x, -z_depth, y_up)."""
        start = len(self.vertices)
        self.vertices.extend((x, -z_d, y_u) for x, y_u, z_d in pts)
        self.face(tuple(range(start, start + len(pts))), color)

    def export(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(get_paper_mat())
        col = mesh.color_attributes.new(name='ink', type='FLOAT_COLOR', domain='CORNER')
        for face, color in zip(mesh.polygons, self.colors):
            for i in face.loop_indices:
                col.data[i].color = color
        for uv_name in ('paper', 'art'):
            uv = mesh.uv_layers.new(name=uv_name)
            for i, loop in enumerate(mesh.loops):
                x, _, z = self.vertices[loop.vertex_index]
                uv.data[i].uv = (x * .5 + .5, z * .5) if uv_name == 'paper' else (-1, -1)
        return obj


def print_line(c, a, b, w=.035, col='684532', d=.016):
    c.add(stroke([a, b], w), col, d, 0)


def export_glb(out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format='GLB',
        export_yup=True,
        export_extras=True,
        export_texcoords=True,
        export_vertex_color='ACTIVE',
        export_apply=True,
    )


def verify_glb(out_path, required_names):
    out_path = Path(out_path)
    data = out_path.read_bytes()
    magic, version, length = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF' and version == 2 and length == len(data), f'Invalid GLB {out_path}'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out_path))
    names = {ob.name for ob in bpy.data.objects}
    missing = [n for n in required_names if n not in names]
    assert not missing, f'Missing nodes in {out_path.name}: {missing}'
    print(f'Verified {out_path.name} ({len(data)} bytes, {len(names)} objects)')
