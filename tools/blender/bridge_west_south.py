"""Build Chapter 03 Parallel Track C (03-05 Southwest Market & 03-06 South-Bank Tavern & Shouter)
cut-paper assets with Blender in background mode.

Assets exported to public/scenes/03-rainbow-bridge/west_south.glb:
  - sw_ox_cart       : Ox-drawn heavy high-wheel cart + bare-chested bearded puller + rear pusher
  - sw_cutlery_stall : Lattice bamboo awning + ground mat with aligned cutlery/shears + tall-hat viewer
  - sw_tile_hall     : Two-story grey-tile hall with exposed gable timber truss + twin flat-top umbrellas & hanging lantern
  - sw_umbrella_booth: South bridgefoot thatched tea shed (table, benches, 3 guests) + umbrella stall
  - sw_west_barge    : Southwest riverside moored cargo barge
  - sb_open_tavern   : 03-06 South-bank open-front tiled tavern (4 tables, benches, seated diners incl. crossed-leg guest, waiter, umbrella trade table & sack pole)
  - sb_shouter_boat  : 03-06 South-bank moored barge with clear standing rooftop shouter (hands cupped shouting NW) + side waving boatman
  - sw_porter        : Articulated southwest market carrying-pole porter with twin baskets

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/bridge_west_south.py -- --check
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/bridge_west_south.py -- --check --render /path/to/scratch
"""
import sys
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, export_glb, group, hinges, oval, print_line, rect, stroke, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/03-rainbow-bridge/west_south.glb'

# ---- Song-scroll cut-paper color palette (aligned with wharf.py & rainbow_bridge.py) -------------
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
hull_light = 'a6794d'
hull_dark = '6c4a2e'
canopy = 'c9b183'
canopy_dark = '9e8357'
bamboo = 'c9a262'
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
iron = '5c6266'
iron_light = '9aa1a6'
ox_col = '7b5539'
ox_dark = '563925'
ox_belly = '9c7454'
red_accent = '9a4a38'
umbrella_col = 'c8ad7c'
umbrella_dark = '8f7349'


def add_box_3d(c, cx, y0, cz, sx, sy, sz, col_top, col_side, col_end=None):
    """Add an axis-aligned 3D box in Three.js coordinates (x, y_up, z_depth)."""
    if col_end is None:
        col_end = col_side
    hx, hz = sx / 2, sz / 2
    y1 = y0 + sy
    # Top & bottom
    c.panel([(cx - hx, y1, cz - hz), (cx + hx, y1, cz - hz), (cx + hx, y1, cz + hz), (cx - hx, y1, cz + hz)], col_top)
    c.panel([(cx - hx, y0, cz + hz), (cx + hx, y0, cz + hz), (cx + hx, y0, cz - hz), (cx - hx, y0, cz - hz)], col_end)
    # Front (+z) & back (-z)
    c.panel([(cx - hx, y0, cz + hz), (cx + hx, y0, cz + hz), (cx + hx, y1, cz + hz), (cx - hx, y1, cz + hz)], col_side)
    c.panel([(cx + hx, y0, cz - hz), (cx - hx, y0, cz - hz), (cx - hx, y1, cz - hz), (cx + hx, y1, cz - hz)], col_side)
    # Left (-x) & right (+x)
    c.panel([(cx - hx, y0, cz - hz), (cx - hx, y0, cz + hz), (cx - hx, y1, cz + hz), (cx - hx, y1, cz - hz)], col_end)
    c.panel([(cx + hx, y0, cz + hz), (cx + hx, y0, cz - hz), (cx + hx, y1, cz - hz), (cx + hx, y1, cz + hz)], col_end)


def add_post(c, x, z, y0, y1, r=0.026, col=wood):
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


def add_umbrella(c, cx, cz, pole_h=0.88, radius=0.46, dome_h=0.14, flat_top=False, segs=12):
    """Add a Song-style round paper umbrella (standard or wide flat-top)."""
    add_post(c, cx, cz, 0.0, pole_h + dome_h * 0.5, 0.018, wood)
    y_rim = pole_h
    y_top = pole_h + dome_h
    r_top = radius * (0.24 if flat_top else 0.04)
    # Top cap if flat-top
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
        # Hanging valance rim skirt (paper material is already DoubleSide — no coplanar underside face!)
        c.panel([p0, p1, (p1[0], y_rim - 0.038, p1[2]), (p0[0], y_rim - 0.038, p0[2])], wood_dark)


def add_table_and_benches(c, cx, cz, tw=0.48, td=0.34, th=0.29, benches='lr', dishes=True):
    """Song wooden square/rectangular dining table with benches and optional wine pot/bowls."""
    # Tabletop
    add_box_3d(c, cx, th - 0.025, cz, tw, 0.028, td, wood_light, wood, wood_dark)
    # Apron frame
    add_box_3d(c, cx, th - 0.075, cz, tw - 0.06, 0.05, td - 0.06, wood_dark, wood_dark)
    # Four legs
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, cx + sx * (tw * 0.44), cz + sz * (td * 0.42), 0.0, th - 0.02, 0.016, wood)
    if dishes:
        # Wine flagon & 2 ceramic bowls
        add_box_3d(c, cx - 0.06, th + 0.003, cz - 0.02, 0.045, 0.075, 0.045, cream, 'c7bda3', '9c927a')
        add_box_3d(c, cx + 0.07, th + 0.003, cz + 0.03, 0.052, 0.026, 0.052, cream, 'd5ccb2')
        add_box_3d(c, cx - 0.01, th + 0.003, cz + 0.07, 0.048, 0.024, 0.048, cream, 'd5ccb2')
    # Benches
    if 'l' in benches:
        bx = cx - tw * 0.5 - 0.14
        add_box_3d(c, bx, 0.16, cz, 0.11, 0.024, td * 0.96, wood_light, wood)
        for sz in (-1, 1):
            add_post(c, bx, cz + sz * td * 0.36, 0.0, 0.16, 0.014, wood_dark)
    if 'r' in benches:
        bx = cx + tw * 0.5 + 0.14
        add_box_3d(c, bx, 0.16, cz, 0.11, 0.024, td * 0.96, wood_light, wood)
        for sz in (-1, 1):
            add_post(c, bx, cz + sz * td * 0.36, 0.0, 0.16, 0.014, wood_dark)
    if 'f' in benches:
        bz = cz + td * 0.5 + 0.14
        add_box_3d(c, cx, 0.16, bz, tw * 0.92, 0.024, 0.11, wood_light, wood)
        for sx in (-1, 1):
            add_post(c, cx + sx * tw * 0.36, bz, 0.0, 0.16, 0.014, wood_dark)


