"""Build Chapter 02 (Bian River Wharf) cut-paper assets with Blender 5.3 in background mode.

Follows the project's paper-craft standards (inn.py / yard.py / actors.py):
- Every relief strip sits strictly outside its base card (no DoubleSide z-fighting).
- Two-slope roofs meet cleanly at the central ridge (z = 0) with outward-facing printed eaves.
- Barges have closed decks, arched woven canopies, side planks and stern rudders.
- Figures use slotted torso/head cards, separate sleeves/arms, and hinged legs with double-sided ink.
"""
from math import pi, sin, cos, hypot, atan2
from pathlib import Path
from random import Random
import struct
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parts import group, hinges

OUT = Path(__file__).resolve().parents[2] / 'public/scenes/02-wharf/paper.glb'
if not bpy.app.background:
    raise RuntimeError('Run with --background in a separate Blender process')
bpy.ops.wm.read_factory_settings(use_empty=True)

paper = bpy.data.materials.new('paper')
rim, ink = 'efdbaf', '4a3326'
wood, bark, cream = '684532', '49362c', 'ede3c4'
tile, tile_dark, tile_mid = '5b6769', '414b4d', '74807e'
thatch, thatch_dark, thatch_light = 'b59865', '896e43', 'd2b782'
hull_light, hull_dark, canopy, canopy_dark = 'a6794d', '6c4a2e', 'c9b183', '9e8357'
bamboo, sack_col, sack_dark = 'c9a262', 'cbb488', '9c8359'
skin, hair, hair_edge = 'e6b88e', '3d3538', '544845'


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
    """Vertical XZ plane card. Thickness extends along +Y from -depth. Supports 3D panels."""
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
        """Arbitrary 3D quad/polygon in Blender (x, z_up, y_depth) -> (x, -y, z)."""
        start = len(self.vertices)
        self.vertices.extend((x, -y, z) for x, z, y in pts)
        self.face(tuple(range(start, start + len(pts))), color)

    def turn(self, start, angle, shift=0):
        c, s = cos(angle), sin(angle)
        for i in range(start, len(self.vertices)):
            x, y, z = self.vertices[i]
            self.vertices[i] = (x * c - y * s + shift, x * s + y * c, z)

    def export(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(paper)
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


def print_line(c, a, b, w=.035, col=wood, d=.016):
    """Flat printed strip strictly outside the base card surface (thickness = 0 -> zero z-fighting)."""
    c.add(stroke([a, b], w), col, d, 0)


def build_roof_pair(h, name_prefix, width, ridge_h, run, drop, style='tile', yaw=0, cx=0, cz=0, delay=.42):
    """Exact ridge-centered roof pair matching inn.py so both slopes meet cleanly at the ridge."""
    length = hypot(run, drop)
    slope = atan2(drop, run)
    straw = style == 'straw'
    rng = Random(int(width * 131 + ridge_h * 97 + (1 if straw else 2)))

    for sign in (-1, 1):
        c = Card()
        left = -width * .5
        shape = [(left, 0), (width * .5, 0), (width * .5, length), (left, length)]
        c.profile(shape, thatch if straw else tile, .018)
        first = len(c.vertices)
        if straw:
            count = max(8, round(width / .09))
            step = width / count
            for i in range(count):
                u = left + (i + .5) * step
                print_line(c, (u, .02), (u + rng.uniform(-.015, .015), length - .02),
                           .026, rng.choice([thatch_dark, thatch_light]), .014)
            print_line(c, (left, .04), (width * .5, .04), .045, bark, .016)
            print_line(c, (left, length - .03), (width * .5, length - .03), .03, thatch_dark, .016)
        else:
            count = max(8, round(width / .11))
            step = width / count
            for i in range(count + 1):
                u = left + i * step
                print_line(c, (u, .01), (u, length - .01), .016, tile_dark, .014)
            for j in range(1, 5):
                v = j * length / 5
                print_line(c, (left, v), (width * .5, v), .011, tile_mid, .013)
            print_line(c, (left, .03), (width * .5, .03), .055, tile_dark, .016)
            print_line(c, (left, length - .025), (width * .5, length - .025), .032, wood, .016)
        # Mirror printed side to the top surface for the +1 slope (same rule as inn.py).
        if sign > 0:
            for i in range(first, len(c.vertices)):
                u, v, w = c.vertices[i]
                c.vertices[i] = (u, -v, w)
            for idx, f in enumerate(c.faces):
                if f[0] >= first:
                    c.faces[idx] = f[::-1]
        h(c, f'{name_prefix}{sign}', cx, cz, yaw, ridge_h, slope, sign, delay)


def make_wall(w, h, peak=0, door=False, windows=2, open_front=False):
    c = Card()
    if open_front:
        # Open timber frame with posts, eaves beam, and interior tables/benches.
        n_posts = max(3, round(w / .72) + 1)
        for i in range(n_posts):
            x = -w / 2 + .04 + i * (w - .08) / (n_posts - 1)
            c.profile(rect(x - .028, 0, .056, h), wood, .022)
        c.profile(rect(-w / 2, h - .06, w, .065), wood, .024)
        for i in range(n_posts - 1):
            tx = -w / 2 + (i + .5) * w / (n_posts - 1)
            c.profile(rect(tx - .19, .24, .38, .042), bamboo, .018)
            c.profile(rect(tx - .15, 0, .035, .25), wood, .018)
            c.profile(rect(tx + .115, 0, .035, .25), wood, .018)
        return c

    shape = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    if peak > 0:
        shape = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + peak), (-w / 2, h)]
    c.profile(shape, cream, .020)
    # All printed elements sit cleanly outside the 0.010 base surface (>= 8mm gap) so folded walls never z-fight.
    c.add(rect(-w / 2, 0, w, .12), 'a39678', .018)
    n_posts = max(2, round(w / .8) + 1)
    for i in range(n_posts):
        x = -w / 2 + .03 + i * (w - .06) / (n_posts - 1)
        print_line(c, (x, 0), (x, h), .044, wood, .020)
    print_line(c, (-w / 2, h - .025), (w / 2, h - .025), .046, wood, .021)
    print_line(c, (-w / 2, .125), (w / 2, .125), .030, wood, .020)
    if peak > 0:
        print_line(c, (0, h), (0, h + peak), .036, wood, .021)
        print_line(c, (-w / 2, h), (0, h + peak), .044, wood, .021)
        print_line(c, (w / 2, h), (0, h + peak), .044, wood, .021)
    if door:
        c.add(rect(-.20, .01, .40, .64), '45382f', .020)
        c.add(rect(-.17, .02, .34, .61), '8c5e3c', .023)
        print_line(c, (0, .02), (0, .63), .018, bark, .026)
    if windows and w >= 1.2:
        xs = [-w * .31, w * .31] if windows == 2 else [-w * .35, 0, w * .35]
        for wx in xs:
            c.add(rect(wx - .18, .28, .36, .32), '4c433a', .020)
            c.add(rect(wx - .15, .31, .30, .26), 'cab689', .023)
            for k in (-1, 0, 1):
                print_line(c, (wx + k * .075, .31), (wx + k * .075, .57), .013, wood, .026)
            print_line(c, (wx - .15, .44), (wx + .15, .44), .013, wood, .026)
    return c


# ---- 1. 02-01 Riverside Tavern + Awning + Umbrella (临水大酒棚) ---------------------------------
def build_river_tavern():
    root = group('river_tavern')
    h = hinges(root, 'tav_')
    w, d, hh, peak = 2.65, 1.12, .86, .42
    h(make_wall(w, hh, windows=3), 'rear', 0, -d / 2, pi, sign=-1, delay=.05)
    h(make_wall(w, hh, open_front=True), 'front', 0, d / 2, 0, sign=1, delay=.10)
    for s in (-1, 1):
        h(make_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.14)
    build_roof_pair(h, 'roof', w + .26, hh + peak, d / 2 + .14, peak + .04, 'tile')
    # Side pergola awning extending to the east (+X) with tables & festive pennant string (斜拉彩旗串)!
    aw = make_wall(1.25, .68, open_front=True)
    aw.profile(stroke([(-.66, 1.18), (.62, .72)], .014), ink, .012)
    for fi in range(6):
        t = .12 + fi * .15
        fx = -.66 * (1 - t) + .62 * t
        fy = 1.18 * (1 - t) + .72 * t
        aw.profile([(fx - .04, fy), (fx + .04, fy - .015), (fx, fy - .12)],
                   'b85337' if fi % 2 == 0 else 'dfd3b4', .010)
    h(aw, 'awning_front', w / 2 + .64, .36, 0, sign=1, delay=.20)
    build_roof_pair(h, 'awning_roof', 1.38, .82, .48, .12, 'straw', cx=w / 2 + .64, cz=0, delay=.32)


# ---- 2. 02-01 Thatched Tea Shed (沿街茅草大茶棚) ------------------------------------------------
def build_tea_shed():
    root = group('tea_shed')
    h = hinges(root, 'tea_')
    w, d, hh, peak = 2.25, 1.06, .76, .38
    h(make_wall(w, hh, windows=2), 'rear', 0, -d / 2, pi, sign=-1, delay=.05)
    h(make_wall(w, hh, open_front=True), 'front', 0, d / 2, 0, sign=1, delay=.10)
    for s in (-1, 1):
        h(make_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.14)
    build_roof_pair(h, 'roof', w + .28, hh + peak, d / 2 + .16, peak + .05, 'straw')


