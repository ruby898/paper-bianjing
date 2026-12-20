"""Reusable Northern Song Cut-Paper Character Library.

Builds `public/shared/townsfolk.glb` where every character `<id>` is a named root empty at
ground y = 0, facing +Z (matching caravan.js / scholar.py), with articulated children:
  <id>
    ├── <id>_body      (pivoted at hip, multi-layer cut-paper robe/tunic + collar + sash )
    │     ├── <id>_head      (neck pivot, folded face + headwear)
    │     ├── <id>_sleeve_l  (pivoted at left shoulder)
    │     └── <id>_sleeve_r  (pivoted at right shoulder + optional held prop)
    ├── <id>_leg_l     (pivoted at left hip, hanging to y = 0)
    └── <id>_leg_r     (pivoted at right hip, hanging to y = 0)

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/townsfolk.py
Optional Cycles CPU contact sheet render:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/townsfolk.py -- --render /path/to/contact.png
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import export_glb, get_paper_mat, group, linear, verify_glb  # noqa: E402

OUT = ROOT / 'public/shared/townsfolk.glb'

CORE = 'fbf5e6'
HAIR = '352d2a'
HAIR_EDGE = '4f423d'
HAT_BLACK = '2b272a'
HAT_EDGE = '433d42'
INK = '38302e'
SKIN_WARM = 'e5be9e'
SKIN_FAIR = 'edd0b7'
SKIN_TAN = 'd6a47e'
SKIN_ELDER = 'dec0a3'
SHOE_DARK = '3a2d26'
SHOE_CLOTH = '4c433d'
BAMBOO_LIGHT = 'd6ae63'
BAMBOO_DARK = 'be924b'
WOOD_DARK = '6e492c'
CREAM_INNER = 'f6eedb'
GOLD = 'd9b35d'
JADE = '8db2a0'
CRIMSON = 'b64438'

AXIS = {'side': (1, 0, 0), 'front': (0, 0, 1), 'top': (0, 1, 0)}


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


def xyz(p):
    """Pattern coords in mm: (x_left, y_up, z_fwd) -> Blender (x, -z, y) * 0.001."""
    x, y, z = p
    return Vector((x, -z, y)) * 0.001


def lift(plane, u, v, w):
    if plane == 'side':
        return (w, v, u)
    if plane == 'front':
        return (u, v, w)
    return (u, w, v)


def newell(pts):
    n = [0.0, 0.0, 0.0]
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:] + pts[:1]):
        n[0] += (y0 - y1) * (z0 + z1)
        n[1] += (z0 - z1) * (x0 + x1)
        n[2] += (x0 - x1) * (y0 + y1)
    return n


def octagon(cu, cv, rx, ry=None, n=10, turn=0.5):
    if ry is None:
        ry = rx
    return [
        (cu + rx * math.cos((i + turn) * math.tau / n), cv + ry * math.sin((i + turn) * math.tau / n))
        for i in range(n)
    ]


def band(line, w):
    """Strip of width w on the left of a 2D polyline (mitred joins)."""
    def left(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = max(1e-4, math.hypot(dx, dy))
        return (-dy / l, dx / l)

    side = []
    for i, p in enumerate(line):
        ns = [left(line[j], line[j + 1]) for j in (i - 1, i) if 0 <= j < len(line) - 1]
        nx = sum(n[0] for n in ns)
        ny = sum(n[1] for n in ns)
        l = max(1e-4, math.hypot(nx, ny))
        nx, ny = nx / l, ny / l
        k = w / max(0.35, nx * ns[0][0] + ny * ns[0][1])
        side.append((p[0] + nx * k, p[1] + ny * k))
    return list(line) + side[::-1]


class Piece:
    """Slotted cut-paper mesh builder matching scholar.py conventions."""

    def __init__(self, name, parent_obj, pivot_mm, scale_xy=1.0, scale_y=1.0):
        self.sx = scale_xy
        self.sy = scale_y
        self.origin = self._pt(pivot_mm)
        mesh = bpy.data.meshes.new(name)
        self.obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(self.obj)
        self.obj.parent = parent_obj
        # Patterns use absolute millimetres. Props may be several joints deep
        # and the depsgraph hasn't evaluated matrix_world during construction.
        self.obj.location = self.origin
        parent = parent_obj
        while parent is not None:
            self.obj.location -= parent.location
            parent = parent.parent
        self.vertices = []
        self.faces = []
        self.colors = []

    def _pt(self, p):
        return xyz((p[0] * self.sx, p[1] * self.sy, p[2] * self.sx))

    def face(self, pts, color, out=None):
        if out is not None:
            n = newell(pts)
            if sum(a * b for a, b in zip(n, out)) < 0:
                pts = pts[::-1]
        i = len(self.vertices)
        self.vertices.extend(self._pt(p) - self.origin for p in pts)
        self.faces.append(tuple(range(i, i + len(pts))))
        self.colors.append(linear(color))

    def sheet(self, pts, color):
        """Single-sided 3D polygon (zero duplicate reverse face; DoubleSide in Three.js)."""
        self.face(pts, color, out=None)

    def card(self, plane, pts, at, thick, color, back=None, edge=CORE):
        """Cut a card from a 2D outline with crisp paper thickness and outward normals."""
        if back is None:
            back = shade(color, 0.93) if plane == 'front' else color
        a = AXIS[plane]
        pos = [lift(plane, u, v, at + thick / 2) for u, v in pts]
        neg = [lift(plane, u, v, at - thick / 2) for u, v in pts]
        self.face(pos, color, a)
        self.face(neg, back, tuple(-c for c in a))
        area = sum(u0 * v1 - u1 * v0 for (u0, v0), (u1, v1) in zip(pts, pts[1:] + pts[:1]))
        for j in range(len(pts)):
            k = (j + 1) % len(pts)
            (u0, v0), (u1, v1) = pts[j], pts[k]
            nu, nv = (v1 - v0, u0 - u1) if area > 0 else (v0 - v1, u1 - u0)
            o = lift(plane, nu, nv, 0)
            self.face([pos[j], pos[k], neg[k], neg[j]], edge, o)

    def rect(self, plane, u0, u1, v0, v1, at, thick, color, **kw):
        self.card(plane, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], at, thick, color, **kw)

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


# ---------------------------------------------------------------------------
# Modular Song Cut-Paper Builders
# ---------------------------------------------------------------------------

def add_torso(body, cfg):
    """Build multi-layered curved cut-paper robe/tunic/skirt, collar, and waist sash."""
    style = cfg['garment']
    robe = cfg['robe']
    trim = cfg.get('trim', INK)
    sash = cfg.get('sash', shade(robe, 0.55))
    inner = cfg.get('inner', CREAM_INNER)
    skirt = cfg.get('skirt', robe)
    width_k = cfg.get('width', 1.0)

    def wx(x):
        return x * width_k

    F, B = 24, -40  # front & back card planes (mm)
    sh_y = 456       # shoulder top
    neck_y = 468     # neck base
    waist_y = 338    # waist sash center

    if style in ('long_robe', 'official_robe', 'kasaya'):
        hem = cfg.get('hem', 124)
        hw = wx(96 if style == 'official_robe' else 90)
        ww = wx(68 if style == 'official_robe' else 62)
        sw = wx(78 if style == 'official_robe' else 74)
        # Front curved A-line robe card
        body.card('front', [
            (-hw, hem), (hw, hem), (hw * 0.86, 225), (ww, waist_y),
            (sw * 0.94, 412), (sw, 444), (wx(52), sh_y), (wx(24), neck_y),
            (-wx(24), neck_y), (-wx(52), sh_y), (-sw, 444), (-sw * 0.94, 412),
            (-ww, waist_y), (-hw * 0.86, 225)
        ], F, 11, robe)
        # Back panel
        body.card('front', [
            (-hw * 0.97, hem), (hw * 0.97, hem), (hw * 0.83, 225), (ww * 0.97, waist_y),
            (sw * 0.90, 412), (sw * 0.96, 442), (wx(46), sh_y), (-wx(46), sh_y),
            (-sw * 0.96, 442), (-sw * 0.90, 412), (-ww * 0.97, waist_y), (-hw * 0.83, 225)
        ], B, 11, shade(robe, 0.94))
        # Side profile card through center (gives sculptural 3D volume from all angles)
        stoop = cfg.get('stoop', 0)
        side_edge = shade(robe, 1.12)
        body.card('side', [
            (32, hem), (29, 230), (29, waist_y), (32 + stoop, 410), (29 + stoop, 444),
            (20 + stoop, neck_y), (-14 + stoop, neck_y + 2), (-36 + stoop, 454),
            (-50 + stoop, 418), (-52, waist_y), (-55, 225), (-62, hem)
        ], 0, 8, robe, edge=side_edge)

        # Hem & optional Song scholar knee-seam (lan 襕)
        bands = [(hem, hem + 11)]
        if cfg.get('lan_seam'):
            bands.append((hem + 48, hem + 56))
        for y0, y1 in bands:
            t0 = (y0 - hem) / (waist_y - hem)
            t1 = (y1 - hem) / (waist_y - hem)
            x0 = hw + (ww - hw) * t0
            x1 = hw + (ww - hw) * t1
            body.card('front', [(-x0, y0), (x0, y0), (x1, y1), (-x1, y1)], F, 15, trim)
            body.card('front', [(-x0 * 0.97, y0), (x0 * 0.97, y0), (x1 * 0.97, y1), (-x1 * 0.97, y1)], B, 15, trim)
            body.card('side', [(33 - 4 * t0, y0), (-62 + 10 * t0, y0),
                               (-62 + 10 * t1, y1), (33 - 4 * t1, y1)], 0, 12, trim, edge=trim)

        # Kasaya diagonal monastic wrap for monk_robe
        if style == 'kasaya':
            kasaya = cfg.get('kasaya', '9e7346')
            body.card('front', [
                (wx(52), sh_y - 2), (wx(16), neck_y - 2), (-wx(66), 342),
                (-wx(78), 260), (-wx(14), 255), (wx(62), 388)
            ], F + 7.5, 4, kasaya)
            body.card('front', [
                (-wx(50), sh_y - 4), (-wx(16), sh_y - 4), (wx(64), 345),
                (wx(68), 270), (wx(10), 270), (-wx(54), 390)
            ], B - 7.5, 4, shade(kasaya, 0.92))
            # Prayer beads around neck
            for i in range(7):
                ang = -0.75 + i * 0.25
                bx = 30 * math.sin(ang)
                by = 432 - 22 * math.cos(ang)
                body.card('front', octagon(bx, by, 5.5, 5.5, 6), F + 10.5, 2.5, WOOD_DARK, edge=WOOD_DARK)

    elif style == 'short_tunic':
        hem = cfg.get('hem', 238)
        hw = wx(78)
        ww = wx(62)
        sw = wx(74)
        body.card('front', [
            (-hw, hem), (hw, hem), (ww, waist_y), (sw * 0.95, 412), (sw, 444),
            (wx(52), sh_y), (wx(24), neck_y), (-wx(24), neck_y), (-wx(52), sh_y),
            (-sw, 444), (-sw * 0.95, 412), (-ww, waist_y)
        ], F, 11, robe)
        body.card('front', [
            (-hw * 0.96, hem), (hw * 0.96, hem), (ww * 0.96, waist_y), (sw * 0.92, 412),
            (sw * 0.96, 442), (wx(46), sh_y), (-wx(46), sh_y), (-sw * 0.96, 442),
            (-sw * 0.92, 412), (-ww * 0.96, waist_y)
        ], B, 11, shade(robe, 0.94))
        # Keep the centre rib inside the front sheet, clear of the lapel.
        body.card('side', [
            (27, hem), (27, waist_y), (27, 410), (27, 444), (20, neck_y),
            (-14, neck_y + 2), (-36, 452), (-49, 416), (-50, waist_y), (-53, hem)
        ], 0, 8, robe, edge=shade(robe, 1.12))
        body.card('front', [(-hw, hem), (hw, hem), (hw - 4, hem + 9), (-hw + 4, hem + 9)], F, 14, trim)

        # Waiter apron + shoulder towel
        if cfg.get('apron'):
            apron_col = cfg['apron']
            body.card('front', [
                (-wx(56), 152), (wx(56), 152), (wx(48), waist_y - 4), (-wx(48), waist_y - 4)
            ], F + 7.5, 4, apron_col)
            body.rect('front', -wx(56), wx(56), 152, 162, F + 8.5, 4, shade(apron_col, 0.80))
        if cfg.get('towel'):
            # White/cream tavern towel draped over left shoulder (+x)
            towel = cfg['towel']
            body.card('front', [
                (wx(30), 342), (wx(56), 346), (wx(58), 456), (wx(32), 460)
            ], F + 8.0, 4, towel)
            body.card('front', [
                (wx(30), 355), (wx(56), 358), (wx(58), 456), (wx(32), 458)
            ], B - 7.0, 4, shade(towel, 0.93))
            body.sheet([
                (wx(30), 460, F + 9), (wx(58), 456, F + 9),
                (wx(58), 456, B - 8), (wx(30), 458, B - 8)
            ], towel)

    elif style in ('beizi_skirt', 'ruqun', 'short_jacket_skirt'):
        hem = cfg.get('hem', 84)
        hw = wx(96)
        ww = wx(56)
        sw = wx(66)
        # Flared A-line skirt base
        body.card('front', [
            (-hw, hem), (hw, hem), (hw * 0.82, 210), (ww, waist_y),
            (sw * 0.94, 412), (sw, 442), (wx(46), sh_y - 2), (wx(22), neck_y - 2),
            (-wx(22), neck_y - 2), (-wx(46), sh_y - 2), (-sw, 442), (-sw * 0.94, 412),
            (-ww, waist_y), (-hw * 0.82, 210)
        ], F, 10, skirt)
        body.card('front', [
            (-hw * 0.97, hem), (hw * 0.97, hem), (hw * 0.80, 210), (ww * 0.96, waist_y),
            (sw * 0.90, 412), (sw * 0.95, 440), (wx(42), sh_y - 2), (-wx(42), sh_y - 2),
            (-sw * 0.95, 440), (-sw * 0.90, 412), (-ww * 0.96, waist_y), (-hw * 0.80, 210)
        ], B, 10, shade(skirt, 0.94))
        body.card('side', [
            (32, hem), (30, 220), (28, waist_y), (31, 408), (28, 442),
            (19, neck_y - 2), (-14, neck_y), (-34, 450), (-46, 414),
            (-48, waist_y), (-54, 215), (-60, hem)
        ], 0, 8, skirt, edge=shade(skirt, 1.12))

        if style == 'beizi_skirt':
            # Open-front Song beizi (褙子) long vest framing the cream pleated skirt
            for side_s in (-1, 1):
                body.card('front', [
                    (side_s * wx(24), 138), (side_s * wx(82), 138), (side_s * wx(60), waist_y),
                    (side_s * sw, 442), (side_s * wx(46), sh_y - 2), (side_s * wx(22), neck_y - 2),
                    (side_s * wx(18), waist_y)
                ], F + 6.5, 4, robe)
                # Straight contrasting lapel edge along inner opening
                body.card('front', [
                    (side_s * wx(18), 138), (side_s * wx(26), 138),
                    (side_s * wx(24), neck_y - 2), (side_s * wx(16), neck_y - 2)
                ], F + 9.0, 2.5, trim)
            # Back of beizi
            body.card('front', [
                (-wx(80), 138), (wx(80), 138), (wx(58), waist_y),
                (sw * 0.95, 440), (wx(42), sh_y - 2), (-wx(42), sh_y - 2),
                (-sw * 0.95, 440), (-wx(58), waist_y)
            ], B - 6.5, 4, shade(robe, 0.94))
        elif style == 'ruqun':
            # Upper blouse above chest band (y > 382)
            chest_y = 384
            body.card('front', [
                (-wx(62), chest_y), (wx(62), chest_y), (sw, 442), (wx(46), sh_y - 2),
                (wx(22), neck_y - 2), (-wx(22), neck_y - 2), (-wx(46), sh_y - 2), (-sw, 442)
            ], F + 5.5, 4, robe)
            body.card('front', [
                (-wx(60), chest_y), (wx(60), chest_y), (sw * 0.95, 440), (wx(42), sh_y - 2),
                (-wx(42), sh_y - 2), (-sw * 0.95, 440)
            ], B - 5.5, 4, shade(robe, 0.94))
            # High chest ribbon tie + two graceful hanging ribbons
            body.rect('front', -wx(63), wx(63), chest_y - 7, chest_y + 7, F + 8.5, 4, sash)
            body.rect('front', -wx(61), wx(61), chest_y - 7, chest_y + 7, B - 8.5, 4, sash)
            body.card('front', [(-8, chest_y - 6), (-1, chest_y - 6), (-10, 210), (-18, 214)], F + 9.5, 2.5, sash)
            body.card('front', [(4, chest_y - 6), (11, chest_y - 6), (20, 218), (12, 214)], F + 9.5, 2.5, sash)
            # Flowing silk pibo (披帛) scarf behind shoulders for woman_teal
            if cfg.get('pibo'):
                pibo = cfg['pibo']
                for s in (-1, 1):
                    body.sheet([
                        (s * wx(52), 452, B - 10), (s * wx(68), 446, B - 14),
                        (s * wx(96), 340, -18), (s * wx(88), 210, 12),
                        (s * wx(72), 216, 12), (s * wx(78), 342, -16)
                    ], pibo)
        elif style == 'short_jacket_skirt':
            # Short tea-brown folk jacket ending at hip (y = 280)
            jy = 278
            body.card('front', [
                (-wx(68), jy), (wx(68), jy), (wx(58), waist_y), (sw, 442),
                (wx(46), sh_y - 2), (wx(22), neck_y - 2), (-wx(22), neck_y - 2),
                (-wx(46), sh_y - 2), (-sw, 442), (-wx(58), waist_y)
            ], F + 6.0, 4, robe)
            body.card('front', [
                (-wx(66), jy), (wx(66), jy), (wx(56), waist_y), (sw * 0.95, 440),
                (wx(42), sh_y - 2), (-wx(42), sh_y - 2), (-sw * 0.95, 440), (-wx(56), waist_y)
            ], B - 6.0, 4, shade(robe, 0.94))
            body.rect('front', -wx(68), wx(68), jy, jy + 9, F + 8.5, 3, trim)

        # Subtle vertical skirt pleat lines on front
        pleat_col = shade(skirt, 0.85)
        for px in (-48, -22, 22, 48):
            body.card('front', [
                (wx(px - 2), hem + 12), (wx(px + 2), hem + 12),
                (wx(px * 0.65 + 1.5), waist_y - 20), (wx(px * 0.65 - 1.5), waist_y - 20)
            ], F + 5.8, 1.4, pleat_col, edge=pleat_col)

    # ---- Collar ----
    collar_type = cfg.get('collar', 'crossed')
    if collar_type == 'crossed':
        # Song crossed collar (交领右衽) + white inner collar
        body.card('front', [(-26, neck_y), (-12, neck_y), (6, 428), (-8, 428)], F + 7.2, 2.5, trim)
        body.card('front', [(26, neck_y), (34, neck_y), (11, 434), (3, 434)], F + 7.2, 2.5, inner)
        body.card('front', [(12, neck_y), (27, neck_y), (-40, 368), (-53, 368)], F + 8.5, 3.0, trim)
    elif collar_type == 'taoist':
        # Broad black Daoist crossed lapel
        body.card('front', [(-30, neck_y), (-12, neck_y), (10, 418), (-8, 418)], F + 7.5, 3.0, trim)
        body.card('front', [(10, neck_y), (32, neck_y), (-44, 354), (-62, 354)], F + 9.0, 3.5, trim)
        body.card('front', [(28, neck_y), (36, neck_y), (14, 432), (6, 432)], F + 7.2, 2.0, inner)
    elif collar_type == 'round':
        # Song round-collar official/gentry robe (圆领袍)
        arc = [(26 * math.cos(math.pi + i * math.pi / 8), 462 + 18 * math.sin(math.pi + i * math.pi / 8))
               for i in range(9)]
        body.card('front', band(arc, 9), F + 8.0, 3.0, trim)
        body.card('front', band([(x * 0.85, y + 3) for x, y in arc], 5), F + 7.0, 2.0, inner)
    elif collar_type == 'duijin':
        # Straight center-open collar (对襟)
        body.rect('front', -10, 10, 250, neck_y, F + 7.0, 2.5, inner)
        body.rect('front', -18, -10, 246, neck_y, F + 8.0, 2.5, trim)
        body.rect('front', 10, 18, 246, neck_y, F + 8.0, 2.5, trim)

    # ---- Waist Sash / Belt ----
    if style not in ('ruqun', 'beizi_skirt'):
        belt_h = 18 if cfg.get('wide_sash') else 14
        bw = wx(65 if style != 'official_robe' else 71)
        body.rect('front', -bw, bw, waist_y - belt_h / 2, waist_y + belt_h / 2, F, 18, sash)
        body.rect('front', -bw * 0.97, bw * 0.97, waist_y - belt_h / 2, waist_y + belt_h / 2, B, 18, sash)
        # Bury the crosspiece inside the front strip. Its paper edge used to
        # sit at z=36, exactly on the knot. Inset its top and bottom too.
        side_h = belt_h / 2 - 1
        body.rect('side', -54, F, waist_y - side_h, waist_y + side_h, 0, 18, sash)
        if cfg.get('jade_belt'):
            # Ornate jade/gold belt plaques (玉带)
            plaque_col = cfg.get('plaque_col', JADE)
            for px in (-44, -22, 0, 22, 44):
                body.rect('front', px - 7, px + 7, waist_y - 6, waist_y + 6, F + 10.5, 2.5, plaque_col, edge=GOLD)
        else:
            # Sash knot + hanging tails
            knot_col = cfg.get('knot', CRIMSON if style == 'long_robe' else shade(sash, 1.25))
            body.card('front', octagon(10, waist_y, 8, 8, 6), F + 10, 4, knot_col)
            tail_len = 66 if style in ('long_robe', 'official_robe') else 44
            body.card('front', [(5, waist_y - 6), (13, waist_y - 6), (11, waist_y - tail_len), (3, waist_y - tail_len + 4)],
                      F + 9.5, 2.5, sash)
            body.card('front', [(15, waist_y - 6), (22, waist_y - 6), (27, waist_y - tail_len + 6), (19, waist_y - tail_len + 2)],
                      F + 9.5, 2.5, sash)


def add_head_and_hat(body, cfg):
    """Build neck, sculpted profile + front face, eyes/brows, optional beard, and Song headwear."""
    skin = cfg.get('skin', SKIN_WARM)
    hair_col = cfg.get('hair', HAIR)
    hair_edge = HAIR_EDGE if hair_col == HAIR else shade(hair_col, 1.15)
    stoop = cfg.get('stoop', 0)
    # Optional child head boost (bigger head ratio for cute child silhouette)
    hs = cfg.get('head_scale', 1.0)
    hy0 = 468  # neck base in pattern mm

    def hp(x, y):
        return (x * hs, hy0 + (y - hy0) * hs)

    def hpts(pts):
        return [hp(u, v) for u, v in pts]

    # A folded octagonal shell gives one continuous face in profile and three-quarter view.
    hat = cfg['hat']
    skin_edge = shade(skin, .92)
    body.card('side', hpts([(-16 + stoop, 454), (16 + stoop, 454), (19 + stoop, 492), (-16 + stoop, 492)]),
              0, 37, skin, edge=skin_edge)
    last = None
    for i, (y, w, z, rear) in enumerate([(484, 39, 20, -30), (505, 56, 27, -54),
                                          (542, 62, 27, -67), (579, 62, 27, -68),
                                          (600, 60, 26, -64), (622, 45, 17, -49),
                                          (635, 22, 6, -31)]):
        outline = [(-w*.69,z), (w*.69,z), (w,8), (w,-30),
                   (w*.66,rear), (-w*.66,rear), (-w,-30), (-w,8)]
        row = [(*hp(x,y), (d+stoop)*hs) for x,d in outline]
        if last is None:
            body.sheet(row, skin_edge)
        else:
            for j in range(8):
                k = (j+1)%8
                shaded = i >= 5 or (i >= 2 and 2 <= j <= 6)
                col = hair_col if shaded and hat != 'shaved' else skin
                body.sheet([last[j],last[k],row[k],row[j]],col)
        last = row
    body.sheet(last[::-1], skin if hat=='shaved' else hair_col)
    f_at = (23 + stoop)*hs
    front = (27 + stoop)*hs
    happy = cfg.get('happy', cfg.get('blush') or cfg.get('apron'))
    for s in (-1, 1):
        body.card('side', hpts(octagon(-1 + stoop, 533, 12, 16, 7)), 60*s*hs, 11, skin, edge=skin_edge)
        eye = [(14,544),(19,553),(25,554),(31,547),(25,550),(21,549),(17,543)] if happy else octagon(21,549,5,7,8)
        body.sheet([(*hp(x*s,y),front+1) for x,y in eye], '342725')
        if not happy:
            body.sheet([(*hp(x,y),front+1.7) for x,y in octagon(21*s-1,552,2,2,5)], CORE)
        lift_brow = 5 if happy else 0
        body.sheet([(*hp(x*s,y+lift_brow),front+1) for x,y in
                    [(12,565),(24,569),(33,567),(25,573),(13,570)]],INK)
        if cfg.get('blush'):
            body.sheet([(*hp(x,y),front+1) for x,y in octagon(32*s,531,8,5,8)],'e49b89')
    tip = (0,hp(0,530)[1],front+12)
    for s in (-1,1):
        body.sheet([(0,hp(0,546)[1],front), (*hp(6*s,526),front),tip], skin_edge if s<0 else skin)
    smile = [(0,512),(-14,520),(-6,510),(3,507),(11,512),(14,519)] if happy else [(-11,515),(11,517),(5,512),(-6,512)]
    body.sheet([(*hp(x,y),front+1.3) for x,y in smile], '944c42')

    # Optional beard
    beard = cfg.get('beard')
    if beard:
        bcol = 'eae6dc' if beard == 'white' else HAIR
        bedge = 'd2cdc2' if beard == 'white' else HAIR_EDGE
        if beard == 'white':
            # Flowing silver-white elder beard
            body.card('front', hpts([
                (-36, 514), (-22, 466), (0, 434), (22, 466), (36, 514),
                (20, 504), (0, 508), (-20, 504)
            ]), f_at + 6.0, 4, bcol, back=bcol, edge=bedge)
            body.card('side', hpts([
                (44 + stoop, 514), (50 + stoop, 470), (34 + stoop, 434),
                (14 + stoop, 468), (18 + stoop, 502)
            ]), 0, 16, bcol, edge=bedge)
        elif beard == 'full':
            # Merchant's full dark beard
            body.card('front', hpts([
                (-42, 520), (-34, 480), (0, 462), (34, 480), (42, 520),
                (22, 506), (0, 510), (-22, 506)
            ]), f_at + 5.8, 4, bcol, back=bcol, edge=bedge)
            body.card('side', hpts([
                (45 + stoop, 518), (48 + stoop, 484), (26 + stoop, 462),
                (8 + stoop, 486), (14 + stoop, 506)
            ]), 0, 16, bcol, edge=bedge)
        elif beard == 'goatee':
            # Neat Daoist / monk short beard
            body.card('front', hpts([(-18, 508), (-10, 468), (0, 456), (10, 468), (18, 508)]),
                      f_at + 5.8, 3.5, bcol, back=bcol, edge=bedge)
            body.card('side', hpts([(44 + stoop, 508), (46 + stoop, 474), (32 + stoop, 456), (22 + stoop, 484)]),
                      0, 14, bcol, edge=bedge)

    if hat == 'shaved':
        return

    # ---- Song Headwear Variations ----
    hat_col = cfg.get('hat_col', HAT_BLACK)
    hat_edge = HAT_EDGE if hat_col == HAT_BLACK else shade(hat_col, 1.15)
    hat_band = cfg.get('hat_band', '6c6a66')

    if hat == 'futou_scholar':
        # Song scholar black futou (幞头) with stepped rear crown + short soft wings
        body.card('front', hpts([
            (-64, 596), (-62, 650), (-34, 678), (34, 678), (62, 650), (64, 596)
        ]), 4 + stoop, 18, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (46 + stoop, 596), (40 + stoop, 646), (12 + stoop, 674), (-48 + stoop, 684),
            (-76 + stoop, 658), (-78 + stoop, 594), (-38 + stoop, 588)
        ]), 0, 26, hat_col, edge=hat_edge)
        body.rect('front', -65, 65, 598, 612, 5 + stoop, 21, hat_band, back=hat_band, edge=hat_band)
        for s in (-1, 1):
            body.card('front', hpts([
                (56 * s, 616), (92 * s, 606), (96 * s, 592), (56 * s, 602)
            ]), -20 + stoop, 5, hat_col, back=hat_col, edge=hat_edge)

    elif hat == 'fangjin':
        # Tall folded square scholar cap (东坡巾/方巾)
        body.card('front', hpts([
            (-62, 596), (-66, 684), (-48, 708), (48, 708), (66, 684), (62, 596)
        ]), 4 + stoop, 20, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (48 + stoop, 596), (48 + stoop, 688), (22 + stoop, 710),
            (-52 + stoop, 710), (-68 + stoop, 680), (-66 + stoop, 596)
        ]), 0, 24, hat_col, edge=hat_edge)
        body.rect('front', -64, 64, 600, 616, 6 + stoop, 23, hat_band, back=hat_band, edge=hat_band)
        # Layered fold crease on front
        body.rect('front', -48, 48, 656, 666, 15 + stoop, 3, shade(hat_col, 1.35), edge=hat_edge)

    elif hat == 'felt_hat':
        # Merchant wide-brim black felt hat (大檐毡帽)
        body.card('front', hpts([
            (-64, 604), (-54, 668), (-22, 694), (22, 694), (54, 668), (64, 604)
        ]), 0 + stoop, 24, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (54 + stoop, 604), (42 + stoop, 670), (0 + stoop, 694),
            (-48 + stoop, 676), (-64 + stoop, 604)
        ]), 0, 26, hat_col, edge=hat_edge)
        # Broad circular folded brim (top card)
        brim = octagon(0, stoop - 4, 132, 126, 14)
        body.card('top', brim, 604, 8, hat_col, back=shade(hat_col, 0.8), edge=hat_edge)
        body.rect('front', -66, 66, 608, 622, 2 + stoop, 28, '8f6842', back='8f6842', edge='8f6842')

    elif hat == 'futou_soft':
        # Prosperous merchant's soft drooping-wing futou (软脚幞头)
        body.card('front', hpts([
            (-64, 596), (-60, 658), (-30, 684), (30, 684), (60, 658), (64, 596)
        ]), 4 + stoop, 20, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (46 + stoop, 596), (40 + stoop, 652), (10 + stoop, 680), (-48 + stoop, 686),
            (-76 + stoop, 660), (-74 + stoop, 594)
        ]), 0, 26, hat_col, edge=hat_edge)
        for s in (-1, 1):
            # Soft drooping curved wings
            body.card('front', hpts([
                (54 * s, 624), (86 * s, 610), (106 * s, 574), (92 * s, 566), (72 * s, 596), (52 * s, 608)
            ]), -18 + stoop, 6, hat_col, back=hat_col, edge=hat_edge)

    elif hat == 'futou_official':
        # Iconic Song straight-wing official futou (展脚幞头)
        wing_len = cfg.get('wing_len', 168)
        body.card('front', hpts([
            (-62, 596), (-60, 666), (-36, 694), (36, 694), (60, 666), (62, 596)
        ]), 4 + stoop, 20, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (46 + stoop, 596), (42 + stoop, 658), (18 + stoop, 688), (-46 + stoop, 696),
            (-72 + stoop, 668), (-72 + stoop, 596)
        ]), 0, 26, hat_col, edge=hat_edge)
        # Signature stiff horizontal wings (展脚)
        body.card('front', hpts([
            (-wing_len, 624), (wing_len, 624), (wing_len, 640), (-wing_len, 640)
        ]), -14 + stoop, 6, hat_col, back=hat_col, edge=hat_edge)
        body.rect('front', -63, 63, 598, 610, 5 + stoop, 23, GOLD if wing_len > 150 else hat_band,
                  back=hat_band, edge=hat_band)

    elif hat == 'headcloth':
        # Wrapped cloth head-tie (扎巾) with rear knot & tail
        body.card('front', hpts([
            (-65, 592), (-62, 642), (-30, 664), (30, 664), (62, 642), (65, 592)
        ]), 2 + stoop, 20, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (46 + stoop, 594), (38 + stoop, 640), (0 + stoop, 664), (-56 + stoop, 658),
            (-82 + stoop, 626), (-98 + stoop, 560), (-74 + stoop, 566), (-62 + stoop, 596)
        ]), 0, 26, hat_col, edge=hat_edge)
        body.rect('front', -66, 66, 596, 614, 4 + stoop, 23, shade(hat_col, 1.25), edge=hat_edge)

    elif hat == 'round_cap':
        # Snug Song dome cap (圆顶软帽)
        body.card('front', hpts([
            (-65, 594), (-58, 644), (-26, 668), (26, 668), (58, 644), (65, 594)
        ]), 2 + stoop, 20, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (48 + stoop, 594), (38 + stoop, 644), (0 + stoop, 668),
            (-48 + stoop, 658), (-70 + stoop, 622), (-68 + stoop, 592)
        ]), 0, 26, hat_col, edge=hat_edge)
        body.rect('front', -66, 66, 594, 610, 4 + stoop, 23, hat_band, back=hat_band, edge=hat_band)

    elif hat == 'soft_cap':
        # Elder's draped soft scholar cloth cap (软巾)
        body.card('front', hpts([
            (-64, 596), (-62, 654), (-28, 678), (28, 678), (62, 654), (64, 596)
        ]), 2 + stoop, 20, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (46 + stoop, 596), (38 + stoop, 650), (0 + stoop, 676), (-56 + stoop, 672),
            (-84 + stoop, 630), (-88 + stoop, 568), (-66 + stoop, 574), (-58 + stoop, 600)
        ]), 0, 26, hat_col, edge=hat_edge)

    elif hat == 'kerchief':
        # Folk woman's wrapped headscarf (包头布巾)
        body.card('front', hpts([
            (-66, 588), (-62, 636), (-26, 656), (26, 656), (62, 636), (66, 588),
            (54, 594), (24, 614), (-24, 614), (-54, 594)
        ]), 10 + stoop, 18, hat_col, back=hat_col, edge=shade(hat_col, 0.9))
        body.card('side', hpts([
            (46 + stoop, 594), (34 + stoop, 638), (-4 + stoop, 658), (-56 + stoop, 650),
            (-82 + stoop, 612), (-80 + stoop, 540), (-58 + stoop, 544), (-56 + stoop, 592)
        ]), 0, 28, hat_col, edge=shade(hat_col, 0.9))

    elif hat == 'chignon_high':
        # Song lady high chignon (高髻) + gold hairpin
        body.card('front', hpts(octagon(0, 666, 36, 34, 10)), -6 + stoop, 18, hair_col, back=hair_col, edge=hair_edge)
        body.card('side', hpts(octagon(-6 + stoop, 666, 34, 34, 10)), 0, 18, hair_col, edge=hair_edge)
        body.card('front', hpts([(-64, 664), (64, 664), (64, 673), (-64, 673)]), -6 + stoop, 6, GOLD, back=GOLD, edge=GOLD)
        body.card('front', hpts(octagon(0, 634, 12, 7, 8)), 10 + stoop, 5, CRIMSON, back=CRIMSON, edge=CRIMSON)

    elif hat == 'chignon_twin':
        # Song lady twin-loop chignon (双环髻) + jade hairpin
        for s in (-1, 1):
            body.card('front', hpts(octagon(38 * s, 652, 26, 30, 10)), -6 + stoop, 16, hair_col, back=hair_col, edge=hair_edge)
        body.card('front', hpts(octagon(0, 646, 20, 16, 8)), -6 + stoop, 14, hair_col, back=hair_col, edge=hair_edge)
        body.card('front', hpts([(-56, 648), (56, 648), (56, 655), (-56, 655)]), 4 + stoop, 5, JADE, back=JADE, edge=JADE)

    elif hat == 'child_boy_buns':
        # Child twin topknots (双髻垂髫) with red hair ties
        for s in (-1, 1):
            body.card('front', hpts(octagon(36 * s, 648, 22, 24, 8)), -4, 14, hair_col, back=hair_col, edge=hair_edge)
            body.card('front', hpts([(22 * s, 626), (50 * s, 626), (48 * s, 636), (24 * s, 636)]),
                      4, 8, CRIMSON, back=CRIMSON, edge=CRIMSON)

    elif hat == 'child_girl_buns':
        # Girl twin side buns (双丫髻) with crimson ribbons
        for s in (-1, 1):
            body.card('front', hpts(octagon(56 * s, 626, 22, 22, 8)), -4, 14, hair_col, back=hair_col, edge=hair_edge)
            body.card('front', hpts([(48 * s, 608), (64 * s, 608), (74 * s, 574), (62 * s, 572)]),
                      2, 4, CRIMSON, back=CRIMSON, edge=CRIMSON)

    elif hat == 'headband':
        # Porter wrapped coarse-cloth headband (裹头短巾) + top hair bun
        body.card('front', hpts(octagon(0, 650, 24, 20, 8)), -6, 14, hair_col, back=hair_col, edge=hair_edge)
        body.card('front', hpts([(-66, 588), (66, 588), (66, 616), (-66, 616)]), 25, 24, hat_col, back=hat_col, edge=shade(hat_col, 0.9))
        body.card('side', hpts([(35, 588), (35, 616), (-74, 616), (-74, 588)]), 0, 27, hat_col, edge=shade(hat_col, 0.9))
        # Side knot tail
        body.card('front', hpts([(58, 604), (86, 614), (84, 594), (58, 592)]), 24, 6, hat_col, back=hat_col)

    elif hat in ('douli_wide', 'douli_pointed'):
        # Single-sided folded bamboo conical hat (斗笠) — ZERO reverse duplicate faces!
        r = 176 if hat == 'douli_wide' else 148
        apex_y = 708 if hat == 'douli_wide' else 726
        brim_y = 602 if hat == 'douli_wide' else 606
        cz = stoop - 4
        steps = 12
        for i in range(steps):
            a0 = i * math.tau / steps
            a1 = (i + 1) * math.tau / steps
            col = BAMBOO_LIGHT if i % 2 == 0 else BAMBOO_DARK
            body.sheet([
                (0, apex_y, cz),
                (r * math.sin(a0), brim_y, cz + r * math.cos(a0)),
                (r * math.sin(a1), brim_y, cz + r * math.cos(a1)),
            ], col)
        # Crown cap button
        body.card('front', hpts(octagon(0, apex_y - 4, 14, 10, 6)), cz, 14, WOOD_DARK, back=WOOD_DARK, edge=WOOD_DARK)

    elif hat == 'taoist_crown':
        # Tall Song Daoist hunyuan cap (混元巾/道冠) with jade hairpin
        body.card('front', hpts([
            (-54, 598), (-46, 678), (-28, 704), (28, 704), (46, 678), (54, 598)
        ]), -2 + stoop, 20, hat_col, back=hat_col, edge=hat_edge)
        body.card('side', hpts([
            (40 + stoop, 598), (36 + stoop, 680), (14 + stoop, 704),
            (-42 + stoop, 704), (-58 + stoop, 674), (-58 + stoop, 598)
        ]), 0, 22, hat_col, edge=hat_edge)
        body.card('front', hpts([(-56, 674), (56, 674), (56, 682), (-56, 682)]), -2 + stoop, 5, JADE, back=JADE, edge=JADE)


def add_leg(leg, side_s, cfg):
    """Build tapered trousers/leg-wraps + curved Song cloth shoe/boot."""
    trousers = cfg.get('trousers', 'dfd3ba')
    shoe = cfg.get('shoe', SHOE_DARK)
    x0 = side_s * 48
    # Tapered trouser card (hip y=240 down to ankle y=34)
    leg.card('side', [(-24, 34), (24, 34), (24, 244), (-26, 244)], x0, 14, trousers)
    # Transverse front trouser rib so legs don't vanish head-on
    leg.card('front', [(x0 - 20, 34), (x0 + 20, 34), (x0 + 28, 244), (x0 - 28, 244)], 0, 10, shade(trousers, 0.94))

    # Porter leg-wraps (绑腿)
    if cfg.get('leg_wraps'):
        wrap = cfg['leg_wraps']
        for wy in (54, 88, 122, 156):
            leg.card('side', [(-26, wy), (26, wy + 8), (26, wy + 22), (-26, wy + 14)], x0, 17, wrap, edge=wrap)
            leg.card('front', [(x0 - 20, wy), (x0 + 20, wy + 6), (x0 + 20, wy + 20), (x0 - 20, wy + 14)], 0, 13, wrap, edge=wrap)

    # Curved upturned Song shoe/boot (resting cleanly on y = 0)
    leg.card('side', [
        (-34, 0), (58, 0), (68, 12), (72, 32), (58, 28), (40, 32),
        (16, 40), (-28, 38), (-36, 20)
    ], x0, 17, shoe, edge=shade(shoe, 0.85))


def add_ladle(arm, grip):
    """Carved pear-shaped spoon. Run the handle into the heel, leaving the bowl open."""
    base = Vector(grip)
    along = Vector((-.81, .54, .24)).normalized()
    across = Vector((.48, .45, .75)).cross(along).normalized()
    normal = along.cross(across)
    def point(u, v, w):
        return tuple(base + along*u + across*v + normal*w)

    # A thicker butt and a narrow neck, curved down where it meets the scoop.
    prev = None
    for u, half, depth in [(-29, 5, 0), (-25, 9, 0), (7, 8, 0),
                           (79, 5, -5), (111, 7, -6), (122, 11, -5)]:
        row = [point(u, half*v, depth+w) for v, w in
               [(-1, 2), (-.68, 5), (.68, 5), (1, 2), (1, -3), (-1, -3)]]
        if prev is None:
            arm.sheet(row, WOOD_DARK)
        else:
            for j, color in enumerate(['744123','b67940','d59956','92542e','694124','784826']):
                arm.sheet([prev[j-1], prev[j], row[j], row[j-1]], color)
        prev = row
    arm.sheet(row[::-1], WOOD_DARK)

    # Follow the outside up, turn over the thin lip, then descend into the hollow.
    prev = None
    for radius, depth, color in [(.26,-23,'64391f'), (.68,-17,'884921'),
                                  (.94,-7,'a2612e'), (1,0,'ba793b'),
                                  (.90,0,'efb762'), (.78,-7,'91512a'),
                                  (.53,-14,'774022'), (.25,-17,'67361e')]:
        row = []
        for j in range(16):
            a = j*math.tau/16
            u = math.cos(a)
            row.append(point(156+45*radius*u, 32*radius*math.sin(a)*(1+.18*u), depth))
        if prev is None:
            arm.sheet(row[::-1], color)
        else:
            for j in range(16):
                ink = color
                if radius == .78 and j in (9,10,11,12,13,14):
                    ink = 'cc8846'
                elif 1 <= j <= 6 and depth < 0:
                    ink = shade(color,.81)
                arm.sheet([prev[j-1], prev[j], row[j], row[j-1]], ink)
        prev = row
    arm.sheet(row, '60321d')


def add_carry_arm(arm, cfg, item, x):
    """Cut the sleeve around a bent elbow. The grip centre is shared by hand and prop."""
    style = cfg.get('sleeve', 'medium')
    cloth, trim = cfg.get('sleeve_col', cfg['robe']), cfg.get('trim', INK)
    skin = cfg.get('skin', SKIN_WARM)
    # Side view in (forward, up). Keep loads low, shafts upright and books near the chest.
    carrying = item in ('basket_small','basket_peddler','fish','kettle','lantern','parcel','rope')
    if carrying:
        z, y = 85, 290
    elif item in ('ledger','scroll','hu_tablet'):
        z, y = 120, 355
    elif item == 'bamboo':
        z, y = 113, 463
    elif item == 'ladle':
        z, y = 123, 364
    elif item in ('scull','cane','pennant','umbrella'):
        z, y = 112, 337
    else:
        z, y = 111, 349
    # Keep the elbow tucked to the body. A wide sleeve hangs below the forearm.
    drop = {'fitted': 0, 'medium': 17, 'wide': 46}[style]
    elbow = 335 if y > 300 else 327
    dz, dy = z-5, y-elbow
    length = math.hypot(dz,dy)
    def wrist(back, up):
        return z-(dz*back+dy*up)/length, y+(dz*up-dy*back)/length
    arm.card('side', [(-24, 445),(-8,454),(19,449),(28,425),(29,elbow+32),
                      wrist(42,24),wrist(34,23),wrist(31,-24-drop*.6),
                      (18,elbow-26-drop),(-17,elbow-21-drop),(-30,elbow-4),(-32,393)],
             x, 24, cloth, edge=shade(cloth,.92))
    arm.card('side', [wrist(42,24),wrist(33,23),wrist(30,-24-drop*.6),wrist(40,-24-drop*.6)],
             x, 26, trim, edge=shade(trim,.91))
    arm.card('side', [(29,elbow+32),(12,elbow+14),(31,elbow+24)],
             x, 25, shade(cloth,.84), edge=cloth)
    arm.card('side', [wrist(35,12),wrist(9,13),wrist(5,-10),wrist(35,-11)],
             x, 18, skin, edge=shade(skin,.93))

    # Back of hand, curled fingers and opposing thumb surround the actual shaft.
    def hand(points, depth, thick, ink=skin):
        arm.card('front', [(x+u,y+v) for u,v in points],z+depth,thick,ink,
                 edge=shade(ink,.87))
    hand([(-17,9),(-11,17),(7,17),(16,9),(15,-9),(7,-17),(-10,-16),(-17,-8)],-10,15)
    pinch = item in ('scroll','ledger','hu_tablet')
    if pinch:
        hand([(7,-12),(18,-8),(18,10),(13,15),(7,12)],6,23)
        hand([(16,9),(15,-3),(-3,-2),(-9,3),(-6,9),(8,12)],22 if item=='ledger' else 15,9)
    elif carrying:
        # Knuckles above a hanging loop, fingers closed under the bail.
        hand([(-17,0),(-17,12),(-10,17),(10,16),(16,9),(15,-3)],4,14)
        hand([(-16,7),(-8,10),(11,8),(14,-5),(8,-10),(-9,-11),(-15,-7)],12,9)
        for u in (-7, 1, 8):
            hand([(u,4),(u+2,-9),(u,-9)],17,1,shade(skin,.75))
        hand([(8,13),(15,12),(18,4),(14,-5),(8,-1),(6,5)],12,13)
    else:
        hand([(-17,11),(-10,15),(-7,10),(-7,-14),(-14,-12),(-18,-6)],1,16)
        hand([(-16,10),(-9,13),(7,10),(9,6),(6,2),(8,-2),(5,-6),(5,-11),
              (0,-15),(-12,-14),(-16,-9)],10,11)
        for h in (2,-6):
            hand([(-8,h+1),(6,h),(2,h-1)],16,1,shade(skin,.76))
        hand([(7,14),(14,12),(18,4),(16,-6),(10,-9),(6,-6)],3,18)
        hand([(14,9),(11,15),(-2,17),(-8,13),(-6,8),(5,5),(10,2)],14,9)
    return z, y


def add_trade_prop(arm, gear, x, y, z):
    if gear == 'ladle':
        add_ladle(arm, (x,y,z))
        return
    # The stamped panels were authored with the middle layer at depth 9.
    z -= 9
    def panel(points, color, depth=9, thick=5):
        arm.card('front', [(x+u,y+v) for u,v in points], z+depth, thick, color, edge=shade(color,.85))

    def line(points, color=WOOD_DARK, width=7, depth=9):
        panel(band(points,width),color,depth)

    def disk(a,b,w,h,col,depth=9,thick=5):
        panel(octagon(a,b,w,h,10),col,depth,thick)

    def turned(rows, colors, cx=0, cz=10):
        last = None
        for i,(v,r) in enumerate(rows):
            row = [(x+cx+r*math.sin(k*math.tau/10), y+v,
                    z+cz+r*math.cos(k*math.tau/10)) for k in range(10)]
            if last:
                for j in range(10):
                    arm.sheet([last[j-1],last[j],row[j],row[j-1]],colors[i-1])
            else:
                arm.sheet(row[::-1],colors[0])
            last = row
        arm.sheet(last, colors[-1])

    if gear == 'drum':
        line([(10,-26),(-22,116)],BAMBOO_DARK,10)
        disk(-24,110,48,44,CRIMSON,12,31)
        disk(-24,110,41,37,CREAM_INNER,29)
        disk(-24,110,18,16,CRIMSON,32)
        for s in (-1,1):
            line([(-24+s*44,105),(-24+s*61,72)],INK,3)
            disk(-24+s*61,71,7,7,CRIMSON)
    elif gear == 'pinwheel':
        line([(9,-20),(-38,142)],BAMBOO_LIGHT)
        arm=Piece('child_pinwheel_rotor',arm.obj,(x-42,y+142,z+13),arm.sx,arm.sy)
        for a in range(4):
            def pin(u,v):
                t = math.pi*a/2
                return (-42+u*math.cos(t)-v*math.sin(t),142+u*math.sin(t)+v*math.cos(t))
            panel([pin(0,0),pin(-46,49),pin(-2,70),pin(10,47)], [CRIMSON,JADE,GOLD,'5f7c89'][a],13)
            panel([pin(0,0),pin(-46,49),pin(-10,36)],CREAM_INNER,17)
        disk(-42,142,10,10,GOLD,21)
        arm.finish()
    elif gear == 'ledger':
        panel([(-78,-34),(10,-9),(-3,52),(-91,29)],'3f5966',17,23)
        line([(-71,-26),(-83,27)],CREAM_INNER,4,30)
        panel([(-48,14),(-6,24),(-10,42),(-52,31)],CORE,30)
        for j in range(4):
            line([(-41+j*9,20+j*2),(-43+j*9,28+j*2)],INK,3,34)
    elif gear == 'maul':
        line([(21,-48),(-37,152)],WOOD_DARK,14)
        panel([(-109,146),(5,115),(17,155),(-97,189)],BAMBOO_DARK,9,45)
        line([(-49,127),(-37,169)],WOOD_DARK,22,34)
    elif gear == 'scull':
        line([(21,-156),(-23,383)],BAMBOO_DARK,14)
        panel([(8,-116),(22,-116),(44,-222),(-7,-226)],'8c5832',9,12)
        line([(4,-155),(29,-153)],GOLD,5,18)
    elif gear == 'kettle':
        line([(-49,-48),(-31,-8),(-9,1),(8,1),(22,-12),(21,-48)],INK,7)
        turned([(-117,31),(-104,44),(-70,49),(-44,33),(-38,38),(-25,13),(-17,10)],
               ['557068',JADE,JADE,'395553',JADE,'557068'],-15)
        panel([(-44,-92),(-75,-79),(-100,-38),(-86,-37),(-66,-60),(-42,-65)],JADE,10,13)
    elif gear == 'lantern':
        line([(-33,-35),(-6,3),(3,3),(1,-35)],INK,4)
        turned([(-150,24),(-141,24),(-121,47),(-63,47),(-39,27),(-30,27)],
               [WOOD_DARK,CRIMSON,'df7854',CRIMSON,WOOD_DARK],-19)
        for j in (-1,0,1):
            line([(-19,-148),(-19+j*10,-190)],GOLD,4)
        disk(-19,-93,16,19,GOLD,57)
    elif gear == 'whisk':
        line([(13,-32),(-47,167)],BAMBOO_DARK,10)
        for j in range(5):
            line([(-50,158),(-81+j*3,169),(-98+j*6,132),(-110+j*10,49-j*7)],
                 'cfba93' if j%2 else CREAM_INNER,10,11+j)
        disk(-50,159,10,12,CRIMSON,20)
    elif gear == 'umbrella':
        line([(6,-47),(-11,547)],WOOD_DARK,10)
        turned([(459,178),(468,176),(523,60),(532,12),(548,10)],
               ['875335','c68052','ce9065',WOOD_DARK],-15)
        for j in range(10):
            a = j*math.tau/10
            arm.sheet([(x-15+r*math.sin(a),y+v,z+10+r*math.cos(a))
                       for r,v,a in [(177,468,a-.021),(177,468,a+.021),(61,524,a)]],GOLD)
    elif gear == 'parcel':
        line([(-56,-37),(-10,0),(4,0),(18,-37)],'6c493d',7)
        panel([(-97,-108),(29,-108),(30,-35),(-97,-35)],'92402e',13,78)
        line([(-97,-52),(30,-52)],GOLD,6,55)
        line([(-37,-35),(-37,-108)],CREAM_INNER,9,55)
        for s in (-1,1):
            panel([(-34,-36),(-34+s*35,-30),(-34+s*28,-13)],GOLD,13)
    elif gear == 'rope':
        for i in range(3):
            for j in range(10):
                a = math.tau*j/10
                b = math.tau*(j+1)/10
                panel([(-23+rx*math.sin(t),-63+ry*math.cos(t)) for rx,ry,t in
                       [(48,72,a),(48,72,b),(39,59,b),(39,59,a)]],BAMBOO_DARK if i%2 else BAMBOO_LIGHT,7*i)
        line([(-61,-24),(-73,-104),(-57,-172)],WOOD_DARK,6,19)
        line([(-32,12),(-30,-10)],CRIMSON,14,18)
    elif gear == 'flower':
        for i,(u,v,col) in enumerate([(-68,98,'cf7a7a'),(16,118,GOLD),(-28,158,CRIMSON)]):
            line([(i*6-3,-20),(i*5-2,9),(u,v)],'486648',5,6+i)
            panel([(u*.5,v*.5),(u*.5-34,v*.5+26),(u*.5-11,v*.5+20)],'77976a',14+i)
            for j in range(6):
                disk(u+16*math.cos(j*math.tau/6),v+16*math.sin(j*math.tau/6),11,11,col,15+j)
            disk(u,v,10,10,'efca62',24)
    elif gear == 'scroll':
        panel([(-71,-36),(9,-36),(9,117),(-71,117)],'e3cd97',15,9)
        for j in (-35,117):
            line([(-85,j),(25,j)],WOOD_DARK,12,13)
        for i in range(3):
            for j in range(5-i):
                line([(-9-i*18,96-j*22),(-12-i*18,83-j*22)],INK,5,24)
    elif gear == 'pennant':
        line([(8,-105),(-11,318)],BAMBOO_LIGHT,10)
        panel([(-15,302),(-139,277),(-96,254),(-140,210),(-10,231)],CRIMSON)
        disk(-55,261,20,20,GOLD,15)
        disk(-15,319,11,15,WOOD_DARK)
    elif gear == 'fish':
        for i,u in enumerate([-54,7]):
            line([(0,4),(u,-55)],WOOD_DARK,4)
            panel([(u,-31),(u-25,-68),(u-23,-106),(u,-158),(u-20,-191),(u+22,-184),
                   (u+7,-156),(u+23,-98),(u+18,-60)],['637979','90a099'][i],10,18)
            disk(u-5,-57,5,6,INK,22)
            line([(u-19,-75),(u,-88),(u+18,-75)],CREAM_INNER,4,22)
    else:
        raise ValueError(gear)


def bearer_sleeve(arm, side, cfg):
    """Two bent arms, with the knuckles hooked over the padded transverse yoke."""
    cloth, trim, skin = cfg['robe'], cfg['trim'], cfg['skin']

    def folded_segment(a, b, rings):
        origin, end = Vector(a), Vector(b)
        axis = (end-origin).normalized()
        u = axis.cross(Vector((0, 0, 1))).normalized()
        v = axis.cross(u)
        last = None
        for t, radius, color in rings:
            center = origin.lerp(end, t)
            ring = [tuple(center + radius*(u*math.cos(j*math.pi/3)+v*math.sin(j*math.pi/3)))
                    for j in range(6)]
            if last:
                for j in range(6):
                    arm.sheet([last[j-1], last[j], ring[j], ring[j-1]], color)
            else:
                arm.sheet(ring[::-1], color)
            last = ring
        arm.sheet(last, trim)

    elbow = (side*152, 356, 21)
    folded_segment((side*79, 431, -6), elbow,
                   [(0, 23, cloth), (.7, 29, cloth), (1.12, 23, shade(cloth, .94))])
    folded_segment(elbow, (side*177, 460, -43),
                   [(-.09, 24, cloth), (.4, 28, cloth), (.71, 22, cloth), (.80, 22, trim), (1, 14, skin)])
    # The fingers wrap round a 22 mm wooden crossbar, with a thumb below it.
    arm.card('side', [(-31,452),(-35,475),(-47,488),(-69,488),(-78,480),
                      (-78,463),(-70,463),(-69,479),(-47,479),(-46,454)],
             side*177, 27, skin, edge=shade(skin,.89))
    arm.card('side', [(-37,460),(-55,452),(-65,454),(-62,446),(-41,445)],
             side*166, 10, skin, edge=shade(skin,.91))


def shoulder_pad(body):
    # A rolled cover on the shared sedan's transverse timber. The turned-down ends
    # of the pad sit on the shoulders. The central notch clears the back of the neck.
    body.rect('front', -215, 215, 453, 479, -58, 26, '835236', edge='533528')
    for side in (-1,1):
        body.card('side', [(-74,453),(-69,436),(-18,418),(2,441),(-45,457)],
                  side*78, 47, 'be9968', edge='87603b')
        for x in (126, 136, 201):
            body.rect('front', side*x-3, side*x+3, 451, 481, -58, 29, 'e6c792')


def add_sleeve(arm, side_s, cfg):
    """Build curved Song sleeve (wide / medium / fitted), cuff trim, hand, and optional held prop."""
    sstyle = cfg.get('sleeve', 'medium')
    col = cfg.get('sleeve_col', cfg['robe'])
    trim = cfg.get('trim', INK)
    skin = cfg.get('skin', SKIN_WARM)
    x0 = side_s * 82
    sh_y = 440

    item = 'bamboo' if cfg.get('shoulder_prop')=='pole' else cfg.get('gear') or cfg.get('prop')
    if side_s == -1 and item:
        hand_z, hand_y = add_carry_arm(arm, cfg, item, x0)
    elif sstyle == 'wide':
        # Sweeping wide Song scholar/official/Taoist sleeve
        arm.card('side', [
            (-26, sh_y + 12), (24, sh_y + 12), (38, sh_y - 44), (56, sh_y - 118),
            (62, sh_y - 148), (52, sh_y - 172), (24, sh_y - 184), (-28, sh_y - 180),
            (-48, sh_y - 158), (-48, sh_y - 112), (-36, sh_y - 44)
        ], x0, 13, col)
        arm.card('side', band([
            (62, sh_y - 148), (52, sh_y - 172), (24, sh_y - 184), (-28, sh_y - 180), (-48, sh_y - 158)
        ], 10), x0, 16, trim)
        # Hand peeking from wide cuff
        arm.card('side', [
            (34, sh_y - 168), (52, sh_y - 170), (66, sh_y - 184), (58, sh_y - 196),
            (40, sh_y - 194), (30, sh_y - 182)
        ], x0, 14, skin)
        hand_z, hand_y = 54, sh_y - 184
    elif sstyle == 'medium':
        # Graceful tapered Song sleeve
        arm.card('side', [
            (-24, sh_y + 12), (24, sh_y + 12), (34, sh_y - 48), (44, sh_y - 122),
            (42, sh_y - 154), (16, sh_y - 162), (-22, sh_y - 158), (-34, sh_y - 120), (-30, sh_y - 48)
        ], x0, 13, col)
        arm.card('side', band([(42, sh_y - 154), (16, sh_y - 162), (-22, sh_y - 158)], 9), x0, 16, trim)
        arm.card('side', [
            (16, sh_y - 158), (38, sh_y - 162), (48, sh_y - 178), (36, sh_y - 190),
            (16, sh_y - 186), (10, sh_y - 172)
        ], x0, 14, skin)
        hand_z, hand_y = 36, sh_y - 176
    else:
        # Fitted working sleeve (laborer/porter/waiter/peddler/child)
        arm.card('side', [
            (-22, sh_y + 12), (22, sh_y + 12), (28, sh_y - 52), (34, sh_y - 134),
            (18, sh_y - 148), (-16, sh_y - 148), (-26, sh_y - 124), (-26, sh_y - 52)
        ], x0, 13, col)
        arm.card('side', band([(34, sh_y - 134), (18, sh_y - 148), (-16, sh_y - 148)], 8), x0, 16, trim)
        arm.card('side', [
            (10, sh_y - 146), (30, sh_y - 148), (38, sh_y - 168), (26, sh_y - 180),
            (8, sh_y - 176), (4, sh_y - 160)
        ], x0, 14, skin)
        hand_z, hand_y = 26, sh_y - 166

    if side_s == -1 and cfg.get('gear'):
        add_trade_prop(arm, cfg['gear'], x0, hand_y, hand_z)

    # Optional held prop on RIGHT hand (side_s == -1)
    prop = cfg.get('prop')
    if side_s == -1 and prop:
        if prop == 'folding_fan':
            # The pivot of the pleats sits just above the thumb.
            arm.rect('front',x0-5,x0+5,hand_y-22,hand_y+32,hand_z,8,WOOD_DARK)
            hub = (x0, hand_y+23, hand_z)
            def rib(i):
                a = -.84 + i*.22
                return (x0+95*math.sin(a),hub[1]+97*math.cos(a),hand_z+7*(i%2))
            for i in range(8):
                arm.sheet([hub,rib(i),rib(i+1)],'f5edd8' if i%2==0 else 'd8c598')
            arm.card('front',octagon(x0,hand_y+23,5),hand_z+4,4,BAMBOO_DARK)
        elif prop == 'hu_tablet':
            # Official ivory court tablet (笏板) held upright slightly forward of chest
            arm.card('front', [
                (x0 - 14, hand_y - 23), (x0 + 9, hand_y - 23),
                (x0 + 10, hand_y + 136), (x0 - 10, hand_y + 136)
            ], hand_z + 3, 8, 'f2e8cf', edge=CORE)

        elif prop == 'round_fan':
            arm.rect('front',x0-5,x0+5,hand_y-22,hand_y+58,hand_z,7,WOOD_DARK)
            arm.card('front', octagon(x0,hand_y+89,48,52,12),hand_z,6,
                     'e7d49c',back='dbc484',edge=BAMBOO_DARK)
            arm.rect('front',x0-3,x0+3,hand_y+38,hand_y+94,hand_z+4,3,BAMBOO_DARK)

        elif prop == 'cane':
            # Tall elder bamboo walking cane reaching y = 0
            arm.card('side', [
                (hand_z - 6, 0), (hand_z + 10, 0), (hand_z + 6, hand_y + 23),
                (hand_z + 26, hand_y + 29), (hand_z + 22, hand_y + 39), (hand_z, hand_y + 35),
                (hand_z - 6, hand_y + 27)
            ], x0 - 2, 11, BAMBOO_DARK, edge=WOOD_DARK)

        elif prop in ('basket_small', 'basket_peddler'):
            # Hanging woven bamboo basket (小竹篮 / 货篮)
            w_b = 46 if prop == 'basket_small' else 64
            h_b = 76 if prop == 'basket_small' else 82
            top_y = hand_y - 44
            bot_y = top_y - h_b
            # Handle arch
            arm.card('side', band([
                (hand_z - w_b * 0.7, top_y), (hand_z - w_b * 0.45, hand_y - 6),
                (hand_z, hand_y + 2), (hand_z + w_b * 0.45, hand_y - 6), (hand_z + w_b * 0.7, top_y)
            ], 7), x0 - 6, 7, WOOD_DARK, edge=WOOD_DARK)
            # 6-sided woven basket body (single-sided facets, no coplanar overlap)
            r_top, r_bot = w_b * 0.85, w_b * 0.65
            cx, cz = x0 - 6, hand_z
            for i in range(6):
                a0 = i * math.tau / 6
                a1 = (i + 1) * math.tau / 6
                col_b = BAMBOO_LIGHT if i % 2 == 0 else BAMBOO_DARK
                arm.sheet([
                    (cx + r_bot * math.cos(a0), bot_y, cz + r_bot * math.sin(a0)),
                    (cx + r_bot * math.cos(a1), bot_y, cz + r_bot * math.sin(a1)),
                    (cx + r_top * math.cos(a1), top_y, cz + r_top * math.sin(a1)),
                    (cx + r_top * math.cos(a0), top_y, cz + r_top * math.sin(a0)),
                ], col_b)
            # Rim band + trinkets for peddler
            arm.card('top', octagon(cx, cz, r_top * 0.92, r_top * 0.92, 6), top_y - 4, 6,
                     'a66a42' if prop == 'basket_peddler' else '89653c')
            if prop == 'basket_peddler':
                # Colorful little peddler wares peeking above rim
                for dx, dz, rc, cc in [(-18, -10, 14, CRIMSON), (16, 8, 13, 'e5c46a'), (0, -16, 12, JADE)]:
                    arm.card('side', octagon(cz + dz, top_y + 10, rc, rc, 6), cx + dx, 12, cc)


def add_shoulder_pole(body, cfg):
    """Curved bamboo carrying pole (短扁担) resting across porter's right shoulder."""
    if cfg.get('shoulder_prop') != 'pole':
        return
    px = -87  # clear of the cheek, inside the gripping hand
    py = 466
    # Curved bamboo pole along Z (forward-backward)
    pole_pts = [(-260, py - 18), (-130, py - 4), (0, py + 4), (130, py - 4), (260, py - 18)]
    pole=Piece('porter_pole_bamboo',body.obj,(px,py,0),body.sx,body.sy)
    pole.card('side', band(pole_pts, 18), px, 12, BAMBOO_LIGHT, edge=BAMBOO_DARK)
    pole.finish()
    # Hanging knotted hemp ropes at both ends
    for rz in (-235, 235):
        load=Piece('porter_pole_'+('front' if rz>0 else 'back'),pole.obj,(px,py-16,rz),body.sx,body.sy)
        load.card('side', [(rz - 5, py - 16), (rz + 5, py - 16), (rz + 4, py - 135), (rz - 4, py - 135)],
                  px, 6, WOOD_DARK, edge=WOOD_DARK)
        # Small cargo bundle hanging at each end
        load.card('side', octagon(rz, py - 165, 36, 32, 8), px, 42, 'a68a64', edge=shade('a68a64', 0.88))
        load.rect('side', rz - 38, rz + 38, py - 170, py - 160, px, 46, WOOD_DARK, edge=WOOD_DARK)
        load.finish()


