"""Build Chapter 05 Track B (05-04 汴京城门楼与夯土城墙) A-grade cut-paper landmark
asset with Blender in background mode.

Exports to `public/scenes/05-city-gate/city_gate.glb`:
  - city_gate_tower         : Root group at gate passage ground center (0, 0, 0)
    - city_gate_wall        : Battered rammed-earth & brick city wall (z in [-8.6, +8.6],
                              y in [0, 3.15]), square-lintel gate passage (z in [-1.30, +1.30],
                              headroom y in [0, 2.45]), heavy timber lintel & ceiling joists,
                              recessed stone/timber jambs, and iron-studded open gate leaves
    - city_gate_platform    : Two-tier balustraded brick-and-timber platform (y in [3.15, 3.95]),
                              steep central front staircase, and long inner-side horseway ramp
                              descending northward along the west wall face (x < -1.5)
    - city_gate_pavilion    : Single-eave xieshan hip-and-gable 5-bay gate pavilion (y in [3.95, 7.2]),
                              vermilion/dark-brown columns, dense Song dougong bracket sets,
                              true openwork lattice windows, open central doorway with Song war drum
                              on wooden stand, sweeping grey-tile xieshan roof, chiwen & ridge beasts

Local Coordinate Frame (Three.js right-handed):
  - Origin (0, 0, 0) at gate passage ground center
  - +Z : along city wall southward (z in [-8.6, +8.6])
  - +X : east / outer city face (facing moat bridge)
  - -X : west / inner city face (facing inner street & camel caravan)
  - +Y : up

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/gate_tower.py
Optional Cycles CPU close-up check render:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/gate_tower.py -- --render /tmp/ch05_gate_tower_check.png
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import export_glb, get_paper_mat, group, linear, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/05-city-gate/city_gate.glb'

# ---------------------------------------------------------------------------
# Song Mineral-Ink Cut-Paper Palette (faithful to 05-04-city-gate-tower.png)
# ---------------------------------------------------------------------------
CORE = 'f2e5cb'          # warm cream cut-paper edge

# Battered rammed-earth city wall & stone/brick courses
EARTH_MAIN = 'b6986d'    # warm Song rammed-earth ochre-brown
EARTH_LIGHT = 'c4a87e'   # sunlit earth layer
EARTH_DARK = '987c54'    # recessed horizontal tamping course
EARTH_SHADOW = '826846'  # shadowed passage interior earth
PLINTH_STONE = '9b927f'  # stone plinth base
PLINTH_DARK = '7a7262'   # stone plinth mortar / shadow
BRICK_TOP = '8e8676'     # grey-brown brick coping & terrace paving
BRICK_FACE = '837a6a'    # brick masonry face on pedestal & parapet
BRICK_DARK = '645d50'    # recessed brick relief / shadow

# Song architectural timber & vermilion lacquer
WOOD_DARK = '4a3324'     # heavy lintels, ceiling beams, doorframes
WOOD_MID = '6b4932'      # columns, window frames, stair stringers
WOOD_WARM = '875f42'     # dougong brackets, moldings, mullions
WOOD_LIGHT = 'a67e58'    # carved trim highlights
VERMILION = '944633'     # Song muted vermilion balustrades & columns
VERMILION_DARK = '703224'
PLASTER_WARM = 'dfd1ae'  # gable triangle & interior warm plaster
INTERIOR_DARK = '3a2b20' # shadowed pavilion interior depth

# Gate leaves, ironwork & Song war drum
DOOR_PLANK = '553a28'
DOOR_FRAME = '3e2a1d'
IRON_DARK = '2e2724'
DRUM_BODY = '8f3b2a'     # vermilion-lacquered war drum barrel
DRUM_HEAD = 'e5d6b5'     # taut hide drumhead

# Single-eave Xieshan grey-tile roof
TILE_MAIN = '556265'     # cool Song slate-grey tile
TILE_MID = '687679'      # lighter tile slope accent
TILE_DARK = '3d484b'     # tile rib / ridge shadow
RIDGE_GREY = '465155'    # main & hip ridges
RIDGE_BEAST = '343d40'   # chiwen & walking ridge beasts


def shade(h, k=0.90):
    return bytes(max(0, min(255, round(v * k))) for v in bytes.fromhex(h)).hex()


def setup_paper_material():
    mat = get_paper_mat()
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.90
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.06
    vcol = next((n for n in nt.nodes if n.type == 'VERTEX_COLOR'), None)
    if vcol is None:
        vcol = nt.nodes.new('ShaderNodeVertexColor')
    vcol.layer_name = 'ink'
    if not bsdf.inputs['Base Color'].is_linked:
        nt.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


# ---------------------------------------------------------------------------
# Zero-Coplanar-Reverse-Face 3D Cut-Paper Mesh Builder (Three.js +X/+Y/+Z)
# ---------------------------------------------------------------------------
def to_bl(p):
    """Three.js (x, y_up, z_along_wall) -> Blender (x, -z_along_wall, y_up)."""
    return Vector((p[0], -p[2], p[1]))


def newell(pts):
    n = [0.0, 0.0, 0.0]
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:] + pts[:1]):
        n[0] += (y0 - y1) * (z0 + z1)
        n[1] += (z0 - z1) * (x0 + x1)
        n[2] += (x0 - x1) * (y0 + y1)
    return n


class Piece:
    """3D slotted cut-paper mesh builder with guaranteed outward normals."""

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
        """Add polygon in Three.js coords; flips winding if needed to match `out` normal."""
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

    def box(self, x0, x1, y0, y1, z0, z1, color, top=None, bottom=None, x_col=None,
            draw_bottom=True, draw_top=True):
        """6-face closed cuboid in Three.js world coords."""
        c_top = top or shade(color, 1.07)
        c_bot = bottom or shade(color, 0.78)
        c_x = x_col or shade(color, 0.94)
        if draw_top:
            self.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], c_top, (0, 1, 0))
        if draw_bottom:
            self.face([(x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)], c_bot, (0, -1, 0))
        self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], color, (0, 0, 1))
        self.face([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], shade(color, 0.92), (0, 0, -1))
        self.face([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], c_x, (1, 0, 0))
        self.face([(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)], shade(c_x, 0.93), (-1, 0, 0))

    def trap_prism_z(self, x_bot_neg, x_bot_pos, x_top_neg, x_top_pos, y0, y1, z0, z1,
                     col_east, col_west=None, col_top=None, col_end=None,
                     draw_z0=True, draw_z1=True, draw_top=True, draw_bottom=False):
        """Battered trapezoidal prism extruded along Z from z0 to z1."""
        cw = col_west or shade(col_east, 0.92)
        ct = col_top or shade(col_east, 1.06)
        ce = col_end or shade(col_east, 0.88)
        # East battered face (+X)
        dx_e = x_bot_pos - x_top_pos
        dy = y1 - y0
        self.face([(x_bot_pos, y0, z0), (x_bot_pos, y0, z1),
                   (x_top_pos, y1, z1), (x_top_pos, y1, z0)], col_east, (dy, dx_e, 0))
        # West battered face (-X)
        dx_w = x_top_neg - x_bot_neg
        self.face([(x_bot_neg, y0, z1), (x_bot_neg, y0, z0),
                   (x_top_neg, y1, z0), (x_top_neg, y1, z1)], cw, (-dy, dx_w, 0))
        # Top face (+Y)
        if draw_top:
            self.face([(x_top_neg, y1, z0), (x_top_pos, y1, z0),
                       (x_top_pos, y1, z1), (x_top_neg, y1, z1)], ct, (0, 1, 0))
        # Bottom face (-Y)
        if draw_bottom:
            self.face([(x_bot_neg, y0, z0), (x_bot_neg, y0, z1),
                       (x_bot_pos, y0, z1), (x_bot_pos, y0, z0)], shade(ce, 0.78), (0, -1, 0))
        # North end face (-Z)
        if draw_z0:
            self.face([(x_bot_pos, y0, z0), (x_bot_neg, y0, z0),
                       (x_top_neg, y1, z0), (x_top_pos, y1, z0)], ce, (0, 0, -1))
        # South end face (+Z)
        if draw_z1:
            self.face([(x_bot_neg, y0, z1), (x_bot_pos, y0, z1),
                       (x_top_pos, y1, z1), (x_top_neg, y1, z1)], shade(ce, 0.96), (0, 0, 1))

    def beam(self, p0, p1, w, h, color, cap=True):
        """Oriented 4-sided rectangular timber beam from p0 to p1."""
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
        norms = [-up, side, up, -side]
        cols = [shade(color, 0.80), shade(color, 0.95), shade(color, 1.06), shade(color, 0.90)]
        for i in range(4):
            j = (i + 1) % 4
            self.face([r0[i], r0[j], r1[j], r1[i]], cols[i], norms[i])
        if cap:
            self.face([r0[3], r0[2], r0[1], r0[0]], shade(color, 0.86), -t)
            self.face([r1[0], r1[1], r1[2], r1[3]], shade(color, 0.86), t)

    def cylinder_x(self, x0, x1, cy, cz, radius, color, cap_color=None, segs=14):
        """Horizontal cylinder aligned along X axis (used for the Song war drum)."""
        c_cap = cap_color or shade(color, 1.15)
        ring0, ring1 = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            y = cy + radius * math.cos(ang)
            z = cz + radius * math.sin(ang)
            ring0.append((x0, y, z))
            ring1.append((x1, y, z))
        for i in range(segs):
            j = (i + 1) % segs
            ang_m = 2.0 * math.pi * (i + 0.5) / segs
            out = (0.0, math.cos(ang_m), math.sin(ang_m))
            col = color if i % 2 == 0 else shade(color, 0.92)
            self.face([ring0[i], ring1[i], ring1[j], ring0[j]], col, out)
        # Caps
        self.face(ring1, c_cap, (1, 0, 0))
        self.face(list(reversed(ring0)), shade(c_cap, 0.95), (-1, 0, 0))

    def finalize(self):
        mesh = self.obj.data
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        mesh.materials.append(setup_paper_material())
        col = mesh.color_attributes.new(name='ink', type='FLOAT_COLOR', domain='CORNER')
        for face, color in zip(mesh.polygons, self.colors):
            for i in face.loop_indices:
                col.data[i].color = color
        for uv_name in ('paper', 'art'):
            uv = mesh.uv_layers.new(name=uv_name)
            for i, loop in enumerate(mesh.loops):
                v = self.vertices[loop.vertex_index]
                uv.data[i].uv = (v[0] * 0.35 + 0.5, v[2] * 0.35) if uv_name == 'paper' else (-1.0, -1.0)
        return self.obj


# ---------------------------------------------------------------------------
# Architectural Dimension Constants
# ---------------------------------------------------------------------------
WALL_Z_MIN = -10.60
WALL_Z_MAX = 10.60
WALL_H = 3.15
WALL_HX_BOT = 1.75
WALL_HX_TOP = 1.20

GATE_HALF_W = 1.52       # Clear opening z in [-1.52, +1.52] (after 0.82 scale -> +/-1.25u)
GATE_HEADROOM = 2.45     # Clear headroom y in [0.0, 2.45] (after 0.82 scale -> 2.01u)

PLAT_LOW_Y = 3.15        # Lower terrace deck
PLAT_HIGH_Y = 3.95       # Upper pavilion veranda deck
PAV_EAVE_Y = 5.58
PAV_RIDGE_Y = 7.05


def wall_hx(y):
    """Half-thickness of the battered rammed-earth city wall at height y."""
    t = max(0.0, min(1.0, y / WALL_H))
    return WALL_HX_BOT + (WALL_HX_TOP - WALL_HX_BOT) * t


def add_balustrade_run(p, x0, z0, x1, z1, y0, h=0.38, col_rail=VERMILION, col_post=WOOD_DARK):
    """Openwork Song wooden balustrade (寻杖绞角栏杆) from (x0, z0) to (x1, z1) at height y0."""
    dx, dz = x1 - x0, z1 - z0
    length = math.hypot(dx, dz)
    if length < 0.08:
        return
    # Top handrail (寻杖), mid rail (盆唇/腰枋), bottom sill (地栿)
    p.beam((x0, y0 + h, z0), (x1, y0 + h, z1), 0.055, 0.048, col_rail)
    p.beam((x0, y0 + h * 0.56, z0), (x1, y0 + h * 0.56, z1), 0.038, 0.032, WOOD_WARM)
    p.beam((x0, y0 + 0.035, z0), (x1, y0 + 0.035, z1), 0.052, 0.045, col_post)

    # Newel posts (望柱) with lotus-bud finials every ~0.78u + thin openwork balusters
    n_posts = max(2, int(round(length / 0.78)) + 1)
    for i in range(n_posts):
        t = i / (n_posts - 1)
        px, pz = x0 + dx * t, z0 + dz * t
        p.box(px - 0.036, px + 0.036, y0, y0 + h + 0.075, pz - 0.036, pz + 0.036,
              col_post, top=VERMILION)
        # Carved finial cap
        p.box(px - 0.024, px + 0.024, y0 + h + 0.075, y0 + h + 0.115, pz - 0.024, pz + 0.024,
              VERMILION, top=CORE)

    # Vertical balusters & lower solid-panel / openwork lattice rhythm
    n_bal = max(3, int(round(length / 0.18)))
    for i in range(1, n_bal):
        t = i / n_bal
        bx, bz = x0 + dx * t, z0 + dz * t
        p.box(bx - 0.014, bx + 0.014, y0 + 0.05, y0 + h - 0.02, bz - 0.014, bz + 0.014,
              WOOD_MID, draw_bottom=False, draw_top=False)


# ---------------------------------------------------------------------------
# 1. Battered Rammed-Earth & Brick City Wall + Square-Lintel Gate Passage
# ---------------------------------------------------------------------------
def build_wall(root):
    p = Piece('city_gate_wall', parent_obj=root)

    # ---- North & South Battered Wall Wings (symmetrical [-4.04, -1.52] and [+1.52, +4.04] before grand stairs) ----
    for z0, z1, is_north in ((-4.04, -GATE_HALF_W, True), (GATE_HALF_W, 4.04, False)):
        # Stone plinth base (y = 0.0..0.28)
        y_p = 0.28
        p.trap_prism_z(-wall_hx(0.0) - 0.03, wall_hx(0.0) + 0.03,
                       -wall_hx(y_p) - 0.02, wall_hx(y_p) + 0.02,
                       0.0, y_p, z0, z1,
                       PLINTH_STONE, shade(PLINTH_STONE, 0.90), PLINTH_STONE, PLINTH_DARK,
                       draw_bottom=True)
        # Staggered stone courses follow the batter at the foot of the wall.
        for side in (-1,1):
            for row in range(2):
                ya,yb = row*.14, row*.14+.133
                xa,xb = side*(wall_hx(ya)+.035-ya*.035),side*(wall_hx(yb)+.035-yb*.035)
                for j in range(6):
                    za = z0 + (j-.5*row)*.56
                    zb = min(za+.544,z1-.008)
                    za = max(z0+.008,za)
                    if za >= zb:
                        continue
                    p.face([(xa,ya,za),(xa,ya,zb),(xb,yb,zb),(xb,yb,za)],
                           shade(PLINTH_STONE,.91+.05*((j+row)%3)),(side,.18,0))
        # Main battered rammed-earth body (y = 0.28..2.98)
        y_top_earth = 2.98
        p.trap_prism_z(-wall_hx(y_p), wall_hx(y_p),
                       -wall_hx(y_top_earth), wall_hx(y_top_earth),
                       y_p, y_top_earth, z0, z1,
                       EARTH_MAIN, shade(EARTH_MAIN, 0.93), EARTH_MAIN, EARTH_SHADOW,
                       draw_top=False)
        # Brick-faced coping & wall-top deck (y = 2.98..3.15)
        p.trap_prism_z(-wall_hx(y_top_earth) - 0.02, wall_hx(y_top_earth) + 0.02,
                       -wall_hx(WALL_H) - 0.03, wall_hx(WALL_H) + 0.03,
                       y_top_earth, WALL_H, z0, z1,
                       BRICK_FACE, shade(BRICK_FACE, 0.92), BRICK_TOP, BRICK_DARK)

        # Subtle horizontal rammed-earth layer courses (夯土版筑横纹) on east & west battered faces
        n_courses = 12
        for ci in range(n_courses):
            ya = y_p + 0.14 + ci * ((y_top_earth - y_p - 0.22) / n_courses)
            yb = ya + 0.048
            hxa = wall_hx(ya)
            hxb = wall_hx(yb)
            col_c = EARTH_DARK if ci % 2 == 0 else EARTH_LIGHT
            # East (+X) raised horizontal band (offset +0.014 outside batter, zero z-fighting)
            p.face([(hxa + 0.014, ya, z0 + 0.04), (hxa + 0.014, ya, z1 - 0.04),
                    (hxb + 0.014, yb, z1 - 0.04), (hxb + 0.014, yb, z0 + 0.04)],
                   col_c, (1, 0.18, 0))
            # West (-X) raised horizontal band
            p.face([(-hxa - 0.014, ya, z1 - 0.04), (-hxa - 0.014, ya, z0 + 0.04),
                    (-hxb - 0.014, yb, z0 + 0.04), (-hxb - 0.014, yb, z1 - 0.04)],
                   shade(col_c, 0.92), (-1, 0.18, 0))

        # Low crenellated brick parapet along east (+X) wall top outside the central platform (|z| > 3.25)
        pz0 = z0 + 0.08 if is_north else 3.28
        pz1 = -3.28 if is_north else z1 - 0.08
        if pz1 > pz0 + 0.2:
            # Continuous low parapet wall on east edge
            p.box(WALL_HX_TOP - 0.20, WALL_HX_TOP + 0.02, WALL_H, WALL_H + 0.34, pz0, pz1,
                  BRICK_FACE, top=BRICK_TOP, draw_bottom=False)
            # Crenellation merlons (女墙垛口)
            z_cur = pz0 + 0.15
            while z_cur + 0.55 < pz1:
                p.box(WALL_HX_TOP - 0.22, WALL_HX_TOP + 0.03, WALL_H + 0.34, WALL_H + 0.56,
                      z_cur, z_cur + 0.52, BRICK_FACE, top=BRICK_TOP, draw_bottom=False)
                z_cur += 0.88
            # Low inner curb along west (-X) edge
            p.box(-WALL_HX_TOP - 0.02, -WALL_HX_TOP + 0.16, WALL_H, WALL_H + 0.22, pz0, pz1,
                  BRICK_FACE, top=BRICK_TOP, draw_bottom=False)

    # ---- Gate Passage Upper Lintel Mass (z in [-1.30, +1.30], y in [2.45, 3.15]) ----
    # Spans cleanly over the 2.45u-tall square gate passage!
    y_lint_bot = GATE_HEADROOM
    y_lint_top = 2.98
    p.trap_prism_z(-wall_hx(y_lint_bot), wall_hx(y_lint_bot),
                   -wall_hx(y_lint_top), wall_hx(y_lint_top),
                   y_lint_bot, y_lint_top, -GATE_HALF_W, GATE_HALF_W,
                   EARTH_MAIN, shade(EARTH_MAIN, 0.93), EARTH_MAIN, EARTH_SHADOW,
                   draw_z0=False, draw_z1=False, draw_top=False, draw_bottom=True)
    p.trap_prism_z(-wall_hx(y_lint_top) - 0.02, wall_hx(y_lint_top) + 0.02,
                   -wall_hx(WALL_H) - 0.03, wall_hx(WALL_H) + 0.03,
                   y_lint_top, WALL_H, -GATE_HALF_W, GATE_HALF_W,
                   BRICK_FACE, shade(BRICK_FACE, 0.92), BRICK_TOP, BRICK_DARK,
                   draw_z0=False, draw_z1=False)

    # ---- Heavy Timber Lintel Beams (过梁横木), Carved Gate Fascia & Ceiling Joists ----
    # Both East (+X) and West (-X) portal lintel frames
    hx_lint = wall_hx(y_lint_bot)
    for side in (1, -1):
        # Massive horizontal timber lintel beam at y = 2.45..2.75
        lx0 = side * (hx_lint - 0.18)
        lx1 = side * (hx_lint + 0.09)
        xa, xb = min(lx0, lx1), max(lx0, lx1)
        p.box(xa, xb, y_lint_bot - 0.02, y_lint_bot + 0.28, -GATE_HALF_W - 0.22, GATE_HALF_W + 0.22,
              WOOD_DARK, top=WOOD_MID)
        # Decorative upper timber lintel fascia / cornice panel (门额框架) matching 05-04 painting
        hx_up = wall_hx(y_lint_bot + 0.28)
        fa0 = side * (hx_up - 0.10)
        fa1 = side * (hx_up + 0.06)
        p.box(min(fa0, fa1), max(fa0, fa1), y_lint_bot + 0.28, y_lint_bot + 0.42,
              -GATE_HALF_W - 0.12, GATE_HALF_W + 0.12, WOOD_MID, top=WOOD_WARM)

        # Recessed vertical stone/timber portal jambs flanking the square opening
        for zs in (-1, 1):
            jz0 = zs * GATE_HALF_W if zs > 0 else zs * (GATE_HALF_W + 0.22)
            jz1 = zs * (GATE_HALF_W + 0.22) if zs > 0 else zs * GATE_HALF_W
            p.trap_prism_z(min(side * (WALL_HX_BOT - 0.10), side * (WALL_HX_BOT + 0.06)),
                           max(side * (WALL_HX_BOT - 0.10), side * (WALL_HX_BOT + 0.06)),
                           min(side * (hx_lint - 0.10), side * (hx_lint + 0.06)),
                           max(side * (hx_lint - 0.10), side * (hx_lint + 0.06)),
                           0.0, y_lint_bot, jz0, jz1,
                           PLINTH_STONE, PLINTH_DARK, PLINTH_STONE, WOOD_DARK)

    # Ceiling cross-beams (门洞顶过梁排木) spanning across z in [-1.30, +1.30]
    for xi in range(7):
        bx = -1.16 + xi * (2.32 / 6.0)
        p.box(bx - 0.065, bx + 0.065, GATE_HEADROOM - 0.05, GATE_HEADROOM + 0.03,
              -GATE_HALF_W + 0.01, GATE_HALF_W - 0.01, WOOD_DARK, draw_top=False)

    # Interior vertical timber wall-posts lining the passage walls (at z = +/-1.28)
    for zs in (-1, 1):
        za = zs * (GATE_HALF_W - 0.06)
        zb = zs * GATE_HALF_W
        z_lo, z_hi = min(za, zb), max(za, zb)
        for px in (-1.22, -0.45, 0.35, 1.18):
            p.box(px - 0.065, px + 0.065, 0.0, GATE_HEADROOM, z_lo, z_hi,
                  WOOD_DARK, draw_bottom=False, draw_top=False)

    # ---- Two Heavy Iron-Studded Wooden Gate Leaves (对开木城门扇) Swung Wide Open ----
    # Folded flat against the north (z = -1.22) and south (z = +1.22) interior passage walls
    # Leaves central corridor z in [-1.18, +1.18] (2.36u) completely unobstructed!
    for zs in (-1, 1):
        z_in = zs * (GATE_HALF_W - 0.11)
        z_out = zs * (GATE_HALF_W - 0.03)
        za, zb = min(z_in, z_out), max(z_in, z_out)
        # Main heavy timber gate leaf panel (x in [-1.12, +0.18], y in [0.03, 2.36])
        p.box(-1.12, 0.18, 0.03, 2.36, za, zb, DOOR_PLANK, top=DOOR_FRAME)
        # Outer dark frame stiles & top/bottom rails
        z_face = z_in - zs * 0.012
        zf0, zf1 = min(z_face, z_in), max(z_face, z_in)
        for ry in (0.16, 1.18, 2.18):
            p.box(-1.12, 0.18, ry - 0.055, ry + 0.055, zf0, zf1, DOOR_FRAME)
        for col in range(1,7):
            x = -1.12 + 1.30*col/7
            z = z_in - zs*.005
            p.face([(x,.03,z),(x+.012,.03,z),(x+.012,2.36,z),(x,2.36,z)],DOOR_FRAME,(0,0,-zs))
        # Rows of iron door studs (门钉) facing into the passage
        zs0, zs1 = min(z_face - zs * 0.012, z_face), max(z_face - zs * 0.012, z_face)
        for row_y in (0.48, 0.84, 1.52, 1.88):
            for col_x in (-0.94, -0.68, -0.42, -0.16, 0.06):
                p.box(col_x - 0.022, col_x + 0.022, row_y - 0.022, row_y + 0.022,
                      zs0, zs1, IRON_DARK)
        # Iron ring knocker (铺首门环)
        p.box(-.478,-.342,1.11,1.25,zs0,zs1,IRON_DARK)
        z = z_face - zs*.046
        p.box(-.436,-.384,1.146,1.185,min(z,z_face),max(z,z_face),BRICK_TOP)
        ring = [(-.41+.076*math.cos(i*math.pi/6),1.09+.084*math.sin(i*math.pi/6),z)
                for i in range(12)]
        for a,b in zip(ring,ring[1:]+ring[:1]):
            p.beam(a,b,.021,.020,BRICK_TOP,cap=False)

    # Crisp cut-paper cream fold-edge trims (纸芯切边) along the 4 outer battered wall corners
    for sx in (-1, 1):
        for sz in (-4.04, 4.04):
            p.beam((sx * wall_hx(0.0), 0.0, sz), (sx * wall_hx(WALL_H), WALL_H, sz), 0.045, 0.045, CORE)

    ob = p.finalize()
    ob['hinge'] = True
    ob['foldAngle'] = 0.0
    ob['lift'] = 0.0
    ob['delay'] = 0.0
    return ob


# ---------------------------------------------------------------------------
# 2. Two-Tier Balustraded Platform, Central Front Steps & Inner Horseway Ramp
# ---------------------------------------------------------------------------
def build_platform_and_ramps(root):
    p = Piece('city_gate_platform', parent_obj=root)

    # ---- Lower Wall-Top Terrace Extension (中层城台平台, y = 3.15, symmetrical N & S to +/-4.08) ----
    p.box(-1.32, 1.32, PLAT_LOW_Y - 0.18, PLAT_LOW_Y, -4.08, 4.08,
          BRICK_FACE, top=BRICK_TOP)

    # Lower-tier openwork red-brown Song balustrades (下层城台栏杆, y = 3.15..3.53)
    # East (+X) & West (-X) continuous edges
    add_balustrade_run(p, 1.26, -4.02, 1.26, 4.02, PLAT_LOW_Y, h=0.38)
    add_balustrade_run(p, -1.26, -4.02, -1.26, 4.02, PLAT_LOW_Y, h=0.38)
    # North (-Z) & South (+Z) edges: both split cleanly around the lower grand staircase head (x in [-0.56, +0.56])!
    for sz in (-1, 1):
        add_balustrade_run(p, -1.26, sz * 4.02, -0.56, sz * 4.02, PLAT_LOW_Y, h=0.38)
        add_balustrade_run(p, 0.56, sz * 4.02, 1.26, sz * 4.02, PLAT_LOW_Y, h=0.38)

    # ---- Upper Brick-and-Timber Sumeru Pedestal (须弥座砖木台基, y = 3.15..3.95) ----
    # Tier A: Lower plinth molding (y = 3.15..3.34)
    p.box(-1.12, 1.12, 3.15, 3.34, -3.08, 3.08, BRICK_FACE, top=BRICK_TOP, draw_bottom=False)
    # Tier B: Recessed carved waist (y = 3.34..3.70) with vertical decorative panel piers
    p.box(-1.02, 1.02, 3.34, 3.70, -2.98, 2.98, BRICK_DARK, draw_bottom=False, draw_top=False)
    for pi in range(11):
        pz = -2.85 + pi * 0.57
        p.box(-1.07, 1.07, 3.34, 3.70, pz - 0.055, pz + 0.055, BRICK_FACE,
              draw_bottom=False, draw_top=False)
    # Tier C: Corbeled upper cornice & timber veranda deck (平座, y = 3.70..3.95)
    p.box(-1.16, 1.16, 3.70, 3.84, -3.12, 3.12, WOOD_DARK, top=WOOD_MID, draw_bottom=False)
    p.box(-1.24, 1.24, 3.84, PLAT_HIGH_Y, -3.18, 3.18, WOOD_MID, top=BRICK_TOP, draw_bottom=False)

    # Upper-tier openwork red-brown balustrades (上层平座栏杆, y = 3.95..4.34)
    # East (+X) & West (-X): continuous along z in [-3.14, +3.14]
    add_balustrade_run(p, 1.19, -3.14, 1.19, 3.14, PLAT_HIGH_Y, h=0.39)
    add_balustrade_run(p, -1.19, -3.14, -1.19, 3.14, PLAT_HIGH_Y, h=0.39)
    # North (-Z) & South (+Z): both split cleanly around the upper central front staircase (x in [-0.48, +0.48])!
    for sz in (-1, 1):
        add_balustrade_run(p, -1.19, sz * 3.14, -0.48, sz * 3.14, PLAT_HIGH_Y, h=0.39)
        add_balustrade_run(p, 0.48, sz * 3.14, 1.19, sz * 3.14, PLAT_HIGH_Y, h=0.39)

    # ---- Symmetrical North (-Z) & South (+Z) Two-Flight Grand Staircases (南北对称双段大台阶) ----
    for sz in (-1, 1):
        # Flight 1: Upper Central Stairs (上段台阶, |z| = 3.14 -> 3.96, y = 3.95 -> 3.15)
        n_usteps = 9
        uz0, uz1 = sz * 3.14, sz * 3.96
        for i in range(n_usteps):
            t0 = i / n_usteps
            t1 = (i + 1) / n_usteps
            z_a = uz0 + (uz1 - uz0) * t0
            z_b = uz0 + (uz1 - uz0) * t1 + sz * 0.015
            za, zb = min(z_a, z_b), max(z_a, z_b)
            yt = PLAT_HIGH_Y - (PLAT_HIGH_Y - PLAT_LOW_Y) * t0
            p.box(-0.44, 0.44, PLAT_LOW_Y, yt - 0.03, za, zb, BRICK_DARK, top=BRICK_TOP, draw_bottom=False)
            p.box(-0.45, 0.45, yt - 0.03, yt, za - (0.012 if sz < 0 else 0.0), zb + (0.012 if sz > 0 else 0.0),
                  BRICK_TOP, top=shade(BRICK_TOP, 1.08), draw_bottom=False)
        for xs in (-0.47, 0.47):
            p.beam((xs, PLAT_HIGH_Y + 0.08, uz0), (xs, PLAT_LOW_Y + 0.08, uz1), 0.06, 0.14, WOOD_DARK)
            p.beam((xs, PLAT_HIGH_Y + 0.42, uz0), (xs, PLAT_LOW_Y + 0.42, uz1), 0.055, 0.048, VERMILION)
            p.beam((xs, PLAT_HIGH_Y + 0.24, uz0), (xs, PLAT_LOW_Y + 0.24, uz1), 0.038, 0.032, WOOD_WARM)
            for pi in range(4):
                tf = pi / 3.0
                pz = uz0 + (uz1 - uz0) * tf
                py = PLAT_HIGH_Y - (PLAT_HIGH_Y - PLAT_LOW_Y) * tf
                p.box(xs - 0.036, xs + 0.036, py, py + 0.49, pz - 0.036, pz + 0.036, WOOD_DARK, top=VERMILION)

        # Flight 2: Lower Grand Staircase (下段长台阶, |z| = 4.04 -> 8.40, y = 3.15 -> 0.0)
        n_lsteps = 24
        lz0, lz1 = sz * 4.04, sz * 8.40
        for i in range(n_lsteps):
            t0 = i / n_lsteps
            t1 = (i + 1) / n_lsteps
            z_a = lz0 + (lz1 - lz0) * t0
            z_b = lz0 + (lz1 - lz0) * t1 + sz * 0.015
            za, zb = min(z_a, z_b), max(z_a, z_b)
            yt = PLAT_LOW_Y * (1.0 - t0)
            if yt < 0.06:
                continue
            p.box(-0.54, 0.54, 0.0, max(0.02, yt - 0.05), za, zb,
                  EARTH_DARK, top=BRICK_FACE, x_col=EARTH_SHADOW, draw_bottom=False)
            tread_col = BRICK_TOP if i % 2 == 0 else shade(BRICK_TOP, 0.93)
            p.box(-0.55, 0.55, max(0.0, yt - 0.05), yt,
                  za - (0.016 if sz < 0 else 0.0), zb + (0.016 if sz > 0 else 0.0),
                  BRICK_DARK, top=tread_col, draw_bottom=False)

        # Flanking sloped rammed-earth buttress cheeks on West & East sides of Flight 2
        n_slope = (0, 0.80, sz * 0.60)
        for x0_c, x1_c in ((-1.38, -0.60), (0.60, 1.38)):
            p.face([(x0_c, PLAT_LOW_Y, lz0), (x1_c, PLAT_LOW_Y, lz0),
                    (x1_c, 0.0, lz1), (x0_c, 0.0, lz1)], EARTH_MAIN, n_slope)
            p.face([(x0_c, 0.0, lz0), (x0_c, PLAT_LOW_Y, lz0), (x0_c, 0.0, lz1)], shade(EARTH_MAIN, 0.90), (-1, 0, 0))
            p.face([(x1_c, 0.0, lz1), (x1_c, PLAT_LOW_Y, lz0), (x1_c, 0.0, lz0)], shade(EARTH_MAIN, 0.94), (1, 0, 0))
            for ci in range(1, 14):
                tf = ci / 14.0
                ya = PLAT_LOW_Y * (1.0 - tf)
                za_s = lz0 + (lz1 - lz0) * tf
                zb_s = za_s + sz * 0.09
                yb = max(0.0, ya - 0.065)
                col_c = EARTH_DARK if ci % 2 == 0 else EARTH_LIGHT
                p.face([(x0_c + 0.02, ya + 0.015, za_s), (x1_c - 0.02, ya + 0.015, za_s),
                        (x1_c - 0.02, yb + 0.015, zb_s), (x0_c + 0.02, yb + 0.015, zb_s)], col_c, n_slope)

        # Twin sloped wooden balustrades & brick curbs flanking BOTH sides of the lower grand staircase
        for xs in (-0.58, 0.58):
            p.beam((xs, PLAT_LOW_Y + 0.10, lz0), (xs, 0.12, lz1), 0.085, 0.22, BRICK_FACE)
            p.beam((xs, PLAT_LOW_Y + 0.44, lz0), (xs, 0.46, lz1), 0.058, 0.050, VERMILION)
            p.beam((xs, PLAT_LOW_Y + 0.26, lz0), (xs, 0.28, lz1), 0.040, 0.034, WOOD_WARM)
            for pi in range(9):
                tf = pi / 8.0
                pz = lz0 + (lz1 - lz0) * tf
                py = PLAT_LOW_Y * (1.0 - tf)
                p.box(xs - 0.036, xs + 0.036, py, py + 0.50, pz - 0.036, pz + 0.036,
                      WOOD_DARK, top=VERMILION)

    ob = p.finalize()
    ob['hinge'] = True
    ob['foldAngle'] = 0.0
    ob['lift'] = 0.0
    ob['delay'] = 0.06
    return ob


# ---------------------------------------------------------------------------
# 3. Single-Eave Xieshan Gate Pavilion (单檐歇山顶五开间城门敌楼 + 室内大鼓)
# ---------------------------------------------------------------------------
def build_pavilion(root):
    p = Piece('city_gate_pavilion', parent_obj=root)

    col_x = 0.95
    col_zs = [-2.75, -1.65, -0.58, 0.58, 1.65, 2.75]
    col_xs = [-0.95, -0.32, 0.32, 0.95]
    y_floor = PLAT_HIGH_Y    # 3.95
    y_beam = 5.18            # Top of columns / lintel beam

    # ---- Interior Shadowed Floor & Side Inner Partitions (framing the open central drum bay) ----
    p.box(-col_x + 0.04, col_x - 0.04, y_floor, y_floor + 0.03, -2.72, 2.72,
          INTERIOR_DARK, top=WOOD_DARK, draw_bottom=False)
    # Interior cross-partitions at z = +/-0.72 separating central drum chamber from side rooms
    for zs in (-0.72, 0.72):
        p.box(-col_x + 0.08, col_x - 0.08, y_floor + 0.03, y_beam - 0.05, zs - 0.03, zs + 0.03,
              INTERIOR_DARK, draw_bottom=False, draw_top=False)

    # ---- Song War Drum (大鼓) on Crossed Wooden Stand right inside the open central doorway ----
    drum_y = y_floor + 0.62  # 4.57
    # Crossed X-frame wooden drum stand (鼓架)
    for dz in (-0.16, 0.16):
        p.beam((-0.26, y_floor + 0.03, dz), (0.26, drum_y - 0.10, dz), 0.042, 0.042, WOOD_DARK)
        p.beam((0.26, y_floor + 0.03, dz), (-0.26, drum_y - 0.10, dz), 0.042, 0.042, WOOD_DARK)
    p.beam((-0.22, y_floor + 0.16, -0.18), (-0.22, y_floor + 0.16, 0.18), 0.040, 0.040, WOOD_MID)
    p.beam((0.22, y_floor + 0.16, -0.18), (0.22, y_floor + 0.16, 0.18), 0.040, 0.040, WOOD_MID)
    # Cylindrical vermilion war drum with cream hide heads facing east (+X) and west (-X)
    p.cylinder_x(-0.24, 0.24, drum_y, 0.0, 0.25, DRUM_BODY, cap_color=DRUM_HEAD, segs=16)
    # Decorative dark iron/brass drum hoops near both heads
    p.cylinder_x(-0.22, -0.18, drum_y, 0.0, 0.258, IRON_DARK, cap_color=DRUM_HEAD, segs=16)
    p.cylinder_x(0.18, 0.22, drum_y, 0.0, 0.258, IRON_DARK, cap_color=DRUM_HEAD, segs=16)

    # ---- Timber Column Grid (五开间木柱) & Tie-Beams (额枋 / 普拍枋) ----
    # East & West perimeter columns
    for sx in (-col_x, col_x):
        for cz in col_zs:
            # Stone column base (柱础)
            p.box(sx - 0.075, sx + 0.075, y_floor, y_floor + 0.065, cz - 0.075, cz + 0.075,
                  PLINTH_STONE, draw_bottom=False)
            # Vermilion-brown timber column
            p.box(sx - 0.052, sx + 0.052, y_floor + 0.065, y_beam, cz - 0.052, cz + 0.052,
                  VERMILION, x_col=VERMILION_DARK, draw_bottom=False, draw_top=False)
    # North & South intermediate gable columns
    for sz in (-2.75, 2.75):
        for cx in (-0.32, 0.32):
            p.box(cx - 0.075, cx + 0.075, y_floor, y_floor + 0.065, sz - 0.075, sz + 0.075,
                  PLINTH_STONE, draw_bottom=False)
            p.box(cx - 0.052, cx + 0.052, y_floor + 0.065, y_beam, sz - 0.052, sz + 0.052,
                  VERMILION, x_col=VERMILION_DARK, draw_bottom=False, draw_top=False)

    # Perimeter architrave tie-beams (额枋 & 普拍枋) at y = 5.06..5.22
    for sx in (-col_x, col_x):
        p.box(sx - 0.065, sx + 0.065, y_beam - 0.14, y_beam + 0.04, -2.84, 2.84,
              WOOD_DARK, top=WOOD_WARM)
    for sz in (-2.75, 2.75):
        p.box(-col_x - 0.06, col_x + 0.06, y_beam - 0.14, y_beam + 0.04, sz - 0.065, sz + 0.065,
              WOOD_DARK, top=WOOD_WARM)

    # ---- True Openwork Vertical-Mullion Lattice Windows (镂空直棂窗) & Open Central Doorways ----
    for sx_sign in (-1, 1):
        wx = sx_sign * col_x
        for bi in range(5):
            za = col_zs[bi] + 0.055
            zb = col_zs[bi + 1] - 0.055
            if bi == 2:
                # Central bay: OPEN DOORWAY (明间双门洞开) with upper transom & swung-open doors!
                p.box(wx - 0.045, wx + 0.045, y_beam - 0.22, y_beam - 0.14, za, zb, WOOD_MID)
                # Two open wooden door leaves swung inward into the doorway jambs
                for ds in (-1, 1):
                    dz = za + 0.03 if ds < 0 else zb - 0.03
                    p.box(wx - sx_sign * 0.36, wx - sx_sign * 0.02, y_floor + 0.03, y_beam - 0.24,
                          dz - 0.022, dz + 0.022, DOOR_PLANK, top=WOOD_WARM)
            else:
                # Flanking bays: low wainscot dado (槛墙) + true openwork vertical mullions (直棂窗)
                y_sill = y_floor + 0.34
                y_win_top = y_beam - 0.20
                # Wainscot dado panel
                p.box(wx - 0.042, wx + 0.042, y_floor, y_sill, za, zb,
                      VERMILION_DARK, top=WOOD_WARM, draw_bottom=False)
                # Window sill & header rail
                p.box(wx - 0.052, wx + 0.052, y_sill, y_sill + 0.042, za, zb, WOOD_MID)
                p.box(wx - 0.052, wx + 0.052, y_win_top - 0.04, y_win_top, za, zb, WOOD_MID)
                # Mid horizontal muntin bar
                y_mid = (y_sill + y_win_top) * 0.5
                p.box(wx - 0.028, wx + 0.028, y_mid - 0.018, y_mid + 0.018, za, zb, WOOD_WARM)
                # True openwork vertical mullions (real air gaps!)
                n_mul = 7
                for mi in range(1, n_mul):
                    mz = za + (zb - za) * (mi / n_mul)
                    p.box(wx - 0.016, wx + 0.016, y_sill + 0.04, y_win_top - 0.04,
                          mz - 0.014, mz + 0.014, WOOD_WARM, draw_bottom=False, draw_top=False)
                # Upper plaster/wood transom band
                p.box(wx - 0.038, wx + 0.038, y_win_top, y_beam - 0.14, za, zb, PLASTER_WARM)

    # North & South 3-bay end facades: BOTH central bays (bi==1) are OPEN DOORWAYS facing the symmetrical staircases!
    for sz_sign in (-1, 1):
        wz = sz_sign * 2.75
        for bi in range(3):
            xa = col_xs[bi] + 0.055
            xb = col_xs[bi + 1] - 0.055
            if bi == 1:
                p.box(xa, xb, y_beam - 0.22, y_beam - 0.14, wz - 0.045, wz + 0.045, WOOD_MID)
                for ds in (-1, 1):
                    dx_d = xa + 0.03 if ds < 0 else xb - 0.03
                    dz0 = wz - sz_sign * 0.34
                    dz1 = wz - sz_sign * 0.02
                    p.box(dx_d - 0.022, dx_d + 0.022, y_floor + 0.03, y_beam - 0.24,
                          min(dz0, dz1), max(dz0, dz1), DOOR_PLANK, top=WOOD_WARM)
                continue
            y_sill = y_floor + 0.34
            y_win_top = y_beam - 0.20
            p.box(xa, xb, y_floor, y_sill, wz - 0.042, wz + 0.042,
                  VERMILION_DARK, top=WOOD_WARM, draw_bottom=False)
            p.box(xa, xb, y_sill, y_sill + 0.042, wz - 0.052, wz + 0.052, WOOD_MID)
            p.box(xa, xb, y_win_top - 0.04, y_win_top, wz - 0.052, wz + 0.052, WOOD_MID)
            for mi in range(1, 5):
                mx = xa + (xb - xa) * (mi / 5.0)
                p.box(mx - 0.014, mx + 0.014, y_sill + 0.04, y_win_top - 0.04,
                      wz - 0.016, wz + 0.016, WOOD_WARM, draw_bottom=False, draw_top=False)
            p.box(xa, xb, y_win_top, y_beam - 0.14, wz - 0.038, wz + 0.038, PLASTER_WARM)

    # ---- Rich Multi-Tiered Song Dougong Bracket Sets (檐下繁复斗拱, y = 5.18..5.56) ----
    # East & West dense bracket rows (column-top + inter-columnar brackets = 11 sets per side!)
    dg_zs = [-2.75, -2.20, -1.65, -1.11, -0.58, 0.0, 0.58, 1.11, 1.65, 2.20, 2.75]
    for sx_sign in (-1, 1):
        for dz in dg_zs:
            # 3 stepped bracket tiers projecting outward from col_x to col_x + 0.38
            for tier, (proj, h0, h1, bw) in enumerate((
                (0.14, 5.18, 5.30, 0.14),
                (0.26, 5.29, 5.42, 0.20),
                (0.38, 5.40, 5.53, 0.26),
            )):
                xa = sx_sign * (col_x - 0.06)
                xb = sx_sign * (col_x + proj)
                col_dg = WOOD_WARM if tier % 2 == 0 else WOOD_MID
                p.box(min(xa, xb), max(xa, xb), h0, h1, dz - bw * 0.5, dz + bw * 0.5,
                      col_dg, top=WOOD_LIGHT)
        # Continuous outer eave purlin (撩檐枋) resting on top of brackets
        ex = sx_sign * (col_x + 0.36)
        p.box(ex - 0.055, ex + 0.055, 5.48, 5.58, -3.16, 3.16, WOOD_DARK, top=WOOD_MID)

    # North & South end bracket rows (5 sets per side)
    dg_xs = [-0.95, -0.48, 0.0, 0.48, 0.95]
    for sz_sign in (-1, 1):
        for dx in dg_xs:
            for tier, (proj, h0, h1, bw) in enumerate((
                (0.14, 5.18, 5.30, 0.14),
                (0.26, 5.29, 5.42, 0.20),
                (0.38, 5.40, 5.53, 0.26),
            )):
                za = sz_sign * (2.75 - 0.06)
                zb = sz_sign * (2.75 + proj)
                col_dg = WOOD_WARM if tier % 2 == 0 else WOOD_MID
                p.box(dx - bw * 0.5, dx + bw * 0.5, h0, h1, min(za, zb), max(za, zb),
                      col_dg, top=WOOD_LIGHT)
        ez = sz_sign * (2.75 + 0.36)
        p.box(-col_x - 0.40, col_x + 0.40, 5.48, 5.58, ez - 0.055, ez + 0.055, WOOD_DARK, top=WOOD_MID)

    # Under-eave soffit ceiling closing the underside cleanly
    p.box(-col_x - 0.38, col_x + 0.38, 5.52, 5.58, -3.14, 3.14, WOOD_DARK, draw_top=False)

    # ---- Sweeping Single-Eave Xieshan Roof (青灰瓦单檐歇山顶, y = 5.42..7.20) ----
    # True Song Xieshan geometry:
    #   - Upper gable section (s in [0, s_g]): stays at z in [-ridge_z, +ridge_z], creating crisp
    #     triangular gable walls (山花) at z = +/-ridge_z.
    #   - Lower hip skirt (s in [s_g, 1]): flares diagonally along the 4 hip creases (戗脊) from
    #     (x = +/-gable_x, z = +/-ridge_z) out to the 4 upturned flying corners (+/-eave_x, +/-eave_z).
    eave_x = 1.68          # Deep overhang along +/-X
    eave_z = 3.55          # Deep overhang along +/-Z
    ridge_z = 1.92         # Main ridge half-length along Z
    s_g = 0.48             # Split fraction where upper gable transitions to lower hip skirt
    gable_x = eave_x * s_g # Half-width at bottom of triangular gable (~0.806)

    def eave_lift(u):
        """Graceful upward corner flare (0 at center -> +0.22 at corners)."""
        return 0.22 * (u ** 3)

    def ridge_y_at(z):
        """Subtle Song upward sweep at both ends of main ridge."""
        u = min(1.0, abs(z) / ridge_z)
        return PAV_RIDGE_Y + 0.09 * (u ** 2.4)

    def ew_y_curve(s, z_frac):
        """Concave Song roof profile (举折) from ridge (s=0) to eave (s=1)."""
        y_top = ridge_y_at(z_frac * ridge_z)
        y_bot = PAV_EAVE_Y + eave_lift(abs(z_frac))
        sag = 0.22 * math.sin(math.pi * s) * (1.0 - 0.30 * (z_frac ** 2))
        return y_top + (y_bot - y_top) * s - sag

    gable_y = ew_y_curve(s_g, 1.0)  # Exact watertight Y at gable/hip transition (~6.18)

    def slope_pt_ew(side_x, z_frac, s):
        """Point on East (+1) or West (-1) sweeping Xieshan roof slope."""
        x = side_x * (eave_x * s)
        if s <= s_g:
            z = z_frac * ridge_z
        else:
            u_hip = (s - s_g) / (1.0 - s_g)
            z = z_frac * (ridge_z + (eave_z - ridge_z) * u_hip)
        y = ew_y_curve(s, z_frac)
        return (x, y, z)

    def slope_pt_ns(side_z, x_frac, u_hip):
        """Point on North (-1) or South (+1) lower hip skirt of Xieshan roof.
        u_hip = 0 at gable base (s = s_g, z = side_z * ridge_z, x in [-gable_x, +gable_x]),
        u_hip = 1 at eave (s = 1.0, z = side_z * eave_z, x in [-eave_x, +eave_x]).
        Meets slope_pt_ew watertightly along x_frac = +/-1!"""
        s = s_g + (1.0 - s_g) * u_hip
        x = x_frac * (eave_x * s)
        z = side_z * (ridge_z + (eave_z - ridge_z) * u_hip)
        # Match exact hip crease height at |x_frac| = 1, gently flatter at center x_frac = 0
        y_crease = ew_y_curve(s, 1.0)
        y_center = gable_y + (PAV_EAVE_Y - gable_y) * u_hip - 0.12 * math.sin(math.pi * u_hip)
        w = x_frac * x_frac
        y = y_center + (y_crease - y_center) * w
        return (x, y, z)

    # 1) East & West Main Roof Slopes (segmented into concave tile bands + alternating tile ribs)
    n_z_ribs = 36
    s_knots = [0.0, 0.24, s_g, 0.66, 0.83, 1.0]
    for side_x in (-1, 1):
        for iz in range(n_z_ribs):
            zf0 = -1.0 + 2.0 * iz / n_z_ribs
            zf1 = -1.0 + 2.0 * (iz + 1) / n_z_ribs
            col_t = shade(TILE_MAIN,(1,.93,1.05)[iz%3])
            for js in range(len(s_knots) - 1):
                s0, s1 = s_knots[js], s_knots[js + 1]
                p00 = slope_pt_ew(side_x, zf0, s0)
                p10 = slope_pt_ew(side_x, zf1, s0)
                p11 = slope_pt_ew(side_x, zf1, s1)
                p01 = slope_pt_ew(side_x, zf0, s1)
                out_n = (side_x * 0.7, 0.7, 0.0)
                p.face([p00, p10, p11, p01], col_t, out_n)
                # Underside dark eave board (offset downward 0.055u, no coplanar reverse face!)
                u00 = (p00[0], p00[1] - 0.055, p00[2])
                u10 = (p10[0], p10[1] - 0.055, p10[2])
                u11 = (p11[0], p11[1] - 0.055, p11[2])
                u01 = (p01[0], p01[1] - 0.055, p01[2])
                p.face([u01, u11, u10, u00], WOOD_DARK, (-side_x * 0.5, -0.85, 0.0))
                if js == len(s_knots) - 2:
                    # Crisp eave fascia thickness edge (滴水瓦当沿)
                    p.face([p01, p11, u11, u01], CORE, (side_x, 0.0, 0.0))

            # Raised cylindrical tile ridge rib every 2nd bay for crisp cut-paper relief
            if iz % 2 == 0:
                zfm = (zf0 + zf1) * 0.5
                for js in range(len(s_knots) - 1):
                    qa = slope_pt_ew(side_x, zfm, s_knots[js])
                    qb = slope_pt_ew(side_x, zfm, s_knots[js + 1])
                    p.beam((qa[0], qa[1] + 0.022, qa[2]), (qb[0], qb[1] + 0.022, qb[2]),
                           0.032, 0.030, TILE_DARK, cap=False)

    # 2) North & South Lower Hip Skirts (歇山前后坡)
    n_x_ribs = 20
    hip_knots = [(s - s_g)/(1-s_g) for s in s_knots if s >= s_g]
    n_ns_segs = len(hip_knots)-1
    for side_z in (-1, 1):
        for ix in range(n_x_ribs):
            xf0 = -1.0 + 2.0 * ix / n_x_ribs
            xf1 = -1.0 + 2.0 * (ix + 1) / n_x_ribs
            col_t = shade(TILE_MAIN,(1,.93,1.05)[ix%3])
            for js in range(n_ns_segs):
                u0,u1 = hip_knots[js:js+2]
                p00 = slope_pt_ns(side_z, xf0, u0)
                p10 = slope_pt_ns(side_z, xf1, u0)
                p11 = slope_pt_ns(side_z, xf1, u1)
                p01 = slope_pt_ns(side_z, xf0, u1)
                p.face([p00, p10, p11, p01], col_t, (0.0, 0.7, side_z * 0.7))
                u00 = (p00[0], p00[1] - 0.055, p00[2])
                u10 = (p10[0], p10[1] - 0.055, p10[2])
                u11 = (p11[0], p11[1] - 0.055, p11[2])
                u01 = (p01[0], p01[1] - 0.055, p01[2])
                p.face([u01, u11, u10, u00], WOOD_DARK, (0.0, -0.85, -side_z * 0.5))
                # Extend the tile ribs onto the end slopes, using the same hip
                # stations so the two faces close neatly along the ridge.
                p.beam((p00[0],p00[1]+.009,p00[2]),(p01[0],p01[1]+.009,p01[2]),
                       .021,.022,TILE_DARK,cap=False)
                if js == n_ns_segs - 1:
                    p.face([p01, p11, u11, u01], CORE, (0.0, 0.0, side_z))

        # 3) Recessed Triangular Xieshan Gable Wall (山花板) & Bargeboards (博风板) at z = +/-ridge_z
        gz = side_z * (ridge_z - 0.08)
        y_apex = ridge_y_at(ridge_z) - 0.04
        # Warm plaster triangle recessed cleanly inside the upper gable overhang
        p.face([(-gable_x, gable_y - 0.02, gz), (gable_x, gable_y - 0.02, gz),
                (0.0, y_apex, gz)], PLASTER_WARM, (0.0, 0.0, side_z))
        # Dark timber gable truss king-post & collar beam inside the triangle
        p.box(-0.045, 0.045, gable_y, y_apex - 0.06, gz - 0.02, gz + 0.02, WOOD_DARK)
        p.box(-gable_x * 0.50, gable_x * 0.50, (gable_y + y_apex) * 0.5 - 0.03,
              (gable_y + y_apex) * 0.5 + 0.03, gz - 0.02, gz + 0.02, WOOD_MID)
        # Sculpted pendant finial (悬鱼) hanging from gable apex
        p.box(-0.042, 0.042, y_apex - 0.34, y_apex - 0.08,
              side_z * (ridge_z - 0.02) - 0.02, side_z * (ridge_z - 0.02) + 0.02, WOOD_WARM)
        # Bargeboards (博风板) hugging the exact concave upper gable roof edge (s in [0, s_g])
        for sx in (-1, 1):
            g_pts = [slope_pt_ew(sx, side_z * 1.0, s_g * k / 3.0) for k in range(4)]
            for k in range(3):
                a, b = g_pts[k], g_pts[k + 1]
                p.beam((a[0], a[1] - 0.03, side_z * ridge_z),
                       (b[0], b[1] - 0.03, side_z * ridge_z),
                       0.068, 0.078, WOOD_DARK)

    # ---- Pronounced Main Ridge (正脊), Hip/Corner Ridges (垂脊/戗脊), Chiwen (鸱吻) & Beasts ----
    # Main ridge segmented along Z following the gentle curve
    n_mr = 10
    for i in range(n_mr):
        za = -ridge_z + (2.0 * ridge_z) * (i / n_mr)
        zb = -ridge_z + (2.0 * ridge_z) * ((i + 1) / n_mr)
        p.beam((0.0, ridge_y_at(za) + 0.04, za), (0.0, ridge_y_at(zb) + 0.04, zb),
               0.14, 0.16, RIDGE_GREY)

    # Sculptural Chiwen Dragon-Tail Ridge Beasts (鸱吻) at both ends of the main ridge
    for sz in (-1, 1):
        cz = sz * (ridge_z - 0.02)
        cy = ridge_y_at(ridge_z) + 0.10
        # Open-mouthed dragon head gripping ridge
        p.box(-0.085, 0.085, cy, cy + 0.15, cz - 0.10, cz + 0.10, RIDGE_BEAST, top=TILE_MID)
        # Curving upturned tail crest
        p.box(-0.065, 0.065, cy + 0.14, cy + 0.28, cz - 0.07 + sz * 0.03, cz + 0.07 + sz * 0.03,
              RIDGE_BEAST, top=CORE)
        p.box(-0.048, 0.048, cy + 0.27, cy + 0.36, cz - 0.05 - sz * 0.02, cz + 0.05 - sz * 0.02,
              RIDGE_BEAST, top=TILE_MID)

    # Four Sweeping Gable/Hip Ridges (垂脊 on s in [0, s_g] + 戗脊 on s in [s_g, 1]) + Ridge Beasts
    for sx in (-1, 1):
        for sz in (-1, 1):
            pts = [slope_pt_ew(sx, sz * 1.0, sk) for sk in s_knots]
            for k in range(len(pts) - 1):
                a, b = pts[k], pts[k + 1]
                p.beam((a[0], a[1] + 0.045, a[2]), (b[0], b[1] + 0.045, b[2]),
                       0.092, 0.102, RIDGE_GREY)
            # 4 tiny sculptural walking ridge beasts (走兽) perched along the upturned corner hip ridge
            for bi in range(4):
                s_b = s_g + (1.0 - s_g) * (0.28 + bi * 0.20)
                bp = slope_pt_ew(sx, sz * 1.0, s_b)
                bh = 0.075 + (0.045 if bi == 3 else 0.0)
                p.box(bp[0] - 0.032, bp[0] + 0.032, bp[1] + 0.08, bp[1] + 0.08 + bh,
                      bp[2] - 0.032, bp[2] + 0.032, RIDGE_BEAST, top=TILE_MID)
                x,y,z = bp[0],bp[1]+.08+bh,bp[2]
                p.beam((x-sx*.05,y-.024,z-sz*.05),(x+sx*.025,y,z+sz*.025),.054,.048,RIDGE_BEAST)
                p.beam((x+sx*.014,y,z+sz*.014),(x+sx*.030,y+.054,z+sz*.03),.044,.036,TILE_MID)
                p.beam((x+sx*.030,y+.048,z+sz*.03),(x+sx*.061,y+.042,z+sz*.061),.03,.025,RIDGE_GREY)

    # Crisp cut-paper cream eave-edge trims (檐口纸芯切边) tracing all 4 sweeping eave edges
    for sx in (-1, 1):
        epts = [slope_pt_ew(sx, -1.0 + 2.0 * k / 10, 1.0) for k in range(11)]
        for k in range(len(epts) - 1):
            a, b = epts[k], epts[k + 1]
            p.beam((a[0] + sx * 0.015, a[1] - 0.025, a[2]), (b[0] + sx * 0.015, b[1] - 0.025, b[2]), 0.036, 0.034, CORE)
    for sz in (-1, 1):
        corners = [slope_pt_ns(sz, -1+2*i/n_x_ribs, 1) for i in range(n_x_ribs+1)]
        for a,b in zip(corners,corners[1:]):
            p.beam((a[0],a[1]-.025,a[2]+sz*.015),(b[0],b[1]-.025,b[2]+sz*.015),
                   .036,.034,CORE,cap=False)

    ob = p.finalize()
    ob['hinge'] = True
    ob['foldAngle'] = 0.0
    ob['lift'] = 0.0
    ob['delay'] = 0.12
    return ob


def build_city_gate_tower():
    root = group('city_gate_tower')
    build_wall(root)
    build_platform_and_ramps(root)
    build_pavilion(root)
    return root


# ---------------------------------------------------------------------------
# Cycles CPU 3/4 Studio Close-Up Verification Render
# ---------------------------------------------------------------------------
def render_check(out_png):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 640
    scene.render.resolution_y = 420
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'

    world = bpy.data.worlds.new('check_world')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.87, 0.81, 0.68, 1.0)
        bg.inputs['Strength'].default_value = 0.90

    sun_data = bpy.data.lights.new('sun', type='SUN')
    sun_data.energy = 2.5
    sun_ob = bpy.data.objects.new('sun', sun_data)
    bpy.context.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (0.68, 0.22, -0.78)

    # Warm fill light from east-south so interior drum & gate passage read clearly
    fill_data = bpy.data.lights.new('fill', type='SUN')
    fill_data.energy = 0.9
    fill_ob = bpy.data.objects.new('fill', fill_data)
    bpy.context.collection.objects.link(fill_ob)
    fill_ob.rotation_euler = (1.05, -0.30, 1.35)

    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.004))
    gnd = bpy.context.active_object
    gnd_mat = bpy.data.materials.new('gnd')
    gnd_mat.use_nodes = True
    gnd_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.76, 0.68, 0.54, 1.0)
    gnd_mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
    gnd.data.materials.append(gnd_mat)

    cam_data = bpy.data.cameras.new('cam')
    cam_data.lens = 36
    cam_ob = bpy.data.objects.new('cam', cam_data)
    bpy.context.collection.objects.link(cam_ob)
    scene.camera = cam_ob

    # 3/4 view from SW/W-S showing the square gate passage, battered wall, xieshan pavilion,
    # interior war drum, central front steps, and long inner horseway ramp!
    # Blender coords: +X = east, -Y = south (+Z Three.js), +Z = up (+Y Three.js)
    cam_pos = Vector((-10.8, -8.2, 6.2))
    target = Vector((-0.2, 0.6, 3.3))
    cam_ob.location = cam_pos
    cam_ob.rotation_euler = (target - cam_pos).to_track_quat('-Z', 'Y').to_euler()

    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f'Rendered check image: {out_png}')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_city_gate_tower()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        render_check(sys.argv[idx + 1])

    verify_glb(OUT, [
        'city_gate_tower',
        'city_gate_wall',
        'city_gate_platform',
        'city_gate_pavilion',
    ])


if __name__ == '__main__':
    main()