# ---- 3. 02-01 / 02-02 Street Shop with Wine Pennant (沿街连排瓦顶铺面) --------------------------
def build_street_shop():
    root = group('street_shop')
    h = hinges(root, 'shop_')
    w, d, hh, peak = 2.05, 1.02, .88, .38
    h(make_wall(w, hh, windows=2), 'rear', 0, -d / 2, pi, sign=-1, delay=.06)
    front = make_wall(w, hh, door=True, windows=2)
    # Eaves plaque (横匾) & wine pennant pole sticking out from the eave.
    front.add(rect(-.26, .67, .52, .14), '3f322a', .016)
    front.add(rect(-.23, .69, .46, .10), 'd9c598', .018)
    for lx in (-.14, -.04, .06, .15):
        print_line(front, (lx, .71), (lx, .77), .016, ink, .020)
    front.profile(stroke([(.78, .72), (1.16, 1.06)], .024), bamboo, .016)
    front.profile([(.96, .88), (1.14, 1.04), (1.14, .68), (.96, .62)], 'c85a3a', .014)
    h(front, 'front', 0, d / 2, 0, sign=1, delay=.10)
    for s in (-1, 1):
        h(make_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.14)
    build_roof_pair(h, 'roof', w + .24, hh + peak, d / 2 + .14, peak + .04, 'tile')


# ---- 3c. Open-Front Song Market Shop (沿街敞开式连廊商铺：木柱敞廊+竹帘+铺内柜台酒缸桌凳) ---
def build_open_shop(name='open_shop', w=2.65, d=1.18, hh=.92, peak=.42):
    root = group(name)
    h = hinges(root, name + '_')
    h(make_wall(w, hh, windows=2), 'rear', 0, -d / 2, pi, sign=-1, delay=.05)
    # Open timber colonnade front (no closed white wall!): pillars, rolled bamboo blind, plaque & interior counter/jars!
    front = Card()
    for i in range(4):
        px = -w / 2 + .06 + i * (w - .12) / 3
        front.profile(rect(px - .030, 0, .060, hh), wood, .024)
    front.profile(rect(-w / 2, hh - .10, w, .10), wood, .026)
    front.profile(rect(-w / 2 + .08, hh - .22, w - .16, .12), bamboo, .016)
    for bi in range(8):
        bx = -w / 2 + .18 + bi * (w - .36) / 7
        print_line(front, (bx, hh - .22), (bx, hh - .10), .012, bark, .012)
    front.add(rect(-.34, hh - .09, .68, .11), '3f322a', .018)
    front.add(rect(-.30, hh - .07, .60, .07), 'e4d3ab', .020)
    # Interior counter, dining bench & wine jars/goods visible right through the open colonnade
    front.add(rect(-w / 2 + .18, .26, w - .36, .048), bamboo, -.22, .024)
    front.add(rect(-w / 2 + .22, 0, .045, .26), wood, -.22, .022)
    front.add(rect(w / 2 - .265, 0, .045, .26), wood, -.22, .022)
    for jx, jcol in ((-.60, '7d5438'), (-.22, '946844'), (.20, 'd6c298'), (.58, '6b472f')):
        front.add(oval(jx, .38, .082, .100), jcol, -.22, .026)
    h(front, 'front', 0, d / 2, 0, sign=1, delay=.09)
    for s in (-1, 1):
        h(make_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.13)
    build_roof_pair(h, 'roof', w + .20, hh + peak, d / 2 + .18, peak + .05, 'tile')


# ---- 3b. Two-story Street Tavern (二层临街酒肆，与单层铺面形成高低错落) ------------------------
def build_street_shop_tall():
    root = group('street_shop_tall')
    h = hinges(root, 'shopt_')
    w, d, hh, peak = 2.25, 1.12, 1.24, .44
    h(make_wall(w, hh, windows=3), 'rear', 0, -d / 2, pi, sign=-1, delay=.06)
    front = make_wall(w, hh, door=True, windows=2)
    # Upper eaves plaque (横匾) & wooden balcony railing & wine pennant
    front.add(rect(-.32, .58, .64, .15), '3f322a', .016)
    front.add(rect(-.29, .60, .58, .11), 'd9c598', .018)
    for lx in (-.18, -.06, .06, .18):
        print_line(front, (lx, .62), (lx, .69), .018, ink, .020)
    print_line(front, (-w / 2, .72), (w / 2, .72), .045, wood, .018)
    for wx in (-.65, 0, .65):
        front.add(rect(wx - .18, .78, .36, .32), '4c433a', .015)
        front.add(rect(wx - .15, .81, .30, .26), 'cab689', .017)
    front.profile(stroke([(.84, 1.04), (1.28, 1.38)], .024), bamboo, .016)
    front.profile([(1.06, 1.20), (1.24, 1.36), (1.24, .96), (1.06, .88)], 'b84c32', .014)
    h(front, 'front', 0, d / 2, 0, sign=1, delay=.10)
    for s in (-1, 1):
        h(make_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.14)
    build_roof_pair(h, 'roof', w + .28, hh + peak, d / 2 + .16, peak + .05, 'tile')


# ---- 4. 02-01 High-Terrace Pyramidal Pavilion with Left Staircase (后排高台攒尖顶小亭与阶梯) ---
def build_hill_pavilion():
    root = group('hill_pavilion')
    h = hinges(root, 'hp_')
    wb, wt, base_h, col_h, roof_h = 1.60, 1.28, .62, .68, .54
    hb, ht = wb / 2, wt / 2
    c = Card()
    # Tapered masonry/earth high terrace (4 sloped faces + flat deck top)
    c.panel([(-ht, base_h, -ht), (ht, base_h, -ht), (ht, base_h, ht), (-ht, base_h, ht)], 'b8ad94')
    for s in (-1, 1):
        c.panel([(-hb, 0, s * hb), (hb, 0, s * hb), (ht, base_h, s * ht), (-ht, base_h, s * ht)], '9c9078')
        c.panel([(s * hb, 0, -hb), (s * hb, 0, hb), (s * ht, base_h, ht), (s * ht, base_h, -ht)], '8f836c')
    # Diagonal wooden staircase with twin handrails climbing up the left (-X) side of the terrace!
    for sz in (-.20, .20):
        c.panel([(-hb - .56, 0, sz - .025), (-ht + .04, base_h, sz - .025),
                 (-ht + .04, base_h + .05, sz + .025), (-hb - .56, .05, sz + .025)], wood)
        c.panel([(-hb - .56, .26, sz - .02), (-ht + .04, base_h + .26, sz - .02),
                 (-ht + .04, base_h + .30, sz + .02), (-hb - .56, .30, sz + .02)], bamboo)
    for st in range(6):
        t = (st + .5) / 6
        sx = (-hb - .52) * (1 - t) + (-ht) * t
        sy = base_h * t
        c.panel([(sx - .05, sy, -.18), (sx + .05, sy, -.18), (sx + .05, sy, .18), (sx - .05, sy, .18)], 'c2b599')
    # 4 corner pillars (complete 3D cross-sections) + low timber terrace railings + interior viewing table
    for sx in (-ht + .10, ht - .10):
        for sz in (-ht + .10, ht - .10):
            c.panel([(sx - .03, base_h, sz - .03), (sx + .03, base_h, sz - .03),
                     (sx + .03, base_h + col_h, sz - .03), (sx - .03, base_h + col_h, sz - .03)], wood)
            c.panel([(sx - .03, base_h, sz + .03), (sx + .03, base_h, sz + .03),
                     (sx + .03, base_h + col_h, sz + .03), (sx - .03, base_h + col_h, sz + .03)], wood)
            c.panel([(sx - .03, base_h, sz - .03), (sx - .03, base_h, sz + .03),
                     (sx - .03, base_h + col_h, sz + .03), (sx - .03, base_h + col_h, sz - .03)], bark)
            c.panel([(sx + .03, base_h, sz - .03), (sx + .03, base_h, sz + .03),
                     (sx + .03, base_h + col_h, sz + .03), (sx + .03, base_h + col_h, sz - .03)], bark)
    # Perimeter timber balustrades on north, south & east sides (west side stays open for the staircase)
    rail_y = base_h + .22
    for sz in (-ht + .10, ht - .10):
        c.panel([(-ht + .10, rail_y - .025, sz), (ht - .10, rail_y - .025, sz),
                 (ht - .10, rail_y + .025, sz), (-ht + .10, rail_y + .025, sz)], wood)
        for rx in (-ht * .45, 0, ht * .45):
            c.panel([(rx - .018, base_h, sz), (rx + .018, base_h, sz),
                     (rx + .018, rail_y, sz), (rx - .018, rail_y, sz)], bark)
    c.panel([(ht - .10, rail_y - .025, -ht + .10), (ht - .10, rail_y - .025, ht - .10),
             (ht - .10, rail_y + .025, ht - .10), (ht - .10, rail_y + .025, -ht + .10)], wood)
    for rz in (-ht * .45, 0, ht * .45):
        c.panel([(ht - .10, base_h, rz - .018), (ht - .10, base_h, rz + .018),
                 (ht - .10, rail_y, rz + .018), (ht - .10, rail_y, rz - .018)], bark)
    # Interior table with legs inside the open pavilion
    c.panel([(-.28, base_h + .28, -.22), (.28, base_h + .28, -.22), (.28, base_h + .28, .22), (-.28, base_h + .28, .22)], bamboo)
    for tx in (-.22, .22):
        c.panel([(tx - .025, base_h, -.16), (tx + .025, base_h, -.16), (tx + .025, base_h + .28, -.16), (tx - .025, base_h + .28, -.16)], wood)
        c.panel([(tx - .025, base_h, .16), (tx + .025, base_h, .16), (tx + .025, base_h + .28, .16), (tx - .025, base_h + .28, .16)], wood)
    # Curved 4-sloped pyramidal grey-tile roof (攒尖顶) + round roof finial (宝顶)!
    er = ht + .24
    ey = base_h + col_h - .02
    py = ey + roof_h
    corners = [(-er, -er), (er, -er), (er, er), (-er, er)]
    for i in range(4):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % 4]
        col = tile if i % 2 == 0 else tile_mid
        c.panel([(x0, ey, z0), (x1, ey, z1), (0, py, 0)], col)
        # Corner hip ridge rib
        c.panel([(x0 * .98, ey + .01, z0 * .98), (x0 * 1.02, ey + .03, z0 * 1.02), (0, py + .03, 0)], tile_dark)
    # Finial (宝顶) at the apex of the pyramidal roof
    c.profile(oval(0, py + .09, .065, .09), tile_dark, .048)
    h(c, 'body', 0, 0, 0, delay=.10)