# ---------------------------------------------------------------------------
# 24 Distinct Northern Song Character Definitions
# ---------------------------------------------------------------------------

CHARACTERS = [
    # Row 1: Scholars, Merchants & Officials (1–6)
    dict(id='scholar_blue', garment='long_robe', robe='5b7e82', trim=INK, sash='363234',
         lan_seam=True, collar='crossed', hat='futou_scholar', sleeve='wide', skin=SKIN_FAIR),
    dict(id='scholar_white', garment='long_robe', robe='e2e5df', trim='586f7c', sash='3b3a3e',
         lan_seam=True, collar='crossed', hat='fangjin', hat_col='302e34', sleeve='wide',
         skin=SKIN_FAIR, prop='folding_fan'),
    dict(id='merchant_hat', garment='long_robe', robe='7d563c', trim='c49557', sash='462f22',
         collar='crossed', hat='felt_hat', beard='full', sleeve='medium', skin=SKIN_WARM, width=1.05),
    dict(id='merchant_cap', garment='official_robe', robe='8a443c', trim='4d2b28', sash='3b2a26',
         jade_belt=True, plaque_col=JADE, collar='round', hat='futou_soft', sleeve='wide',
         skin=SKIN_WARM, width=1.10),
    dict(id='official_red', garment='official_robe', robe='a83c32', trim='382422', sash='2e2928',
         jade_belt=True, plaque_col=GOLD, collar='round', hat='futou_official', wing_len=168,
         sleeve='wide', skin=SKIN_FAIR, prop='hu_tablet'),
    dict(id='official_green', garment='official_robe', robe='4f7d68', trim='2e4238', sash='332e2c',
         jade_belt=True, plaque_col=JADE, collar='round', hat='futou_official', wing_len=132,
         sleeve='wide', skin=SKIN_WARM),

    # Row 2: Citizens & Song Women (7–12)
    dict(id='citizen_indigo', garment='short_tunic', robe='3d5473', trim='29384d', sash='594736',
         trousers='c9bfa8', collar='duijin', hat='headcloth', hat_col='48464e', sleeve='fitted',
         skin=SKIN_WARM),
    dict(id='citizen_ochre', garment='long_robe', robe='a16c44', trim='6e492e', sash='4d3626',
         collar='crossed', hat='round_cap', hat_col='3a3432', hat_band='8f7c66', sleeve='medium',
         skin=SKIN_WARM),
    dict(id='citizen_cream', garment='long_robe', robe='e0d5bc', trim='7d6952', sash='75553b',
         collar='crossed', hat='headcloth', hat_col='5a524b', sleeve='medium', skin=SKIN_WARM),
    dict(id='citizen_sage', garment='short_tunic', robe='8ba17a', trim='4e5e44', sash='4a5a42',
         trousers='cfc6b2', collar='crossed', hat='round_cap', hat_col='2f2c2f', hat_band='6f7c66',
         sleeve='fitted', skin=SKIN_WARM),
    dict(id='woman_lotus', garment='beizi_skirt', robe='c89da8', skirt='efe4cf', trim='8d5f6c',
         collar='duijin', hat='chignon_high', sleeve='medium', skin=SKIN_FAIR, blush=True,
         shoe='9e5754', width=0.92),
    dict(id='woman_teal', garment='ruqun', robe='e8cfb8', skirt='5c8f8b', sash='d48c6a',
         pibo='dfa886', trim='4b726f', collar='crossed', hat='chignon_twin', sleeve='medium',
         skin=SKIN_FAIR, blush=True, shoe='6a4946', width=0.92),

    # Row 3: Folk Woman, Elders, Children & Porter (13–18)
    dict(id='woman_ochre', garment='short_jacket_skirt', robe='9b6c4a', skirt='58636d', trim='684730',
         sash='684730', collar='crossed', hat='kerchief', hat_col='d8ccb4', sleeve='medium',
         skin=SKIN_WARM, blush=True, prop='basket_small', width=0.94),
    dict(id='elder_cane', garment='long_robe', robe='5c4638', trim='8c7d6e', sash='3b2f28',
         collar='crossed', hat='soft_cap', hat_col='3d383a', beard='white', sleeve='medium',
         skin=SKIN_ELDER, prop='cane', scale_y=0.915, scale_xy=0.93, stoop=10),
    dict(id='elder_robe', garment='long_robe', robe='6c7f8c', trim='383536', sash='3d3a3c',
         lan_seam=True, collar='crossed', hat='fangjin', hat_col='343238', beard='white',
         sleeve='wide', skin=SKIN_ELDER, scale_y=0.915, scale_xy=0.95),
    dict(id='child_boy', garment='short_tunic', robe='c97848', trim='8f4628', sash='b64438',
         trousers='495f75', collar='crossed', hat='child_boy_buns', sleeve='fitted',
         skin=SKIN_FAIR, blush=True, scale_y=0.61, scale_xy=0.68, head_scale=1.22),
    dict(id='child_girl', garment='ruqun', robe='eed9c5', skirt='d48e82', sash='b5453c',
         trim='a66156', collar='crossed', hat='child_girl_buns', sleeve='fitted',
         skin=SKIN_FAIR, blush=True, scale_y=0.585, scale_xy=0.65, head_scale=1.24),
    dict(id='porter_pole', garment='short_tunic', robe='8f7a64', trim='5d4e3f', sash='4e4238',
         trousers='6e6155', leg_wraps='4a423c', collar='crossed', hat='headband', hat_col='d6cbb6',
         sleeve='fitted', skin=SKIN_TAN, shoulder_prop='pole', width=1.04),

    # Row 4: Laborer, Waiter, Peddler, Monk, Taoist & Fan Stroller (19–24)
    dict(id='laborer_short', garment='short_tunic', robe='9e583b', trim='663724', sash='d9ccb2',
         wide_sash=True, trousers='5a4d42', collar='crossed', hat='headcloth', hat_col='3f3938',
         sleeve='fitted', skin=SKIN_TAN, width=1.04),
    dict(id='waiter_apron', garment='short_tunic', robe='ebe4d4', trim='7c7466', sash='3b4f66',
         apron='445d78', towel='f5efe0', trousers='5c5854', collar='duijin', hat='round_cap',
         hat_col='3f5266', hat_band='869ab0', sleeve='fitted', skin=SKIN_WARM),
    dict(id='peddler_hat', garment='short_tunic', robe='697b74', trim='45524d', sash='5e4530',
         trousers='8c7f6c', collar='crossed', hat='douli_wide', sleeve='fitted',
         skin=SKIN_TAN, prop='basket_peddler'),
    dict(id='monk_robe', garment='kasaya', robe='73685c', kasaya='9e7346', trim='4d443b',
         sash='4d443b', collar='crossed', hat='shaved', beard='goatee', sleeve='wide',
         skin=SKIN_WARM, shoe=SHOE_CLOTH),
    dict(id='taoist_robe', garment='long_robe', robe='5f7278', trim='2f2c2d', sash='2e2c2e',
         collar='taoist', hat='taoist_crown', hat_col='2e2b2f', beard='goatee', sleeve='wide',
         skin=SKIN_FAIR),
    dict(id='fan_stroller', garment='long_robe', robe='8fb0a4', trim='4c665d', sash='556a62',
         collar='crossed', hat='douli_pointed', sleeve='medium', skin=SKIN_FAIR, prop='round_fan'),
]


