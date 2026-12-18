"""Build Chapter 04 Track A (04-01 十千脚店彩楼与街角摊群 & 04-02 二层酒楼雅座与合院瓦顶)
cut-paper assets with Blender in background mode.

Assets exported to public/scenes/04-riverside-market/east_cailou.glb:
  - shiqian_cailou     : 04-01 A-grade 十千脚店彩楼欢门 (5 tall bamboo poles, 3 tiered openwork pagoda spires,
                         side diagonal braces, 2-tier lattice platform, upturned curved canopy with red-brown trim
                         & notched tassel fringe, open timber porch, wooden picket fence, square lantern sign box,
                         vertical plaques, gathered striped door curtain, dark interior doorway) + separate `wine_banner`
  - chicken_pole       : Tall slender wooden cross-pole with sculpted chicken/bird finial
  - thatch_stall       : East corner thatch-roof booth with jars/bowls & leaning vendor
  - umbrella_stall     : Tilted big dark umbrella over bowl-laden table + vendor + briskly walking fan_walker
  - loaded_cart        : High-spoked-wheel arched cargo cart piled with baskets/bundles + 2 bending loaders
  - tethered_horse     : Saddled horse/mule resting head-down outside wooden hitching fence + tail pivot
  - street_waiter      : Foreground waiter briskly carrying two ceramic bowls toward cailou
  - adult_child        : Foreground robed adult gesturing alongside small child
  - straw_hat_peddler  : Foreground wide-straw-hat peddler holding pole hung with long wares + basket
  - wine_pavilion      : 04-02 A-grade 二层五开间酒楼 (steep grey-tile roof with ridge beasts, exposed triangular
                         gable timber truss, front & east lower eaves, 5-bay true-openwork lattice doors & wrap-around
                         veranda railing, warm cream interior wall, 2nd-floor wine server, main banquet table with
                         3-4 diners, east gable veranda guest leaning with cup)
  - courtyard_east     : Flanking low grey-tile courtyard wing connecting 04-01 cailou & 04-02 pavilion
  - courtyard_west     : Flanking low grey-tile courtyard wing connecting 04-02 pavilion toward 04-04
  - gnarled_tree       : Ancient twisted leafless early-spring tree with dense fine twigs & ink buds
  - foreground_shrub   : Low airy leafless twig shrub framing pavilion base without blocking 2nd floor

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_east_cailou.py
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_east_cailou.py -- --render /path/to/scratch
"""
import sys
from math import cos, hypot, pi, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, export_glb, group, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/04-riverside-market/east_cailou.glb'

# ---- Song-scroll cut-paper color palette ---------------------------------------------------------
rim = 'efdbaf'
ink = '3b2e26'
ink_deep = '261e1a'
wood = '6d4a34'
wood_dark = '4b3529'
wood_light = '9f7a54'
bamboo = 'c79f61'
bamboo_dark = '8c6a3d'
bamboo_light = 'dec089'
cream = 'ede3c4'
wall_warm = 'e6d7b2'
plaster = 'dfd1ae'
tile = '526064'
tile_dark = '394448'
tile_mid = '6c7b7e'
thatch = 'b59865'
thatch_dark = '896e43'
thatch_light = 'd2b782'
red_trim = '964533'
red_dark = '6e3124'
blue_banner = '344759'
blue_curtain = '3d5263'
umbrella_dark = '6c553b'
umbrella_mid = '8c704e'
basket_col = 'c6a874'
basket_dark = '94784a'
sack_col = 'cbb488'
sack_dark = '9c8359'
skin = 'e2b285'
skin_tan = 'cf9a6c'
hair = '352d2f'
robe_dark = '3f4a52'
robe_blue = '5d757d'
robe_ochre = 'b88e5a'
robe_cream = 'dfd3b4'
robe_brown = '7a5842'
robe_sage = '6f7b65'
horse_coat = '9a7b58'
horse_dark = '6a5036'
horse_mane = '3d2e24'
twig_col = '534132'
twig_dark = '3a2d22'
bark_col = '6b543e'
bark_dark = '493828'


# ---- Shared 3D Cut-Paper Primitives (Three.js coords: x, y_up, z_depth; NO duplicate coplanar faces)
def add_box_3d(c, cx, y0, cz, sx, sy, sz, col_top, col_side, col_end=None, bottom=True):
    if col_end is None:
        col_end = col_side
    hx, hz = sx * 0.5, sz * 0.5
    y1 = y0 + sy
    c.panel([(cx - hx, y1, cz - hz), (cx + hx, y1, cz - hz), (cx + hx, y1, cz + hz), (cx - hx, y1, cz + hz)], col_top)
    if bottom:
        c.panel([(cx - hx, y0, cz + hz), (cx + hx, y0, cz + hz), (cx + hx, y0, cz - hz), (cx - hx, y0, cz - hz)], col_end)
    c.panel([(cx - hx, y0, cz + hz), (cx + hx, y0, cz + hz), (cx + hx, y1, cz + hz), (cx - hx, y1, cz + hz)], col_side)
    c.panel([(cx + hx, y0, cz - hz), (cx - hx, y0, cz - hz), (cx - hx, y1, cz - hz), (cx + hx, y1, cz - hz)], col_side)
    c.panel([(cx - hx, y0, cz - hz), (cx - hx, y0, cz + hz), (cx - hx, y1, cz + hz), (cx - hx, y1, cz - hz)], col_end)
    c.panel([(cx + hx, y0, cz + hz), (cx + hx, y0, cz - hz), (cx + hx, y1, cz - hz), (cx + hx, y1, cz + hz)], col_end)


def add_post(c, x, z, y0, y1, r=0.024, col=wood, col_side=None):
    if col_side is None:
        col_side = wood_dark
    add_box_3d(c, x, y0, z, r * 2, y1 - y0, r * 2, col_side, col, col_side, bottom=False)


def add_beam_3d(c, p0, p1, half_w, half_h, col_top, col_side=None):
    if col_side is None:
        col_side = col_top
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    hl = hypot(dx, dz)
    if hl < 1e-5:
        nx, nz = 1.0, 0.0
    else:
        nx, nz = -dz / hl, dx / hl
    wx, wz = nx * half_w, nz * half_w
    c.panel([(p0[0] - wx, p0[1] + half_h, p0[2] - wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] - wz)], col_top)
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz)], col_side)
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz)], col_side)
    c.panel([(p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p0[0] - wx, p0[1] + half_h, p0[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] - wz)], col_side)