# ---- 5. 02-02 Riverside Warehouse (北岸大仓肆) --------------------------------------------------
def build_warehouse():
    root = group('warehouse')
    h = hinges(root, 'wh_')
    w, d, hh, peak = 2.75, 1.24, 1.04, .48
    h(make_wall(w, hh, windows=3), 'rear', 0, -d / 2, pi, sign=-1, delay=.06)
    h(make_wall(w, hh, door=True, windows=2), 'front', 0, d / 2, 0, sign=1, delay=.10)
    for s in (-1, 1):
        h(make_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.14)
    build_roof_pair(h, 'roof', w + .28, hh + peak, d / 2 + .16, peak + .05, 'tile')


# ---- 6. 02-01 / 02-02 Song Festive Pailou Gate (宋代彩楼欢门：敞开门洞+花架柱廊+横匾+彩帛+灯笼)
def build_cailou():
    root = group('cailou')
    h = hinges(root, 'cl_')
    for idx, z in enumerate((-.16, .16)):
        c = Card()
        # Paired side columns framing a wide OPEN central doorway (x in -0.52..+0.52 completely clear!).
        for side in (-1, 1):
            x_in, x_out = side * .54, side * .78
            c.profile(rect(x_in - .028, 0, .056, 1.82), wood, .022)
            c.profile(rect(x_out - .024, 0, .048, 1.54), bamboo, .020)
            # Decorative bamboo cross-lattice ONLY inside the narrow side bays.
            for y0, y1 in ((.36, .74), (.78, 1.16), (1.20, 1.48)):
                c.profile(stroke([(x_in, y0), (x_out, y1)], .018), bamboo, .016)
                c.profile(stroke([(x_in, y1), (x_out, y0)], .018), bamboo, .016)
            # Side bay horizontal ties & festive teal/red silk swags.
            for y in (.36, .76, 1.18, 1.50):
                c.profile(rect(min(x_in, x_out) - .04, y, abs(x_out - x_in) + .08, .042), wood, .022)
            # Hanging round red-and-gold Song lantern (栀子灯) under the outer eave!
            lx = side * .74
            c.profile(stroke([(lx, 1.50), (lx, 1.24)], .012), ink, .014)
            c.profile(oval(lx, 1.16, .068, .085), 'b84732', .022)
            c.profile(rect(lx - .04, 1.23, .08, .022), 'd4a84e', .024)
            c.profile(rect(lx - .04, 1.07, .08, .022), 'd4a84e', .024)
            c.profile(stroke([(lx, 1.07), (lx, .97)], .016), 'c98a3b', .014)

        # Upper archway lintels spanning over the open portal (y = 1.22 and y = 1.56).
        c.profile(rect(-.90, 1.52, 1.80, .055), wood, .024)
        c.profile(rect(-.58, 1.20, 1.16, .050), wood, .024)
        # Central raised crest / pailou top rooflet + Song bamboo spire finials (彩楼竹木尖饰)
        c.profile([(-.66, 1.80), (.66, 1.80), (.56, 1.94), (-.56, 1.94)], tile, .024)
        c.profile([(-.94, 1.56), (-.50, 1.56), (-.56, 1.66), (-.86, 1.66)], tile, .022)
        c.profile([(.50, 1.56), (.94, 1.56), (.86, 1.66), (.56, 1.66)], tile, .022)
        for sx in (-.48, -.24, 0, .24, .48):
            sh = .22 if sx == 0 else .16
            c.profile([(sx - .035, 1.93), (sx + .035, 1.93), (sx, 1.93 + sh)], bamboo, .016)
        for sx in (-.78, -.64, .64, .78):
            c.profile([(sx - .03, 1.65), (sx + .03, 1.65), (sx, 1.79)], bamboo, .014)
        # Draped crimson & teal festive silk swags (彩帛结彩) beneath the main lintel.
        c.profile([(-.52, 1.22), (-.26, 1.08), (0, 1.18), (.26, 1.08), (.52, 1.22),
                   (.52, 1.26), (-.52, 1.26)], 'b84c35', .018)
        c.profile([(-.44, 1.54), (0, 1.44), (.44, 1.54), (.44, 1.58), (-.44, 1.58)], '4b6d6c', .018)
        # Central framed horizontal signboard plaque (横匾) with calligraphic strokes.
        c.profile(rect(-.38, 1.27, .76, .20), '3f322a', .024)
        for s in (-1, 1):
            c.add(rect(-.34, 1.30, .68, .14), 'e5d4ab', .016 * s)
            for lx in (-.20, -.07, .07, .20):
                print_line(c, (lx, 1.32), (lx, 1.42), .020, ink, .019 * s)
        h(c, f'frame{idx}', 0, z, 0 if idx else pi, sign=1 if idx else -1, delay=.12 + idx * .08)


# ---- 7. 02-03 Waterside Stilt Pavilion (临水高脚水榭：木桩斜撑 + 亭内桌椅茶客) --------------------
def build_water_pavilion():
    root = group('water_pavilion')
    h = hinges(root, 'pav_')
    w, d, deck_h, top_h, peak = 1.75, 1.06, .42, 1.12, .40
    for s, yaw in ((1, 0), (-1, pi)):
        c = Card()
        xs = (-w / 2 + .06, -.28, .28, w / 2 - .06)
        for x in xs:
            c.profile(rect(x - .03, 0, .06, top_h), wood, .022)
        # Under-deck horizontal tie beam & diagonal stilt braces (原画高脚木桩斜撑)
        c.profile(rect(-w / 2 + .04, deck_h * .42, w - .08, .036), bark, .018)
        for x0, x1 in ((xs[0], xs[1]), (xs[2], xs[3])):
            c.profile(stroke([(x0, .04), (x1, deck_h - .04)], .024), bark, .016)
            c.profile(stroke([(x1, .04), (x0, deck_h - .04)], .024), bark, .016)
        c.profile(rect(-w / 2, deck_h - .04, w, .08), wood, .024)
        c.profile(rect(-w / 2, deck_h + .04, w, .24), '8f6845', .018)
        for i in range(7):
            rx = -w / 2 + .12 + i * (w - .24) / 6
            print_line(c, (rx, deck_h + .04), (rx, deck_h + .28), .016, bark, .014)
        c.profile(rect(-w / 2, top_h - .06, w, .065), wood, .024)
        h(c, f'side{s}', 0, s * d / 2, yaw, sign=s, delay=.08)
    for s in (-1, 1):
        c = Card()
        for x in (-d / 2 + .06, d / 2 - .06):
            c.profile(rect(x - .03, 0, .06, top_h), wood, .022)
        c.profile(stroke([(-d / 2 + .08, .05), (d / 2 - .08, deck_h - .04)], .022), bark, .016)
        c.profile(rect(-d / 2, deck_h - .04, d, .08), wood, .024)
        c.profile(rect(-d / 2, deck_h + .04, d, .24), '8f6845', .018)
        c.profile([(-d / 2, top_h), (d / 2, top_h), (0, top_h + peak)], cream, .020)
        h(c, f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.14)
    # Interior raised floor deck, tea table & 3 seated patrons enjoying the river view (原画 02-03a 亭内四客)
    ic = Card()
    ic.panel([(-w / 2 + .06, deck_h, -d / 2 + .06), (w / 2 - .06, deck_h, -d / 2 + .06),
              (w / 2 - .06, deck_h, d / 2 - .06), (-w / 2 + .06, deck_h, d / 2 - .06)], '9e7b54')
    for tx in (-.34, .34):
        ic.panel([(tx - .18, deck_h + .26, -.16), (tx + .18, deck_h + .26, -.16),
                  (tx + .18, deck_h + .26, .16), (tx - .18, deck_h + .26, .16)], bamboo)
        ic.profile(rect(tx - .14, deck_h, .035, .26), wood, .020)
        ic.profile(rect(tx + .105, deck_h, .035, .26), wood, .020)
    for px, pcol in ((-.52, '586b7a'), (-.12, '8a6045'), (.42, '6d7c63')):
        ic.profile([(-.055 + px, deck_h + .14), (.055 + px, deck_h + .14),
                    (.048 + px, deck_h + .38), (-.048 + px, deck_h + .38)], pcol, .018)
        ic.profile(oval(px, deck_h + .44, .044, .052), skin, .018)
        ic.profile([(-.046 + px, deck_h + .45), (.046 + px, deck_h + .45),
                    (.048 + px, deck_h + .50), (-.044 + px, deck_h + .50)], hair, .020, edge_color=hair_edge)
    h(ic, 'interior', 0, 0, 0, sign=1, delay=.16)
    build_roof_pair(h, 'roof', w + .28, top_h + peak, d / 2 + .16, peak + .05, 'tile')


