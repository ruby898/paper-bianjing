"""Chapter 05 Track C: Inner-Gate Bactrian Camels, Tax Office, Bow Shop, Freight Cart & South Booth.

Builds `public/scenes/05-city-gate/inner_camels.glb` with 6 sculpted slotted cut-paper assets
(all resting cleanly on y = 0, facing local +X for vehicles/camels and +Z for architecture):
  1. `bactrian_camel`       (05-05 东行满载双峰骆驼)
  2. `bactrian_camel_plume` (05-05 前锋高羽翎双峰骆驼)
  3. `inner_tax_office`     (05-06 北侧三开间税务官署敞廊 + 书案账册 + 挂帘小间 + 绳捆货垛)
  4. `bow_tester_shop`      (05-06 张弓试箭工匠 + 立弓架 + 六只铁箍木桶)
  5. `freight_flat_cart`    (05-05/05-06 北宋双轮敞篷大平板货车 + 高垛绳捆货包)
  6. `south_gate_booth`     (05-05 城门内南侧单檐青瓦小亭 + 斜撑深色布篷 + 屋舍一角 + 双油纸伞)

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/gate_inner_camels.py
Optional Cycles CPU studio close-up:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/gate_inner_camels.py -- --render /tmp/ch05_inner_camels_check.png
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import export_glb, get_paper_mat, linear, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/05-city-gate/inner_camels.glb'

# ---------------------------------------------------------------------------
# Song Mineral-Ink Cut-Paper Palette
# ---------------------------------------------------------------------------
CORE = 'f4e8d1'          # warm cream paper edge (architecture/wood/bales ONLY — NEVER camel spine!)
WOOD_DARK = '4a3320'     # seasoned Song columns, axles, beams, bow wood
WOOD_MID = '6a4b2e'      # wagon frame, wheel felloes, desk, counter
WOOD_WARM = '86633f'     # planks, slats, spokes, staves
WOOD_LIGHT = 'a68156'    # barrel staves, bamboo poles, ledger desk trim
PLASTER = 'e4d7bc'       # warm Song lime plaster walls
PLASTER_SHADE = 'cbbba0' # recessed plaster / shaded wall
STONE_BASE = '9f9684'    # stone plinth / steps
TILE_DARK = '4f5254'     # Song grey roof tiles (shadowed / ridge)
TILE_MID = '676b6d'      # Song grey roof tiles (main slope)
TILE_LIGHT = '7d8182'    # Song grey roof tiles (crest / highlight)
IRON_DARK = '342c26'     # barrel hoops, tires, door studs, lantern
ROPE_HEMP = 'b89d74'     # braided hemp rope bindings & halters
PAPER_WHITE = 'efe4cc'   # open ledger paper / wall notice
INK_BLACK = '28221e'     # eyes, inkstone, hair, calligraphy strokes

# Fabrics & cargo packs
CARGO_HEMP = 'bfa67e'
CARGO_OCHRE = 'b2844c'
CARGO_INDIGO = '5d6e78'
CARGO_RUST = '9a5d42'
CARGO_CREAM = 'd6c4a0'
CURTAIN_CLOTH = '7c6b58'
AWNING_DARK = '4d4034'
AWNING_EDGE = '665646'
UMBRELLA_A = '6d523a'
UMBRELLA_B = '7d6044'
PLUME_DARK = '564c38'
PLUME_TIP = '7c6c4a'

# Artisan & bow-tester costume
SKIN_WARM = 'dfbd96'
TUNIC_CREAM = 'cfc1a4'
TUNIC_INDIGO = '586a75'
SASH_DARK = '4a392c'
BOW_WOOD = '7a4c28'
BOW_STRING = 'd8cbb0'

# Bactrian camel palettes (two organic warm coats, ridge ALWAYS dark warm brown, NEVER cream!)
CAMEL_WARM = {
    'coat': '9c7448',
    'flank': 'a88052',
    'shadow': '7c5935',
    'ridge': '765532',   # shade(coat, ~0.76) — rich dorsal ridge, zero white stripe!
    'belly': 'b89266',
    'shag': '5c3e24',    # shaggy dark chest/throat mane
    'muzzle': 'b28e64',
    'foot': '443326',
    'eye': '241d19',
}

CAMEL_CHESTNUT = {
    'coat': '865e38',
    'flank': '926a42',
    'shadow': '69482a',
    'ridge': '664628',   # rich warm chestnut dorsal ridge, zero white stripe!
    'belly': 'a47d54',
    'shag': '4c311c',
    'muzzle': '9e7952',
    'foot': '3c2d22',
    'eye': '241d19',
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
# Slotted Cut-Paper Geometry Engine (Three.js +X right/fwd, +Y up, +Z front)
# ---------------------------------------------------------------------------
AXIS = {'side': (0, 0, 1), 'front': (1, 0, 0), 'top': (0, 1, 0)}


def to_bl(p):
    """Three.js (x, y_up, z_front) -> Blender (x, -z_front, y_up)."""
    return Vector((p[0], -p[2], p[1]))


def lift(plane, u, v, w):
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
    """Slotted cut-paper mesh builder in Three.js world units (+X, +Y up, +Z)."""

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
        side_cols = [c_bot, color, c_top, shade(color, 0.93)]
        for i in range(4):
            j = (i + 1) % 4
            quad = [tuple(r0[i]), tuple(r1[i]), tuple(r1[j]), tuple(r0[j])]
            mid = (r0[i] + r0[j] + r1[i] + r1[j]) * 0.25 - (a + b) * 0.5
            self.face(quad, side_cols[i], tuple(mid))
        if cap:
            self.face([tuple(v) for v in r0], shade(color, 0.88), tuple(-t))
            self.face([tuple(v) for v in r1], shade(color, 0.88), tuple(t))

    def tube(self, pts, radii, colors, sides=6, cap=True):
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
                u = prev_u - t * prev_u.dot(t)
                u = u.normalized() if u.length > 1e-5 else t.cross(Vector((0, 1, 0))).normalized()
            v = t.cross(u).normalized()
            prev_u = u
            r = radii[idx]
            ring = [pv + (u * math.cos(s * math.tau / sides) + v * math.sin(s * math.tau / sides)) * r for s in range(sides)]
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
                k = 1.05 if out.y > 0 else 0.90
                self.face(quad, shade(col, k), tuple(out))
        if cap:
            c0, t0, r0 = rings[0]
            c1, t1, r1 = rings[-1]
            self.face([tuple(v) for v in r0], shade(colors[0], 0.88), tuple(-t0))
            self.face([tuple(v) for v in r1], shade(colors[-1], 0.88), tuple(t1))

    def cylinder_y(self, cx, cz, y0, y1, r0, r1, color, sides=14, cap_top=True, cap_bot=True):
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


def add_rope_bale(piece, cx, cy, cz, sx, sy, sz, cloth_col, rope_col=ROPE_HEMP):
    """Crisp Song cloth-wrapped cargo bale with criss-cross hemp rope bindings."""
    x0, x1 = cx - sx * 0.5, cx + sx * 0.5
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5
    z0, z1 = cz - sz * 0.5, cz + sz * 0.5
    piece.box(x0, x1, y0, y1, z0, z1, cloth_col, top=shade(cloth_col, 1.07), end=shade(cloth_col, 0.90))
    # Two X-direction rope straps & two Z-direction rope straps (offset 0.006 outside surface)
    rw = 0.016
    pad = 0.006
    for fx in (-0.24, 0.24):
        rx = cx + sx * fx
        piece.box(rx - rw * 0.5, rx + rw * 0.5, y0 - pad, y1 + pad, z0 - pad, z1 + pad, rope_col)
    for fz in (-0.24, 0.24):
        rz = cz + sz * fz
        piece.box(x0 - pad, x1 + pad, y0 - pad, y1 + pad, rz - rw * 0.5, rz + rw * 0.5, rope_col)


def add_gable_roof(piece, x0, x1, z0, z1, y_eave, y_ridge, overhang_x=0.14, overhang_z=0.16):
    """Song grey-tile gable roof with upturned eaves, cylindrical tile ribs & ridge beam."""
    rx0, rx1 = x0 - overhang_x, x1 + overhang_x
    rz0, rz1 = z0 - overhang_z, z1 + overhang_z
    zc = 0.5 * (z0 + z1)
    # Gable end triangular walls (plaster + timber vergeboards)
    for gx, sgn in ((x0, -1), (x1, 1)):
        piece.face([(gx, y_eave - 0.02, z0), (gx, y_eave - 0.02, z1), (gx, y_ridge - 0.04, zc)], PLASTER_SHADE, (sgn, 0, 0))
    # Front (+Z) and rear (-Z) slightly concave Song tile slopes
    half_z = rz1 - zc
    steps = 3
    for side_sign in (1, -1):
        prev_z, prev_y = zc, y_ridge
        for i in range(1, steps + 1):
            t = i / steps
            nz = zc + side_sign * half_z * t
            # Gentle concave Song roof curve (举折)
            ny = y_ridge - (y_ridge - y_eave) * (t ** 0.86)
            col = TILE_LIGHT if i == 1 else (TILE_MID if i == 2 else TILE_DARK)
            # Upper tile face + thin thickness underside
            quad = [(rx0, prev_y, prev_z), (rx1, prev_y, prev_z), (rx1, ny, nz), (rx0, ny, nz)]
            piece.face(quad, col, (0, 0.75, side_sign * 0.65))
            under = [(rx0, prev_y - 0.035, prev_z), (rx0, ny - 0.035, nz), (rx1, ny - 0.035, nz), (rx1, prev_y - 0.035, prev_z)]
            piece.face(under, WOOD_DARK, (0, -0.75, -side_sign * 0.65))
            prev_z, prev_y = nz, ny
        # Eave fascia edge
        ez = zc + side_sign * half_z
        piece.box(rx0, rx1, y_eave - 0.04, y_eave + 0.015, ez - 0.018, ez + 0.018, WOOD_DARK)

    # Raised tile ribs (瓦垄) along roof length
    n_ribs = max(6, int((rx1 - rx0) / 0.16))
    for i in range(n_ribs + 1):
        tx = rx0 + (rx1 - rx0) * i / n_ribs
        for side_sign in (1, -1):
            ez = zc + side_sign * half_z
            piece.beam((tx, y_ridge + 0.008, zc), (tx, y_eave + 0.012, ez), 0.022, 0.018, TILE_DARK)

    # Main ridge beam (正脊) with subtle upturned end finials (吻兽)
    piece.box(rx0 - 0.02, rx1 + 0.02, y_ridge - 0.01, y_ridge + 0.075, zc - 0.042, zc + 0.042, TILE_DARK, top=TILE_LIGHT)
    for fx in (rx0 - 0.01, rx1 + 0.01):
        piece.box(fx - 0.03, fx + 0.03, y_ridge + 0.05, y_ridge + 0.13, zc - 0.035, zc + 0.035, TILE_DARK)


def add_spoked_wheel(parent_root, name, cx, cy, cz, radius, hub_w=0.14, n_spokes=14):
    """Build a crisp Song wooden spoked cart wheel with iron tire band & protruding hub."""
    wheel = Piece(name, parent_root, (cx, cy, cz))
    # Outer iron tire + wooden felloe ring built from segmented quads
    r_out = radius
    r_rim = radius - 0.020
    r_in = radius - 0.068
    segs = 20
    hz = 0.028
    for i in range(segs):
        a0 = i * math.tau / segs
        a1 = (i + 1) * math.tau / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        am = 0.5 * (a0 + a1)
        nx, ny = math.cos(am), math.sin(am)
        # Iron tire tread
        wheel.face([
            (cx + r_out * c0, cy + r_out * s0, cz - hz),
            (cx + r_out * c1, cy + r_out * s1, cz - hz),
            (cx + r_out * c1, cy + r_out * s1, cz + hz),
            (cx + r_out * c0, cy + r_out * s0, cz + hz),
        ], IRON_DARK, (nx, ny, 0))
        # Inner felloe rim
        wheel.face([
            (cx + r_in * c0, cy + r_in * s0, cz + hz),
            (cx + r_in * c1, cy + r_in * s1, cz + hz),
            (cx + r_in * c1, cy + r_in * s1, cz - hz),
            (cx + r_in * c0, cy + r_in * s0, cz - hz),
        ], WOOD_DARK, (-nx, -ny, 0))
        # Side faces of felloe + iron rim band
        for sz in (-1, 1):
            z = cz + sz * hz
            wheel.face([
                (cx + r_in * c0, cy + r_in * s0, z),
                (cx + r_rim * c0, cy + r_rim * s0, z),
                (cx + r_rim * c1, cy + r_rim * s1, z),
                (cx + r_in * c1, cy + r_in * s1, z),
            ], WOOD_MID, (0, 0, sz))
            wheel.face([
                (cx + r_rim * c0, cy + r_rim * s0, z),
                (cx + r_out * c0, cy + r_out * s0, z),
                (cx + r_out * c1, cy + r_out * s1, z),
                (cx + r_rim * c1, cy + r_rim * s1, z),
            ], IRON_DARK, (0, 0, sz))
    # Tapered spokes
    for i in range(n_spokes):
        a = i * math.tau / n_spokes
        p0 = (cx + 0.05 * math.cos(a), cy + 0.05 * math.sin(a), cz)
        p1 = (cx + (r_in + 0.01) * math.cos(a), cy + (r_in + 0.01) * math.sin(a), cz)
        wheel.beam(p0, p1, 0.022, 0.022, WOOD_WARM, cap=False)
    # Cylindrical hub along Z axis
    hub_segs = 10
    hr = 0.064
    for i in range(hub_segs):
        a0 = i * math.tau / hub_segs
        a1 = (i + 1) * math.tau / hub_segs
        am = 0.5 * (a0 + a1)
        wheel.face([
            (cx + hr * math.cos(a0), cy + hr * math.sin(a0), cz - hub_w * 0.5),
            (cx + hr * math.cos(a1), cy + hr * math.sin(a1), cz - hub_w * 0.5),
            (cx + hr * math.cos(a1), cy + hr * math.sin(a1), cz + hub_w * 0.5),
            (cx + hr * math.cos(a0), cy + hr * math.sin(a0), cz + hub_w * 0.5),
        ], WOOD_DARK, (math.cos(am), math.sin(am), 0))
    for sz in (-1, 1):
        cap = [(cx + hr * math.cos(i * math.tau / hub_segs), cy + hr * math.sin(i * math.tau / hub_segs), cz + sz * hub_w * 0.5) for i in range(hub_segs)]
        wheel.face(cap, IRON_DARK, (0, 0, sz))
    wheel.finish()
    return wheel


# ---------------------------------------------------------------------------
# 1. A-Grade Sculpted Slotted Cut-Paper Bactrian Camel (双峰骆驼)
# ---------------------------------------------------------------------------
def build_bactrian_camel(name, pal, with_plume=False, stride=0.09, head_yaw=0.0):
    """Build a sculpted slotted cut-paper Bactrian camel facing +X, resting on y = 0.

    CRITICAL: Central silhouette card edge uses warm camel-ridge brown (pal['ridge']),
    NEVER cream white CORE, so there is zero white spine stripe from above.
    """
    root = make_empty(name)
    ridge_edge = pal['ridge']  # warm camel-ridge brown (~0.80 of coat)
    soft_edge = shade(pal['coat'], 0.88)

    # --- Torso + Distinct Double Humps (双峰) + Saddle + Twin Cargo Packs ---
    body_piv = (0.0, 0.58, 0.0)
    body = Piece(f'{name}_body', root, body_piv)

    # Central vertical silhouette card with clear double humps & graceful lower chest/belly
    torso_pts = [
        (-0.44, 0.62),  # rump rear
        (-0.40, 0.72),  # croup curve
        (-0.30, 0.80),  # rear hump back slope
        (-0.22, 0.92),  # REAR HUMP peak (后峰)
        (-0.14, 0.89),  # rear hump front slope
        (-0.08, 0.77),  # saddle valley rear
        (+0.01, 0.75),  # saddle valley center
        (+0.08, 0.82),  # front hump back slope
        (+0.16, 0.94),  # FRONT HUMP peak (前峰)
        (+0.24, 0.87),  # front hump front slope
        (+0.31, 0.72),  # withers to neck base
        (+0.37, 0.60),  # chest front upper
        (+0.35, 0.48),  # deep chest brisket
        (+0.24, 0.44),  # lower brisket
        (+0.06, 0.44),  # mid belly
        (-0.14, 0.46),  # tucked flank
        (-0.30, 0.49),  # rear thigh curve
        (-0.41, 0.54),  # lower buttock
    ]
    body.card('side', torso_pts, 0.0, 0.064, pal['coat'], back=pal['coat'], edge=ridge_edge)

    # Flank bas-relief side cards (gives sculptural rounded barrel + hump thickness)
    flank_pts = [
        (-0.38, 0.61),
        (-0.32, 0.73),
        (-0.22, 0.86),  # rear hump side contour
        (-0.13, 0.82),
        (-0.04, 0.73),
        (+0.08, 0.78),
        (+0.16, 0.88),  # front hump side contour
        (+0.25, 0.78),
        (+0.31, 0.62),
        (+0.29, 0.49),
        (+0.14, 0.46),
        (-0.08, 0.47),
        (-0.26, 0.51),
        (-0.36, 0.55),
    ]
    for s in (-1, 1):
        body.card('side', flank_pts, s * 0.060, 0.042, pal['flank'], back=pal['shadow'], edge=soft_edge)

    # Outer ribcage cheek cards
    rib_pts = [
        (-0.28, 0.58),
        (-0.20, 0.72),
        (+0.02, 0.71),
        (+0.20, 0.73),
        (+0.24, 0.56),
        (+0.10, 0.49),
        (-0.14, 0.50),
    ]
    for s in (-1, 1):
        body.card('side', rib_pts, s * 0.104, 0.026, pal['flank'], back=pal['shadow'], edge=soft_edge)

    # 5 transverse cross-ribs for true 3D slotted cut-paper volume from front/back/top
    cross_specs = [
        (-0.31, 0.62, 0.115, 0.125, pal['shadow']),
        (-0.20, 0.69, 0.135, 0.185, pal['coat']),   # rear hump rib
        (-0.02, 0.60, 0.140, 0.140, pal['coat']),   # mid barrel rib
        (+0.16, 0.70, 0.138, 0.195, pal['flank']),  # front hump rib
        (+0.28, 0.57, 0.112, 0.125, pal['coat']),   # chest rib
    ]
    for rx, cy, hw, ry, col in cross_specs:
        body.card('front', oval_2d(0.0, cy, hw, ry, 12), rx, 0.020, col, back=shade(col, 0.93), edge=ridge_edge)

    # Shaggy dark chest/brisket mane tuft (浓密胸毛)
    chest_shag = [
        (+0.24, 0.54),
        (+0.38, 0.57),
        (+0.42, 0.48),
        (+0.38, 0.40),
        (+0.30, 0.37),
        (+0.22, 0.41),
    ]
    body.card('side', chest_shag, 0.0, 0.088, pal['shag'], back=pal['shag'], edge=shade(pal['shag'], 0.85))

    # --- Wooden Pack Saddle Frame (驮架) + Twin Cloth-Wrapped Cargo Packs (双侧货包) ---
    # Front and rear wooden saddle arches straddling the valley between humps
    for sx in (-0.12, +0.06):
        body.beam((sx, 0.78, -0.15), (sx, 0.78, +0.15), 0.024, 0.024, WOOD_DARK)
        for sz in (-1, 1):
            body.beam((sx, 0.78, sz * 0.14), (sx, 0.56, sz * 0.19), 0.022, 0.024, WOOD_MID)
    for sz in (-1, 1):
        body.beam((-0.24, 0.68, sz * 0.165), (+0.16, 0.68, sz * 0.165), 0.022, 0.022, WOOD_DARK)
        body.beam((-0.24, 0.58, sz * 0.185), (+0.16, 0.58, sz * 0.185), 0.022, 0.022, WOOD_MID)

    # Twin plump cloth-wrapped cargo packs slung on both flanks with hemp rope bindings
    pack_cols = (CARGO_OCHRE, CARGO_HEMP) if not with_plume else (CARGO_HEMP, CARGO_INDIGO)
    for idx, sz in enumerate((-1, 1)):
        add_rope_bale(body, -0.04, 0.67, sz * 0.235, 0.38, 0.24, 0.15, pack_cols[idx % 2], ROPE_HEMP)
        # Secondary smaller cloth bundle tucked on upper rear saddle
        add_rope_bale(body, -0.16, 0.82, sz * 0.165, 0.22, 0.14, 0.11, CARGO_CREAM if idx == 0 else CARGO_RUST, ROPE_HEMP)
    # Cross-pack rolled rug nestled in saddle valley between the two humps (kept low so humps show!)
    add_rope_bale(body, -0.03, 0.82, 0.0, 0.20, 0.13, 0.34, CARGO_INDIGO if not with_plume else CARGO_OCHRE, ROPE_HEMP)

    # Girth strap under belly
    body.rect('front', -0.155, 0.155, 0.425, 0.455, -0.02, 0.024, ROPE_HEMP, edge=ROPE_HEMP)

    # Optional upright slender reed/plume (斜插细杆/羽饰) matching lead inner-gate camel in 05-05!
    if with_plume:
        plume_pts = [
            (-0.02, 0.84, 0.04),
            (+0.01, 1.04, 0.04),
            (+0.04, 1.24, 0.03),
            (+0.06, 1.38, 0.02),
            (+0.11, 1.46, 0.01),
            (+0.18, 1.44, 0.00),
        ]
        body.tube(plume_pts, [0.011, 0.009, 0.008, 0.006, 0.005, 0.003], WOOD_DARK, sides=6)
        # Feathery cut-paper reed plume fronds arching gracefully forward
        plume_card = [
            (+0.02, 1.24),
            (+0.05, 1.38),
            (+0.11, 1.49),
            (+0.20, 1.48),
            (+0.26, 1.38),
            (+0.21, 1.34),
            (+0.14, 1.40),
            (+0.08, 1.35),
            (+0.06, 1.24),
        ]
        body.card('side', plume_card, 0.025, 0.014, PLUME_DARK, back=PLUME_TIP, edge=PLUME_TIP)
        # Second cross-slotted frond for 3D fullness
        frond2 = [
            (-0.04, 1.34),
            (+0.00, 1.47),
            (+0.06, 1.46),
            (+0.09, 1.34),
            (+0.04, 1.26),
        ]
        body.card('front', frond2, 0.08, 0.012, PLUME_TIP, back=PLUME_DARK, edge=PLUME_DARK)

    body.finish()

    # --- Graceful S-Curved Neck + Proud Camel Head (animated child of body) ---
    head_piv = (0.31, 0.56, 0.0)
    head = Piece(f'{name}_head', body.obj, head_piv, body_piv)

    # S-curved neck + proud horizontal camel head with muzzle & chin
    neck_head_pts = [
        (0.27, 0.65),   # upper neck base
        (0.36, 0.59),   # S-curve dip top
        (0.45, 0.63),   # S-curve rise back
        (0.51, 0.77),   # upper neck back
        (0.53, 0.89),   # crown / poll
        (0.61, 0.91),   # forehead
        (0.71, 0.88),   # nose bridge
        (0.76, 0.84),   # upper muzzle tip
        (0.75, 0.79),   # lower lip
        (0.66, 0.79),   # jaw under
        (0.59, 0.78),   # throat bend
        (0.55, 0.65),   # lower neck curve
        (0.49, 0.50),   # S-curve bottom dip
        (0.38, 0.46),   # chest join
        (0.28, 0.49),   # lower neck overlap
    ]
    head.card('side', neck_head_pts, 0.0, 0.046, pal['coat'], back=pal['coat'], edge=ridge_edge)

    # Shaggy hanging throat/neck mane (浓密垂毛) along the lower S-curve
    shag_pts = [
        (0.35, 0.52),
        (0.47, 0.54),
        (0.56, 0.67),
        (0.60, 0.76),
        (0.57, 0.58),
        (0.51, 0.43),
        (0.42, 0.39),
        (0.33, 0.43),
    ]
    head.card('side', shag_pts, 0.0, 0.068, pal['shag'], back=pal['shag'], edge=shade(pal['shag'], 0.85))
    # Layered cheek & muzzle cards for sculpted 3D head
    cheek_pts = [
        (0.52, 0.87),
        (0.62, 0.89),
        (0.71, 0.85),
        (0.69, 0.80),
        (0.58, 0.80),
        (0.51, 0.82),
    ]
    for s in (-1, 1):
        head.card('side', cheek_pts, s * 0.032, 0.020, pal['flank'], back=pal['shadow'], edge=soft_edge)
    # Transverse brow & muzzle ovals
    head.card('front', oval_2d(0.0, 0.85, 0.052, 0.048, 10), 0.59, 0.022, pal['flank'], edge=soft_edge)
    head.card('front', oval_2d(0.0, 0.83, 0.036, 0.034, 10), 0.71, 0.024, pal['muzzle'], edge=shade(pal['muzzle'], 0.88))

    # Small rounded camel ears + shaggy crown tuft
    for s in (-1, 1):
        head.beam((0.55, 0.895, s * 0.032), (0.525, 0.935, s * 0.068), 0.022, 0.024, pal['shadow'])
    head.card('side', oval_2d(0.57, 0.915, 0.042, 0.026, 8), 0.0, 0.052, pal['shag'], back=pal['shag'], edge=pal['shag'])

    # Ink-dot eyes + hemp halter loop around muzzle
    for s in (-1, 1):
        head.card('side', oval_2d(0.625, 0.865, 0.011, 0.010, 8), s * 0.044, 0.008, pal['eye'], edge=pal['eye'])
    head.card('front', oval_2d(0.0, 0.83, 0.042, 0.040, 10), 0.68, 0.010, ROPE_HEMP, edge=ROPE_HEMP)

    if abs(head_yaw) > 1e-4:
        head.obj.rotation_euler = (0.0, 0.0, head_yaw)
    head.finish()

    # --- Short Tufted Camel Tail ---
    tail_piv = (-0.42, 0.60, 0.0)
    tail = Piece(f'{name}_tail', body.obj, tail_piv, body_piv)
    tail_pts = [
        (-0.42, 0.60, 0.0),
        (-0.46, 0.53, 0.0),
        (-0.47, 0.44, 0.008),
        (-0.46, 0.36, 0.010),
    ]
    tail.tube(tail_pts, [0.015, 0.012, 0.009, 0.007], pal['shadow'], sides=6)
    tuft_pts = [(-0.46, 0.37), (-0.44, 0.33), (-0.455, 0.28), (-0.475, 0.28), (-0.485, 0.33)]
    tail.card('side', tuft_pts, 0.010, 0.018, pal['shag'], back=pal['shag'], edge=pal['shag'])
    tail.finish()

    # --- 4 Slender Tapered Camel Legs with Knee Joints & Padded Feet resting on y = 0 ---
    leg_specs = [
        ('leg_fl', +0.22, 0.50, -0.095, +stride, True),
        ('leg_fr', +0.22, 0.50, +0.095, -stride, True),
        ('leg_bl', -0.28, 0.52, -0.095, -stride * 0.9, False),
        ('leg_br', -0.28, 0.52, +0.095, +stride * 0.9, False),
    ]
    for lname, lx, ly, lz, ang, is_front in leg_specs:
        leg = Piece(f'{name}_{lname}', root, (lx, ly, lz))
        if is_front:
            upper_pts = [
                (lx - 0.044, ly + 0.06),
                (lx + 0.048, ly + 0.05),
                (lx + 0.036, ly - 0.10),
                (lx + 0.028, ly - 0.22),  # knee front
                (lx + 0.020, 0.055),      # ankle front
                (lx + 0.026, 0.032),
                (lx - 0.018, 0.032),
                (lx - 0.020, 0.060),
                (lx - 0.018, ly - 0.22),  # knee back
                (lx - 0.034, ly - 0.10),
            ]
            foot_pts = [
                (lx - 0.022, 0.036),
                (lx + 0.030, 0.036),
                (lx + 0.042, 0.000),
                (lx - 0.026, 0.000),
            ]
            shin_x = lx + 0.004
        else:
            upper_pts = [
                (lx - 0.056, ly + 0.06),
                (lx + 0.050, ly + 0.05),
                (lx + 0.030, ly - 0.11),
                (lx + 0.004, ly - 0.23),  # hock front
                (lx + 0.008, 0.055),
                (lx + 0.014, 0.032),
                (lx - 0.026, 0.032),
                (lx - 0.030, 0.060),
                (lx - 0.044, ly - 0.23),  # hock rear point
                (lx - 0.046, ly - 0.10),
            ]
            foot_pts = [
                (lx - 0.030, 0.036),
                (lx + 0.018, 0.036),
                (lx + 0.028, 0.000),
                (lx - 0.034, 0.000),
            ]
            shin_x = lx - 0.010

        leg_col = pal['coat'] if lz > 0 else pal['shadow']
        leg_edge = shade(leg_col, 0.86)
        leg.card('side', upper_pts, lz, 0.026, leg_col, back=shade(leg_col, 0.92), edge=leg_edge)
        leg.rect('front', lz - 0.018, lz + 0.018, 0.034, ly + 0.01, shin_x, 0.014, shade(leg_col, 0.94), edge=leg_edge)
        leg.card('side', foot_pts, lz, 0.034, pal['foot'], back=pal['foot'], edge=pal['foot'])
        leg.obj.rotation_euler = (0.0, ang, 0.0)
        leg.finish()

    return root


# ---------------------------------------------------------------------------
# 2. Inner-Gate 3-Bay Tax Office Corridor (北侧三开间税务官署敞廊)
# ---------------------------------------------------------------------------
def build_inner_tax_office():
    """Build 3-bay open-front Song tax office facing +Z with desk, curtain booth & cargo bales."""
    root = make_empty('inner_tax_office')
    p = Piece('inner_tax_office_mesh', root)

    # Stone plinth platform (台基) + front step
    p.box(-2.15, 2.15, 0.00, 0.08, -1.00, 0.96, STONE_BASE, top=shade(STONE_BASE, 1.08))
    p.box(-0.78, 0.78, 0.00, 0.045, 0.96, 1.14, shade(STONE_BASE, 0.95))

    # Rear plaster wall with dark timber framing & lattice window panels
    p.box(-2.08, 2.08, 0.08, 1.38, -0.96, -0.84, PLASTER)
    # West side wall (partial) & east side wall
    p.box(-2.08, -1.96, 0.08, 1.38, -0.96, 0.86, PLASTER_SHADE)
    p.box(1.96, 2.08, 0.08, 1.38, -0.96, 0.86, PLASTER_SHADE)

    # Back wall timber posts, waist rails, lattice panels & vertical official notice (竖排榜示)
    for px in (-2.02, -0.74, 0.74, 2.02):
        p.box(px - 0.055, px + 0.055, 0.08, 1.40, -0.98, -0.80, WOOD_DARK)
    # Front 4 dark timber columns (三开间敞廊) + eave beam + brackets
    for px in (-2.02, -0.74, 0.74, 2.02):
        p.box(px - 0.068, px + 0.068, 0.08, 0.14, 0.80, 0.94, STONE_BASE)
        p.box(px - 0.048, px + 0.048, 0.14, 1.36, 0.82, 0.92, WOOD_DARK)
        # Bracket block (斗拱)
        p.box(px - 0.09, px + 0.09, 1.32, 1.40, 0.78, 0.98, WOOD_MID)
    # Front lintel beam (额枋) & cross tie beams
    p.box(-2.08, 2.08, 1.28, 1.38, 0.82, 0.92, WOOD_DARK)
    for px in (-2.02, -0.74, 0.74, 2.02):
        p.box(px - 0.04, px + 0.04, 1.28, 1.38, -0.88, 0.88, WOOD_DARK)

    # Rear lattice window frames in west & east bays
    for bx0, bx1 in ((-1.82, -0.94), (0.94, 1.82)):
        p.box(bx0, bx1, 0.56, 1.18, -0.85, -0.80, WOOD_MID)
        for sx in range(5):
            lx = bx0 + (bx1 - bx0) * (sx + 1) / 6
            p.box(lx - 0.012, lx + 0.012, 0.58, 1.16, -0.84, -0.785, WOOD_DARK)
        p.box(bx0, bx1, 0.86, 0.89, -0.84, -0.785, WOOD_DARK)

    # Center bay vertical official edict/notice plaque on back wall (官署榜示)
    p.box(-0.46, 0.46, 0.62, 1.20, -0.84, -0.805, PAPER_WHITE)
    for col_i in range(6):
        cx = -0.34 + col_i * 0.135
        p.box(cx - 0.012, cx + 0.012, 0.72, 1.12, -0.81, -0.795, INK_BLACK)

    # --- Center Bay Interior: Official Wooden Desk (书案), Open Ledger, Inkstone & Bench ---
    # Desk legs & apron
    for dx in (-0.44, 0.44):
        for dz in (0.04, 0.40):
            p.box(dx - 0.025, dx + 0.025, 0.08, 0.46, dz - 0.025, dz + 0.025, WOOD_DARK)
    p.box(-0.46, 0.46, 0.36, 0.45, 0.04, 0.40, WOOD_MID)
    # Desk tabletop
    p.box(-0.52, 0.52, 0.45, 0.495, -0.02, 0.46, WOOD_WARM, top=WOOD_LIGHT)
    # Open official paper ledger (摊开账册) & inkstone (砚台)
    p.box(-0.26, 0.16, 0.495, 0.515, 0.08, 0.34, PAPER_WHITE)
    p.box(-0.06, -0.04, 0.512, 0.520, 0.09, 0.33, WOOD_DARK)  # center crease
    p.box(0.22, 0.34, 0.495, 0.522, 0.14, 0.24, INK_BLACK)    # inkstone
    p.box(0.24, 0.38, 0.498, 0.514, 0.27, 0.29, WOOD_DARK)    # calligraphy brush
    # Wooden bench behind desk
    p.box(-0.42, 0.42, 0.28, 0.32, -0.44, -0.22, WOOD_MID)
    for bx in (-0.34, 0.34):
        p.box(bx - 0.024, bx + 0.024, 0.08, 0.28, -0.40, -0.26, WOOD_DARK)

    # --- East Bay: Curtained Side Booth (挂帘小间) + Counter & Rear Shelf ---
    # Partition screen between center and east bay
    p.box(0.71, 0.77, 0.08, 1.28, -0.84, 0.18, WOOD_MID)
    # Draped/rolled cloth valance curtain under east bay front eave
    p.box(0.76, 1.98, 1.04, 1.28, 0.80, 0.88, CURTAIN_CLOTH, top=shade(CURTAIN_CLOTH, 1.06))
    for fold_i in range(4):
        fx = 0.86 + fold_i * 0.30
        p.box(fx - 0.04, fx + 0.04, 0.98, 1.08, 0.82, 0.89, shade(CURTAIN_CLOTH, 0.88))
    # East booth wooden counter & rear shelf
    p.box(0.86, 1.88, 0.08, 0.46, 0.18, 0.46, WOOD_MID, top=WOOD_WARM)
    p.box(0.92, 1.84, 0.62, 0.66, -0.80, -0.58, WOOD_WARM)
    p.box(0.92, 1.84, 0.94, 0.98, -0.80, -0.58, WOOD_WARM)

    # --- West Bay: Leaning Wooden Poles/Rack & Hanging Dark Lantern (05-06 detail!) ---
    p.beam((-1.55, 0.08, -0.42), (-1.12, 1.18, -0.68), 0.032, 0.032, WOOD_WARM)
    p.beam((-1.42, 0.08, -0.36), (-0.98, 1.18, -0.64), 0.032, 0.032, WOOD_WARM)
    # Hanging dark round lantern under west-center eave
    p.beam((-0.92, 1.28, 0.42), (-0.92, 0.92, 0.42), 0.012, 0.012, IRON_DARK)
    p.cylinder_y(-0.92, 0.42, 0.72, 0.92, 0.075, 0.082, IRON_DARK, sides=10)

    # --- Main Grey-Tile Gable Roof + Elevated Rear Double-Tier Roof (前后两重青瓦坡顶) ---
    add_gable_roof(p, -2.14, 2.14, -1.00, 0.98, 1.38, 2.18, overhang_x=0.18, overhang_z=0.20)
    # Secondary rear taller gable roof peeking behind (matching 05-06!)
    p.box(-1.55, 1.55, 1.25, 1.98, -1.68, -0.96, PLASTER_SHADE)
    add_gable_roof(p, -1.60, 1.60, -1.72, -0.82, 1.95, 2.68, overhang_x=0.16, overhang_z=0.16)

    # --- 7 Rope-Bound Rectangular Cargo Bales (捆扎货包) Stacked on East Veranda ---
    bale_specs = [
        # Bottom tier (4 bales)
        (0.76, 0.22, 0.96, 0.44, 0.28, 0.34, CARGO_HEMP),
        (1.24, 0.22, 0.98, 0.46, 0.28, 0.36, CARGO_CREAM),
        (1.72, 0.22, 0.92, 0.42, 0.28, 0.34, CARGO_OCHRE),
        (1.06, 0.22, 1.34, 0.46, 0.28, 0.32, CARGO_HEMP),
        # Second tier (2 bales)
        (1.02, 0.50, 0.96, 0.44, 0.26, 0.32, CARGO_OCHRE),
        (1.50, 0.50, 0.94, 0.42, 0.26, 0.32, CARGO_CREAM),
        # Third tier (1 top bale)
        (1.26, 0.76, 0.95, 0.40, 0.24, 0.30, CARGO_INDIGO),
    ]
    for bx, by, bz, sx, sy, sz, col in bale_specs:
        add_rope_bale(p, bx, by, bz, sx, sy, sz, col, ROPE_HEMP)

    p.finish()
    return root


# ---------------------------------------------------------------------------
# 3. Bow-Testing Artisan & Iron-Hooped Barrels Shop (张弓试箭工匠与铁箍木桶群)
# ---------------------------------------------------------------------------
def build_bow_tester_shop():
    """Build open-front Song bow/barrel shop with sculpted bow-testing artisan & 6 iron-hooped barrels."""
    root = make_empty('bow_tester_shop')
    p = Piece('bow_tester_shop_mesh', root)

    # --- Compact Open-Front Song Shopfront (青瓦敞口铺面) ---
    p.box(-1.18, 1.18, 0.00, 0.06, -0.82, 0.58, STONE_BASE)
    p.box(-1.14, 1.14, 0.06, 1.28, -0.80, -0.68, PLASTER)
    p.box(-1.14, -1.04, 0.06, 1.28, -0.80, 0.54, PLASTER_SHADE)
    # Wide open-front timber columns (no center column blocking the bow-testing artisan!) & lintel
    for px in (-1.08, 1.08):
        p.box(px - 0.048, px + 0.048, 0.06, 1.28, 0.44, 0.54, WOOD_DARK)
    p.box(-1.14, 1.14, 1.20, 1.30, 0.44, 0.54, WOOD_DARK)
    # Rear lattice window
    p.box(-0.78, 0.78, 0.54, 1.08, -0.69, -0.64, WOOD_MID)
    for i in range(6):
        lx = -0.64 + i * 0.256
        p.box(lx - 0.012, lx + 0.012, 0.56, 1.06, -0.68, -0.63, WOOD_DARK)
    add_gable_roof(p, -1.18, 1.18, -0.84, 0.60, 1.28, 1.98, overhang_x=0.14, overhang_z=0.18)

    # Wooden rack of standing Song recurve bows leaning against back/side wall
    p.box(0.56, 1.02, 0.06, 0.14, -0.58, -0.36, WOOD_MID)
    p.box(0.56, 1.02, 0.56, 0.60, -0.58, -0.52, WOOD_DARK)
    for b_idx, bx in enumerate((0.64, 0.78, 0.92)):
        bow_stand = [
            (bx - 0.02, 0.12, -0.44),
            (bx + 0.03, 0.42, -0.48),
            (bx + 0.05, 0.68, -0.50),
            (bx + 0.02, 0.94, -0.48),
            (bx - 0.03, 1.12, -0.44),
        ]
        p.tube(bow_stand, 0.011, BOW_WOOD if b_idx % 2 == 0 else WOOD_DARK, sides=5)
        p.beam(bow_stand[0], bow_stand[-1], 0.004, 0.004, BOW_STRING, cap=False)

    # --- 6 Iron-Hooped Wooden Barrels (铁箍木桶) clustered along front ---
    barrel_specs = [
        (-0.88, 0.68, 0.36, 0.165),
        (-0.52, 0.72, 0.38, 0.175),
        (-0.14, 0.70, 0.35, 0.168),
        (+0.24, 0.74, 0.37, 0.172),
        (+0.62, 0.68, 0.36, 0.165),
        (-0.68, 0.36, 0.37, 0.162),
    ]
    for bx, bz, bh, br in barrel_specs:
        # Stave body (slightly barrel-bulged via 2 stacked tapered cylinders)
        mid_y = bh * 0.52
        p.cylinder_y(bx, bz, 0.00, mid_y, br * 0.92, br * 1.02, WOOD_LIGHT, sides=12, cap_top=False, cap_bot=True)
        p.cylinder_y(bx, bz, mid_y, bh, br * 1.02, br * 0.95, WOOD_WARM, sides=12, cap_top=True, cap_bot=False)
        # Recessed dark interior rim
        p.cylinder_y(bx, bz, bh - 0.01, bh + 0.004, br * 0.80, br * 0.80, WOOD_DARK, sides=12, cap_top=True, cap_bot=False)
        # 3 crisp iron hoops (铁箍)
        for hy, hr in ((0.06, br * 0.96), (bh * 0.50, br * 1.045), (bh - 0.05, br * 0.985)):
            p.cylinder_y(bx, bz, hy - 0.013, hy + 0.013, hr, hr, IRON_DARK, sides=12, cap_top=False, cap_bot=False)

    p.finish()

    # --- Hero Sculpted Slotted Cut-Paper Bow-Testing Artisan (张弓试箭工匠) ---
    # Standing clearly visible at (x = -0.04, z = 0.26) in the wide open bay, drawing a recurve bow toward -X!
    ax, az = -0.04, 0.26
    artisan = Piece('bow_tester_artisan', root, (ax, 0.0, az))
    tunic_edge = shade(TUNIC_CREAM, 0.90)

    # Braced legs (wide archery stance)
    leg_l_pts = [
        (ax - 0.12, 0.00), (ax - 0.05, 0.00), (ax - 0.03, 0.28), (ax - 0.09, 0.28),
    ]
    leg_r_pts = [
        (ax + 0.05, 0.00), (ax + 0.12, 0.00), (ax + 0.09, 0.28), (ax + 0.03, 0.28),
    ]
    artisan.card('side', leg_l_pts, az + 0.02, 0.036, TUNIC_INDIGO, back=shade(TUNIC_INDIGO, 0.90), edge=shade(TUNIC_INDIGO, 0.85))
    artisan.card('side', leg_r_pts, az - 0.02, 0.036, shade(TUNIC_INDIGO, 0.92), back=shade(TUNIC_INDIGO, 0.86), edge=shade(TUNIC_INDIGO, 0.85))
    # Boots
    artisan.box(ax - 0.14, ax - 0.04, 0.00, 0.05, az - 0.02, az + 0.06, IRON_DARK)
    artisan.box(ax + 0.04, ax + 0.14, 0.00, 0.05, az - 0.06, az + 0.02, IRON_DARK)

    # Sculpted belted Song tunic torso (leaning slightly into the draw)
    torso_pts = [
        (ax - 0.10, 0.25),
        (ax + 0.11, 0.25),
        (ax + 0.12, 0.42),
        (ax + 0.10, 0.59),
        (ax + 0.02, 0.63),
        (ax - 0.06, 0.62),
        (ax - 0.12, 0.56),
        (ax - 0.11, 0.40),
    ]
    artisan.card('side', torso_pts, az, 0.072, TUNIC_CREAM, back=shade(TUNIC_CREAM, 0.94), edge=tunic_edge)
    # Cross-slotted torso rib + dark waist sash
    artisan.card('front', oval_2d(az, 0.44, 0.078, 0.16, 10), ax, 0.030, shade(TUNIC_CREAM, 0.96), edge=tunic_edge)
    artisan.box(ax - 0.118, ax + 0.122, 0.37, 0.415, az - 0.045, az + 0.045, SASH_DARK)

    # Sculpted head turned left (-X) sighting down the arrow + Song topknot
    head_pts = oval_2d(ax - 0.02, 0.695, 0.056, 0.064, 12)
    artisan.card('side', head_pts, az, 0.062, SKIN_WARM, back=SKIN_WARM, edge=shade(SKIN_WARM, 0.90))
    artisan.card('front', oval_2d(az, 0.695, 0.054, 0.060, 10), ax - 0.02, 0.024, SKIN_WARM, edge=shade(SKIN_WARM, 0.90))
    # Dark hair cap & topknot (发髻)
    hair_pts = [
        (ax - 0.06, 0.72), (ax + 0.04, 0.73), (ax + 0.05, 0.67),
        (ax + 0.03, 0.76), (ax - 0.04, 0.76),
    ]
    artisan.card('side', hair_pts, az, 0.068, INK_BLACK, back=INK_BLACK, edge=INK_BLACK)
    artisan.box(ax + 0.00, ax + 0.05, 0.75, 0.79, az - 0.025, az + 0.025, INK_BLACK)

    # Extended left arm (-X) gripping the bow handle + drawn right arm (+X) pulling string
    artisan.beam((ax - 0.08, 0.57, az + 0.03), (ax - 0.29, 0.59, az + 0.04), 0.044, 0.046, TUNIC_CREAM)
    artisan.box(ax - 0.32, ax - 0.27, 0.565, 0.615, az + 0.015, az + 0.065, SKIN_WARM)  # left grip hand
    artisan.beam((ax + 0.09, 0.57, az + 0.03), (ax + 0.17, 0.61, az + 0.06), 0.044, 0.046, TUNIC_CREAM)
    artisan.beam((ax + 0.17, 0.61, az + 0.06), (ax + 0.06, 0.62, az + 0.05), 0.036, 0.038, TUNIC_CREAM)
    artisan.box(ax + 0.03, ax + 0.08, 0.595, 0.640, az + 0.025, az + 0.068, SKIN_WARM)  # right draw hand

    # Large curved Song recurve bow (满弓) drawn taut + bowstring + nocked arrow!
    bow_pts = [
        (ax - 0.16, 0.94, az + 0.045),  # upper recurve tip
        (ax - 0.24, 0.85, az + 0.045),  # upper limb
        (ax - 0.29, 0.72, az + 0.045),
        (ax - 0.31, 0.59, az + 0.045),  # bow grip
        (ax - 0.29, 0.46, az + 0.045),
        (ax - 0.23, 0.33, az + 0.045),  # lower limb
        (ax - 0.15, 0.25, az + 0.045),  # lower recurve tip
    ]
    artisan.tube(bow_pts, [0.008, 0.012, 0.014, 0.016, 0.014, 0.012, 0.008], BOW_WOOD, sides=6)
    # Taut V-shaped drawn bowstring from tips back to draw hand
    draw_pt = (ax + 0.05, 0.615, az + 0.045)
    artisan.beam(bow_pts[0], draw_pt, 0.005, 0.005, BOW_STRING, cap=False)
    artisan.beam(bow_pts[-1], draw_pt, 0.005, 0.005, BOW_STRING, cap=False)
    # Nocked wooden arrow sighting left (-X)
    artisan.beam(draw_pt, (ax - 0.42, 0.60, az + 0.045), 0.007, 0.007, WOOD_LIGHT, cap=True)
    artisan.finish()

    return root


# ---------------------------------------------------------------------------
# 4. Northern Song Two-Wheeled Open Flat-Cart (北宋双轮敞篷大平板货车)
# ---------------------------------------------------------------------------
def build_freight_flat_cart():
    """Build a heavy spoked two-wheeled open-bed Song flat-cart facing +X with stacked bales."""
    root = make_empty('freight_flat_cart')

    wheel_r = 0.42
    add_spoked_wheel(root, 'freight_flat_cart_wheel_l', -0.05, wheel_r, -0.44, wheel_r)
    add_spoked_wheel(root, 'freight_flat_cart_wheel_r', -0.05, wheel_r, +0.44, wheel_r)

    cart = Piece('freight_flat_cart_body', root)
    # Heavy axle & underside bolsters
    cart.box(-0.10, 0.00, wheel_r - 0.045, wheel_r + 0.045, -0.52, 0.52, WOOD_DARK)
    # Long main shafts (车辕) extending forward to +X = 1.48 and rear to -0.86
    for sz in (-1, 1):
        zs = sz * 0.33
        cart.beam((-0.86, 0.47, zs), (+0.68, 0.47, zs), 0.056, 0.062, WOOD_MID)
        cart.beam((+0.68, 0.47, zs), (+1.48, 0.56, sz * 0.28), 0.046, 0.052, WOOD_MID)
        # Front support prop leg hanging slightly above ground
        cart.beam((+0.74, 0.45, zs), (+0.76, 0.02, zs), 0.032, 0.032, WOOD_DARK)
    # Front crossbar & rear deck crossbeams
    cart.beam((+1.36, 0.545, -0.32), (+1.36, 0.545, +0.32), 0.036, 0.036, WOOD_DARK)
    for bx in (-0.82, -0.44, -0.05, +0.34, +0.66):
        cart.box(bx - 0.03, bx + 0.03, 0.45, 0.50, -0.36, 0.36, WOOD_DARK)

    # Slatted wooden flatbed planks
    for i in range(6):
        pz = -0.30 + i * 0.12
        cart.box(-0.84, 0.68, 0.50, 0.535, pz - 0.048, pz + 0.048, WOOD_WARM, top=WOOD_LIGHT)

    # Low wooden side rails & corner stakes
    for sz in (-1, 1):
        zs = sz * 0.36
        for sx in (-0.78, -0.30, +0.18, +0.62):
            cart.box(sx - 0.022, sx + 0.022, 0.50, 0.72, zs - 0.022, zs + 0.022, WOOD_DARK)
        cart.box(-0.80, 0.64, 0.67, 0.71, zs - 0.020, zs + 0.020, WOOD_MID)

    # High-stacked rope-bound cloth bales & crates (高垛绳捆货包)
    cargo_specs = [
        # Bottom layer
        (-0.46, 0.67, -0.16, 0.56, 0.27, 0.30, CARGO_HEMP),
        (-0.46, 0.67, +0.16, 0.56, 0.27, 0.30, CARGO_OCHRE),
        (+0.18, 0.67, -0.16, 0.58, 0.27, 0.30, CARGO_CREAM),
        (+0.18, 0.67, +0.16, 0.58, 0.27, 0.30, CARGO_HEMP),
        # Middle layer
        (-0.22, 0.93, -0.14, 0.54, 0.25, 0.28, CARGO_INDIGO),
        (-0.22, 0.93, +0.14, 0.54, 0.25, 0.28, CARGO_CREAM),
        (+0.26, 0.91,  0.00, 0.38, 0.23, 0.44, CARGO_OCHRE),
        # Top crown bale
        (-0.08, 1.15,  0.00, 0.50, 0.20, 0.34, CARGO_RUST),
    ]
    for bx, by, bz, sx, sy, sz, col in cargo_specs:
        add_rope_bale(cart, bx, by, bz, sx, sy, sz, col, ROPE_HEMP)

    # Diagonal tie-down hemp ropes securing the cargo stack snugly to the flatbed rails
    for rx in (-0.30, -0.08, +0.14):
        cart.beam((rx, 0.53, -0.37), (rx, 1.24, -0.16), 0.013, 0.013, ROPE_HEMP, cap=False)
        cart.beam((rx, 1.24, -0.16), (rx, 1.24, +0.16), 0.013, 0.013, ROPE_HEMP, cap=False)
        cart.beam((rx, 1.24, +0.16), (rx, 0.53, +0.37), 0.013, 0.013, ROPE_HEMP, cap=False)

    cart.finish()
    return root


# ---------------------------------------------------------------------------
# 5. South Inner-Gate Slanted Awning Booth, House Corner & Twin Umbrellas
# ---------------------------------------------------------------------------
def add_oil_paper_umbrella(piece, cx, cz, height=1.18, radius=0.52, canopy_col=UMBRELLA_A):
    """Build a Song oiled-paper market umbrella with tall bamboo pole & 12-rib domed canopy."""
    piece.cylinder_y(cx, cz, 0.00, height, 0.022, 0.018, WOOD_LIGHT, sides=8)
    segs = 12
    y_eave = height - 0.14
    y_peak = height + 0.04
    for i in range(segs):
        a0 = i * math.tau / segs
        a1 = (i + 1) * math.tau / segs
        am = 0.5 * (a0 + a1)
        p0 = (cx + radius * math.cos(a0), y_eave, cz + radius * math.sin(a0))
        p1 = (cx + radius * math.cos(a1), y_eave, cz + radius * math.sin(a1))
        pk = (cx, y_peak, cz)
        col = canopy_col if i % 2 == 0 else shade(canopy_col, 0.94)
        piece.face([pk, p0, p1], col, (math.cos(am) * 0.4, 0.9, math.sin(am) * 0.4))
        piece.face([pk, p1, p0], shade(col, 0.76), (math.cos(am) * 0.4, -0.9, math.sin(am) * 0.4))
        # Dark rib line
        piece.beam((cx, y_peak + 0.004, cz), (p0[0], p0[1] + 0.004, p0[2]), 0.010, 0.008, WOOD_DARK, cap=False)
    piece.cylinder_y(cx, cz, y_peak - 0.01, y_peak + 0.045, 0.032, 0.014, WOOD_DARK, sides=8)


def build_south_gate_booth():
    """Build inner-gate south pavilion with slanted dark cloth awning, house corner & 2 umbrellas.

    Built facing +Z in local space (rotated yaw = PI in JS so it faces -Z toward the avenue).
    Compact Z depth (~2.3u) so placement at z = 5.6 stays cleanly within |z| <= 8.1.
    """
    root = make_empty('south_gate_booth')
    p = Piece('south_gate_booth_mesh', root)

    # --- East Single-Eave Song Pavilion / Gatehouse Booth (单檐青瓦小亭) ---
    p.box(0.10, 1.55, 0.00, 0.06, -0.68, 0.62, STONE_BASE)
    p.box(0.14, 1.50, 0.06, 1.24, -0.64, -0.54, PLASTER)
    # Four corner columns & lintel
    for px in (0.18, 1.46):
        for pz in (-0.56, 0.54):
            p.box(px - 0.044, px + 0.044, 0.06, 1.26, pz - 0.044, pz + 0.044, WOOD_DARK)
    p.box(0.12, 1.52, 1.18, 1.26, 0.50, 0.58, WOOD_DARK)
    # Studded wooden half-door (带门钉木门扇) on east face (matching 05-05!)
    p.box(1.42, 1.49, 0.08, 1.14, -0.34, 0.34, WOOD_MID)
    for dy in (0.28, 0.58, 0.88):
        for dz in (-0.20, 0.0, 0.20):
            p.box(1.48, 1.51, dy - 0.016, dy + 0.016, dz - 0.016, dz + 0.016, IRON_DARK)
    # Counter & stacked goods inside pavilion
    p.box(0.28, 1.28, 0.06, 0.44, 0.14, 0.46, WOOD_WARM, top=WOOD_LIGHT)
    add_rope_bale(p, 0.58, 0.56, 0.28, 0.32, 0.22, 0.24, CARGO_HEMP, ROPE_HEMP)
    add_rope_bale(p, 0.98, 0.55, 0.26, 0.28, 0.20, 0.22, CARGO_OCHRE, ROPE_HEMP)
    add_gable_roof(p, 0.10, 1.55, -0.68, 0.62, 1.24, 1.92, overhang_x=0.15, overhang_z=0.16)

    # --- Slanted Dark Cloth Awning (斜撑深色布篷) projecting west from pavilion ---
    # High edge anchored at pavilion west eave (x = 0.16, y = 1.26), sloping down-outward to (x = -1.12, y = 0.86)
    aw_hi_x, aw_lo_x = 0.16, -1.16
    aw_z0, aw_z1 = -0.18, 0.78
    aw_hi_y, aw_lo_y = 1.24, 0.86
    # Awning top & bottom faces
    p.face([(aw_lo_x, aw_lo_y, aw_z0), (aw_hi_x, aw_hi_y, aw_z0), (aw_hi_x, aw_hi_y, aw_z1), (aw_lo_x, aw_lo_y, aw_z1)], AWNING_DARK, (-0.28, 0.96, 0))
    p.face([(aw_lo_x, aw_lo_y - 0.025, aw_z1), (aw_hi_x, aw_hi_y - 0.025, aw_z1), (aw_hi_x, aw_hi_y - 0.025, aw_z0), (aw_lo_x, aw_lo_y - 0.025, aw_z0)], shade(AWNING_DARK, 0.75), (0.28, -0.96, 0))
    # Woven stripe ribs across awning
    for i in range(6):
        tz = aw_z0 + (aw_z1 - aw_z0) * i / 5
        p.beam((aw_lo_x, aw_lo_y + 0.008, tz), (aw_hi_x, aw_hi_y + 0.008, tz), 0.016, 0.014, AWNING_EDGE, cap=False)
    # Slender bamboo support poles holding up the slanted awning
    p.beam((aw_lo_x + 0.06, 0.00, aw_z1 - 0.06), (aw_lo_x + 0.06, aw_lo_y, aw_z1 - 0.06), 0.028, 0.028, WOOD_LIGHT)
    p.beam((aw_lo_x + 0.06, 0.00, aw_z0 + 0.06), (aw_lo_x + 0.06, aw_lo_y, aw_z0 + 0.06), 0.028, 0.028, WOOD_LIGHT)
    # Low tea table & two stools under the awning (for 05-05 seated gossipers)
    p.box(-0.74, -0.26, 0.34, 0.38, 0.14, 0.50, WOOD_WARM, top=WOOD_LIGHT)
    for tx in (-0.68, -0.32):
        for tz in (0.18, 0.46):
            p.box(tx - 0.02, tx + 0.02, 0.00, 0.34, tz - 0.02, tz + 0.02, WOOD_DARK)
    for sx in (-0.94, -0.06):
        p.box(sx - 0.11, sx + 0.11, 0.20, 0.24, 0.22, 0.44, WOOD_MID)
        p.box(sx - 0.08, sx + 0.08, 0.00, 0.20, 0.26, 0.40, WOOD_DARK)

    # --- Compact Backing Song Gable-Roof House Corner (南岸屋舍一角) ---
    p.box(-2.22, -0.42, 0.00, 0.06, -1.26, -0.26, STONE_BASE)
    p.box(-2.18, -0.46, 0.06, 1.32, -1.22, -0.30, PLASTER)
    for px in (-2.12, -1.32, -0.52):
        p.box(px - 0.04, px + 0.04, 0.06, 1.32, -0.34, -0.26, WOOD_DARK)
    p.box(-1.92, -0.72, 0.52, 1.06, -0.31, -0.27, WOOD_MID)
    add_gable_roof(p, -2.22, -0.42, -1.26, -0.26, 1.32, 2.08, overhang_x=0.14, overhang_z=0.16)

    # --- Two Open Oiled-Paper Umbrellas (双油纸伞) flanking the front-west ---
    add_oil_paper_umbrella(p, -1.52, 0.56, height=1.18, radius=0.48, canopy_col=UMBRELLA_A)
    add_oil_paper_umbrella(p, -2.18, 0.38, height=1.10, radius=0.44, canopy_col=UMBRELLA_B)

    p.finish()
    return root


# ---------------------------------------------------------------------------
# Cycles CPU Studio Close-Up Self-Check Renderer (640x400)
# ---------------------------------------------------------------------------
def render_studio_check(roots, out_png):
    by_name = {r.name: r for r in roots}
    # Arrange 4 hero assets clearly on a stepped studio stage for unobstructed inspection:
    # Front row: bactrian_camel_plume (left), freight_flat_cart (right)
    # Back elevated row: inner_tax_office (left), bow_tester_shop (right)
    placements = [
        ('bactrian_camel_plume', (-1.55, -0.35, 0.00, -24.0)),
        ('freight_flat_cart',    (+1.45, -0.35, 0.00, -24.0)),
        ('inner_tax_office',     (-1.45, +3.30, 1.65, -16.0)),
        ('bow_tester_shop',      (+2.05, +3.30, 1.65, -18.0)),
    ]
    def hide_tree(obj):
        obj.hide_render = True
        obj.hide_viewport = True
        for ch in obj.children:
            hide_tree(ch)

    for r in roots:
        if r.name not in dict(placements):
            hide_tree(r)
    for rname, (px, py, pz, rz) in placements:
        root = by_name[rname]
        root.location = (px, py, pz)
        root.rotation_euler = (0.0, 0.0, math.radians(rz))

    backdrop_mat = bpy.data.materials.new('backdrop')
    backdrop_mat.use_nodes = True
    bsdf = backdrop_mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = linear('f4ead6')
    bsdf.inputs['Roughness'].default_value = 0.94

    for sy, sz in ((-0.35, -0.003), (3.30, 1.647)):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.20, sy, sz))
        shelf = bpy.context.active_object
        shelf.scale = (9.5, 3.2, 1.0)
        shelf.data.materials.append(backdrop_mat)

    world = bpy.data.worlds.new('StudioWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = linear('efe3cc')
    bg.inputs['Strength'].default_value = 0.92

    sun_data = bpy.data.lights.new('KeySun', type='SUN')
    sun_data.energy = 2.6
    sun_data.angle = math.radians(10)
    sun_obj = bpy.data.objects.new('KeySun', sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(44), math.radians(-16), math.radians(-28))

    cam_data = bpy.data.cameras.new('StudioCam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 7.4
    cam_obj = bpy.data.objects.new('StudioCam', cam_data)
    bpy.context.collection.objects.link(cam_obj)
    target = Vector((0.20, 1.35, 1.55))
    cam_obj.location = target + Vector((0.0, -9.5, 3.85))
    cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 400
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(out_png)
    scene.view_settings.view_transform = 'Standard'
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f'Rendered inner_camels studio check to {out_png}')


def build_all():
    return [
        build_bactrian_camel('bactrian_camel', CAMEL_WARM, with_plume=False, stride=0.09, head_yaw=0.05),
        build_bactrian_camel('bactrian_camel_plume', CAMEL_CHESTNUT, with_plume=True, stride=-0.08, head_yaw=-0.04),
        build_inner_tax_office(),
        build_bow_tester_shop(),
        build_freight_flat_cart(),
        build_south_gate_booth(),
    ]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_paper_material()
    build_all()

    required = [
        'bactrian_camel',
        'bactrian_camel_body', 'bactrian_camel_head', 'bactrian_camel_tail',
        'bactrian_camel_plume',
        'bactrian_camel_plume_body', 'bactrian_camel_plume_head', 'bactrian_camel_plume_tail',
        'inner_tax_office',
        'bow_tester_shop', 'bow_tester_artisan',
        'freight_flat_cart', 'freight_flat_cart_wheel_l', 'freight_flat_cart_wheel_r',
        'south_gate_booth',
    ]
    export_glb(OUT)
    verify_glb(OUT, required)

    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if '--render' in args:
        out_png = args[args.index('--render') + 1]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        setup_paper_material()
        roots = build_all()
        render_studio_check(roots, out_png)


if __name__ == '__main__':
    main()