# Trade costumes share cut patterns. Each hand prop has its own outline and grip.
_PATTERNS = {c['id']: c for c in CHARACTERS}


def worker(role, pattern, gear, **costume):
    return {**_PATTERNS[pattern], 'id': role, 'prop': None, 'gear': gear, **costume}


CHARACTERS.extend([
    worker('child_drum', 'child_boy', 'drum', robe='879991', trim='384f53', sash='dec269'),
    worker('child_pinwheel', 'child_girl', 'pinwheel', skirt='7f9c9a', robe='efd59e'),
    worker('shop_clerk', 'merchant_cap', 'ledger', hat='round_cap', robe='735258'),
    worker('wheelwright', 'laborer_short', 'maul', hat='headband', hat_col='c6b594', apron='705444'),
    worker('boatman', 'peddler_hat', 'scull', robe='92836b', trousers='4f5660', leg_wraps='463c38'),
    worker('tea_server', 'waiter_apron', 'kettle', hat='headcloth', apron='556c55'),
    worker('lamp_bearer', 'citizen_ochre', 'lantern', robe='495968', hat='futou_soft'),
    worker('taoist_whisk', 'taoist_robe', 'whisk', beard='white', robe='8f9276', stoop=5),
    worker('woman_parasol', 'woman_teal', 'umbrella', skirt='76846c', pibo='dd997c'),
    worker('gift_bearer', 'citizen_indigo', 'parcel', robe='946046', hat='headband'),
    worker('boat_tracker', 'laborer_short', 'rope', robe='727568', trim='564f3b', hat='headband'),
    worker('flower_seller', 'woman_ochre', 'flower', robe='7e9492', skirt='905352'),
    worker('cook_ladle', 'waiter_apron', 'ladle', apron='846346', hat='kerchief', hat_col='e0d3b9'),
    worker('scribe_scroll', 'scholar_blue', 'scroll', robe='77725e', hat='fangjin', beard='goatee'),
    worker('standard_bearer', 'citizen_sage', 'pennant', robe='845849', hat='futou_soft'),
    dict(id='sedan_bearer', garment='short_tunic', robe='486365', trim='d5b583',
         sash='763c30', wide_sash=True, trousers='534337', leg_wraps='b6a07b',
         collar='crossed', hat='headband', hat_col='c7a77a', sleeve='fitted',
         skin=SKIN_TAN, width=1.08, shoulder_prop='yoke'),
    worker('fish_seller', 'citizen_indigo', 'fish', apron='71654e', hat='douli_pointed', skin=SKIN_TAN),
])


