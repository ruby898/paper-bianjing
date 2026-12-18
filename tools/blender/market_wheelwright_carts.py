"""Build Chapter 04 Track C (04-05 修车铺与蓝布凉棚酒肆 + 04-06 街心双篷大车与夹街铺面)
cut-paper assets with Blender in background mode.

Assets exported to public/scenes/04-riverside-market/wheelwright_carts.glb:
  - wheelwright_shop     : 04-05 A-grade open-front wheelwright shop + gnarled bare tree, giant flat spoked wheel,
                           bending hammerer, seated bench craftsman, leaning spare wheel, 2 hanging woven baskets,
                           scattered spokes/timber/tools, south parts table & helper
  - storyteller_crowd    : 04-05 Seated dark-robed storyteller on ground mat + staggered two-tier semicircle of 15 onlookers
                           (front backs, back faces, varied Song robes/caps, one holding a child)
  - branch_lane_north    : 04-05 North-end shallow open shop + 2 pack donkeys laden with square mats + short-tunic drover
  - foodbox_carrier      : 04-05 Iconic man carrying tall stack of 4 round food boxes on head + folding stool in right hand
  - pole_walker          : 04-05 Back-facing pedestrian carrying short shoulder pole with cloth bundle into branch lane
  - blue_awning_tavern   : 04-05 A-grade NW heavy grey-tile house + lush canopy backdrop + distinctive blue-grey wavy pleated
                           cloth awning over open ground floor (6 tables, benches, dishes, 7 seated diners/staff,
                           white-ground black-ink vertical ruled menu board on center pillar)
  - parked_tassel_cart   : 04-05/04-06 Shared unhitched high-spoked-wheel double-peak felt-tassel domed canopy cart + barrel
  - parked_sedan         : 04-05/04-06 Shared black-top openwork lattice single-person sedan with long east poles + attendant
  - horse_donkey_group   : 04-05/04-06 Shared saddled horse (ochre-red saddle) + small donkey + 5 varied figures
                           (bearded felt-hat merchant, boy, bending donkey groom, onlooker, sack-tier)
  - double_ox_tassel_cart: 04-06 A-grade diagonal heavy double-ox double-peak felt-tassel domed canopy cart + 2 muscular oxen
                           (lead horned ox + shaft ox) + 3 attendants (north driver, south shaft-walker, rear pusher)
  - cart_tail_followers  : 04-06 Black felt-hat robed rider on horseback + walking attendant + stacked square bamboo-cage porter
  - sw_open_shop         : 04-06 SW grey-tile house + big flat round umbrella with hanging vertical plaque + open storefront
                           (tables, counter, jars, shopkeeper, small child peeking over front table)
  - se_gable_hall        : 04-06 SE stately grey-tile hall with exposed timber gable truss & slatted balcony window,
                           north diamond-lattice bamboo awning + bearded black-capped man behind it, + low rolled-ridge roofs

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_wheelwright_carts.py -- --check
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_wheelwright_carts.py -- --check --render /path/to/scratch
"""
import sys
from math import cos, hypot, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, export_glb, group, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/04-riverside-market/wheelwright_carts.glb'

# ---- Song-scroll cut-paper color palette -------------------------------------------------------
rim = 'efdbaf'
ink = '3b2e26'
wood = '684532'
wood_dark = '49362c'
wood_light = '9c7852'
cream = 'ede3c4'
wall_warm = 'dfd0ad'
tile = '526064'
tile_dark = '394448'
tile_mid = '6c7b7e'
thatch = 'b59865'
thatch_dark = '896e43'
thatch_light = 'd2b782'
bamboo = 'c9a262'
bamboo_dark = '997640'
mat_col = 'd8c394'
mat_dark = 'a68d60'
sack_col = 'cbb488'
sack_dark = '9c8359'
skin = 'e2b285'
skin_tan = 'cf9a6c'
hair = '352d2f'
hair_edge = '4d4140'
robe_dark = '3f4a52'
robe_blue = '637c82'
robe_ochre = 'b88e5a'
robe_cream = 'dfd3b4'
robe_brown = '7a5842'
robe_sage = '6b7b66'
iron = '5c6266'
ox_col = '7b5539'
ox_dark = '563925'
ox_belly = '9c7454'
horse_col = '8b6a4e'
horse_dark = '5c4330'
donkey_col = '8f8578'
donkey_dark = '645c52'
saddle_red = 'a84c35'
saddle_gold = 'c89b54'
awning_blue = '587382'
awning_blue_dark = '405663'
awning_blue_light = '728f9e'
felt_col = '786044'
felt_dark = '56432e'
felt_light = '9c805d'
umbrella_col = 'c8ad7c'
umbrella_dark = '8f7349'
bark_col = '59473a'
bark_dark = '3e3128'
foliage_mid = '6f7d5b'
foliage_dark = '4f5c41'
foliage_light = '8a9670'
paper_white = 'f2ead6'


# ---- Core 3D cut-paper geometry helpers (never emit coplanar duplicate faces) ------------------
def add_box_3d(c, cx, y0, cz, sx, sy, sz, col_top, col_side, col_end=None, yaw=0.0):
    """3D box in Three.js coords (x, y_up, z_depth), optionally rotated around Y by yaw."""
    if col_end is None:
        col_end = col_side
    hx, hz = sx / 2, sz / 2
    y1 = y0 + sy
    ca, sa = cos(yaw), sin(yaw)

    def pt(lx, ly, lz):
        if yaw == 0.0:
            return (cx + lx, ly, cz + lz)
        return (cx + lx * ca - lz * sa, ly, cz + lx * sa + lz * ca)

    # Top & bottom
    c.panel([pt(-hx, y1, -hz), pt(hx, y1, -hz), pt(hx, y1, hz), pt(-hx, y1, hz)], col_top)
    c.panel([pt(-hx, y0, hz), pt(hx, y0, hz), pt(hx, y0, -hz), pt(-hx, y0, -hz)], col_end)
    # Front (+z) & back (-z)
    c.panel([pt(-hx, y0, hz), pt(hx, y0, hz), pt(hx, y1, hz), pt(-hx, y1, hz)], col_side)
    c.panel([pt(hx, y0, -hz), pt(-hx, y0, -hz), pt(-hx, y1, -hz), pt(hx, y1, -hz)], col_side)
    # Left (-x) & right (+x)
    c.panel([pt(-hx, y0, -hz), pt(-hx, y0, hz), pt(-hx, y1, hz), pt(-hx, y1, -hz)], col_end)
    c.panel([pt(hx, y0, hz), pt(hx, y0, -hz), pt(hx, y1, -hz), pt(hx, y1, hz)], col_end)


def add_post(c, x, z, y0, y1, r=0.025, col=wood):
    add_box_3d(c, x, y0, z, r * 2, y1 - y0, r * 2, wood_dark, col, wood_dark)


def add_beam_3d(c, p0, p1, half_w, half_h, col_top, col_side=None):
    """3D rectangular beam from Three.js point p0=(x,y,z) to p1=(x,y,z)."""
    if col_side is None:
        col_side = col_top
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    hl = hypot(dx, dz)
    if hl < 1e-5:
        nx, nz = 1.0, 0.0
    else:
        nx, nz = -dz / hl, dx / hl
    wx, wz = nx * half_w, nz * half_w
    # Top face
    c.panel([(p0[0] - wx, p0[1] + half_h, p0[2] - wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] - wz)], col_top)
    # Bottom face
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz)], col_side)
    # Side faces
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz)], col_side)
    c.panel([(p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p0[0] - wx, p0[1] + half_h, p0[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] - wz)], col_side)


def add_spoked_wheel_vertical(c, cx, cy, cz, radius=0.48, spokes=16, thickness=0.042, axis='z', yaw=0.0):
    """High-detail Song openwork spoked wooden cart wheel (vertical plane, axle along local Z or X)."""
    ca, sa = cos(yaw), sin(yaw)

    def xform(lx, ly, lz):
        if axis == 'x':
            lx, lz = lz, -lx
        rx = lx * ca - lz * sa
        rz = lx * sa + lz * ca
        return (cx + rx, cy + ly, cz + rz)

    r_out = radius
    r_in = radius - 0.052
    ht = thickness * 0.5
    segs = max(16, spokes)
    # Rim segments (outer tread + front/back faces, no duplicate coplanar faces)
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        c0, s0 = cos(a0), sin(a0)
        c1, s1 = cos(a1), sin(a1)
        # Outer iron-rimmed tread
        c.panel([xform(r_out * c0, r_out * s0, -ht), xform(r_out * c1, r_out * s1, -ht),
                 xform(r_out * c1, r_out * s1, ht), xform(r_out * c0, r_out * s0, ht)], iron)
        # Inner rim face
        c.panel([xform(r_in * c1, r_in * s1, -ht), xform(r_in * c0, r_in * s0, -ht),
                 xform(r_in * c0, r_in * s0, ht), xform(r_in * c1, r_in * s1, ht)], wood_dark)
        # Front & back rim rings
        c.panel([xform(r_in * c0, r_in * s0, ht), xform(r_out * c0, r_out * s0, ht),
                 xform(r_out * c1, r_out * s1, ht), xform(r_in * c1, r_in * s1, ht)], wood)
        c.panel([xform(r_out * c0, r_out * s0, -ht), xform(r_in * c0, r_in * s0, -ht),
                 xform(r_in * c1, r_in * s1, -ht), xform(r_out * c1, r_out * s1, -ht)], wood)

    # Central wooden hub (车毂)
    r_hub = radius * 0.16
    hub_h = ht * 2.4
    for i in range(8):
        a0 = 2 * pi * i / 8
        a1 = 2 * pi * (i + 1) / 8
        c.panel([xform(r_hub * cos(a0), r_hub * sin(a0), -hub_h),
                 xform(r_hub * cos(a1), r_hub * sin(a1), -hub_h),
                 xform(r_hub * cos(a1), r_hub * sin(a1), hub_h),
                 xform(r_hub * cos(a0), r_hub * sin(a0), hub_h)], wood_dark)
    c.panel([xform(r_hub * cos(2 * pi * i / 8), r_hub * sin(2 * pi * i / 8), hub_h) for i in range(8)], wood_light)
    c.panel([xform(r_hub * cos(2 * pi * i / 8), r_hub * sin(2 * pi * i / 8), -hub_h) for i in range(7, -1, -1)], wood_light)

    # Openwork spokes
    for i in range(spokes):
        a = 2 * pi * i / spokes
        p0 = xform(r_hub * 0.85 * cos(a), r_hub * 0.85 * sin(a), 0.0)
        p1 = xform((r_in + 0.01) * cos(a), (r_in + 0.01) * sin(a), 0.0)
        add_beam_3d(c, p0, p1, 0.011, 0.011, wood_light, wood)