def add_mini_person(c, cx, y0, cz, yaw=0.0, coat=robe_blue, trousers='463d38',
                    seated=False, crossed_leg=False, tall_hat=False,
                    lean_fwd=0.0, arms='down', bare_chest=False, bearded=False,
                    scale=1.0):
    """Build a crisp 3D faceted cut-paper figure directly inside Card c at (cx, y0, cz) facing +X rotated by yaw."""
    ca, sa = cos(yaw), sin(yaw)

    def xform(lx, ly, lz):
        # Local +X = forward, +Y = up, +Z = right
        rx = lx * ca - lz * sa
        rz = lx * sa + lz * ca
        return (cx + rx * scale, y0 + ly * scale, cz + rz * scale)

    def box(lx, ly0, lz, sx, sy, sz, ct, cs, ce=None):
        if ce is None:
            ce = cs
        hx, hz = sx / 2, sz / 2
        ly1 = ly0 + sy
        pts_top = [xform(lx - hx, ly1, lz - hz), xform(lx + hx, ly1, lz - hz),
                   xform(lx + hx, ly1, lz + hz), xform(lx - hx, ly1, lz + hz)]
        pts_f = [xform(lx + hx, ly0, lz - hz), xform(lx + hx, ly0, lz + hz),
                 xform(lx + hx, ly1, lz + hz), xform(lx + hx, ly1, lz - hz)]
        pts_b = [xform(lx - hx, ly0, lz + hz), xform(lx - hx, ly0, lz - hz),
                 xform(lx - hx, ly1, lz - hz), xform(lx - hx, ly1, lz + hz)]
        pts_l = [xform(lx - hx, ly0, lz - hz), xform(lx + hx, ly0, lz - hz),
                 xform(lx + hx, ly1, lz - hz), xform(lx - hx, ly1, lz - hz)]
        pts_r = [xform(lx + hx, ly0, lz + hz), xform(lx - hx, ly0, lz + hz),
                 xform(lx - hx, ly1, lz + hz), xform(lx + hx, ly1, lz + hz)]
        c.panel(pts_top, ct)
        c.panel(pts_f, cs)
        c.panel(pts_b, cs)
        c.panel(pts_l, ce)
        c.panel(pts_r, ce)

    def limb(p0, p1, r, col):
        a = xform(*p0)
        b = xform(*p1)
        add_beam_3d(c, a, b, r * scale, r * scale, col, col)

    if seated:
        # Seated thighs & shins
        hip_y = 0.185
        box(0.0, hip_y - 0.02, 0.0, 0.11, 0.06, 0.13, coat, coat)
        if crossed_leg:
            # Left leg planted, right leg casually crossed over left knee (原画 03-06 翘腿食客!)
            limb((0.02, hip_y, -0.042), (0.11, hip_y - 0.01, -0.042), 0.026, trousers)
            limb((0.11, hip_y - 0.01, -0.042), (0.11, 0.01, -0.042), 0.022, trousers)
            limb((0.02, hip_y + 0.01, 0.042), (0.12, hip_y + 0.05, -0.02), 0.026, trousers)
            limb((0.12, hip_y + 0.05, -0.02), (0.15, 0.09, -0.08), 0.020, trousers)
        else:
            for sz in (-0.042, 0.042):
                limb((0.02, hip_y, sz), (0.11, hip_y - 0.01, sz), 0.025, trousers)
                limb((0.11, hip_y - 0.01, sz), (0.11, 0.01, sz), 0.022, trousers)
        torso_y0 = hip_y + 0.02
        torso_h = 0.24
    else:
        # Standing / striding legs
        stride = 0.055 if lean_fwd > 0.04 else 0.02
        limb((-stride, 0.01, -0.042), (0.0, 0.23, -0.042), 0.026, trousers)
        limb((stride, 0.01, 0.042), (0.0, 0.23, 0.042), 0.026, trousers)
        # Shoes
        box(-stride + 0.015, 0.0, -0.042, 0.075, 0.026, 0.044, ink, ink)
        box(stride + 0.015, 0.0, 0.042, 0.075, 0.026, 0.044, ink, ink)
        torso_y0 = 0.22
        torso_h = 0.25

    # Torso (tilted forward by lean_fwd)
    sh_x = lean_fwd
    sh_y = torso_y0 + torso_h
    upper_col = skin_tan if bare_chest else coat
    # Lower robe / waist sash
    box(lean_fwd * 0.25, torso_y0, 0.0, 0.11, torso_h * 0.45, 0.145, coat, coat, wood_dark)
    # Upper chest
    box(lean_fwd * 0.75, torso_y0 + torso_h * 0.40, 0.0, 0.105, torso_h * 0.62, 0.155, upper_col, upper_col, upper_col)
    if bare_chest:
        # Draped cloth sash across one shoulder
        limb((lean_fwd * 0.3, torso_y0 + 0.06, -0.075), (sh_x, sh_y - 0.02, 0.065), 0.022, robe_cream)

    # Head + hair / hat
    hx = sh_x + 0.025 + lean_fwd * 0.15
    hy = sh_y + 0.055
    box(hx, hy - 0.045, 0.0, 0.088, 0.095, 0.088, skin, skin, skin)
    if bearded:
        box(hx + 0.032, hy - 0.052, 0.0, 0.042, 0.042, 0.078, hair, hair)
        box(hx - 0.008, hy + 0.028, 0.0, 0.105, 0.045, 0.102, hair, hair)
    elif tall_hat:
        # Song tall scholarly/merchant black cap (高帽深袍观物客)
        box(hx, hy + 0.032, 0.0, 0.105, 0.026, 0.105, hair, hair)
        box(hx - 0.005, hy + 0.056, 0.0, 0.078, 0.095, 0.078, hair, hair, hair_edge)
    else:
        box(hx - 0.005, hy + 0.026, 0.0, 0.094, 0.040, 0.094, hair, hair, hair_edge)
        box(hx - 0.028, hy + 0.060, 0.0, 0.042, 0.032, 0.042, hair, hair)

    # Arms
    arm_col = skin_tan if bare_chest else coat
    if arms == 'shout_cup':
        # Both hands raised high to mouth/forehead cupping & shouting! (03-06 船顶呼喊船工)
        for sz in (-0.088, 0.088):
            elbow = (sh_x + 0.09, sh_y + 0.01, sz * 1.15)
            hand = (hx + 0.085, hy + 0.035, sz * 0.55)
            limb((sh_x, sh_y - 0.02, sz), elbow, 0.024, arm_col)
            limb(elbow, hand, 0.022, arm_col)
            box(hand[0], hand[1] - 0.018, hand[2], 0.038, 0.042, 0.034, skin, skin)
    elif arms == 'wave_one':
        # One arm raised high waving, other down
        limb((sh_x, sh_y - 0.02, -0.088), (sh_x + 0.05, sh_y + 0.18, -0.11), 0.024, arm_col)
        box(sh_x + 0.05, sh_y + 0.18, -0.11, 0.042, 0.052, 0.034, skin, skin)
        limb((sh_x, sh_y - 0.02, 0.088), (sh_x + 0.04, sh_y - 0.12, 0.095), 0.022, arm_col)
    elif arms == 'pull':
        # Reaching forward & down gripping ox-cart ropes
        for sz in (-0.088, 0.088):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.14, sh_y - 0.12, sz * 0.72), 0.025, arm_col)
            box(sh_x + 0.14, sh_y - 0.14, sz * 0.72, 0.042, 0.040, 0.040, skin, skin)
    elif arms == 'push':
        # Pushing forward solidly against cart rear rail
        for sz in (-0.088, 0.088):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.18, sh_y - 0.04, sz * 0.85), 0.024, arm_col)
            box(sh_x + 0.18, sh_y - 0.055, sz * 0.85, 0.038, 0.038, 0.038, skin, skin)
    elif arms == 'serve':
        # Waiter carrying a bowl forward
        for sz in (-0.082, 0.082):
            limb((sh_x, sh_y - 0.03, sz), (sh_x + 0.13, sh_y - 0.08, sz * 0.45), 0.021, arm_col)
        box(sh_x + 0.15, sh_y - 0.09, 0.0, 0.068, 0.032, 0.068, cream, 'd5ccb2')
    elif arms == 'trade':
        # Seated guest reaching hand across table
        limb((sh_x, sh_y - 0.03, -0.08), (sh_x + 0.13, sh_y - 0.07, -0.03), 0.021, arm_col)
        limb((sh_x, sh_y - 0.03, 0.08), (sh_x + 0.06, sh_y - 0.12, 0.07), 0.021, arm_col)
    else:
        for sz in (-0.085, 0.085):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.03, sh_y - 0.17, sz * 0.95), 0.022, arm_col)


def build_roof_pair(h, name_prefix, width, ridge_h, run, drop, style='tile', cx=0, cz=0, delay=.35):
    """Exact ridge-centered roof pair matching wharf.py so both slopes meet cleanly at z=cz."""
    length = hypot(run, drop)
    slope = atan2(drop, run)
    straw = style == 'straw'
    rng = Random(int(width * 137 + ridge_h * 91 + (1 if straw else 2)))

    for sign in (-1, 1):
        c = Card()
        left = -width * .5
        shape = [(left, 0), (width * .5, 0), (width * .5, length), (left, length)]
        c.profile(shape, thatch if straw else tile, .020)
        first = len(c.vertices)
        if straw:
            count = max(8, round(width / .09))
            step = width / count
            for i in range(count):
                u = left + (i + .5) * step
                print_line(c, (u, .02), (u + rng.uniform(-.015, .015), length - .02),
                           .026, rng.choice([thatch_dark, thatch_light]), .015)
            print_line(c, (left, .04), (width * .5, .04), .045, wood_dark, .017)
        else:
            count = max(10, round(width / .11))
            step = width / count
            for i in range(count + 1):
                u = left + i * step
                print_line(c, (u, .01), (u, length - .01), .017, tile_dark, .015)
            for j in range(1, 6):
                v = j * length / 6
                print_line(c, (left, v), (width * .5, v), .012, tile_mid, .014)
            # Ridge beam & eave drip trim
            print_line(c, (left, .035), (width * .5, .035), .055, tile_dark, .018)
            print_line(c, (left, length - .025), (width * .5, length - .025), .028, ink, .017)
        if sign > 0:
            for i in range(first, len(c.vertices)):
                x, y, z = c.vertices[i]
                c.vertices[i] = (x, -y, z)
        h(c, f'{name_prefix}_{"front" if sign > 0 else "back"}', cx, cz, 0, ridge_h, slope, sign, delay)


