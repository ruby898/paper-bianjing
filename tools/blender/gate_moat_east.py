"""Chapter 05 Track A (`moat_east`: 05-01 + 05-02 + 05-03) Cut-Paper Assets.

Builds `public/scenes/05-city-gate/moat_east.glb` with 6 museum-grade slotted
cut-paper root groups (Three.js +X east, +Y up, +Z south, resting cleanly on y = 0):
  1. `moat_bridge`        (护城河木梁平桥 + 八字斜撑透空护栏 + 排柱木桩桥墩, deck y = 0.36)
  2. `song_wheelbarrow`   (北宋重载独轮大车 + 16辐大木轮 + 墨纹覆布货堆)
  3. `east_bamboo_stall`  (护城河东岸斜撑方形竹席凉棚 + 摊案食盘 + 货筐 + 双油纸伞)
  4. `moat_north_house_a` (护城河北岸四开间青瓦临水人家 + 半掀布幔 + 矮墙)
  5. `moat_north_house_b` (护城河北岸三开间歇山青瓦院舍 + 木栅围栏)
  6. `se_moat_roof`       (东南角飞檐青瓦大屋顶与连廊一角)

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/gate_moat_east.py
Optional Cycles CPU studio close-up check:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/gate_moat_east.py -- --render /tmp/ch05_moat_east_check.png
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import export_glb, get_paper_mat, group, linear, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/05-city-gate/moat_east.glb'

# ---------------------------------------------------------------------------
# Song Mineral-Ink Cut-Paper Palette (matching vehicles.glb & townsfolk.glb)
# ---------------------------------------------------------------------------
CORE = 'f4e8d1'          # warm rice-paper cut edge
WOOD_DEEP = '452f1d'     # dark aged timber / bridge piles / roof beams
WOOD_DARK = '593d26'     # railing posts / wheel felloes / columns
WOOD_MID = '755336'      # deck planks / beams / counter frame
WOOD_WARM = '8f6a46'     # warm sunlit timber planks / slats
WOOD_LIGHT = 'ad885c'    # bamboo poles / light wood slats
IRON_DARK = '342b25'     # iron tire band / fittings
ROPE_HEMP = 'bfa47a'     # rope lashings / baskets

BAMBOO_MAT = 'ccb07c'    # woven bamboo canopy mat
BAMBOO_WEAVE = '8d6f44'  # bamboo mat lattice ribs
UMBRELLA_A = 'b5905a'    # warm oiled-paper umbrella 1
UMBRELLA_B = 'a47f4d'    # warm oiled-paper umbrella 2
UMBRELLA_RIB = '5c4128'  # bamboo umbrella ribs

PLASTER_WARM = 'e2d5b8'  # Song lime-plaster wall
PLASTER_SHADE = 'cbbba0' # shaded plaster / plinth
STONE_BASE = '9e9482'    # dressed stone plinth
TILE_DARK = '494e54'     # Song grey clay roof tile
TILE_MID = '5b6168'      # sunlit grey tile
TILE_RIDGE = '3b3f45'    # roof ridge beam & finials
AWNING_CLOTH = 'c8b796'  # draped linen curtain / cloth
CLOTH_INK = '544b42'     # Song ink pattern on wheelbarrow cover
CLOTH_CREAM = 'd6c7a8'   # wheelbarrow cloth cover base
CLAY_JAR = '7d5439'      # terracotta jars / bowls
CAKE_GOLD = 'd8b574'     # round Song flatbreads / snacks
BASKET_TAN = 'b99662'    # woven bamboo baskets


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
# Coordinate & Slotted Cut-Paper Geometry Engine (Three.js +X east, +Y up, +Z south)
# ---------------------------------------------------------------------------
AXIS = {'side': (0, 0, 1), 'front': (1, 0, 0), 'top': (0, 1, 0)}


def to_bl(p):
    """Three.js (x, y_up, z_south) -> Blender (x, -z_south, y_up)."""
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
    """Slotted cut-paper mesh builder in Three.js world units."""

    def __init__(self, name, parent_obj=None, pivot=(0.0, 0.0, 0.0)):
        self.pivot = tuple(pivot)
        self.origin_bl = to_bl(self.pivot)
        mesh = bpy.data.meshes.new(name)
        self.obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(self.obj)
        if parent_obj is not None:
            self.obj.parent = parent_obj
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

    def box(self, x0, x1, y0, y1, z0, z1, color, top=None, bottom=None, end=None):
        c_top = top or shade(color, 1.07)
        c_bot = bottom or shade(color, 0.80)
        c_end = end or shade(color, 0.91)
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
        side_cols = [shade(color, 0.82), color, shade(color, 1.07), shade(color, 0.93)]
        for i in range(4):
            j = (i + 1) % 4
            quad = [tuple(r0[i]), tuple(r1[i]), tuple(r1[j]), tuple(r0[j])]
            mid = (r0[i] + r0[j] + r1[i] + r1[j]) * 0.25 - (a + b) * 0.5
            self.face(quad, side_cols[i], tuple(mid))
        if cap:
            self.face([tuple(v) for v in r0], shade(color, 0.88), tuple(-t))
            self.face([tuple(v) for v in r1], shade(color, 0.88), tuple(t))

    def slab(self, p00, p10, p11, p01, thick, color, top_col=None, edge=CORE, top_aligned=False):
        """Thickened arbitrary quad slab (e.g. pitched roof slope or tilted bamboo canopy)."""
        v00, v10, v11, v01 = Vector(p00), Vector(p10), Vector(p11), Vector(p01)
        n = (v10 - v00).cross(v01 - v00)
        if n.length < 1e-6:
            return
        n.normalize()
        if n.y < 0:
            n = -n
        # Bridge planks use their walking surface as the datum. Extrude vertically
        # below the four corners so adjacent slope segments meet without gaps.
        off = (Vector((0,1,0)) if top_aligned else n) * (thick * 0.5)
        if top_aligned:
            v00, v10, v11, v01 = (v-off for v in (v00,v10,v11,v01))
        top = [tuple(v + off) for v in (v00, v10, v11, v01)]
        bot = [tuple(v - off) for v in (v00, v10, v11, v01)]
        self.face(top, top_col or color, tuple(n))
        self.face(bot, shade(color, 0.80), tuple(-n))
        for i in range(4):
            j = (i + 1) % 4
            quad = [top[i], top[j], bot[j], bot[i]]
            c_mid = (Vector(top[i]) + Vector(top[j]) + Vector(bot[i]) + Vector(bot[j])) * 0.25
            center = (v00 + v10 + v11 + v01) * 0.25
            self.face(quad, edge, tuple(c_mid - center))

    def cylinder_y(self, cx, cz, y0, y1, r0, r1, color, sides=12, cap_top=True, cap_bot=True):
        bot = [(cx + r0 * math.cos(i * math.tau / sides), y0, cz + r0 * math.sin(i * math.tau / sides)) for i in range(sides)]
        top = [(cx + r1 * math.cos(i * math.tau / sides), y1, cz + r1 * math.sin(i * math.tau / sides)) for i in range(sides)]
        for i in range(sides):
            j = (i + 1) % sides
            ang = (i + 0.5) * math.tau / sides
            col = shade(color, 1.05 if math.cos(ang) > 0 else 0.91)
            self.face([bot[i], bot[j], top[j], top[i]], col, (math.cos(ang), 0.0, math.sin(ang)))
        if cap_top:
            self.face(top, shade(color, 1.08), (0, 1, 0))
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


# ===========================================================================
# 1. `moat_bridge` — Flat Timber Moat Bridge (护城河木梁平桥, deck top y = 0.36)
# ===========================================================================
def build_moat_bridge():
    root = group('moat_bridge')
    p = Piece('moat_bridge_mesh', root)

    deck_y = 0.36
    flat_half_x = 2.00
    ramp_end_x = 2.65
    half_z = 1.48
    rail_z = 1.41

    # 1a. Planked timber deck (individual planks across X so plank seams read crisply)
    n_planks = 24
    pw = (2.0 * flat_half_x) / n_planks
    for i in range(n_planks):
        x0 = -flat_half_x + i * pw + 0.005
        x1 = -flat_half_x + (i + 1) * pw - 0.005
        col = WOOD_WARM if i % 2 == 0 else shade(WOOD_WARM, 0.94)
        p.box(x0, x1, deck_y - 0.065, deck_y, -half_z + 0.04, half_z - 0.04, col, top=col, bottom=WOOD_DEEP)

        for z in (-.86,.86):
            p.cylinder_y((x0+x1)*.5, z, deck_y, deck_y+.004, .017, .013, WOOD_DEEP,
                         sides=6, cap_bot=False)
        if i%3 == 1:
            z = (1 if i%2 else -1)*1.37
            p.face([(x0+.064, deck_y+.002, z), (x0+.078, deck_y+.002, z),
                    (x0+.078, deck_y+.002, z*.78)], WOOD_DARK, (0,1,0))

    # 1b. Heavy longitudinal edge fascia beams (桥沿大木) & 3 under-deck stringers (纵梁)
    for sz in (-1, 1):
        z_out = sz * half_z
        z_in = sz * (half_z - 0.11)
        z0, z1 = min(z_in, z_out), max(z_in, z_out)
        p.box(-flat_half_x - 0.06, flat_half_x + 0.06, deck_y - 0.16, deck_y + 0.012, z0, z1, WOOD_DARK, top=WOOD_MID)
        # Decorative timber beam dentils / corbel ends protruding slightly
        for bx in (-1.28, 0.0, 1.28):
            p.box(bx - 0.07, bx + 0.07, deck_y - 0.18, deck_y - 0.09, z0 - 0.02, z1 + 0.02, WOOD_DEEP)
    for sz in (-0.86, 0.0, 0.86):
        p.box(-flat_half_x - 0.15, flat_half_x + 0.15, deck_y - 0.17, deck_y - 0.065, sz - 0.065, sz + 0.065, WOOD_DEEP)

    # 1c. Same eight segments and x stations as moatBridgeDeckY / pickElevatedRay.
    ramp_steps = 8
    for side in (-1, 1):
        for s in range(ramp_steps):
            t0 = s / ramp_steps
            t1 = (s + 1) / ramp_steps
            rx0 = side * (flat_half_x + t0 * (ramp_end_x - flat_half_x))
            rx1 = side * (flat_half_x + t1 * (ramp_end_x - flat_half_x))
            y0 = deck_y * (1.0 - t0 * t0 * (3 - 2 * t0)) + 0.012 * (t0 * t0 * (3 - 2 * t0))
            y1 = deck_y * (1.0 - t1 * t1 * (3 - 2 * t1)) + 0.012 * (t1 * t1 * (3 - 2 * t1))
            col = WOOD_WARM if s % 2 == 0 else shade(WOOD_WARM, 0.93)
            p.slab(
                (rx0, y0, -half_z + 0.05),
                (rx1, y1, -half_z + 0.05),
                (rx1, y1, half_z - 0.05),
                (rx0, y0, half_z - 0.05),
                0.055,
                col,
                top_col=col,
                edge=WOOD_DARK,
                top_aligned=True,
            )
            for sz in (-1,1):
                z = sz*(half_z-.04)
                p.beam((rx0,y0-.024,z),(rx1,y1-.024,z),.085,.085,WOOD_DARK)
                p.beam((rx0,y0-.078,sz*.86),(rx1,y1-.078,sz*.86),.10,.07,WOOD_DEEP)

    # 1d. Timber trestle piers (排柱木桩桥墩) descending below y=0 into moat water
    for px in (-1.28, 1.28):
        # 4 sturdy vertical timber piles per trestle bent
        for pz in (-1.24, -0.42, 0.42, 1.24):
            p.cylinder_y(px, pz, -0.36, deck_y - 0.13, 0.082, 0.074, WOOD_DEEP, sides=8, cap_top=True, cap_bot=False)
            for y in (.104, .125):
                p.cylinder_y(px,pz,y,y+.014,.083,.083,ROPE_HEMP,sides=8)
        # Transverse cap beam (盖梁) & lower cross-tie beam (横联系梁)
        p.box(px - 0.09, px + 0.09, deck_y - 0.22, deck_y - 0.12, -half_z - 0.08, half_z + 0.08, WOOD_DARK)
        p.box(px - 0.06, px + 0.06, -0.05, 0.04, -half_z - 0.04, half_z + 0.04, WOOD_DEEP)
        # Diagonal X-braces between outer & inner piles
        p.beam((px, -0.04, -1.24), (px, deck_y - 0.20, -0.42), 0.055, 0.055, WOOD_MID)
        p.beam((px, -0.04, 1.24), (px, deck_y - 0.20, 0.42), 0.055, 0.055, WOOD_MID)
        p.beam((px, -0.04, -0.42), (px, deck_y - 0.20, 0.42), 0.055, 0.055, WOOD_MID)
        p.beam((px, -0.04, 0.42), (px, deck_y - 0.20, -0.42), 0.055, 0.055, WOOD_MID)

    # Bank abutment sill beams & short piles at ±1.92
    for px in (-1.92, 1.92):
        for pz in (-1.20, 0.0, 1.20):
            p.cylinder_y(px, pz, -0.32, deck_y - 0.14, 0.072, 0.068, WOOD_DEEP, sides=8, cap_top=True, cap_bot=False)
        p.box(px - 0.08, px + 0.08, deck_y - 0.20, deck_y - 0.12, -half_z, half_z, WOOD_DARK)

    # 1e. Openwork north & south timber railings (南北透空木护栏 + 八字斜撑木架, waist-high ~0.38u above deck)
    post_xs = [-1.96, -1.31, -0.65, 0.0, 0.65, 1.31, 1.96]
    for sz in (-1, 1):
        rz = sz * rail_z
        # Upper handrail (上扶手, y=0.71..0.76 -> waist/elbow height of Song townsfolk) & lower sill (下枋)
        p.box(-2.04, 2.04, 0.71, 0.76, rz - 0.044, rz + 0.044, WOOD_DARK, top=WOOD_WARM)
        p.box(-2.02, 2.02, 0.37, 0.42, rz - 0.034, rz + 0.034, WOOD_DARK)
        # 3 crisp horizontal openwork lattice slats (横条格栅) matching 05-03-moat-bridge-crowd.png
        for ly in (0.48, 0.56, 0.64):
            p.box(-1.98, 1.98, ly - 0.014, ly + 0.014, rz - 0.015, rz + 0.015, WOOD_MID)
        # Carved newel posts (方头望柱 + 柱头宝顶)
        for px in post_xs:
            p.box(px - 0.042, px + 0.042, 0.36, 0.78, rz - 0.042, rz + 0.042, WOOD_DARK)
            # Collar & lotus-bud finial cap
            p.box(px - 0.052, px + 0.052, 0.76, 0.79, rz - 0.052, rz + 0.052, WOOD_MID)
            p.cylinder_y(px,rz,.79,.828,.033,.044,WOOD_WARM,sides=8)
            p.cylinder_y(px,rz,.828,.864,.044,.012,WOOD_LIGHT,sides=8)
            # Signature Song exterior A-frame diagonal brace struts (八字斜撑) on each post!
            p.beam((px, 0.72, rz + sz * 0.03), (px - 0.13, 0.38, rz + sz * 0.075), 0.030, 0.030, WOOD_MID)
            p.beam((px, 0.72, rz + sz * 0.03), (px + 0.13, 0.38, rz + sz * 0.075), 0.030, 0.030, WOOD_MID)

        # Sloped wing railings down the east & west ramps
        for side in (-1, 1):
            p.beam((side * 1.96, 0.73, rz), (side * 2.46, 0.36, rz), 0.064, 0.052, WOOD_DARK)
            p.beam((side * 1.96, 0.54, rz), (side * 2.46, 0.20, rz), 0.036, 0.028, WOOD_MID)
            # Terminal ramp post
            ex = side * 2.46
            p.box(ex - 0.038, ex + 0.038, 0.04, 0.39, rz - 0.038, rz + 0.038, WOOD_DARK)
            p.box(ex - 0.046, ex + 0.046, 0.39, 0.425, rz - 0.046, rz + 0.046, WOOD_WARM)

    p.finish()
    return root


# ===========================================================================
# 2. `song_wheelbarrow` — Northern Song Heavy Wheelbarrow (北宋独轮大车)
# ===========================================================================
def build_song_wheelbarrow():
    root = group('song_wheelbarrow')
    p = Piece('song_wheelbarrow_mesh', root)

    # 2a. Large spoked central wheel (r = 0.42, 16 spokes + iron tire)
    wheel_r = 0.42
    cy = wheel_r + 0.010
    n_spokes = 16
    # Hub
    for seg in range(10):
        a0 = seg * math.tau / 10
        a1 = (seg + 1) * math.tau / 10
        r_h = 0.075
        p.beam(
            (r_h * math.cos(a0), cy + r_h * math.sin(a0), -0.055),
            (r_h * math.cos(a0), cy + r_h * math.sin(a0), 0.055),
            0.048, 0.048, WOOD_DEEP,
        )
    p.box(-0.06, 0.06, cy - 0.06, cy + 0.06, -0.075, 0.075, WOOD_DARK)
    # Spokes + wooden felloe rim + iron tire band
    for i in range(n_spokes):
        a0 = i * math.tau / n_spokes
        a1 = (i + 1) * math.tau / n_spokes
        p.beam((0.0, cy, 0.0), ((wheel_r - 0.045) * math.cos(a0), cy + (wheel_r - 0.045) * math.sin(a0), 0.0), 0.024, 0.024, WOOD_WARM)
        # Felloe wooden rim segment
        r_mid = wheel_r - 0.032
        p.beam(
            (r_mid * math.cos(a0), cy + r_mid * math.sin(a0), 0.0),
            (r_mid * math.cos(a1), cy + r_mid * math.sin(a1), 0.0),
            0.052, 0.048, WOOD_MID,
        )
        # Outer dark iron tire band
        p.beam(
            (wheel_r * math.cos(a0), cy + wheel_r * math.sin(a0), 0.0),
            (wheel_r * math.cos(a1), cy + wheel_r * math.sin(a1), 0.0),
            0.056, 0.020, IRON_DARK,
        )

    # 2b. Twin heavy wooden frame rails, rear handles (-X) & front pull shafts (+X)
    for sz in (-1, 1):
        z_rail = sz * 0.24
        # Main longitudinal chassis rail
        p.beam((-0.62, 0.42, z_rail), (0.64, 0.42, z_rail), 0.055, 0.062, WOOD_DARK)
        # Taper from the broad cargo cradle to two grips a shoulder width apart.
        # The grips at x=-1.11 are level with the labourer's palms at scale .8.
        p.beam((-.60,.42,z_rail), (-1.02,.442,sz*.107), .048,.050,WOOD_MID)
        p.beam((-1.02,.442,sz*.107), (-1.19,.442,sz*.107), .033,.033,WOOD_WARM)
        for x in (-1.17,-1.05):
            p.beam((x-.009,.442,sz*.107), (x+.009,.442,sz*.107), .039,.039,ROPE_HEMP)
        # Front pulling shafts extending toward +X
        p.beam((.60,.42,z_rail), (1.36,.345,sz*.162), .042,.043,WOOD_MID)
        # Harness follows the donkey's shoulder on both sides of the saddle.
        p.beam((1.29,.348,sz*.173), (1.29,.473,sz*.118), .031,.026,WOOD_DEEP)
        p.beam((1.25,.357,sz*.173), (1.29,.485,sz*.118), .016,.020,ROPE_HEMP)
        p.beam((1.29,.35,sz*.165),(1.48,.317,sz*.101),.028,.021,WOOD_DEEP)
        # Side cargo rack ledges (货架边板)
        p.box(-0.46, 0.48, 0.43, 0.47, sz * 0.14 if sz > 0 else -0.38, 0.38 if sz > 0 else -0.14, WOOD_WARM)
        # Side guard rails
        p.beam((-0.44, 0.62, sz * 0.36), (0.46, 0.62, sz * 0.36), 0.030, 0.030, WOOD_MID)
        for ux in (-0.40, 0.0, 0.42):
            p.beam((ux, 0.45, sz * 0.36), (ux, 0.64, sz * 0.36), 0.028, 0.028, WOOD_DARK)
        # Ground-resting prop legs near rear (standing legs)
        p.beam((-0.54, 0.41, z_rail), (-0.60, 0.02, z_rail), 0.042, 0.042, WOOD_DEEP)

    p.beam((1.29,.473,-.118), (1.29,.473,.118),.034,.025,WOOD_DEEP)
    p.beam((1.48,.317,-.101), (1.48,.317,.101),.036,.019,WOOD_MID)
    # Crossbars tying chassis
    for cx in (-0.54, -0.30, 0.30, 0.56):
        p.box(cx - 0.03, cx + 0.03, 0.38, 0.43, -0.30, 0.30, WOOD_DARK)
    # Axle bar
    p.box(-0.035, 0.035, cy - 0.035, cy + 0.035, -0.28, 0.28, IRON_DARK)

    # 2c. High domed Song cargo stack with ink-patterned cloth drape (墨纹覆布货罩)
    # Layered arched slats forming a sculpted rounded bale heap
    arch_slices = [
        (-0.44, 0.31, 0.58),
        (-0.28, 0.35, 0.84),
        (-0.10, 0.37, 0.98),
        ( 0.10, 0.37, 0.99),
        ( 0.28, 0.35, 0.86),
        ( 0.44, 0.31, 0.60),
    ]
    for i in range(len(arch_slices) - 1):
        x0, w0, h0 = arch_slices[i]
        x1, w1, h1 = arch_slices[i + 1]
        # Build arched faceted cover from 5 angular bands
        bands = 5
        for b in range(bands):
            a0 = -math.pi * 0.5 + b * math.pi / bands
            a1 = -math.pi * 0.5 + (b + 1) * math.pi / bands
            p00 = (x0, 0.48 + (h0 - 0.48) * math.cos(a0), w0 * math.sin(a0))
            p01 = (x0, 0.48 + (h0 - 0.48) * math.cos(a1), w0 * math.sin(a1))
            p10 = (x1, 0.48 + (h1 - 0.48) * math.cos(a0), w1 * math.sin(a0))
            p11 = (x1, 0.48 + (h1 - 0.48) * math.cos(a1), w1 * math.sin(a1))
            # Subtle Song ink-mottled cloth pattern
            col = CLOTH_INK if ((i + b) % 3 == 0 and b in (1, 2, 3)) else (CLOTH_CREAM if (i + b) % 2 == 0 else shade(CLOTH_CREAM, 0.92))
            p.slab(p00, p10, p11, p01, 0.025, col, top_col=col, edge=CORE)

    # Close front & rear bale ends
    for sx, bx in ((-1, -0.44), (1, 0.44)):
        p.box(bx - 0.03, bx + 0.03, 0.47, 0.68, -0.29, 0.29, shade(CLOTH_CREAM, 0.88))

    # Hemp rope lashings criss-crossing the draped cargo
    for rx in (-0.22, 0.02, 0.24):
        pts = [
            (rx, 0.48, -0.37),
            (rx, 0.78, -0.32),
            (rx, 1.00, 0.0),
            (rx, 0.78, 0.32),
            (rx, 0.48, 0.37),
        ]
        for k in range(len(pts) - 1):
            p.beam(pts[k], pts[k + 1], 0.022, 0.022, ROPE_HEMP)

    p.finish()
    return root


# ===========================================================================
# 3. `east_bamboo_stall` — Tilted Bamboo Canopy + Counter + Baskets + Twin Umbrellas
# ===========================================================================
def add_paper_umbrella(p, cx, cz, top_y, radius, canopy_col):
    """Build a crisp 14-ribbed Northern Song oiled-paper umbrella."""
    # Turned bamboo pole
    p.cylinder_y(cx, cz, 0.0, top_y + 0.05, 0.030, 0.024, WOOD_DARK, sides=8)
    # Finial cap
    p.cylinder_y(cx, cz, top_y + 0.03, top_y + 0.10, 0.045, 0.015, WOOD_DEEP, sides=8)
    # 14-panel conical umbrella canopy
    n_ribs = 14
    rim_y = top_y - radius * 0.26
    for i in range(n_ribs):
        a0 = i * math.tau / n_ribs
        a1 = (i + 1) * math.tau / n_ribs
        apex = (cx, top_y + 0.03, cz)
        r0 = (cx + radius * math.cos(a0), rim_y, cz + radius * math.sin(a0))
        r1 = (cx + radius * math.cos(a1), rim_y, cz + radius * math.sin(a1))
        col = canopy_col if i % 2 == 0 else shade(canopy_col, 0.94)
        # Upper & lower faces of umbrella wedge
        p.face([apex, r0, r1], col, (math.cos((a0 + a1) * 0.5), 0.75, math.sin((a0 + a1) * 0.5)))
        p.face([apex, r1, r0], shade(col, 0.78), (-math.cos((a0 + a1) * 0.5), -0.75, -math.sin((a0 + a1) * 0.5)))
        # Visible bamboo rib radiating out
        p.beam((cx, top_y + 0.01, cz), (r0[0], rim_y - 0.01, r0[2]), 0.016, 0.014, UMBRELLA_RIB)


def build_east_bamboo_stall():
    root = group('east_bamboo_stall')
    p = Piece('east_bamboo_stall_mesh', root)

    # 3a. Large tilted rectangular woven-bamboo flat canopy (方形竹帘凉棚, west side)
    # Supported on 2 tall bamboo poles & tilted slightly south (+Z) toward the main road
    p.cylinder_y(-1.24, -0.30, 0.0, 1.98, 0.038, 0.030, WOOD_DARK, sides=8)
    p.cylinder_y(-0.22, -0.30, 0.0, 1.98, 0.038, 0.030, WOOD_DARK, sides=8)
    # Diagonal bamboo brace struts supporting the tilted mat
    p.beam((-1.24, 1.38, -0.30), (-1.24, 1.72, 0.22), 0.028, 0.028, WOOD_LIGHT)
    p.beam((-0.22, 1.38, -0.30), (-0.22, 1.72, 0.22), 0.028, 0.028, WOOD_LIGHT)

    # Tilted rectangular bamboo mat panel: x in [-1.42, -0.08], z in [-0.55, +0.42], y from 2.15 (back) to 1.62 (front)
    c00 = (-1.42, 2.16, -0.52)
    c10 = (-0.08, 2.16, -0.52)
    c11 = (-0.08, 1.64,  0.40)
    c01 = (-1.42, 1.64,  0.40)
    p.slab(c00, c10, c11, c01, 0.036, BAMBOO_MAT, top_col=BAMBOO_MAT, edge=WOOD_DARK)

    # Crisp woven bamboo grid ribs across the canopy top (井字/方格编织纹)
    for u in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = -1.42 + u * 1.34
        p.beam((x, 2.18, -0.52), (x, 1.66, 0.40), 0.022, 0.018, BAMBOO_WEAVE)
    for v in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = 2.18 + v * (1.66 - 2.18)
        z = -0.52 + v * (0.40 - (-0.52))
        p.beam((-1.42, y, z), (-0.08, y, z), 0.022, 0.018, BAMBOO_WEAVE)

    # 3b. Wooden trestle snack counter (摊案) + stacked Song cakes/bowls/plates
    p.box(-0.42, 1.04, 0.56, 0.63, -0.28, 0.30, WOOD_WARM, top=WOOD_LIGHT)
    # Counter legs & cross-stretchers
    for lx in (-0.36, 0.31, 0.98):
        for lz in (-0.23, 0.25):
            p.box(lx - 0.032, lx + 0.032, 0.0, 0.56, lz - 0.032, lz + 0.032, WOOD_DARK)
    p.box(-0.36, 0.98, 0.16, 0.21, -0.22, -0.18, WOOD_MID)
    p.box(-0.36, 0.98, 0.16, 0.21, 0.18, 0.22, WOOD_MID)
    # Front woven reed apron skirt under the counter
    p.box(-0.34, 0.96, 0.14, 0.55, 0.24, 0.27, BAMBOO_MAT)

    # Round trays of Song flatbreads / snacks & ceramic bowls on counter (matching 05-01!)
    for ix, (tx, tz, tr, col) in enumerate([
        (-0.22,  0.04, 0.12, CAKE_GOLD),
        ( 0.04,  0.06, 0.13, CAKE_GOLD),
        ( 0.30,  0.04, 0.12, CAKE_GOLD),
        ( 0.56,  0.06, 0.13, CAKE_GOLD),
        ( 0.82,  0.04, 0.12, CAKE_GOLD),
        (-0.10, -0.14, 0.09, CLAY_JAR),
        ( 0.18, -0.15, 0.08, CLAY_JAR),
        ( 0.68, -0.14, 0.10, CLAY_JAR),
    ]):
        h = 0.06 if col == CAKE_GOLD else 0.14
        p.cylinder_y(tx, tz, 0.63, 0.63 + h, tr, tr * (0.94 if col == CAKE_GOLD else 0.72), col, sides=10)
        if col == CAKE_GOLD:
            # Small stacked cake layer on top
            p.cylinder_y(tx, tz, 0.69, 0.72, tr * 0.72, tr * 0.68, shade(CAKE_GOLD, 1.06), sides=8)

    # 3c. Woven bamboo cargo baskets (货筐) beside the stall
    for bx, bz, br, bh in [
        (-0.78, 0.12, 0.20, 0.30),
        (-1.12, 0.20, 0.17, 0.26),
        ( 1.24, 0.14, 0.19, 0.28),
    ]:
        p.cylinder_y(bx, bz, 0.0, bh, br * 0.78, br, BASKET_TAN, sides=10)
        # Rim hoop
        p.cylinder_y(bx, bz, bh - 0.03, bh + 0.015, br + 0.012, br + 0.012, WOOD_DARK, sides=10)

    # 3d. Two wide open oiled-paper umbrellas (双油纸伞) flanking the stall!
    add_paper_umbrella(p, 0.32, -0.12, 1.66, 0.78, UMBRELLA_A)
    add_paper_umbrella(p, 1.16, -0.26, 1.88, 0.72, UMBRELLA_B)

    p.finish()
    return root


# ===========================================================================
# 4. `moat_north_house_a` — 4-Bay Song Waterside House + Draped Cloth Awning
# ===========================================================================
def add_gable_roof(p, x0, x1, z_half, eave_y, ridge_y, tile_col=TILE_DARK, overhang_x=0.20, overhang_z=0.22):
    """Build a crisp Northern Song grey-tile gable roof with sculpted tile ribs & ridge beam."""
    rx0, rx1 = x0 - overhang_x, x1 + overhang_x
    rz = z_half + overhang_z
    # Two pitched roof slabs
    p.slab((rx0, eave_y, -rz), (rx1, eave_y, -rz), (rx1, ridge_y, 0.0), (rx0, ridge_y, 0.0), 0.065, tile_col, top_col=tile_col, edge=CORE)
    p.slab((rx0, ridge_y, 0.0), (rx1, ridge_y, 0.0), (rx1, eave_y, rz), (rx0, eave_y, rz), 0.065, shade(tile_col, 1.05), top_col=shade(tile_col, 1.05), edge=CORE)
    # Sculpted tile ribs (瓦垄) running down both slopes
    n_ribs = max(6, int((rx1 - rx0) / 0.28))
    for i in range(n_ribs + 1):
        tx = rx0 + (rx1 - rx0) * (i / n_ribs)
        p.beam((tx, ridge_y + 0.04, 0.0), (tx, eave_y + 0.03, -rz), 0.024, 0.024, shade(tile_col, 0.84))
        p.beam((tx, ridge_y + 0.04, 0.0), (tx, eave_y + 0.03,  rz), 0.024, 0.024, shade(tile_col, 0.88))
    # Main ridge beam (正脊) & subtle upturned end finials
    p.box(rx0 - 0.04, rx1 + 0.04, ridge_y + 0.01, ridge_y + 0.12, -0.06, 0.06, TILE_RIDGE)
    for ex in (rx0 - 0.04, rx1 + 0.04):
        p.box(ex - 0.05, ex + 0.05, ridge_y + 0.08, ridge_y + 0.20, -0.05, 0.05, TILE_RIDGE)
    # Gable barge boards (悬鱼/博风板) & triangular plaster gable walls
    for sx, gx in ((-1, x0), (1, x1)):
        p.beam((gx + sx * overhang_x * 0.8, ridge_y + 0.04, 0.0), (gx + sx * overhang_x * 0.8, eave_y, -rz), 0.045, 0.055, WOOD_DEEP)
        p.beam((gx + sx * overhang_x * 0.8, ridge_y + 0.04, 0.0), (gx + sx * overhang_x * 0.8, eave_y,  rz), 0.045, 0.055, WOOD_DEEP)
        # Triangular plaster gable fill
        p.face(
            [(gx, eave_y - 0.02, -z_half), (gx, eave_y - 0.02, z_half), (gx, ridge_y - 0.02, 0.0)],
            PLASTER_SHADE, (sx, 0, 0),
        )


def build_moat_north_house_a():
    root = group('moat_north_house_a')
    p = Piece('moat_north_house_a_mesh', root)

    hx, hz = 1.90, 0.92
    eave_y, ridge_y = 1.48, 2.38

    # Raised stone/earth plinth
    p.box(-hx - 0.12, hx + 0.12, 0.0, 0.16, -hz - 0.12, hz + 0.26, STONE_BASE, top=PLASTER_SHADE)
    # Main Song plaster walls (4 bays)
    p.box(-hx, hx, 0.16, eave_y, -hz, hz, PLASTER_WARM)

    # Timber columns & lintel beam across the south moat-facing facade
    col_xs = [-1.88, -0.94, 0.0, 0.94, 1.88]
    for cx in col_xs:
        p.box(cx - 0.055, cx + 0.055, 0.16, eave_y + 0.02, hz - 0.04, hz + 0.06, WOOD_DARK)
    p.box(-hx - 0.05, hx + 0.05, eave_y - 0.10, eave_y + 0.02, hz - 0.03, hz + 0.07, WOOD_DARK)

    # Lattice windows (木格窗) in east 2 bays & doorway + draped cloth awning (半掀布幔) in west 2 bays
    for wx in (0.47, 1.41):
        p.box(wx - 0.30, wx + 0.30, 0.68, 1.18, hz - 0.01, hz + 0.04, WOOD_DEEP)
        p.box(wx - 0.25, wx + 0.25, 0.73, 1.13, hz + 0.01, hz + 0.045, CORE)
        for gx in (-0.12, 0.0, 0.12):
            p.box(wx + gx - 0.012, wx + gx + 0.012, 0.72, 1.14, hz + 0.035, hz + 0.055, WOOD_DARK)
        p.box(wx - 0.26, wx + 0.26, 0.91, 0.94, hz + 0.035, hz + 0.055, WOOD_DARK)

    # Open bay shadow & draped linen curtain (半掀布幔 matching 05-02-moat-north-houses.png)
    p.box(-1.68, -0.22, 0.16, 1.28, hz - 0.02, hz + 0.03, WOOD_DEEP)
    p.slab((-1.74, 1.34, hz + 0.06), (-0.18, 1.34, hz + 0.06), (-0.18, 0.88, hz + 0.24), (-1.74, 0.88, hz + 0.24), 0.024, AWNING_CLOTH, top_col=AWNING_CLOTH, edge=CORE)

    # Grey-tile gable roof
    add_gable_roof(p, -hx, hx, hz, eave_y, ridge_y, tile_col=TILE_DARK)

    # Low courtyard wall & wooden fence facing the moat (south side)
    p.box(-hx - 0.20, -0.35, 0.0, 0.56, hz + 0.55, hz + 0.68, PLASTER_SHADE, top=TILE_MID)
    p.box(-hx - 0.22, -0.33, 0.56, 0.63, hz + 0.52, hz + 0.71, TILE_DARK)
    # Wooden picket fence on east half of front yard
    for fx in (0.25, 0.55, 0.85, 1.15, 1.45, 1.75):
        p.box(fx - 0.03, fx + 0.03, 0.0, 0.54, hz + 0.56, hz + 0.62, WOOD_MID)
    p.box(0.20, 1.82, 0.42, 0.47, hz + 0.57, hz + 0.63, WOOD_DARK)
    p.box(0.20, 1.82, 0.18, 0.23, hz + 0.57, hz + 0.63, WOOD_DARK)

    p.finish()
    return root


# ===========================================================================
# 5. `moat_north_house_b` — 3-Bay Song Waterside House + Side Lean-To & Fence
# ===========================================================================
def build_moat_north_house_b():
    root = group('moat_north_house_b')
    p = Piece('moat_north_house_b_mesh', root)

    hx, hz = 1.48, 0.86
    eave_y, ridge_y = 1.36, 2.18

    # Plinth & main plaster volume
    p.box(-hx - 0.10, hx + 0.10, 0.0, 0.14, -hz - 0.10, hz + 0.20, STONE_BASE, top=PLASTER_SHADE)
    p.box(-hx, hx, 0.14, eave_y, -hz, hz, shade(PLASTER_WARM, 0.96))

    # Timber columns & front eaves
    for cx in (-1.45, -0.48, 0.48, 1.45):
        p.box(cx - 0.05, cx + 0.05, 0.14, eave_y + 0.02, hz - 0.03, hz + 0.05, WOOD_DARK)
    p.box(-hx - 0.04, hx + 0.04, eave_y - 0.09, eave_y + 0.02, hz - 0.03, hz + 0.06, WOOD_DARK)

    # Doorway in center bay & 2 lattice windows
    p.box(-0.34, 0.34, 0.14, 1.12, hz - 0.01, hz + 0.04, WOOD_DEEP)
    p.box(-0.28, 0.28, 0.18, 1.06, hz + 0.02, hz + 0.045, WOOD_MID)
    for wx in (-0.96, 0.96):
        p.box(wx - 0.26, wx + 0.26, 0.62, 1.08, hz - 0.01, hz + 0.04, WOOD_DEEP)
        p.box(wx - 0.21, wx + 0.21, 0.67, 1.03, hz + 0.01, hz + 0.045, CORE)
        p.box(wx - 0.012, wx + 0.012, 0.66, 1.04, hz + 0.035, hz + 0.055, WOOD_DARK)
        p.box(wx - 0.22, wx + 0.22, 0.84, 0.87, hz + 0.035, hz + 0.055, WOOD_DARK)

    # Grey-tile roof
    add_gable_roof(p, -hx, hx, hz, eave_y, ridge_y, tile_col=TILE_MID)

    # Side lean-to shed on west end (-X)
    p.box(-hx - 0.72, -hx, 0.0, 0.92, -0.58, 0.58, PLASTER_SHADE)
    p.slab((-hx - 0.82, 0.86, -0.66), (-hx + 0.04, 1.18, -0.66), (-hx + 0.04, 1.18, 0.66), (-hx - 0.82, 0.86, 0.66), 0.055, TILE_DARK, top_col=TILE_DARK, edge=CORE)

    # Front timber fence & jars
    for fx in (-1.30, -0.95, -0.60, 0.60, 0.95, 1.30):
        p.box(fx - 0.028, fx + 0.028, 0.0, 0.48, hz + 0.44, hz + 0.50, WOOD_MID)
    p.box(-1.35, -0.55, 0.36, 0.41, hz + 0.45, hz + 0.51, WOOD_DARK)
    p.box(0.55, 1.35, 0.36, 0.41, hz + 0.45, hz + 0.51, WOOD_DARK)
    p.cylinder_y(0.42, hz + 0.22, 0.0, 0.28, 0.11, 0.08, CLAY_JAR, sides=8)

    p.finish()
    return root


# ===========================================================================
# 6. `se_moat_roof` — SE Corner Upturned Song Roof & Timber Colonnade (东南角飞檐)
# ===========================================================================
def build_se_moat_roof():
    root = group('se_moat_roof')
    p = Piece('se_moat_roof_mesh', root)

    hx, hz = 1.75, 1.10
    eave_y, ridge_y = 1.68, 2.72

    # Base plinth & shaded plaster wall
    p.box(-hx, hx, 0.0, 0.18, -hz, hz, STONE_BASE)
    p.box(-hx + 0.15, hx - 0.05, 0.18, eave_y, -hz + 0.32, hz - 0.05, PLASTER_WARM)

    # Front colonnade gallery (连廊) along the north street-facing side (-Z)
    for cx in (-1.58, -0.54, 0.54, 1.58):
        p.box(cx - 0.065, cx + 0.065, 0.18, eave_y, -hz - 0.04, -hz + 0.09, WOOD_DARK)
        # Bracket corbel under eave (斗拱简化折片)
        p.box(cx - 0.12, cx + 0.12, eave_y - 0.12, eave_y + 0.02, -hz - 0.14, -hz + 0.12, WOOD_DEEP)
    p.box(-hx - 0.06, hx + 0.06, eave_y - 0.11, eave_y + 0.02, -hz - 0.05, -hz + 0.09, WOOD_DARK)

    # Low wooden balustrade along the gallery
    p.box(-1.58, 1.58, 0.52, 0.58, -hz - 0.02, -hz + 0.06, WOOD_MID)
    for bx in (-1.25, -0.90, -0.20, 0.20, 0.90, 1.25):
        p.box(bx - 0.025, bx + 0.025, 0.18, 0.54, -hz - 0.01, -hz + 0.05, WOOD_DARK)

    # Sweeping Song grey-tile hip-and-gable roof with upturned eaves corners (飞檐大屋顶)
    add_gable_roof(p, -hx, hx, hz, eave_y, ridge_y, tile_col=TILE_DARK, overhang_x=0.34, overhang_z=0.36)

    # Upturned corner flying-eave wings (起翘飞檐) at the 4 corners
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx = sx * (hx + 0.32)
            cz = sz * (hz + 0.34)
            p.beam(
                (sx * (hx + 0.08), eave_y + 0.04, sz * (hz + 0.08)),
                (cx + sx * 0.22, eave_y + 0.22, cz + sz * 0.18),
                0.08, 0.06, TILE_RIDGE,
            )

    p.finish()
    return root


# ===========================================================================
# ===========================================================================
# 7. `moat_pine` — Song Dynasty Ink-Paper Pine Tree (透空放射状松针苍松)
# ===========================================================================
def build_moat_pine():
    root = group('moat_pine')
    p = Piece('moat_pine_mesh', root)

    PINE_BARK = '5b412c'
    PINE_BARK_DARK = '3c2a1c'
    PINE_NEEDLE_DARK = '2a3c2a'
    PINE_NEEDLE_MID = '3a4f34'
    PINE_NEEDLE_TIP = '4b613e'

    # Gnarled S-curving Song pine trunk (tapered segments, organic lean)
    p.beam((0.0, 0.0, 0.0), (0.07, 0.65, -0.05), 0.14, 0.14, PINE_BARK)
    p.beam((0.07, 0.63, -0.05), (-0.05, 1.32, 0.06), 0.11, 0.11, PINE_BARK)
    p.beam((-0.05, 1.30, 0.06), (0.05, 1.92, -0.02), 0.08, 0.08, PINE_BARK_DARK)
    p.beam((0.05, 1.88, -0.02), (0.01, 2.28, 0.02), 0.055, 0.055, PINE_BARK_DARK)
    # Subtle gnarled root flares
    for ang in (0.3, 2.1, 3.9, 5.4):
        p.beam((0.0, 0.16, 0.0), (0.17 * math.cos(ang), 0.0, 0.17 * math.sin(ang)), 0.055, 0.05, PINE_BARK_DARK)

    def add_needle_burst(cx, cy, cz, radius, n_rays=14, col=PINE_NEEDLE_MID, tilt=0.0):
        """Open airy radiating Song pine-needle fan (车轮/扇形松针簇) — individual slender needles!"""
        # Small dark twig bud hub at center of burst
        p.box(cx - 0.025, cx + 0.025, cy - 0.018, cy + 0.022, cz - 0.025, cz + 0.025, PINE_BARK_DARK)
        # Ring 1: lower wider radiating needles (gently cupped upward like real Song ink pine fans)
        for i in range(n_rays):
            a = (i / n_rays) * math.tau + tilt
            r_len = radius * (0.86 + 0.18 * math.sin(i * 2.3 + tilt))
            rise = r_len * (0.24 + 0.08 * math.cos(i * 1.7))
            ex = cx + r_len * math.cos(a)
            ey = cy + rise
            ez = cz + r_len * math.sin(a)
            c_n = col if i % 2 == 0 else PINE_NEEDLE_DARK
            p.beam((cx, cy, cz), (ex, ey, ez), 0.018, 0.016, c_n, cap=True)
        # Ring 2: inner higher-pitched radiating needle crown (shorter, lighter tips)
        n_inner = max(8, n_rays - 4)
        for i in range(n_inner):
            a = ((i + 0.5) / n_inner) * math.tau + tilt * 1.3
            r_len = radius * 0.66
            rise = r_len * 0.56
            ex = cx + r_len * math.cos(a)
            ey = cy + rise
            ez = cz + r_len * math.sin(a)
            p.beam((cx, cy + 0.015, cz), (ex, ey, ez), 0.016, 0.015, PINE_NEEDLE_TIP, cap=True)

    # Spreading crooked pine boughs + secondary forks, each ending in open radiating needle bursts!
    bough_specs = [
        # (trunk_pt, mid_pt, [(tip_offset, burst_radius, n_rays, col, tilt), ...])
        ((0.04, 0.96, -0.02), (0.48, 1.10, 0.16), [
            ((0.36, 0.08, 0.16), 0.42, 15, PINE_NEEDLE_DARK, 0.1),
            ((0.18, 0.18, -0.22), 0.36, 13, PINE_NEEDLE_MID, 0.7),
        ]),
        ((0.01, 1.12, 0.02), (-0.52, 1.26, -0.14), [
            ((-0.36, 0.08, -0.14), 0.44, 15, PINE_NEEDLE_MID, 0.4),
            ((-0.14, 0.18, 0.24), 0.36, 13, PINE_NEEDLE_DARK, 1.1),
        ]),
        ((-0.02, 1.38, 0.04), (0.18, 1.54, -0.46), [
            ((0.16, 0.10, -0.30), 0.40, 14, PINE_NEEDLE_DARK, 0.3),
            ((-0.24, 0.14, -0.18), 0.35, 12, PINE_NEEDLE_MID, 0.9),
        ]),
        ((-0.02, 1.52, 0.04), (-0.18, 1.66, 0.44), [
            ((-0.16, 0.10, 0.28), 0.40, 14, PINE_NEEDLE_MID, 0.6),
            ((0.24, 0.14, 0.18), 0.34, 12, PINE_NEEDLE_DARK, 1.3),
        ]),
        ((0.03, 1.78, -0.01), (0.40, 1.94, -0.22), [
            ((0.26, 0.10, -0.14), 0.38, 14, PINE_NEEDLE_MID, 0.2),
            ((0.06, 0.16, 0.22), 0.34, 12, PINE_NEEDLE_TIP, 0.8),
        ]),
        ((0.03, 1.92, 0.00), (-0.36, 2.08, 0.14), [
            ((-0.24, 0.10, 0.10), 0.38, 14, PINE_NEEDLE_MID, 0.5),
            ((-0.04, 0.14, -0.22), 0.34, 12, PINE_NEEDLE_TIP, 1.2),
        ]),
    ]
    for start, mid, forks in bough_specs:
        p.beam(start, mid, 0.052, 0.048, PINE_BARK_DARK)
        for off, rad, nr, col, tilt in forks:
            tip = (mid[0] + off[0], mid[1] + off[1], mid[2] + off[2])
            p.beam(mid, tip, 0.032, 0.030, PINE_BARK_DARK)
            add_needle_burst(tip[0], tip[1], tip[2], rad, n_rays=nr, col=col, tilt=tilt)

    # Crown summit umbrella needle clusters (松顶华盖)
    add_needle_burst(0.01, 2.30, 0.02, 0.44, n_rays=16, col=PINE_NEEDLE_MID, tilt=0.25)
    add_needle_burst(-0.18, 2.18, -0.14, 0.34, n_rays=12, col=PINE_NEEDLE_DARK, tilt=0.85)
    add_needle_burst(0.20, 2.16, 0.14, 0.34, n_rays=12, col=PINE_NEEDLE_MID, tilt=1.45)

    p.finish()
    return root


# ===========================================================================
# Optional Cycles CPU Studio Close-Up Check
# ===========================================================================
def render_studio_check(out_png):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.render.resolution_x = 640
    scene.render.resolution_y = 400
    scene.render.filepath = str(out_png)

    # Warm cream studio background
    world = bpy.data.worlds.new('StudioWorld')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.90, 0.85, 0.74, 1.0)
        bg.inputs['Strength'].default_value = 0.85

    # Arrange hero trio side-by-side for inspection
    by_name = {ob.name: ob for ob in bpy.data.objects}
    by_name['moat_bridge'].location = (0.0, 0.0, 0.0)
    by_name['song_wheelbarrow'].location = (-0.5, 0.0, 0.36)
    by_name['east_bamboo_stall'].location = (3.8, 0.8, 0.0)
    by_name['moat_north_house_a'].location = (1.5, 5.5, 0.0)
    by_name['moat_north_house_b'].location = (-2.6, 5.5, 0.0)
    by_name['se_moat_roof'].location = (5.2, -3.4, 0.0)

    # Sun light
    light_data = bpy.data.lights.new('Sun', type='SUN')
    light_data.energy = 2.8
    light_obj = bpy.data.objects.new('Sun', light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(-38))

    # Camera looking at bridge + wheelbarrow + bamboo stall
    cam_data = bpy.data.cameras.new('CheckCam')
    cam_data.lens = 42
    cam_obj = bpy.data.objects.new('CheckCam', cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (1.4, -7.8, 4.4)
    direction = Vector((1.2, 0.5, 0.7)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    bpy.ops.render.render(write_still=True)
    print(f'Rendered studio check to {out_png}')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_paper_material()

    build_moat_bridge()
    build_song_wheelbarrow()
    build_east_bamboo_stall()
    build_moat_north_house_a()
    build_moat_north_house_b()
    build_se_moat_roof()
    build_moat_pine()

    required = [
        'moat_bridge',
        'song_wheelbarrow',
        'east_bamboo_stall',
        'moat_north_house_a',
        'moat_north_house_b',
        'se_moat_roof',
        'moat_pine',
    ]

    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        out_png = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else '/tmp/ch05_moat_east_check.png'
        render_studio_check(out_png)

    verify_glb(OUT, required)


if __name__ == '__main__':
    main()