def add_spoked_wheel_flat(c, cx, y0, cz, radius=0.56, spokes=14, rim_h=0.055):
    """Giant spoked wooden wheel lying flat on the ground (04-05 修车铺平放巨型车轮)."""
    r_out = radius
    r_in = radius - 0.068
    y1 = y0 + rim_h
    segs = max(16, spokes)
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        c0, s0 = cos(a0), sin(a0)
        c1, s1 = cos(a1), sin(a1)
        # Top rim ring
        c.panel([(cx + r_in * c0, y1, cz + r_in * s0), (cx + r_out * c0, y1, cz + r_out * s0),
                 (cx + r_out * c1, y1, cz + r_out * s1), (cx + r_in * c1, y1, cz + r_in * s1)], wood_light)
        # Outer rim wall
        c.panel([(cx + r_out * c0, y0, cz + r_out * s0), (cx + r_out * c1, y0, cz + r_out * s1),
                 (cx + r_out * c1, y1, cz + r_out * s1), (cx + r_out * c0, y1, cz + r_out * s0)], wood)
        # Inner rim wall
        c.panel([(cx + r_in * c1, y0, cz + r_in * s1), (cx + r_in * c0, y0, cz + r_in * s0),
                 (cx + r_in * c0, y1, cz + r_in * s0), (cx + r_in * c1, y1, cz + r_in * s1)], wood_dark)

    # Tall central hub protruding upward
    r_hub = radius * 0.17
    yh = y0 + rim_h * 2.6
    for i in range(10):
        a0 = 2 * pi * i / 10
        a1 = 2 * pi * (i + 1) / 10
        c.panel([(cx + r_hub * cos(a0), y0, cz + r_hub * sin(a0)),
                 (cx + r_hub * cos(a1), y0, cz + r_hub * sin(a1)),
                 (cx + r_hub * cos(a1), yh, cz + r_hub * sin(a1)),
                 (cx + r_hub * cos(a0), yh, cz + r_hub * sin(a0))], wood_dark)
    c.panel([(cx + r_hub * cos(2 * pi * i / 10), yh, cz + r_hub * sin(2 * pi * i / 10)) for i in range(10)], wood)
    # Axle hole accent
    r_hole = r_hub * 0.42
    c.panel([(cx + r_hole * cos(2 * pi * i / 8), yh + 0.004, cz + r_hole * sin(2 * pi * i / 8)) for i in range(8)], ink)

    # Radial spokes
    ym = y0 + rim_h * 0.55
    for i in range(spokes):
        a = 2 * pi * i / spokes
        p0 = (cx + r_hub * 0.9 * cos(a), ym, cz + r_hub * 0.9 * sin(a))
        p1 = (cx + (r_in + 0.01) * cos(a), ym, cz + (r_in + 0.01) * sin(a))
        add_beam_3d(c, p0, p1, 0.013, 0.013, wood_light, wood)


def add_tassel_canopy(c, cx, y_base, cz, length=1.35, width=0.88, dome_h=0.58, fringe_h=0.22):
    """Double-peak felt-tassel domed canopy (双峰流苏毛毡穹顶篷车) with notched layered fringe."""
    hl = length * 0.5
    hw = width * 0.5
    # Profile along length (X): double-peak wave (slightly dipped ends + raised central crown with twin shoulders)
    nx = 10
    nz = 6
    xs = [-hl + length * i / nx for i in range(nx + 1)]

    def crown_y(x, z):
        u = abs(x) / max(0.01, hl)
        # Double-peak silhouette: flat-arched main crown with flared eave shoulders at ends
        long_profile = 1.0 - 0.12 * (u ** 2) + 0.08 * sin(u * pi * 2.0) * (1.0 - 0.35 * u)
        if u > 0.78:
            long_profile -= (u - 0.78) * 1.45
        v = abs(z) / max(0.01, hw)
        cross_profile = max(0.0, 1.0 - (v ** 1.75))
        return y_base + dome_h * max(0.0, long_profile) * cross_profile

    # Build arched felt shell quads (single-sided; paper material is DoubleSide)
    zs = [-hw + width * j / nz for j in range(nz + 1)]
    for i in range(nx):
        for j in range(nz):
            x0, x1 = xs[i], xs[i + 1]
            z0, z1 = zs[j], zs[j + 1]
            col = felt_col if (i + j) % 2 == 0 else felt_dark
            if j == nz // 2 or j == nz // 2 - 1:
                col = felt_light if i % 2 == 0 else felt_col
            c.panel([
                (cx + x0, crown_y(x0, z0), cz + z0),
                (cx + x1, crown_y(x1, z0), cz + z0),
                (cx + x1, crown_y(x1, z1), cz + z1),
                (cx + x0, crown_y(x0, z1), cz + z1),
            ], col)

    # Ridge spine seam along top (contained cleanly inside central dome)
    add_beam_3d(c, (cx - hl * 0.62, y_base + dome_h * 0.98, cz),
                (cx + hl * 0.62, y_base + dome_h * 0.98, cz), 0.022, 0.016, felt_dark, ink)

    # Crisp notched layered tassel fringe around all 4 sides (毛毡垂须剪齿流苏)
    tooth_n_x = 16
    for side_z in (-1, 1):
        z_edge = cz + side_z * (hw + 0.025)
        for i in range(tooth_n_x):
            x0 = cx - hl - 0.02 + (length + 0.04) * i / tooth_n_x
            x1 = cx - hl - 0.02 + (length + 0.04) * (i + 1) / tooth_n_x
            xm = 0.5 * (x0 + x1)
            drop = fringe_h * (0.90 + 0.18 * ((i * 7) % 3) / 2.0)
            col = felt_light if i % 2 == 0 else felt_dark
            # Upper skirt strip
            c.panel([
                (x0, y_base + 0.04, z_edge),
                (x1, y_base + 0.04, z_edge),
                (x1, y_base - drop * 0.58, z_edge + side_z * 0.02),
                (x0, y_base - drop * 0.58, z_edge + side_z * 0.02),
            ], felt_col if i % 2 == 0 else felt_dark)
            # Pointed tassel notch below
            c.panel([
                (x0 + 0.006, y_base - drop * 0.55, z_edge + side_z * 0.022),
                (x1 - 0.006, y_base - drop * 0.55, z_edge + side_z * 0.022),
                (xm, y_base - drop, z_edge + side_z * 0.032),
            ], col)

    tooth_n_z = 9
    for side_x in (-1, 1):
        x_edge = cx + side_x * (hl + 0.025)
        for j in range(tooth_n_z):
            z0 = cz - hw - 0.01 + (width + 0.02) * j / tooth_n_z
            z1 = cz - hw - 0.01 + (width + 0.02) * (j + 1) / tooth_n_z
            zm = 0.5 * (z0 + z1)
            drop = fringe_h * (0.85 + 0.16 * (j % 2))
            c.panel([
                (x_edge, y_base + 0.04, z0),
                (x_edge, y_base + 0.04, z1),
                (x_edge + side_x * 0.02, y_base - drop * 0.58, z1),
                (x_edge + side_x * 0.02, y_base - drop * 0.58, z0),
            ], felt_dark if j % 2 == 0 else felt_col)
            c.panel([
                (x_edge + side_x * 0.022, y_base - drop * 0.55, z0 + 0.005),
                (x_edge + side_x * 0.022, y_base - drop * 0.55, z1 - 0.005),
                (x_edge + side_x * 0.032, y_base - drop, zm),
            ], felt_light if j % 2 == 0 else felt_dark)


def add_table_and_benches(c, cx, cz, tw=0.48, td=0.34, th=0.29, benches='lr', dishes=True):
    """Song wooden dining table with benches and ceramic dishes."""
    add_box_3d(c, cx, th - 0.024, cz, tw, 0.026, td, wood_light, wood, wood_dark)
    add_box_3d(c, cx, th - 0.068, cz, tw - 0.06, 0.044, td - 0.06, wood_dark, wood_dark)
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, cx + sx * (tw * 0.44), cz + sz * (td * 0.42), 0.0, th - 0.02, 0.015, wood)
    if dishes:
        add_box_3d(c, cx - 0.06, th + 0.002, cz - 0.02, 0.042, 0.072, 0.042, cream, 'c7bda3', '9c927a')
        add_box_3d(c, cx + 0.07, th + 0.002, cz + 0.03, 0.050, 0.024, 0.050, cream, 'd5ccb2')
        add_box_3d(c, cx - 0.01, th + 0.002, cz + 0.07, 0.045, 0.022, 0.045, cream, 'd5ccb2')
    if 'l' in benches:
        bx = cx - tw * 0.5 - 0.13
        add_box_3d(c, bx, 0.16, cz, 0.10, 0.022, td * 0.94, wood_light, wood)
        for sz in (-1, 1):
            add_post(c, bx, cz + sz * td * 0.36, 0.0, 0.16, 0.013, wood_dark)
    if 'r' in benches:
        bx = cx + tw * 0.5 + 0.13
        add_box_3d(c, bx, 0.16, cz, 0.10, 0.022, td * 0.94, wood_light, wood)
        for sz in (-1, 1):
            add_post(c, bx, cz + sz * td * 0.36, 0.0, 0.16, 0.013, wood_dark)
    if 'f' in benches:
        bz = cz + td * 0.5 + 0.13
        add_box_3d(c, cx, 0.16, bz, tw * 0.90, 0.022, 0.10, wood_light, wood)
        for sx in (-1, 1):
            add_post(c, cx + sx * tw * 0.36, bz, 0.0, 0.16, 0.013, wood_dark)


def add_umbrella(c, cx, cz, pole_h=0.92, radius=0.52, dome_h=0.14, flat_top=True, segs=12):
    """Song wide flat-top round paper umbrella."""
    add_post(c, cx, cz, 0.0, pole_h + dome_h * 0.5, 0.018, wood)
    y_rim = pole_h
    y_top = pole_h + dome_h
    r_top = radius * (0.28 if flat_top else 0.05)
    if flat_top:
        c.panel([(cx + r_top * cos(2 * pi * i / segs), y_top, cz + r_top * sin(2 * pi * i / segs))
                 for i in range(segs)], umbrella_dark)
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        col = umbrella_col if i % 2 == 0 else umbrella_dark
        p0 = (cx + radius * cos(a0), y_rim, cz + radius * sin(a0))
        p1 = (cx + radius * cos(a1), y_rim, cz + radius * sin(a1))
        t0 = (cx + r_top * cos(a0), y_top, cz + r_top * sin(a0))
        t1 = (cx + r_top * cos(a1), y_top, cz + r_top * sin(a1))
        c.panel([p0, p1, t1, t0], col)
        c.panel([p0, p1, (p1[0], y_rim - 0.036, p1[2]), (p0[0], y_rim - 0.036, p0[2])], wood_dark)