# ---- 8. Heavy Song-Dynasty Bian River Cargo Freighters (大型汴河漕船：船楼+堆货+编席拱篷+多船工)
def build_barge(name, length=3.45, width=1.02, has_mast=False, has_oar=False):
    root = group(name)
    hl, hw = length / 2, width / 2
    cx0, cx1 = -hl * .52, hl * (.40 if has_oar else .46)

    c = Card()
    # Closed floor deck + bow/stern raked decks + side catwalk planks.
    c.panel([(-hl + .30, .18, -hw), (hl - .34, .18, -hw), (hl - .34, .18, hw), (-hl + .30, .18, hw)], '7b5739')
    c.panel([(-hl, .36, -hw * .82), (-hl + .30, .18, -hw), (-hl + .30, .18, hw), (-hl, .36, hw * .82)], hull_light)
    c.panel([(hl - .34, .18, -hw), (hl, .42, -hw * .82), (hl, .42, hw * .82), (hl - .34, .18, hw)], hull_light)
    # Cross thwarts & fore/aft deck beams.
    for tx in (-hl * .76, hl * .62, hl * .78):
        c.panel([(tx - .06, .38, -hw * .92), (tx + .06, .38, -hw * .92),
                 (tx + .06, .38, hw * .92), (tx - .06, .38, hw * .92)], bamboo)

    # Closed arched woven canopy (5 longitudinal strips spanning cx0..cx1).
    arch = [(-hw * .94, .42), (-hw * .76, .80), (-hw * .32, .98), (hw * .32, .98), (hw * .76, .80), (hw * .94, .42)]
    for i in range(len(arch) - 1):
        y0, z0 = arch[i]
        y1, z1 = arch[i + 1]
        col = canopy if i % 2 == 0 else canopy_dark
        c.panel([(cx0, z0, y0), (cx1, z0, y0), (cx1, z1, y1), (cx0, z1, y1)], col)
    # Bamboo rib hoops across the arched canopy for crisp Song-scroll texture.
    for k in range(5):
        rx = cx0 + .12 + k * (cx1 - cx0 - .24) / 4
        for i in range(len(arch) - 1):
            y0, z0 = arch[i]
            y1, z1 = arch[i + 1]
            c.panel([(rx - .022, z0 + .014, y0), (rx + .022, z0 + .014, y0),
                     (rx + .022, z1 + .014, y1), (rx - .022, z1 + .014, y1)], bark)
    # Dark canopy end bulkheads.
    for cx in (cx0, cx1):
        c.panel([(cx, .42, -hw * .94), (cx, .42, hw * .94), (cx, .80, hw * .76),
                 (cx, .98, hw * .32), (cx, .98, -hw * .32), (cx, .80, -hw * .76)], hull_dark)

    # Heavy cargo freighter details: raised stern cabin (舵楼), rooftop lashed bundles/mats/spar, & deck sacks!
    if not has_oar:
        # Raised stern helm cabin (后舵楼) behind the main canopy.
        sx0, sx1 = cx0 - .34, cx0 - .02
        c.panel([(sx0, .86, -hw * .72), (sx1, .86, -hw * .72), (sx1, .86, hw * .72), (sx0, .86, hw * .72)], hull_dark)
        for s in (-1, 1):
            c.panel([(sx0, .42, s * hw * .72), (sx1, .42, s * hw * .72),
                     (sx1, .86, s * hw * .72), (sx0, .86, s * hw * .72)], wood)
        c.panel([(sx0, .42, -hw * .72), (sx0, .42, hw * .72), (sx0, .86, hw * .72), (sx0, .86, -hw * .72)], hull_dark)

        # Rooftop lashed cylindrical straw-mat rolls, coiled mooring rope & wooden barrel (原画篷顶席卷/缆绳卷/木桶)
        for rx, ry, rlen, rrad, rcol in (
            (cx0 + .34, -.08, .36, .085, sack_col),
            (cx1 - .38, .06, .34, .080, 'c8b282'),
        ):
            segs = 8
            for si in range(segs):
                a0, a1 = si * 2 * pi / segs, (si + 1) * 2 * pi / segs
                y0, z0 = ry + rrad * cos(a0), 1.00 + rrad + rrad * sin(a0)
                y1, z1 = ry + rrad * cos(a1), 1.00 + rrad + rrad * sin(a1)
                c.panel([(rx - rlen / 2, z0, y0), (rx + rlen / 2, z0, y0),
                         (rx + rlen / 2, z1, y1), (rx - rlen / 2, z1, y1)], rcol if si % 2 == 0 else sack_dark)
            for sx in (rx - rlen / 2, rx + rlen / 2):
                c.panel([(sx, 1.00 + rrad + rrad * sin(si * 2 * pi / segs),
                          ry + rrad * cos(si * 2 * pi / segs)) for si in range(segs)], bark)
        # Coiled mooring hawser ring resting flat on canopy roof center
        cx_coil, cy_coil, cr_out, cr_h = (cx0 + cx1) * .5, .0, .14, .055
        for si in range(8):
            a0, a1 = si * pi / 4, (si + 1) * pi / 4
            p00, p01 = (cx_coil + cr_out * cos(a0), .99, cy_coil + cr_out * sin(a0)), (cx_coil + cr_out * cos(a1), .99, cy_coil + cr_out * sin(a1))
            p10, p11 = (cx_coil + cr_out * cos(a0), .99 + cr_h, cy_coil + cr_out * sin(a0)), (cx_coil + cr_out * cos(a1), .99 + cr_h, cy_coil + cr_out * sin(a1))
            c.panel([p00, p01, p11, p10], sack_dark if si % 2 else sack_col)
        c.panel([(cx_coil + cr_out * cos(si * pi / 4), .99 + cr_h, cy_coil + cr_out * sin(si * pi / 4)) for si in range(8)], 'b59a6e')
        # Spare bamboo pole (备桅/长竹篙) resting snugly on the north roof slope, clear of mat rolls & within canopy length.
        px0, px1, py_c, pz_c, pr = cx0 + .08, cx1 - .06, -.22, .955, .022
        c.panel([(px0, pz_c + pr, py_c - pr), (px1, pz_c + pr, py_c - pr),
                 (px1, pz_c + pr, py_c + pr), (px0, pz_c + pr, py_c + pr)], bamboo)
        c.panel([(px0, pz_c - pr, py_c + pr), (px1, pz_c - pr, py_c + pr),
                 (px1, pz_c + pr, py_c + pr), (px0, pz_c + pr, py_c + pr)], bamboo)
        c.panel([(px0, pz_c - pr, py_c - pr), (px1, pz_c - pr, py_c - pr),
                 (px1, pz_c + pr, py_c - pr), (px0, pz_c + pr, py_c - pr)], bark)
        for px_end in (px0, px1):
            c.panel([(px_end, pz_c - pr, py_c - pr), (px_end, pz_c - pr, py_c + pr),
                     (px_end, pz_c + pr, py_c + pr), (px_end, pz_c + pr, py_c - pr)], bark)

        # Foredeck stacked grain sacks & wooden crates (前甲板粮包木箱).
        for dx, dy, dw, dh, dd, dcol in (
            (cx1 + .18, -.22, .16, .16, .16, sack_col),
            (cx1 + .20, .18, .15, .15, .15, '9c774d'),
            (cx1 + .42, -.02, .14, .14, .16, sack_dark),
        ):
            c.panel([(dx - dw, .38 + dh, dy - dd), (dx + dw, .38 + dh, dy - dd),
                     (dx + dw, .38 + dh, dy + dd), (dx - dw, .38 + dh, dy + dd)], dcol)
            for s in (-1, 1):
                c.panel([(dx - dw, .38, dy + s * dd), (dx + dw, .38, dy + s * dd),
                         (dx + dw, .38 + dh, dy + s * dd), (dx - dw, .38 + dh, dy + s * dd)], dcol)
                c.panel([(dx + s * dw, .38, dy - dd), (dx + s * dw, .38, dy + dd),
                         (dx + s * dw, .38 + dh, dy + dd), (dx + s * dw, .38 + dh, dy - dd)], sack_dark)

    # Heavy Song balanced stern rudder blade with structural ribs & low rudder post (宋代平衡舵).
    c.profile([(-hl - .42, .08), (-hl + .04, .42), (-hl + .04, .06), (-hl - .36, .01)], hull_dark, .032)
    for s in (-1, 1):
        print_line(c, (-hl - .34, .07), (-hl + .02, .28), .016, bark, .020 * s)
        print_line(c, (-hl - .20, .05), (-hl - .12, .26), .015, bark, .020 * s)
    c.profile(rect(-hl - .04, .32, .06, .30), wood, .028)
    c.profile(rect(-hl - .02, .56, .20, .036), bark, .024)
    ob = c.export(f'{name}_hull_core')
    ob.parent = root

    # Two printed hull side cards with deep curved sheer, plank strakes and lattice cabin windows.
    for s in (-1, 1):
        sc = Card()
        hull = [(-hl, .36), (-hl + .30, .02), (hl - .34, .02), (hl, .42),
                (hl - .08, .56), (hl - .40, .44), (-hl + .40, .44), (-hl + .06, .52)]
        sc.profile(hull, hull_light, .024)
        for y in (.14, .26, .36, .43):
            print_line(sc, (-hl + .32, y), (hl - .36, y), .015, hull_dark, .017 * s)
        for wx in (-hl * .34, -.08, .18):
            sc.add(rect(wx - .10, .50, .20, .20), hull_dark, .017 * s)
            sc.add(rect(wx - .075, .525, .15, .15), cream, .019 * s)
            print_line(sc, (wx, .525), (wx, .675), .012, wood, .021 * s)
            print_line(sc, (wx - .075, .60), (wx + .075, .60), .012, wood, .021 * s)
        sob = sc.export(f'{name}_side_{"l" if s > 0 else "r"}')
        sob.parent = root
        sob.location = (0, -s * hw, 0)

    if has_mast:
        mast = Card()
        mast.profile([(-.042, .38), (.042, .38), (.024, 2.48), (-.024, 2.48)], wood, .030)
        # Masthead yardarm / pulley bar & fan-shaped Song rigging stays (原画 02-02b 扇形多道桅索)
        mast.profile(rect(-.24, 2.34, .48, .036), bark, .026)
        for sx in (-hl * .62, -hl * .42, -hl * .22, hl * .24, hl * .44, hl * .62):
            mast.profile(stroke([(0, 2.38), (sx, .44)], .012), ink, .012)
        mob = mast.export(f'{name}_mast')
        mob.parent = root
        mob.location = (.14, 0, 0)

        top = bpy.data.objects.new(f'{name}_mast_top', None)
        bpy.context.collection.objects.link(top)
        top.parent = root
        top.location = (.14, 0, 2.36)

    if not has_oar:
        # Bow tie-point for shore mooring ropes.
        bow = bpy.data.objects.new(f'{name}_bow_tie', None)
        bpy.context.collection.objects.link(bow)
        bow.parent = root
        bow.location = (hl - .12, 0, .44)
        # Multiple active boatmen working on foredeck, side catwalk & stern helm!
        crew_specs = [
            (hl * .72, .12, .24, '5c7c7b', .04),
            (cx1 + .26, -.34, .24, 'b48350', .06),
            (-hl * .78, -.06, .24, '586b7a', .04),
        ]
        for ci, (bx, by, bz, bcol, blean) in enumerate(crew_specs):
            bm = make_slotted_figure(f'{name}_crew_{ci}', bcol, lean=blean, standing=True)
            bm.parent = root
            bm.location = (bx, by, bz)

    if has_oar:
        pivot = bpy.data.objects.new(f'{name}_oar_pivot', None)
        bpy.context.collection.objects.link(pivot)
        pivot.parent = root
        pivot.location = (hl - .22, 0, .54)

        oar = Card()
        oar.profile(stroke([(0, 0), (.78, -.10), (1.62, -.34), (2.25, -.46)], .055), wood, .024)
        oar.profile([(2.10, -.52), (2.52, -.54), (2.56, -.40), (2.12, -.42)], hull_dark, .022)
        oob = oar.export(f'{name}_long_oar')
        oob.parent = pivot

        # 7 boatmen crowded on the stern deck pushing the long bent sculling oar together (原画 02-03b / 02-04b)
        rower_offsets = [
            (-.34, -.16, '5c7c7b'), (-.32, .16, 'b48350'),
            (-.22, -.12, '586b7a'), (-.20, .14, '5c7c7b'),
            (-.10, -.15, 'b48350'), (-.08, .12, '6d7c63'),
            (.03, -.04, '5c7c7b'),
        ]
        for i, (rx, ry, rcol) in enumerate(rower_offsets):
            r = make_slotted_figure(f'{name}_rower_{i}', rcol, lean=.12, standing=True)
            r.parent = pivot
            r.location = (rx, ry, -.20)


