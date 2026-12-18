"""Build the shared Song Dynasty cut-paper pop-up botanical library (`public/shared/trees.glb`).

Uses the exact same slotted cut-paper `Card` craft as `countryside.py`:
- Flat vertical cardstock silhouettes with visible warm-cream paper core edge (`rim = 'efdbaf'`)
- Crisp printed dark-brown ink outlines (`ink = '583929'`) and interior bark/needle/leaf ink strokes
- 2 to 4 crossing slotted panels (`slot_0..slot_k`) with `hinge`, `layer`, `delay`, `foldAngle = -pi/2`
  so `stage.js` closes the crossing leaves together like a pop-up book (`slotYaw`)!

Exported root groups (6 authentic cut-paper botanical assets):
  1. `song_pine`        — 4-slot Song ink-paper pine (车轮扇形松针剪纸苍松)
  2. `song_old_pine`    — 4-slot ancient leaning gnarled pine (盘结古松)
  3. `song_willow`      — 4-slot Qingming weeping willow (清明剪纸垂柳)
  4. `song_broadleaf`   — 3-slot Song courtyard broadleaf tree (槐榆杂树)
  5. `song_shrub`       — 2-slot low bank/wall-foot cut-paper shrub (纸艺矮灌木)
  6. `song_flower_bush` — 2-slot spring cut-paper flower bush (春日纸艺花丛)
"""
from pathlib import Path
from math import pi, sin, cos, hypot
from random import Random
import sys
import struct
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[2] / 'public/shared/trees.glb'

if not bpy.app.background:
    raise RuntimeError('Run with --background in a separate Blender process')

rim, ink = 'efdbaf', '583929'
paper_mat = None


def linear(hex_color):
    def channel(c):
        v = int(c, 16) / 255.0
        return v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (*[channel(hex_color[i:i + 2]) for i in (0, 2, 4)], 1.0)


def oval(x, y, rx, ry, angle=0.0, steps=16):
    pts = []
    for i in range(steps):
        a = 2 * pi * i / steps
        u, v = rx * cos(a), ry * sin(a)
        pts.append((x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle)))
    return pts