def add_mini_person(c, cx, y0, cz, yaw=0.0, coat=robe_blue, trousers='463d38',
                    seated=False, cross_legged=False, hat='cap',
                    lean_fwd=0.0, arms='down', bearded=False, scale=1.0):
    """Crisp 3D faceted cut-paper Song figure at (cx, y0, cz) facing local +X rotated by yaw."""
    ca, sa = cos(yaw), sin(yaw)

    def xform(lx, ly, lz):
        rx = lx * ca - lz * sa
        rz = lx * sa + lz * ca
        return (cx + rx * scale, y0 + ly * scale, cz + rz * scale)

    def box(lx, ly0, lz, sx, sy, sz, ct, cs, ce=None):
        if ce is None:
            ce = cs
        hx, hz = sx / 2, sz / 2
        ly1 = ly0 + sy
        c.panel([xform(lx - hx, ly1, lz - hz), xform(lx + hx, ly1, lz - hz),
                 xform(lx + hx, ly1, lz + hz), xform(lx - hx, ly1, lz + hz)], ct)
        c.panel([xform(lx + hx, ly0, lz - hz), xform(lx + hx, ly0, lz + hz),
                 xform(lx + hx, ly1, lz + hz), xform(lx + hx, ly1, lz - hz)], cs)
        c.panel([xform(lx - hx, ly0, lz + hz), xform(lx - hx, ly0, lz - hz),
                 xform(lx - hx, ly1, lz - hz), xform(lx - hx, ly1, lz + hz)], cs)
        c.panel([xform(lx - hx, ly0, lz - hz), xform(lx + hx, ly0, lz - hz),
                 xform(lx + hx, ly1, lz - hz), xform(lx - hx, ly1, lz - hz)], ce)
        c.panel([xform(lx + hx, ly0, lz + hz), xform(lx - hx, ly0, lz + hz),
                 xform(lx - hx, ly1, lz + hz), xform(lx + hx, ly1, lz + hz)], ce)

    def limb(p0, p1, r, col):
        add_beam_3d(c, xform(*p0), xform(*p1), r * scale, r * scale, col, col)

    if cross_legged:
        # Seated on ground mat (说书人)
        box(0.0, 0.02, 0.0, 0.16, 0.08, 0.22, coat, coat, wood_dark)
        torso_y0 = 0.09
        torso_h = 0.25
    elif seated:
        hip_y = 0.185
        box(0.0, hip_y - 0.02, 0.0, 0.11, 0.06, 0.13, coat, coat)
        for sz in (-0.042, 0.042):
            limb((0.02, hip_y, sz), (0.11, hip_y - 0.01, sz), 0.024, trousers)
            limb((0.11, hip_y - 0.01, sz), (0.11, 0.01, sz), 0.021, trousers)
        torso_y0 = hip_y + 0.02
        torso_h = 0.24
    else:
        stride = 0.065 if lean_fwd > 0.06 else 0.022
        limb((-stride, 0.01, -0.042), (0.0, 0.23, -0.042), 0.025, trousers)
        limb((stride, 0.01, 0.042), (0.0, 0.23, 0.042), 0.025, trousers)
        box(-stride + 0.015, 0.0, -0.042, 0.072, 0.025, 0.042, ink, ink)
        box(stride + 0.015, 0.0, 0.042, 0.072, 0.025, 0.042, ink, ink)
        torso_y0 = 0.22
        torso_h = 0.25

    sh_x = lean_fwd
    sh_y = torso_y0 + torso_h
    box(lean_fwd * 0.28, torso_y0, 0.0, 0.115, torso_h * 0.46, 0.145, coat, coat, wood_dark)
    box(lean_fwd * 0.78, torso_y0 + torso_h * 0.40, 0.0, 0.108, torso_h * 0.62, 0.155, coat, coat, coat)

    # Head & hat
    hx = sh_x + 0.025 + lean_fwd * 0.18
    hy = sh_y + 0.055
    box(hx, hy - 0.044, 0.0, 0.086, 0.092, 0.086, skin, skin, skin)
    if bearded:
        box(hx + 0.032, hy - 0.052, 0.0, 0.040, 0.044, 0.074, hair, hair)
    if hat == 'wide_felt':
        # Iconic Song wide-brimmed black felt hat (黑色大檐毡帽)
        box(hx, hy + 0.026, 0.0, 0.185, 0.022, 0.185, hair, hair, hair_edge)
        box(hx - 0.005, hy + 0.048, 0.0, 0.105, 0.068, 0.105, hair, hair, hair_edge)
    elif hat == 'futou':
        # Song scholar/official futou cap
        box(hx - 0.005, hy + 0.028, 0.0, 0.098, 0.062, 0.098, hair, hair, hair_edge)
        box(hx - 0.010, hy + 0.048, 0.0, 0.024, 0.014, 0.195, hair, hair)
    elif hat == 'tall':
        box(hx, hy + 0.028, 0.0, 0.102, 0.024, 0.102, hair, hair)
        box(hx - 0.005, hy + 0.050, 0.0, 0.076, 0.085, 0.076, hair, hair, hair_edge)
    elif hat == 'child':
        box(hx - 0.005, hy + 0.024, 0.0, 0.088, 0.036, 0.088, hair, hair)
        for sz in (-0.042, 0.042):
            box(hx - 0.01, hy + 0.048, sz, 0.034, 0.030, 0.034, hair, hair)
    else:
        box(hx - 0.005, hy + 0.024, 0.0, 0.092, 0.038, 0.092, hair, hair, hair_edge)
        box(hx - 0.026, hy + 0.056, 0.0, 0.040, 0.030, 0.040, hair, hair)

    # Arms
    if arms == 'clasped':
        for sz in (-0.082, 0.082):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.085, sh_y - 0.10, sz * 0.25), 0.023, coat)
    elif arms == 'reach_down':
        for sz in (-0.082, 0.082):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.16, sh_y - 0.22, sz * 0.45), 0.023, coat)
            box(sh_x + 0.16, sh_y - 0.23, sz * 0.45, 0.036, 0.036, 0.036, skin, skin)
    elif arms == 'push_up':
        for sz in (-0.085, 0.085):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.13, sh_y + 0.16, sz * 0.65), 0.024, coat)
            box(sh_x + 0.13, sh_y + 0.16, sz * 0.65, 0.038, 0.038, 0.036, skin, skin)
    elif arms == 'forward':
        for sz in (-0.082, 0.082):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.15, sh_y - 0.05, sz * 0.65), 0.023, coat)
            box(sh_x + 0.15, sh_y - 0.06, sz * 0.65, 0.036, 0.036, 0.036, skin, skin)
    elif arms == 'gesture':
        limb((sh_x, sh_y - 0.02, -0.082), (sh_x + 0.14, sh_y + 0.04, -0.06), 0.023, coat)
        box(sh_x + 0.14, sh_y + 0.04, -0.06, 0.036, 0.036, 0.036, skin, skin)
        limb((sh_x, sh_y - 0.02, 0.082), (sh_x + 0.09, sh_y - 0.08, 0.06), 0.023, coat)
    elif arms == 'carry_right':
        limb((sh_x, sh_y - 0.02, -0.082), (sh_x + 0.04, sh_y - 0.15, -0.095), 0.022, coat)
        limb((sh_x, sh_y - 0.02, 0.082), (sh_x + 0.05, sh_y - 0.18, 0.11), 0.022, coat)
        box(sh_x + 0.05, sh_y - 0.19, 0.11, 0.034, 0.034, 0.034, skin, skin)
    else:
        for sz in (-0.082, 0.082):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.03, sh_y - 0.16, sz * 1.05), 0.022, coat)


def add_quadruped(c, cx, y0, cz, yaw=0.0, kind='donkey', head_turn=0.0, scale=1.0,
                  with_saddle=False, with_packs=False, skip_head=False):
    """Build a crisp faceted cut-paper ox, horse, or donkey facing local +X rotated by yaw."""
    ca, sa = cos(yaw), sin(yaw)

    def xform(lx, ly, lz):
        rx = lx * ca - lz * sa
        rz = lx * sa + lz * ca
        return (cx + rx * scale, y0 + ly * scale, cz + rz * scale)

    def box(lx, ly0, lz, sx, sy, sz, ct, cs, ce=None):
        if ce is None:
            ce = cs
        hx, hz = sx / 2, sz / 2
        ly1 = ly0 + sy
        c.panel([xform(lx - hx, ly1, lz - hz), xform(lx + hx, ly1, lz - hz),
                 xform(lx + hx, ly1, lz + hz), xform(lx - hx, ly1, lz + hz)], ct)
        c.panel([xform(lx + hx, ly0, lz - hz), xform(lx + hx, ly0, lz + hz),
                 xform(lx + hx, ly1, lz + hz), xform(lx + hx, ly1, lz - hz)], cs)
        c.panel([xform(lx - hx, ly0, lz + hz), xform(lx - hx, ly0, lz - hz),
                 xform(lx - hx, ly1, lz - hz), xform(lx - hx, ly1, lz + hz)], cs)
        c.panel([xform(lx - hx, ly0, lz - hz), xform(lx + hx, ly0, lz - hz),
                 xform(lx + hx, ly1, lz - hz), xform(lx - hx, ly1, lz - hz)], ce)
        c.panel([xform(lx + hx, ly0, lz + hz), xform(lx - hx, ly0, lz + hz),
                 xform(lx - hx, ly1, lz + hz), xform(lx + hx, ly1, lz + hz)], ce)

    def limb(p0, p1, r, col):
        add_beam_3d(c, xform(*p0), xform(*p1), r * scale, r * scale, col, col)

    if kind == 'ox':
        body_col, dark_col, belly = ox_col, ox_dark, ox_belly
        bl, bh, bw, leg_y = 0.72, 0.34, 0.32, 0.32
    elif kind == 'horse':
        body_col, dark_col, belly = horse_col, horse_dark, horse_col
        bl, bh, bw, leg_y = 0.64, 0.26, 0.22, 0.36
    else:
        body_col, dark_col, belly = donkey_col, donkey_dark, donkey_col
        bl, bh, bw, leg_y = 0.46, 0.20, 0.17, 0.27

    # Body
    box(0.0, leg_y, 0.0, bl, bh, bw, body_col, body_col, dark_col)
    if kind == 'ox':
        # Muscular shoulder hump
        box(bl * 0.26, leg_y + bh * 0.76, 0.0, bl * 0.32, 0.11, bw * 0.85, dark_col, body_col)
    # 4 legs
    lx_off = bl * 0.36
    lz_off = bw * 0.36
    lr = 0.044 if kind == 'ox' else (0.026 if kind == 'horse' else 0.020)
    for lx, lz, step in ((lx_off, -lz_off, 0.04), (lx_off, lz_off, -0.04),
                         (-lx_off, -lz_off, -0.04), (-lx_off, lz_off, 0.04)):
        limb((lx, leg_y + 0.04, lz), (lx + step, 0.02, lz), lr, dark_col)
        box(lx + step, 0.0, lz, lr * 2.1, 0.03, lr * 2.1, ink, ink)
    # Tail
    limb((-bl * 0.48, leg_y + bh * 0.65, 0.0), (-bl * 0.56, leg_y - 0.04, 0.02), 0.014, dark_col)

    if with_saddle:
        # Warm ochre-red Song saddle & blanket (提亮街心!)
        box(-0.02, leg_y + bh - 0.02, 0.0, bl * 0.42, 0.065, bw + 0.06, saddle_red, saddle_red, saddle_gold)
        box(0.08, leg_y + bh + 0.04, 0.0, 0.055, 0.065, bw * 0.85, saddle_gold, wood_dark)
        box(-0.12, leg_y + bh + 0.04, 0.0, 0.055, 0.060, bw * 0.85, saddle_gold, wood_dark)

    if with_packs:
        # Twin square woven mat/cargo bundles slung on sides
        for sz in (-1, 1):
            box(-0.02, leg_y + 0.03, sz * (bw * 0.68), bl * 0.68, 0.24, 0.14, mat_col, mat_dark, bamboo)
        box(-0.02, leg_y + bh + 0.01, 0.0, bl * 0.66, 0.07, bw + 0.22, mat_col, mat_dark)

    if not skip_head:
        # Neck & head
        if kind == 'ox':
            limb((bl * 0.44, leg_y + bh * 0.55, 0.0), (bl * 0.62, leg_y + bh * 0.48, head_turn * 0.12), 0.065, dark_col)
            hx, hy, hz = bl * 0.68, leg_y + bh * 0.42, head_turn * 0.16
            box(hx, hy - 0.06, hz, 0.20, 0.15, 0.15, body_col, dark_col)
            box(hx + 0.11, hy - 0.08, hz, 0.09, 0.10, 0.11, belly, dark_col)
            # Sweeping curved horns
            for sz in (-1, 1):
                limb((hx - 0.02, hy + 0.07, hz + sz * 0.06), (hx + 0.03, hy + 0.16, hz + sz * 0.17), 0.016, cream)
                limb((hx + 0.03, hy + 0.16, hz + sz * 0.17), (hx + 0.08, hy + 0.24, hz + sz * 0.13), 0.012, rim)
        elif kind == 'horse':
            limb((bl * 0.42, leg_y + bh * 0.65, 0.0), (bl * 0.60, leg_y + bh + 0.18, head_turn * 0.1), 0.052, body_col)
            hx, hy, hz = bl * 0.66, leg_y + bh + 0.16, head_turn * 0.12
            box(hx, hy - 0.05, hz, 0.19, 0.11, 0.10, body_col, dark_col)
            box(hx - 0.04, hy + 0.06, hz, 0.04, 0.05, 0.08, dark_col, dark_col)  # ears
            # Mane
            limb((bl * 0.36, leg_y + bh + 0.03, 0.0), (bl * 0.58, leg_y + bh + 0.21, 0.0), 0.022, hair)
        else:
            limb((bl * 0.40, leg_y + bh * 0.65, 0.0), (bl * 0.56, leg_y + bh + 0.11, head_turn * 0.08), 0.036, body_col)
            hx, hy, hz = bl * 0.62, leg_y + bh + 0.09, head_turn * 0.10
            box(hx, hy - 0.04, hz, 0.14, 0.085, 0.085, body_col, dark_col)
            for sz in (-0.03, 0.03):
                limb((hx - 0.02, hy + 0.04, hz + sz), (hx - 0.04, hy + 0.12, hz + sz * 1.4), 0.012, dark_col)