# =================================================================================================
# 1. sw_ox_cart — 03-05 牛拉重载高轮大车组 (1 耕牛 + 1 赤膊须发壮汉 + 高轮重载木车 + 1 推扶脚夫)
#    Oriented facing -X (heading west along the southwest road).
# =================================================================================================
def build_sw_ox_cart():
    root = group('sw_ox_cart')
    c = Card()

    # ---- A. High-Wheel Heavy Timber Cart (center x = +0.52) ----
    cart_x = 0.52
    wheel_r = 0.34
    wheel_z = 0.36
    axle_y = wheel_r

    # Twin 12-spoke high wooden wheels resting accurately at y = 0.0
    for wz in (-wheel_z, wheel_z):
        segs = 12
        r_in = wheel_r - 0.045
        for i in range(segs):
            a0 = 2 * pi * i / segs
            a1 = 2 * pi * (i + 1) / segs
            # Outer rim segment (both faces + tread)
            p0o = (cart_x + wheel_r * cos(a0), axle_y + wheel_r * sin(a0), wz)
            p1o = (cart_x + wheel_r * cos(a1), axle_y + wheel_r * sin(a1), wz)
            p0i = (cart_x + r_in * cos(a0), axle_y + r_in * sin(a0), wz)
            p1i = (cart_x + r_in * cos(a1), axle_y + r_in * sin(a1), wz)
            for dz in (-0.018, 0.018):
                c.panel([(p0i[0], p0i[1], wz + dz), (p0o[0], p0o[1], wz + dz),
                         (p1o[0], p1o[1], wz + dz), (p1i[0], p1i[1], wz + dz)], wood)
            # Tread
            c.panel([(p0o[0], p0o[1], wz - 0.018), (p0o[0], p0o[1], wz + 0.018),
                     (p1o[0], p1o[1], wz + 0.018), (p1o[0], p1o[1], wz - 0.018)], wood_dark)
            # Spoke from hub to inner rim
            add_beam_3d(c, (cart_x, axle_y, wz), (cart_x + r_in * cos(a0), axle_y + r_in * sin(a0), wz),
                        0.012, 0.012, wood_light, wood)
        # Hub
        add_box_3d(c, cart_x, axle_y - 0.048, wz, 0.095, 0.096, 0.085, wood_dark, wood)

    # Transverse axle & twin long shafts extending forward to x = -0.18
    add_box_3d(c, cart_x, axle_y - 0.032, 0.0, 0.075, 0.064, wheel_z * 2 + 0.08, wood_dark, wood)
    for sz in (-0.25, 0.25):
        add_beam_3d(c, (cart_x + 0.44, axle_y + 0.05, sz), (-0.18, axle_y + 0.01, sz * 0.72),
                    0.024, 0.026, wood, wood_dark)

    # Slatted timber cargo bed & side rails
    bed_y = axle_y + 0.06
    add_box_3d(c, cart_x + 0.02, bed_y, 0.0, 0.88, 0.045, 0.56, wood_light, wood)
    for sz in (-0.27, 0.27):
        # Top rail & vertical stakes
        add_box_3d(c, cart_x + 0.02, bed_y + 0.22, sz, 0.88, 0.034, 0.032, wood, wood_dark)
        for sx in (-0.36, -0.12, 0.12, 0.36):
            add_post(c, cart_x + sx, sz, bed_y + 0.04, bed_y + 0.24, 0.016, wood_dark)
    # Rear rail (where pusher's hands rest!)
    add_box_3d(c, cart_x + 0.44, bed_y + 0.22, 0.0, 0.036, 0.038, 0.56, wood, wood_dark)

    # High-piled arched woven straw mats & tied cargo bundles (原画车厢高堆圆拱草席与扎口货包)
    arch_pts = [(-0.26, bed_y + 0.14), (-0.23, bed_y + 0.36), (-0.12, bed_y + 0.52),
                (0.0, bed_y + 0.57), (0.12, bed_y + 0.52), (0.23, bed_y + 0.36), (0.26, bed_y + 0.14)]
    bx0, bx1 = cart_x - 0.36, cart_x + 0.38
    for i in range(len(arch_pts) - 1):
        z0, y0 = arch_pts[i]
        z1, y1 = arch_pts[i + 1]
        col = sack_col if i % 2 == 0 else canopy
        c.panel([(bx0, y0, z0), (bx1, y0, z0), (bx1, y1, z1), (bx0, y1, z1)], col)
    # End caps of cargo mound
    for ex in (bx0, bx1):
        c.panel([(ex, y, z) for z, y in arch_pts], sack_dark)
    # Tight binding ropes across the arched cargo load
    for rx in (cart_x - 0.22, cart_x + 0.02, cart_x + 0.24):
        for i in range(len(arch_pts) - 1):
            z0, y0 = arch_pts[i]
            z1, y1 = arch_pts[i + 1]
            c.panel([(rx - 0.014, y0 + 0.010, z0), (rx + 0.014, y0 + 0.010, z0),
                     (rx + 0.014, y1 + 0.010, z1), (rx - 0.014, y1 + 0.010, z1)], wood_dark)
    # Extra tied sacks tucked at front & back
    add_box_3d(c, cart_x - 0.38, bed_y + 0.05, 0.0, 0.18, 0.24, 0.44, mat_col, sack_col, sack_dark)

    # ---- B. Bare-Chested Bearded Puller leaning forward at shaft front (x = -0.26) ----
    # Facing -X (yaw = pi)
    add_mini_person(c, -0.26, 0.0, 0.0, yaw=pi, coat=robe_brown, trousers='4a3c35',
                    lean_fwd=0.09, arms='pull', bare_chest=True, bearded=True, scale=1.06)

    # ---- C. Rear Pushing Helper gripping cart rear rail (x = +1.18) ----
    add_mini_person(c, 1.18, 0.0, 0.0, yaw=pi, coat=robe_cream, trousers='483e39',
                    lean_fwd=0.10, arms='push', scale=1.02)

    # ---- D. Draft Ox straining forward at front (body center x = -0.98, facing -X) ----
    ox_x = -0.98
    # Barrel torso (warm brown back, lighter flanks)
    add_box_3d(c, ox_x, 0.26, 0.0, 0.54, 0.27, 0.24, ox_col, ox_col, ox_dark)
    # Muscular shoulder hump (牛肩峰)
    add_box_3d(c, ox_x - 0.17, 0.48, 0.0, 0.18, 0.09, 0.20, ox_dark, ox_col)
    # Four striding ox legs touching y = 0.0
    for lx, lz, step in ((-0.20, -0.085, -0.04), (-0.20, 0.085, 0.04),
                         (0.20, -0.085, 0.04), (0.20, 0.085, -0.04)):
        add_beam_3d(c, (ox_x + lx, 0.30, lz), (ox_x + lx + step, 0.02, lz), 0.026, 0.026, ox_dark, ox_col)
        add_box_3d(c, ox_x + lx + step, 0.0, lz, 0.055, 0.032, 0.052, ink, ink)
    # Wooden neck yoke (牛轭) snugly across shoulder/neck
    yoke_x = ox_x - 0.22
    add_box_3d(c, yoke_x, 0.46, 0.0, 0.055, 0.065, 0.34, wood_light, wood)
    for sz in (-0.13, 0.13):
        add_post(c, yoke_x, sz, 0.32, 0.48, 0.016, wood_dark)

    # ---- E. Twin Taut Harness Ropes connecting Ox Yoke -> Puller Shoulders -> Cart Shafts ----
    for sz in (-1, 1):
        p_yoke = (yoke_x, 0.45, sz * 0.14)
        p_puller = (-0.28, 0.43, sz * 0.10)
        p_shaft = (-0.14, axle_y + 0.03, sz * 0.19)
        add_beam_3d(c, p_yoke, p_puller, 0.011, 0.011, sack_dark, wood_dark)
        add_beam_3d(c, p_puller, p_shaft, 0.011, 0.011, sack_dark, wood_dark)

    body_ob = c.export('sw_ox_cart_body')
    body_ob.parent = root
    body_ob['hinge'] = True
    body_ob['foldAngle'] = pi / 2
    body_ob['flatHeight'] = 0.04
    body_ob['delay'] = 0.10

    # Separate hinged ox head + curved horns for subtle nodding animation
    hd = Card()
    add_box_3d(hd, -0.08, -0.04, 0.0, 0.18, 0.14, 0.14, ox_col, ox_dark, ox_col)
    add_box_3d(hd, -0.17, -0.07, 0.0, 0.08, 0.09, 0.10, ox_belly, ox_dark)  # muzzle
    # Curved twin horns
    for sz in (-1, 1):
        add_beam_3d(hd, (-0.03, 0.08, sz * 0.06), (-0.06, 0.15, sz * 0.14), 0.014, 0.014, cream, mat_dark)
        add_beam_3d(hd, (-0.06, 0.15, sz * 0.14), (-0.11, 0.18, sz * 0.12), 0.011, 0.011, ink, mat_dark)
    hd_ob = hd.export('sw_ox_cart_ox_head')
    hd_ob.parent = body_ob
    hd_ob.location = (ox_x - 0.25, 0.0, 0.42)

    # Separate ox tail for gentle swish
    tl = Card()
    add_beam_3d(tl, (0.0, 0.0, 0.0), (0.09, -0.22, 0.0), 0.012, 0.012, ox_dark, ox_col)
    add_box_3d(tl, 0.095, -0.25, 0.0, 0.035, 0.055, 0.035, hair, hair)
    tl_ob = tl.export('sw_ox_cart_ox_tail')
    tl_ob.parent = body_ob
    tl_ob.location = (ox_x + 0.27, 0.0, 0.44)

    return root