# ---- 9. Slotted-Card Figures (按 actors.py 标准制作的人物纸偶：躯干+衣袖+双面头+双腿) ---------
def make_slotted_figure(name, coat_col, lean=.0, carry_sack=False, carry_pole=False, sitting=False, standing=False, rope_hook=False):
    root = group(name)
    # 1. Slotted Torso + Head (profile card + perpendicular front card, double-sided ink)
    body = Card()
    y0 = .18 if sitting else .22
    # Side profile torso
    body.profile([(-.072, y0), (.072, y0), (.065 - lean, .46), (-.065 - lean, .46)], coat_col, .018)
    for s in (-1, 1):
        print_line(body, (-.066 - lean * .4, y0 + .10), (.066 - lean * .4, y0 + .10), .022, bark, .013 * s)
    # Crosswise front/back torso panel tilted to match forward lean cleanly.
    first = len(body.vertices)
    body.profile([(-.070, y0), (.070, y0), (.062, .455), (-.062, .455)], coat_col, .016)
    body.turn(first, pi / 2, 0)
    for i in range(first, len(body.vertices)):
        x, y, z = body.vertices[i]
        t = max(0, min(1, (z - y0) / (.46 - y0)))
        body.vertices[i] = (x - lean * t, y, z)
    # Head profile + crosswise face card + dyed-through dark hair edges (no white cross on top!).
    hx = -lean * 1.15
    body.profile(oval(hx, .535, .054, .062), skin, .018)
    body.profile([(-.055 + hx, .548), (.055 + hx, .548), (.058 + hx, .602), (-.048 + hx, .604)],
                 hair, .022, edge_color=hair_edge)
    for s in (-1, 1):
        body.add(oval(hx - .026, .542, .009, .011, 0, 8), '2d2522', .014 * s)
    first = len(body.vertices)
    body.profile(oval(0, .535, .050, .058), skin, .016)
    body.profile([(-.052, .550), (.052, .550), (.054, .602), (-.054, .602)],
                 hair, .020, edge_color=hair_edge)
    for ex in (-.022, .022):
        body.add(oval(ex, .540, .008, .010, 0, 8), '2d2522', .013)
    body.turn(first, pi / 2, hx)

    if carry_sack:
        # Slim tied hemp grain sack resting snugly on the back below the head.
        sx, sy, sw, sh, sd = .102 - lean * .4, .30, .065, .135, .072
        body.panel([(sx - sw, sy, -sd), (sx + sw, sy, -sd), (sx + sw, sy, sd), (sx - sw, sy, sd)], sack_dark)
        body.panel([(sx - sw, sy + sh, -sd), (sx + sw, sy + sh, -sd), (sx + sw, sy + sh, sd), (sx - sw, sy + sh, sd)], sack_col)
        for s in (-1, 1):
            body.panel([(sx - sw, sy, s * sd), (sx + sw, sy, s * sd), (sx + sw, sy + sh, s * sd), (sx - sw, sy + sh, s * sd)], sack_col)
            body.panel([(sx + s * sw, sy, -sd), (sx + s * sw, sy, sd), (sx + s * sw, sy + sh, sd), (sx + s * sw, sy + sh, -sd)], sack_dark)
    if carry_pole:
        body.profile(stroke([(-.46, .44), (0, .48), (.46, .44)], .022), bamboo, .016)
        for bx in (-.40, .40):
            body.profile([(-.07 + bx, .18), (.07 + bx, .18), (.09 + bx, .30), (-.09 + bx, .30)], sack_col, .024)
            print_line(body, (bx, .30), (bx, .44), .012, bark, .016)
    bob = body.export(f'{name}_body')
    bob.parent = root

    # 2. Two Separate Sleeves / Arms (raises up to steady sack, forward to pull rope, or hangs naturally)
    for side, sy in (('l', .082), ('r', -.082)):
        arm = Card()
        if carry_sack:
            # Arms reach back and slightly down to steady the grain sack on the back.
            arm.profile([(-.028, .015), (.028, .015), (.088, -.085), (.038, -.115)], coat_col, .016)
            arm.profile(oval(.072, -.098, .022, .022), skin, .016)
        elif rope_hook:
            arm.profile([(-.03, .02), (.03, .02), (-.11, -.08), (-.14, -.03)], coat_col, .016)
            arm.profile(oval(-.13, -.06, .024, .024), skin, .016)
        else:
            arm.profile([(-.035, .02), (.035, .02), (.042, -.16), (-.048, -.15)], coat_col, .016)
            arm.profile(oval(-.01, -.17, .024, .026), skin, .016)
        aob = arm.export(f'{name}_arm_{side}')
        aob.parent = root
        aob.location = (-lean * .8, sy, .42)

    # 3. Hinged Legs & Boots (or seated legs on a stool)
    if sitting:
        stool = Card()
        stool.profile(rect(-.10, .14, .20, .035), wood, .024)
        stool.profile(rect(-.08, 0, .03, .15), wood, .020)
        stool.profile(rect(.05, 0, .03, .15), wood, .020)
        sob = stool.export(f'{name}_stool')
        sob.parent = root
        for side, sy in (('l', .036), ('r', -.036)):
            leg = Card()
            leg.profile([(-.02, .18), (.03, .18), (-.08, .12), (-.10, 0), (-.05, 0), (-.04, .11)], '443a35', .016)
            lob = leg.export(f'{name}_leg_{side}')
            lob.parent = root
            lob.location = (0, sy, 0)
    elif not standing:
        for side, sy in (('l', .034), ('r', -.034)):
            leg = Card()
            leg.profile([(-.032, -.22), (.032, -.22), (.036, 0), (-.036, 0)], '483e39', .016)
            leg.profile([(-.058, -.235), (.034, -.235), (.034, -.19), (-.048, -.19)], ink, .018)
            lob = leg.export(f'{name}_leg_{side}')
            lob.parent = root
            lob.location = (0, sy, .23)

    if rope_hook:
        hook = bpy.data.objects.new(f'{name}_rope_hook', None)
        bpy.context.collection.objects.link(hook)
        hook.parent = root
        hook.location = (-lean - .10, 0, .38)
    return root