def add_pitched_tile_roof(c, cx, y_eave, cz, w, d, peak_h, ridge_dir='x',
                          col_a=tile, col_b=tile_dark, col_ridge=tile_dark):
    """Crisp ribbed grey-tile pitched roof (no duplicate coplanar faces)."""
    hw, hd = w * 0.5, d * 0.5
    if ridge_dir == 'x':
        # Ridge runs along X, slopes fall to -Z and +Z
        strips = max(8, int(w / 0.18))
        for i in range(strips):
            x0 = cx - hw + w * i / strips
            x1 = cx - hw + w * (i + 1) / strips
            col = col_a if i % 2 == 0 else col_b
            # South (+Z) slope
            c.panel([(x0, y_eave, cz + hd), (x1, y_eave, cz + hd),
                     (x1, y_eave + peak_h, cz), (x0, y_eave + peak_h, cz)], col)
            # North (-Z) slope
            c.panel([(x1, y_eave, cz - hd), (x0, y_eave, cz - hd),
                     (x0, y_eave + peak_h, cz), (x1, y_eave + peak_h, cz)], col)
        # Main ridge beam
        add_box_3d(c, cx, y_eave + peak_h - 0.02, cz, w + 0.08, 0.085, 0.095, col_ridge, tile_mid, col_ridge)
        # Gable verge trims
        for sx in (-1, 1):
            add_beam_3d(c, (cx + sx * hw, y_eave + peak_h, cz), (cx + sx * hw, y_eave, cz + hd), 0.03, 0.03, tile_mid, col_ridge)
            add_beam_3d(c, (cx + sx * hw, y_eave + peak_h, cz), (cx + sx * hw, y_eave, cz - hd), 0.03, 0.03, tile_mid, col_ridge)
    else:
        # Ridge runs along Z, slopes fall to -X and +X
        strips = max(8, int(d / 0.18))
        for i in range(strips):
            z0 = cz - hd + d * i / strips
            z1 = cz - hd + d * (i + 1) / strips
            col = col_a if i % 2 == 0 else col_b
            c.panel([(cx + hw, y_eave, z0), (cx + hw, y_eave, z1),
                     (cx, y_eave + peak_h, z1), (cx, y_eave + peak_h, z0)], col)
            c.panel([(cx - hw, y_eave, z1), (cx - hw, y_eave, z0),
                     (cx, y_eave + peak_h, z0), (cx, y_eave + peak_h, z1)], col)
        add_box_3d(c, cx, y_eave + peak_h - 0.02, cz, 0.095, 0.085, d + 0.08, col_ridge, tile_mid, col_ridge)


def add_gnarled_bare_tree(c, cx, cz, height=2.65):
    """Gnarled bare ancient tree right beside the wheelwright shop (04-05 枯枝老树)."""
    # Thick crooked trunk
    pts = [
        (cx, 0.0, cz),
        (cx - 0.06, height * 0.28, cz + 0.04),
        (cx + 0.08, height * 0.56, cz - 0.05),
        (cx - 0.04, height * 0.80, cz + 0.02),
    ]
    radii = [0.14, 0.11, 0.085, 0.055]
    for i in range(len(pts) - 1):
        r = radii[i]
        add_beam_3d(c, pts[i], pts[i + 1], r, r, bark_col, bark_dark)
    # Spreading gnarled bare branches
    branches = [
        (pts[1], (cx - 0.62, height * 0.52, cz + 0.22), 0.048),
        ((cx - 0.62, height * 0.52, cz + 0.22), (cx - 0.96, height * 0.68, cz + 0.30), 0.024),
        (pts[2], (cx + 0.58, height * 0.78, cz - 0.18), 0.044),
        ((cx + 0.58, height * 0.78, cz - 0.18), (cx + 0.88, height * 0.94, cz - 0.25), 0.020),
        (pts[2], (cx - 0.48, height * 0.88, cz - 0.26), 0.038),
        ((cx - 0.48, height * 0.88, cz - 0.26), (cx - 0.82, height * 1.02, cz - 0.35), 0.018),
        (pts[3], (cx + 0.18, height * 1.06, cz + 0.16), 0.030),
        (pts[3], (cx - 0.24, height * 1.08, cz + 0.10), 0.026),
    ]
    for p0, p1, r in branches:
        add_beam_3d(c, p0, p1, r, r, bark_col, bark_dark)


def add_foliage_cluster(c, cx, cy, cz, rx=0.65, ry=0.42, rz=0.52, col=foliage_mid):
    """Layered cut-paper canopy fan cluster (zero coplanar duplicates)."""
    for ang, dx, dy, dz, cl in [
        (0.0, 0.0, 0.0, 0.0, col),
        (0.55, rx * 0.22, ry * 0.12, -rz * 0.18, foliage_dark),
        (-0.50, -rx * 0.20, ry * 0.08, rz * 0.16, foliage_light),
    ]:
        ca, sa = cos(ang), sin(ang)
        pts = []
        for i in range(9):
            a = 2 * pi * i / 9
            r_mod = 0.82 + 0.18 * (i % 2)
            lx = rx * r_mod * cos(a)
            ly = ry * r_mod * sin(a)
            pts.append((cx + dx + lx * ca, cy + dy + ly, cz + dz + lx * sa))
        c.panel(pts, cl)


def mark_hinge(ob, delay=0.10, flat_h=0.04):
    ob['hinge'] = True
    ob['foldAngle'] = pi / 2
    ob['flatHeight'] = flat_h
    ob['delay'] = delay


# ================================================================================================
# 1. 04-05 A-grade Wheelwright Shop (修车铺)
# ================================================================================================
def build_wheelwright_shop():
    root = group('wheelwright_shop')
    c = Card()

    # Open-front single-slope timber/thatch-tile shop on east side of branch lane (front opens toward -X)
    # Back (+X) low wall/eave at x = +0.72, front (-X) high open eaves at x = -0.35, z in [-1.05, +1.05]
    w_depth = 1.15
    z0, z1 = -1.08, 1.08
    x_front, x_back = -0.32, 0.80
    h_front, h_back = 1.38, 0.96

    # Timber posts (front open colonnade + back wall posts)
    for pz in (z0 + 0.06, -0.32, 0.36, z1 - 0.06):
        add_post(c, x_front, pz, 0.0, h_front, 0.032, wood)
        add_post(c, x_back, pz, 0.0, h_back, 0.030, wood_dark)
        add_beam_3d(c, (x_front - 0.18, h_front + 0.05, pz), (x_back + 0.14, h_back - 0.03, pz), 0.022, 0.028, wood, wood_dark)
    # Longitudinal purlins
    add_beam_3d(c, (x_front, h_front, z0 - 0.08), (x_front, h_front, z1 + 0.08), 0.028, 0.032, wood, wood_dark)
    add_beam_3d(c, (x_back, h_back, z0 - 0.08), (x_back, h_back, z1 + 0.08), 0.026, 0.028, wood_dark)

    # Back woven reed/plaster wall
    add_box_3d(c, x_back + 0.02, 0.02, 0.0, 0.05, h_back, z1 - z0, wall_warm, cream, wood_dark)

    # Single-slope thatch & tile-ribbed roof
    n_strips = 12
    for i in range(n_strips):
        sz0 = z0 - 0.12 + (z1 - z0 + 0.24) * i / n_strips
        sz1 = z0 - 0.12 + (z1 - z0 + 0.24) * (i + 1) / n_strips
        col = thatch if i % 2 == 0 else thatch_dark
        c.panel([
            (x_front - 0.22, h_front + 0.09, sz0),
            (x_front - 0.22, h_front + 0.09, sz1),
            (x_back + 0.18, h_back - 0.04, sz1),
            (x_back + 0.18, h_back - 0.04, sz0),
        ], col)
    # Front eave ridge roll
    add_box_3d(c, x_front - 0.20, h_front + 0.08, 0.0, 0.08, 0.075, z1 - z0 + 0.26, tile_dark, tile, wood_dark)

    # ---- Giant Spoked Wooden Wheel Lying Flat on the Ground (平放超大木车轮) ----
    add_spoked_wheel_flat(c, -0.78, 0.01, -0.05, radius=0.52, spokes=14, rim_h=0.055)

    # ---- Spare Giant Wheel Leaning Against Back Wall (靠墙备用大木轮) ----
    add_spoked_wheel_vertical(c, 0.62, 0.49, -0.35, radius=0.48, spokes=14, thickness=0.044, axis='x', yaw=0.14)

    # ---- Seated Craftsman Working Timber on Workbench Under Eaves ----
    # Long workbench
    add_box_3d(c, 0.15, 0.26, -0.22, 0.34, 0.04, 0.88, wood_light, wood, wood_dark)
    for sz in (-0.56, 0.12):
        add_post(c, 0.15, sz, 0.0, 0.26, 0.022, wood_dark)
    # Unfinished spoke timber on bench
    add_beam_3d(c, (0.08, 0.32, -0.52), (0.18, 0.32, 0.12), 0.024, 0.018, wood_light, wood)
    # Seated craftsman on low stool leaning over timber
    add_box_3d(c, 0.36, 0.15, -0.18, 0.18, 0.03, 0.24, wood, wood_dark)
    add_mini_person(c, 0.36, 0.0, -0.18, yaw=pi, coat=robe_cream, trousers='4c4036',
                    seated=True, lean_fwd=0.10, arms='forward', scale=0.96)

    # ---- Scattered Timber Planks, Spokes & Woodworking Tools South of Flat Wheel ----
    for (tx, ty, tz, l, w, yaw_t, col) in [
        (-0.82, 0.010, 0.62, 0.58, 0.055, 0.18, wood_light),
        (-0.68, 0.038, 0.72, 0.52, 0.050, -0.24, wood),
        (-0.92, 0.012, 0.78, 0.46, 0.048, 0.42, wood_light),
        (-0.54, 0.010, 0.58, 0.44, 0.042, 0.08, wood_dark),
        (-0.76, 0.038, 0.84, 0.48, 0.044, -0.12, wood_light),
    ]:
        add_box_3d(c, tx, ty, tz, l, 0.026, w, col, wood_dark, wood_dark, yaw=yaw_t)
    # Saw & adze on ground
    add_box_3d(c, -0.45, 0.01, 0.42, 0.22, 0.018, 0.045, iron, iron, wood, yaw=0.6)
    add_box_3d(c, -0.34, 0.01, 0.48, 0.08, 0.022, 0.032, wood, wood_dark, yaw=0.6)

    # ---- South Parts Bench / Table Piled with Wheel Parts & Shop Helper ----
    add_box_3d(c, 0.02, 0.34, 0.96, 0.72, 0.04, 0.44, wood_light, wood, wood_dark)
    for sx in (-0.30, 0.30):
        for sz in (0.78, 1.14):
            add_post(c, 0.02 + sx, sz, 0.0, 0.34, 0.020, wood_dark)
    # Piled hubs, wooden blocks & woven tray on south bench
    add_box_3d(c, -0.12, 0.38, 0.94, 0.22, 0.12, 0.22, mat_col, mat_dark)
    add_box_3d(c, 0.14, 0.38, 0.98, 0.18, 0.14, 0.16, wood, wood_dark)
    add_box_3d(c, 0.02, 0.48, 0.92, 0.14, 0.08, 0.14, sack_col, sack_dark)
    add_mini_person(c, 0.42, 0.0, 0.96, yaw=pi, coat=robe_brown, scale=0.92)

    # ---- Gnarled Bare Ancient Tree Right on East Side of Shop ----
    add_gnarled_bare_tree(c, 1.18, 0.58, height=2.68)

    body_ob = c.export('wheelwright_shop_body')
    body_ob.parent = root
    mark_hinge(body_ob, delay=0.08, flat_h=0.04)

    # ---- Articulated Child 1: Bending Craftsman Swinging Mallet/Adze at Flat Wheel Rim ----
    hm = Card()
    add_mini_person(hm, 0.0, 0.0, 0.0, yaw=0.0, coat=robe_ochre, trousers='4a3d34',
                    lean_fwd=0.14, arms='reach_down', scale=0.98)
    # Long-handled wooden mallet/adze reaching down to wheel rim
    add_beam_3d(hm, (0.28, 0.28, 0.0), (0.38, 0.05, 0.0), 0.014, 0.014, wood_light, wood)
    add_box_3d(hm, 0.39, 0.03, 0.0, 0.09, 0.055, 0.055, wood_dark, iron)
    hm_ob = hm.export('wheelwright_shop_hammerer')
    hm_ob.parent = body_ob
    hm_ob.location = (-1.18, 0.36, 0.0)  # Blender (x, -z, y) -> Three.js (-1.18, 0.0, -0.36)
    hm_ob.rotation_euler = (0.0, 0.0, -0.62)

    # ---- Articulated Child 2: 2 Hanging Woven Bamboo Baskets Suspended Overhead ----
    bk = Card()
    for (bx, by, bz, br) in [(-0.24, -0.44, -0.22, 0.16), (0.10, -0.58, 0.08, 0.15)]:
        # Suspension cords from top pivot (0,0,0)
        add_beam_3d(bk, (bx, 0.0, bz), (bx - br * 0.65, by + 0.08, bz), 0.007, 0.007, bamboo_dark)
        add_beam_3d(bk, (bx, 0.0, bz), (bx + br * 0.65, by + 0.08, bz), 0.007, 0.007, bamboo_dark)
        # Round woven basket bowl (octagonal tapered cup)
        segs = 8
        for i in range(segs):
            a0 = 2 * pi * i / segs
            a1 = 2 * pi * (i + 1) / segs
            col = bamboo if i % 2 == 0 else bamboo_dark
            bk.panel([
                (bx + br * cos(a0), by + 0.09, bz + br * sin(a0)),
                (bx + br * cos(a1), by + 0.09, bz + br * sin(a1)),
                (bx + br * 0.62 * cos(a1), by - 0.07, bz + br * 0.62 * sin(a1)),
                (bx + br * 0.62 * cos(a0), by - 0.07, bz + br * 0.62 * sin(a0)),
            ], col)
        bk.panel([(bx + br * 0.62 * cos(2 * pi * i / segs), by - 0.07, bz + br * 0.62 * sin(2 * pi * i / segs))
                  for i in range(segs)], mat_dark)
    bk_ob = bk.export('wheelwright_shop_baskets')
    bk_ob.parent = body_ob
    bk_ob.location = (-0.28, 0.15, 1.38)  # Three.js (-0.28, 1.38, -0.15)