# =================================================================================================
# 2. sw_cutlery_stall — 03-05 刀剪杂货地席摊 (菱格方棚 + 刀剪地席 + 高帽深袍站立观物客 + 摊主)
# =================================================================================================
def build_sw_cutlery_stall():
    root = group('sw_cutlery_stall')
    c = Card()

    # Four timber posts supporting a slanted lattice-weave bamboo square awning (菱格方棚)
    aw, ad = 1.56, 0.88
    h_back, h_front = 0.88, 1.04
    for sx in (-1, 1):
        add_post(c, sx * (aw * 0.45), -ad * 0.42, 0.0, h_back, 0.024, wood)
        add_post(c, sx * (aw * 0.45), ad * 0.42, 0.0, h_front, 0.024, wood)
    # Cross beams
    add_beam_3d(c, (-aw * 0.48, h_back, -ad * 0.42), (aw * 0.48, h_back, -ad * 0.42), 0.020, 0.020, wood_dark)
    add_beam_3d(c, (-aw * 0.48, h_front, ad * 0.42), (aw * 0.48, h_front, ad * 0.42), 0.020, 0.020, wood_dark)

    # Slanted woven bamboo awning roof + crisp diagonal lattice strips
    c.panel([(-aw * 0.52, h_back + 0.01, -ad * 0.50), (aw * 0.52, h_back + 0.01, -ad * 0.50),
             (aw * 0.52, h_front + 0.01, ad * 0.50), (-aw * 0.52, h_front + 0.01, ad * 0.50)], canopy)
    # Diagonal lattice lines strictly hugging the slanted roof plane
    def roof_y(z_val):
        t = (z_val + ad * 0.50) / ad
        return h_back + 0.022 + t * (h_front - h_back)

    for i in range(-4, 6):
        u0 = i * 0.24
        x0 = max(-aw * 0.49, min(aw * 0.49, u0 - 0.36))
        x1 = max(-aw * 0.49, min(aw * 0.49, u0 + 0.36))
        if abs(x1 - x0) > 0.08:
            t0 = (x0 - (u0 - 0.36)) / 0.72
            t1 = (x1 - (u0 - 0.36)) / 0.72
            z0 = -ad * 0.47 + t0 * ad * 0.94
            z1 = -ad * 0.47 + t1 * ad * 0.94
            add_beam_3d(c, (x0, roof_y(z0), z0), (x1, roof_y(z1), z1), 0.011, 0.007, wood_dark)
            add_beam_3d(c, (x0, roof_y(-z0), -z0), (x1, roof_y(-z1), -z1), 0.011, 0.007, wood_dark)

    # Ground display mat in front of the awning (+Z side) with neatly arrayed knives & shears!
    mx, mz, mw, md = 0.14, 0.46, 1.18, 0.52
    add_box_3d(c, mx, 0.004, mz, mw, 0.014, md, mat_col, mat_dark)
    # Border trim on mat
    add_box_3d(c, mx, 0.019, mz - md * 0.46, mw, 0.004, 0.022, mat_dark, mat_dark)
    add_box_3d(c, mx, 0.019, mz + md * 0.46, mw, 0.004, 0.022, mat_dark, mat_dark)
    # Two neat rows of slender iron knives, shears & household metalwares (原画刀剪杂货地席)
    for row_z in (mz - 0.11, mz + 0.10):
        for k in range(9):
            kx = mx - mw * 0.40 + k * (mw * 0.80 / 8)
            # Blade
            c.panel([(kx - 0.014, 0.023, row_z - 0.075), (kx + 0.014, 0.023, row_z - 0.075),
                     (kx + 0.010, 0.023, row_z + 0.035), (kx - 0.010, 0.023, row_z + 0.035)],
                    iron if k % 2 == 0 else iron_light)
            # Wooden handle / shear loop
            c.panel([(kx - 0.016, 0.024, row_z + 0.035), (kx + 0.016, 0.024, row_z + 0.035),
                     (kx + 0.016, 0.024, row_z + 0.078), (kx - 0.016, 0.024, row_z + 0.078)], wood_dark)
    # Small wooden bench beside the mat
    add_box_3d(c, mx + mw * 0.5 + 0.16, 0.15, mz - 0.08, 0.24, 0.024, 0.12, wood_light, wood)
    for sx in (-0.08, 0.08):
        add_post(c, mx + mw * 0.5 + 0.16 + sx, mz - 0.08, 0.0, 0.15, 0.014, wood_dark)

    # Low wooden counter & stall keeper inside the awning
    add_box_3d(c, -0.05, 0.26, -0.10, 0.86, 0.03, 0.30, wood_light, wood)
    for sx in (-0.36, 0.36):
        add_post(c, -0.05 + sx, -0.10, 0.0, 0.26, 0.018, wood_dark)
    add_mini_person(c, -0.05, 0.0, -0.32, yaw=pi / 2, coat=robe_ochre, arms='trade', scale=0.96)

    # Tall-hat dark-robed standing scholar/merchant inspecting the cutlery mat (高帽深袍站立观物客)
    add_mini_person(c, -0.62, 0.0, 0.42, yaw=-0.25, coat=robe_dark, trousers=robe_dark,
                    tall_hat=True, lean_fwd=0.03, arms='down', scale=1.08)

    ob = c.export('sw_cutlery_stall_body')
    ob.parent = root
    ob['hinge'] = True
    ob['foldAngle'] = pi / 2
    ob['flatHeight'] = 0.035
    ob['delay'] = 0.12
    return root


