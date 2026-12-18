"""Reusable Northern Song Cut-Paper Vehicle & Ox Library.

Builds `public/shared/vehicles.glb` with 4 museum-grade cut-paper vehicles
(all facing local +X, resting cleanly on y = 0):
  1. `tassel_ox_cart`     (04-06 双牛拉流苏穹顶高轮大篷车, length ~3.1)
  2. `parked_tassel_cart` (04-05 停放流苏篷车, unhitched + barrel, length ~1.7)
  3. `bamboo_ox_cart`     (04-08 东行菱格竹席拱顶双牛篷车, length ~3.0)
  4. `black_sedan`        (04-05 & 04-08 黑顶木格窗方轿)

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/vehicles.py
Optional Cycles CPU 2x2 studio close-up sheet:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/vehicles.py -- --render /path/to/vehicles_sheet.png
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import export_glb, get_paper_mat, group, linear, verify_glb  # noqa: E402

OUT = ROOT / 'public/shared/vehicles.glb'

# ---------------------------------------------------------------------------
# Song Mineral-Ink Cut-Paper Palette
# ---------------------------------------------------------------------------
CORE = 'f4e8d1'          # warm cream cut-paper edge
WOOD_DARK = '4e3622'     # dark seasoned timber / axles / frames
WOOD_MID = '6e4e30'      # wagon frame / wheel felloes / shafts
WOOD_WARM = '876440'     # wagon planks / slats / spokes
WOOD_LIGHT = 'a27d52'    # barrel staves / light bamboo poles
IRON_DARK = '372d26'     # tire bands / linchpins / barrel hoops / hoof
ROPE_HEMP = 'b59a72'     # braided hemp traces / harness lashings

# Tassel canopy (harmonious layered Song felt/straw earth tones — no harsh checkerboard)
TASSEL_A = '98784e'
TASSEL_B = '8f7048'
TASSEL_C = '876841'
TASSEL_D = '7e613c'
TASSEL_BAND = '564028'
TASSEL_RIDGE = '3f2d1e'

# Bamboo canopy (pale woven bamboo mat + dark diagonal diamond ribs)
BAMBOO_MAT = 'c9ae7a'
BAMBOO_INNER = 'a98f5f'
BAMBOO_RIB = '5a4328'
BAMBOO_ARCH = '49331f'

# Cargo bundles / sedan fabrics
CARGO_CLOTH = 'b89e78'
CARGO_SACK = 'c7b494'
CARGO_CHEST = '66452a'
LACQUER_BLACK = '2b2627'
LACQUER_EDGE = '473f3f'
SEDAN_WOOD = '593d27'
SEDAN_PANEL = '452f1f'
SEDAN_INTERIOR = '3a291d'
SEDAN_CURTAIN = '967a58'

# Ox palettes (deep chestnut shaft ox & warm dun-ochre lead ox)
OX_CHESTNUT = {
    'coat': '6b4730',
    'flank': '755037',
    'shadow': '553623',
    'ridge': '482d1c',
    'belly': '855d40',
    'muzzle': '947052',
    'horn_base': 'd8c6a2',
    'horn_tip': '3e3127',
    'hoof': '352922',
    'eye': '241d19',
    'harness': '4f3723',
}

OX_DUN = {
    'coat': '8b6442',
    'flank': '966e4a',
    'shadow': '6f4d31',
    'ridge': '5d3f26',
    'belly': 'a67e58',
    'muzzle': 'b38e6a',
    'horn_base': 'ded0b0',
    'horn_tip': '46372b',
    'hoof': '3a2d24',
    'eye': '261e1a',
    'harness': '573d27',
}


def shade(h, k=0.90):
    return bytes(max(0, min(255, round(v * k))) for v in bytes.fromhex(h)).hex()


def setup_paper_material():
    mat = get_paper_mat()
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.88
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.08
    vcol = next((n for n in nt.nodes if n.type == 'VERTEX_COLOR'), None)
    if vcol is None:
        vcol = nt.nodes.new('ShaderNodeVertexColor')
    vcol.layer_name = 'ink'
    if not bsdf.inputs['Base Color'].is_linked:
        nt.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


# ---------------------------------------------------------------------------
# Coordinate & Slotted Cut-Paper Geometry Engine (Three.js +X fwd, +Y up, +Z right)
# ---------------------------------------------------------------------------
AXIS = {'side': (0, 0, 1), 'front': (1, 0, 0), 'top': (0, 1, 0)}


def to_bl(p):
    """Three.js (x, y_up, z_side) -> Blender (x, -z_side, y_up)."""
    return Vector((p[0], -p[2], p[1]))


def lift(plane, u, v, w):
    """Lift 2D (u, v) on plane at offset w into 3D Three.js (x, y, z)."""
    if plane == 'side':   # (x, y) at z = w
        return (u, v, w)
    if plane == 'front':  # (z, y) at x = w
        return (w, v, u)
    return (u, w, v)      # 'top': (x, z) at y = w


def newell(pts):
    n = [0.0, 0.0, 0.0]
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:] + pts[:1]):
        n[0] += (y0 - y1) * (z0 + z1)
        n[1] += (z0 - z1) * (x0 + x1)
        n[2] += (x0 - x1) * (y0 + y1)
    return n


class Piece:
    """Slotted cut-paper mesh builder in Three.js world units (+X fwd, +Y up, +Z right)."""

    def __init__(self, name, parent_obj=None, pivot=(0.0, 0.0, 0.0), parent_world_pivot=(0.0, 0.0, 0.0)):
        self.pivot = tuple(pivot)
        self.origin_bl = to_bl(self.pivot)
        mesh = bpy.data.meshes.new(name)
        self.obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(self.obj)
        if parent_obj is not None:
            self.obj.parent = parent_obj
            self.obj.location = self.origin_bl - to_bl(parent_world_pivot)
        else:
            self.obj.location = self.origin_bl
        self.vertices = []
        self.faces = []
        self.colors = []

    def face(self, pts, color, out=None):
        """Add polygon in Three.js world coords; ensures outward normal in Blender space."""
        bl_pts = [to_bl(p) - self.origin_bl for p in pts]
        if out is not None:
            out_bl = to_bl(out)
            n = newell([(v.x, v.y, v.z) for v in bl_pts])
            if n[0] * out_bl.x + n[1] * out_bl.y + n[2] * out_bl.z < 0:
                bl_pts = bl_pts[::-1]
        i = len(self.vertices)
        self.vertices.extend(bl_pts)
        self.faces.append(tuple(range(i, i + len(bl_pts))))
        self.colors.append(linear(color))

    def card(self, plane, pts, at, thick, color, back=None, edge=CORE):
        """Extrude a 2D silhouette into a crisp cut-paper card with cream paper edges."""
        if back is None:
            back = shade(color, 0.94)
        a = AXIS[plane]
        pos = [lift(plane, u, v, at + thick * 0.5) for u, v in pts]
        neg = [lift(plane, u, v, at - thick * 0.5) for u, v in pts]
        self.face(pos, color, a)
        self.face(neg, back, (-a[0], -a[1], -a[2]))
        area = sum(u0 * v1 - u1 * v0 for (u0, v0), (u1, v1) in zip(pts, pts[1:] + pts[:1]))
        for j in range(len(pts)):
            k = (j + 1) % len(pts)
            (u0, v0), (u1, v1) = pts[j], pts[k]
            nu, nv = (v1 - v0, u0 - u1) if area > 0 else (v0 - v1, u1 - u0)
            o = lift(plane, nu, nv, 0.0)
            self.face([pos[j], pos[k], neg[k], neg[j]], edge, o)

    def rect(self, plane, u0, u1, v0, v1, at, thick, color, **kw):
        self.card(plane, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], at, thick, color, **kw)

    def box(self, x0, x1, y0, y1, z0, z1, color, top=None, bottom=None, end=None):
        """Crisp 6-face closed cuboid in Three.js world coords."""
        c_top = top or shade(color, 1.06)
        c_bot = bottom or shade(color, 0.80)
        c_end = end or shade(color, 0.90)
        self.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], c_top, (0, 1, 0))
        self.face([(x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)], c_bot, (0, -1, 0))
        self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], color, (0, 0, 1))
        self.face([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], shade(color, 0.94), (0, 0, -1))
        self.face([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], c_end, (1, 0, 0))
        self.face([(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)], shade(c_end, 0.95), (-1, 0, 0))

    def beam(self, p0, p1, w, h, color, cap=True):
        """Oriented rectangular timber beam from p0 to p1 (width w sideways, height h)."""
        a = Vector(p0)
        b = Vector(p1)
        d = b - a
        if d.length < 1e-5:
            return
        t = d.normalized()
        up_ref = Vector((0, 1, 0)) if abs(t.y) < 0.92 else Vector((1, 0, 0))
        side = t.cross(up_ref).normalized() * (w * 0.5)
        up = side.normalized().cross(t).normalized() * (h * 0.5)
        r0 = [a - side - up, a + side - up, a + side + up, a - side + up]
        r1 = [b - side - up, b + side - up, b + side + up, b - side + up]
        c_top = shade(color, 1.07)
        c_bot = shade(color, 0.82)
        c_s = color
        side_cols = [c_bot, c_s, c_top, shade(c_s, 0.93)]
        for i in range(4):
            j = (i + 1) % 4
            quad = [tuple(r0[i]), tuple(r1[i]), tuple(r1[j]), tuple(r0[j])]
            mid = (r0[i] + r0[j] + r1[i] + r1[j]) * 0.25 - (a + b) * 0.5
            self.face(quad, side_cols[i], tuple(mid))
        if cap:
            self.face([tuple(v) for v in r0], shade(color, 0.88), tuple(-t))
            self.face([tuple(v) for v in r1], shade(color, 0.88), tuple(t))

    def tube(self, pts, radii, colors, sides=6, cap=True):
        """Swept multi-segment tapered tube along a 3D polyline (for horns, tail, ropes)."""
        if isinstance(radii, (int, float)):
            radii = [float(radii)] * len(pts)
        if isinstance(colors, str):
            colors = [colors] * len(pts)
        rings = []
        prev_u = None
        for idx, p in enumerate(pts):
            pv = Vector(p)
            if idx == 0:
                t = (Vector(pts[1]) - pv).normalized()
            elif idx == len(pts) - 1:
                t = (pv - Vector(pts[-2])).normalized()
            else:
                t = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
                u = t.cross(ref).normalized()
            else:
                u = (prev_u - t * prev_u.dot(t))
                u = u.normalized() if u.length > 1e-5 else t.cross(Vector((0, 1, 0))).normalized()
            v = t.cross(u).normalized()
            prev_u = u
            r = radii[idx]
            ring = []
            for s in range(sides):
                ang = s * math.tau / sides
                ring.append(pv + (u * math.cos(ang) + v * math.sin(ang)) * r)
            rings.append((pv, t, ring))
        for i in range(len(rings) - 1):
            c0, _, r0 = rings[i]
            c1, _, r1 = rings[i + 1]
            mid_c = (c0 + c1) * 0.5
            col = colors[i]
            for s in range(sides):
                sn = (s + 1) % sides
                quad = [tuple(r0[s]), tuple(r1[s]), tuple(r1[sn]), tuple(r0[sn])]
                out = (r0[s] + r0[sn] + r1[s] + r1[sn]) * 0.25 - mid_c
                # Subtle top/bottom shading
                k = 1.05 if out.y > 0 else 0.90
                self.face(quad, shade(col, k), tuple(out))
        if cap:
            c0, t0, r0 = rings[0]
            c1, t1, r1 = rings[-1]
            self.face([tuple(v) for v in r0], shade(colors[0], 0.88), tuple(-t0))
            self.face([tuple(v) for v in r1], shade(colors[-1], 0.88), tuple(t1))

    def cylinder_y(self, cx, cz, y0, y1, r0, r1, color, sides=14, cap_top=True, cap_bot=True):
        """Vertical tapered cylinder (for barrels/hubs)."""
        bot = [(cx + r0 * math.cos(i * math.tau / sides), y0, cz + r0 * math.sin(i * math.tau / sides)) for i in range(sides)]
        top = [(cx + r1 * math.cos(i * math.tau / sides), y1, cz + r1 * math.sin(i * math.tau / sides)) for i in range(sides)]
        for i in range(sides):
            j = (i + 1) % sides
            ang = (i + 0.5) * math.tau / sides
            col = shade(color, 1.04 if math.cos(ang) > 0 else 0.92)
            self.face([bot[i], bot[j], top[j], top[i]], col, (math.cos(ang), 0.0, math.sin(ang)))
        if cap_top:
            self.face(top, shade(color, 1.06), (0, 1, 0))
        if cap_bot:
            self.face(bot, shade(color, 0.80), (0, -1, 0))

    def finish(self):
        mesh = self.obj.data
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        mesh.materials.append(get_paper_mat())
        col = mesh.color_attributes.new(name='ink', type='FLOAT_COLOR', domain='CORNER')
        for face, color in zip(mesh.polygons, self.colors):
            for idx in face.loop_indices:
                col.data[idx].color = color
        for uv_name in ('paper', 'art'):
            layer = mesh.uv_layers.new(name=uv_name)
            for idx, loop in enumerate(mesh.loops):
                x, _, z = self.vertices[loop.vertex_index]
                layer.data[idx].uv = (x * 0.5 + 0.5, z * 0.5) if uv_name == 'paper' else (-1.0, -1.0)
        return self.obj


def make_empty(name, parent=None, pos=(0.0, 0.0, 0.0), parent_pos=(0.0, 0.0, 0.0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
        e.location = to_bl(pos) - to_bl(parent_pos)
    else:
        e.location = to_bl(pos)
    return e


def oval_2d(cx, cy, rx, ry, steps=12):
    return [
        (cx + rx * math.cos(i * math.tau / steps), cy + ry * math.sin(i * math.tau / steps))
        for i in range(steps)
    ]


# ---------------------------------------------------------------------------
# 1. Sculpted Slotted Cut-Paper Song Ox Builder
# ---------------------------------------------------------------------------
def build_ox(parent_root, prefix, ox_pos, pal, stride=0.0, head_yaw=0.0, has_yoke_pad=True):
    """Build a sculpted slotted cut-paper Song ox facing +X, resting cleanly on y = 0.

    Returns dict of key harness anchor points in parent world coords.
    """
    ox_x, ox_y, ox_z = ox_pos
    ox_root = make_empty(prefix, parent_root, (ox_x, ox_y, ox_z))

    # --- Torso (slotted cut-paper profile + layered flanks + 5 transverse cross-ribs) ---
    body_piv = (ox_x, ox_y + 0.44, ox_z)
    body = Piece(f'{prefix}_body', ox_root, body_piv, (ox_x, ox_y, ox_z))

    # Central sculpted side silhouette (muscular shoulder hump, dipping back, rounded rump,
    # curved chest/dewlap, plump belly — ZERO rectangular bricks!)
    torso_pts = [
        (ox_x - 0.38, ox_y + 0.50),  # rump rear
        (ox_x - 0.35, ox_y + 0.59),  # rump upper
        (ox_x - 0.25, ox_y + 0.625), # croup peak
        (ox_x - 0.12, ox_y + 0.595), # loin dip
        (ox_x - 0.01, ox_y + 0.605), # mid back
        (ox_x + 0.08, ox_y + 0.655), # shoulder hump rise
        (ox_x + 0.15, ox_y + 0.695), # muscular shoulder hump (肩峰)
        (ox_x + 0.22, ox_y + 0.675), # hump front slope
        (ox_x + 0.28, ox_y + 0.615), # crest to neck
        (ox_x + 0.32, ox_y + 0.54),  # neck base front
        (ox_x + 0.33, ox_y + 0.45),  # chest front
        (ox_x + 0.29, ox_y + 0.36),  # dewlap lower (垂肉)
        (ox_x + 0.21, ox_y + 0.31),  # brisket
        (ox_x + 0.08, ox_y + 0.288), # deep ribcage belly
        (ox_x - 0.07, ox_y + 0.295), # mid belly
        (ox_x - 0.20, ox_y + 0.325), # tucked flank
        (ox_x - 0.30, ox_y + 0.365), # rear thigh curve
        (ox_x - 0.36, ox_y + 0.43),  # lower buttock
    ]
    body.card('side', torso_pts, ox_z, 0.056, pal['coat'], back=pal['coat'], edge=pal['ridge'])

    # Flank bas-relief side cards (gives sculptural rounded barrel volume + subtle ridge/belly shading)
    soft_edge = shade(pal['coat'], 1.18)
    flank_pts = [
        (ox_x - 0.33, ox_y + 0.49),
        (ox_x - 0.29, ox_y + 0.575),
        (ox_x - 0.18, ox_y + 0.595),
        (ox_x - 0.02, ox_y + 0.585),
        (ox_x + 0.12, ox_y + 0.645),
        (ox_x + 0.21, ox_y + 0.62),
        (ox_x + 0.26, ox_y + 0.52),
        (ox_x + 0.24, ox_y + 0.38),
        (ox_x + 0.13, ox_y + 0.32),
        (ox_x - 0.06, ox_y + 0.32),
        (ox_x - 0.22, ox_y + 0.355),
        (ox_x - 0.31, ox_y + 0.41),
    ]
    for s in (-1, 1):
        body.card('side', flank_pts, ox_z + s * 0.058, 0.036, pal['flank'], back=pal['shadow'], edge=soft_edge)

    # Outer ribcage/shoulder curved cheek cards for plump silhouette
    rib_pts = [
        (ox_x - 0.22, ox_y + 0.48),
        (ox_x - 0.14, ox_y + 0.555),
        (ox_x + 0.04, ox_y + 0.565),
        (ox_x + 0.17, ox_y + 0.57),
        (ox_x + 0.21, ox_y + 0.46),
        (ox_x + 0.14, ox_y + 0.365),
        (ox_x - 0.06, ox_y + 0.355),
        (ox_x - 0.20, ox_y + 0.395),
    ]
    for s in (-1, 1):
        body.card('side', rib_pts, ox_z + s * 0.095, 0.022, pal['coat'], back=pal['shadow'], edge=soft_edge)

    # 5 Transverse slotted cross-ribs (exact slotted-card volume from front, 3/4, and above)
    rib_specs = [
        # (dx, y_bot, y_top, half_w, color)
        (-0.27, 0.37, 0.605, 0.105, pal['shadow']),
        (-0.14, 0.32, 0.590, 0.122, pal['coat']),
        (0.00,  0.30, 0.598, 0.130, pal['coat']),
        (0.13,  0.31, 0.675, 0.120, pal['flank']),
        (0.23,  0.35, 0.640, 0.098, pal['shadow']),
    ]
    for dx, yb, yt, hw, col in rib_specs:
        cy = ox_y + (yb + yt) * 0.5
        ry = (yt - yb) * 0.5
        # Teardrop/oval cross-section slightly fuller at belly, narrower at spine
        pts = []
        steps = 12
        for i in range(steps):
            a = i * math.tau / steps
            ca, sa = math.cos(a), math.sin(a)
            w_mod = hw * (0.86 if sa > 0 else 1.02)
            pts.append((ox_z + w_mod * ca, cy + ry * sa))
        body.card('front', pts, ox_x + dx, 0.018, col, back=shade(col, 0.94), edge=shade(col, 1.14))

    # Subtle darker dorsal spine strip & lighter warm belly strip
    spine_pts = [
        (ox_x - 0.30, ox_y + 0.60),
        (ox_x - 0.14, ox_y + 0.585),
        (ox_x + 0.04, ox_y + 0.61),
        (ox_x + 0.15, ox_y + 0.692),
        (ox_x + 0.24, ox_y + 0.645),
        (ox_x + 0.22, ox_y + 0.605),
        (ox_x + 0.14, ox_y + 0.645),
        (ox_x + 0.02, ox_y + 0.57),
        (ox_x - 0.14, ox_y + 0.555),
        (ox_x - 0.28, ox_y + 0.57),
    ]
    body.card('side', spine_pts, ox_z, 0.064, pal['ridge'], back=pal['ridge'], edge=pal['ridge'])

    belly_pts = [
        (ox_x + 0.22, ox_y + 0.34),
        (ox_x + 0.08, ox_y + 0.286),
        (ox_x - 0.08, ox_y + 0.292),
        (ox_x - 0.20, ox_y + 0.33),
        (ox_x - 0.18, ox_y + 0.36),
        (ox_x - 0.06, ox_y + 0.335),
        (ox_x + 0.08, ox_y + 0.33),
        (ox_x + 0.20, ox_y + 0.37),
    ]
    body.card('side', belly_pts, ox_z, 0.062, pal['belly'], back=pal['belly'], edge=shade(pal['belly'], 1.10))

    # Wooden/leather harness collar pad over the shoulder hump
    if has_yoke_pad:
        col_pts = []
        for i in range(10):
            a = -0.25 * math.pi + i * (1.50 * math.pi) / 9
            col_pts.append((ox_z + 0.132 * math.cos(a), ox_y + 0.52 + 0.185 * math.sin(a)))
        for i in range(9, -1, -1):
            a = -0.25 * math.pi + i * (1.50 * math.pi) / 9
            col_pts.append((ox_z + 0.108 * math.cos(a), ox_y + 0.52 + 0.155 * math.sin(a)))
        body.card('front', col_pts, ox_x + 0.155, 0.032, pal['harness'], back=pal['harness'], edge=shade(pal['harness'], 1.15))

    body.finish()

    # --- Sculpted Bovine Head + Neck + Sweeping Curved Crescent Horns ---
    head_piv = (ox_x + 0.28, ox_y + 0.54, ox_z)
    head = Piece(f'{prefix}_head', body.obj, head_piv, body_piv)

    # Side profile of neck, broad brow, Roman nose, blunt muzzle, curved jaw & dewlap
    hx, hy, hz = ox_x, ox_y, ox_z
    head_side = [
        (hx + 0.23, hy + 0.59),   # upper neck overlap
        (hx + 0.33, hy + 0.625),  # poll / crown
        (hx + 0.40, hy + 0.615),  # forehead
        (hx + 0.47, hy + 0.555),  # nose bridge
        (hx + 0.535, hy + 0.495), # upper muzzle
        (hx + 0.540, hy + 0.445), # blunt snout front
        (hx + 0.505, hy + 0.425), # lower lip
        (hx + 0.435, hy + 0.445), # jaw curve
        (hx + 0.380, hy + 0.455), # cheek
        (hx + 0.330, hy + 0.415), # throat dewlap
        (hx + 0.255, hy + 0.435), # lower neck overlap
    ]
    head.card('side', head_side, hz, 0.046, pal['coat'], back=pal['coat'], edge=shade(pal['coat'], 0.90))

    # Cheeks / brow layered cards for sculpted 3D bovine head width
    cheek_side = [
        (hx + 0.30, hy + 0.59),
        (hx + 0.39, hy + 0.60),
        (hx + 0.46, hy + 0.53),
        (hx + 0.44, hy + 0.46),
        (hx + 0.35, hy + 0.46),
        (hx + 0.29, hy + 0.51),
    ]
    for s in (-1, 1):
        head.card('side', cheek_side, hz + s * 0.036, 0.022, pal['flank'], back=pal['shadow'], edge=soft_edge)

    # Transverse brow plate & warm muzzle block (slotted front cards)
    head.card('front', oval_2d(hz, hy + 0.56, 0.068, 0.062, 10), hx + 0.37, 0.022, pal['flank'], edge=soft_edge)
    head.card('front', oval_2d(hz, hy + 0.47, 0.044, 0.042, 10), hx + 0.50, 0.026, pal['muzzle'], edge=shade(pal['muzzle'], 1.12))

    # Ink-dot eyes & dark nostrils
    for s in (-1, 1):
        head.card('side', oval_2d(hx + 0.415, hy + 0.555, 0.012, 0.011, 8), hz + s * 0.050, 0.008, pal['eye'], edge=pal['eye'])
        head.card('side', oval_2d(hx + 0.522, hy + 0.478, 0.009, 0.007, 6), hz + s * 0.032, 0.006, pal['eye'], edge=pal['eye'])

    # Two angled leafy cut-paper ears behind the horn bases
    for s in (-1, 1):
        ear_p0 = (hx + 0.345, hy + 0.585, hz + s * 0.050)
        ear_p1 = (hx + 0.320, hy + 0.575, hz + s * 0.118)
        head.beam(ear_p0, ear_p1, 0.022, 0.030, pal['shadow'])

    # Smooth multi-segment curved crescent horns (弯月牛角) sweeping out, forward & gracefully up!
    for s in (-1, 1):
        horn_pts = [
            (hx + 0.365, hy + 0.610, hz + s * 0.040),
            (hx + 0.372, hy + 0.618, hz + s * 0.082),
            (hx + 0.388, hy + 0.640, hz + s * 0.118),
            (hx + 0.410, hy + 0.678, hz + s * 0.138),
            (hx + 0.428, hy + 0.722, hz + s * 0.142),
            (hx + 0.436, hy + 0.764, hz + s * 0.132),
            (hx + 0.434, hy + 0.796, hz + s * 0.116),
        ]
        horn_radii = [0.021, 0.0185, 0.016, 0.0135, 0.0105, 0.0072, 0.0032]
        horn_cols = [
            pal['horn_base'], pal['horn_base'], shade(pal['horn_base'], 0.90),
            shade(pal['horn_base'], 0.76), shade(pal['horn_tip'], 1.25),
            pal['horn_tip'], pal['horn_tip'],
        ]
        head.tube(horn_pts, horn_radii, horn_cols, sides=7, cap=True)

    # Hemp nose/halter loop around muzzle
    head.card('front', oval_2d(hz, hy + 0.475, 0.049, 0.047, 10), hx + 0.475, 0.010, ROPE_HEMP, edge=ROPE_HEMP)

    if abs(head_yaw) > 1e-4:
        head.obj.rotation_euler = (0.0, 0.0, head_yaw)
    head.finish()

    # --- Hanging Curved Tufted Tail ---
    tail_piv = (ox_x - 0.37, ox_y + 0.54, ox_z)
    tail = Piece(f'{prefix}_tail', body.obj, tail_piv, body_piv)
    tail_pts = [
        (ox_x - 0.365, ox_y + 0.540, ox_z),
        (ox_x - 0.405, ox_y + 0.485, ox_z),
        (ox_x - 0.422, ox_y + 0.405, ox_z + 0.008),
        (ox_x - 0.418, ox_y + 0.315, ox_z + 0.014),
        (ox_x - 0.406, ox_y + 0.235, ox_z + 0.012),
    ]
    tail.tube(tail_pts, [0.014, 0.012, 0.010, 0.0085, 0.007], pal['shadow'], sides=6)
    # Dark teardrop hair tuft at tail tip
    tuft_pts = [
        (ox_x - 0.406, ox_y + 0.245),
        (ox_x - 0.388, ox_y + 0.210),
        (ox_x - 0.398, ox_y + 0.165),
        (ox_x - 0.414, ox_y + 0.165),
        (ox_x - 0.424, ox_y + 0.210),
    ]
    tail.card('side', tuft_pts, ox_z + 0.012, 0.018, pal['hoof'], back=pal['hoof'], edge=pal['hoof'])
    tail.finish()

    # --- 4 Tapered Articulated Legs (upper thigh/shoulder, knee/hock bend, slender cannon, dark split hoof at y=0) ---
    leg_specs = [
        ('leg_fl', +0.17, 0.365, -0.088, +stride, True),
        ('leg_fr', +0.17, 0.365, +0.088, -stride, True),
        ('leg_bl', -0.24, 0.395, -0.088, -stride * 0.9, False),
        ('leg_br', -0.24, 0.395, +0.088, +stride * 0.9, False),
    ]
    for lname, lx, ly, lz, ang, is_front in leg_specs:
        lpiv = (ox_x + lx, ox_y + ly, ox_z + lz)
        leg = Piece(f'{prefix}_{lname}', ox_root, lpiv, (ox_x, ox_y, ox_z))
        x0, y0, z0 = lpiv
        if is_front:
            # Muscular shoulder tapering to slightly forward knee, slender cannon, fetlock
            upper_pts = [
                (x0 - 0.048, y0 + 0.060),
                (x0 + 0.052, y0 + 0.055),
                (x0 + 0.044, y0 - 0.055),
                (x0 + 0.032, y0 - 0.145),  # knee front
                (x0 + 0.022, ox_y + 0.068), # fetlock front
                (x0 + 0.024, ox_y + 0.038),
                (x0 - 0.018, ox_y + 0.038),
                (x0 - 0.022, ox_y + 0.072),
                (x0 - 0.020, y0 - 0.150),  # knee back
                (x0 - 0.038, y0 - 0.055),
            ]
            hoof_pts = [
                (x0 - 0.022, ox_y + 0.042),
                (x0 + 0.026, ox_y + 0.042),
                (x0 + 0.034, ox_y + 0.000),
                (x0 - 0.024, ox_y + 0.000),
            ]
            shin_x = x0 + 0.004
        else:
            # Muscular thigh angling back to hock, then vertical slender cannon to hoof
            upper_pts = [
                (x0 - 0.058, y0 + 0.065),
                (x0 + 0.056, y0 + 0.060),
                (x0 + 0.036, y0 - 0.055),
                (x0 + 0.006, y0 - 0.165),  # hock front
                (x0 + 0.008, ox_y + 0.068),
                (x0 + 0.012, ox_y + 0.038),
                (x0 - 0.028, ox_y + 0.038),
                (x0 - 0.034, ox_y + 0.072),
                (x0 - 0.044, y0 - 0.165),  # hock point (rear)
                (x0 - 0.048, y0 - 0.055),
            ]
            hoof_pts = [
                (x0 - 0.030, ox_y + 0.042),
                (x0 + 0.014, ox_y + 0.042),
                (x0 + 0.022, ox_y + 0.000),
                (x0 - 0.032, ox_y + 0.000),
            ]
            shin_x = x0 - 0.014

        leg_col = pal['coat'] if lz > 0 else pal['shadow']
        leg_edge = shade(leg_col, 1.18)
        leg.card('side', upper_pts, z0, 0.028, leg_col, back=shade(leg_col, 0.92), edge=leg_edge)
        # Cross-slotted shin card for 3D volume from front/back
        leg.rect('front', z0 - 0.020, z0 + 0.020, ox_y + 0.038, y0 + 0.02, shin_x, 0.014, shade(leg_col, 0.94), edge=leg_edge)
        # Dark split hoof touching y = 0 cleanly
        leg.card('side', hoof_pts, z0, 0.032, pal['hoof'], back=pal['hoof'], edge=pal['hoof'])

        if abs(ang) > 1e-4:
            # Blender Y rotation = Three.js -Z rotation? Wait: Three.js +Z = Blender -Y!
            # Wait: Blender (x, y, z) = (tx, -tz, ty). Rotating around Three.js +Z is rotating around Blender -Y.
            leg.obj.rotation_euler = (0.0, -ang, 0.0)
        leg.finish()

    return {
        'root': ox_root,
        'yoke_l': (ox_x + 0.16, ox_y + 0.62, ox_z - 0.12),
        'yoke_r': (ox_x + 0.16, ox_y + 0.62, ox_z + 0.12),
        'yoke_top': (ox_x + 0.15, ox_y + 0.70, ox_z),
        'collar_l': (ox_x + 0.16, ox_y + 0.52, ox_z - 0.125),
        'collar_r': (ox_x + 0.16, ox_y + 0.52, ox_z + 0.125),
    }


# ---------------------------------------------------------------------------
# 2. High 16-Spoke Openwork Wooden Wheel Builder
# ---------------------------------------------------------------------------
def build_wheel(parent_root, name, cx, cy, cz, radius=0.44, spokes=16):
    """Build a crisp 16-spoke openwork Song cart wheel pivoted at axle center (cx, cy, cz)."""
    w = Piece(name, parent_root, (cx, cy, cz))
    r_out = radius
    r_tire = radius - 0.012
    r_in = radius - 0.056
    rim_thick = 0.034
    segs = 24

    # Outer dark iron tire band + wooden felloe ring (24 clean segments, zero z-fighting)
    for i in range(segs):
        a0 = i * math.tau / segs
        a1 = (i + 1) * math.tau / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        # Wooden felloe segment
        pts_wood = [
            (cx + r_in * c0, cy + r_in * s0),
            (cx + r_tire * c0, cy + r_tire * s0),
            (cx + r_tire * c1, cy + r_tire * s1),
            (cx + r_in * c1, cy + r_in * s1),
        ]
        w.card('side', pts_wood, cz, rim_thick, WOOD_MID, back=shade(WOOD_MID, 0.94), edge=CORE)
        # Outer dark iron tire tread
        pts_iron = [
            (cx + r_tire * c0, cy + r_tire * s0),
            (cx + r_out * c0, cy + r_out * s0),
            (cx + r_out * c1, cy + r_out * s1),
            (cx + r_tire * c1, cy + r_tire * s1),
        ]
        w.card('side', pts_iron, cz, rim_thick + 0.004, IRON_DARK, back=IRON_DARK, edge=IRON_DARK)

    # 16 crisp radial spokes
    for i in range(spokes):
        a = i * math.tau / spokes
        p0 = (cx + 0.068 * math.cos(a), cy + 0.068 * math.sin(a), cz)
        p1 = (cx + (r_in + 0.008) * math.cos(a), cy + (r_in + 0.008) * math.sin(a), cz)
        w.beam(p0, p1, 0.016, 0.017, WOOD_WARM, cap=False)

    # Sculpted wooden wheel hub (车毂) + outward projecting axle cap
    hub_dir = 1.0 if cz >= 0 else -1.0
    w.card('side', oval_2d(cx, cy, 0.078, 0.078, 12), cz, 0.076, WOOD_DARK, back=WOOD_DARK, edge=CORE)
    w.card('side', oval_2d(cx, cy, 0.050, 0.050, 10), cz + hub_dir * 0.056, 0.044, WOOD_MID, back=WOOD_MID, edge=CORE)
    w.card('side', oval_2d(cx, cy, 0.024, 0.024, 8), cz + hub_dir * 0.088, 0.022, IRON_DARK, back=IRON_DARK, edge=IRON_DARK)

    return w.finish()


# ---------------------------------------------------------------------------
# 3. Shared Double-Peak Felt/Straw Tassel Canopy + Wagon Bed Builder (04-05 / 04-06)
# ---------------------------------------------------------------------------
def add_wagon_bed(p, x0=-0.56, x1=0.52, z_half=0.31, bed_y=0.46, axle_x=-0.02, axle_y=0.44, rear_cargo=True):
    """Build slatted wooden wagon bed, undercarriage, axle, side rails, and rear cargo."""
    # Main heavy axle beam spanning between wheels
    p.box(axle_x - 0.036, axle_x + 0.036, axle_y - 0.034, axle_y + 0.034, -0.42, 0.42, WOOD_DARK)
    # Longitudinal chassis runners
    for s in (-1, 1):
        zc = s * (z_half - 0.04)
        p.box(x0 - 0.22 if rear_cargo else x0, x1 + 0.06, bed_y - 0.05, bed_y + 0.01, zc - 0.026, zc + 0.026, WOOD_DARK)
    # Slatted wooden floor planks
    n_planks = 9
    for i in range(n_planks):
        t0 = i / n_planks
        t1 = (i + 0.84) / n_planks
        px0 = x0 + (x1 - x0) * t0
        px1 = x0 + (x1 - x0) * t1
        p.box(px0, px1, bed_y, bed_y + 0.024, -z_half, z_half, WOOD_WARM if i % 2 == 0 else WOOD_MID)

    # Side wooden box rails + vertical balusters (visible under canopy eaves)
    rail_top = bed_y + 0.34
    for s in (-1, 1):
        z_out = s * z_half
        z_in = s * (z_half - 0.022)
        z0, z1 = min(z_out, z_in), max(z_out, z_in)
        p.box(x0, x1, rail_top - 0.028, rail_top, z0, z1, WOOD_DARK)
        p.box(x0, x1, bed_y + 0.02, bed_y + 0.14, z0, z1, WOOD_MID)
        # Vertical balusters
        for k in range(6):
            bx = x0 + 0.06 + k * (x1 - x0 - 0.12) / 5
            p.box(bx - 0.014, bx + 0.014, bed_y + 0.14, rail_top - 0.02, z0, z1, WOOD_WARM)

    # Front & rear timber end-boards
    p.box(x1 - 0.024, x1, bed_y + 0.02, bed_y + 0.22, -z_half, z_half, WOOD_MID)
    p.box(x0, x0 + 0.024, bed_y + 0.02, bed_y + 0.28, -z_half, z_half, WOOD_MID)

    # Rear protruding cargo platform with chest & cloth-wrapped bundles (as in 04-06)
    if rear_cargo:
        rx0, rx1 = x0 - 0.24, x0 + 0.02
        p.box(rx0, rx1, bed_y - 0.01, bed_y + 0.018, -z_half + 0.02, z_half - 0.02, WOOD_MID)
        # Wooden cargo chest
        p.box(rx0 + 0.03, rx1 - 0.03, bed_y + 0.018, bed_y + 0.22, -0.22, 0.04, CARGO_CHEST)
        p.box(rx0 + 0.02, rx1 - 0.02, bed_y + 0.19, bed_y + 0.23, -0.23, 0.05, WOOD_DARK)
        # Cloth-wrapped round grain sack / bundle beside chest
        p.box(rx0 + 0.04, rx1 - 0.02, bed_y + 0.018, bed_y + 0.17, 0.06, 0.24, CARGO_SACK)
        p.box(rx0 + 0.06, rx1 - 0.04, bed_y + 0.165, bed_y + 0.235, 0.08, 0.22, CARGO_CLOTH)
        # Hemp lashing ropes over cargo
        p.beam((rx0 + 0.02, bed_y + 0.12, -0.23), (rx1 - 0.02, bed_y + 0.12, -0.23), 0.010, 0.010, ROPE_HEMP)
        p.beam((rx0 + 0.02, bed_y + 0.235, -0.09), (rx1 - 0.02, bed_y + 0.235, -0.09), 0.010, 0.010, ROPE_HEMP)


def add_tassel_canopy(p, x_min=-0.56, x_max=0.52, y_base=0.78, palette=None):
    """Build the iconic Song double-peak felt/straw tassel domed canopy (双峰毛毡流苏穹顶).

    Features:
      - Smooth warm-earth layered overlapping vertical fringe strips (NO checkerboard!)
      - Upper raised rounded dome crown with subtle double-peak ridge & dark ridge pole
      - Flared concave lower eaves skirt wrapping all 4 sides
      - Crisp notched sawtooth bottom fringe tassels (锯齿垂须) on both upper & lower tiers
    """
    cols = palette or [TASSEL_A, TASSEL_B, TASSEL_C, TASSEL_B, TASSEL_D, TASSEL_C]
    xc = (x_min + x_max) * 0.5
    half_x = (x_max - x_min) * 0.5

    # Vertical cross-section profile of the double-tier dome from crown ridge (t=0) down to eaves hem (t=1):
    # Returns (half_width_z, y_height)
    # Upper crown: rounded barrel dome from z=0, y=1.37 -> z=0.33, y=1.10
    # Step/waist: cinches slightly then flares outward to eaves skirt z=0.45, y=0.80 -> hem y=0.75
    def crown_profile(u):
        # u in [0..1] from ridge to waist
        ang = u * (math.pi * 0.52)
        z = 0.34 * math.sin(ang)
        y = 1.07 + 0.30 * math.cos(ang)
        return z, y

    def skirt_profile(u):
        # u in [0..1] from waist (y=1.08, z=0.335) flared gracefully down to hem (y=0.78, z=0.455)
        z = 0.335 + 0.120 * (u ** 0.78)
        y = 1.085 - 0.305 * u
        return z, y

    # Longitudinal ridge modulation: subtle double-peak contour (two gentle humps near x = ±0.26, slight saddle at center)
    def ridge_lift(x):
        nx = (x - xc) / half_x  # -1..+1
        # Soft end-roll at extremes + subtle double-peak wave
        end_drop = -0.055 * (nx ** 6)
        twin_peak = 0.022 * math.cos(nx * math.pi * 1.45) * (-1.0)
        return end_drop + twin_peak

    # Interior dark ceiling liner so looking up under the eaves looks deep and finished
    p.box(x_min + 0.03, x_max - 0.03, y_base + 0.02, y_base + 0.05, -0.34, 0.34, TASSEL_RIDGE)

    # --- 1. Upper Crown Dome: 20 fine longitudinal strips for silky layered felt/straw texture ---
    n_strips = 20
    n_arc = 7
    for i in range(n_strips):
        x0 = x_min + (x_max - x_min) * (i / n_strips)
        x1 = x_min + (x_max - x_min) * ((i + 1) / n_strips)
        xm = (x0 + x1) * 0.5
        col = cols[i % len(cols)]
        # Subtle alternating radial relief (0.003) gives tactile vertical thatch texture without harsh stripes
        dr = 0.003 if (i % 2 == 0) else 0.0
        for s in (-1, 1):
            for j in range(n_arc):
                u0 = j / n_arc
                u1 = (j + 1) / n_arc
                z0, y0 = crown_profile(u0)
                z1, y1 = crown_profile(u1)
                l0, l1 = ridge_lift(x0), ridge_lift(x1)
                # Slightly darken toward waist for natural occlusion
                c_seg = shade(col, 1.05 - 0.14 * u0)
                q = [
                    (x0, y0 + l0 + dr, s * (z0 + dr)),
                    (x1, y0 + l1 + dr, s * (z0 + dr)),
                    (x1, y1 + l1 + dr, s * (z1 + dr)),
                    (x0, y1 + l0 + dr, s * (z1 + dr)),
                ]
                out = (0.0, 0.4 + 0.6 * (1.0 - u0), s * (0.2 + 0.8 * u0))
                p.face(q, c_seg, out)
            # Crisp notched upper-tier tassel fringe hanging slightly over the waist
            zw, yw = crown_profile(1.0)
            lw0, lw1 = ridge_lift(x0), ridge_lift(x1)
            tooth_y = yw + (lw0 + lw1) * 0.5 - 0.048
            tri = [
                (x0, yw + lw0, s * (zw + 0.012)),
                (x1, yw + lw1, s * (zw + 0.012)),
                (xm, tooth_y, s * (zw + 0.022)),
            ]
            p.face(tri, shade(col, 0.86), (0.0, -0.1, s))

    # Front & rear dome end-caps (smoothly curved gables closing the upper crown)
    for end_s in (-1, 1):
        ex = xc + end_s * half_x
        el = ridge_lift(ex)
        # Build arched fan of vertical strips on the front/rear dome face
        end_cols = 8
        for k in range(end_cols):
            # Parameterize z from -0.34 to +0.34
            f0 = -1.0 + 2.0 * (k / end_cols)
            f1 = -1.0 + 2.0 * ((k + 1) / end_cols)
            z0 = 0.34 * f0
            z1 = 0.34 * f1
            y0 = 1.07 + 0.30 * math.sqrt(max(0.0, 1.0 - f0 * f0)) + el
            y1 = 1.07 + 0.30 * math.sqrt(max(0.0, 1.0 - f1 * f1)) + el
            col = cols[(k + 2) % len(cols)]
            p.face([
                (ex, 1.07 + el, z0),
                (ex, 1.07 + el, z1),
                (ex, y1, z1),
                (ex, y0, z0),
            ], shade(col, 0.92), (end_s, 0.0, 0.0))

    # --- 2. Dark Woven Binding Band around the waist ---
    zw, yw = crown_profile(1.0)
    p.box(x_min - 0.012, x_max + 0.012, yw - 0.025, yw + 0.015, -zw - 0.012, zw + 0.012, TASSEL_BAND)

    # --- 3. Flared Lower Eaves Skirt (檐裙) with fine layered vertical fringe strips & sawtooth tassels ---
    n_skirt = 24
    for i in range(n_skirt):
        x0 = (x_min - 0.06) + (x_max - x_min + 0.12) * (i / n_skirt)
        x1 = (x_min - 0.06) + (x_max - x_min + 0.12) * ((i + 1) / n_skirt)
        xm = (x0 + x1) * 0.5
        col = cols[(i + 1) % len(cols)]
        dr = 0.0035 if (i % 2 == 0) else 0.0
        for s in (-1, 1):
            for j in range(4):
                u0, u1 = j / 4.0, (j + 1) / 4.0
                z0, y0 = skirt_profile(u0)
                z1, y1 = skirt_profile(u1)
                c_seg = shade(col, 1.02 - 0.12 * u0)
                p.face([
                    (x0, y0, s * (z0 + dr)),
                    (x1, y0, s * (z0 + dr)),
                    (x1, y1, s * (z1 + dr)),
                    (x0, y1, s * (z1 + dr)),
                ], c_seg, (0.0, 0.25, s))
            # Crisp notched bottom fringe tassel tooth (锯齿垂须)
            zh, yh = skirt_profile(1.0)
            p.face([
                (x0, yh, s * (zh + dr)),
                (x1, yh, s * (zh + dr)),
                (xm, yh - 0.056, s * (zh + dr + 0.008)),
            ], shade(col, 0.84), (0.0, 0.0, s))
            # Inner underside of skirt so it's clean from low angles
            p.face([
                (x0, yh, s * (zh - 0.010)),
                (x1, yh, s * (zh - 0.010)),
                (x1, 1.08, s * 0.32),
                (x0, 1.08, s * 0.32),
            ], shade(TASSEL_D, 0.72), (0.0, -0.4, -s))

    # Front & rear flared eaves skirts with notched fringe tassels
    for end_s in (-1, 1):
        ex_top = (x_max if end_s > 0 else x_min)
        ex_bot = ex_top + end_s * 0.085
        n_end = 10
        for k in range(n_end):
            z0 = -0.44 + 0.88 * (k / n_end)
            z1 = -0.44 + 0.88 * ((k + 1) / n_end)
            zm = (z0 + z1) * 0.5
            zt0 = -0.34 + 0.68 * (k / n_end)
            zt1 = -0.34 + 0.68 * ((k + 1) / n_end)
            col = cols[(k + 3) % len(cols)]
            dr = 0.004 if (k % 2 == 0) else 0.0
            p.face([
                (ex_top + end_s * dr, 1.08, zt0),
                (ex_top + end_s * dr, 1.08, zt1),
                (ex_bot + end_s * dr, 0.78, z1),
                (ex_bot + end_s * dr, 0.78, z0),
            ], shade(col, 0.92), (end_s, 0.2, 0.0))
            p.face([
                (ex_bot + end_s * dr, 0.78, z0),
                (ex_bot + end_s * dr, 0.78, z1),
                (ex_bot + end_s * (dr + 0.006), 0.725, zm),
            ], shade(col, 0.82), (end_s, 0.0, 0.0))

    # Dark lacquered ridge pole along top crown
    p.beam((x_min - 0.03, 1.375, 0.0), (x_max + 0.03, 1.375, 0.0), 0.034, 0.030, TASSEL_RIDGE)


# ---------------------------------------------------------------------------
# 4. Vehicle 1: `tassel_ox_cart` (04-06 双牛拉流苏穹顶高轮大篷车)
# ---------------------------------------------------------------------------
def build_tassel_ox_cart():
    name = 'tassel_ox_cart'
    root = make_empty(name)

    # Wheels pivoted at axle center y = 0.44 (R = 0.44 -> rests cleanly on y = 0)
    build_wheel(root, f'{name}_wheel_l', -0.02, 0.44, -0.37, radius=0.44, spokes=16)
    build_wheel(root, f'{name}_wheel_r', -0.02, 0.44, +0.37, radius=0.44, spokes=16)

    # Wagon body + double-peak tassel canopy + twin shafts + yoke + rope traces
    body = Piece(f'{name}_body', root, (0.0, 0.0, 0.0))
    add_wagon_bed(body, x0=-0.56, x1=0.52, z_half=0.31, bed_y=0.46, axle_x=-0.02, axle_y=0.44, rear_cargo=True)
    add_tassel_canopy(body, x_min=-0.56, x_max=0.52, y_base=0.78)

    # Twin long wooden shafts (车辕) extending forward alongside shaft ox
    for s in (-1, 1):
        z_sh = s * 0.215
        body.beam((0.46, 0.45, z_sh), (1.36, 0.56, z_sh), 0.034, 0.036, WOOD_MID)
        # Subtle diagonal brace from wagon corner to shaft
        body.beam((0.48, 0.64, s * 0.29), (0.76, 0.49, z_sh), 0.022, 0.022, WOOD_DARK)

    # Curved wooden yoke crossbar (牛轭) over shaft ox's shoulder hump (x = 1.07)
    yoke_pts = [
        (1.07, 0.54, -0.24),
        (1.07, 0.68, -0.15),
        (1.07, 0.725, 0.0),
        (1.07, 0.68, +0.15),
        (1.07, 0.54, +0.24),
    ]
    body.tube(yoke_pts, 0.022, WOOD_DARK, sides=6)

    # Build 2 sculpted slotted cut-paper oxen
    ox1 = build_ox(root, f'{name}_ox1', (0.92, 0.0, 0.0), OX_CHESTNUT, stride=0.14, head_yaw=0.0)
    ox2 = build_ox(root, f'{name}_ox2', (1.86, 0.0, -0.22), OX_DUN, stride=-0.16, head_yaw=0.10)

    # Taut hemp rope traces (拉绳) connecting lead ox harness back to front shaft hooks
    body.beam((1.28, 0.55, -0.215), ox2['collar_l'], 0.011, 0.011, ROPE_HEMP)
    body.beam((1.28, 0.55, +0.215), ox2['collar_r'], 0.011, 0.011, ROPE_HEMP)
    # Lead rein loop from shaft ox collar to yoke
    body.beam((1.07, 0.56, -0.215), ox1['collar_l'], 0.010, 0.010, ROPE_HEMP)
    body.beam((1.07, 0.56, +0.215), ox1['collar_r'], 0.010, 0.010, ROPE_HEMP)

    body.finish()
    return root


# ---------------------------------------------------------------------------
# 5. Vehicle 2: `parked_tassel_cart` (04-05 停放流苏篷车, unhitched + barrel)
# ---------------------------------------------------------------------------
def build_parked_tassel_cart():
    name = 'parked_tassel_cart'
    root = make_empty(name)

    # High 16-spoke wheels pivoted at axle center y = 0.44
    build_wheel(root, f'{name}_wheel_l', -0.02, 0.44, -0.37, radius=0.44, spokes=16)
    build_wheel(root, f'{name}_wheel_r', -0.02, 0.44, +0.37, radius=0.44, spokes=16)

    body = Piece(f'{name}_body', root, (0.0, 0.0, 0.0))
    add_wagon_bed(body, x0=-0.54, x1=0.48, z_half=0.31, bed_y=0.46, axle_x=-0.02, axle_y=0.44, rear_cargo=True)
    # Slightly weathered warm earth tassel palette
    add_tassel_canopy(
        body, x_min=-0.54, x_max=0.48, y_base=0.78,
        palette=[TASSEL_B, TASSEL_C, TASSEL_A, TASSEL_D, TASSEL_B, TASSEL_C],
    )

    # Unhitched shafts tilted gently down to wooden prop struts resting cleanly on y = 0
    for s in (-1, 1):
        z_sh = s * 0.21
        body.beam((0.44, 0.45, z_sh), (1.02, 0.14, z_sh), 0.032, 0.034, WOOD_MID)
        # Vertical wooden support prop from shaft down to y = 0
        body.box(0.84, 0.875, 0.0, 0.24, z_sh - 0.018, z_sh + 0.018, WOOD_DARK)
    # Front crossbar between resting shafts
    body.beam((0.92, 0.19, -0.22), (0.92, 0.19, +0.22), 0.026, 0.026, WOOD_DARK)

    # Wooden stave barrel resting cleanly on y = 0 beside front-left (matching 04-06)
    bx, bz = 0.64, -0.46
    body.cylinder_y(bx, bz, 0.00, 0.17, 0.125, 0.142, WOOD_LIGHT, sides=14, cap_top=False, cap_bot=True)
    body.cylinder_y(bx, bz, 0.17, 0.34, 0.142, 0.125, WOOD_LIGHT, sides=14, cap_top=True, cap_bot=False)
    # Dark iron hoops around barrel
    body.cylinder_y(bx, bz, 0.055, 0.080, 0.134, 0.137, IRON_DARK, sides=14, cap_top=False, cap_bot=False)
    body.cylinder_y(bx, bz, 0.260, 0.285, 0.137, 0.134, IRON_DARK, sides=14, cap_top=False, cap_bot=False)

    body.finish()
    return root


# ---------------------------------------------------------------------------
# 6. Vehicle 3: `bamboo_ox_cart` (04-08 东行菱格竹席拱顶双牛篷车)
# ---------------------------------------------------------------------------
def add_bamboo_canopy(p, x_min=-0.56, x_max=0.48, y_spring=0.78, z_half=0.35, arch_h=0.54):
    """Build smooth arched diamond-woven bamboo-mat canopy (菱格竹席拱顶篷) + slatted rear gate."""
    # Arch curve: theta in [0..pi], z = -z_half * cos(theta), y = y_spring + arch_h * sin(theta)
    def arch_pt(x, theta, dr=0.0):
        nz = -math.cos(theta)
        ny = math.sin(theta)
        return (x, y_spring + (arch_h + dr) * ny, (z_half + dr) * nz)

    n_theta = 16
    n_x = 10
    thick = 0.014

    # 1. Smooth pale bamboo-mat barrel shell (outer & inner surfaces separated by `thick`, zero z-fighting)
    for ix in range(n_x):
        x0 = x_min + (x_max - x_min) * (ix / n_x)
        x1 = x_min + (x_max - x_min) * ((ix + 1) / n_x)
        for it in range(n_theta):
            t0 = math.pi * (it / n_theta)
            t1 = math.pi * ((it + 1) / n_theta)
            tm = (t0 + t1) * 0.5
            out = (0.0, math.sin(tm), -math.cos(tm))
            # Outer pale bamboo surface with subtle top/side shading
            c_out = shade(BAMBOO_MAT, 0.94 + 0.09 * math.sin(tm))
            p.face([
                arch_pt(x0, t0, 0.0),
                arch_pt(x1, t0, 0.0),
                arch_pt(x1, t1, 0.0),
                arch_pt(x0, t1, 0.0),
            ], c_out, out)
            # Inner bamboo mat lining
            p.face([
                arch_pt(x0, t0, -thick),
                arch_pt(x0, t1, -thick),
                arch_pt(x1, t1, -thick),
                arch_pt(x1, t0, -thick),
            ], shade(BAMBOO_INNER, 0.85), (-out[0], -out[1], -out[2]))

    # 2. Crisp dark-bamboo diagonal criss-cross diamond ribs (菱格竹篾) overlaid proud (+0.008)
    # Two opposite helical families: u = (x - x_min)/(x_max - x_min) ± k * (theta/pi)
    span_x = x_max - x_min
    rib_offset = 0.009
    for direction in (-1.0, 1.0):
        # 11 parallel diagonal ribs in each direction
        for c_idx in range(-4, 10):
            # Parameterize along theta in [0..pi], compute x(theta)
            pts = []
            steps = 18
            for s in range(steps + 1):
                u_t = s / steps
                theta = u_t * math.pi
                u_x = c_idx * 0.18 + direction * (u_t * 0.72)
                if -0.01 <= u_x <= 1.01:
                    ux_clamped = max(0.0, min(1.0, u_x))
                    pts.append(arch_pt(x_min + span_x * ux_clamped, theta, rib_offset))
            for k in range(len(pts) - 1):
                p.beam(pts[k], pts[k + 1], 0.012, 0.008, BAMBOO_RIB, cap=False)

    # 3. Dark timber front & rear end arches (前后拱框)
    for ex in (x_min, x_max):
        arch_pts = [arch_pt(ex, math.pi * (i / 14), 0.006) for i in range(15)]
        p.tube(arch_pts, 0.020, BAMBOO_ARCH, sides=6, cap=True)

    # Longitudinal dark bamboo eaves poles along bottom edges
    for s in (-1, 1):
        p.beam((x_min - 0.02, y_spring, s * (z_half + 0.01)), (x_max + 0.02, y_spring, s * (z_half + 0.01)), 0.024, 0.024, BAMBOO_ARCH)
        # Side wooden enclosure panels below eaves (y = 0.48 to 0.78)
        p.box(x_min + 0.01, x_max - 0.01, 0.48, y_spring, s * (z_half - 0.024), s * z_half, WOOD_MID)
        # Timber side frame posts
        for px in (x_min + 0.02, (x_min + x_max) * 0.5, x_max - 0.02):
            p.box(px - 0.016, px + 0.016, 0.46, y_spring + 0.02, s * (z_half - 0.03), s * (z_half + 0.01), WOOD_DARK)

    # 4. Vertical slatted rear wooden gate (竖栅尾门, matching 04-08!)
    gx = x_min + 0.015
    # Horizontal crossbars of rear gate
    p.box(gx - 0.014, gx + 0.014, 0.48, 0.52, -z_half + 0.02, z_half - 0.02, WOOD_DARK)
    p.box(gx - 0.014, gx + 0.014, 0.78, 0.82, -z_half + 0.02, z_half - 0.02, WOOD_DARK)
    p.box(gx - 0.014, gx + 0.014, 1.04, 1.07, -0.26, 0.26, WOOD_DARK)
    # 7 vertical slats rising up to meet the bamboo arch
    for k in range(7):
        sz = -0.27 + k * 0.09
        cos_t = max(-1.0, min(1.0, -sz / z_half))
        sin_t = math.sqrt(max(0.0, 1.0 - cos_t * cos_t))
        top_y = y_spring + arch_h * sin_t - 0.02
        p.box(gx - 0.010, gx + 0.010, 0.48, top_y, sz - 0.014, sz + 0.014, WOOD_WARM)

    # Warm dark shaded interior back-curtain inside front opening (fits cleanly under the bamboo arch)
    p.box(x_min + 0.14, x_min + 0.17, 0.48, 1.02, -0.23, 0.23, SEDAN_INTERIOR)


def build_bamboo_ox_cart():
    name = 'bamboo_ox_cart'
    root = make_empty(name)

    # High 16-spoke wheels pivoted at axle center y = 0.44
    build_wheel(root, f'{name}_wheel_l', -0.04, 0.44, -0.39, radius=0.44, spokes=16)
    build_wheel(root, f'{name}_wheel_r', -0.04, 0.44, +0.39, radius=0.44, spokes=16)

    body = Piece(f'{name}_body', root, (0.0, 0.0, 0.0))
    add_wagon_bed(body, x0=-0.56, x1=0.48, z_half=0.34, bed_y=0.46, axle_x=-0.04, axle_y=0.44, rear_cargo=False)
    add_bamboo_canopy(body, x_min=-0.56, x_max=0.48, y_spring=0.78, z_half=0.35, arch_h=0.54)

    # Twin wooden shafts (车辕) extending forward
    for s in (-1, 1):
        z_sh = s * 0.215
        body.beam((0.44, 0.45, z_sh), (1.32, 0.56, z_sh), 0.034, 0.036, WOOD_MID)
        body.beam((0.46, 0.66, s * 0.32), (0.74, 0.49, z_sh), 0.022, 0.022, WOOD_DARK)

    # Curved wooden yoke over shaft ox's shoulder hump (x = 1.03)
    yoke_pts = [
        (1.03, 0.54, -0.24),
        (1.03, 0.68, -0.15),
        (1.03, 0.725, 0.0),
        (1.03, 0.68, +0.15),
        (1.03, 0.54, +0.24),
    ]
    body.tube(yoke_pts, 0.022, WOOD_DARK, sides=6)

    # 2 sculpted slotted cut-paper oxen (total cart length ~3.00)
    ox1 = build_ox(root, f'{name}_ox1', (0.88, 0.0, 0.0), OX_DUN, stride=0.15, head_yaw=-0.04)
    ox2 = build_ox(root, f'{name}_ox2', (1.80, 0.0, +0.20), OX_CHESTNUT, stride=-0.15, head_yaw=-0.08)

    # Rope traces connecting lead ox back to front shaft hooks
    body.beam((1.24, 0.55, -0.215), ox2['collar_l'], 0.011, 0.011, ROPE_HEMP)
    body.beam((1.24, 0.55, +0.215), ox2['collar_r'], 0.011, 0.011, ROPE_HEMP)
    body.beam((1.03, 0.56, -0.215), ox1['collar_l'], 0.010, 0.010, ROPE_HEMP)
    body.beam((1.03, 0.56, +0.215), ox1['collar_r'], 0.010, 0.010, ROPE_HEMP)

    body.finish()
    return root


# ---------------------------------------------------------------------------
# 7. Vehicle 4: `black_sedan` (04-05 & 04-08 黑顶木格窗方轿)
# ---------------------------------------------------------------------------
def build_black_sedan():
    name = 'black_sedan'
    root = make_empty(name)
    p = Piece(f'{name}_body', root, (0.0, 0.0, 0.0))

    hx, hz = 0.24, 0.24
    y_floor = 0.12
    y_waist = 0.58
    y_eave = 1.04

    # 4 corner feet resting cleanly on y = 0 + 4 tall corner posts
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = sx * hx, sz * hz
            p.box(cx - 0.024, cx + 0.024, 0.0, y_eave, cz - 0.024, cz + 0.024, SEDAN_WOOD)

    # Floor slab & lower perimeter sill rails
    p.box(-hx, hx, y_floor - 0.02, y_floor + 0.02, -hz, hz, SEDAN_PANEL)
    # Waist horizontal rails & top eave frame rails
    for yr in (y_waist, y_eave - 0.018):
        p.box(-hx - 0.01, hx + 0.01, yr - 0.018, yr + 0.018, -hz - 0.01, -hz + 0.02, SEDAN_WOOD)
        p.box(-hx - 0.01, hx + 0.01, yr - 0.018, yr + 0.018, hz - 0.02, hz + 0.01, SEDAN_WOOD)
        p.box(-hx - 0.01, -hx + 0.02, yr - 0.018, yr + 0.018, -hz, hz, SEDAN_WOOD)
        p.box(hx - 0.02, hx + 0.01, yr - 0.018, yr + 0.018, -hz, hz, SEDAN_WOOD)

    # Lower solid recessed wood wainscot panels (sides, back, front lower door)
    for sz in (-1, 1):
        z0, z1 = (sz * hz - 0.014, sz * hz + 0.004) if sz > 0 else (sz * hz - 0.004, sz * hz + 0.014)
        p.box(-hx + 0.02, hx - 0.02, y_floor + 0.02, y_waist - 0.015, z0, z1, SEDAN_PANEL)
        # Decorative middle horizontal molding strip on wainscot
        p.box(-hx + 0.02, hx - 0.02, 0.34, 0.365, z0 - 0.004, z1 + 0.004, SEDAN_WOOD)
    # Back lower panel
    p.box(-hx - 0.004, -hx + 0.014, y_floor + 0.02, y_waist - 0.015, -hz + 0.02, hz - 0.02, SEDAN_PANEL)
    # Front lower sill/apron panel (leaving partial doorway character)
    p.box(hx - 0.014, hx + 0.004, y_floor + 0.02, y_floor + 0.24, -hz + 0.02, hz - 0.02, SEDAN_PANEL)

    # True Openwork Wooden Lattice Windows (木格窗) on all 4 sides!
    # Left & Right side windows (3 vertical mullions × 3 horizontal muntins)
    for sz in (-1, 1):
        zc = sz * (hz - 0.005)
        for mx in (-0.11, 0.0, 0.11):
            p.box(mx - 0.007, mx + 0.007, y_waist + 0.01, y_eave - 0.02, zc - 0.008, zc + 0.008, SEDAN_WOOD)
        for my in (0.69, 0.80, 0.91):
            p.box(-hx + 0.02, hx - 0.02, my - 0.007, my + 0.007, zc - 0.008, zc + 0.008, SEDAN_WOOD)
    # Back window (3 vertical mullions × 3 horizontal muntins)
    xc_b = -(hx - 0.005)
    for mz in (-0.11, 0.0, 0.11):
        p.box(xc_b - 0.008, xc_b + 0.008, y_waist + 0.01, y_eave - 0.02, mz - 0.007, mz + 0.007, SEDAN_WOOD)
    for my in (0.69, 0.80, 0.91):
        p.box(xc_b - 0.008, xc_b + 0.008, my - 0.007, my + 0.007, -hz + 0.02, hz - 0.02, SEDAN_WOOD)
    # Front upper lattice transom + side door stiles
    xc_f = hx - 0.005
    for mz in (-0.13, 0.13):
        p.box(xc_f - 0.008, xc_f + 0.008, y_floor + 0.24, y_eave - 0.02, mz - 0.009, mz + 0.009, SEDAN_WOOD)
    for my in (0.86, 0.95):
        p.box(xc_f - 0.008, xc_f + 0.008, my - 0.007, my + 0.007, -hz + 0.02, hz - 0.02, SEDAN_WOOD)
    p.box(xc_f - 0.008, xc_f + 0.008, 0.86, y_eave - 0.02, -0.007, 0.007, SEDAN_WOOD)

    # Warm shaded interior seat, backrest, and gathered side curtain (visible through lattice!)
    p.box(-hx + 0.03, 0.04, y_floor + 0.02, 0.34, -hz + 0.03, hz - 0.03, SEDAN_INTERIOR)
    p.box(-hx + 0.03, -hx + 0.07, 0.34, 0.72, -hz + 0.04, hz - 0.04, shade(SEDAN_WOOD, 0.82))
    # Gathered fabric curtain draped along upper-front & sides inside
    curt_pts = [
        (0.18, 0.86),
        (0.21, 0.86),
        (0.21, 0.54),
        (0.16, 0.42),
        (0.13, 0.56),
    ]
    p.card('side', curt_pts, -0.17, 0.036, SEDAN_CURTAIN, back=shade(SEDAN_CURTAIN, 0.90), edge=CORE)
    p.card('side', curt_pts, +0.17, 0.036, SEDAN_CURTAIN, back=shade(SEDAN_CURTAIN, 0.90), edge=CORE)

    # Curved Dark-Lacquer Hip Roof (黑漆微翘盝顶) with upturned corners
    # 3 tiers of gracefully curving hipped roof slopes
    tiers = [
        # (half_x, half_z, y_edge, y_corner_lift)
        (0.335, 0.335, y_eave - 0.015, +0.032),
        (0.270, 0.270, y_eave + 0.080, +0.012),
        (0.175, 0.175, y_eave + 0.165, +0.004),
        (0.085, 0.085, y_eave + 0.210, +0.000),
    ]
    def roof_ring(rx, rz, y, lift_c):
        # 8-point ring: 4 corners (with upturned lift) + 4 edge midpoints
        return [
            (-rx, y + lift_c, -rz),
            (0.0, y, -rz),
            (+rx, y + lift_c, -rz),
            (+rx, y, 0.0),
            (+rx, y + lift_c, +rz),
            (0.0, y, +rz),
            (-rx, y + lift_c, +rz),
            (-rx, y, 0.0),
        ]

    rings = [roof_ring(*t) for t in tiers]
    for r_idx in range(len(rings) - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        col = shade(LACQUER_BLACK, 1.0 + 0.06 * r_idx)
        for i in range(8):
            j = (i + 1) % 8
            q = [r0[i], r0[j], r1[j], r1[i]]
            mid_x = (r0[i][0] + r0[j][0]) * 0.5
            mid_z = (r0[i][2] + r0[j][2]) * 0.5
            p.face(q, col, (mid_x, 0.45, mid_z))
    # Flat dark-lacquer top cap + small finial ridge
    p.face(rings[-1], shade(LACQUER_BLACK, 1.12), (0, 1, 0))
    p.box(-0.07, 0.07, y_eave + 0.205, y_eave + 0.240, -0.022, 0.022, LACQUER_EDGE)
    # Dark underside soffit of eaves
    p.face(rings[0][::-1], shade(LACQUER_BLACK, 0.72), (0, -1, 0))

    # Long slender bamboo carrying poles (轿杠) with subtle flex + end crossbars
    for sz in (-1, 1):
        zp = sz * (hz + 0.036)
        pole_pts = [
            (-1.05, 0.41, zp),
            (-0.55, 0.44, zp),
            (0.00,  0.45, zp),
            (+0.55, 0.44, zp),
            (+1.05, 0.41, zp),
        ]
        p.tube(pole_pts, 0.017, WOOD_LIGHT, sides=6)
        # Mounting brackets strapping pole to cabin
        for bx in (-0.18, +0.18):
            p.box(bx - 0.018, bx + 0.018, 0.41, 0.49, sz * hz - 0.01, sz * (hz + 0.055), WOOD_DARK)
    # Front & rear carrying crossbars (扛横木)
    for bx in (-0.94, +0.94):
        p.beam((bx, 0.415, -hz - 0.045), (bx, 0.415, hz + 0.045), 0.022, 0.022, WOOD_DARK)

    p.finish()
    return root


# ---------------------------------------------------------------------------
# Cycles CPU 2x2 Studio Close-Up Contact Sheet Renderer
# ---------------------------------------------------------------------------
def render_contact_sheet(roots, out_png):
    """Arrange all 4 vehicles in a crisp 2x2 stepped studio showcase and render via Cycles CPU."""
    # Place 4 vehicles on two stepped warm-paper shelves so all 4 are 100% unobstructed at a clear 3/4 angle:
    # Bottom row (z=0): tassel_ox_cart (left), bamboo_ox_cart (right)
    # Top row (z=1.85, y=2.8): parked_tassel_cart (left), black_sedan (right)
    by_name = {r.name: r for r in roots}
    placements = [
        ('tassel_ox_cart',     (-2.55, 0.0, 0.00, -24.0)),
        ('bamboo_ox_cart',     (+1.45, 0.0, 0.00, -24.0)),
        ('parked_tassel_cart', (-1.85, 2.8, 1.85, -28.0)),
        ('black_sedan',        (+1.85, 2.8, 1.85, -34.0)),
    ]
    for rname, (px, py, pz, rz) in placements:
        root = by_name[rname]
        root.location = (px, py, pz)
        root.rotation_euler = (0.0, 0.0, math.radians(rz))

    backdrop_mat = bpy.data.materials.new('backdrop')
    backdrop_mat.use_nodes = True
    bsdf = backdrop_mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = linear('f4ead6')
    bsdf.inputs['Roughness'].default_value = 0.94

    # Two warm paper display shelves
    for sy, sz in ((0.0, -0.003), (2.8, 1.847)):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.25, sy, sz))
        shelf = bpy.context.active_object
        shelf.scale = (9.0, 2.5, 1.0)
        shelf.data.materials.append(backdrop_mat)

    world = bpy.data.worlds.new('StudioWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = linear('efe3cc')
    bg.inputs['Strength'].default_value = 0.90

    sun_data = bpy.data.lights.new('KeySun', type='SUN')
    sun_data.energy = 2.6
    sun_data.angle = math.radians(10)
    sun_obj = bpy.data.objects.new('KeySun', sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(46), math.radians(-16), math.radians(-30))

    cam_data = bpy.data.cameras.new('StudioCam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 8.4
    cam_obj = bpy.data.objects.new('StudioCam', cam_data)
    bpy.context.collection.objects.link(cam_obj)
    target = Vector((0.30, 1.20, 1.48))
    cam_obj.location = target + Vector((0.0, -9.5, 3.20))
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1200
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(out_png)
    scene.view_settings.view_transform = 'Standard'
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f'Rendered vehicles studio sheet to {out_png}')


def build_all():
    return [
        build_tassel_ox_cart(),
        build_parked_tassel_cart(),
        build_bamboo_ox_cart(),
        build_black_sedan(),
    ]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_paper_material()
    build_all()

    required = [
        'tassel_ox_cart',
        'tassel_ox_cart_wheel_l', 'tassel_ox_cart_wheel_r',
        'tassel_ox_cart_ox1_body', 'tassel_ox_cart_ox1_head', 'tassel_ox_cart_ox1_tail',
        'tassel_ox_cart_ox2_body', 'tassel_ox_cart_ox2_head', 'tassel_ox_cart_ox2_tail',
        'parked_tassel_cart',
        'parked_tassel_cart_wheel_l', 'parked_tassel_cart_wheel_r',
        'bamboo_ox_cart',
        'bamboo_ox_cart_wheel_l', 'bamboo_ox_cart_wheel_r',
        'bamboo_ox_cart_ox1_body', 'bamboo_ox_cart_ox1_head', 'bamboo_ox_cart_ox1_tail',
        'bamboo_ox_cart_ox2_body', 'bamboo_ox_cart_ox2_head', 'bamboo_ox_cart_ox2_tail',
        'black_sedan',
    ]
    export_glb(OUT)
    verify_glb(OUT, required)

    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if '--render' in args:
        out_png = args[args.index('--render') + 1]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        setup_paper_material()
        roots = build_all()
        render_contact_sheet(roots, out_png)


if __name__ == '__main__':
    main()