# ================================================================================================
# 2. 04-05 Storytelling Crowd (说书围观人群 — 1 seated storyteller + 15 two-tier onlookers)
# ================================================================================================
def build_storyteller_crowd():
    root = group('storyteller_crowd')
    c = Card()

    # Ground woven mat + small props/scrolls in front of storyteller
    add_box_3d(c, -0.18, 0.004, 0.0, 0.62, 0.012, 0.54, mat_col, mat_dark)
    add_box_3d(c, 0.02, 0.016, 0.06, 0.12, 0.035, 0.08, wood_light, wood)
    add_box_3d(c, 0.05, 0.016, -0.08, 0.09, 0.025, 0.11, paper_white, cream)

    # Central seated storyteller in dark robe & black cap facing east (+X) toward crowd
    add_mini_person(c, -0.34, 0.012, 0.0, yaw=0.05, coat=robe_dark, hat='cap',
                    cross_legged=True, arms='gesture', bearded=True, scale=0.98)

    # Front tier (4 onlookers standing with backs toward lane, facing storyteller at -X)
    front_row = [
        (0.32, -0.34, pi - 0.55, robe_cream, 'cap', 0.90),
        (0.46, -0.08, pi - 0.12, robe_ochre, 'cap', 0.92),
        (0.44, 0.22, pi + 0.22, robe_blue, 'cap', 0.94),
        (0.28, 0.44, pi + 0.68, robe_brown, 'cap', 0.88),
    ]
    for fx, fz, fyaw, fcol, fhat, fsc in front_row:
        add_mini_person(c, fx, 0.0, fz, yaw=fyaw, coat=fcol, hat=fhat, arms='clasped', scale=fsc)

    # Back tier (11 taller onlookers forming staggered semicircle behind & north/south of storyteller)
    back_row = [
        (-0.32, -0.68, pi * 0.48, robe_blue, 'cap', False, 0.96),
        (-0.08, -0.74, pi * 0.58, robe_cream, 'tall', False, 1.04),
        (0.18, -0.72, pi * 0.72, robe_sage, 'cap', False, 0.98),
        (0.44, -0.60, pi * 0.84, robe_dark, 'futou', True, 1.02),
        (0.66, -0.38, pi * 0.92, robe_ochre, 'cap', False, 0.96),
        (0.76, -0.10, pi, robe_cream, 'futou', True, 1.06),
        (0.74, 0.20, -pi * 0.92, robe_blue, 'cap', False, 0.98),
        (0.62, 0.46, -pi * 0.80, robe_brown, 'cap', False, 0.95),
        (0.40, 0.66, -pi * 0.68, robe_dark, 'cap', False, 1.00),
        (0.12, 0.72, -pi * 0.55, robe_sage, 'cap', False, 0.96),
        (-0.16, 0.66, -pi * 0.42, robe_ochre, 'cap', False, 0.94),
    ]
    for bx, bz, byaw, bcol, bhat, bbeard, bsc in back_row:
        add_mini_person(c, bx, 0.0, bz, yaw=byaw, coat=bcol, hat=bhat,
                        bearded=bbeard, arms='clasped', scale=bsc)

    # Small child held/standing snugly beside one back-row spectator (x=0.18, z=-0.72)
    add_mini_person(c, 0.04, 0.0, -0.56, yaw=pi * 0.65, coat=robe_ochre, hat='child', scale=0.58)

    body_ob = c.export('storyteller_crowd_body')
    body_ob.parent = root
    mark_hinge(body_ob, delay=0.16, flat_h=0.035)


# ================================================================================================
# 3. 04-05 Branch Lane North End (远端小铺与驮驴队)
# ================================================================================================
def build_branch_lane_north():
    root = group('branch_lane_north')
    c = Card()

    # Shallow open-front north-end shop on west side (x ≈ -0.85)
    for pz in (-0.52, 0.0, 0.52):
        add_post(c, -0.58, pz, 0.0, 1.12, 0.026, wood)
        add_post(c, -1.12, pz, 0.0, 0.96, 0.024, wood_dark)
    add_box_3d(c, -1.14, 0.02, 0.0, 0.05, 0.96, 1.12, wall_warm, cream)
    # Sloped eave roof
    c.panel([(-0.44, 1.16, -0.60), (-0.44, 1.16, 0.60),
             (-1.22, 0.96, 0.60), (-1.22, 0.96, -0.60)], tile)
    # Shop table + large round steamer/basin + 2 jars + attendant
    add_box_3d(c, -0.78, 0.28, 0.02, 0.36, 0.035, 0.68, wood_light, wood)
    for sz in (-0.28, 0.32):
        add_post(c, -0.78, sz, 0.0, 0.28, 0.016, wood_dark)
    add_box_3d(c, -0.76, 0.32, 0.08, 0.22, 0.14, 0.22, bamboo, bamboo_dark)
    add_box_3d(c, -0.78, 0.32, -0.18, 0.11, 0.12, 0.11, ox_col, wood_dark)
    add_mini_person(c, -0.96, 0.0, 0.02, yaw=0.0, coat=robe_cream, scale=0.90)

    # 2 Pack Donkeys laden with square woven mats + short-tunic drover heading SW
    add_quadruped(c, 0.32, 0.0, -0.18, yaw=pi - 0.38, kind='donkey', with_packs=True, scale=1.02)
    add_quadruped(c, 0.88, 0.0, -0.44, yaw=pi - 0.42, kind='donkey', with_packs=True, scale=0.98)
    add_mini_person(c, -0.08, 0.0, 0.22, yaw=pi - 0.35, coat=robe_ochre, lean_fwd=0.04, arms='forward', scale=0.92)

    body_ob = c.export('branch_lane_north_body')
    body_ob.parent = root
    mark_hinge(body_ob, delay=0.14, flat_h=0.035)


# ================================================================================================
# 4. 04-05 Iconic Foodbox Carrier (头顶多层食盒、手拎折叠凳男子) & Pole Walker
# ================================================================================================
def build_lane_walkers():
    # A. foodbox_carrier
    root = group('foodbox_carrier')
    c = Card()
    add_mini_person(c, 0.0, 0.0, 0.0, yaw=0.0, coat=robe_blue, trousers='463d38',
                    lean_fwd=0.03, arms='carry_right', scale=0.98)
    # Tall stack of 4 round tiered lacquer/bamboo food boxes balanced on head (y ≈ 0.62..0.96)
    for idx in range(4):
        by = 0.63 + idx * 0.072
        col = wood_light if idx % 2 == 0 else wood
        add_box_3d(c, 0.02, by, 0.0, 0.155, 0.064, 0.155, col, wood_dark, col)
    # Top lid knob
    add_box_3d(c, 0.02, 0.92, 0.0, 0.055, 0.028, 0.055, wood_dark, ink)
    # Lattice folding wooden stool held in right hand (z ≈ +0.13)
    add_beam_3d(c, (0.04, 0.34, 0.13), (0.04, 0.08, 0.18), 0.010, 0.010, wood_light, wood)
    add_beam_3d(c, (0.04, 0.34, 0.19), (0.04, 0.08, 0.12), 0.010, 0.010, wood_light, wood)
    add_beam_3d(c, (0.04, 0.34, 0.11), (0.04, 0.34, 0.21), 0.012, 0.012, wood, wood_dark)
    add_beam_3d(c, (0.04, 0.14, 0.12), (0.04, 0.14, 0.19), 0.009, 0.009, wood, wood_dark)

    ob = c.export('foodbox_carrier_body')
    ob.parent = root
    mark_hinge(ob, delay=0.18, flat_h=0.035)

    # B. pole_walker (肩扛短棍挂布袋背身行人)
    p_root = group('pole_walker')
    pc = Card()
    add_mini_person(pc, 0.0, 0.0, 0.0, yaw=0.0, coat=robe_cream, trousers='4a3d35',
                    lean_fwd=0.05, arms='down', scale=0.95)
    # Short diagonal shoulder pole + hanging cloth bundle at rear end
    add_beam_3d(pc, (-0.28, 0.40, 0.06), (0.24, 0.56, 0.06), 0.012, 0.012, bamboo, wood)
    add_box_3d(pc, -0.26, 0.24, 0.07, 0.13, 0.15, 0.11, sack_col, sack_dark)
    pob = pc.export('pole_walker_body')
    pob.parent = p_root
    mark_hinge(pob, delay=0.18, flat_h=0.035)