# =================================================================================================
# 3. sw_tile_hall — 03-05 东南青瓦露明梁架大楼 + 檐前双平顶大圆伞与小灯笼/招幌
# =================================================================================================
def build_sw_tile_hall():
    root = group('sw_tile_hall')
    h = hinges(root, 'sw_tile_hall_')

    w, d = 2.72, 1.38
    h1 = 0.88   # open ground floor height
    h2 = 1.46   # eave height
    peak = 0.72  # gable rise above h2 -> ridge at 2.18

    # ---- A. Ground-floor open colonnade & upper exposed-beam gable walls ----
    # Front (-Z facing the street!) is open colonnade; rear (+Z) is solid wall
    body = Card()
    # Ground floor plinth
    add_box_3d(body, 0.0, 0.0, 0.0, w + 0.08, 0.06, d + 0.08, 'b9ad95', '8e826d')
    # Front open columns (at z = -d/2) + upper frieze beam
    for i in range(4):
        px = -w * 0.46 + i * (w * 0.92 / 3)
        add_post(body, px, -d * 0.46, 0.06, h2, 0.036, wood)
        # Bracket dougong cap (斗拱)
        add_box_3d(body, px, h2 - 0.08, -d * 0.48, 0.14, 0.065, 0.12, wood_light, wood_dark)
    add_box_3d(body, 0.0, h1, -d * 0.46, w, 0.055, 0.075, wood_dark, wood)
    add_box_3d(body, 0.0, h2 - 0.04, -d * 0.46, w + 0.10, 0.065, 0.085, wood_dark, wood)

    # Second-floor front lattice windows between posts (二层木格透窗)
    for i in range(3):
        wx = -w * 0.305 + i * (w * 0.305)
        add_box_3d(body, wx, h1 + 0.06, -d * 0.45, w * 0.25, h2 - h1 - 0.14, 0.03, wall_warm, wall_warm)
        # Window mullion lattice
        add_box_3d(body, wx, h1 + 0.16, -d * 0.47, w * 0.18, 0.28, 0.025, wood_dark, ink)
        for mx in (-0.06, 0.0, 0.06):
            add_post(body, wx + mx, -d * 0.485, h1 + 0.16, h1 + 0.44, 0.008, wood_light)

    # Rear & side lower walls
    add_box_3d(body, 0.0, 0.06, d * 0.47, w, h2 - 0.06, 0.06, wall_warm, cream, wall_warm)
    # Interior counter & shadowy silhouette figure inside open ground floor
    add_box_3d(body, 0.15, 0.06, -0.05, 1.45, 0.34, 0.26, wood_light, wood)
    add_mini_person(body, 0.25, 0.06, 0.18, yaw=-pi / 2, coat=robe_dark, scale=0.92)

    # ---- B. Exposed Timber Truss Gable Walls on East & West Ends (原画山墙露明梁架与斗拱!) ----
    for side in (-1, 1):
        gx = side * (w * 0.48)
        # Lower side wall
        body.panel([(gx, 0.06, -d * 0.48), (gx, 0.06, d * 0.48),
                    (gx, h2, d * 0.48), (gx, h2, -d * 0.48)], cream)
        # Upper gable triangle backdrop
        body.panel([(gx, h2, -d * 0.48), (gx, h2, d * 0.48), (gx, h2 + peak, 0.0)], wall_warm)
        # Exposed horizontal tie-beams (露明大梁/平梁) slightly proud of gable face
        ox = gx + side * 0.024
        # Main tie-beam at h2
        add_beam_3d(body, (ox, h2 + 0.02, -d * 0.50), (ox, h2 + 0.02, d * 0.50), 0.026, 0.036, wood, wood_dark)
        # Upper collar beam at h2 + peak*0.48
        z_mid = d * 0.27
        add_beam_3d(body, (ox, h2 + peak * 0.46, -z_mid), (ox, h2 + peak * 0.46, z_mid), 0.022, 0.030, wood, wood_dark)
        # Central king-post (脊瓜柱) & twin queen-posts (驼峰/蜀柱)
        add_post(body, ox, 0.0, h2 + 0.04, h2 + peak - 0.02, 0.024, wood_dark)
        for sz in (-z_mid * 0.85, z_mid * 0.85):
            add_post(body, ox, sz, h2 + 0.04, h2 + peak * 0.46, 0.020, wood)
            # Bracket block (斗拱) atop each queen-post
            add_box_3d(body, ox, h2 + peak * 0.42, sz, 0.055, 0.055, 0.11, wood_light, wood_dark)
        # Rafters along gable verge
        add_beam_3d(body, (ox, h2 - 0.04, -d * 0.54), (ox, h2 + peak + 0.03, 0.0), 0.024, 0.026, wood_dark)
        add_beam_3d(body, (ox, h2 - 0.04, d * 0.54), (ox, h2 + peak + 0.03, 0.0), 0.024, 0.026, wood_dark)
        # Decorative gable lattice window (山花透窗)
        add_box_3d(body, ox, h2 + 0.12, 0.0, 0.035, 0.22, 0.18, wood_dark, ink)

    # ---- C. Twin Wide Flat-Top Round Umbrellas in Front of Eave (-Z side) + Steamer Stall ----
    # Positioned at z = -d*0.5 - 0.58 = -1.27, clearly visible in front of the hall!
    u_z = -1.24
    add_umbrella(body, -0.58, u_z, pole_h=0.86, radius=0.48, dome_h=0.11, flat_top=True, segs=14)
    add_umbrella(body, 0.44, u_z - 0.08, pole_h=0.88, radius=0.46, dome_h=0.11, flat_top=True, segs=14)
    # Steamer baskets & stall counter under the umbrellas
    add_box_3d(body, -0.05, 0.26, u_z + 0.10, 0.82, 0.035, 0.32, wood_light, wood)
    for sx in (-0.34, 0.34):
        add_post(body, -0.05 + sx, u_z + 0.10, 0.0, 0.26, 0.018, wood_dark)
    # Stacked round wooden steamers (高叠蒸笼)
    for k in range(4):
        add_box_3d(body, 0.18, 0.30 + k * 0.068, u_z + 0.08, 0.18, 0.062, 0.18, bamboo, mat_dark, wood_light)
    add_mini_person(body, -0.22, 0.0, u_z + 0.26, yaw=-pi / 2, coat=robe_cream, scale=0.94)

    bob = body.export('sw_tile_hall_body')
    bob.parent = root
    bob['hinge'] = True
    bob['foldAngle'] = pi / 2
    bob['flatHeight'] = 0.04
    bob['delay'] = 0.05

    # ---- D. Hanging Small Rectangular Lantern / Pennant on Left Umbrella Rim (风吹轻晃枢轴) ----
    lan = Card()
    add_beam_3d(lan, (0.0, 0.0, 0.0), (0.0, -0.06, 0.0), 0.006, 0.006, wood_dark)
    add_box_3d(lan, 0.0, -0.21, 0.0, 0.075, 0.15, 0.048, wood_dark, cream, robe_cream)
    # Tiny dark ink script bars on lantern front/back
    for yy in (-0.11, -0.145, -0.18):
        add_box_3d(lan, 0.0, yy, 0.0, 0.042, 0.012, 0.054, ink, ink)
    add_box_3d(lan, 0.0, -0.225, 0.0, 0.082, 0.016, 0.054, red_accent, red_accent)
    lan_ob = lan.export('sw_tile_hall_lantern_pivot')
    lan_ob.parent = bob
    # Blender coords (x, -z_three, y_up): left rim of left umbrella (-0.58 - 0.42 = -1.00, y=0.84, z=u_z)
    lan_ob.location = (-1.00, -u_z, 0.84)

    # ---- E. Crisp Grey-Tile Gable Roof Pair meeting cleanly at ridge ----
    build_roof_pair(h, 'roof', w + 0.34, h2 + peak + 0.04, d * 0.62, peak + 0.16, style='tile', delay=0.25)

    return root


# =================================================================================================
# 4. sw_umbrella_booth — 03-05/03-06 桥脚草顶小茶棚与大圆伞摊档 (含桌凳与 3 位食客)
# =================================================================================================
def build_sw_umbrella_booth():
    root = group('sw_umbrella_booth')
    h = hinges(root, 'sw_umbrella_booth_')

    w, d, hh = 1.48, 0.88, 0.86
    c = Card()
    # Four corner timber posts of thatched tea shed
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, sx * (w * 0.44), sz * (d * 0.42), 0.0, hh, 0.026, wood)
    # Low rear bamboo lattice screen
    add_box_3d(c, 0.0, 0.08, -d * 0.42, w * 0.86, 0.42, 0.022, wood_dark, bamboo)
    # Table, benches & 3 seated guests inside the tea shed
    add_table_and_benches(c, 0.0, 0.04, tw=0.52, td=0.34, benches='lrf', dishes=True)
    add_mini_person(c, -0.38, 0.0, 0.04, yaw=0.0, coat=robe_blue, seated=True, scale=0.94)
    add_mini_person(c, 0.38, 0.0, 0.04, yaw=pi, coat=robe_ochre, seated=True, scale=0.94)
    add_mini_person(c, 0.02, 0.0, 0.34, yaw=-pi / 2, coat=robe_cream, seated=True, scale=0.92)

    # Adjacent large round umbrella stall on west (-X) side
    add_umbrella(c, -1.16, 0.12, pole_h=0.84, radius=0.44, dome_h=0.14, flat_top=False, segs=12)
    add_box_3d(c, -1.16, 0.24, -0.04, 0.44, 0.03, 0.24, wood_light, wood)
    for sx in (-0.16, 0.16):
        add_post(c, -1.16 + sx, -0.04, 0.0, 0.24, 0.014, wood_dark)
    add_mini_person(c, -1.16, 0.0, -0.26, yaw=pi / 2, coat=robe_brown, scale=0.92)

    bob = c.export('sw_umbrella_booth_body')
    bob.parent = root
    bob['hinge'] = True
    bob['foldAngle'] = pi / 2
    bob['flatHeight'] = 0.035
    bob['delay'] = 0.08

    # Thatched roof pair over the tea shed
    build_roof_pair(h, 'thatch', w + 0.28, hh + 0.34, d * 0.62, 0.42, style='straw', delay=0.22)
    return root