# ---- 10. Props & Trees --------------------------------------------------------------------------
def build_props_and_trees():
    # South bank moored boat (closed deck, arched canopy with hanging laundry + boatman leaning over gunwale pouring water!)
    sk = group('skiff_wharf')
    c = Card()
    c.panel([(-.72, .10, -.30), (.72, .10, -.30), (.72, .10, .30), (-.72, .10, .30)], hull_dark)
    # Arched woven canopy shifted slightly aft (-0.42..+0.20) to leave a spacious open foredeck for the bailer!
    sk_arch = [(-.28, .26), (-.16, .48), (.0, .54), (.16, .48), (.28, .26)]
    for i in range(len(sk_arch) - 1):
        y0, z0 = sk_arch[i]
        y1, z1 = sk_arch[i + 1]
        c.panel([(-.42, z0, y0), (.20, z0, y0), (.20, z1, y1), (-.42, z1, y1)], canopy if i % 2 == 0 else canopy_dark)
    # Bamboo ribs across the skiff canopy
    for rx in (-.36, -.18, .0, .16):
        for i in range(len(sk_arch) - 1):
            y0, z0 = sk_arch[i]
            y1, z1 = sk_arch[i + 1]
            c.panel([(rx - .014, z0 + .010, y0), (rx + .014, z0 + .010, y0),
                     (rx + .014, z1 + .010, y1), (rx - .014, z1 + .010, y1)], bark)
    # Hanging drying laundry/cloths draped over the aft canopy side (原画 02-04a 船篷晾晒衣物)
    for lx0, lx1, ldrop, lcol in ((-.38, -.20, .24, 'e8dec2'), (-.18, -.03, .22, 'a4b5b0')):
        c.panel([(lx0, .48, .17), (lx1, .48, .17), (lx1, .48 - ldrop, .31), (lx0, .48 - ldrop, .31)], lcol)
        c.panel([(lx0, .54, .02), (lx1, .54, .02), (lx1, .48, .17), (lx0, .48, .17)], lcol)
    # Small balanced stern rudder & stern rail
    c.profile([(-.98, .05), (-.72, .22), (-.72, .04), (-.94, .01)], hull_dark, .022)
    c.profile(rect(-.76, .20, .04, .18), wood, .020)

    # Boatman deeply leaning forward over the +y_depth gunwale holding the tilted bucket & pouring water!
    bx = .48
    # Legs planted on open foredeck (y_depth = 0.08, z = 0.10..0.28)
    for sx in (-.036, .036):
        c.panel([(bx + sx - .022, .10, .06), (bx + sx + .022, .10, .06),
                 (bx + sx + .022, .28, .05), (bx + sx - .022, .28, .05)], '483e39')
        c.panel([(bx + sx - .022, .10, .11), (bx + sx + .022, .10, .11),
                 (bx + sx + .022, .28, .10), (bx + sx - .022, .28, .10)], '483e39')
    # Deeply bent torso leaning toward +y_depth (from y=0.05, z=0.28 to shoulders y=0.26, z=0.36)
    c.panel([(bx - .068, .28, .04), (bx + .068, .28, .04), (bx + .064, .37, .26), (bx - .064, .37, .26)], '4f6e6f')
    c.panel([(bx - .068, .22, .06), (bx + .068, .22, .06), (bx + .064, .30, .26), (bx - .064, .30, .26)], '3c5556')
    for s in (-1, 1):
        c.panel([(bx + s * .066, .22, .05), (bx + s * .066, .28, .04),
                 (bx + s * .064, .37, .26), (bx + s * .064, .30, .26)], '4f6e6f')
    # Bent head looking down at the bucket (raised slightly for clear silhouette from isometric view)
    c.panel([(bx - .044, .33, .27), (bx + .044, .33, .27), (bx + .044, .41, .33), (bx - .044, .41, .33)], skin)
    c.panel([(bx - .046, .39, .25), (bx + .046, .39, .25), (bx + .046, .44, .33), (bx - .046, .44, .33)], hair)
    for s in (-1, 1):
        c.panel([(bx + s * .044, .33, .26), (bx + s * .044, .40, .25),
                 (bx + s * .044, .41, .33), (bx + s * .044, .34, .34)], skin)
    # Two arms reaching forward & down from shoulders (y=0.25, z=0.34) directly onto the bucket sides (y=0.39, z=0.23)
    for s in (-1, 1):
        ax0, ax1 = bx + s * .064, bx + s * .058
        c.panel([(ax0 - .020, .35, .24), (ax0 + .020, .35, .24),
                 (ax1 + .018, .24, .39), (ax1 - .018, .24, .39)], '4f6e6f')
        c.panel([(ax1 - .018, .21, .37), (ax1 + .018, .21, .37),
                 (ax1 + .018, .25, .41), (ax1 - .018, .25, .41)], skin)

    # Round 8-sided tapered wooden water bucket tilted sharply downward (tilt = 2.05 rad) held cleanly by both hands!
    by, bz = .35, .25
    rb, rt, bh, tilt = .044, .058, .125, 2.05
    ct, st = cos(tilt), sin(tilt)
    def bpt(lx, ly, lz):
        ry = ly * ct + lz * st
        rz = -ly * st + lz * ct
        return (bx + lx, bz + rz, by + ry)
    segs = 8
    for i in range(segs):
        a0, a1 = i * 2 * pi / segs, (i + 1) * 2 * pi / segs
        p00, p01 = bpt(rb * cos(a0), rb * sin(a0), 0), bpt(rb * cos(a1), rb * sin(a1), 0)
        p10, p11 = bpt(rt * cos(a0), rt * sin(a0), bh), bpt(rt * cos(a1), rt * sin(a1), bh)
        c.panel([p00, p01, p11, p10], wood if i % 2 == 0 else hull_light)
        h0 = bpt((rb + (rt - rb) * .55) * cos(a0), (rb + (rt - rb) * .55) * sin(a0), bh * .55)
        h1 = bpt((rb + (rt - rb) * .55) * cos(a1), (rb + (rt - rb) * .55) * sin(a1), bh * .55)
        h2 = bpt((rb + (rt - rb) * .72) * cos(a1), (rb + (rt - rb) * .72) * sin(a1), bh * .72)
        h3 = bpt((rb + (rt - rb) * .72) * cos(a0), (rb + (rt - rb) * .72) * sin(a0), bh * .72)
        c.panel([h0, h1, h2, h3], bark)
    # Closed bucket bottom & water surface inside rim
    c.panel([bpt(rb * cos(i * 2 * pi / segs), rb * sin(i * 2 * pi / segs), 0) for i in range(segs)], bark)
    c.panel([bpt(rt * .84 * cos(i * 2 * pi / segs), rt * .84 * sin(i * 2 * pi / segs), bh * .88) for i in range(segs)], '9fd0c8')
    # Pouring water stream cascading from the tilted bucket rim down into the river (原画 02-04a 清晰倾倒水柱)
    c.panel([(bx - .028, .19, .45), (bx + .028, .19, .45), (bx + .042, .01, .53), (bx - .042, .01, .53)], 'e3f4ec')
    c.panel([(bx - .016, .18, .44), (bx + .016, .18, .44), (bx + .026, .01, .51), (bx - .026, .01, .51)], 'a8d6cb')
    ob = c.export('skiff_core')
    ob.parent = sk
    for s in (-1, 1):
        sc = Card()
        sc.profile([(-.94, .20), (-.68, .02), (.68, .02), (.96, .24), (.64, .28), (-.64, .24)], hull_light, .022)
        sob = sc.export(f'skiff_side_{s}')
        sob.parent = sk
        sob.location = (0, -s * .30, 0)
    stern_man = make_slotted_figure('skiff_crew', 'b48350', lean=.04, standing=True)
    stern_man.parent = sk
    stern_man.location = (-.60, .02, .16)
    stern_man.rotation_euler.z = pi

    # Second south-bank open wooden dinghy / punt (原画 02-04b 紧邻倒水泊舟的敞口小划子)
    sk2 = group('skiff_open')
    c2 = Card()
    c2.panel([(-.58, .09, -.24), (.58, .09, -.24), (.58, .09, .24), (-.58, .09, .24)], hull_dark)
    for tx in (-.28, .0, .28):
        c2.panel([(tx - .055, .20, -.23), (tx + .055, .20, -.23),
                  (tx + .055, .20, .23), (tx - .055, .20, .23)], bamboo)
    # Woven fishing basket & diagonal wooden paddle resting inside the open hull
    c2.panel([(-.14, .10, -.12), (.04, .10, -.12), (.04, .24, -.12), (-.14, .24, -.12)], sack_col)
    c2.panel([(-.14, .10, .06), (.04, .10, .06), (.04, .24, .06), (-.14, .24, .06)], sack_dark)
    c2.panel([(-.14, .24, -.12), (.04, .24, -.12), (.04, .24, .06), (-.14, .24, .06)], sack_col)
    c2.panel([(-.46, .22, -.08), (.48, .24, .14), (.48, .24, .19), (-.46, .22, -.03)], wood)
    ob2 = c2.export('skiff_open_core')
    ob2.parent = sk2
    for s in (-1, 1):
        sc = Card()
        sc.profile([(-.76, .18), (-.54, .02), (.54, .02), (.78, .20), (.50, .24), (-.50, .22)], hull_light, .020)
        sob = sc.export(f'skiff_open_side_{s}')
        sob.parent = sk2
        sob.location = (0, -s * .24, 0)

    # Gangplank
    gp = group('gangplank')
    c = Card()
    c.profile(rect(-.82, -.16, 1.64, .32), hull_light, .024)
    for x in (-.6, -.3, 0, .3, .6):
        print_line(c, (x, -.15), (x, .15), .022, bark, .016)
    ob = c.export('gangplank_board')
    ob.parent = gp
    ob.rotation_euler.x = pi / 2

    # Grain sack pile (fuller 3D mound of stacked grain sacks for 02-01 unloading plaza)
    pile = group('grain_pile')
    h = hinges(pile, 'grain_')
    for idx, (z, col) in enumerate(((.24, sack_col), (.08, 'bfa678'), (-.08, sack_col), (-.24, sack_dark))):
        c = Card()
        c.profile(oval(-.24, .14, .17, .14), col, .034)
        c.profile(oval(0, .14, .17, .14), sack_dark, .034)
        c.profile(oval(.24, .14, .17, .14), col, .034)
        c.profile(oval(-.12, .29, .17, .13), 'd6c298', .034)
        c.profile(oval(.14, .29, .16, .13), col, .034)
        if idx in (1, 2):
            c.profile(oval(0, .42, .16, .12), 'dfd0aa', .034)
        h(c, f'layer{idx}', 0, z, 0, delay=.08 + idx * .04)

    # Open-frame riverfront timber balustrade / revetment (镂空木护岸栏杆，取代实心深棕锯条)
    rev = group('revetment')
    h = hinges(rev, 'rev_')
    c = Card()
    for i in range(7):
        x = -1.14 + i * .38
        c.profile(rect(x - .028, 0, .056, .34), wood, .026)
    c.profile(rect(-1.20, .24, 2.40, .042), bamboo, .024)
    c.profile(rect(-1.20, .10, 2.40, .036), hull_light, .022)
    h(c, 'wall', 0, 0, 0, delay=.06)

    # Large market parasol (02-01 tavern awning umbrella with radial bamboo ribs)
    umb = group('umbrella')
    h = hinges(umb, 'umb_')
    c = Card()
    c.profile(rect(-.022, 0, .044, .78), bamboo, .022)
    for i in range(8):
        a, b = i * pi / 4, (i + 1) * pi / 4
        r = .44
        c.panel([(0, .86, 0), (r * cos(a), .68, r * sin(a)), (r * cos(b), .68, r * sin(b))],
                'c9a975' if i % 2 == 0 else 'b38f59')
        c.panel([(0, .872, 0), ((r + .01) * cos(a) - .008 * sin(a), .684, (r + .01) * sin(a) + .008 * cos(a)),
                 ((r + .01) * cos(a) + .008 * sin(a), .684, (r + .01) * sin(a) - .008 * cos(a))], bark)
    h(c, 'stand', 0, 0, 0, delay=.12)

    # Two-wheeled cargo cart with twin shafts (双车辕) to harness the draft mule cleanly (02-02)
    cart = group('cargo_cart')
    h = hinges(cart, 'cart_')
    c = Card()
    c.profile(rect(-.48, .22, .96, .26), wood, .026)
    c.panel([(-.46, .48, -.26), (.46, .48, -.26), (.46, .48, .26), (-.46, .48, .26)], sack_col)
    for s in (-1, 1):
        # Twin shafts extending to x = +1.08 on left/right sides of the mule
        c.add(rect(.44, .34, .66, .042), wood, .15 * s, .022)
        c.add(oval(0, .24, .23, .23, 0, 12), bark, .28 * s, .016)
    # Front yoke bar connecting both shafts across the mule's chest
    c.panel([(1.04, .34, -.16), (1.09, .34, -.16), (1.09, .38, .16), (1.04, .38, .16)], wood)
    h(c, 'body', 0, 0, 0, delay=.14)

    # Tall standing roadside shop signboard (原画 02-01 左上街角立式木招牌)
    sign = group('shop_sign')
    h = hinges(sign, 'sign_')
    c = Card()
    c.profile(rect(-.14, 0, .28, .08), '7a6d5c', .036)
    c.profile(rect(-.09, .08, .18, .92), '4a382c', .022)
    for s in (-1, 1):
        c.add(rect(-.068, .16, .136, .76), 'e6d5ad', .014 * s)
        for ly in (.26, .40, .54, .68, .80):
            print_line(c, (-.038, ly), (.038, ly), .020, ink, .017 * s)
    h(c, 'board', 0, 0, 0, delay=.12)

    # Roadside market stall with wine jars & baskets (02-01 铺前摊桌酒缸)
    stall = group('market_stall')
    h = hinges(stall, 'stall_')
    c = Card()
    c.profile(rect(-.42, .26, .84, .05), bamboo, .024)
    c.profile(rect(-.36, 0, .05, .27), wood, .022)
    c.profile(rect(.31, 0, .05, .27), wood, .022)
    for jx, col in ((-.24, '7d5438'), (0, '946844'), (.24, '6b472f')):
        c.profile(oval(jx, .40, .09, .11), col, .028)
        c.profile(rect(jx - .05, .49, .10, .03), 'c85a3a', .028)
    h(c, 'table', 0, 0, 0, delay=.14)

    # Riverside timber mooring post (系船木桩) with rope tie-point
    post = group('mooring_post')
    c = Card()
    c.profile(rect(-.055, 0, .11, .42), wood, .048)
    c.profile(rect(-.09, .30, .18, .045), bark, .054)
    ob = c.export('mooring_post_body')
    ob.parent = post
    tie = bpy.data.objects.new('mooring_post_tie', None)
    bpy.context.collection.objects.link(tie)
    tie.parent = post
    tie.location = (0, 0, .33)

    # Song-style wine pennant / cloth shop banner (青白/朱红布幌酒旗)
    flag = group('wine_flag')
    pole = Card()
    pole.profile(rect(-.02, 0, .04, 1.48), bamboo, .022)
    pole.profile(stroke([(0, 1.38), (.46, 1.56)], .022), bamboo, .020)
    pob = pole.export('wine_flag_pole')
    pob.parent = flag
    cloth_piv = bpy.data.objects.new('wine_flag_cloth_pivot', None)
    bpy.context.collection.objects.link(cloth_piv)
    cloth_piv.parent = flag
    cloth_piv.location = (.28, 0, 1.46)
    cl = Card()
    cl.profile([(-.16, -.46), (.16, -.42), (.18, 0), (-.16, 0)], 'dfd3b4', .012)
    for s in (-1, 1):
        cl.add(rect(-.14, -.34, .28, .26), '4b6d6c', .010 * s)
        cl.add(rect(-.14, -.44, .28, .08), 'b85337', .010 * s)
    cob = cl.export('wine_flag_cloth')
    cob.parent = cloth_piv

    # Roadside resting bench & woven basket (歇脚长凳与货筐)
    bench = group('road_bench')
    h = hinges(bench, 'bench_')
    c = Card()
    c.profile(rect(-.36, .18, .72, .045), bamboo, .030)
    c.profile(rect(-.30, 0, .045, .19), wood, .026)
    c.profile(rect(.255, 0, .045, .19), wood, .026)
    c.profile(oval(.50, .14, .11, .13), sack_col, .030)
    h(c, 'seat', 0, 0, 0, delay=.12)

    # Song-style outdoor dining table with two benches & wine pot (酒肆/茶棚门前饭桌长凳)
    tbl = group('dining_table')
    h = hinges(tbl, 'dtbl_')
    c = Card()
    # Table top & 4 legs
    c.panel([(-.26, .30, -.22), (.26, .30, -.22), (.26, .30, .22), (-.26, .30, .22)], bamboo)
    for lx in (-.21, .21):
        c.profile(rect(lx - .025, 0, .05, .30), wood, .026)
    # Two benches flanking the table
    for sz in (-.36, .36):
        c.panel([(-.28, .17, sz - .06), (.28, .17, sz - .06), (.28, .17, sz + .06), (-.28, .17, sz + .06)], hull_light)
        c.add(rect(-.24, 0, .04, .17), wood, sz, .022)
        c.add(rect(.20, 0, .04, .17), wood, sz, .022)
    # Small wine pot & two bowls on tabletop
    c.profile(oval(0, .36, .055, .065), '8c5a3c', .024)
    c.profile(oval(-.12, .33, .04, .03), cream, .020)
    c.profile(oval(.12, .33, .04, .03), cream, .020)
    h(c, 'set', 0, 0, 0, delay=.12)

    # Fortune-teller / street divination stall (街边算命卦摊：长幡+卦桌+签筒)
    ft = group('fortune_stall')
    h = hinges(ft, 'ft_')
    c = Card()
    # Tall banner pole with hanging cloth strip
    c.profile(rect(-.32, 0, .04, 1.18), bamboo, .022)
    c.profile(rect(-.30, 1.12, .26, .03), bamboo, .020)
    c.profile(rect(-.26, .62, .20, .50), 'dfd2b2', .014)
    for s in (-1, 1):
        for ly in (.72, .84, .96, 1.04):
            print_line(c, (-.21, ly), (-.11, ly), .018, ink, .010 * s)
    # Low fortune table + cloth drape + bamboo slip cup
    c.profile(rect(-.10, .28, .54, .045), wood, .024)
    c.profile(rect(-.06, 0, .045, .28), wood, .022)
    c.profile(rect(.36, 0, .045, .28), wood, .022)
    c.profile(rect(.02, .10, .30, .18), '4b6d6c', .018)
    c.profile(rect(.12, .32, .06, .10), bamboo, .022)
    h(c, 'booth', 0, 0, 0, delay=.12)

    # Song single-wheel handcart / wheelbarrow loaded with goods (独轮手推车)
    wb = group('wheelbarrow')
    h = hinges(wb, 'wb_')
    c = Card()
    c.profile(oval(0, .22, .22, .22, 0, 12), bark, .022)
    c.profile(rect(-.56, .24, .92, .045), wood, .026)
    c.profile(rect(-.48, 0, .04, .25), wood, .022)
    c.profile(rect(-.22, .28, .48, .22), sack_col, .034)
    c.profile(oval(.02, .52, .18, .12), 'c9b385', .032)
    h(c, 'cart', 0, 0, 0, delay=.12)

    # 02-01 Unloading boss sitting ON a grain sack, arm stretched out pointing at porters (坐粮袋指点老板)
    boss = group('unloading_boss')
    c = Card()
    # Plump grain sack seat (crossed cards for 3D fullness from every view)
    c.profile(oval(0, .14, .22, .14), sack_col, .055)
    c.profile(oval(-.18, .12, .14, .11), sack_dark, .048)
    first = len(c.vertices)
    c.profile(oval(0, .14, .18, .13), sack_col, .045)
    c.turn(first, pi / 2, 0)
    # Seated bearded boss leaning forward in brown robe (slotted cross-cards + waist sash)
    c.profile([(-.08, .22), (.08, .22), (.05, .48), (-.10, .48)], '7d583c', .022)
    for s in (-1, 1):
        print_line(c, (-.08, .31), (.07, .31), .024, bark, .015 * s)
    c.profile(oval(-.04, .55, .055, .062), skin, .020)
    c.profile([(-.10, .56), (.02, .56), (.03, .61), (-.09, .61)], hair, .022, edge_color=hair_edge)
    first = len(c.vertices)
    c.profile([(-.075, .22), (.075, .22), (.065, .48), (-.065, .48)], '7d583c', .018)
    c.profile(oval(0, .55, .050, .058), skin, .018)
    c.profile([(-.052, .56), (.052, .56), (.054, .61), (-.054, .61)], hair, .020, edge_color=hair_edge)
    c.turn(first, pi / 2, -.02)
    # Extended pointing arm reaching forward (-X) toward the grain porters!
    c.profile([(-.04, .42), (-.26, .45), (-.26, .40), (-.04, .36)], '7d583c', .018)
    c.profile(oval(-.28, .425, .024, .022), skin, .018)
    # Seated legs tucked on sack
    c.profile([(-.14, .22), (.02, .22), (-.06, .04), (-.16, .04)], '483e39', .020)
    ob = c.export('unloading_boss_body')
    ob.parent = boss

    # 02-01 Greeting pair shaking/clasping hands right behind the grain pile (拱手握手寒暄二人)
    gp = group('greeting_pair')
    c = Card()
    # Left man leaning slightly right (+X) extending hand (with crosswise slotted torso & head)
    c.profile([(-.26, .20), (-.13, .20), (-.11, .45), (-.24, .45)], 'c8b996', .020)
    c.profile(oval(-.16, .52, .050, .058), skin, .018)
    c.profile([(-.21, .53), (-.11, .53), (-.11, .58), (-.21, .58)], hair, .020, edge_color=hair_edge)
    c.profile([(-.24, 0), (-.18, 0), (-.18, .21), (-.24, .21)], '483e39', .018)
    c.profile([(-.16, 0), (-.10, 0), (-.12, .21), (-.18, .21)], '483e39', .018)
    first = len(c.vertices)
    c.profile([(-.062, .20), (.062, .20), (.056, .45), (-.056, .45)], 'c8b996', .016)
    c.profile(oval(0, .52, .046, .054), skin, .016)
    c.profile([(-.048, .53), (.048, .53), (.050, .58), (-.050, .58)], hair, .018, edge_color=hair_edge)
    c.turn(first, pi / 2, -.18)
    # Right man (capped traveler with scroll/bundle over shoulder) leaning left (-X) clasping hands!
    c.profile([(.11, .20), (.24, .20), (.22, .45), (.09, .45)], '586b7a', .020)
    c.profile(oval(.14, .52, .050, .058), skin, .018)
    c.profile([(.08, .54), (.20, .54), (.21, .60), (.09, .60)], hair, .020, edge_color=hair_edge)
    c.profile([(.18, .44), (.24, .44), (.28, .64), (.22, .64)], bamboo, .016)
    c.profile([(.10, 0), (.16, 0), (.18, .21), (.12, .21)], '483e39', .018)
    c.profile([(.18, 0), (.24, 0), (.24, .21), (.18, .21)], '483e39', .018)
    first = len(c.vertices)
    c.profile([(-.062, .20), (.062, .20), (.056, .45), (-.056, .45)], '586b7a', .016)
    c.profile(oval(0, .52, .046, .054), skin, .016)
    c.profile([(-.048, .54), (.048, .54), (.050, .60), (-.050, .60)], hair, .018, edge_color=hair_edge)
    c.turn(first, pi / 2, .16)
    # Clasped arms bridging the two figures in the middle!
    c.profile([(-.12, .38), (.10, .38), (.10, .33), (-.12, .33)], '7d6c58', .018)
    c.profile(oval(-.01, .355, .030, .026), skin, .020)
    gob = c.export('greeting_pair_body')
    gob.parent = gp