# ================================================================================================
# 5. 04-05 A-grade Blue Awning Tavern (西北青瓦大屋与蓝布凉棚酒肆)
# ================================================================================================
def build_blue_awning_tavern():
    root = group('blue_awning_tavern')
    c = Card()

    # Heavy grey-tile main house body (x in [-1.85, +1.85], z in [-1.45, +0.35])
    w, d = 3.70, 1.75
    h_eave = 1.28
    peak = 1.05
    zc = -0.55

    # Solid rear & west walls, stepped east gable wall
    add_box_3d(c, 0.0, 0.02, zc - d * 0.48, w, h_eave, 0.08, wall_warm, cream, wall_warm)
    add_box_3d(c, -w * 0.48, 0.02, zc, 0.08, h_eave, d, wall_warm, cream, wall_warm)
    add_box_3d(c, w * 0.48, 0.02, zc - 0.15, 0.08, h_eave, d - 0.30, wall_warm, cream, wall_warm)
    # Gable triangles
    for sx in (-1, 1):
        gx = sx * w * 0.48
        c.panel([(gx, h_eave, zc - d * 0.48), (gx, h_eave, zc + d * 0.48),
                 (gx, h_eave + peak, zc)], wall_warm)

    # Heavy grey-tile pitched roof
    add_pitched_tile_roof(c, 0.0, h_eave, zc, w + 0.24, d + 0.26, peak, ridge_dir='x')

    # Lush ancient tree canopy arching behind & over the NW roof
    add_beam_3d(c, (-1.65, 0.0, -1.55), (-1.45, 2.25, -1.25), 0.12, 0.12, bark_col, bark_dark)
    for (fx, fy, fz, rx, ry, rz) in [
        (-1.35, 2.45, -1.10, 0.95, 0.58, 0.65),
        (-0.55, 2.55, -1.28, 0.85, 0.52, 0.58),
        (-1.75, 2.05, -0.82, 0.72, 0.48, 0.52),
    ]:
        add_foliage_cluster(c, fx, fy, fz, rx, ry, rz)

    # ---- Open Ground-Floor Tavern Under Projecting Blue Cloth Awning (z in [+0.25, +1.55]) ----
    # Raised wood/earth floor apron
    add_box_3d(c, 0.0, 0.0, 0.45, w + 0.10, 0.03, 2.25, mat_dark, wood_dark)

    # Front awning support pillars along z = +1.46
    pillar_xs = [-1.72, -1.04, -0.34, 0.36, 1.06, 1.74]
    for px in pillar_xs:
        add_post(c, px, 1.46, 0.02, 1.00, 0.026, wood)
        add_post(c, px, 0.32, 0.02, h_eave, 0.030, wood)
        add_beam_3d(c, (px, h_eave - 0.10, 0.32), (px, 0.99, 1.48), 0.018, 0.020, wood_dark)
    add_beam_3d(c, (-1.82, 0.99, 1.46), (1.82, 0.99, 1.46), 0.022, 0.024, wood, wood_dark)

    # Distinctive Blue-Grey Wavy Pleated Cloth Awning Slope (青蓝色波浪形布凉棚)
    n_waves = 14
    for i in range(n_waves):
        x0 = -1.86 + 3.72 * i / n_waves
        x1 = -1.86 + 3.72 * (i + 1) / n_waves
        xm = 0.5 * (x0 + x1)
        sag = 0.045 if i % 2 == 0 else 0.0
        col_a = awning_blue if i % 2 == 0 else awning_blue_light
        col_b = awning_blue_dark if i % 2 == 0 else awning_blue
        c.panel([(x0, h_eave - 0.02, 0.34), (xm, h_eave - 0.02 - sag * 0.4, 0.34),
                 (xm, 1.05 - sag, 1.54), (x0, 1.07, 1.54)], col_a)
        c.panel([(xm, h_eave - 0.02 - sag * 0.4, 0.34), (x1, h_eave - 0.02, 0.34),
                 (x1, 1.07, 1.54), (xm, 1.05 - sag, 1.54)], col_b)

    # ---- White-Ground Black-Ink Vertical Ruled Menu Board on Center Pillar (白底黑字分栏竖牌) ----
    mx, mz = -0.34, 1.495
    add_box_3d(c, mx, 0.62, mz, 0.22, 0.34, 0.022, wood_dark, wood)
    # White paper face slightly in front of board (+Z)
    c.panel([(mx - 0.095, 0.64, mz + 0.014), (mx + 0.095, 0.64, mz + 0.014),
             (mx + 0.095, 0.94, mz + 0.014), (mx - 0.095, 0.94, mz + 0.014)], paper_white)
    # Vertical ruled columns & ink text strokes
    for rx in (-0.048, 0.0, 0.048):
        c.panel([(mx + rx - 0.003, 0.65, mz + 0.017), (mx + rx + 0.003, 0.65, mz + 0.017),
                 (mx + rx + 0.003, 0.93, mz + 0.017), (mx + rx - 0.003, 0.93, mz + 0.017)], ink)
    for col_x in (-0.072, -0.024, 0.024, 0.072):
        for row_y in (0.88, 0.82, 0.76, 0.70):
            c.panel([(mx + col_x - 0.012, row_y, mz + 0.018), (mx + col_x + 0.012, row_y, mz + 0.018),
                     (mx + col_x + 0.012, row_y + 0.022, mz + 0.018), (mx + col_x - 0.012, row_y + 0.022, mz + 0.018)], ink)

    # ---- 6 Rectangular Wooden Tables, Benches, Cups/Bowls & 7 Seated Diners/Staff ----
    table_coords = [
        (-1.38, 0.68, 'lr'),
        (-0.68, 0.72, 'lr'),
        (0.04, 0.74, 'lr'),
        (0.74, 0.76, 'lr'),
        (1.38, 0.80, 'lr'),
        (0.95, 1.24, 'f'),
    ]
    for tx, tz, b_cfg in table_coords:
        add_table_and_benches(c, tx, tz, tw=0.44, td=0.30, th=0.28, benches=b_cfg, dishes=True)

    # 7 Seated diners & staff
    add_mini_person(c, -1.62, 0.02, 0.68, yaw=0.0, coat=robe_cream, seated=True, scale=0.92)
    add_mini_person(c, -0.92, 0.02, 0.72, yaw=0.0, coat=robe_ochre, seated=True, scale=0.92)
    add_mini_person(c, -0.44, 0.02, 0.72, yaw=pi, coat=robe_blue, seated=True, scale=0.90)
    add_mini_person(c, -0.20, 0.02, 0.74, yaw=0.0, coat=robe_dark, seated=True, hat='futou', scale=0.92)
    add_mini_person(c, 0.50, 0.02, 0.76, yaw=0.0, coat=robe_brown, seated=True, scale=0.90)
    add_mini_person(c, 1.56, 0.02, 0.80, yaw=pi, coat=robe_sage, seated=True, hat='tall', scale=0.92)
    # Waiter/attendant standing near east end of awning
    add_mini_person(c, 1.28, 0.02, 1.18, yaw=pi * 0.7, coat=robe_cream, arms='forward', scale=0.92)

    body_ob = c.export('blue_awning_tavern_body')
    body_ob.parent = root
    mark_hinge(body_ob, delay=0.06, flat_h=0.045)

    # ---- Articulated Child: Blue Scalloped Hanging Valance (gentle breeze flutter) ----
    vl = Card()
    for i in range(n_waves):
        x0 = -1.86 + 3.72 * i / n_waves
        x1 = -1.86 + 3.72 * (i + 1) / n_waves
        xm = 0.5 * (x0 + x1)
        col = awning_blue_dark if i % 2 == 0 else awning_blue
        vl.panel([(x0, 0.0, 0.0), (x1, 0.0, 0.0), (x1, -0.11, 0.02), (xm, -0.15, 0.025), (x0, -0.11, 0.02)], col)
    vl_ob = vl.export('blue_awning_tavern_valance')
    vl_ob.parent = body_ob
    vl_ob.location = (0.0, -1.54, 1.06)  # Three.js (0.0, 1.06, +1.54)


# ================================================================================================
# 6. Shared North-Curb Vehicles & Horse/Donkey Group (placed ONCE, shared by 04-05 & 04-06)
# ================================================================================================
def build_parked_tassel_cart():
    """Unhitched high-spoked-wheel double-peak felt-tassel domed canopy cart + front barrel."""
    root = group('parked_tassel_cart')
    c = Card()

    axle_y = 0.44
    # Twin high spoked wheels (16 spokes)
    add_spoked_wheel_vertical(c, 0.0, axle_y, 0.44, radius=0.44, spokes=16, thickness=0.040, axis='z')
    add_spoked_wheel_vertical(c, 0.0, axle_y, -0.44, radius=0.44, spokes=16, thickness=0.040, axis='z')
    # Axle & chassis beams
    add_beam_3d(c, (0.0, axle_y, -0.52), (0.0, axle_y, 0.52), 0.028, 0.028, wood_dark)
    add_box_3d(c, 0.0, axle_y + 0.02, 0.0, 1.28, 0.07, 0.78, wood_light, wood, wood_dark)
    # Carved lattice carriage box
    add_box_3d(c, 0.0, axle_y + 0.09, 0.0, 1.18, 0.34, 0.72, wood, wood_dark, wood)
    for sx in (-0.42, -0.14, 0.14, 0.42):
        add_post(c, sx, 0.37, axle_y + 0.08, axle_y + 0.46, 0.015, wood_light)
        add_post(c, sx, -0.37, axle_y + 0.08, axle_y + 0.46, 0.015, wood_light)
    # Unhitched shafts resting downward toward +X
    for sz in (-0.28, 0.28):
        add_beam_3d(c, (0.58, axle_y + 0.04, sz), (1.16, 0.04, sz), 0.022, 0.022, wood, wood_dark)

    # Double-peak felt-tassel domed canopy
    add_tassel_canopy(c, 0.0, axle_y + 0.44, 0.0, length=1.34, width=0.86, dome_h=0.56, fringe_h=0.22)

    # Round wooden barrel beside the front-west side (原画车前圆桶)
    bx, bz = -0.76, -0.12
    br = 0.16
    for i in range(8):
        a0 = 2 * pi * i / 8
        a1 = 2 * pi * (i + 1) / 8
        col = wood_light if i % 2 == 0 else wood
        c.panel([(bx + br * cos(a0), 0.0, bz + br * sin(a0)),
                 (bx + br * cos(a1), 0.0, bz + br * sin(a1)),
                 (bx + br * cos(a1), 0.36, bz + br * sin(a1)),
                 (bx + br * cos(a0), 0.36, bz + br * sin(a0))], col)
    c.panel([(bx + br * cos(2 * pi * i / 8), 0.36, bz + br * sin(2 * pi * i / 8)) for i in range(8)], cream)

    ob = c.export('parked_tassel_cart_body')
    ob.parent = root
    mark_hinge(ob, delay=0.10, flat_h=0.04)


def build_parked_sedan():
    """Black-top openwork lattice single-person sedan with long east poles + waiting attendant."""
    root = group('parked_sedan')
    c = Card()

    # Sedan cabin (x in [-0.26, +0.26], z in [-0.26, +0.26])
    # Lower enclosed wooden panel
    add_box_3d(c, 0.0, 0.04, 0.0, 0.50, 0.42, 0.50, wood, wood_dark, wood)
    # 4 corner posts up to canopy
    for sx in (-0.23, 0.23):
        for sz in (-0.23, 0.23):
            add_post(c, sx, sz, 0.04, 0.96, 0.020, wood_dark)
    # Openwork upper lattice window strips
    for wy in (0.56, 0.68, 0.80):
        add_box_3d(c, 0.0, wy, 0.24, 0.44, 0.016, 0.016, wood_light, wood)
        add_box_3d(c, 0.0, wy, -0.24, 0.44, 0.016, 0.016, wood_light, wood)
    for wx in (-0.11, 0.0, 0.11):
        add_post(c, wx, 0.24, 0.46, 0.92, 0.008, wood_light)
        add_post(c, wx, -0.24, 0.46, 0.92, 0.008, wood_light)
    # Curved black-top sedan roof (黑顶小轿)
    add_box_3d(c, 0.0, 0.94, 0.0, 0.62, 0.06, 0.62, hair, hair_edge, hair)
    add_box_3d(c, 0.0, 1.00, 0.0, 0.42, 0.07, 0.42, hair, ink, hair)
    # Long carrying poles extending east (+X) and slightly west (-X)
    for sz in (-0.27, 0.27):
        add_beam_3d(c, (-0.36, 0.34, sz), (1.05, 0.34, sz), 0.018, 0.018, wood_light, wood)
    # Crossbar near east tip
    add_beam_3d(c, (0.96, 0.34, -0.28), (0.96, 0.34, 0.28), 0.014, 0.014, wood_dark)

    # Waiting attendant standing beside sedan with clasped hands
    add_mini_person(c, 0.44, 0.0, -0.18, yaw=pi * 0.45, coat=robe_cream, arms='clasped', scale=0.92)

    ob = c.export('parked_sedan_body')
    ob.parent = root
    mark_hinge(ob, delay=0.12, flat_h=0.04)