# =================================================================================================
# 5. sw_west_barge — 03-05 西南河岸泊舟
# =================================================================================================
def build_sw_west_barge():
    root = group('sw_west_barge')
    length, width = 3.05, 0.92
    hl, hw = length / 2, width / 2
    cx0, cx1 = -hl * 0.48, hl * 0.44

    c = Card()
    # Closed hull deck & raked bow/stern
    c.panel([(-hl + 0.26, 0.15, -hw), (hl - 0.28, 0.15, -hw), (hl - 0.28, 0.15, hw), (-hl + 0.26, 0.15, hw)], '7b5739')
    c.panel([(-hl, 0.34, -hw * 0.80), (-hl + 0.26, 0.15, -hw), (-hl + 0.26, 0.15, hw), (-hl, 0.34, hw * 0.80)], hull_light)
    c.panel([(hl - 0.28, 0.15, -hw), (hl, 0.38, -hw * 0.80), (hl, 0.38, hw * 0.80), (hl - 0.28, 0.15, hw)], hull_light)
    # Hull side planks (closing hull down to water y = 0.0)
    for s in (-1, 1):
        c.panel([(-hl + 0.20, 0.0, s * hw * 0.88), (hl - 0.20, 0.0, s * hw * 0.88),
                 (hl - 0.20, 0.36, s * hw), (-hl + 0.20, 0.36, s * hw)], hull_light)
        c.panel([(-hl + 0.20, 0.26, s * hw * 1.01), (hl - 0.20, 0.26, s * hw * 1.01),
                 (hl - 0.20, 0.32, s * hw * 1.01), (-hl + 0.20, 0.32, s * hw * 1.01)], hull_dark)
        # Bow & stern side cheeks
        c.panel([(-hl, 0.34, s * hw * 0.80), (-hl + 0.20, 0.36, s * hw),
                 (-hl + 0.20, 0.0, s * hw * 0.88), (-hl + 0.06, 0.08, s * hw * 0.72)], hull_dark)
        c.panel([(hl - 0.20, 0.36, s * hw), (hl, 0.38, s * hw * 0.80),
                 (hl - 0.06, 0.10, s * hw * 0.72), (hl - 0.20, 0.0, s * hw * 0.88)], hull_dark)

    # Arched woven canopy
    arch = [(-hw * 0.92, 0.36), (-hw * 0.72, 0.70), (-hw * 0.30, 0.86),
            (hw * 0.30, 0.86), (hw * 0.72, 0.70), (hw * 0.92, 0.36)]
    for i in range(len(arch) - 1):
        z0, y0 = arch[i]
        z1, y1 = arch[i + 1]
        c.panel([(cx0, y0, z0), (cx1, y0, z0), (cx1, y1, z1), (cx0, y1, z1)], canopy if i % 2 == 0 else canopy_dark)
    for k in range(5):
        rx = cx0 + 0.10 + k * (cx1 - cx0 - 0.20) / 4
        for i in range(len(arch) - 1):
            z0, y0 = arch[i]
            z1, y1 = arch[i + 1]
            c.panel([(rx - 0.018, y0 + 0.012, z0), (rx + 0.018, y0 + 0.012, z0),
                     (rx + 0.018, y1 + 0.012, z1), (rx - 0.018, y1 + 0.012, z1)], wood_dark)
    for cx in (cx0, cx1):
        c.panel([(cx, y, z) for z, y in arch], hull_dark)

    # Cargo sacks on foredeck & stern rudder
    add_box_3d(c, -hl * 0.68, 0.24, 0.0, 0.30, 0.16, 0.36, sack_col, sack_dark)
    c.profile([(hl - 0.04, 0.20), (hl + 0.28, 0.08), (hl + 0.24, 0.02), (hl - 0.04, 0.05)], hull_dark, 0.024)

    ob = c.export('sw_west_barge_body')
    ob.parent = root
    return root


# =================================================================================================
# 6. sb_open_tavern — 03-06 南岸临水敞开酒肆
#    (瓦顶木柱敞开大堂 + 4张方桌条凳 + 对坐食客含翘腿 + 端碗伙计 + 檐前大圆伞对坐2人与布袋扁担)
# =================================================================================================
def build_sb_open_tavern():
    root = group('sb_open_tavern')
    h = hinges(root, 'sb_open_tavern_')

    # Tall airy open-front hall so interior tables & diners are bright and never shadowed by eaves!
    w, d = 3.16, 1.36
    hh = 1.12   # generous eave height
    peak = 0.64  # ridge at 1.76

    c = Card()
    # Raised timber floor deck
    add_box_3d(c, 0.0, 0.0, 0.0, w + 0.06, 0.05, d + 0.06, 'd8c7a0', '9c8a69')

    # Completely open front (+Z) with 4 slender timber columns & header beam
    for i in range(4):
        px = -w * 0.47 + i * (w * 0.94 / 3)
        add_post(c, px, d * 0.46, 0.05, hh, 0.032, wood)
    add_box_3d(c, 0.0, hh - 0.04, d * 0.46, w + 0.08, 0.055, 0.070, wood_dark, wood)

    # Rear wall (-Z, facing river) with high transom windows & two side walls
    add_box_3d(c, 0.0, 0.05, -d * 0.47, w, hh - 0.05, 0.05, wall_warm, cream, wall_warm)
    for wx in (-0.95, 0.0, 0.95):
        add_box_3d(c, wx, 0.54, -d * 0.44, 0.44, 0.28, 0.03, wood_dark, ink)
    for sx in (-1, 1):
        gx = sx * (w * 0.48)
        c.panel([(gx, 0.05, -d * 0.47), (gx, 0.05, d * 0.47),
                 (gx, hh, d * 0.47), (gx, hh, -d * 0.47)], cream)
        c.panel([(gx, hh, -d * 0.47), (gx, hh, d * 0.47), (gx, hh + peak, 0.0)], wall_warm)
        # Exposed side beams
        ox = gx + sx * 0.02
        add_beam_3d(c, (ox, hh, -d * 0.48), (ox, hh, d * 0.48), 0.020, 0.026, wood)
        add_post(c, ox, 0.0, hh, hh + peak, 0.018, wood_dark)

    # ---- Interior: 4 Square Dining Tables & Benches (原画 03-06 左及中左开间 4 张方桌条凳) ----
    # Table 1 (far left back) with wine pot
    add_table_and_benches(c, -1.16, -0.14, tw=0.44, td=0.32, benches='lf', dishes=True)
    # Table 2 (far left front)
    add_table_and_benches(c, -1.16, 0.30, tw=0.44, td=0.28, benches='f', dishes=False)
    # Table 3 (center-left back): 2 opposite diners, RIGHT diner with CROSSED LEG! (翘腿闲坐食客!)
    add_table_and_benches(c, -0.26, -0.12, tw=0.48, td=0.34, benches='lr', dishes=True)
    add_mini_person(c, -0.62, 0.05, -0.12, yaw=0.0, coat=robe_cream, seated=True, scale=0.92)
    add_mini_person(c, 0.10, 0.05, -0.12, yaw=pi, coat=robe_blue, seated=True, crossed_leg=True, scale=0.92)
    # Table 4 (center-left front) + decorative wooden plaque leaning beside it + seated head
    add_table_and_benches(c, -0.22, 0.32, tw=0.44, td=0.28, benches='l', dishes=False)
    add_box_3d(c, 0.06, 0.05, 0.34, 0.14, 0.28, 0.025, wood_light, wood_dark)  # wooden sign/chair back
    add_mini_person(c, -0.52, 0.05, 0.32, yaw=0.1, coat=robe_ochre, seated=True, scale=0.88)

    # ---- Right Eave Front (+X, +Z): Large Round Umbrella Trade Table + 2 Seated Figures + Sack Pole ----
    ux, uz = 1.02, 0.72
    add_umbrella(c, ux, uz - 0.02, pole_h=0.86, radius=0.46, dome_h=0.13, flat_top=False, segs=14)
    add_table_and_benches(c, ux, uz + 0.04, tw=0.46, td=0.32, benches='lr', dishes=True)
    # Left dark-robed guest & right cap-wearing guest reaching hand across table
    add_mini_person(c, ux - 0.36, 0.05, uz + 0.04, yaw=0.0, coat=robe_dark, seated=True, arms='trade', scale=0.94)
    add_mini_person(c, ux + 0.36, 0.05, uz + 0.04, yaw=pi, coat=robe_ochre, seated=True, arms='trade', scale=0.94)
    # Interior shelf behind the umbrella table
    add_box_3d(c, 0.96, 0.05, -0.28, 0.86, 0.44, 0.22, wood_light, wood, wood_dark)

    # Standing carrying-pole with twin plump cloth sacks at far right (原画最右立挑两只大布袋的扁担)
    px_s, pz_s = 1.62, 0.78
    add_beam_3d(c, (px_s - 0.18, 0.46, pz_s), (px_s + 0.18, 0.46, pz_s), 0.015, 0.015, bamboo, wood)
    for sx in (-0.12, 0.12):
        add_beam_3d(c, (px_s + sx, 0.46, pz_s), (px_s + sx, 0.28, pz_s), 0.008, 0.008, wood_dark)
        add_box_3d(c, px_s + sx, 0.02, pz_s, 0.14, 0.26, 0.14, sack_col, sack_col, sack_dark)

    bob = c.export('sb_open_tavern_body')
    bob.parent = root
    bob['hinge'] = True
    bob['foldAngle'] = pi / 2
    bob['flatHeight'] = 0.04
    bob['delay'] = 0.06

    # Separate waiter serving tea bowl beside Table 3 (for gentle serving sway)
    wt = Card()
    add_mini_person(wt, 0.0, 0.0, 0.0, yaw=pi, coat=robe_cream, lean_fwd=0.06, arms='serve', scale=0.94)
    wt_ob = wt.export('sb_open_tavern_waiter')
    wt_ob.parent = bob
    wt_ob.location = (0.34, -0.02, 0.05)

    # Grey-tile roof pair meeting cleanly at ridge
    build_roof_pair(h, 'roof', w + 0.36, hh + peak + 0.03, d * 0.62, peak + 0.14, style='tile', delay=0.26)
    return root