def add_pole_3d(c, p0, p1, r=0.016, col=bamboo, col_side=bamboo_dark):
    """Slender 4-sided pole between arbitrary 3D endpoints (handles vertical & angled struts cleanly)."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = max(1e-5, (dx * dx + dy * dy + dz * dz) ** 0.5)
    ux, uy, uz = dx / L, dy / L, dz / L
    # Pick a reference vector not parallel to u
    if abs(uy) < 0.9:
        rx, ry, rz = 0.0, 1.0, 0.0
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
    # v1 = normalize(u x ref)
    v1x, v1y, v1z = uy * rz - uz * ry, uz * rx - ux * rz, ux * ry - uy * rx
    v1l = max(1e-5, (v1x * v1x + v1y * v1y + v1z * v1z) ** 0.5)
    v1x, v1y, v1z = v1x / v1l * r, v1y / v1l * r, v1z / v1l * r
    # v2 = normalize(u x v1)
    v2x, v2y, v2z = uy * v1z - uz * v1y, uz * v1x - ux * v1z, ux * v1y - uy * v1x
    v2l = max(1e-5, (v2x * v2x + v2y * v2y + v2z * v2z) ** 0.5)
    v2x, v2y, v2z = v2x / v2l * r, v2y / v2l * r, v2z / v2l * r

    def pt(base, s1, s2):
        return (base[0] + s1 * v1x + s2 * v2x,
                base[1] + s1 * v1y + s2 * v2y,
                base[2] + s1 * v1z + s2 * v2z)

    ring0 = [pt(p0, 1, 1), pt(p0, -1, 1), pt(p0, -1, -1), pt(p0, 1, -1)]
    ring1 = [pt(p1, 1, 1), pt(p1, -1, 1), pt(p1, -1, -1), pt(p1, 1, -1)]
    for i in range(4):
        j = (i + 1) % 4
        c.panel([ring0[i], ring0[j], ring1[j], ring1[i]], col if i % 2 == 0 else col_side)


def add_tiled_slope(c, x0, x1, y_eave, z_eave, y_ridge, z_ridge, rib_count=18):
    """Add a pitched Song grey-tile roof slope with alternating cylindrical tile ribs (single-sided panels)."""
    dx = (x1 - x0) / rib_count
    # Subtle dark underlay strip just along eave edge
    for i in range(rib_count):
        xa = x0 + i * dx
        xb = xa + dx
        col = tile if i % 3 == 0 else (tile_dark if i % 3 == 1 else tile_mid)
        c.panel([(xa, y_eave, z_eave), (xb, y_eave, z_eave),
                 (xb, y_ridge, z_ridge), (xa, y_ridge, z_ridge)], col)
        # Raised tile ridge strip every 2 ribs for crisp cut-paper relief
        if i % 2 == 0:
            xm = xa + dx * 0.5
            rw = dx * 0.16
            c.panel([(xm - rw, y_eave + 0.014, z_eave), (xm + rw, y_eave + 0.014, z_eave),
                     (xm + rw, y_ridge + 0.014, z_ridge), (xm - rw, y_ridge + 0.014, z_ridge)], tile_dark)


def add_ridge_beast(c, x, y, z, side=1):
    """Sculpted cut-paper Song roof-end ridge beast (脊兽 / 鸱吻) facing outward by side (+1 or -1)."""
    add_box_3d(c, x, y, z, 0.075, 0.085, 0.055, tile_dark, tile_dark, tile)
    add_box_3d(c, x + side * 0.02, y + 0.08, z, 0.055, 0.075, 0.045, tile_mid, tile_dark)
    add_box_3d(c, x - side * 0.015, y + 0.14, z, 0.045, 0.045, 0.038, tile_dark, tile)


def add_mini_person(c, cx, y0, cz, yaw=0.0, coat=robe_blue, trousers='463d38',
                    seated=False, lean_fwd=0.0, arms='down', hat=None, scale=1.0):
    """Faceted 3D cut-paper Song figure at (cx, y0, cz) facing +X rotated by yaw."""
    ca, sa = cos(yaw), sin(yaw)

    def xform(lx, ly, lz):
        rx = lx * ca - lz * sa
        rz = lx * sa + lz * ca
        return (cx + rx * scale, y0 + ly * scale, cz + rz * scale)

    def box(lx, ly0, lz, sx, sy, sz, ct, cs, ce=None):
        if ce is None:
            ce = cs
        hx, hz = sx * 0.5, sz * 0.5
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
        add_pole_3d(c, xform(*p0), xform(*p1), r * scale, col, col)

    if seated:
        hip_y = 0.18
        box(0.0, hip_y - 0.02, 0.0, 0.11, 0.06, 0.13, coat, coat)
        for sz in (-0.042, 0.042):
            limb((0.02, hip_y, sz), (0.11, hip_y - 0.01, sz), 0.024, trousers)
            limb((0.11, hip_y - 0.01, sz), (0.11, 0.01, sz), 0.021, trousers)
        torso_y0 = hip_y + 0.02
        torso_h = 0.24
    else:
        stride = 0.065 if arms in ('stride_bowls', 'stride_fan') else (0.04 if lean_fwd > 0.04 else 0.018)
        limb((-stride, 0.01, -0.042), (0.0, 0.23, -0.042), 0.025, trousers)
        limb((stride, 0.01, 0.042), (0.0, 0.23, 0.042), 0.025, trousers)
        box(-stride + 0.015, 0.0, -0.042, 0.072, 0.026, 0.042, ink, ink)
        box(stride + 0.015, 0.0, 0.042, 0.072, 0.026, 0.042, ink, ink)
        torso_y0 = 0.22
        torso_h = 0.25

    sh_x = lean_fwd
    sh_y = torso_y0 + torso_h
    # Lower robe / tunic
    box(lean_fwd * 0.25, torso_y0, 0.0, 0.11, torso_h * 0.46, 0.145, coat, coat, wood_dark)
    # Upper chest
    box(lean_fwd * 0.75, torso_y0 + torso_h * 0.42, 0.0, 0.105, torso_h * 0.60, 0.155, coat, coat, coat)
    # Head
    hx = sh_x + 0.022 + lean_fwd * 0.14
    hy = sh_y + 0.055
    box(hx, hy - 0.045, 0.0, 0.086, 0.092, 0.086, skin, skin, skin)
    if hat == 'straw':
        # Wide bamboo straw hat (宽檐斗笠)
        top_p = xform(hx, hy + 0.12, 0.0)
        segs = 10
        r_hat = 0.185
        for i in range(segs):
            a0 = 2 * pi * i / segs
            a1 = 2 * pi * (i + 1) / segs
            p0 = xform(hx + r_hat * cos(a0), hy + 0.025, r_hat * sin(a0))
            p1 = xform(hx + r_hat * cos(a1), hy + 0.025, r_hat * sin(a1))
            c.panel([p0, p1, top_p], thatch_light if i % 2 == 0 else thatch)
    elif hat == 'cap':
        box(hx - 0.006, hy + 0.032, 0.0, 0.102, 0.068, 0.098, ink, ink)
    else:
        # Song topknot / scarf cap
        box(hx - 0.008, hy + 0.032, 0.0, 0.094, 0.044, 0.092, hair, hair)
        box(hx - 0.024, hy + 0.066, 0.0, 0.044, 0.038, 0.044, hair, hair)

    # Arms
    if arms == 'stride_bowls':
        # Both arms forward holding two ceramic bowls
        limb((sh_x, sh_y - 0.04, -0.075), (sh_x + 0.15, sh_y - 0.09, -0.062), 0.021, coat)
        limb((sh_x, sh_y - 0.04, 0.075), (sh_x + 0.15, sh_y - 0.09, 0.062), 0.021, coat)
        # Two ceramic bowls in hands
        box(sh_x + 0.18, sh_y - 0.10, -0.062, 0.065, 0.036, 0.065, cream, 'd5ccb2', 'b5aa8e')
        box(sh_x + 0.18, sh_y - 0.10, 0.062, 0.065, 0.036, 0.065, cream, 'd5ccb2', 'b5aa8e')
    elif arms == 'stride_fan':
        # Right arm swinging with round fan, left arm swinging back
        limb((sh_x, sh_y - 0.04, 0.078), (sh_x + 0.13, sh_y - 0.10, 0.095), 0.021, coat)
        limb((sh_x, sh_y - 0.04, -0.078), (sh_x - 0.09, sh_y - 0.14, -0.082), 0.021, coat)
        # Round fan (团扇)
        fan_c = xform(sh_x + 0.18, sh_y - 0.05, 0.11)
        fsegs = 8
        for i in range(fsegs):
            a0 = 2 * pi * i / fsegs
            a1 = 2 * pi * (i + 1) / fsegs
            p0 = xform(sh_x + 0.18 + 0.065 * cos(a0), sh_y - 0.05 + 0.065 * sin(a0), 0.11)
            p1 = xform(sh_x + 0.18 + 0.065 * cos(a1), sh_y - 0.05 + 0.065 * sin(a1), 0.11)
            c.panel([fan_c, p0, p1], cream if i % 2 == 0 else plaster)
    elif arms == 'gesture':
        # One arm raised gesturing forward-right, other relaxed
        limb((sh_x, sh_y - 0.04, 0.078), (sh_x + 0.14, sh_y - 0.01, 0.095), 0.022, coat)
        limb((sh_x, sh_y - 0.04, -0.078), (sh_x + 0.02, sh_y - 0.18, -0.082), 0.022, coat)
    elif arms == 'load':
        # Both arms reaching down-forward to tie/lift cargo bundle
        limb((sh_x, sh_y - 0.04, -0.075), (sh_x + 0.15, sh_y - 0.17, -0.045), 0.022, coat)
        limb((sh_x, sh_y - 0.04, 0.075), (sh_x + 0.15, sh_y - 0.17, 0.045), 0.022, coat)
    elif arms == 'cup':
        # Holding wine cup / flagon up in front
        limb((sh_x, sh_y - 0.04, 0.072), (sh_x + 0.12, sh_y - 0.05, 0.045), 0.021, coat)
        limb((sh_x, sh_y - 0.04, -0.072), (sh_x + 0.09, sh_y - 0.10, -0.045), 0.021, coat)
        box(sh_x + 0.14, sh_y - 0.06, 0.045, 0.038, 0.048, 0.038, cream, 'c7bda3')
    elif arms == 'peddler':
        # Left arm raised holding ware-rack pole, right arm down holding basket
        limb((sh_x, sh_y - 0.04, -0.078), (sh_x + 0.14, sh_y + 0.03, -0.085), 0.022, coat)
        limb((sh_x, sh_y - 0.04, 0.078), (sh_x + 0.04, sh_y - 0.18, 0.095), 0.022, coat)
    else:
        for sz in (-0.078, 0.078):
            limb((sh_x, sh_y - 0.04, sz), (sh_x + 0.04, sh_y - 0.18, sz), 0.021, coat)


def make_foldable(ob, parent, delay=0.12, flat_height=0.04):
    ob.parent = parent
    ob['hinge'] = True
    ob['foldAngle'] = pi / 2
    ob['flatHeight'] = flat_height
    ob['delay'] = delay


# =================================================================================================
# 1. shiqian_cailou — 04-01 A级核心地标：十千脚店彩楼欢门 + 独立酒帘 wine_banner
# =================================================================================================
def build_shiqian_cailou():
    root = group('shiqian_cailou')
    c = Card()

    # ---- A. Raised Plinth & Open Timber Porch (y = 0.0 .. 1.38) ----
    # Ground plinth & interior floor
    add_box_3d(c, 0.0, 0.0, 0.0, 2.30, 0.06, 1.15, plaster, wood_dark, wood_dark)

    # Dark recessed interior doorway backing (z = -0.32, warm shadow depth)
    add_box_3d(c, 0.05, 0.06, -0.34, 1.95, 1.30, 0.10, wood_dark, ink_deep, wood_dark)
    # Interior side walls (left & right recessed returns)
    add_box_3d(c, -0.96, 0.06, -0.05, 0.08, 1.30, 0.64, wood_dark, wood, wood_dark)
    add_box_3d(c, 1.02, 0.06, -0.05, 0.08, 1.30, 0.64, wood_dark, wood, wood_dark)

    # 4 front porch timber columns + rear posts + lintel beams
    front_z = 0.48
    for px in (-1.02, -0.34, 0.34, 1.02):
        add_post(c, px, front_z, 0.06, 1.36, 0.042, wood, wood_dark)
        add_box_3d(c, px, 0.04, front_z, 0.12, 0.06, 0.12, plaster, tile_mid)  # stone column base
    # Front lintel & side tie beams
    add_box_3d(c, 0.0, 1.28, front_z, 2.20, 0.08, 0.09, wood_dark, wood, wood_dark)
    add_box_3d(c, -1.02, 1.28, 0.08, 0.09, 0.08, 0.88, wood_dark, wood, wood_dark)
    add_box_3d(c, 1.02, 1.28, 0.08, 0.09, 0.08, 0.88, wood_dark, wood, wood_dark)

    # Gathered vertical-striped door curtain (束起竖条纹布门帘) on right half of doorway
    # 5 pleated vertical strips gathered slightly toward the right column (x = 0.34..0.88)
    curt_cols = [blue_curtain, cream, blue_curtain, cream, blue_curtain]
    for i, col in enumerate(curt_cols):
        t0 = i / 5.0
        t1 = (i + 1) / 5.0
        x_top0 = 0.18 + t0 * 0.72
        x_top1 = 0.18 + t1 * 0.72
        # Gathered toward right at mid-height (y = 0.56), flaring slightly below
        x_mid0 = 0.42 + t0 * 0.48
        x_mid1 = 0.42 + t1 * 0.48
        x_bot0 = 0.36 + t0 * 0.54
        x_bot1 = 0.36 + t1 * 0.54
        z_pleat0 = front_z - 0.04 + (0.03 if i % 2 == 0 else -0.02)
        z_pleat1 = front_z - 0.04 + (0.03 if (i + 1) % 2 == 0 else -0.02)
        c.panel([(x_top0, 1.26, z_pleat0), (x_top1, 1.26, z_pleat1),
                 (x_mid1, 0.58, z_pleat1 + 0.02), (x_mid0, 0.58, z_pleat0 + 0.02)], col)
        c.panel([(x_mid0, 0.58, z_pleat0 + 0.02), (x_mid1, 0.58, z_pleat1 + 0.02),
                 (x_bot1, 0.24, z_pleat1), (x_bot0, 0.24, z_pleat0)], col)
    # Tie band around gathered curtain
    add_box_3d(c, 0.66, 0.56, front_z - 0.01, 0.52, 0.045, 0.06, red_trim, red_dark)

    # ---- B. Wooden Picket Fence (木栅栏) & Square Lantern Sign Box (十千脚店方灯箱) ----
    fence_z = 0.76
    # Front-left fence (x = -1.12 .. -0.14) + left return + right short return
    for fx in (-1.12, -0.62, -0.14):
        add_post(c, fx, fence_z, 0.0, 0.54, 0.022, wood, wood_dark)
    add_box_3d(c, -0.63, 0.44, fence_z, 1.02, 0.036, 0.032, wood_light, wood)
    add_box_3d(c, -0.63, 0.14, fence_z, 1.02, 0.032, 0.030, wood_light, wood)
    for k in range(13):
        px = -1.08 + k * 0.075
        add_post(c, px, fence_z, 0.02, 0.49, 0.011, wood_light, wood)
    # Short right-side low fence return by doorway
    add_box_3d(c, 0.94, 0.42, fence_z - 0.06, 0.36, 0.032, 0.03, wood_light, wood)
    for k in range(5):
        add_post(c, 0.78 + k * 0.078, fence_z - 0.06, 0.02, 0.46, 0.011, wood_light, wood)

    # Square Lantern Sign Box ("十千脚店" 方灯箱) atop front-left fence (x = -0.64, y = 0.52..1.04, z = 0.76)
    lx, ly0, lz = -0.64, 0.52, fence_z
    lw, lh, ld = 0.34, 0.46, 0.30
    # Cream paper core
    add_box_3d(c, lx, ly0, lz, lw, lh, ld, cream, cream, plaster)
    # Dark wood corner frame posts & top/bottom collars
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, lx + sx * (lw * 0.5 + 0.008), lz + sz * (ld * 0.5 + 0.008), ly0 - 0.02, ly0 + lh + 0.04, 0.015, wood_dark, wood)
    add_box_3d(c, lx, ly0 - 0.02, lz, lw + 0.05, 0.04, ld + 0.05, wood_dark, wood)
    add_box_3d(c, lx, ly0 + lh, lz, lw + 0.07, 0.045, ld + 0.07, wood_dark, red_trim)
    # Upturned corner finials (角饰)
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_pole_3d(c, (lx + sx * lw * 0.46, ly0 + lh + 0.02, lz + sz * ld * 0.46),
                        (lx + sx * (lw * 0.65), ly0 + lh + 0.11, lz + sz * (ld * 0.65)), 0.012, wood_dark, red_trim)

    # Vertical hanging wooden plaques: "美禄" (x = 0.34) & "天之" (x = 1.00)
    # 美禄 plaque hanging on right inner column
    add_box_3d(c, 0.34, 0.66, front_z + 0.08, 0.13, 0.42, 0.026, wood_dark, cream, wood)
    add_box_3d(c, 0.34, 1.07, front_z + 0.08, 0.16, 0.032, 0.038, wood_dark, wood)
    add_box_3d(c, 0.34, 0.64, front_z + 0.08, 0.16, 0.032, 0.038, wood_dark, wood)
    # 天之 plaque hanging under front-right eave
    add_box_3d(c, 1.02, 0.90, front_z + 0.24, 0.13, 0.38, 0.026, wood_dark, cream, wood)
    add_box_3d(c, 1.02, 1.27, front_z + 0.24, 0.16, 0.032, 0.038, wood_dark, wood)
    add_box_3d(c, 1.02, 0.88, front_z + 0.24, 0.16, 0.032, 0.038, wood_dark, wood)

    # Left-side low tiled roof wing (seamless bridge to 04-02 courtyard_east)
    add_box_3d(c, -1.45, 0.0, -0.05, 0.85, 0.92, 1.05, plaster, wall_warm, plaster)
    add_tiled_slope(c, -1.92, -1.00, 0.92, 0.56, 1.38, -0.05, rib_count=7)
    add_tiled_slope(c, -1.92, -1.00, 0.92, -0.66, 1.38, -0.05, rib_count=7)
    add_box_3d(c, -1.46, 1.37, -0.05, 0.94, 0.055, 0.075, tile_dark, tile_dark)
    add_ridge_beast(c, -1.88, 1.40, -0.05, side=-1)

    # ---- C. Upturned Curved Canopy (翘角彩棚), Red-Brown Trim & Notched Tassel Fringe (y = 1.34..1.92) ----
    # Multi-segment curved profile along X: flat center (-0.95..0.95), sweeping upward at ends (±1.48)
    segs_x = [-1.48, -1.22, -0.95, -0.45, 0.0, 0.45, 0.95, 1.22, 1.48]
    y_eave_pts = [1.86, 1.56, 1.40, 1.37, 1.36, 1.37, 1.40, 1.56, 1.86]
    y_top_pts = [1.96, 1.82, 1.72, 1.70, 1.70, 1.70, 1.72, 1.82, 1.96]
    z_front = 0.84
    z_top_f = 0.52
    z_back = -0.68
    z_top_b = -0.44

    for i in range(len(segs_x) - 1):
        x0, x1 = segs_x[i], segs_x[i + 1]
        ye0, ye1 = y_eave_pts[i], y_eave_pts[i + 1]
        yt0, yt1 = y_top_pts[i], y_top_pts[i + 1]
        # Front curved bamboo-mat slope
        col_slope = bamboo if i % 2 == 0 else bamboo_light
        c.panel([(x0, ye0, z_front), (x1, ye1, z_front), (x1, yt1, z_top_f), (x0, yt0, z_top_f)], col_slope)
        # Back slope
        c.panel([(x1, ye1, z_back), (x0, ye0, z_back), (x0, yt0, z_top_b), (x1, yt1, z_top_b)], bamboo_dark)
        # Top flat deck between front & back
        c.panel([(x0, yt0, z_top_b), (x1, yt1, z_top_b), (x1, yt1, z_top_f), (x0, yt0, z_top_f)], bamboo_dark)
        # Prominent RED-BROWN WIDE TRIM (红褐色宽边) along front eave!
        c.panel([(x0, ye0 - 0.09, z_front + 0.015), (x1, ye1 - 0.09, z_front + 0.015),
                 (x1, ye1 + 0.03, z_front + 0.015), (x0, ye0 + 0.03, z_front + 0.015)], red_trim)
        # Notched tassel fringe (锯齿流苏帘) hanging below red-brown trim
        sub_n = 4
        for s in range(sub_n):
            u0 = s / sub_n
            u1 = (s + 0.72) / sub_n
            xa = x0 + (x1 - x0) * u0
            xb = x0 + (x1 - x0) * u1
            ya = ye0 + (ye1 - ye0) * u0 - 0.09
            yb = ye0 + (ye1 - ye0) * u1 - 0.09
            c.panel([(xa, ya - 0.14, z_front + 0.01), (xb, yb - 0.14, z_front + 0.01),
                     (xb, yb, z_front + 0.01), (xa, ya, z_front + 0.01)], bamboo_light if s % 2 == 0 else thatch)

    # Side end-caps of curved canopy with red-brown trim
    for sx, x_end, ye, yt in ((-1, -1.48, 1.86, 1.96), (1, 1.48, 1.86, 1.96)):
        c.panel([(x_end, ye - 0.09, z_back), (x_end, ye - 0.09, z_front + 0.015),
                 (x_end, ye + 0.03, z_front + 0.015), (x_end, ye + 0.03, z_back)], red_trim)

    # ---- D. Openwork Diamond/Cross Lattice Parapet (菱格/十字纹栏板, y = 1.72..1.98) ----
    par_y0, par_y1 = 1.72, 1.98
    for pz in (0.50, -0.42):
        add_pole_3d(c, (-1.08, par_y0, pz), (1.08, par_y0, pz), 0.016, wood_dark, wood)
        add_pole_3d(c, (-1.08, par_y1, pz), (1.08, par_y1, pz), 0.018, wood_dark, wood)
        for k in range(8):
            xa = -1.04 + k * 0.26
            xb = xa + 0.26
            add_pole_3d(c, (xa, par_y0, pz), (xa, par_y1, pz), 0.013, bamboo_dark, wood)
            # X-cross lattice inside each panel
            add_pole_3d(c, (xa, par_y0, pz), (xb, par_y1, pz), 0.010, bamboo, bamboo_dark)
            add_pole_3d(c, (xa, par_y1, pz), (xb, par_y0, pz), 0.010, bamboo, bamboo_dark)
        add_pole_3d(c, (1.04, par_y0, pz), (1.04, par_y1, pz), 0.013, bamboo_dark, wood)

    # ---- E. 2-Tier Bamboo Lattice Platform & Balustrade + Outward Diagonal Braces (y = 1.98..3.18) ----
    tier_specs = [
        (1.98, 2.58, 1.04, 0.48),  # Tier 1
        (2.58, 3.16, 0.94, 0.42),  # Tier 2
    ]
    for y0, y1, hw, hd in tier_specs:
        # Horizontal rails on front, back, left, right
        for ry in (y0 + 0.02, (y0 + y1) * 0.5, y1):
            add_pole_3d(c, (-hw, ry, hd), (hw, ry, hd), 0.014, bamboo, bamboo_dark)
            add_pole_3d(c, (-hw, ry, -hd), (hw, ry, -hd), 0.014, bamboo, bamboo_dark)
            add_pole_3d(c, (-hw, ry, -hd), (-hw, ry, hd), 0.014, bamboo, bamboo_dark)
            add_pole_3d(c, (hw, ry, -hd), (hw, ry, hd), 0.014, bamboo, bamboo_dark)
        # Vertical dense bamboo balusters (true openwork!)
        n_bars = 9
        for k in range(n_bars + 1):
            bx = -hw + 2 * hw * k / n_bars
            r_post = 0.018 if k in (0, 3, 6, n_bars) else 0.011
            add_pole_3d(c, (bx, y0, hd), (bx, y1, hd), r_post, bamboo_dark, bamboo)
            add_pole_3d(c, (bx, y0, -hd), (bx, y1, -hd), r_post, bamboo_dark, bamboo)
        for k in range(1, 4):
            bz = -hd + 2 * hd * k / 4.0
            add_pole_3d(c, (-hw, y0, bz), (-hw, y1, bz), 0.011, bamboo, bamboo_dark)
            add_pole_3d(c, (hw, y0, bz), (hw, y1, bz), 0.011, bamboo, bamboo_dark)
        # Outward-splaying side diagonal bamboo braces (两侧斜撑)
        for sx in (-1, 1):
            for bz in (-hd * 0.7, 0.0, hd * 0.7):
                add_pole_3d(c, (sx * hw, y0, bz), (sx * (hw + 0.34), y1 + 0.22, bz), 0.013, bamboo, bamboo_dark)
                add_pole_3d(c, (sx * (hw + 0.14), y0 + 0.25, bz), (sx * (hw + 0.32), y1 + 0.20, bz), 0.010, bamboo_light, bamboo)

    # ---- F. 3 Tiered Openwork Pagoda Spires (三座宝塔状攒尖镂空尖顶, y = 3.16..4.75) ----
    spire_defs = [
        (-0.62, 3.16, 1.18, 0.28),  # Left spire
        (0.00,  3.16, 1.56, 0.34),  # Center spire (tallest)
        (0.62,  3.16, 1.24, 0.28),  # Right spire
    ]
    for sx, base_y, spire_h, base_r in spire_defs:
        tiers = 4
        for t in range(tiers):
            f0 = t / tiers
            f1 = (t + 1) / tiers
            ty0 = base_y + f0 * spire_h * 0.84
            ty1 = base_y + f1 * spire_h * 0.84
            r0 = base_r * (1.0 - f0 * 0.74)
            r1 = base_r * (1.0 - f1 * 0.74)
            # 4 sloped corner ribs
            for cx_s in (-1, 1):
                for cz_s in (-1, 1):
                    add_pole_3d(c, (sx + cx_s * r0, ty0, cz_s * r0),
                                (sx + cx_s * r1, ty1, cz_s * r1), 0.011, bamboo_dark, bamboo)
            # Horizontal eave square frame + upturned corner tips
            re = r0 * 1.16
            add_pole_3d(c, (sx - re, ty0, re), (sx + re, ty0, re), 0.011, bamboo, bamboo_dark)
            add_pole_3d(c, (sx - re, ty0, -re), (sx + re, ty0, -re), 0.011, bamboo, bamboo_dark)
            add_pole_3d(c, (sx - re, ty0, -re), (sx - re, ty0, re), 0.011, bamboo, bamboo_dark)
            add_pole_3d(c, (sx + re, ty0, -re), (sx + re, ty0, re), 0.011, bamboo, bamboo_dark)
            # Openwork cross-strut on front face
            add_pole_3d(c, (sx - r0, ty0, r0), (sx + r1, ty1, r1), 0.008, bamboo_light, bamboo)
            add_pole_3d(c, (sx + r0, ty0, r0), (sx - r1, ty1, r1), 0.008, bamboo_light, bamboo)
        # Tapered finial tip
        top_y = base_y + spire_h
        add_pole_3d(c, (sx, base_y + spire_h * 0.78, 0.0), (sx, top_y, 0.0), 0.014, bamboo_dark, wood)
        add_box_3d(c, sx, top_y - 0.06, 0.0, 0.05, 0.06, 0.05, red_trim, red_dark)

    # ---- G. 5 Tall Slender Bamboo Poles Rising High Above Spires (五根高杆, y = 1.75..5.25) ----
    pole_specs = [
        (-0.98,  0.34, 4.78),
        (-0.42, -0.28, 5.18),
        ( 0.04,  0.36, 4.92),
        ( 0.46, -0.26, 5.10),
        ( 0.96,  0.32, 5.26),
    ]
    for px, pz, py_top in pole_specs:
        add_pole_3d(c, (px, 1.74, pz), (px, py_top, pz), 0.018, bamboo_dark, wood)

    # ---- H. Horizontal Banner Pole & Diagonal Tie-Rod (横杆与斜拉杆) ----
    pole_y = 2.94
    pole_z = 0.36
    add_pole_3d(c, (0.85, pole_y, pole_z), (2.52, pole_y + 0.04, pole_z), 0.018, wood, wood_dark)
    # Diagonal tie-rod from right upturned canopy tip up to banner pole
    add_pole_3d(c, (1.42, 1.84, 0.76), (1.76, pole_y + 0.01, pole_z), 0.011, bamboo_dark, wood)

    body_ob = c.export('shiqian_cailou_body')
    make_foldable(body_ob, root, delay=0.14, flat_height=0.05)

    # ---- I. Separate `wine_banner` mesh (三深两浅蓝白竖条纹大酒帘) parented at top rod ----
    # Origin at top-center of banner so rotating around X/Z swings it cleanly in the breeze!
    bc = Card()
    bw, bh = 0.72, 1.06
    # Top wooden crossbar sleeve
    add_box_3d(bc, 0.0, -0.02, 0.0, bw + 0.06, 0.036, 0.036, wood_dark, wood)
    # 5 vertical stripes: dark blue, cream, dark blue, cream, dark blue
    stripe_cols = [blue_banner, cream, blue_banner, cream, blue_banner]
    sw = bw / 5.0
    for i, scol in enumerate(stripe_cols):
        x0 = -bw * 0.5 + i * sw
        x1 = x0 + sw
        # Slight wave offset per vertical segment for crisp paper cloth feel (single-sided; DoubleSide in Three.js!)
        segs_y = 4
        for s in range(segs_y):
            ya = -0.02 - (s / segs_y) * bh
            yb = -0.02 - ((s + 1) / segs_y) * bh
            za = 0.012 * sin(s * 1.1)
            zb = 0.012 * sin((s + 1) * 1.1)
            if i == 2 and s == 1:
                # Inset cream cartouche in center of middle dark stripe (keeps 3-dark-2-light stripes unmistakable!)
                m = sw * 0.16
                bc.panel([(x0, yb, zb), (x0 + m, yb, zb), (x0 + m, ya, za), (x0, ya, za)], scol)
                bc.panel([(x1 - m, yb, zb), (x1, yb, zb), (x1, ya, za), (x1 - m, ya, za)], scol)
                bc.panel([(x0 + m, yb, zb), (x1 - m, yb, zb), (x1 - m, ya, za), (x0 + m, ya, za)], cream)
            else:
                bc.panel([(x0, yb, zb), (x1, yb, zb), (x1, ya, za), (x0, ya, za)], scol)
    # Thin bottom hem weight strip
    add_box_3d(bc, 0.0, -0.02 - bh - 0.02, 0.0, bw + 0.02, 0.024, 0.024, wood_dark, wood)

    banner_ob = bc.export('wine_banner')
    banner_ob.parent = body_ob
    # Blender coords (x, -z_three, y_three) -> hangs from horizontal pole at x=2.06, y=2.92, z=0.36
    banner_ob.location = (2.06, -pole_z, pole_y)

    return root


# =================================================================================================
# 2. chicken_pole — 04-01 鸡顶十字望杆
# =================================================================================================
def build_chicken_pole():
    root = group('chicken_pole')
    c = Card()
    # Tall slender main pole
    add_pole_3d(c, (0.0, 0.0, 0.0), (0.0, 3.62, 0.0), 0.032, wood, wood_dark)
    # Stone/wood base collar
    add_box_3d(c, 0.0, 0.0, 0.0, 0.22, 0.14, 0.22, plaster, tile_mid, tile_dark)
    # Crossed X-bars near top (y = 2.95)
    add_pole_3d(c, (-0.34, 2.74, 0.0), (0.34, 3.16, 0.0), 0.020, wood_light, wood)
    add_pole_3d(c, (-0.34, 3.16, 0.0), (0.34, 2.74, 0.0), 0.020, wood_light, wood)
    add_pole_3d(c, (-0.28, 2.95, 0.02), (0.28, 2.95, 0.02), 0.016, wood_dark, wood)
    # Perch cap
    add_box_3d(c, 0.0, 3.58, 0.0, 0.14, 0.04, 0.08, wood_dark, wood)
    # Sculpted cut-paper rooster / bird finial (鸡形木雕)
    # Body
    add_box_3d(c, 0.0, 3.66, 0.0, 0.20, 0.12, 0.055, bamboo_light, bamboo, bamboo_dark)
    # Neck & head facing -X (toward cailou)
    add_box_3d(c, -0.09, 3.74, 0.0, 0.075, 0.11, 0.048, bamboo_light, bamboo)
    # Beak & red comb
    add_box_3d(c, -0.15, 3.80, 0.0, 0.055, 0.028, 0.025, wood_light, wood)
    add_box_3d(c, -0.08, 3.85, 0.0, 0.06, 0.045, 0.022, red_trim, red_dark)
    # Raised tail feathers
    add_pole_3d(c, (0.08, 3.74, 0.0), (0.20, 3.88, 0.0), 0.022, bamboo_dark, wood)
    add_pole_3d(c, (0.09, 3.72, 0.0), (0.22, 3.80, 0.0), 0.018, bamboo, bamboo_dark)

    ob = c.export('chicken_pole_body')
    make_foldable(ob, root, delay=0.08, flat_height=0.035)
    return root


# =================================================================================================
# 3. thatch_stall — 04-01 街角茅顶摊棚与招呼摊主
# =================================================================================================
def build_thatch_stall():
    root = group('thatch_stall')
    c = Card()
    w, d, h = 1.24, 0.80, 1.18
    # 4 corner timber posts
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, sx * w * 0.46, sz * d * 0.44, 0.0, h, 0.026, wood, wood_dark)
    # Eave beams
    add_box_3d(c, 0.0, h - 0.05, d * 0.44, w, 0.045, 0.045, wood_dark, wood)
    add_box_3d(c, 0.0, h - 0.05, -d * 0.44, w, 0.045, 0.045, wood_dark, wood)
    # Pitched thatched roof (ribbed alternating thatch strips)
    segs = 10
    rx0, rx1 = -w * 0.58, w * 0.58
    dx = (rx1 - rx0) / segs
    for i in range(segs):
        xa = rx0 + i * dx
        xb = xa + dx
        col = thatch if i % 2 == 0 else thatch_dark
        c.panel([(xa, h - 0.06, d * 0.58), (xb, h - 0.06, d * 0.58),
                 (xb, h + 0.34, 0.0), (xa, h + 0.34, 0.0)], col)
        c.panel([(xb, h - 0.06, -d * 0.58), (xa, h - 0.06, -d * 0.58),
                 (xa, h + 0.34, 0.0), (xb, h + 0.34, 0.0)], thatch_dark if i % 2 == 0 else thatch)
    add_box_3d(c, 0.0, h + 0.33, 0.0, w * 1.18, 0.045, 0.06, thatch_light, thatch_dark)

    # Front wooden counter & wares (jars, wine flagons, bowls)
    add_box_3d(c, 0.0, 0.0, 0.16, 1.06, 0.42, 0.34, wood_light, wood, wood_dark)
    for jx, jh, jr, col in ((-0.36, 0.13, 0.065, '8f6a49'), (-0.18, 0.11, 0.055, '72543a'),
                            (0.02, 0.09, 0.05, cream), (0.20, 0.12, 0.06, '8f6a49'), (0.36, 0.07, 0.055, cream)):
        add_box_3d(c, jx, 0.42, 0.16, jr * 2, jh, jr * 2, col, col, wood_dark)

    # Leaning vendor behind counter greeting toward -X/+Z (street)
    add_mini_person(c, 0.12, 0.0, -0.18, yaw=2.15, coat=robe_cream, trousers='483e39',
                    lean_fwd=0.09, arms='gesture', scale=0.96)

    ob = c.export('thatch_stall_body')
    make_foldable(ob, root, delay=0.10, flat_height=0.04)
    return root


# =================================================================================================
# 4. umbrella_stall — 04-01 檐下大圆伞摊 + 持团扇快步路人 fan_walker
# =================================================================================================
def build_umbrella_stall():
    root = group('umbrella_stall')
    c = Card()

    # Long wooden food table laden with bowls & dishes
    add_box_3d(c, 0.0, 0.38, 0.0, 0.94, 0.04, 0.44, wood_light, wood, wood_dark)
    for sx in (-0.40, 0.40):
        for sz in (-0.17, 0.17):
            add_post(c, sx, sz, 0.0, 0.38, 0.02, wood, wood_dark)
    for bx, bz, bw, bh in ((-0.30, 0.06, 0.08, 0.036), (-0.14, -0.05, 0.09, 0.042),
                           (0.04, 0.07, 0.085, 0.038), (0.20, -0.04, 0.075, 0.055), (0.34, 0.05, 0.08, 0.036)):
        add_box_3d(c, bx, 0.42, bz, bw, bh, bw, cream, 'd3cab0', 'a89f86')

    # Large tilted dark round umbrella (倾斜大圆深色伞)
    # Pole tilts slightly toward +X/+Z
    p_bot = (-0.12, 0.0, -0.16)
    p_top = (0.04, 1.24, 0.04)
    add_pole_3d(c, p_bot, p_top, 0.020, wood, wood_dark)
    segs = 14
    r_umb = 0.62
    tilt_x, tilt_z = 0.24, 0.20
    apex = (p_top[0] + tilt_x * 0.20, p_top[1] + 0.14, p_top[2] + tilt_z * 0.20)
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        u0, v0 = r_umb * cos(a0), r_umb * sin(a0)
        u1, v1 = r_umb * cos(a1), r_umb * sin(a1)
        q0 = (p_top[0] + u0, p_top[1] - 0.08 - u0 * tilt_x - v0 * tilt_z, p_top[2] + v0)
        q1 = (p_top[0] + u1, p_top[1] - 0.08 - u1 * tilt_x - v1 * tilt_z, p_top[2] + v1)
        c.panel([q0, q1, apex], umbrella_dark if i % 2 == 0 else umbrella_mid)
        # Hanging rim valance
        c.panel([q0, q1, (q1[0], q1[1] - 0.045, q1[2]), (q0[0], q0[1] - 0.045, q0[2])], wood_dark)

    # Vendor standing behind umbrella
    add_mini_person(c, -0.16, 0.0, -0.34, yaw=1.35, coat=robe_ochre, scale=0.94)

    # Briskly walking man with round fan (持团扇快步路人 fan_walker) in front-right
    add_mini_person(c, 0.36, 0.0, 0.44, yaw=0.25, coat=robe_cream, trousers='52473e',
                    lean_fwd=0.07, arms='stride_fan', scale=0.96)

    ob = c.export('umbrella_stall_body')
    make_foldable(ob, root, delay=0.11, flat_height=0.04)
    return root


# =================================================================================================
# 5. loaded_cart — 04-01 高轮拱顶重载货车 + 弯腰装卸二人
# =================================================================================================
def build_loaded_cart():
    root = group('loaded_cart')
    c = Card()

    # Two high spoked openwork wooden wheels (r = 0.36, at z = ±0.36)
    wheel_r = 0.36
    axle_y = wheel_r
    for sz in (-0.36, 0.36):
        segs = 12
        for i in range(segs):
            a0 = 2 * pi * i / segs
            a1 = 2 * pi * (i + 1) / segs
            p0 = (wheel_r * cos(a0), axle_y + wheel_r * sin(a0), sz)
            p1 = (wheel_r * cos(a1), axle_y + wheel_r * sin(a1), sz)
            add_pole_3d(c, p0, p1, 0.018, wood, wood_dark)
            if i % 2 == 0:
                add_pole_3d(c, (0.0, axle_y, sz), p0, 0.011, wood_light, wood)
        add_box_3d(c, 0.0, axle_y - 0.04, sz, 0.09, 0.08, 0.08, wood_dark, wood)

    # Axle & long sloping shafts extending toward -X (resting on ground)
    add_pole_3d(c, (0.0, axle_y, -0.40), (0.0, axle_y, 0.40), 0.022, wood_dark, wood)
    for sz in (-0.28, 0.28):
        add_pole_3d(c, (0.58, axle_y + 0.06, sz), (-0.92, 0.08, sz * 0.85), 0.022, wood, wood_dark)
    # Cross slats of cart bed
    for cx in (-0.42, -0.18, 0.06, 0.30, 0.50):
        add_box_3d(c, cx, axle_y + 0.02, 0.0, 0.14, 0.035, 0.62, wood_light, wood)

    # Arched woven cargo frame & piled baskets/bundles/sacks (满载筐篓柴捆)
    for ax in (-0.34, 0.0, 0.34):
        arch_n = 6
        for i in range(arch_n):
            a0 = pi * i / arch_n
            a1 = pi * (i + 1) / arch_n
            p0 = (ax, axle_y + 0.18 + 0.48 * sin(a0), 0.30 * cos(a0))
            p1 = (ax, axle_y + 0.18 + 0.48 * sin(a1), 0.30 * cos(a1))
            add_pole_3d(c, p0, p1, 0.013, bamboo_dark, wood)
    # Stacked cargo bundles & woven baskets
    for bx, by, bz, sx, sy, sz, col in (
        (-0.22, axle_y + 0.06, 0.0, 0.38, 0.28, 0.52, sack_col),
        ( 0.18, axle_y + 0.06, 0.0, 0.42, 0.30, 0.54, basket_col),
        (-0.04, axle_y + 0.32, 0.02, 0.48, 0.24, 0.46, sack_dark),
        ( 0.26, axle_y + 0.34, -0.02, 0.30, 0.22, 0.40, basket_dark),
        (-0.30, axle_y + 0.30, 0.0, 0.26, 0.20, 0.38, thatch),
    ):
        add_box_3d(c, bx, by, bz, sx, sy, sz, col, col, basket_dark)

    # 2 bending loaders (弯腰合力捆搬货物二人) at front-left of cart + tied bundle between them
    add_mini_person(c, -0.68, 0.0, 0.42, yaw=-0.55, coat=robe_cream, trousers='4a4038',
                    lean_fwd=0.14, arms='load', scale=0.96)
    add_mini_person(c, -0.34, 0.0, 0.56, yaw=-2.15, coat=robe_blue, trousers='4a4038',
                    lean_fwd=0.13, arms='load', scale=0.96)
    add_box_3d(c, -0.52, 0.12, 0.44, 0.26, 0.16, 0.20, sack_col, sack_dark)

    # 3rd figure partly behind the cart
    add_mini_person(c, 0.52, 0.0, -0.34, yaw=2.65, coat=robe_brown, scale=0.94)

    ob = c.export('loaded_cart_body')
    make_foldable(ob, root, delay=0.12, flat_height=0.04)
    return root


# =================================================================================================
# 6. tethered_horse — 04-01 门前低头系驻备鞍马匹
# =================================================================================================
def build_tethered_horse():
    root = group('tethered_horse')
    c = Card()

    # Barrel body (facing -X, resting head-down)
    add_box_3d(c, 0.0, 0.42, 0.0, 0.62, 0.26, 0.22, horse_coat, horse_coat, horse_dark)
    # Rump & chest rounding
    add_box_3d(c, 0.28, 0.40, 0.0, 0.14, 0.24, 0.20, horse_coat, horse_dark)
    add_box_3d(c, -0.28, 0.43, 0.0, 0.14, 0.24, 0.20, horse_coat, horse_dark)
    # Saddle blanket & wooden Song saddle (鞍鞯)
    add_box_3d(c, -0.02, 0.58, 0.0, 0.28, 0.12, 0.25, red_trim, red_trim, red_dark)
    add_box_3d(c, -0.02, 0.68, 0.0, 0.18, 0.06, 0.18, wood_dark, wood)
    # 4 legs planted calmly
    for lx, lz in ((-0.22, -0.075), (-0.22, 0.075), (0.24, -0.075), (0.24, 0.075)):
        add_pole_3d(c, (lx, 0.44, lz), (lx, 0.02, lz), 0.024, horse_dark, horse_coat)
        add_box_3d(c, lx, 0.0, lz, 0.052, 0.032, 0.048, ink, ink)
    # Lowered neck & resting head (低头休憩)
    add_pole_3d(c, (-0.28, 0.54, 0.0), (-0.48, 0.34, 0.0), 0.052, horse_coat, horse_dark)
    # Mane strip along lowered neck
    add_pole_3d(c, (-0.26, 0.60, 0.0), (-0.46, 0.40, 0.0), 0.022, horse_mane, horse_mane)
    # Head & muzzle angled down
    add_pole_3d(c, (-0.48, 0.34, 0.0), (-0.56, 0.18, 0.0), 0.042, horse_coat, horse_dark)
    # Ears
    for sz in (-0.032, 0.032):
        add_pole_3d(c, (-0.47, 0.38, sz), (-0.45, 0.45, sz * 1.2), 0.012, horse_dark, horse_mane)
    # Short hitching post & tether rope
    add_post(c, -0.66, -0.14, 0.0, 0.46, 0.022, wood, wood_dark)
    add_pole_3d(c, (-0.52, 0.26, -0.02), (-0.66, 0.38, -0.14), 0.008, sack_dark, wood_dark)

    body_ob = c.export('tethered_horse_body')
    make_foldable(body_ob, root, delay=0.10, flat_height=0.035)

    # Separate tail mesh for gentle swish
    tc = Card()
    add_pole_3d(tc, (0.0, 0.0, 0.0), (0.10, -0.26, 0.0), 0.022, horse_mane, horse_mane)
    tail_ob = tc.export('tethered_horse_tail')
    tail_ob.parent = body_ob
    tail_ob.location = (0.34, 0.0, 0.56)

    return root


# =================================================================================================
# 7. Foreground 3 Figure Groups: street_waiter, adult_child, straw_hat_peddler
# =================================================================================================
def build_foreground_figures():
    # 7a. street_waiter (端两只碗快步走向脚店的短衣伙计)
    w_root = group('street_waiter')
    wc = Card()
    add_mini_person(wc, 0.0, 0.0, 0.0, yaw=pi, coat=robe_cream, trousers='4a4038',
                    lean_fwd=0.06, arms='stride_bowls', scale=0.98)
    wob = wc.export('street_waiter_body')
    make_foldable(wob, w_root, delay=0.06, flat_height=0.035)

    # 7b. adult_child (穿长袍抬手示意的大人 + 身旁垂髫孩童)
    ac_root = group('adult_child')
    ac = Card()
    add_mini_person(ac, 0.0, 0.0, 0.0, yaw=0.25, coat=robe_brown, trousers='423832',
                    arms='gesture', scale=1.02)
    add_mini_person(ac, -0.22, 0.0, 0.08, yaw=0.15, coat=robe_ochre, trousers='4a4038',
                    scale=0.58)
    acob = ac.export('adult_child_body')
    make_foldable(acob, ac_root, delay=0.07, flat_height=0.035)

    # 7c. straw_hat_peddler (戴宽檐斗笠、高举挂满长条货物木架、另手提篮的货郎)
    p_root = group('straw_hat_peddler')
    pc = Card()
    add_mini_person(pc, 0.0, 0.0, 0.0, yaw=pi - 0.15, coat=robe_ochre, trousers='4a4038',
                    hat='straw', arms='peddler', scale=1.0)
    # Pole rack held high in front (-X side) hung with dangling long strip wares (长条状货物)
    add_pole_3d(pc, (-0.12, 0.42, 0.08), (-0.28, 0.72, 0.08), 0.013, wood, wood_dark)
    add_pole_3d(pc, (-0.56, 0.72, 0.08), (-0.10, 0.72, 0.08), 0.013, bamboo_dark, wood)
    for k in range(7):
        wx = -0.52 + k * 0.062
        wh = 0.22 + (k % 3) * 0.04
        add_box_3d(pc, wx, 0.71 - wh, 0.08, 0.022, wh, 0.018, cream if k % 2 == 0 else plaster, basket_col)
    # Woven basket in right hand
    add_box_3d(pc, -0.04, 0.14, -0.14, 0.16, 0.14, 0.14, basket_col, basket_dark)
    add_pole_3d(pc, (-0.04, 0.28, -0.14), (-0.04, 0.36, -0.14), 0.009, wood_dark, wood)
    pob = pc.export('straw_hat_peddler_body')
    make_foldable(pob, p_root, delay=0.07, flat_height=0.035)


# =================================================================================================
# 8. wine_pavilion — 04-02 A级核心地标：二层五开间酒楼雅座
# =================================================================================================
def build_wine_pavilion():
    root = group('wine_pavilion')
    c = Card()

    W = 3.84   # 5 bays across (-1.92 .. +1.92)
    D = 1.66   # depth (-0.83 .. +0.83)
    hw, hd = W * 0.5, D * 0.5
    y_floor2 = 1.12
    y_eave2 = 2.06
    y_ridge = 3.12

    # ---- A. Ground-Floor Shaded Support Base & Lower Front Eave (底层暗檐与下层披檐) ----
    add_box_3d(c, 0.0, 0.0, -0.06, W - 0.18, y_floor2, D - 0.22, wood_dark, ink_deep, wood_dark)
    # Structural ground columns
    for i in range(6):
        cx = -hw + 0.12 + i * (W - 0.24) / 5.0
        add_post(c, cx, hd - 0.16, 0.0, y_floor2, 0.042, wood, wood_dark)
    # Lower front tiled eave (下层披檐) projecting south
    add_tiled_slope(c, -1.25, 1.25, 0.48, hd + 0.34, 0.84, hd - 0.10, rib_count=12)

    # ---- B. 2nd-Floor Cantilevered Timber Deck & Exposed Beam Ends (挑梁平座与外露楼板梁头) ----
    add_box_3d(c, 0.0, y_floor2 - 0.06, 0.06, W + 0.30, 0.08, D + 0.32, wood_light, wood, wood_dark)
    # Exposed protruding floor beam-ends along front (+Z) and east gable (+X)
    for k in range(13):
        bx = -hw + k * W / 12.0
        add_box_3d(c, bx, y_floor2 - 0.12, hd + 0.14, 0.05, 0.06, 0.18, wood_dark, wood)
    for k in range(5):
        bz = -hd + 0.18 + k * (D - 0.36) / 4.0
        add_box_3d(c, hw + 0.14, y_floor2 - 0.12, bz, 0.18, 0.06, 0.05, wood_dark, wood)

    # ---- C. Warm Cream Interior Wall Backing (室内米黄背景墙，确保食客轮廓清晰可读) ----
    # Back wall & west gable interior wall
    add_box_3d(c, 0.0, y_floor2 + 0.02, -hd + 0.14, W - 0.12, y_eave2 - y_floor2, 0.08, wood_dark, wall_warm, plaster)
    add_box_3d(c, -hw + 0.08, y_floor2 + 0.02, 0.0, 0.08, y_eave2 - y_floor2, D - 0.24, wood_dark, plaster, wall_warm)
    # Subtle timber pilasters on interior back wall for depth
    for i in range(6):
        px = -hw + 0.06 + i * (W - 0.12) / 5.0
        add_post(c, px, -hd + 0.19, y_floor2 + 0.02, y_eave2, 0.024, wood, wood_dark)
    # Interior partition screen between Bay 1 & Bay 3 (partial)
    add_box_3d(c, -0.36, y_floor2 + 0.02, -0.22, 0.05, y_eave2 - y_floor2 - 0.04, 0.72, wood_dark, plaster, wall_warm)

    # ---- D. 5-Bay Structural Columns & TRUE Openwork Lattice Doors (五开间格子门 — 严禁实心墙!) ----
    bay_w = (W - 0.16) / 5.0
    door_z = hd - 0.06
    for i in range(6):
        px = -hw + 0.08 + i * bay_w
        add_post(c, px, door_z, y_floor2 + 0.02, y_eave2, 0.036, wood, wood_dark)
    # Top lintel beam across all 5 bays
    add_box_3d(c, 0.0, y_eave2 - 0.06, door_z, W - 0.06, 0.07, 0.07, wood_dark, wood)

    def add_lattice_door_panel(x0, x1, z_pos, y0, y1, cols=3, rows=6):
        """True openwork Song square-grid lattice door (格子门) with thin wooden mullions & open gaps."""
        # Outer stile & rail frame
        add_pole_3d(c, (x0, y0, z_pos), (x0, y1, z_pos), 0.014, wood_dark, wood)
        add_pole_3d(c, (x1, y0, z_pos), (x1, y1, z_pos), 0.014, wood_dark, wood)
        add_pole_3d(c, (x0, y0, z_pos), (x1, y0, z_pos), 0.014, wood_dark, wood)
        add_pole_3d(c, (x0, y1, z_pos), (x1, y1, z_pos), 0.014, wood_dark, wood)
        # Low solid kickboard at bottom 22% (Song 格子门裙板)
        yk = y0 + (y1 - y0) * 0.22
        add_box_3d(c, (x0 + x1) * 0.5, y0, z_pos, x1 - x0, yk - y0, 0.022, wood_light, wood)
        # Openwork square grid above kickboard!
        for k in range(1, cols):
            mx = x0 + (x1 - x0) * k / cols
            add_pole_3d(c, (mx, yk, z_pos), (mx, y1, z_pos), 0.008, wood, wood_dark)
        for r in range(1, rows):
            my = yk + (y1 - yk) * r / rows
            add_pole_3d(c, (x0, my, z_pos), (x1, my, z_pos), 0.008, wood, wood_dark)

    # Bay 0 (far left): closed openwork lattice doors
    b0x = -hw + 0.08
    add_lattice_door_panel(b0x + 0.04, b0x + bay_w * 0.48, door_z, y_floor2 + 0.02, y_eave2 - 0.06)
    add_lattice_door_panel(b0x + bay_w * 0.52, b0x + bay_w - 0.04, door_z, y_floor2 + 0.02, y_eave2 - 0.06)
    # Bay 1 (left-center): WIDE OPEN for wine server & square table!
    # Bay 2 (center): single lattice leaf on left, open on right toward main banquet
    b2x = b0x + 2 * bay_w
    add_lattice_door_panel(b2x + 0.04, b2x + bay_w * 0.46, door_z, y_floor2 + 0.02, y_eave2 - 0.06)
    # Bay 3 (center-right): WIDE OPEN for main banquet table & 4 diners!
    # Bay 4 (far right): closed openwork lattice doors
    b4x = b0x + 4 * bay_w
    add_lattice_door_panel(b4x + 0.04, b4x + bay_w * 0.48, door_z, y_floor2 + 0.02, y_eave2 - 0.06)
    add_lattice_door_panel(b4x + bay_w * 0.52, b4x + bay_w - 0.04, door_z, y_floor2 + 0.02, y_eave2 - 0.06)

    # East gable (+X) open veranda bay with corner posts (no opaque wall!)
    east_x = hw - 0.06
    add_post(c, east_x, -hd + 0.14, y_floor2 + 0.02, y_eave2, 0.036, wood, wood_dark)
    add_post(c, east_x, 0.0, y_floor2 + 0.02, y_eave2, 0.030, wood, wood_dark)
    add_box_3d(c, east_x, y_eave2 - 0.06, 0.0, 0.07, 0.07, D - 0.12, wood_dark, wood)

    # ---- E. Continuous Openwork Veranda Railing (通长横竖棂木栏杆) wrapping front & east gable ----
    rail_z = hd + 0.16
    rail_x = hw + 0.16
    ry0, ry_mid, ry_top = y_floor2 + 0.04, y_floor2 + 0.22, y_floor2 + 0.36
    # Front railing rails
    for ry in (ry0, ry_mid, ry_top):
        add_pole_3d(c, (-hw - 0.14, ry, rail_z), (rail_x, ry, rail_z), 0.015 if ry == ry_top else 0.011, wood_light, wood)
    for k in range(19):
        rx = -hw - 0.12 + k * (W + 0.26) / 18.0
        r_b = 0.016 if k % 3 == 0 else 0.009
        add_pole_3d(c, (rx, y_floor2 + 0.02, rail_z), (rx, ry_top + (0.03 if k % 3 == 0 else 0.0), rail_z), r_b, wood, wood_dark)
    # East gable railing wrapping around +X
    for ry in (ry0, ry_mid, ry_top):
        add_pole_3d(c, (rail_x, ry, -hd - 0.06), (rail_x, ry, rail_z), 0.015 if ry == ry_top else 0.011, wood_light, wood)
    for k in range(8):
        rz = -hd - 0.04 + k * (D + 0.18) / 7.0
        r_b = 0.016 if k % 2 == 0 else 0.009
        add_pole_3d(c, (rail_x, y_floor2 + 0.02, rz), (rail_x, ry_top + (0.03 if k % 2 == 0 else 0.0), rz), r_b, wood, wood_dark)

    # ---- F. 2nd-Floor Banquet Furniture & East Gable Veranda Guest ----
    # Bay 1 (left-center) square table
    t1x = b0x + 1.35 * bay_w
    add_box_3d(c, t1x, y_floor2 + 0.28, 0.12, 0.36, 0.032, 0.32, wood_light, wood)
    for sx in (-0.15, 0.15):
        for sz in (-0.13, 0.13):
            add_post(c, t1x + sx, 0.12 + sz, y_floor2 + 0.02, y_floor2 + 0.28, 0.014, wood_dark)

    # Bay 3 (center-right) main banquet table laden with dishes & large round platter
    t3x = b0x + 3.18 * bay_w
    add_box_3d(c, t3x, y_floor2 + 0.28, 0.14, 0.62, 0.036, 0.38, wood_light, wood)
    for sx in (-0.27, 0.27):
        for sz in (-0.15, 0.15):
            add_post(c, t3x + sx, 0.14 + sz, y_floor2 + 0.02, y_floor2 + 0.28, 0.016, wood_dark)
    # Dishes & large platter on main banquet table
    add_box_3d(c, t3x + 0.12, y_floor2 + 0.316, 0.16, 0.14, 0.025, 0.14, cream, 'd5ccb2')
    add_box_3d(c, t3x - 0.10, y_floor2 + 0.316, 0.10, 0.06, 0.075, 0.06, cream, 'c7bda3')
    add_box_3d(c, t3x - 0.02, y_floor2 + 0.316, 0.22, 0.07, 0.028, 0.07, cream, 'd5ccb2')
    add_box_3d(c, t3x + 0.04, y_floor2 + 0.316, 0.06, 0.07, 0.028, 0.07, cream, 'd5ccb2')

    # East gable veranda guests (1 front leaning with cup looking east, 1 behind)
    add_mini_person(c, hw - 0.26, y_floor2 + 0.02, 0.22, yaw=0.15, coat=robe_blue,
                    lean_fwd=0.06, arms='cup', scale=0.88)
    add_mini_person(c, hw - 0.44, y_floor2 + 0.02, -0.14, yaw=0.25, coat=robe_ochre,
                    scale=0.86)

    # ---- G. Steep Grey-Tile Gable Roof (悬山大瓦顶), Ridge Beasts, Exposed Gable Truss & Lower Eaves ----
    roof_hw = hw + 0.36
    roof_hd = hd + 0.36
    # Front (+Z) & Back (-Z) steep grey-tile slopes
    add_tiled_slope(c, -roof_hw, roof_hw, y_eave2, roof_hd, y_ridge, 0.0, rib_count=26)
    add_tiled_slope(c, -roof_hw, roof_hw, y_eave2, -roof_hd, y_ridge, 0.0, rib_count=26)
    # Straight main ridge (正脊) + end ridge beasts (脊兽)
    add_box_3d(c, 0.0, y_ridge - 0.01, 0.0, roof_hw * 2 + 0.06, 0.075, 0.095, tile_dark, tile_dark, tile)
    add_ridge_beast(c, -roof_hw + 0.04, y_ridge + 0.04, 0.0, side=-1)
    add_ridge_beast(c, roof_hw - 0.04, y_ridge + 0.04, 0.0, side=1)

    # Exposed triangular timber gable truss (山花露明木构) on east (+X) & west (-X) gables!
    for sx in (-1, 1):
        gx = sx * (hw + 0.04)
        # Recessed cream plaster gable triangle
        c.panel([(gx, y_eave2, -hd), (gx, y_eave2, hd), (gx, y_ridge - 0.02, 0.0)], plaster)
        # Protruding timber bargeboards, tie-beam, king-post & diagonal 叉手 struts
        tx = sx * (hw + 0.09)
        add_pole_3d(c, (tx, y_eave2, -hd - 0.12), (tx, y_ridge - 0.05, 0.0), 0.024, wood_dark, wood)
        add_pole_3d(c, (tx, y_eave2, hd + 0.12), (tx, y_ridge - 0.05, 0.0), 0.024, wood_dark, wood)
        add_pole_3d(c, (tx, y_eave2 + 0.02, -hd), (tx, y_eave2 + 0.02, hd), 0.026, wood, wood_dark)
        ym_t = (y_eave2 + y_ridge) * 0.52
        add_pole_3d(c, (tx, ym_t, -hd * 0.48), (tx, ym_t, hd * 0.48), 0.022, wood, wood_dark)
        add_pole_3d(c, (tx, y_eave2 + 0.02, 0.0), (tx, y_ridge - 0.04, 0.0), 0.022, wood_dark, wood)
        # Diagonal 叉手 (chasou) struts
        add_pole_3d(c, (tx, y_eave2 + 0.04, -hd * 0.34), (tx, y_ridge - 0.08, 0.0), 0.018, wood, wood_dark)
        add_pole_3d(c, (tx, y_eave2 + 0.04, hd * 0.34), (tx, y_ridge - 0.08, 0.0), 0.018, wood, wood_dark)

    # Upper veranda rain-eaves (二层披檐 / 雨搭) on front facade (+Z) & east gable (+X)
    add_tiled_slope(c, -hw - 0.16, hw + 0.22, y_eave2 - 0.18, hd + 0.42, y_eave2 + 0.02, hd - 0.02, rib_count=22)
    # East gable rain-eave sloping outward toward +X
    eave_segs = 10
    dz_e = (D + 0.28) / eave_segs
    for i in range(eave_segs):
        za = -hd - 0.10 + i * dz_e
        zb = za + dz_e
        col = tile if i % 2 == 0 else tile_dark
        c.panel([(hw + 0.42, y_eave2 - 0.18, za), (hw + 0.42, y_eave2 - 0.18, zb),
                 (hw - 0.02, y_eave2 + 0.02, zb), (hw - 0.02, y_eave2 + 0.02, za)], col)

    body_ob = c.export('wine_pavilion_body')
    make_foldable(body_ob, root, delay=0.16, flat_height=0.05)

    # ---- H. Separate animated 2nd-floor figures (parented to body_ob so they fold cleanly!) ----
    # 1. Left-center bay wine server holding cup/pot
    sc = Card()
    add_mini_person(sc, 0.0, 0.0, 0.0, yaw=0.25, coat=robe_cream, trousers='4a4038',
                    arms='cup', scale=0.88)
    srv_ob = sc.export('wine_pavilion_server')
    srv_ob.parent = body_ob
    srv_ob.location = (b0x + 1.54 * bay_w, -0.06, y_floor2 + 0.02)

    # 2. Center-right main banquet diners (3-4 diners around banquet table)
    bc = Card()
    # Left seated guest leaning forward toward table
    add_mini_person(bc, -0.34, 0.0, 0.10, yaw=-0.10, coat=robe_ochre, seated=True, lean_fwd=0.08, arms='cup', scale=0.88)
    # Dark-capped standing/half-risen man leaning in behind left guest
    add_mini_person(bc, -0.22, 0.0, -0.14, yaw=0.25, coat=robe_dark, hat='cap', lean_fwd=0.07, arms='gesture', scale=0.90)
    # Right seated diners facing left toward table
    add_mini_person(bc, 0.34, 0.0, 0.08, yaw=pi + 0.12, coat=robe_blue, seated=True, lean_fwd=0.05, arms='cup', scale=0.88)
    add_mini_person(bc, 0.24, 0.0, -0.16, yaw=pi - 0.25, coat=robe_sage, seated=True, scale=0.86)
    banq_ob = bc.export('wine_pavilion_banquet')
    banq_ob.parent = body_ob
    banq_ob.location = (t3x, -0.14, y_floor2 + 0.02)

    return root


# =================================================================================================
# 9. courtyard_east & courtyard_west — 04-02 左右低矮合院瓦顶厢房
# =================================================================================================
def build_courtyard_wing(name, width=2.25, depth=1.22, wall_h=0.86, ridge_h=1.46, ridge_beast_side=1):
    root = group(name)
    c = Card()
    hw, hd = width * 0.5, depth * 0.5
    # Low plaster & timber base walls
    add_box_3d(c, 0.0, 0.0, 0.0, width - 0.16, wall_h, depth - 0.16, wood_dark, wall_warm, plaster)
    # Timber corner posts & eave lintel
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, sx * (hw - 0.10), sz * (hd - 0.10), 0.0, wall_h, 0.032, wood, wood_dark)
    add_box_3d(c, 0.0, wall_h - 0.05, hd - 0.10, width - 0.14, 0.055, 0.055, wood_dark, wood)
    # Steep Song grey-tile pitched roof
    add_tiled_slope(c, -hw - 0.14, hw + 0.14, wall_h - 0.04, hd + 0.16, ridge_h, 0.0, rib_count=15)
    add_tiled_slope(c, -hw - 0.14, hw + 0.14, wall_h - 0.04, -hd - 0.16, ridge_h, 0.0, rib_count=15)
    # Main ridge & ridge beast
    add_box_3d(c, 0.0, ridge_h - 0.01, 0.0, width + 0.30, 0.06, 0.075, tile_dark, tile_dark, tile)
    add_ridge_beast(c, ridge_beast_side * (hw + 0.10), ridge_h + 0.03, 0.0, side=ridge_beast_side)
    # Gable triangles
    for sx in (-1, 1):
        gx = sx * (hw - 0.08)
        c.panel([(gx, wall_h, -hd + 0.08), (gx, wall_h, hd - 0.08), (gx, ridge_h - 0.02, 0.0)], plaster)
    # Low front courtyard veranda balustrade (matching 04-01/04-02 corridor rail)
    for ry in (0.14, 0.34):
        add_pole_3d(c, (-hw + 0.12, ry, hd + 0.14), (hw - 0.12, ry, hd + 0.14), 0.012, wood_light, wood)
    for k in range(9):
        px = -hw + 0.16 + k * (width - 0.32) / 8.0
        add_pole_3d(c, (px, 0.0, hd + 0.14), (px, 0.36, hd + 0.14), 0.010, wood, wood_dark)

    ob = c.export(f'{name}_body')
    make_foldable(ob, root, delay=0.10, flat_height=0.04)
    return root


# =================================================================================================
# 10. gnarled_tree & foreground_shrub — 04-02 苍劲无叶古树与前景疏枝灌木
# =================================================================================================
def build_gnarled_tree():
    root = group('gnarled_tree')
    c = Card()
    rng = Random(4021)

    # Gnarled twisted multi-segment trunk (苍劲扭曲树干)
    trunk_pts = [
        (0.0, 0.0, 0.0),
        (-0.08, 0.55, 0.04),
        (0.06, 1.15, -0.05),
        (-0.10, 1.72, 0.06),
        (0.04, 2.25, 0.0),
    ]
    radii = [0.14, 0.12, 0.10, 0.075, 0.055]
    for i in range(len(trunk_pts) - 1):
        add_pole_3d(c, trunk_pts[i], trunk_pts[i + 1], (radii[i] + radii[i + 1]) * 0.5, bark_col, bark_dark)

    # Primary & secondary spreading bare branches + fine early-spring twig fan + dark ink buds
    boughs = [
        ((0.06, 1.15, -0.05), (0.78, 1.85, 0.25), 0.048),
        ((-0.10, 1.72, 0.06), (-0.86, 2.48, -0.18), 0.044),
        ((0.04, 2.25, 0.0), (0.68, 3.05, -0.22), 0.038),
        ((0.04, 2.25, 0.0), (-0.42, 3.18, 0.24), 0.036),
        ((0.04, 2.25, 0.0), (0.12, 3.35, 0.05), 0.034),
    ]
    for p0, p1, r0 in boughs:
        add_pole_3d(c, p0, p1, r0, bark_col, bark_dark)
        # Sub-twigs radiating upward
        for _ in range(7):
            t = 0.45 + rng.random() * 0.55
            base = (p0[0] + (p1[0] - p0[0]) * t,
                    p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t)
            tip = (base[0] + (rng.random() - 0.5) * 0.85,
                   base[1] + 0.35 + rng.random() * 0.65,
                   base[2] + (rng.random() - 0.5) * 0.55)
            add_pole_3d(c, base, tip, 0.011, twig_col, twig_dark)
            # Subtle early-spring ink bud cluster at twig tip
            if rng.random() < 0.65:
                add_box_3d(c, tip[0], tip[1], tip[2], 0.045, 0.045, 0.035, twig_dark, ink)

    ob = c.export('gnarled_tree_body')
    make_foldable(ob, root, delay=0.14, flat_height=0.04)
    return root


def build_foreground_shrub():
    root = group('foreground_shrub')
    c = Card()
    rng = Random(4022)
    # Low, wide, airy leafless twig fan (h ≈ 0.85..1.12 so it frames pavilion base without blocking 2nd floor!)
    stems = [(-0.22, 0.0, 0.0), (0.0, 0.0, 0.04), (0.20, 0.0, -0.02)]
    for sx, sy, sz in stems:
        for k in range(7):
            ang = -1.15 + k * 0.38 + (rng.random() - 0.5) * 0.16
            h_tip = 0.72 + rng.random() * 0.36
            dx = sin(ang) * (0.48 + rng.random() * 0.28)
            dz = (rng.random() - 0.5) * 0.32
            mid = (sx + dx * 0.48, h_tip * 0.52, sz + dz * 0.48)
            tip = (sx + dx, h_tip, sz + dz)
            add_pole_3d(c, (sx, sy, sz), mid, 0.014, bark_dark, twig_col)
            add_pole_3d(c, mid, tip, 0.008, twig_col, twig_dark)
            # Side fine fork
            fork = (mid[0] + dx * 0.35 + (rng.random() - 0.5) * 0.22,
                    mid[1] + 0.28 + rng.random() * 0.18,
                    mid[2] + (rng.random() - 0.5) * 0.20)
            add_pole_3d(c, mid, fork, 0.007, twig_col, twig_dark)

    ob = c.export('foreground_shrub_body')
    make_foldable(ob, root, delay=0.08, flat_height=0.03)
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
    scene.cycles.samples = 24
    scene.render.resolution_x = 900
    scene.render.resolution_y = 680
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
    cam_data.lens = 42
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

    # Blender coordinates: +X = right, -Y = front (+Z in Three.js), +Z = up (+Y in Three.js)
    views = [
        ('shiqian_cailou', (2.6, -7.2, 3.3), (0.35, 0.0, 2.25)),
        ('wine_pavilion', (2.8, -5.6, 2.35), (0.10, 0.0, 1.55)),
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
    build_shiqian_cailou()
    build_chicken_pole()
    build_thatch_stall()
    build_umbrella_stall()
    build_loaded_cart()
    build_tethered_horse()
    build_foreground_figures()
    build_wine_pavilion()
    build_courtyard_wing('courtyard_east', width=2.25, depth=1.22, wall_h=0.86, ridge_h=1.46, ridge_beast_side=1)
    build_courtyard_wing('courtyard_west', width=2.15, depth=1.18, wall_h=0.84, ridge_h=1.42, ridge_beast_side=-1)
    build_gnarled_tree()
    build_foreground_shrub()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        render_dir = sys.argv[idx + 1]
        render_closeups(render_dir)

    verify_glb(OUT, [
        'shiqian_cailou', 'shiqian_cailou_body', 'wine_banner',
        'chicken_pole', 'chicken_pole_body',
        'thatch_stall', 'thatch_stall_body',
        'umbrella_stall', 'umbrella_stall_body',
        'loaded_cart', 'loaded_cart_body',
        'tethered_horse', 'tethered_horse_body', 'tethered_horse_tail',
        'street_waiter', 'street_waiter_body',
        'adult_child', 'adult_child_body',
        'straw_hat_peddler', 'straw_hat_peddler_body',
        'wine_pavilion', 'wine_pavilion_body', 'wine_pavilion_server', 'wine_pavilion_banquet',
        'courtyard_east', 'courtyard_east_body',
        'courtyard_west', 'courtyard_west_body',
        'gnarled_tree', 'gnarled_tree_body',
        'foreground_shrub', 'foreground_shrub_body',
    ])


if __name__ == '__main__':
    main()