def build_horse_donkey_group():
    """Saddled horse (warm ochre-red saddle) + small donkey + 5 varied figures at T-junction curb."""
    root = group('horse_donkey_group')
    c = Card()

    # Saddled horse facing west (-X)
    add_quadruped(c, 0.02, 0.0, -0.26, yaw=pi, kind='horse', with_saddle=True, skip_head=True, scale=1.05)

    # Small donkey standing south-east of horse
    add_quadruped(c, 0.28, 0.0, 0.24, yaw=pi + 0.15, kind='donkey', scale=0.96)

    # 5 varied figures:
    # 1. Left: bearded merchant in large black felt hat, long robe, clasped hands
    add_mini_person(c, -0.58, 0.0, 0.14, yaw=0.22, coat=robe_cream, hat='wide_felt',
                    bearded=True, arms='clasped', scale=1.04)
    # 2. Short boy attendant beside merchant
    add_mini_person(c, -0.34, 0.0, 0.24, yaw=0.15, coat=robe_blue, hat='child', scale=0.72)
    # 3. Bending short-tunic donkey groom tending donkey's back
    add_mini_person(c, -0.06, 0.0, 0.34, yaw=-0.25, coat=robe_ochre, lean_fwd=0.12, arms='forward', scale=0.94)
    # 4. Black-capped onlooker behind donkey
    add_mini_person(c, 0.24, 0.0, -0.02, yaw=pi * 0.55, coat=robe_dark, hat='cap', scale=0.94)
    # 5. Right: bending short-tunic attendant tying/sorting a cloth sack on the ground
    add_mini_person(c, 0.72, 0.0, 0.26, yaw=pi - 0.18, coat=robe_brown, lean_fwd=0.15, arms='reach_down', scale=0.94)
    add_box_3d(c, 0.56, 0.0, 0.34, 0.22, 0.15, 0.18, sack_col, sack_dark)

    body_ob = c.export('horse_donkey_group_body')
    body_ob.parent = root
    mark_hinge(body_ob, delay=0.14, flat_h=0.04)

    # Articulated horse head + neck for subtle gentle nod
    hd = Card()
    add_beam_3d(hd, (0.0, 0.0, 0.0), (-0.18, 0.19, 0.0), 0.052, 0.052, horse_col, horse_dark)
    add_box_3d(hd, -0.24, 0.12, 0.0, 0.19, 0.11, 0.10, horse_col, horse_dark)
    add_box_3d(hd, -0.20, 0.23, 0.0, 0.04, 0.05, 0.08, horse_dark, horse_dark)
    add_beam_3d(hd, (0.04, 0.03, 0.0), (-0.16, 0.22, 0.0), 0.022, 0.022, hair)
    hd_ob = hd.export('horse_donkey_group_horse_head')
    hd_ob.parent = body_ob
    hd_ob.location = (-0.26, 0.26, 0.55)  # Three.js (-0.26, 0.55, -0.26)


# ================================================================================================
# 7. 04-06 A-grade Double-Ox Tassel Cart (街心双牛拉毛毡流苏大篷车)
# ================================================================================================
def build_double_ox_tassel_cart():
    """Diagonal heavy double-ox double-peak felt-tassel domed canopy cart + 2 oxen + 3 attendants."""
    root = group('double_ox_tassel_cart')
    c = Card()

    # Cart oriented heading +X (placed with yaw in JS so it heads NE toward T-junction!)
    cart_x = -0.68
    axle_y = 0.50

    # Twin high multi-spoked wooden wheels (18 spokes, iron-rimmed)
    add_spoked_wheel_vertical(c, cart_x, axle_y, 0.48, radius=0.50, spokes=18, thickness=0.044, axis='z')
    add_spoked_wheel_vertical(c, cart_x, axle_y, -0.48, radius=0.50, spokes=18, thickness=0.044, axis='z')
    add_beam_3d(c, (cart_x, axle_y, -0.58), (cart_x, axle_y, 0.58), 0.032, 0.032, wood_dark)

    # Heavy chassis & open rear rail loaded with wooden trunks & bundles
    add_box_3d(c, cart_x - 0.04, axle_y + 0.02, 0.0, 1.48, 0.075, 0.84, wood_light, wood, wood_dark)
    add_box_3d(c, cart_x + 0.04, axle_y + 0.09, 0.0, 1.24, 0.34, 0.76, wood, wood_dark, wood)
    # Rear luggage trunk & cloth bundle exposed behind canopy
    add_box_3d(c, cart_x - 0.62, axle_y + 0.10, -0.06, 0.32, 0.24, 0.56, wood_light, wood_dark)
    add_box_3d(c, cart_x - 0.64, axle_y + 0.34, 0.08, 0.24, 0.14, 0.34, sack_col, sack_dark)
    # Rear timber railing
    for sz in (-0.36, 0.36):
        add_post(c, cart_x - 0.76, sz, axle_y + 0.08, axle_y + 0.38, 0.018, wood_dark)
    add_beam_3d(c, (cart_x - 0.76, axle_y + 0.36, -0.36), (cart_x - 0.76, axle_y + 0.36, 0.36), 0.018, 0.018, wood)

    # Double-peak felt-tassel domed canopy matching parked_tassel_cart
    add_tassel_canopy(c, cart_x + 0.08, axle_y + 0.44, 0.0, length=1.38, width=0.88, dome_h=0.58, fringe_h=0.22)

    # Two long heavy wooden shafts extending forward (+X) around the shaft ox
    for sz in (-0.28, 0.28):
        add_beam_3d(c, (cart_x + 0.62, axle_y + 0.06, sz), (0.98, 0.56, sz * 0.88), 0.026, 0.026, wood_light, wood_dark)

    # ---- Rear Shaft Ox (夹在双辕间低头迈步发力) ----
    add_quadruped(c, 0.62, 0.0, 0.02, yaw=0.0, kind='ox', head_turn=-0.15, scale=1.02)
    # Neck yoke across shaft ox
    add_box_3d(c, 0.90, 0.58, 0.02, 0.06, 0.07, 0.44, wood_light, wood)

    # ---- Lead Front Ox (前右极硕大健壮耕牛，扭头露双角斜拉) ----
    add_quadruped(c, 1.48, 0.0, -0.26, yaw=0.28, kind='ox', skip_head=True, scale=1.14)
    # Lead ox yoke & taut trace ropes connecting to shafts
    add_box_3d(c, 1.72, 0.66, -0.34, 0.06, 0.07, 0.42, wood_light, wood, yaw=0.28)
    for sz in (-0.24, 0.24):
        add_beam_3d(c, (0.94, 0.56, sz), (1.66, 0.64, -0.34 + sz * 0.45), 0.012, 0.012, sack_dark, wood_dark)

    # ---- 3 Attendants ----
    # 1. North-side driver holding reins (车辕北侧赶牛车夫)
    add_mini_person(c, 0.46, 0.0, -0.62, yaw=0.18, coat=robe_cream, trousers='4a3d35',
                    lean_fwd=0.05, arms='forward', scale=0.98)
    add_beam_3d(c, (0.62, 0.44, -0.58), (1.42, 0.62, -0.32), 0.008, 0.008, sack_dark)
    # 2. South-side shaft-walker striding forward (车轮前侧腰束布巾扶辕帮工)
    add_mini_person(c, 0.06, 0.0, 0.66, yaw=-0.12, coat=robe_ochre, trousers='463d38',
                    lean_fwd=0.08, arms='forward', scale=1.00)
    # 3. Rear pusher lifting/steadying tail & baggage (车尾下方双臂高举托推车尾者)
    add_mini_person(c, cart_x - 0.98, 0.0, 0.08, yaw=0.0, coat=robe_cream, trousers='4a3d35',
                    lean_fwd=0.10, arms='push_up', scale=0.98)

    body_ob = c.export('double_ox_tassel_cart_body')
    body_ob.parent = root
    mark_hinge(body_ob, delay=0.12, flat_h=0.045)

    # Articulated lead ox head + sweeping horns for subtle breathing/nodding
    oh = Card()
    add_box_3d(oh, 0.12, -0.05, 0.0, 0.22, 0.16, 0.16, ox_col, ox_dark)
    add_box_3d(oh, 0.24, -0.07, 0.0, 0.10, 0.11, 0.12, ox_belly, ox_dark)
    for sz in (-1, 1):
        add_beam_3d(oh, (0.08, 0.08, sz * 0.07), (0.14, 0.20, sz * 0.20), 0.018, 0.018, cream)
        add_beam_3d(oh, (0.14, 0.20, sz * 0.20), (0.20, 0.30, sz * 0.15), 0.014, 0.014, rim)
    oh_ob = oh.export('double_ox_tassel_cart_lead_ox_head')
    oh_ob.parent = body_ob
    oh_ob.location = (1.88, 0.36, 0.64)  # Three.js (1.88, 0.64, -0.36)


# ================================================================================================
# 8. 04-06 Cart-Tail Followers (骑马黑毡帽客商 + 挑多层方竹笼脚夫)
# ================================================================================================
def build_cart_tail_followers():
    root = group('cart_tail_followers')
    c = Card()

    # Black felt-hat robed rider on horseback heading +X (angled NE in JS)
    add_quadruped(c, 0.22, 0.0, -0.08, yaw=0.08, kind='horse', with_saddle=True, scale=1.02)
    add_mini_person(c, 0.20, 0.44, -0.08, yaw=0.08, coat=robe_cream, hat='wide_felt',
                    seated=True, arms='forward', scale=0.98)
    # Walking groom beside horse
    add_mini_person(c, 0.26, 0.0, 0.28, yaw=0.10, coat=robe_brown, scale=0.90)

    # Porter carrying stacked square bamboo cages on a shoulder pole
    px, pz = -0.58, 0.14
    add_mini_person(c, px, 0.0, pz, yaw=0.12, coat=robe_ochre, lean_fwd=0.06, arms='forward', scale=0.96)
    add_beam_3d(c, (px - 0.44, 0.50, pz + 0.05), (px + 0.46, 0.54, pz + 0.05), 0.014, 0.014, bamboo, wood)
    for end_x in (px - 0.42, px + 0.44):
        # Suspension cords
        add_beam_3d(c, (end_x, 0.52, pz + 0.05), (end_x, 0.38, pz + 0.05), 0.008, 0.008, bamboo_dark)
        # 2 stacked openwork square bamboo cages
        for cy in (0.10, 0.26):
            add_box_3d(c, end_x, cy, pz + 0.05, 0.20, 0.14, 0.18, bamboo, bamboo_dark, mat_col)
            for bx in (-0.06, 0.0, 0.06):
                add_post(c, end_x + bx, pz + 0.145, cy, cy + 0.14, 0.006, wood_dark)

    ob = c.export('cart_tail_followers_body')
    ob.parent = root
    mark_hinge(ob, delay=0.16, flat_h=0.04)


# ================================================================================================
# 9. 04-06 SW Open Shop & Big Flat Umbrella (西南青瓦大屋、挂牌大圆伞与敞开铺面)
# ================================================================================================
def build_sw_open_shop():
    root = group('sw_open_shop')
    c = Card()

    # Open-front grey-tile house facing -Z (toward street / NE when rotated in JS)
    w, d = 2.65, 1.55
    h_eave = 1.24
    peak = 0.88

    # Rear & side walls
    add_box_3d(c, 0.0, 0.02, d * 0.48, w, h_eave, 0.08, wall_warm, cream)
    add_box_3d(c, -w * 0.48, 0.02, 0.0, 0.08, h_eave, d, wall_warm, cream)
    add_box_3d(c, w * 0.48, 0.02, 0.12, 0.08, h_eave, d - 0.24, wall_warm, cream)
    for sx in (-1, 1):
        gx = sx * w * 0.48
        c.panel([(gx, h_eave, -d * 0.48), (gx, h_eave, d * 0.48), (gx, h_eave + peak, 0.0)], wall_warm)

    # Front open colonnade posts along z = -d * 0.46
    for px in (-1.22, -0.42, 0.42, 1.22):
        add_post(c, px, -d * 0.46, 0.02, h_eave, 0.032, wood)
    add_beam_3d(c, (-1.28, h_eave - 0.03, -d * 0.46), (1.28, h_eave - 0.03, -d * 0.46), 0.028, 0.032, wood_dark)

    # Heavy grey-tile roof
    add_pitched_tile_roof(c, 0.0, h_eave, 0.0, w + 0.22, d + 0.24, peak, ridge_dir='x')

    # Open storefront interior: counter, tables, jars/basins, shopkeeper
    add_box_3d(c, 0.0, 0.0, 0.0, w, 0.03, d, mat_dark, wood_dark)
    add_box_3d(c, 0.35, 0.03, 0.18, 1.15, 0.34, 0.32, wood_light, wood, wood_dark)
    add_box_3d(c, 0.12, 0.37, 0.18, 0.18, 0.12, 0.18, bamboo, bamboo_dark)
    add_box_3d(c, 0.48, 0.37, 0.20, 0.14, 0.16, 0.14, ox_col, wood_dark)
    add_table_and_benches(c, -0.78, -0.22, tw=0.52, td=0.34, th=0.28, benches='r', dishes=True)
    # Shopkeeper leaning over counter
    add_mini_person(c, 0.32, 0.03, 0.44, yaw=-pi * 0.5, coat=robe_dark, lean_fwd=0.08, arms='forward', scale=0.94)

    # Small child peeking over front table toward street (左下桌边张望小童)
    add_mini_person(c, -0.78, 0.03, -0.02, yaw=-pi * 0.5, coat=robe_ochre, hat='child',
                    lean_fwd=0.08, arms='forward', scale=0.60)

    # Big flat-top round umbrella standing under east-front eaves (大平顶圆伞)
    add_umbrella(c, 1.18, -0.96, pole_h=0.96, radius=0.58, dome_h=0.14, flat_top=True, segs=12)

    body_ob = c.export('sw_open_shop_body')
    body_ob.parent = root
    mark_hinge(body_ob, delay=0.08, flat_h=0.045)

    # Articulated hanging vertical wooden plaque under flat umbrella
    pq = Card()
    add_box_3d(pq, 0.0, -0.24, 0.0, 0.12, 0.24, 0.020, wood_dark, paper_white, wood)
    # Ink vertical brush marks
    for ry in (-0.08, -0.14, -0.20):
        pq.panel([(-0.024, ry, 0.013), (0.024, ry, 0.013), (0.024, ry + 0.032, 0.013), (-0.024, ry + 0.032, 0.013)], ink)
    pq_ob = pq.export('sw_open_shop_plaque')
    pq_ob.parent = body_ob
    pq_ob.location = (1.52, 0.96, 0.94)  # Three.js (1.52, 0.94, -0.96)