# =================================================================================================
# 7. sb_shouter_boat — 03-06 南岸泊舟与船顶呼喊船工
#    (拱形竹篷泊舟 + 篷顶最高处清晰直立、双手拢口朝西北大漕船高喊的船工 + 旁侧单臂挥手船工)
# =================================================================================================
def build_sb_shouter_boat():
    root = group('sb_shouter_boat')
    length, width = 3.55, 1.02
    hl, hw = length / 2, width / 2
    cx0, cx1 = -hl * 0.56, hl * 0.52

    c = Card()
    # Closed hull deck, bow & stern
    c.panel([(-hl + 0.28, 0.16, -hw), (hl - 0.30, 0.16, -hw), (hl - 0.30, 0.16, hw), (-hl + 0.28, 0.16, hw)], '7b5739')
    c.panel([(-hl, 0.36, -hw * 0.80), (-hl + 0.28, 0.16, -hw), (-hl + 0.28, 0.16, hw), (-hl, 0.36, hw * 0.80)], hull_light)
    c.panel([(hl - 0.30, 0.16, -hw), (hl, 0.40, -hw * 0.80), (hl, 0.40, hw * 0.80), (hl - 0.30, 0.16, hw)], hull_light)
    # Hull sides closing cleanly to water y = 0.0
    for s in (-1, 1):
        c.panel([(-hl + 0.22, 0.0, s * hw * 0.88), (hl - 0.22, 0.0, s * hw * 0.88),
                 (hl - 0.22, 0.38, s * hw), (-hl + 0.22, 0.38, s * hw)], hull_light)
        c.panel([(-hl + 0.22, 0.26, s * hw * 1.01), (hl - 0.22, 0.26, s * hw * 1.01),
                 (hl - 0.22, 0.33, s * hw * 1.01), (-hl + 0.22, 0.33, s * hw * 1.01)], hull_dark)
        c.panel([(-hl, 0.36, s * hw * 0.80), (-hl + 0.22, 0.38, s * hw),
                 (-hl + 0.22, 0.0, s * hw * 0.88), (-hl + 0.06, 0.08, s * hw * 0.72)], hull_dark)
        c.panel([(hl - 0.22, 0.38, s * hw), (hl, 0.40, s * hw * 0.80),
                 (hl - 0.06, 0.10, s * hw * 0.72), (hl - 0.22, 0.0, s * hw * 0.88)], hull_dark)

    # Arched woven bamboo canopy (top flat crest at y = 0.96 so rooftop shouter stands solidly!)
    canopy_top_y = 0.96
    arch = [(-hw * 0.94, 0.38), (-hw * 0.76, 0.76), (-hw * 0.30, canopy_top_y),
            (hw * 0.30, canopy_top_y), (hw * 0.76, 0.76), (hw * 0.94, 0.38)]
    for i in range(len(arch) - 1):
        z0, y0 = arch[i]
        z1, y1 = arch[i + 1]
        c.panel([(cx0, y0, z0), (cx1, y0, z0), (cx1, y1, z1), (cx0, y1, z1)], canopy if i % 2 == 0 else canopy_dark)
    # Dark bamboo ribs
    for k in range(6):
        rx = cx0 + 0.12 + k * (cx1 - cx0 - 0.24) / 5
        for i in range(len(arch) - 1):
            z0, y0 = arch[i]
            z1, y1 = arch[i + 1]
            c.panel([(rx - 0.020, y0 + 0.012, z0), (rx + 0.020, y0 + 0.012, z0),
                     (rx + 0.020, y1 + 0.012, z1), (rx - 0.020, y1 + 0.012, z1)], wood_dark)
    for cx in (cx0, cx1):
        c.panel([(cx, y, z) for z, y in arch], hull_dark)

    # Rooftop coiled hawser ropes & round basket on left (-X) side of canopy (原画 03-06 篷顶盘绳与圆筐)
    for rcx, rcz, rrad in ((-0.62, -0.06, 0.14), (-0.42, 0.08, 0.11)):
        segs = 8
        for si in range(segs):
            a0, a1 = si * 2 * pi / segs, (si + 1) * 2 * pi / segs
            p00 = (rcx + rrad * cos(a0), canopy_top_y, rcz + rrad * sin(a0))
            p01 = (rcx + rrad * cos(a1), canopy_top_y, rcz + rrad * sin(a1))
            p10 = (rcx + rrad * cos(a0), canopy_top_y + 0.055, rcz + rrad * sin(a0))
            p11 = (rcx + rrad * cos(a1), canopy_top_y + 0.055, rcz + rrad * sin(a1))
            c.panel([p00, p01, p11, p10], sack_dark if si % 2 else sack_col)
        c.panel([(rcx + rrad * cos(si * 2 * pi / segs), canopy_top_y + 0.055, rcz + rrad * sin(si * 2 * pi / segs))
                 for si in range(segs)], mat_col)

    # Spare long mast / bamboo punting poles laid flat along right (+X) canopy deck
    add_beam_3d(c, (0.12, canopy_top_y + 0.04, 0.18), (hl * 0.82, canopy_top_y - 0.02, 0.12), 0.024, 0.024, bamboo, wood_light)
    add_beam_3d(c, (0.20, canopy_top_y + 0.04, 0.05), (hl * 0.78, canopy_top_y - 0.02, 0.02), 0.018, 0.018, wood_light, wood)

    # Stern rudder
    c.profile([(hl - 0.04, 0.22), (hl + 0.30, 0.08), (hl + 0.26, 0.02), (hl - 0.04, 0.05)], hull_dark, 0.024)

    # Third boatman head & shoulders peeking near right canopy rear edge staring NW
    add_mini_person(c, 0.76, canopy_top_y - 0.34, -0.10, yaw=-2.25, coat=robe_brown, arms='down', scale=0.90)

    hull_ob = c.export('sb_shouter_boat_hull')
    hull_ob.parent = root

    # ---- HERO: Standing Rooftop Shouter cleanly planted on canopy_top_y = 0.96 ----
    # High-contrast light slate-blue belted tunic + dark trousers so he NEVER blends into the brown canopy!
    # Local yaw = -2.28 rad -> faces (-0.65, -0.76) in local XZ = Northwest toward 03-02 crisis barge!
    sh = Card()
    add_mini_person(sh, 0.0, 0.0, 0.0, yaw=-2.28, coat=robe_blue, trousers='38302c',
                    lean_fwd=0.05, arms='shout_cup', scale=1.14)
    sh_ob = sh.export('sb_shouter_boat_shouter')
    sh_ob.parent = hull_ob
    sh_ob.location = (-0.10, 0.0, canopy_top_y)

    # ---- Secondary Waving Boatman beside canopy raising one arm high ----
    wv = Card()
    add_mini_person(wv, 0.0, 0.0, 0.0, yaw=-2.20, coat=robe_cream, trousers='463d38',
                    lean_fwd=0.03, arms='wave_one', scale=1.02)
    wv_ob = wv.export('sb_shouter_boat_waver')
    wv_ob.parent = hull_ob
    wv_ob.location = (0.34, 0.14, canopy_top_y - 0.12)

    return root