def build_character(cfg):
    cid = cfg['id']
    sx = cfg.get('scale_xy', 1.0)
    sy = cfg.get('scale_y', 1.0)

    root = group(cid)
    root.location = (0.0, 0.0, 0.0)

    # Body pivoted at hip (y = 240mm * sy)
    body = Piece(f'{cid}_body', root, (0, 240, 0), sx, sy)
    add_torso(body, cfg)
    add_shoulder_pole(body, cfg)
    bearing = cfg.get('shoulder_prop') == 'yoke'
    if bearing:
        shoulder_pad(body)
    body.finish()

    head = Piece(f'{cid}_head', body.obj, (0, 468, 0), sx, sy)
    add_head_and_hat(head, cfg)
    head.finish()

    # Legs pivoted at hip (x = ±48mm * sx, y = 240mm * sy), hanging to y = 0
    for suffix, s in (('l', 1), ('r', -1)):
        leg = Piece(f'{cid}_leg_{suffix}', root, (s * 48, 240, 0), sx, sy)
        add_leg(leg, s, cfg)
        leg.finish()

    # Sleeves parented to body, pivoted at shoulder (x = ±82mm * sx, y = 440mm * sy)
    for suffix, s in (('l', 1), ('r', -1)):
        arm = Piece(f'{cid}_sleeve_{suffix}', body.obj, (s * 82, 440, 0), sx, sy)
        if bearing:
            bearer_sleeve(arm, s, cfg)
        else:
            add_sleeve(arm, s, cfg)
        arm.finish()

    return root