# ================================================================================================
# 10. 04-06 SE Tall Gable-Truss Hall + Bamboo Awning + Low Rolled-Ridge Roofs
# ================================================================================================
def build_se_gable_hall():
    root = group('se_gable_hall')
    c = Card()

    # Main stately grey-tile hall (gable faces -X toward street center)
    w, d = 2.45, 2.15
    h1, h2 = 1.05, 1.72
    peak = 0.92

    # Base walls (east, south, north)
    add_box_3d(c, 0.0, 0.02, d * 0.48, w, h2, 0.08, wall_warm, cream)
    add_box_3d(c, 0.0, 0.02, -d * 0.48, w, h2, 0.08, wall_warm, cream)
    add_box_3d(c, w * 0.48, 0.02, 0.0, 0.08, h2, d, wall_warm, cream)

    # ---- West-Facing Exposed Timber Gable Truss & Slatted Balcony Window (露明山墙与竖格木栏杆透窗) ----
    gx = -w * 0.48
    # Lower ground-floor wall
    c.panel([(gx, 0.02, -d * 0.48), (gx, 0.02, d * 0.48), (gx, h1, d * 0.48), (gx, h1, -d * 0.48)], cream)
    # Recessed dark window bay + slatted balcony railing (h1..h2)
    c.panel([(gx + 0.04, h1, -d * 0.44), (gx + 0.04, h1, d * 0.44),
             (gx + 0.04, h2, d * 0.44), (gx + 0.04, h2, -d * 0.44)], wood_dark)
    # Slatted wooden balcony railing (竖格木栏杆)
    ox = gx - 0.025
    add_beam_3d(c, (ox, h1 + 0.02, -d * 0.48), (ox, h1 + 0.02, d * 0.48), 0.024, 0.032, wood, wood_dark)
    add_beam_3d(c, (ox, h1 + 0.34, -d * 0.48), (ox, h1 + 0.34, d * 0.48), 0.022, 0.026, wood_light, wood)
    n_slats = 13
    for i in range(n_slats):
        sz = -d * 0.44 + (d * 0.88) * i / (n_slats - 1)
        add_post(c, ox, sz, h1 + 0.03, h1 + 0.34, 0.011, wood_light)

    # Upper gable triangle wall + exposed timber truss (梁枋、驼峰、瓜柱)
    c.panel([(gx, h2, -d * 0.48), (gx, h2, d * 0.48), (gx, h2 + peak, 0.0)], wall_warm)
    add_beam_3d(c, (ox, h2 + 0.02, -d * 0.50), (ox, h2 + 0.02, d * 0.50), 0.028, 0.038, wood, wood_dark)
    z_mid = d * 0.27
    add_beam_3d(c, (ox, h2 + peak * 0.48, -z_mid), (ox, h2 + peak * 0.48, z_mid), 0.024, 0.032, wood, wood_dark)
    # King-post + twin queen-posts
    add_post(c, ox, 0.0, h2 + 0.04, h2 + peak - 0.02, 0.026, wood_dark)
    for sz in (-z_mid * 0.85, z_mid * 0.85):
        add_post(c, ox, sz, h2 + 0.04, h2 + peak * 0.48, 0.022, wood)

    # Heavy grey-tile pitched roof (ridge along X, gable on -X/+X)
    add_pitched_tile_roof(c, 0.0, h2, 0.0, w + 0.26, d + 0.28, peak, ridge_dir='x')

    # ---- North-Side Diamond-Lattice Bamboo Awning + Bearded Black-Capped Man Behind It ----
    ax0, ax1 = -1.05, 0.25
    az0, az1 = -d * 0.48, -d * 0.48 - 0.82
    ay0, ay1 = 1.18, 0.92
    for px in (ax0 + 0.06, ax1 - 0.06):
        add_post(c, px, az1, 0.02, ay1, 0.022, bamboo_dark)
    c.panel([(ax0, ay0, az0), (ax1, ay0, az0), (ax1, ay1, az1), (ax0, ay1, az1)], bamboo)
    # Diamond-lattice ribs on top of bamboo awning
    for i in range(6):
        t = i / 5.0
        lx = ax0 + (ax1 - ax0) * t
        add_beam_3d(c, (lx, ay0 + 0.015, az0), (lx, ay1 + 0.015, az1), 0.010, 0.010, bamboo_dark)
    for j in range(4):
        t = j / 3.0
        lz = az0 + (az1 - az0) * t
        ly = ay0 + (ay1 - ay0) * t + 0.018
        add_beam_3d(c, (ax0, ly, lz), (ax1, ly, lz), 0.010, 0.010, wood)

    # Bearded black-capped man standing behind the bamboo awning (露上半身侧脸东望)
    add_mini_person(c, -0.58, 0.62, az1 + 0.25, yaw=0.35, coat=robe_dark, hat='cap',
                    bearded=True, arms='clasped', scale=0.96)

    # ---- Low Rolled-Ridge Foreground Roofs (前景卷棚小瓦顶, kept low y <= 1.55 so scholar never hidden!) ----
    fx, fz = -0.55, d * 0.5 + 0.85
    fw, fd = 1.55, 0.95
    fh = 0.88
    add_box_3d(c, fx, 0.02, fz, fw - 0.10, fh, fd - 0.10, wall_warm, cream)
    # Curved rolled-ridge roof (卷棚顶 — gentle 3-segment arch, max y ≈ 1.38)
    arch_pts = [(-0.5, 0.0), (-0.25, 0.30), (0.0, 0.42), (0.25, 0.30), (0.5, 0.0)]
    for i in range(len(arch_pts) - 1):
        z_a, y_a = fz + arch_pts[i][0] * fd, fh + arch_pts[i][1]
        z_b, y_b = fz + arch_pts[i + 1][0] * fd, fh + arch_pts[i + 1][1]
        for s in range(8):
            x0 = fx - fw * 0.5 + fw * s / 8
            x1 = fx - fw * 0.5 + fw * (s + 1) / 8
            col = tile if (s + i) % 2 == 0 else tile_dark
            c.panel([(x0, y_a, z_a), (x1, y_a, z_a), (x1, y_b, z_b), (x0, y_b, z_b)], col)

    ob = c.export('se_gable_hall_body')
    ob.parent = root
    mark_hinge(ob, delay=0.06, flat_h=0.045)


# ================================================================================================
# Cycles CPU Verification Close-Up Renderer
# ================================================================================================
def setup_paper_preview_material():
    mat = bpy.data.materials.get('paper')
    if mat is None:
        return
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.86
    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name = 'ink'
    nt.links.new(attr.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])


def render_closeups(render_dir):
    render_dir = Path(render_dir)
    render_dir.mkdir(parents=True, exist_ok=True)
    setup_paper_preview_material()

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 20
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.image_settings.file_format = 'PNG'

    world = bpy.data.worlds.new('preview_world')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.86, 0.79, 0.65, 1.0)
        bg.inputs['Strength'].default_value = 0.85

    sun_data = bpy.data.lights.new('sun', type='SUN')
    sun_data.energy = 2.6
    sun_ob = bpy.data.objects.new('sun', sun_data)
    bpy.context.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (0.65, 0.25, 0.75)

    cam_data = bpy.data.cameras.new('cam')
    cam_data.lens = 45
    cam_ob = bpy.data.objects.new('cam', cam_data)
    bpy.context.collection.objects.link(cam_ob)
    scene.camera = cam_ob

    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, -0.002))
    gnd = bpy.context.active_object
    gnd_mat = bpy.data.materials.new('gnd')
    gnd_mat.use_nodes = True
    gnd_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.76, 0.68, 0.54, 1.0)
    gnd_mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
    gnd.data.materials.append(gnd_mat)

    def set_visibility(root_name):
        def descendants(ob):
            res = {ob}
            for ch in ob.children:
                res |= descendants(ch)
            return res
        target = bpy.data.objects[root_name]
        keep = descendants(target) | {sun_ob, cam_ob, gnd}
        for ob in bpy.data.objects:
            ob.hide_render = ob not in keep

    # Blender coords: (x, -z_three, y_up)
    views = [
        ('wheelwright_shop', (-3.2, -2.6, 2.2), (0.0, 0.0, 0.65)),
        ('blue_awning_tavern', (1.2, -5.2, 2.4), (0.0, -0.3, 0.85)),
        ('double_ox_tassel_cart', (1.8, -3.8, 2.0), (0.2, 0.0, 0.55)),
    ]

    for name, cam_pos, target_pt in views:
        set_visibility(name)
        cam_ob.location = cam_pos
        direction = Vector(target_pt) - Vector(cam_pos)
        cam_ob.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / f'{name}.png')
        bpy.ops.render.render(write_still=True)
        print(f'Rendered closeup: {render_dir / (name + ".png")}')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_wheelwright_shop()
    build_storyteller_crowd()
    build_branch_lane_north()
    build_lane_walkers()
    build_blue_awning_tavern()
    build_parked_tassel_cart()
    build_parked_sedan()
    build_horse_donkey_group()
    build_double_ox_tassel_cart()
    build_cart_tail_followers()
    build_sw_open_shop()
    build_se_gable_hall()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        render_closeups(sys.argv[idx + 1])

    if '--check' in sys.argv:
        verify_glb(OUT, [
            'wheelwright_shop', 'wheelwright_shop_body', 'wheelwright_shop_hammerer', 'wheelwright_shop_baskets',
            'storyteller_crowd', 'storyteller_crowd_body',
            'branch_lane_north', 'branch_lane_north_body',
            'foodbox_carrier', 'foodbox_carrier_body',
            'pole_walker', 'pole_walker_body',
            'blue_awning_tavern', 'blue_awning_tavern_body', 'blue_awning_tavern_valance',
            'parked_tassel_cart', 'parked_tassel_cart_body',
            'parked_sedan', 'parked_sedan_body',
            'horse_donkey_group', 'horse_donkey_group_body', 'horse_donkey_group_horse_head',
            'double_ox_tassel_cart', 'double_ox_tassel_cart_body', 'double_ox_tassel_cart_lead_ox_head',
            'cart_tail_followers', 'cart_tail_followers_body',
            'sw_open_shop', 'sw_open_shop_body', 'sw_open_shop_plaque',
            'se_gable_hall', 'se_gable_hall_body',
        ])


if __name__ == '__main__':
    main()