build_river_tavern()
build_tea_shed()
build_street_shop()
build_street_shop_tall()
build_open_shop('open_shop', w=2.65, d=1.18, hh=.92, peak=.42)
build_open_shop('open_shop_wide', w=3.00, d=1.24, hh=.98, peak=.44)
build_hill_pavilion()
build_warehouse()
build_cailou()
build_water_pavilion()
build_barge('barge_dock', length=3.45, width=1.00)
build_barge('barge_mast', length=3.80, width=1.08, has_mast=True)
build_barge('barge_scull', length=3.20, width=.94, has_oar=True)
build_props_and_trees()

make_slotted_figure('porter', '5c7c7b', lean=.07, carry_sack=True)
make_slotted_figure('tracker', 'b88b54', lean=.12, rope_hook=True)
make_slotted_figure('peddler', '6d7c63', lean=.03, carry_pole=True)
make_slotted_figure('patron', '8a6045', sitting=True)
make_slotted_figure('townsfolk', '586b7a', lean=.0)

OUT.parent.mkdir(parents=True, exist_ok=True)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
with TemporaryDirectory(dir=None if '--check' in args else OUT.parent) as folder:
    tmp = Path(folder) / OUT.name
    result = bpy.ops.export_scene.gltf(
        filepath=str(tmp), export_format='GLB', export_yup=True,
        export_extras=True, export_texcoords=True, export_vertex_color='ACTIVE'
    )
    data = tmp.read_bytes()
    if 'FINISHED' not in result or struct.unpack('<4sII', data[:12]) != (b'glTF', 2, len(data)):
        raise RuntimeError('Incomplete wharf GLB export')
    if '--check' in args:
        if data != OUT.read_bytes():
            raise RuntimeError('Wharf GLB differs from the runtime model')
        print('Verified wharf GLB', len(data))
    else:
        tmp.replace(OUT)
        print('Exported wharf GLB', len(data))