# =================================================================================================
# 8. sw_porter — 西南街市挑担脚夫纸偶 (带铰接双腿与双臂，适配行走动画)
# =================================================================================================
def build_sw_porter():
    root = group('sw_porter')

    # Torso, head & bamboo carrying pole with twin full produce baskets
    body = Card()
    body.profile([(-.070, .22), (.070, .22), (.062, .46), (-.062, .46)], skin_tan, .018)
    for s in (-1, 1):
        print_line(body, (-.066, .26), (.066, .26), .030, robe_cream, .013 * s)
    # Crosswise torso panel
    add_box_3d(body, 0.0, 0.22, 0.0, 0.11, 0.24, 0.14, skin_tan, skin_tan, robe_cream)
    # Head + dark hair bun
    body.profile(oval(0.0, .535, .052, .060), skin, .018)
    body.profile([(-.052, .548), (.052, .548), (.054, .600), (-.048, .600)], hair, .022, edge_color=hair_edge)
    # Long bamboo carrying pole & twin hanging round baskets
    add_beam_3d(body, (-0.48, 0.45, 0.0), (0.0, 0.49, 0.0), 0.015, 0.015, bamboo, wood_light)
    add_beam_3d(body, (0.0, 0.49, 0.0), (0.48, 0.45, 0.0), 0.015, 0.015, bamboo, wood_light)
    for bx in (-0.42, 0.42):
        add_beam_3d(body, (bx, 0.45, 0.0), (bx, 0.29, 0.0), 0.008, 0.008, wood_dark)
        add_box_3d(body, bx, 0.14, 0.0, 0.18, 0.15, 0.18, mat_col, sack_col, mat_dark)
        # Produce mound peeking out of basket
        add_box_3d(body, bx, 0.29, 0.0, 0.14, 0.045, 0.14, '8a9a62', '768752')

    bob = body.export('sw_porter_body')
    bob.parent = root

    # Two separate arms steadying the carrying pole
    for side, sy in (('l', 0.082), ('r', -0.082)):
        arm = Card()
        arm.profile([(-.026, .015), (.026, .015), (-.065, .085), (-.105, .055)], skin_tan, .016)
        arm.profile(oval(-.085, .072, .022, .022), skin, .016)
        aob = arm.export(f'sw_porter_arm_{side}')
        aob.parent = root
        aob.location = (0.0, sy, 0.42)

    # Two hinged legs & cloth shoes
    for side, sy in (('l', 0.036), ('r', -0.036)):
        leg = Card()
        leg.profile([(-.032, -.22), (.032, -.22), (.036, 0), (-.036, 0)], '4a3e38', .016)
        leg.profile([(-.056, -.235), (.034, -.235), (.034, -.19), (-.048, -.19)], ink, .018)
        lob = leg.export(f'sw_porter_leg_{side}')
        lob.parent = root
        lob.location = (0.0, sy, 0.23)

    return root


# =================================================================================================
# Cycles CPU Closeup Renderer for Visual Self-Inspection
# =================================================================================================
def setup_paper_preview_material():
    mat = bpy.data.materials.get('paper')
    if mat is None:
        return
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.85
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
    scene.cycles.samples = 24
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.image_settings.file_format = 'PNG'

    # Warm parchment world background
    world = bpy.data.worlds.new('preview_world')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.86, 0.79, 0.65, 1.0)
        bg.inputs['Strength'].default_value = 0.85

    # Soft studio sun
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

    # Ground plane
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.002))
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

    views = [
        ('sw_ox_cart', (-2.4, -3.2, 1.85), (0.05, 0.0, 0.42)),
        ('sw_cutlery_stall', (-1.5, -2.4, 1.65), (0.0, -0.15, 0.42)),
        ('sw_tile_hall', (-2.6, 3.6, 2.35), (0.0, 0.35, 0.95)),
        ('sb_open_tavern', (1.2, -4.1, 1.90), (0.12, -0.18, 0.65)),
        ('sb_shouter_boat', (-2.6, 2.9, 2.05), (0.0, 0.0, 0.85)),
    ]

    for name, cam_pos, target_pt in views:
        set_visibility(name)
        cam_ob.location = cam_pos
        direction = Vector(target_pt) - Vector(cam_pos)
        cam_ob.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / f'{name}.png')
        bpy.ops.render.render(write_still=True)
        print(f'Rendered closeup: {render_dir / (name + ".png")}')


def build_sw_townsfolk():
    """Ordinary southwest market pedestrians: bearded elder with cane, small child, and strolling townsfolk."""
    # 1. Bearded elder with wooden walking stick (手杖老人)
    e_root = group('sw_elder')
    ec = Card()
    add_mini_person(ec, 0.0, 0.0, 0.0, yaw=0.0, coat=robe_dark, lean_fwd=0.08, scale=0.92)
    # White beard under chin & wooden walking staff in front hand
    add_box_3d(ec, 0.04, 0.43, 0.0, 0.03, 0.07, 0.04, 'e8e2d4', 'c8c0b0')
    add_beam_3d(ec, (0.09, 0.0, 0.08), (0.08, 0.44, 0.08), 0.011, 0.011, wood, wood_dark)
    eob = ec.export('sw_elder_body')
    eob.parent = e_root

    # 2. Small Song child (小孩, ~0.62 scale, warm terracotta/cream tunic)
    c_root = group('sw_child')
    cc = Card()
    add_mini_person(cc, 0.0, 0.0, 0.0, yaw=0.0, coat=robe_ochre, scale=0.62)
    cob = cc.export('sw_child_body')
    cob.parent = c_root

    # 3. Ordinary strolling Song townsfolk (普通行人，无扁担)
    s_root = group('sw_stroller')
    sc = Card()
    add_mini_person(sc, 0.0, 0.0, 0.0, yaw=0.0, coat=robe_blue, scale=0.94)
    sob = sc.export('sw_stroller_body')
    sob.parent = s_root


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_sw_ox_cart()
    build_sw_cutlery_stall()
    build_sw_tile_hall()
    build_sw_umbrella_booth()
    build_sw_west_barge()
    build_sb_open_tavern()
    build_sb_shouter_boat()
    build_sw_porter()
    build_sw_townsfolk()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        render_dir = sys.argv[idx + 1]
        render_closeups(render_dir)

    if '--check' in sys.argv:
        verify_glb(OUT, [
            'sw_ox_cart', 'sw_ox_cart_body', 'sw_ox_cart_ox_head', 'sw_ox_cart_ox_tail',
            'sw_cutlery_stall', 'sw_cutlery_stall_body',
            'sw_tile_hall', 'sw_tile_hall_body', 'sw_tile_hall_lantern_pivot',
            'sw_umbrella_booth', 'sw_umbrella_booth_body',
            'sw_west_barge', 'sw_west_barge_body',
            'sb_open_tavern', 'sb_open_tavern_body', 'sb_open_tavern_waiter',
            'sb_shouter_boat', 'sb_shouter_boat_hull', 'sb_shouter_boat_shouter', 'sb_shouter_boat_waver',
            'sw_porter', 'sw_porter_body', 'sw_porter_leg_l', 'sw_porter_leg_r',
            'sw_elder', 'sw_elder_body', 'sw_child', 'sw_child_body', 'sw_stroller', 'sw_stroller_body',
        ])


if __name__ == '__main__':
    main()