def render_contact_sheet(roots, out_png):
    """Arrange all characters in rows of eight and render a clean Cycles CPU studio contact sheet."""
    cols, rows = 8, math.ceil(len(roots)/8)
    dx, dz = 0.88, 1.05
    for idx, root in enumerate(roots):
        r = idx // cols
        c = idx % cols
        x = (c - (cols - 1) / 2.0) * dx
        # Arrange rows in Blender Y (depth) or Z (height)? Better: staggered shelf risers!
        # Put each row on its own stepped paper shelf so all rows are 100% unobstructed from front-3/4!
        y = r * dz
        z = r * 0.92
        root.location = (x, y, z)
        # Turn slightly 3/4 (+24 deg around Blender Z) so both front face & side depth read clearly
        root.rotation_euler = (0.0, 0.0, math.radians(-24))

    # Add warm paper display shelves & studio backdrop
    backdrop_mat = bpy.data.materials.new('backdrop')
    backdrop_mat.use_nodes = True
    bsdf = backdrop_mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = linear('f4ead6')
    bsdf.inputs['Roughness'].default_value = 0.95

    for r in range(rows):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, r * dz, r * 0.92 - 0.002))
        shelf = bpy.context.active_object
        shelf.scale = (cols * dx + 0.6, 0.72, 1.0)
        shelf.data.materials.append(backdrop_mat)

    # Studio lighting (warm sun + soft sky fill)
    world = bpy.data.worlds.new('StudioWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = linear('efe3cc')
    bg.inputs['Strength'].default_value = 0.85

    sun_data = bpy.data.lights.new('KeySun', type='SUN')
    sun_data.energy = 2.6
    sun_data.angle = math.radians(12)
    sun_obj = bpy.data.objects.new('KeySun', sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-28))

    # Orthographic slightly elevated front camera so all shelves frame cleanly
    cam_data = bpy.data.cameras.new('ContactCam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(8.2, 1.68*rows)
    cam_obj = bpy.data.objects.new('ContactCam', cam_data)
    bpy.context.collection.objects.link(cam_obj)
    center = (rows-1)/2
    target = Vector((0.0, center * dz, center * 0.92 + 0.36))
    cam_obj.location = target + Vector((0.0, -7.5, 1.85))
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1280
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(out_png)
    scene.view_settings.view_transform = 'Standard'
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f'Rendered contact sheet to {out_png}')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_paper_material()

    roots = [build_character(cfg) for cfg in CHARACTERS]
    required = []
    for cfg in CHARACTERS:
        cid = cfg['id']
        required.extend([cid, f'{cid}_head', f'{cid}_body', f'{cid}_leg_l', f'{cid}_leg_r', f'{cid}_sleeve_l', f'{cid}_sleeve_r'])

    export_glb(OUT)
    verify_glb(OUT, required)

    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if '--render' in args:
        out_png = args[args.index('--render') + 1]
        # Re-build cleanly after verify_glb (which resets factory settings)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        setup_paper_material()
        roots = [build_character(cfg) for cfg in CHARACTERS]
        render_contact_sheet(roots, out_png)


if __name__ == '__main__':
    main()