def stroke(points, width):
    left, right = [], []
    for i, (x, y) in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(i + 1, len(points) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        w = width / max(0.0001, hypot(dx, dy)) / 2.0
        left.append((x - w * dy, y + w * dx))
        right.append((x + w * dy, y - w * dx))
    return left + right[::-1]


def pine_fan_poly(cx, cy, rx, ry, tilt=0.0, lobes=11):
    """Scalloped semicircular Song pine-needle fan silhouette (车轮松针扇剪纸外轮廓)."""
    pts = []
    # Gently curved flat base of the fan
    pts.append((cx - rx * 0.92, cy - ry * 0.14))
    pts.append((cx, cy - ry * 0.22))
    pts.append((cx + rx * 0.92, cy - ry * 0.14))
    # Radiating scalloped needle crown arc from right (0) to left (pi)
    n = lobes * 2 + 1
    for i in range(n):
        t = i / (n - 1)
        ang = t * pi
        peak = 1.0 if i % 2 == 0 else 0.76
        u = rx * peak * cos(ang)
        v = ry * peak * sin(ang)
        pts.append((cx + u * cos(tilt) - v * sin(tilt), cy + u * sin(tilt) + v * cos(tilt)))
    return pts


def broadleaf_cloud_poly(cx, cy, rx, ry, rng, bumps=10):
    """Organic scalloped Song broadleaf foliage cutout silhouette."""
    pts = []
    for i in range(bumps * 2):
        a = (i / (bumps * 2)) * 2 * pi
        r_mod = (1.02 if i % 2 == 0 else 0.84) + rng.uniform(-0.05, 0.05)
        pts.append((cx + rx * r_mod * cos(a), cy + ry * r_mod * sin(a)))
    return pts


class Card:
    """Cut-paper card in Blender XZ vertical plane; thickness runs along -Y (matching countryside.py)."""
    def __init__(self):
        self.vertices, self.faces, self.colors = [], [], []

    def face(self, indices, color):
        self.faces.append(indices)
        self.colors.append(linear(color))

    def add(self, pts, color, depth=0.0, thickness=0.0, edge_color=rim):
        n, start = len(pts), len(self.vertices)
        if sum(x * v - y * u for (x, y), (u, v) in zip(pts, pts[1:] + pts[:1])) < 0:
            pts = pts[::-1]
        self.vertices.extend((x, -depth, z) for x, z in pts)
        self.face(list(range(start, start + n)), color)
        if thickness:
            self.vertices.extend((x, thickness - depth, z) for x, z in pts)
            self.face(list(reversed(range(start + n, start + 2 * n))), color)
            for i in range(n):
                a, b = start + i, start + (i + 1) % n
                self.face([a, a + n, b + n, b], edge_color)

    def trace(self, pts, depth, edge=0.008, color=ink):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            self.add(stroke([a, b], edge), color, depth + 0.0007)

    def outline(self, pts, color, depth, thickness=0.014, edge=0.009, back_trace=True):
        self.add(pts, color, depth, thickness)
        self.trace(pts, depth, edge)
        if back_trace and thickness:
            # Print matching ink outline on the back face of the card so both sides look crisp!
            for a, b in zip(pts, pts[1:] + pts[:1]):
                s_pts = stroke([a, b], edge)
                n, start = len(s_pts), len(self.vertices)
                if sum(x * v - y * u for (x, y), (u, v) in zip(s_pts, s_pts[1:] + s_pts[:1])) < 0:
                    s_pts = s_pts[::-1]
                self.vertices.extend((x, thickness - depth + 0.0007, z) for x, z in s_pts)
                self.face(list(reversed(range(start, start + n))), ink)

    def print_both(self, pts, color, depth, thickness=0.014):
        """Print an interior ink/highlight detail on BOTH front and back faces of a card."""
        self.add(pts, color, depth + 0.0014)
        if thickness:
            n, start = len(pts), len(self.vertices)
            if sum(x * v - y * u for (x, y), (u, v) in zip(pts, pts[1:] + pts[:1])) < 0:
                pts = pts[::-1]
            self.vertices.extend((x, thickness - depth + 0.0014, z) for x, z in pts)
            self.face(list(reversed(range(start, start + n))), color)

    def export(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(paper_mat)
        col = mesh.color_attributes.new(name='ink', type='FLOAT_COLOR', domain='CORNER')
        for face, color in zip(mesh.polygons, self.colors):
            for i in face.loop_indices:
                col.data[i].color = color
        for uv_name in ('paper', 'art'):
            uv = mesh.uv_layers.new(name=uv_name)
            for i, loop in enumerate(mesh.loops):
                x, _, z = self.vertices[loop.vertex_index]
                uv.data[i].uv = (x * 0.5 + 0.5, z * 0.5) if uv_name == 'paper' else (-1.0, -1.0)
        return obj


def make_slot(root, card, name, layer, angle):
    ob = card.export(name)
    ob.parent = root
    ob.rotation_euler.z = angle
    ob['hinge'] = True
    ob['layer'] = layer
    ob['delay'] = layer * 0.11
    ob['foldAngle'] = -pi / 2
    return ob


def draw_pine_fan(card, cx, cy, rx, ry, tilt, col, depth, thick=0.015, n_rays=9):
    """Draw a scalloped cut-paper pine-needle fan with printed radiating ink pine needles!"""
    poly = pine_fan_poly(cx, cy, rx, ry, tilt=tilt, lobes=n_rays)
    card.outline(poly, col, depth, thick, edge=0.009)
    # Printed radiating dark-ink pine needle strokes emanating from the fan hub on BOTH sides
    hub = (cx, cy - ry * 0.12)
    for i in range(n_rays):
        ang = (i + 0.5) / n_rays * pi
        r_len = 0.82 if i % 2 == 0 else 0.68
        u = rx * r_len * cos(ang)
        v = ry * r_len * sin(ang)
        tip = (cx + u * cos(tilt) - v * sin(tilt), cy + u * sin(tilt) + v * cos(tilt))
        card.print_both(stroke([hub, tip], 0.011), '293a28', depth, thick)
    # Subtle warm-green highlight arc near top of fan
    arc = []
    for i in range(7):
        ang = (0.2 + 0.6 * i / 6) * pi
        u, v = rx * 0.52 * cos(ang), ry * 0.54 * sin(ang)
        arc.append((cx + u * cos(tilt) - v * sin(tilt), cy + u * sin(tilt) + v * cos(tilt)))
    card.print_both(stroke(arc, 0.014), '869a63', depth, thick)


# ===========================================================================
# 1. `song_pine` — 4-Slot Song Dynasty Cut-Paper Pine (剪纸车轮苍松)
# ===========================================================================
def build_song_pine():
    root = bpy.data.objects.new('song_pine', None)
    bpy.context.collection.objects.link(root)
    rng = Random(5101)
    panels = [Card(), Card(), Card(), Card()]

    # Gnarled curving pine trunk + spreading horizontal boughs
    trunk = [
        (-0.13, 0.0), (-0.08, 0.35), (-0.11, 0.78), (-0.06, 1.18),
        (-0.52, 1.38), (-0.48, 1.46), (-0.04, 1.32), (0.04, 1.72),
        (-0.34, 1.88), (-0.30, 1.96), (0.05, 1.85), (0.06, 2.24),
        (0.12, 2.22), (0.11, 1.66), (0.54, 1.52), (0.50, 1.43),
        (0.09, 1.52), (0.06, 1.08), (0.44, 1.02), (0.42, 0.94),
        (0.06, 0.95), (0.08, 0.42), (0.14, 0.0),
    ]
    panels[0].outline(trunk, '7a5236', 0.012, 0.030, edge=0.013)
    panels[0].print_both(stroke([(-0.04, 0.06), (-0.02, 0.55), (-0.04, 1.10), (0.04, 1.75)], 0.016), 'b48358', 0.012, 0.030)
    for k in range(6):
        y0 = 0.12 + k * 0.28
        panels[0].print_both(stroke([(-0.06, y0), (0.04, y0 + 0.05)], 0.008), ink, 0.012, 0.030)

    # Cross-slot secondary trunks (slimmer, interlocking cleanly at center)
    for idx, sc in ((1, 0.76), (2, 0.62), (3, 0.54)):
        t_sub = [(x * sc * (1 if idx % 2 else -1), y * (0.96 - idx * 0.02)) for x, y in trunk]
        panels[idx].outline(t_sub, '875d3f', 0.010, 0.020, edge=0.011)

    # Layered scalloped cut-paper pine-needle fans across all 4 crossing slots!
    fans = [
        # (slot_idx, cx, cy, rx, ry, tilt, col, depth)
        (0, -0.52, 1.44, 0.42, 0.25,  0.10, '496444', 0.038),
        (0,  0.48, 1.00, 0.38, 0.22, -0.10, '3e573b', 0.038),
        (0,  0.54, 1.52, 0.42, 0.25, -0.08, '54704c', 0.042),
        (0, -0.34, 1.94, 0.40, 0.24,  0.08, '5d7a52', 0.040),
        (0,  0.08, 2.26, 0.48, 0.28,  0.00, '668358', 0.046),
        (1, -0.44, 1.24, 0.40, 0.24,  0.06, '445e3f', 0.036),
        (1,  0.42, 1.66, 0.42, 0.24, -0.06, '526e4a', 0.038),
        (1, -0.14, 2.08, 0.42, 0.26,  0.04, '607d54', 0.042),
        (2,  0.38, 1.32, 0.36, 0.22, -0.08, '496543', 0.034),
        (2, -0.36, 1.72, 0.38, 0.23,  0.08, '58744e', 0.038),
        (3, -0.32, 1.48, 0.35, 0.21,  0.06, '4c6745', 0.034),
        (3,  0.30, 1.88, 0.36, 0.22, -0.06, '5f7c54', 0.038),
    ]
    for s_idx, cx, cy, rx, ry, tilt, col, d in fans:
        draw_pine_fan(panels[s_idx], cx, cy, rx, ry, tilt, col, d, n_rays=9)

    for i, ang in enumerate([0.0, 1.52, -0.78, 0.76]):
        make_slot(root, panels[i], f'song_pine_slot_{i}', i, ang)
    return root


# ===========================================================================
# 2. `song_old_pine` — 4-Slot Ancient Gnarled Leaning Pine (盘结古松)
# ===========================================================================
def build_song_old_pine():
    root = bpy.data.objects.new('song_old_pine', None)
    bpy.context.collection.objects.link(root)
    panels = [Card(), Card(), Card(), Card()]

    trunk = [
        (-0.18, 0.0), (-0.13, 0.36), (-0.22, 0.84), (-0.16, 1.32),
        (-0.74, 1.58), (-0.70, 1.68), (-0.12, 1.48), (-0.02, 1.96),
        (-0.48, 2.16), (-0.42, 2.26), (0.04, 2.12), (0.14, 2.52),
        (0.22, 2.48), (0.16, 1.92), (0.72, 1.82), (0.68, 1.72),
        (0.14, 1.76), (0.08, 1.24), (0.58, 1.18), (0.54, 1.08),
        (0.08, 1.08), (0.10, 0.48), (0.19, 0.0),
    ]
    panels[0].outline(trunk, '6f4a31', 0.012, 0.034, edge=0.014)
    panels[0].print_both(stroke([(-0.08, 0.08), (-0.10, 0.62), (-0.12, 1.25), (0.04, 1.95)], 0.020), 'ad7b50', 0.012, 0.034)
    # Ancient gnarled knot ring on trunk
    panels[0].print_both(oval(-0.08, 0.72, 0.055, 0.075, 0.15, 10), '4a2f1e', 0.012, 0.034)

    for idx, sc in ((1, 0.74), (2, 0.60), (3, 0.50)):
        t_sub = [(x * sc * (1 if idx % 2 else -1), y * (0.95 - idx * 0.02)) for x, y in trunk]
        panels[idx].outline(t_sub, '7e563a', 0.010, 0.022, edge=0.011)

    fans = [
        (0, -0.74, 1.66, 0.52, 0.28,  0.12, '435e3f', 0.040),
        (0,  0.58, 1.16, 0.46, 0.25, -0.10, '3c5539', 0.040),
        (0,  0.72, 1.80, 0.50, 0.28, -0.10, '506c48', 0.044),
        (0, -0.46, 2.24, 0.48, 0.27,  0.08, '58754e', 0.042),
        (0,  0.16, 2.54, 0.56, 0.31,  0.00, '628055', 0.048),
        (1, -0.54, 1.46, 0.46, 0.26,  0.08, '456040', 0.038),
        (1,  0.52, 1.90, 0.48, 0.27, -0.06, '526e4a', 0.040),
        (1, -0.16, 2.34, 0.48, 0.28,  0.04, '5e7b53', 0.044),
        (2,  0.46, 1.48, 0.42, 0.24, -0.08, '486442', 0.036),
        (2, -0.44, 1.94, 0.44, 0.25,  0.08, '56724c', 0.038),
        (3, -0.38, 1.66, 0.40, 0.23,  0.06, '4a6644', 0.036),
        (3,  0.38, 2.12, 0.42, 0.24, -0.06, '5d7a52', 0.040),
    ]
    for s_idx, cx, cy, rx, ry, tilt, col, d in fans:
        draw_pine_fan(panels[s_idx], cx, cy, rx, ry, tilt, col, d, n_rays=11)

    for i, ang in enumerate([0.0, 1.48, -0.82, 0.72]):
        make_slot(root, panels[i], f'song_old_pine_slot_{i}', i, ang)
    return root


# ===========================================================================
# 3. `song_willow` — 4-Slot Qingming Weeping Willow (清明剪纸垂柳)
# ===========================================================================
def build_song_willow():
    root = bpy.data.objects.new('song_willow', None)
    bpy.context.collection.objects.link(root)
    rng = Random(5103)
    panels = [Card(), Card(), Card(), Card()]

    stem = [
        (-0.13, 0.0), (-0.095, 0.30), (-0.16, 0.78), (-0.13, 1.00), (-0.36, 1.38),
        (-0.26, 1.34), (-0.055, 1.12), (0.025, 1.62), (0.07, 1.58), (0.04, 1.04),
        (0.41, 1.38), (0.36, 1.25), (0.016, 0.84), (0.047, 0.49), (0.038, 0.18), (0.117, 0.0),
    ]
    panels[0].outline(stem, '805136', 0.010, 0.034, edge=0.014)
    panels[0].print_both([(-0.082, 0.02), (-0.057, 0.43), (-0.115, 0.82), (-0.087, 0.99), (-0.04, 0.78), (-0.02, 0.35)],
                         'bd8553', 0.010, 0.034)
    for i, sc in enumerate([0.72, 0.54, 0.46]):
        panels[i + 1].outline([(x * sc, y * 0.97) for x, y in stem], '956440', 0.010, 0.020, edge=0.012)

    sprays = [
        (-0.46, 1.62, 0.34, 0.98, -0.26), (0.36, 1.65, 0.37, 1.05, 0.34),
        (-0.16, 1.74, 0.39, 0.84,  0.02), (0.05, 1.82, 0.34, 0.88, 0.18),
        (-0.48, 1.50, 0.31, 0.96, -0.12), (0.46, 1.50, 0.31, 1.00, 0.13),
        (-0.24, 1.72, 0.30, 1.02, -0.12), (0.20, 1.74, 0.31, 0.93, 0.12),
        (-0.02, 1.85, 0.27, 0.78,  0.02),
    ]
    greens = ['71905b', '839b58', 'a4ad60', '829d5c', '99b56d', '9fb367', '8faa5e', '96b76d', 'bacc84']
    for j, (x, y, w, h, slope) in enumerate(sprays):
        c = panels[[0, 0, 1, 1, 2, 2, 3, 3, 0][j]]
        d = 0.044 + (j % 2) * 0.018 + (j == 8) * 0.034
        def branch(u, t):
            return (x + w * u * (0.74 + 0.26 * t) + slope * t * t + 0.024 * sin(t * 5 + u * 2),
                    y - h * t - 0.15 * u * u * (1 - t))
        pts = [branch(i / 10, 0) for i in range(-10, 11)]
        for k in range(4):
            u = 1 - 0.5 * k
            end = 0.80 + 0.36 * rng.random() - 0.075 * abs(u)
            pts.extend([branch(u, 0.3), branch(u - 0.025, 0.65), branch(u - 0.13, end - 0.115),
                        branch(u - 0.22, end), branch(u - 0.29, end - 0.12),
                        branch(u - 0.43, end - 0.14), branch(u - 0.5, 0.65)])
        pts += [branch(-1, 0.3)]
        c.outline(pts, greens[j], d, 0.014, edge=0.011)
        c.print_both(stroke([branch(i / 10, 0.04) for i in range(-8, 8)], 0.014), 'e1dd8a', d, 0.014)
        for a in range(4):
            u = -0.75 + 0.5 * a
            c.print_both(stroke([branch(u, t / 20) for t in range(2, 16)], 0.008), '63763d', d, 0.014)

    for i, ang in enumerate([0.0, 1.47, -0.82, 0.70]):
        make_slot(root, panels[i], f'song_willow_slot_{i}', i, ang)
    return root


# ===========================================================================
# 4. `song_broadleaf` — 3-Slot Song Courtyard Broadleaf Tree (剪纸槐榆杂树)
# ===========================================================================
def build_song_broadleaf():
    root = bpy.data.objects.new('song_broadleaf', None)
    bpy.context.collection.objects.link(root)
    rng = Random(5104)
    panels = [Card(), Card(), Card()]

    trunk = [
        (-0.12, 0.0), (-0.08, 0.45), (-0.05, 0.92), (-0.36, 1.42), (-0.28, 1.46),
        (-0.02, 1.12), (0.04, 1.62), (0.10, 1.58), (0.05, 1.06), (0.38, 1.38),
        (0.32, 1.28), (0.06, 0.88), (0.08, 0.38), (0.13, 0.0),
    ]
    panels[0].outline(trunk, '76533c', 0.010, 0.028, edge=0.012)
    panels[0].print_both(stroke([(-0.03, 0.05), (0.0, 0.52), (-0.01, 1.05)], 0.014), 'b5885e', 0.010, 0.028)
    for idx, sc in ((1, 0.72), (2, 0.56)):
        panels[idx].outline([(x * sc, y * 0.96) for x, y in trunk], '876249', 0.010, 0.018, edge=0.010)

    clouds = [
        (0, -0.36, 1.48, 0.44, 0.32, '6b8751', 0.034),
        (0,  0.38, 1.44, 0.42, 0.30, '7c9658', 0.036),
        (0,  0.02, 1.84, 0.52, 0.36, '8ca362', 0.040),
        (1, -0.30, 1.60, 0.42, 0.30, '617d4b', 0.034),
        (1,  0.32, 1.64, 0.44, 0.32, '7e985b', 0.038),
        (2, -0.22, 1.52, 0.38, 0.28, '738f54', 0.034),
        (2,  0.24, 1.76, 0.40, 0.30, '8fa666', 0.038),
    ]
    for s_idx, cx, cy, rx, ry, col, d in clouds:
        poly = broadleaf_cloud_poly(cx, cy, rx, ry, rng, bumps=10)
        panels[s_idx].outline(poly, col, d, 0.014, edge=0.009)
        panels[s_idx].print_both(stroke([(cx - rx * 0.45, cy - ry * 0.15), (cx, cy + ry * 0.12), (cx + rx * 0.42, cy - ry * 0.10)], 0.012),
                                 '50653a', d, 0.014)

    for i, ang in enumerate([0.0, 1.06, -1.04]):
        make_slot(root, panels[i], f'song_broadleaf_slot_{i}', i, ang)
    return root


# ===========================================================================
# 5. `song_shrub` — 2-Slot Low Cut-Paper Bank Shrub (纸艺矮灌木丛)
# ===========================================================================
def build_song_shrub():
    root = bpy.data.objects.new('song_shrub', None)
    bpy.context.collection.objects.link(root)
    rng = Random(5105)
    panels = [Card(), Card()]

    for idx, c in enumerate(panels):
        # Multi-stem woody base
        for bx, tx, ty in ((-0.12, -0.34, 0.58), (0.0, 0.02, 0.72), (0.12, 0.34, 0.54)):
            c.outline(stroke([(bx, 0.0), ((bx + tx) * 0.5, ty * 0.55), (tx, ty)], 0.045), '73503b', 0.008, 0.016, edge=0.007)
        # Low layered scalloped foliage pads
        pads = [
            (-0.32, 0.46, 0.30, 0.22, '5b7849', 0.022),
            ( 0.32, 0.44, 0.28, 0.21, '6c8851', 0.024),
            ( 0.00, 0.62, 0.36, 0.25, '7d995a', 0.028),
        ]
        for cx, cy, rx, ry, col, d in pads:
            poly = broadleaf_cloud_poly(cx, cy, rx, ry, rng, bumps=8)
            c.outline(poly, col, d, 0.012, edge=0.008)
            c.print_both(stroke([(cx - rx * 0.4, cy), (cx, cy + ry * 0.18), (cx + rx * 0.4, cy - 0.02)], 0.010), '476038', d, 0.012)

    for i, ang in enumerate([0.0, 1.54]):
        make_slot(root, panels[i], f'song_shrub_slot_{i}', i, ang)
    return root


# ===========================================================================
# 6. `song_flower_bush` — 2-Slot Spring Cut-Paper Flower Bush (春日纸艺花丛)
# ===========================================================================
def build_song_flower_bush():
    root = bpy.data.objects.new('song_flower_bush', None)
    bpy.context.collection.objects.link(root)
    panels = [Card(), Card()]

    for idx, c in enumerate(panels):
        # Fan of 7 cut-paper leaves
        for i in range(7):
            u = (i - 3) / 3.0
            c.outline(oval(u * 0.36, 0.14, 0.10, 0.22 - 0.04 * abs(u), -u * 0.72, 12),
                      ['6c894b', '557546', '8ea058'][i % 3], 0.012 + (i % 3) * 0.006, 0.010, edge=0.006)
        # 5 paper blossoms with 5 petals + warm golden center on BOTH sides
        blossoms = [(-0.28, 0.26, 'fff0cd'), (-0.06, 0.38, 'f59b79'), (0.12, 0.24, 'fff5dc'),
                    (0.26, 0.33, 'f6b395'), (-0.16, 0.18, 'fae2a2')]
        for bi, (fx, fy, fcol) in enumerate(blossoms):
            bd = 0.036 + bi * 0.003
            for k in range(5):
                t = k * pi * 0.4 + idx * 0.2
                c.print_both(oval(fx + 0.045 * sin(t), fy + 0.045 * cos(t), 0.036, 0.038, -t, 9), fcol, bd, 0.010)
            c.print_both(oval(fx, fy, 0.026, 0.026, 0.0, 9), 'd6913f', bd + 0.002, 0.010)

    for i, ang in enumerate([0.0, 1.52]):
        make_slot(root, panels[i], f'song_flower_bush_slot_{i}', i, ang)
    return root


def render_contact_sheet(out_png):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 20
    scene.render.resolution_x = 900
    scene.render.resolution_y = 560
    scene.render.filepath = str(out_png)

    paper_mat.use_nodes = True
    nt = paper_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.88
    vcol = nt.nodes.new('ShaderNodeAttribute')
    vcol.attribute_name = 'ink'
    nt.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    world = bpy.data.worlds.new('StudioWorld')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.91, 0.87, 0.76, 1.0)
    bg.inputs['Strength'].default_value = 0.90

    # Arrange all 6 botanical assets in a clean 2x3 studio showcase
    spots = {
        'song_pine':        (-2.6,  1.2, 0.0),
        'song_old_pine':    ( 0.0,  1.2, 0.0),
        'song_willow':      ( 2.6,  1.2, 0.0),
        'song_broadleaf':   (-2.4, -1.6, 0.0),
        'song_shrub':       ( 0.0, -1.6, 0.0),
        'song_flower_bush': ( 2.2, -1.6, 0.0),
    }
    for name, loc in spots.items():
        bpy.data.objects[name].location = loc

    sun = bpy.data.lights.new('Sun', type='SUN')
    sun.energy = 2.6
    sun_ob = bpy.data.objects.new('Sun', sun)
    bpy.context.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (0.72, 0.22, -0.48)

    cam = bpy.data.cameras.new('Cam')
    cam.lens = 42
    cam_ob = bpy.data.objects.new('Cam', cam)
    bpy.context.collection.objects.link(cam_ob)
    cam_ob.location = (0.0, -9.2, 6.4)
    cam_ob.rotation_euler = (Vector((0.0, -0.2, 1.0)) - cam_ob.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_ob

    bpy.ops.render.render(write_still=True)
    print(f'Rendered cut-paper botanical sheet to {out_png}')


def main():
    global paper_mat
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paper_mat = bpy.data.materials.new('paper')
    paper_mat.use_nodes = True
    nt = paper_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.88
    vcol = nt.nodes.new('ShaderNodeAttribute')
    vcol.attribute_name = 'ink'
    nt.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    build_song_pine()
    build_song_old_pine()
    build_song_willow()
    build_song_broadleaf()
    build_song_shrub()
    build_song_flower_bush()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT),
        export_format='GLB',
        export_extras=True,
        export_yup=True,
        export_materials='EXPORT',
    )
    size = OUT.stat().st_size
    assert size > 10000, f'GLB too small: {size}'
    print(f'Exported {OUT} ({size} bytes)')

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        out_png = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else '/tmp/trees_sheet.png'
        render_contact_sheet(out_png)


if __name__ == '__main__':
    main()
