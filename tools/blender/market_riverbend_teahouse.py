"""Build Chapter 04 Track B (04-03 Bian Riverbend & Moored Fleet + 04-04 Riverside Teahouse & Layered Roofs)
cut-paper assets with Blender in background mode.

Assets exported to public/scenes/04-riverside-market/riverbend_teahouse.glb:
  04-03 Bian Riverbend Fleet & NW Bank:
    - barge_1_mast       : Southmost moored long barge (lattice cabin, 2 roof boatmen, woven grain baskets, long lowered mast)
    - barge_2_small      : Arched reed-mat canopy skiff/barge with 1 seated man in open aft cabin + trailing stern rope
    - barge_3_unloading  : High-sided cargo barge with side timber helm-hut, coiled fender ropes, cleated gangplank & porter
    - barge_4_wide       : Northernmost moored wide-beam barge with plump rounded woven mat canopy
    - barge_5_sculling   : Mid-river moving barge with 5 bow lookouts & 4 leaning stern scullers pushing long sweeps
    - skiff_6_north      : Small low single-canopy skiff moored near north bank
    - nw_cottage_a       : Compact single-story tile waterside cottage
    - nw_cottage_b       : Single-story waterside cottage with front outdoor table & bench
    - nw_cottage_c       : Compact single-story thatch waterside cottage
    - nw_bank_walkers    : Adult carrying parcel & small child walking side-by-side on NW bank

  04-04 Riverside Teahouse & South Foreground Roofs:
    - riverside_teahouse : A-grade double-bay steep grey-tile teahouse, exposed gable truss & plaque,
                           stone-weighted reed-mat front awning, open dais, 5+2 tables/benches, 4 conversing tea guests
    - teahouse_east_annex: Sloped reed-mat shelter with seated vendor, big dark round umbrella, boat-pointing man & 2 passersby
    - hollow_ancient_tree: Massive gnarled twisted corner tree with distinctive dark circular trunk hollow
    - market_street_porter: Carrying-pole porter walking along south edge of main road
    - south_eave_umbrella: Large dark round umbrella peeking above south eaves
    - south_roof_main    : Long grey-tile foreground roof with raised roof dormer/skylight & ridge beasts
    - south_roof_west    : West-mid pitched foreground tile roof with ridge beast
    - south_roof_mid     : Mid-south interlocking gable tile roof
    - south_roof_east    : SE courtyard tile roof with small flat-topped clerestory box
    - south_roof_sw_gable: SW foreground tile roof with exposed triangular timber gable facing south

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_riverbend_teahouse.py
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_riverbend_teahouse.py -- --check --render /path/to/scratch
"""
import sys
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, export_glb, group, hinges, print_line, stroke, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/04-riverside-market/riverbend_teahouse.glb'

# ---- Song-scroll cut-paper color palette ---------------------------------------------------------
rim = 'efdbaf'
ink = '3b2e26'
wood = '684532'
wood_dark = '49362c'
wood_light = '9c7852'
cream = 'ede3c4'
wall_warm = 'dfd0ad'
dais_col = 'd8c8a4'
dais_side = 'b6a27c'
tile = '526064'
tile_dark = '394448'
tile_mid = '6c7b7e'
thatch = 'b59865'
thatch_dark = '896e43'
thatch_light = 'd2b782'
hull_light = 'a6794d'
hull_mid = '8c613b'
hull_dark = '6c4a2e'
hull_deck = '7b5739'
canopy = 'c9b183'
canopy_dark = '9e8357'
bamboo = 'c9a262'
mat_col = 'd8c394'
mat_dark = 'a68d60'
basket_col = 'c6a66b'
basket_dark = '947644'
stone_col = '4f4b46'
stone_dark = '36332f'
bark_col = '634d3d'
bark_dark = '443429'
bark_light = '856c57'
hollow_dark = '241c17'
skin = 'e2b285'
skin_tan = 'cf9a6c'
hair = '352d2f'
hair_edge = '4d4140'
robe_dark = '3f4a52'
robe_blue = '637c82'
robe_ochre = 'b88e5a'
robe_cream = 'dfd3b4'
robe_brown = '7a5842'
umbrella_col = '594a3c'
umbrella_dark = '3f342a'
rope_col = 'b89d6b'


# =================================================================================================
# Shared 3D Cut-Paper Geometry Primitives (ZERO duplicate coplanar faces!)
# =================================================================================================
def add_box_3d(c, cx, y0, cz, sx, sy, sz, col_top, col_side, col_end=None):
    """Axis-aligned 3D box in Three.js coordinates (x, y_up, z_depth)."""
    if col_end is None:
        col_end = col_side
    hx, hz = sx / 2, sz / 2
    y1 = y0 + sy
    c.panel([(cx - hx, y1, cz - hz), (cx + hx, y1, cz - hz), (cx + hx, y1, cz + hz), (cx - hx, y1, cz + hz)], col_top)
    c.panel([(cx - hx, y0, cz + hz), (cx + hx, y0, cz + hz), (cx + hx, y0, cz - hz), (cx - hx, y0, cz - hz)], col_end)
    c.panel([(cx - hx, y0, cz + hz), (cx + hx, y0, cz + hz), (cx + hx, y1, cz + hz), (cx - hx, y1, cz + hz)], col_side)
    c.panel([(cx + hx, y0, cz - hz), (cx - hx, y0, cz - hz), (cx - hx, y1, cz - hz), (cx + hx, y1, cz - hz)], col_side)
    c.panel([(cx - hx, y0, cz - hz), (cx - hx, y0, cz + hz), (cx - hx, y1, cz + hz), (cx - hx, y1, cz - hz)], col_end)
    c.panel([(cx + hx, y0, cz + hz), (cx + hx, y0, cz - hz), (cx + hx, y1, cz - hz), (cx + hx, y1, cz + hz)], col_end)


def add_post(c, x, z, y0, y1, r=0.024, col=wood):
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
    # Top & bottom
    c.panel([(p0[0] - wx, p0[1] + half_h, p0[2] - wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] - wz)], col_top)
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz)], col_side)
    # Sides
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz)], col_side)
    c.panel([(p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p0[0] - wx, p0[1] + half_h, p0[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] + wz)], col_side)
    # End caps so beam never looks hollow
    c.panel([(p0[0] - wx, p0[1] - half_h, p0[2] - wz), (p0[0] + wx, p0[1] - half_h, p0[2] + wz),
             (p0[0] + wx, p0[1] + half_h, p0[2] + wz), (p0[0] - wx, p0[1] + half_h, p0[2] - wz)], col_side)
    c.panel([(p1[0] + wx, p1[1] - half_h, p1[2] + wz), (p1[0] - wx, p1[1] - half_h, p1[2] - wz),
             (p1[0] - wx, p1[1] + half_h, p1[2] - wz), (p1[0] + wx, p1[1] + half_h, p1[2] + wz)], col_side)


def add_umbrella(c, cx, cz, y0=0.0, pole_h=0.92, radius=0.48, dome_h=0.14, segs=12,
                 col_a=umbrella_col, col_b=umbrella_dark):
    """Song-style large dark round umbrella (single-sided panels, no coplanar duplicates)."""
    add_post(c, cx, cz, y0, y0 + pole_h + dome_h * 0.4, 0.018, wood)
    y_rim = y0 + pole_h
    y_top = y0 + pole_h + dome_h
    r_top = radius * 0.08
    c.panel([(cx + r_top * cos(2 * pi * i / segs), y_top, cz + r_top * sin(2 * pi * i / segs))
             for i in range(segs)], col_b)
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        col = col_a if i % 2 == 0 else col_b
        p0 = (cx + radius * cos(a0), y_rim, cz + radius * sin(a0))
        p1 = (cx + radius * cos(a1), y_rim, cz + radius * sin(a1))
        t0 = (cx + r_top * cos(a0), y_top, cz + r_top * sin(a0))
        t1 = (cx + r_top * cos(a1), y_top, cz + r_top * sin(a1))
        c.panel([p0, p1, t1, t0], col)
        # Hanging valance rim skirt
        c.panel([p0, p1, (p1[0], y_rim - 0.036, p1[2]), (p0[0], y_rim - 0.036, p0[2])], ink)


def add_table_and_benches(c, cx, y0, cz, tw=0.46, td=0.34, th=0.28, benches='lr', tea_set=True):
    """Song wooden square/rectangular tea table with long benches."""
    add_box_3d(c, cx, y0 + th - 0.024, cz, tw, 0.026, td, wood_light, wood, wood_dark)
    add_box_3d(c, cx, y0 + th - 0.068, cz, tw - 0.06, 0.044, td - 0.06, wood_dark, wood_dark)
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, cx + sx * (tw * 0.44), cz + sz * (td * 0.42), y0, y0 + th - 0.02, 0.015, wood)
    if tea_set:
        add_box_3d(c, cx - 0.05, y0 + th + 0.002, cz - 0.02, 0.042, 0.065, 0.042, cream, 'c7bda3', '9c927a')
        add_box_3d(c, cx + 0.06, y0 + th + 0.002, cz + 0.04, 0.040, 0.022, 0.040, cream, 'd5ccb2')
        add_box_3d(c, cx - 0.02, y0 + th + 0.002, cz + 0.06, 0.038, 0.022, 0.038, cream, 'd5ccb2')
    if 'l' in benches:
        bx = cx - tw * 0.5 - 0.13
        add_box_3d(c, bx, y0 + 0.155, cz, 0.105, 0.022, td * 0.96, wood_light, wood)
        for sz in (-1, 1):
            add_post(c, bx, cz + sz * td * 0.36, y0, y0 + 0.155, 0.013, wood_dark)
    if 'r' in benches:
        bx = cx + tw * 0.5 + 0.13
        add_box_3d(c, bx, y0 + 0.155, cz, 0.105, 0.022, td * 0.96, wood_light, wood)
        for sz in (-1, 1):
            add_post(c, bx, cz + sz * td * 0.36, y0, y0 + 0.155, 0.013, wood_dark)
    if 'f' in benches:
        bz = cz + td * 0.5 + 0.13
        add_box_3d(c, cx, y0 + 0.155, bz, tw * 0.92, 0.022, 0.105, wood_light, wood)
        for sx in (-1, 1):
            add_post(c, cx + sx * tw * 0.36, bz, y0, y0 + 0.155, 0.013, wood_dark)
    if 'b' in benches:
        bz = cz - td * 0.5 - 0.13
        add_box_3d(c, cx, y0 + 0.155, bz, tw * 0.92, 0.022, 0.105, wood_light, wood)
        for sx in (-1, 1):
            add_post(c, cx + sx * tw * 0.36, bz, y0, y0 + 0.155, 0.013, wood_dark)


def add_mini_person(c, cx, y0, cz, yaw=0.0, coat=robe_blue, trousers='463d38',
                    seated=False, cap=False, lean_fwd=0.0, head_turn=0.0,
                    arms='down', scale=1.0):
    """3D faceted cut-paper Song figure at (cx, y0, cz), local +X forward, rotated by yaw."""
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

    if seated:
        hip_y = 0.175
        box(0.0, hip_y - 0.02, 0.0, 0.11, 0.06, 0.13, coat, coat)
        for sz in (-0.042, 0.042):
            limb((0.02, hip_y, sz), (0.11, hip_y - 0.01, sz), 0.024, trousers)
            limb((0.11, hip_y - 0.01, sz), (0.11, 0.01, sz), 0.021, trousers)
        torso_y0 = hip_y + 0.02
        torso_h = 0.23
    else:
        stride = 0.055 if lean_fwd > 0.04 else 0.022
        limb((-stride, 0.01, -0.040), (0.0, 0.22, -0.040), 0.025, trousers)
        limb((stride, 0.01, 0.040), (0.0, 0.22, 0.040), 0.025, trousers)
        box(-stride + 0.015, 0.0, -0.040, 0.072, 0.025, 0.042, ink, ink)
        box(stride + 0.015, 0.0, 0.040, 0.072, 0.025, 0.042, ink, ink)
        torso_y0 = 0.21
        torso_h = 0.24

    sh_x = lean_fwd
    sh_y = torso_y0 + torso_h
    box(lean_fwd * 0.25, torso_y0, 0.0, 0.11, torso_h * 0.45, 0.14, coat, coat, wood_dark)
    box(lean_fwd * 0.75, torso_y0 + torso_h * 0.40, 0.0, 0.105, torso_h * 0.62, 0.15, coat, coat, coat)

    # Head with optional subtle turn offset
    hx = sh_x + 0.022 + lean_fwd * 0.12
    hy = sh_y + 0.052
    hz = head_turn * 0.025
    box(hx, hy - 0.042, hz, 0.086, 0.090, 0.086, skin, skin, skin)
    if cap:
        # Song scholar/merchant cloth cap (宋式巾帽)
        box(hx, hy + 0.030, hz, 0.098, 0.032, 0.098, hair, hair)
        box(hx - 0.010, hy + 0.056, hz, 0.074, 0.048, 0.074, hair, hair, hair_edge)
    else:
        box(hx - 0.004, hy + 0.026, hz, 0.092, 0.038, 0.092, hair, hair, hair_edge)
        box(hx - 0.026, hy + 0.058, hz, 0.040, 0.028, 0.040, hair, hair)

    # Arms
    if arms == 'point':
        # Right arm extended forward pointing toward riverbend fleet!
        limb((sh_x, sh_y - 0.02, 0.082), (sh_x + 0.24, sh_y + 0.04, 0.03), 0.022, coat)
        box(sh_x + 0.25, sh_y + 0.03, 0.03, 0.038, 0.032, 0.032, skin, skin)
        limb((sh_x, sh_y - 0.02, -0.082), (sh_x + 0.03, sh_y - 0.15, -0.09), 0.021, coat)
    elif arms == 'lean_table':
        # Leaning elbow on table, other hand relaxed
        limb((sh_x, sh_y - 0.02, -0.082), (sh_x + 0.14, sh_y - 0.08, -0.05), 0.022, coat)
        limb((sh_x, sh_y - 0.02, 0.082), (sh_x + 0.08, sh_y - 0.12, 0.06), 0.021, coat)
    elif arms == 'push_oar':
        # Both arms thrust forward gripping long stern sweep
        for sz in (-0.082, 0.082):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.20, sh_y - 0.05, sz * 0.65), 0.023, coat)
            box(sh_x + 0.20, sh_y - 0.06, sz * 0.65, 0.034, 0.034, 0.034, skin, skin)
    elif arms == 'porter':
        # One hand raised steadying shoulder pole, other arm balanced
        limb((sh_x, sh_y - 0.02, 0.082), (sh_x + 0.06, sh_y + 0.05, 0.08), 0.022, coat)
        limb((sh_x, sh_y - 0.02, -0.082), (sh_x + 0.04, sh_y - 0.12, -0.09), 0.021, coat)
    elif arms == 'chat':
        limb((sh_x, sh_y - 0.02, -0.082), (sh_x + 0.12, sh_y - 0.07, -0.02), 0.021, coat)
        limb((sh_x, sh_y - 0.02, 0.082), (sh_x + 0.09, sh_y - 0.09, 0.05), 0.021, coat)
    elif arms == 'carry_bag':
        limb((sh_x, sh_y - 0.02, 0.082), (sh_x + 0.05, sh_y - 0.13, 0.095), 0.021, coat)
        box(sh_x + 0.06, sh_y - 0.22, 0.105, 0.075, 0.11, 0.055, mat_dark, robe_ochre)
        limb((sh_x, sh_y - 0.02, -0.082), (sh_x + 0.03, sh_y - 0.14, -0.085), 0.021, coat)
    else:
        for sz in (-0.082, 0.082):
            limb((sh_x, sh_y - 0.02, sz), (sh_x + 0.03, sh_y - 0.16, sz * 0.92), 0.021, coat)


def add_porter_with_baskets(c, cx, y0, cz, yaw=0.0, coat=robe_ochre, scale=0.95):
    """Standing carrying-pole porter with wooden shoulder pole & twin hanging square baskets."""
    add_mini_person(c, cx, y0, cz, yaw=yaw, coat=coat, lean_fwd=0.05, arms='porter', scale=scale)
    ca, sa = cos(yaw), sin(yaw)

    def xform(lx, ly, lz):
        return (cx + (lx * ca - lz * sa) * scale, y0 + ly * scale, cz + (lx * sa + lz * ca) * scale)

    # Pole oriented along local +X/-X over right shoulder (lz = +0.075)
    p_front = xform(0.46, 0.48, 0.075)
    p_back = xform(-0.46, 0.46, 0.075)
    add_beam_3d(c, p_back, p_front, 0.014 * scale, 0.014 * scale, bamboo, wood)
    for lx, py in ((-0.40, 0.46), (0.40, 0.48)):
        top_pt = xform(lx, py, 0.075)
        b_top = xform(lx, 0.22, 0.075)
        add_beam_3d(c, top_pt, b_top, 0.006 * scale, 0.006 * scale, rope_col, rope_col)
        # Hanging square woven basket (raised slightly to clear sloped gangplanks)
        bc = xform(lx, 0.17, 0.075)
        add_box_3d(c, bc[0], bc[1], bc[2], 0.15 * scale, 0.12 * scale, 0.15 * scale,
                   basket_col, basket_dark, wood)


def add_watertight_hull(c, length, width, hull_h=0.34, bow_h=0.40, stern_h=0.40,
                        deck_y=0.16, bow_taper=0.72, stern_taper=0.74):
    """Build a strictly watertight Song flat-bottomed river barge hull with closed bottom,
    closed bow/stern transoms, deck, gunwales, and dark sheer strake."""
    hl = length / 2
    hw = width / 2
    bx = -hl + min(0.36, length * 0.16)
    sx = hl - min(0.36, length * 0.16)
    bw_top = hw * bow_taper
    sw_top = hw * stern_taper
    bw_bot = hw * (bow_taper * 0.80)
    sw_bot = hw * (stern_taper * 0.80)
    mid_bot = hw * 0.86

    # 1. Watertight bottom keel plate (y = 0.0) & raked bow/stern undersides
    c.panel([(bx, 0.0, mid_bot), (sx, 0.0, mid_bot), (sx, 0.0, -mid_bot), (bx, 0.0, -mid_bot)], hull_dark)
    c.panel([(-hl, 0.10, bw_bot), (bx, 0.0, mid_bot), (bx, 0.0, -mid_bot), (-hl, 0.10, -bw_bot)], hull_dark)
    c.panel([(sx, 0.0, mid_bot), (hl, 0.10, sw_bot), (hl, 0.10, -sw_bot), (sx, 0.0, -mid_bot)], hull_dark)

    # 2. Closed bow & stern transoms (watertight end walls!)
    c.panel([(-hl, 0.10, -bw_bot), (-hl, 0.10, bw_bot), (-hl, bow_h, bw_top), (-hl, bow_h, -bw_top)], hull_dark)
    c.panel([(hl, 0.10, sw_bot), (hl, 0.10, -sw_bot), (hl, stern_h, -sw_top), (hl, stern_h, sw_top)], hull_dark)

    # 3. Main deck & raked fore/aft deck ramps
    c.panel([(bx, deck_y, -hw), (sx, deck_y, -hw), (sx, deck_y, hw), (bx, deck_y, hw)], hull_deck)
    c.panel([(-hl, bow_h, -bw_top), (bx, deck_y, -hw), (bx, deck_y, hw), (-hl, bow_h, bw_top)], hull_light)
    c.panel([(sx, deck_y, -hw), (hl, stern_h, -sw_top), (hl, stern_h, sw_top), (sx, deck_y, hw)], hull_light)

    # 4. Hull side planks & bow/stern cheeks
    for s in (-1, 1):
        c.panel([(bx, 0.0, s * mid_bot), (sx, 0.0, s * mid_bot),
                 (sx, hull_h, s * hw), (bx, hull_h, s * hw)], hull_light)
        # Raised sheer strake (proud by 0.012 so zero z-fighting!)
        c.panel([(bx, hull_h * 0.72, s * (hw + 0.012)), (sx, hull_h * 0.72, s * (hw + 0.012)),
                 (sx, hull_h * 0.88, s * (hw + 0.012)), (bx, hull_h * 0.88, s * (hw + 0.012))], hull_dark)
        # Bow cheek
        c.panel([(-hl, bow_h, s * bw_top), (bx, hull_h, s * hw),
                 (bx, 0.0, s * mid_bot), (-hl, 0.10, s * bw_bot)], hull_mid)
        # Stern cheek
        c.panel([(sx, hull_h, s * hw), (hl, stern_h, s * sw_top),
                 (hl, 0.10, s * sw_bot), (sx, 0.0, s * mid_bot)], hull_mid)


def add_arched_canopy(c, x0, x1, hw, y_base, y_top, ribs=5, close_front=True, close_back=True,
                      col_a=canopy, col_b=canopy_dark):
    """Segmented woven reed-mat arched boat canopy with external bamboo ribs."""
    h = y_top - y_base
    arch = [
        (-hw, y_base),
        (-hw * 0.84, y_base + h * 0.56),
        (-hw * 0.42, y_base + h * 0.94),
        (hw * 0.42, y_base + h * 0.94),
        (hw * 0.84, y_base + h * 0.56),
        (hw, y_base),
    ]
    for i in range(len(arch) - 1):
        z0, ya = arch[i]
        z1, yb = arch[i + 1]
        c.panel([(x0, ya, z0), (x1, ya, z0), (x1, yb, z1), (x0, yb, z1)], col_a if i % 2 == 0 else col_b)
    # External bamboo rib hoops (offset outward by 0.012)
    for k in range(ribs):
        rx = x0 + 0.08 + k * (x1 - x0 - 0.16) / max(1, ribs - 1)
        for i in range(len(arch) - 1):
            z0, ya = arch[i]
            z1, yb = arch[i + 1]
            c.panel([(rx - 0.015, ya + 0.012, z0 * 1.015), (rx + 0.015, ya + 0.012, z0 * 1.015),
                     (rx + 0.015, yb + 0.012, z1 * 1.015), (rx - 0.015, yb + 0.012, z1 * 1.015)], wood_dark)
    if close_front:
        c.panel([(x0, y, z) for z, y in arch], hull_dark)
    if close_back:
        c.panel([(x1, y, z) for z, y in arch[::-1]], hull_dark)


def add_woven_basket(c, cx, y0, cz, r=0.17, h=0.22):
    """Plump rounded woven grain basket (圆鼓大粮篓) built from an octagonal barrel."""
    segs = 8
    y_mid = y0 + h * 0.52
    y_top = y0 + h
    r_bot = r * 0.78
    r_mid = r * 1.06
    r_top = r * 0.84
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        col = basket_col if i % 2 == 0 else basket_dark
        b0 = (cx + r_bot * cos(a0), y0, cz + r_bot * sin(a0))
        b1 = (cx + r_bot * cos(a1), y0, cz + r_bot * sin(a1))
        m0 = (cx + r_mid * cos(a0), y_mid, cz + r_mid * sin(a0))
        m1 = (cx + r_mid * cos(a1), y_mid, cz + r_mid * sin(a1))
        t0 = (cx + r_top * cos(a0), y_top, cz + r_top * sin(a0))
        t1 = (cx + r_top * cos(a1), y_top, cz + r_top * sin(a1))
        c.panel([b0, b1, m1, m0], col)
        c.panel([m0, m1, t1, t0], basket_dark if i % 2 == 0 else basket_col)
    # Domed lid/grain top
    c.panel([(cx + r_top * cos(2 * pi * i / segs), y_top, cz + r_top * sin(2 * pi * i / segs))
             for i in range(segs)], mat_col)


def build_roof_pair(h, name_prefix, width, ridge_h, run, drop, style='tile', cx=0, cz=0,
                    yaw=0, delay=0.25):
    """Ridge-centered cut-paper roof pair meeting cleanly at ridge."""
    length = hypot(run, drop)
    slope = atan2(drop, run)
    straw = style == 'straw'
    rng = Random(int(abs(width * 137 + ridge_h * 91 + cx * 31) + (1 if straw else 2)))

    for sign in (-1, 1):
        c = Card()
        left = -width * 0.5
        shape = [(left, 0), (width * 0.5, 0), (width * 0.5, length), (left, length)]
        c.profile(shape, thatch if straw else tile, 0.020)
        first = len(c.vertices)
        if straw:
            count = max(8, round(width / 0.09))
            step = width / count
            for i in range(count):
                u = left + (i + 0.5) * step
                print_line(c, (u, 0.02), (u + rng.uniform(-0.014, 0.014), length - 0.02),
                           0.024, rng.choice([thatch_dark, thatch_light]), 0.015)
            print_line(c, (left, 0.04), (width * 0.5, 0.04), 0.044, wood_dark, 0.017)
        else:
            count = max(10, round(width / 0.11))
            step = width / count
            for i in range(count + 1):
                u = left + i * step
                print_line(c, (u, 0.01), (u, length - 0.01), 0.016, tile_dark, 0.015)
            for j in range(1, 6):
                v = j * length / 6
                print_line(c, (left, v), (width * 0.5, v), 0.012, tile_mid, 0.014)
            print_line(c, (left, 0.032), (width * 0.5, 0.032), 0.052, tile_dark, 0.018)
            print_line(c, (left, length - 0.024), (width * 0.5, length - 0.024), 0.026, ink, 0.017)
        if sign > 0:
            for i in range(first, len(c.vertices)):
                x, y, z = c.vertices[i]
                c.vertices[i] = (x, -y, z)
        h(c, f'{name_prefix}_{"front" if sign > 0 else "back"}', cx, cz, yaw, ridge_h, slope, sign, delay)


def add_pitched_roof_3d(c, cx, cz, width, depth, eave_y, peak_h, axis='x', style='tile',
                        ridge_beasts=False, dormer=False, clerestory=False):
    """Static 3D pitched roof directly inside Card c (for foreground roofs & compact cottages)."""
    hw, hd = width / 2, depth / 2
    ridge_y = eave_y + peak_h
    col_base = thatch if style == 'straw' else tile
    col_rib = thatch_dark if style == 'straw' else tile_dark
    col_hi = thatch_light if style == 'straw' else tile_mid

    if axis == 'x':
        # Ridge runs along X, slopes fall to -Z and +Z
        for sz in (-1, 1):
            p0 = (cx - hw, ridge_y, cz)
            p1 = (cx + hw, ridge_y, cz)
            p2 = (cx + hw, eave_y, cz + sz * hd)
            p3 = (cx - hw, eave_y, cz + sz * hd)
            c.panel([p0, p1, p2, p3] if sz > 0 else [p1, p0, p3, p2], col_base)
            # Tile / thatch ribs proud by 0.016 in +Y
            count = max(8, round(width / 0.14))
            for i in range(count + 1):
                rx = cx - hw + i * width / count
                add_beam_3d(c, (rx, ridge_y + 0.012, cz), (rx, eave_y + 0.012, cz + sz * hd),
                            0.008, 0.008, col_rib, col_rib)
            # Mid horizontal course line
            add_beam_3d(c, (cx - hw, (ridge_y + eave_y) * 0.5 + 0.012, cz + sz * hd * 0.5),
                        (cx + hw, (ridge_y + eave_y) * 0.5 + 0.012, cz + sz * hd * 0.5),
                        0.007, 0.007, col_hi, col_hi)
        # Main ridge beam
        add_beam_3d(c, (cx - hw - 0.03, ridge_y + 0.025, cz), (cx + hw + 0.03, ridge_y + 0.025, cz),
                    0.026, 0.030, col_rib, ink)
        if ridge_beasts:
            for sx in (-1, 1):
                add_box_3d(c, cx + sx * (hw - 0.02), ridge_y + 0.04, cz, 0.06, 0.13, 0.05,
                           ink, tile_dark, ink)
        if dormer:
            # Prominent raised roof dormer/skylight (屋面小天窗) on south (+Z) slope!
            dx = cx + width * 0.18
            dz = cz + hd * 0.44
            dy = eave_y + peak_h * 0.56
            add_box_3d(c, dx, dy - 0.04, dz, 0.44, 0.20, 0.34, wood_light, wall_warm, wood)
            # Dark skylight opening facing south
            add_box_3d(c, dx, dy + 0.01, dz + 0.17, 0.30, 0.11, 0.025, ink, ink, ink)
            # Mini pitched tile roof cap over dormer
            add_box_3d(c, dx, dy + 0.16, dz, 0.52, 0.055, 0.42, tile_dark, tile, ink)
            add_beam_3d(c, (dx - 0.27, dy + 0.22, dz), (dx + 0.27, dy + 0.22, dz), 0.02, 0.02, ink, ink)
        if clerestory:
            # Small flat-topped clerestory box (方盒小气楼) on roof ridge
            add_box_3d(c, cx - width * 0.12, ridge_y - 0.06, cz, 0.56, 0.16, 0.38,
                       dais_col, wall_warm, wood)
            add_box_3d(c, cx - width * 0.12, ridge_y + 0.10, cz, 0.62, 0.03, 0.44,
                       wood_dark, wood, ink)
    else:
        # Ridge runs along Z, slopes fall to -X and +X (front gable faces +Z!)
        for sx in (-1, 1):
            p0 = (cx, ridge_y, cz - hd)
            p1 = (cx, ridge_y, cz + hd)
            p2 = (cx + sx * hw, eave_y, cz + hd)
            p3 = (cx + sx * hw, eave_y, cz - hd)
            c.panel([p0, p1, p2, p3] if sx < 0 else [p1, p0, p3, p2], col_base)
            count = max(8, round(depth / 0.14))
            for i in range(count + 1):
                rz = cz - hd + i * depth / count
                add_beam_3d(c, (cx, ridge_y + 0.012, rz), (cx + sx * hw, eave_y + 0.012, rz),
                            0.008, 0.008, col_rib, col_rib)
        add_beam_3d(c, (cx, ridge_y + 0.025, cz - hd - 0.03), (cx, ridge_y + 0.025, cz + hd + 0.03),
                    0.026, 0.030, col_rib, ink)
        if ridge_beasts:
            for sz in (-1, 1):
                add_box_3d(c, cx, ridge_y + 0.04, cz + sz * (hd - 0.02), 0.05, 0.13, 0.06,
                           ink, tile_dark, ink)


# =================================================================================================
# 04-03 BIAN RIVERBEND FLEET (6 DISTINCT BOATS + NW BANK COTTAGES & WALKERS)
# =================================================================================================
def build_barge_1_mast():
    """Southmost moored long barge: lattice-window cabin, bow pole + mooring rope,
    2 boatmen sitting & chatting on front roof, plump woven grain baskets on rear roof,
    long horizontal lowered wooden mast extending east past stern."""
    root = group('barge_1_mast')
    c = Card()
    L, W = 3.40, 0.88
    hl, hw = L / 2, W / 2
    add_watertight_hull(c, L, W, hull_h=0.36, bow_h=0.44, stern_h=0.42, deck_y=0.16)

    # Long lattice-window wooden cabin (local x in [-1.05, +0.92])
    cx0, cx1 = -1.05, 0.92
    cw = hw * 0.86
    cab_y0, cab_y1 = 0.34, 0.78
    add_box_3d(c, (cx0 + cx1) * 0.5, cab_y0, 0.0, cx1 - cx0, cab_y1 - cab_y0, cw * 2,
               wood_light, wood, hull_dark)
    # Lattice windows along both sides (proud by 0.014)
    for sz in (-1, 1):
        wz = sz * (cw + 0.014)
        for k in range(5):
            wx = cx0 + 0.22 + k * 0.38
            add_box_3d(c, wx, cab_y0 + 0.08, wz, 0.24, 0.26, 0.016, wood_dark, cream, wood_dark)
            # Lattice crossbars
            add_box_3d(c, wx, cab_y0 + 0.20, wz + sz * 0.008, 0.24, 0.022, 0.012, wood_dark, wood_dark)
            add_box_3d(c, wx, cab_y0 + 0.08, wz + sz * 0.008, 0.022, 0.26, 0.012, wood_dark, wood_dark)

    # Low gently arched cabin roof deck (flat enough for boatmen & grain baskets)
    add_arched_canopy(c, cx0 - 0.04, cx1 + 0.04, cw * 1.06, cab_y1, cab_y1 + 0.16,
                      ribs=6, close_front=True, close_back=True, col_a=canopy, col_b=canopy_dark)

    # Open stern shelter canopy (local x in [+0.95, +1.52])
    for sx in (1.00, 1.48):
        for sz in (-cw * 0.85, cw * 0.85):
            add_post(c, sx, sz, 0.32, 0.72, 0.018, wood)
    add_arched_canopy(c, 0.94, 1.54, cw * 0.92, 0.70, 0.86, ribs=3, close_front=False, close_back=False)

    # 2 boatmen sitting & chatting on front cabin roof (local x ≈ -0.68 & -0.44, y = cab_y1 + 0.14)
    roof_y = cab_y1 + 0.13
    add_mini_person(c, -0.72, roof_y, -0.06, yaw=0.25, coat=robe_cream, seated=True, arms='chat', scale=0.86)
    add_mini_person(c, -0.44, roof_y, 0.08, yaw=pi - 0.30, coat=robe_ochre, seated=True, arms='chat', scale=0.86)

    # 3 plump woven grain baskets (圆鼓大粮篓) piled on rear cabin roof
    add_woven_basket(c, 0.16, roof_y, -0.08, r=0.17, h=0.23)
    add_woven_basket(c, 0.48, roof_y, 0.06, r=0.18, h=0.24)
    add_woven_basket(c, 0.74, roof_y, -0.05, r=0.15, h=0.20)

    # Long horizontal lowered wooden mast (放倒木桅杆) resting on roof & extending east past stern!
    add_beam_3d(c, (-0.30, roof_y + 0.18, -0.14), (2.42, roof_y + 0.14, -0.10),
                0.024, 0.024, wood_light, wood)
    # Mast cross-yard & resting crutch
    add_post(c, 1.32, -0.12, 0.34, roof_y + 0.15, 0.018, wood_dark)

    # Bow mooring pole & rope extending WSW toward shore
    add_beam_3d(c, (-hl + 0.10, 0.42, 0.08), (-hl - 0.62, 0.36, 0.32), 0.018, 0.018, wood, wood_dark)
    add_beam_3d(c, (-hl + 0.06, 0.40, 0.16), (-hl - 0.56, 0.08, 0.58), 0.008, 0.008, rope_col, rope_col)

    ob = c.export('barge_1_mast_body')
    ob.parent = root
    return root


def build_barge_2_small():
    """Tucked just north of barge 1: arched reed-mat canopy skiff/barge with 1 seated man
    inside open aft (+X) cabin + trailing stern rope."""
    root = group('barge_2_small')
    c = Card()
    L, W = 2.15, 0.72
    hl, hw = L / 2, W / 2
    add_watertight_hull(c, L, W, hull_h=0.30, bow_h=0.36, stern_h=0.36, deck_y=0.14)

    # Arched reed-mat canopy open at aft (+X) end so seated man is clearly visible!
    add_arched_canopy(c, -0.58, 0.56, hw * 0.90, 0.30, 0.76, ribs=4,
                      close_front=True, close_back=False, col_a=mat_col, col_b=mat_dark)
    # 1 seated man inside open aft cabin facing +X
    add_mini_person(c, 0.48, 0.15, 0.0, yaw=0.15, coat=robe_dark, seated=True, arms='down', scale=0.84)

    # Trailing stern mooring/anchor rope extending east (+X) into water
    add_beam_3d(c, (hl - 0.06, 0.32, 0.05), (hl + 0.82, 0.04, 0.18), 0.008, 0.008, rope_col, rope_col)

    ob = c.export('barge_2_small_body')
    ob.parent = root
    return root


def build_barge_3_unloading():
    """Mid-cove cargo barge: high-sided hull, side timber helm-hut (侧出舵棚), coiled fender ropes,
    slanted cleated wooden gangplank accurately connecting port gunwale to sloped west bank,
    and 1 carrying-pole porter walking ashore with feet flush on the plank!"""
    root = group('barge_3_unloading')
    c = Card()
    L, W = 2.95, 0.96
    hl, hw = L / 2, W / 2
    add_watertight_hull(c, L, W, hull_h=0.42, bow_h=0.50, stern_h=0.48, deck_y=0.18)

    # Main high arched woven cargo canopy
    add_arched_canopy(c, -0.82, 0.62, hw * 0.92, 0.42, 0.96, ribs=5,
                      close_front=True, close_back=True, col_a=canopy, col_b=canopy_dark)

    # Distinctive side timber helm-hut (侧出舵棚) projecting on starboard/north (-Z) side
    hx0, hx1 = 0.05, 0.96
    hz_in, hz_out = -hw * 0.55, -hw * 1.12
    add_box_3d(c, (hx0 + hx1) * 0.5, 0.44, (hz_in + hz_out) * 0.5,
               hx1 - hx0, 0.44, abs(hz_out - hz_in), wood_light, wood, wood_dark)
    # Sloped pitched roof over side helm-hut
    add_pitched_roof_3d(c, (hx0 + hx1) * 0.5, (hz_in + hz_out) * 0.5,
                        (hx1 - hx0) + 0.16, abs(hz_out - hz_in) + 0.18,
                        eave_y=0.86, peak_h=0.22, axis='x', style='straw')
    # Support brackets under overhanging helm-hut
    for bx in (hx0 + 0.10, hx1 - 0.10):
        add_beam_3d(c, (bx, 0.24, -hw * 0.96), (bx, 0.44, hz_out + 0.06), 0.020, 0.020, wood_dark, wood)

    # Coiled fender ropes & woven cushions hung along port (+Z) outer hull
    for rx in (-0.32, -0.02, 0.28, 0.56):
        add_box_3d(c, rx, 0.24, hw + 0.032, 0.16, 0.13, 0.048, rope_col, mat_dark, wood_dark)
        add_box_3d(c, rx, 0.27, hw + 0.054, 0.08, 0.07, 0.016, hull_dark, hull_dark)

    # Long pole extending east (+X) from starboard side
    add_beam_3d(c, (0.40, 0.56, -0.18), (hl + 0.95, 0.42, -0.04), 0.016, 0.016, bamboo, wood)

    # ---- Slanted Cleated Wooden Gangplank (port gunwale -> west shore landing) ----
    # Exact local coordinates calculated against terrain.js southBank(x) for placement (-109.6, -5.10, yaw=-0.30):
    # Gunwale end: (-0.65, 0.42, +0.46) -> world (-110.36, -4.85) right at port gunwale
    # Shore end:   (-1.35, 0.02, +1.72) -> world (-111.40, -3.86) solidly on dry bank (+0.79 inside land)
    p_ship = (-0.65, 0.42, 0.46)
    p_land = (-1.35, 0.02, 1.72)
    add_beam_3d(c, p_ship, p_land, 0.145, 0.022, wood_light, wood)
    # Transverse anti-slip cleats (防滑横档) along top of gangplank
    dx, dy, dz = p_land[0] - p_ship[0], p_land[1] - p_ship[1], p_land[2] - p_ship[2]
    hl_p = hypot(dx, dz)
    nx, nz = -dz / hl_p, dx / hl_p  # perpendicular across plank width
    for k in range(1, 10):
        t = k / 10.0
        px = p_ship[0] + dx * t
        py = p_ship[1] + dy * t + 0.026
        pz = p_ship[2] + dz * t
        add_beam_3d(c, (px - nx * 0.13, py, pz - nz * 0.13),
                    (px + nx * 0.13, py, pz + nz * 0.13), 0.012, 0.010, wood_dark, wood_dark)

    # Carrying-pole porter walking ashore at t = 0.62, feet strictly flush on plank top!
    tp = 0.62
    px = p_ship[0] + dx * tp
    py = p_ship[1] + dy * tp + 0.022
    pz = p_ship[2] + dz * tp
    plank_yaw = atan2(dz, dx)  # faces toward p_land
    add_porter_with_baskets(c, px, py, pz, yaw=plank_yaw, coat=robe_cream, scale=0.88)

    ob = c.export('barge_3_unloading_body')
    ob.parent = root
    return root


def build_barge_4_wide():
    """Northernmost moored wide-beam barge with plump rounded woven mat canopy."""
    root = group('barge_4_wide')
    c = Card()
    L, W = 2.08, 1.08
    hl, hw = L / 2, W / 2
    add_watertight_hull(c, L, W, hull_h=0.38, bow_h=0.44, stern_h=0.44, deck_y=0.18,
                        bow_taper=0.78, stern_taper=0.78)
    # Plump high rounded woven mat canopy filling the wide beam
    add_arched_canopy(c, -0.68, 0.68, hw * 0.96, 0.36, 1.06, ribs=5,
                      close_front=True, close_back=True, col_a=canopy, col_b=canopy_dark)
    # Small protruding bowspar / mooring post
    add_beam_3d(c, (-hl + 0.08, 0.42, 0.0), (-hl - 0.36, 0.58, 0.0), 0.016, 0.016, wood, wood_dark)

    ob = c.export('barge_4_wide_body')
    ob.parent = root
    return root


def build_barge_5_sculling():
    """Mid-river moving barge heading NW (-X): arched cargo canopy with bundled cargo,
    5 bow lookouts clustered on bow platform, and 4 leaning stern scullers pushing long sweeps."""
    root = group('barge_5_sculling')
    c = Card()
    L, W = 2.86, 0.96
    hl, hw = L / 2, W / 2
    add_watertight_hull(c, L, W, hull_h=0.36, bow_h=0.46, stern_h=0.42, deck_y=0.16)

    # Arched cargo canopy midship + rolled mats & cargo bundles on top
    add_arched_canopy(c, -0.66, 0.56, hw * 0.92, 0.36, 0.90, ribs=5,
                      close_front=True, close_back=True, col_a=canopy, col_b=canopy_dark)
    add_box_3d(c, -0.18, 0.88, -0.06, 0.52, 0.14, 0.34, mat_col, mat_dark, wood_dark)
    add_box_3d(c, 0.24, 0.87, 0.08, 0.42, 0.13, 0.30, basket_col, basket_dark, wood_dark)

    # Raised bow platform (local x in [-1.25, -0.72]) with 5 bow lookouts clustered tightly looking -X
    add_box_3d(c, -0.96, 0.34, 0.0, 0.48, 0.08, hw * 1.56, hull_light, hull_dark)
    bow_y = 0.42
    for bx, bz, coat in [
        (-1.08, -0.16, robe_cream),
        (-1.05, 0.02, robe_blue),
        (-1.04, 0.18, robe_ochre),
        (-0.88, -0.10, robe_dark),
        (-0.86, 0.12, robe_brown),
    ]:
        add_mini_person(c, bx, bow_y, bz, yaw=pi, coat=coat, lean_fwd=0.04, arms='down', scale=0.82)

    # Separate stern scullers + long sweeps pivot for subtle sculling sway in JS!
    ob = c.export('barge_5_sculling_hull')
    ob.parent = root

    sc = Card()
    stern_y = 0.26
    # 4 leaning stern scullers pushing forward-left (-X) on two long stern sweeps
    for sx, sz, coat in [
        (0.76, -0.22, robe_cream),
        (0.96, -0.16, robe_ochre),
        (0.80, 0.18, robe_blue),
        (1.02, 0.22, robe_brown),
    ]:
        add_mini_person(sc, sx, stern_y, sz, yaw=pi, coat=coat, lean_fwd=0.11, arms='push_oar', scale=0.84)
    # Two long wooden sweeps extending aft into the river
    add_beam_3d(sc, (0.62, stern_y + 0.38, -0.18), (hl + 0.92, 0.02, -0.34), 0.018, 0.018, wood_light, wood)
    add_beam_3d(sc, (0.66, stern_y + 0.38, 0.20), (hl + 0.96, 0.02, 0.32), 0.018, 0.018, wood_light, wood)

    sc_ob = sc.export('barge_5_sculling_crew')
    sc_ob.parent = root
    return root


def build_skiff_6_north():
    """Small low single-canopy skiff moored near the top north bank."""
    root = group('skiff_6_north')
    c = Card()
    L, W = 1.56, 0.52
    add_watertight_hull(c, L, W, hull_h=0.22, bow_h=0.28, stern_h=0.28, deck_y=0.10)
    add_arched_canopy(c, -0.36, 0.36, W * 0.44, 0.22, 0.54, ribs=3,
                      close_front=True, close_back=True, col_a=mat_col, col_b=mat_dark)
    ob = c.export('skiff_6_north_body')
    ob.parent = root
    return root


def build_nw_cottages_and_walkers():
    """3 compact single-story waterside cottages along the NW bank + 2 bank pedestrians."""
    # Cottage A: compact tile cottage
    ra = group('nw_cottage_a')
    ca = Card()
    add_box_3d(ca, 0.0, 0.0, 0.0, 1.38, 0.68, 0.86, wall_warm, cream, wall_warm)
    add_box_3d(ca, 0.0, 0.0, 0.43, 0.32, 0.46, 0.03, wood_dark, wood)  # doorway
    add_pitched_roof_3d(ca, 0.0, 0.0, 1.56, 1.06, eave_y=0.66, peak_h=0.38, axis='x', style='tile')
    oba = ca.export('nw_cottage_a_body')
    oba.parent = ra
    oba['hinge'] = True
    oba['foldAngle'] = pi / 2
    oba['flatHeight'] = 0.035

    # Cottage B: tile cottage with outdoor table & bench under front eave
    rb = group('nw_cottage_b')
    cb = Card()
    add_box_3d(cb, 0.0, 0.0, 0.0, 1.52, 0.72, 0.90, wall_warm, cream, wall_warm)
    add_box_3d(cb, -0.22, 0.0, 0.45, 0.34, 0.48, 0.03, wood_dark, wood)
    add_pitched_roof_3d(cb, 0.0, 0.0, 1.70, 1.12, eave_y=0.70, peak_h=0.40, axis='x', style='tile')
    # Outdoor table & benches right in front (+Z)
    add_table_and_benches(cb, 0.36, 0.0, 0.72, tw=0.38, td=0.28, th=0.24, benches='lr', tea_set=False)
    obb = cb.export('nw_cottage_b_body')
    obb.parent = rb
    obb['hinge'] = True
    obb['foldAngle'] = pi / 2
    obb['flatHeight'] = 0.035

    # Cottage C: thatch waterside cottage
    rc = group('nw_cottage_c')
    cc = Card()
    add_box_3d(cc, 0.0, 0.0, 0.0, 1.32, 0.64, 0.82, wall_warm, cream, wall_warm)
    add_pitched_roof_3d(cc, 0.0, 0.0, 1.52, 1.04, eave_y=0.62, peak_h=0.38, axis='x', style='straw')
    obc = cc.export('nw_cottage_c_body')
    obc.parent = rc
    obc['hinge'] = True
    obc['foldAngle'] = pi / 2
    obc['flatHeight'] = 0.035

    # 2 bank pedestrians (adult carrying parcel + small child) near gangplank landing
    rw = group('nw_bank_walkers')
    cw = Card()
    add_mini_person(cw, 0.0, 0.0, 0.0, yaw=0.0, coat=robe_blue, arms='carry_bag', scale=0.88)
    add_mini_person(cw, -0.24, 0.0, 0.14, yaw=0.12, coat=robe_ochre, arms='down', scale=0.60)
    obw = cw.export('nw_bank_walkers_body')
    obw.parent = rw
    return ra, rb, rc, rw


# =================================================================================================
# 04-04 RIVERSIDE TEAHOUSE & SOUTH FOREGROUND ROOFS
# =================================================================================================
def build_riverside_teahouse():
    """A-grade 04-04 沿河茶肆:
    - Double-bay steep grey-tile roof (front gable facing south +Z with exposed timber truss & horizontal plaque;
      rear bay steep tile roof behind it toward the river)
    - Low sloped stone-weighted reed-mat front awning (压石苇席前棚 with dark ballast stones on top!)
    - Completely open ground floor on a low pale dais
    - 5 square tables + long benches inside + 2 extra outdoor tables/benches on west (-X) edge
    - 4 seated/conversing tea guests (3 at left-front table, 1 leaning & turning head at right-front table)
    """
    root = group('riverside_teahouse')
    h = hinges(root, 'riverside_teahouse_')

    c = Card()
    dais_y = 0.12
    # Main pale-stone dais (台基) spanning interior + front awning + west outdoor edge
    add_box_3d(c, -0.18, 0.0, 0.30, 3.44, dais_y, 2.08, dais_col, dais_side, wood_dark)

    # Structural timber posts (completely open ground floor — NO solid walls!)
    eave_h = 1.12
    # Main hall posts (4x2 bay grid: x in [-1.10, -0.36, +0.36, +1.10], z in [-0.46, +0.44])
    for px in (-1.10, -0.36, 0.36, 1.10):
        for pz in (-0.46, 0.44):
            add_post(c, px, pz, dais_y, eave_h, 0.030, wood)
    # Rear second-bay posts (z = -1.24)
    for px in (-1.05, 0.0, 1.05):
        add_post(c, px, -1.24, 0.0, eave_h - 0.06, 0.028, wood_dark)
    # Low decorative wooden balustrade railing on far west edge only (like original crop left side)
    add_box_3d(c, -1.10, dais_y + 0.12, 0.0, 0.032, 0.38, 0.86, wood_dark, wood, wood_dark)

    # ---- Front Gable Exposed Timber Truss & Horizontal Plaque (facing South +Z at z = +0.44) ----
    gz = 0.44
    peak_h = 0.72
    # Main tie-beam across front gable
    add_beam_3d(c, (-1.18, eave_h, gz), (1.18, eave_h, gz), 0.032, 0.042, wood, wood_dark)
    # Gable triangle plaster backdrop recessed slightly behind truss (z = gz - 0.02)
    c.panel([(-1.12, eave_h, gz - 0.02), (1.12, eave_h, gz - 0.02), (0.0, eave_h + peak_h, gz - 0.02)], wall_warm)
    # Exposed collar beam, king-post, queen-posts & verge rafters
    col_y = eave_h + peak_h * 0.46
    add_beam_3d(c, (-0.64, col_y, gz + 0.01), (0.64, col_y, gz + 0.01), 0.024, 0.030, wood, wood_dark)
    add_post(c, 0.0, gz + 0.01, eave_h + 0.02, eave_h + peak_h - 0.02, 0.026, wood_dark)
    for qx in (-0.54, 0.54):
        add_post(c, qx, gz + 0.01, eave_h + 0.02, col_y, 0.022, wood)
    add_beam_3d(c, (-1.22, eave_h - 0.04, gz + 0.01), (0.0, eave_h + peak_h + 0.04, gz + 0.01), 0.026, 0.026, wood_dark)
    add_beam_3d(c, (1.22, eave_h - 0.04, gz + 0.01), (0.0, eave_h + peak_h + 0.04, gz + 0.01), 0.026, 0.026, wood_dark)
    # Narrow horizontal plaque (横匾) below front gable beam
    add_box_3d(c, 0.0, eave_h - 0.19, gz + 0.045, 0.96, 0.16, 0.028, wood_dark, cream, wood_dark)
    add_box_3d(c, 0.0, eave_h - 0.12, gz + 0.062, 0.62, 0.022, 0.010, ink, ink, ink)

    # Rear gable backdrop (z = -0.46)
    c.panel([(1.12, eave_h, -0.46), (-1.12, eave_h, -0.46), (0.0, eave_h + peak_h, -0.46)], wall_warm)

    # ---- Stone-Weighted Reed-Mat Front Awning (压石苇席前棚) ----
    # Slopes forward from (z = +0.44, y = 1.04) down to (z = +1.30, y = 0.86) for bright guest visibility
    aw_x0, aw_x1 = -1.24, 1.24
    aw_z0, aw_z1 = 0.42, 1.30
    aw_y0, aw_y1 = 1.04, 0.86
    # Slender front wooden support posts
    for px in (-1.16, -0.38, 0.38, 1.16):
        add_post(c, px, aw_z1 - 0.05, dais_y, aw_y1 + 0.02, 0.020, wood)
    add_beam_3d(c, (aw_x0, aw_y1, aw_z1 - 0.05), (aw_x1, aw_y1, aw_z1 - 0.05), 0.020, 0.024, wood, wood_dark)
    # Reed-mat sloping canopy sheet (single-sided panel + woven bamboo strips)
    c.panel([(aw_x0, aw_y0, aw_z0), (aw_x1, aw_y0, aw_z0), (aw_x1, aw_y1, aw_z1), (aw_x0, aw_y1, aw_z1)], mat_col)
    for k in range(14):
        rx = aw_x0 + 0.06 + k * (aw_x1 - aw_x0 - 0.12) / 13
        add_beam_3d(c, (rx, aw_y0 + 0.010, aw_z0), (rx, aw_y1 + 0.010, aw_z1), 0.008, 0.007, mat_dark, mat_dark)
    for frac in (0.28, 0.62, 0.92):
        rz = aw_z0 + (aw_z1 - aw_z0) * frac
        ry = aw_y0 + (aw_y1 - aw_y0) * frac + 0.012
        add_beam_3d(c, (aw_x0, ry, rz), (aw_x1, ry, rz), 0.009, 0.009, bamboo, wood)

    # 6 Dark Ballast Stones (防风压石) visibly weighting down the reed-mat awning!
    for sx, frac, sw, sh, sd in [
        (-0.88, 0.56, 0.15, 0.065, 0.12),
        (-0.34, 0.42, 0.17, 0.072, 0.13),
        (0.14, 0.60, 0.14, 0.062, 0.11),
        (0.56, 0.38, 0.18, 0.075, 0.13),
        (0.92, 0.58, 0.15, 0.064, 0.12),
        (-0.62, 0.72, 0.13, 0.058, 0.10),
    ]:
        sz = aw_z0 + (aw_z1 - aw_z0) * frac
        sy = aw_y0 + (aw_y1 - aw_y0) * frac + 0.005
        add_box_3d(c, sx, sy, sz, sw, sh, sd, stone_col, stone_dark, ink)

    # ---- 5 Interior Square Tables + Benches & 2 Extra West-Edge Outdoor Tables ----
    # Front-left table (x = -0.56, z = 0.78) — 3 conversing tea guests!
    add_table_and_benches(c, -0.56, dais_y, 0.78, tw=0.44, td=0.34, th=0.28, benches='lr', tea_set=True)
    # 2 guests on left side facing right (+X)
    add_mini_person(c, -0.92, dais_y, 0.70, yaw=0.08, coat=robe_dark, seated=True, arms='chat', scale=0.90)
    add_mini_person(c, -0.92, dais_y, 0.88, yaw=-0.15, coat=robe_brown, seated=True, cap=True, arms='chat', scale=0.88)
    # 1 relaxed pale-robe guest on right side facing front-left
    add_mini_person(c, -0.20, dais_y, 0.78, yaw=pi - 0.32, coat=robe_cream, seated=True, arms='chat', scale=0.92)

    # Front-right table (x = +0.58, z = 0.78) — 1 leaning & head-turning guest!
    add_table_and_benches(c, 0.58, dais_y, 0.78, tw=0.44, td=0.34, th=0.28, benches='lr', tea_set=True)
    add_mini_person(c, 0.94, dais_y, 0.78, yaw=pi + 0.25, coat=robe_dark, seated=True, cap=True,
                    lean_fwd=0.06, head_turn=-1.0, arms='lean_table', scale=0.92)

    # 3 Rear interior empty tables (showing deep airy interior)
    add_table_and_benches(c, -0.58, dais_y, 0.02, tw=0.42, td=0.32, th=0.28, benches='lr', tea_set=False)
    add_table_and_benches(c, 0.04, dais_y, 0.02, tw=0.42, td=0.32, th=0.28, benches='lr', tea_set=True)
    add_table_and_benches(c, 0.64, dais_y, 0.02, tw=0.42, td=0.32, th=0.28, benches='lr', tea_set=False)

    # 2 Extra outdoor tables & benches on the west (-X) edge outside the main posts
    add_table_and_benches(c, -1.52, dais_y, 0.62, tw=0.38, td=0.30, th=0.27, benches='fb', tea_set=False)
    add_table_and_benches(c, -1.52, dais_y, -0.02, tw=0.38, td=0.30, th=0.27, benches='fb', tea_set=False)

    # ---- Double-Bay Steep Grey-Tile Roofs ----
    # Front main bay: gable faces south (+Z), ridge along Z from z=-0.52 to z=+0.54
    add_pitched_roof_3d(c, 0.0, 0.01, width=2.56, depth=1.12, eave_y=eave_h - 0.04,
                        peak_h=peak_h + 0.06, axis='z', style='tile', ridge_beasts=True)
    # Rear second bay: ridge along X behind main hall (z = -0.92), seamlessly interlocking!
    add_pitched_roof_3d(c, 0.0, -0.92, width=2.48, depth=1.18, eave_y=eave_h - 0.12,
                        peak_h=0.68, axis='x', style='tile', ridge_beasts=True)

    bob = c.export('riverside_teahouse_body')
    bob.parent = root
    bob['hinge'] = True
    bob['foldAngle'] = pi / 2
    bob['flatHeight'] = 0.04
    bob['delay'] = 0.06
    return root


def build_teahouse_east_annex():
    """East annex of 04-04:
    - Sloped reed-mat shelter with seated vendor & long table/bench
    - Big dark round umbrella behind it (-Z)
    - Boat-pointing man behind umbrella facing & pointing NE toward barge_1_mast
    - 2 strolling passersby near the east canopy edge
    """
    root = group('teahouse_east_annex')
    c = Card()

    # Sloped rectangular reed-mat shelter (x in [-0.66, +0.66], z in [-0.36, +0.44])
    sh_y0, sh_y1 = 1.02, 0.74
    for px in (-0.60, 0.60):
        add_post(c, px, -0.34, 0.0, sh_y0, 0.022, wood)
        add_post(c, px, 0.40, 0.0, sh_y1, 0.022, wood)
    c.panel([(-0.70, sh_y0, -0.40), (0.70, sh_y0, -0.40), (0.70, sh_y1, 0.46), (-0.70, sh_y1, 0.46)], mat_col)
    for k in range(9):
        rx = -0.64 + k * 1.28 / 8
        add_beam_3d(c, (rx, sh_y0 + 0.010, -0.40), (rx, sh_y1 + 0.010, 0.46), 0.008, 0.007, mat_dark, mat_dark)

    # Seated vendor & long table/bench inside shelter
    add_table_and_benches(c, 0.14, 0.0, 0.04, tw=0.52, td=0.30, th=0.27, benches='fb', tea_set=True)
    add_mini_person(c, -0.28, 0.0, 0.02, yaw=0.20, coat=robe_ochre, seated=True, arms='chat', scale=0.90)

    # Big dark round umbrella behind/NW of the reed shelter
    add_umbrella(c, -0.34, -0.82, y0=0.0, pole_h=0.96, radius=0.52, dome_h=0.14, segs=12)

    # Boat-pointing man standing behind umbrella, arm pointing NE (+X, -Z -> yaw = -0.58) toward barge_1_mast!
    add_mini_person(c, -0.18, 0.0, -1.24, yaw=-0.58, coat=robe_cream, cap=True, arms='point', scale=0.92)

    # 2 strolling passersby near the east canopy edge (1 dark robe back-turned, 1 light robe side-profile)
    add_mini_person(c, 0.78, 0.0, 0.56, yaw=-pi / 2 + 0.25, coat=robe_dark, arms='down', scale=0.90)
    add_mini_person(c, 1.04, 0.0, 0.52, yaw=pi - 0.35, coat=robe_cream, arms='carry_bag', scale=0.88)

    ob = c.export('teahouse_east_annex_body')
    ob.parent = root
    ob['hinge'] = True
    ob['foldAngle'] = pi / 2
    ob['flatHeight'] = 0.04
    ob['delay'] = 0.12
    return root


def build_hollow_ancient_tree():
    """Massive gnarled twisted corner tree between 04-04 & 04-05 with distinctive
    recessed dark circular trunk hollow (圆形树洞) facing south."""
    root = group('hollow_ancient_tree')
    c = Card()

    # Gnarled flaring root buttresses gripping ground
    for ang, rlen in [(0.2, 0.44), (1.3, 0.38), (2.4, 0.46), (3.7, 0.40), (5.0, 0.42)]:
        add_beam_3d(c, (0.0, 0.26, 0.0), (rlen * cos(ang), 0.02, rlen * sin(ang)),
                    0.075, 0.070, bark_col, bark_dark)

    # Massive twisted multi-tier octagonal trunk (height 2.15, radius ~0.34 tapering to 0.24)
    tiers = [
        (0.00, 0.00, 0.00, 0.34),
        (0.45, 0.04, -0.02, 0.31),
        (0.95, -0.05, 0.03, 0.29),
        (1.48, 0.06, -0.02, 0.26),
        (2.05, -0.04, 0.02, 0.21),
    ]
    segs = 8
    for ti in range(len(tiers) - 1):
        y0, x0, z0, r0 = tiers[ti]
        y1, x1, z1, r1 = tiers[ti + 1]
        for i in range(segs):
            a0 = 2 * pi * i / segs + ti * 0.18
            a1 = 2 * pi * (i + 1) / segs + ti * 0.18
            col = bark_col if i % 2 == 0 else bark_dark
            p0 = (x0 + r0 * cos(a0), y0, z0 + r0 * sin(a0))
            p1 = (x0 + r0 * cos(a1), y0, z0 + r0 * sin(a1))
            q0 = (x1 + r1 * cos(a0), y1, z1 + r1 * sin(a0))
            q1 = (x1 + r1 * cos(a1), y1, z1 + r1 * sin(a1))
            c.panel([p0, p1, q1, q0], col)

    # Distinctive circular dark trunk hollow (圆形树洞) at y ≈ 0.72 on South (+Z) face!
    hy, hz = 0.72, 0.31
    h_segs = 10
    r_in, r_out = 0.105, 0.155
    # Dark circular recessed hollow center
    c.panel([(r_in * cos(2 * pi * i / h_segs), hy + r_in * sin(2 * pi * i / h_segs), hz + 0.015)
             for i in range(h_segs)], hollow_dark)
    # Raised gnarled bark rim ring around the circular hollow
    for i in range(h_segs):
        a0 = 2 * pi * i / h_segs
        a1 = 2 * pi * (i + 1) / h_segs
        p0 = (r_in * cos(a0), hy + r_in * sin(a0), hz + 0.028)
        p1 = (r_in * cos(a1), hy + r_in * sin(a1), hz + 0.028)
        q0 = (r_out * cos(a0), hy + r_out * sin(a0), hz + 0.010)
        q1 = (r_out * cos(a1), hy + r_out * sin(a1), hz + 0.010)
        c.panel([p0, p1, q1, q0], bark_light if i % 2 == 0 else bark_col)

    # Gnarled spreading upper branches & Song leafless/sparse twig clusters
    branches = [
        ((-0.02, 1.85, 0.0), (0.68, 2.52, -0.22), 0.085),
        ((0.68, 2.52, -0.22), (1.18, 2.86, -0.35), 0.045),
        ((-0.02, 1.92, 0.0), (-0.72, 2.58, 0.16), 0.080),
        ((-0.72, 2.58, 0.16), (-1.22, 2.94, 0.28), 0.042),
        ((0.02, 1.72, 0.02), (0.48, 2.28, 0.42), 0.062),
        ((-0.04, 1.65, -0.02), (-0.38, 2.35, -0.52), 0.058),
    ]
    for p0, p1, r in branches:
        add_beam_3d(c, p0, p1, r, r, bark_col, bark_dark)

    ob = c.export('hollow_ancient_tree_body')
    ob.parent = root
    ob['hinge'] = True
    ob['foldAngle'] = pi / 2
    ob['flatHeight'] = 0.04
    ob['delay'] = 0.10
    return root


def build_street_porter_and_umbrellas():
    """Carrying-pole porter on south edge of main road + reusable large dark south-eave umbrella."""
    rp = group('market_street_porter')
    cp = Card()
    add_porter_with_baskets(cp, 0.0, 0.0, 0.0, yaw=pi, coat=robe_cream, scale=0.94)
    obp = cp.export('market_street_porter_body')
    obp.parent = rp

    ru = group('south_eave_umbrella')
    cu = Card()
    add_umbrella(cu, 0.0, 0.0, y0=0.0, pole_h=1.18, radius=0.58, dome_h=0.16, segs=14)
    obu = cu.export('south_eave_umbrella_body')
    obu.parent = ru
    obu['hinge'] = True
    obu['foldAngle'] = pi / 2
    obu['flatHeight'] = 0.035
    return rp, ru


def build_south_foreground_roofs():
    """5 layered low-profile south foreground grey-tile roofs (all ridge y <= 1.78 so camera
    never loses sight of the scholar on the main road!):
      - south_roof_main    : Long tile roof with raised roof dormer/skylight (屋面小天窗) & ridge beasts
      - south_roof_west    : West-mid pitched tile roof with ridge beast
      - south_roof_mid     : Mid-south interlocking gable tile roof
      - south_roof_east    : SE courtyard tile roof with flat-topped clerestory box
      - south_roof_sw_gable: SW foreground roof with exposed triangular timber gable facing south
    """
    # 1. Central long tile roof with raised roof dormer/skylight (ridge y = 1.62)
    r1 = group('south_roof_main')
    c1 = Card()
    add_box_3d(c1, 0.0, 0.0, 0.0, 4.28, 0.96, 1.48, wall_warm, cream, wall_warm)
    add_pitched_roof_3d(c1, 0.0, 0.0, width=4.62, depth=1.82, eave_y=0.94, peak_h=0.68,
                        axis='x', style='tile', ridge_beasts=True, dormer=True)
    ob1 = c1.export('south_roof_main_body')
    ob1.parent = r1
    ob1['hinge'] = True
    ob1['foldAngle'] = pi / 2
    ob1['flatHeight'] = 0.04

    # 2. West-mid pitched roof with ridge beast (ridge y = 1.50)
    r2 = group('south_roof_west')
    c2 = Card()
    add_box_3d(c2, 0.0, 0.0, 0.0, 2.08, 0.88, 1.32, wall_warm, cream, wall_warm)
    add_pitched_roof_3d(c2, 0.0, 0.0, width=2.36, depth=1.62, eave_y=0.86, peak_h=0.62,
                        axis='x', style='tile', ridge_beasts=True)
    ob2 = c2.export('south_roof_west_body')
    ob2.parent = r2
    ob2['hinge'] = True
    ob2['foldAngle'] = pi / 2
    ob2['flatHeight'] = 0.04

    # 3. Mid-south interlocking gable roof (ridge y = 1.66)
    r3 = group('south_roof_mid')
    c3 = Card()
    add_box_3d(c3, 0.0, 0.0, 0.0, 2.48, 0.96, 1.56, wall_warm, cream, wall_warm)
    add_pitched_roof_3d(c3, 0.0, 0.0, width=2.76, depth=1.86, eave_y=0.94, peak_h=0.70,
                        axis='x', style='tile', ridge_beasts=True)
    ob3 = c3.export('south_roof_mid_body')
    ob3.parent = r3
    ob3['hinge'] = True
    ob3['foldAngle'] = pi / 2
    ob3['flatHeight'] = 0.04

    # 4. SE courtyard roof with flat-topped clerestory box (ridge y = 1.56)
    r4 = group('south_roof_east')
    c4 = Card()
    add_box_3d(c4, 0.0, 0.0, 0.0, 2.52, 0.90, 1.48, wall_warm, cream, wall_warm)
    add_pitched_roof_3d(c4, 0.0, 0.0, width=2.82, depth=1.78, eave_y=0.88, peak_h=0.64,
                        axis='x', style='tile', ridge_beasts=False, clerestory=True)
    ob4 = c4.export('south_roof_east_body')
    ob4.parent = r4
    ob4['hinge'] = True
    ob4['foldAngle'] = pi / 2
    ob4['flatHeight'] = 0.04

    # 5. SW foreground roof with exposed triangular timber gable facing South (+Z) (ridge y = 1.58)
    r5 = group('south_roof_sw_gable')
    c5 = Card()
    gw, gd, ey, ph = 1.88, 1.76, 0.88, 0.68
    add_box_3d(c5, 0.0, 0.0, 0.0, gw - 0.16, ey, gd - 0.18, wall_warm, cream, wall_warm)
    # Exposed triangular timber gable on South (+Z) end!
    gz = gd * 0.5 - 0.08
    c5.panel([(-gw * 0.46, ey, gz), (gw * 0.46, ey, gz), (0.0, ey + ph, gz)], wall_warm)
    add_beam_3d(c5, (-gw * 0.48, ey, gz + 0.02), (gw * 0.48, ey, gz + 0.02), 0.028, 0.036, wood, wood_dark)
    add_beam_3d(c5, (-gw * 0.28, ey + ph * 0.46, gz + 0.02), (gw * 0.28, ey + ph * 0.46, gz + 0.02),
                0.022, 0.028, wood, wood_dark)
    add_post(c5, 0.0, gz + 0.02, ey + 0.02, ey + ph - 0.02, 0.026, wood_dark)
    for qx in (-gw * 0.24, gw * 0.24):
        add_post(c5, qx, gz + 0.02, ey + 0.02, ey + ph * 0.46, 0.020, wood)
    add_beam_3d(c5, (-gw * 0.52, ey - 0.03, gz + 0.02), (0.0, ey + ph + 0.03, gz + 0.02), 0.024, 0.024, wood_dark)
    add_beam_3d(c5, (gw * 0.52, ey - 0.03, gz + 0.02), (0.0, ey + ph + 0.03, gz + 0.02), 0.024, 0.024, wood_dark)
    add_pitched_roof_3d(c5, 0.0, 0.0, width=gw + 0.22, depth=gd + 0.16, eave_y=ey - 0.02, peak_h=ph + 0.04,
                        axis='z', style='tile', ridge_beasts=True)
    ob5 = c5.export('south_roof_sw_gable_body')
    ob5.parent = r5
    ob5['hinge'] = True
    ob5['foldAngle'] = pi / 2
    ob5['flatHeight'] = 0.04
    return r1, r2, r3, r4, r5


# =================================================================================================
# Quick Cycles CPU Close-up Renderer for Visual Self-Check
# =================================================================================================
def render_closeups(render_dir):
    render_dir = Path(render_dir)
    render_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640

    # Set up paper material with vertex color 'ink'
    mat = bpy.data.materials.get('paper')
    if mat:
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        vcol = nt.nodes.new('ShaderNodeVertexColor')
        vcol.layer_name = 'ink'
        bsdf.inputs['Roughness'].default_value = 0.88
        nt.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # Warm scroll daylight
    world = bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.88, 0.82, 0.70, 1.0)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.75

    sun_data = bpy.data.lights.new('Sun', type='SUN')
    sun_data.energy = 2.8
    sun_ob = bpy.data.objects.new('Sun', sun_data)
    bpy.context.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (0.72, 0.18, -0.65)

    cam_data = bpy.data.cameras.new('Cam')
    cam_data.lens = 42
    cam_ob = bpy.data.objects.new('Cam', cam_data)
    bpy.context.collection.objects.link(cam_ob)
    scene.camera = cam_ob

    bpy.ops.mesh.primitive_plane_add(size=18, location=(0, 0, -0.005))
    gnd = bpy.context.active_object
    gnd_mat = bpy.data.materials.new('gnd')
    gnd_mat.use_nodes = True
    gnd_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.74, 0.67, 0.54, 1.0)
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

    # Note: Blender Y = -Three.js Z, Blender Z = Three.js Y!
    views = [
        ('riverside_teahouse', (1.8, -4.4, 2.35), (-0.15, -0.35, 0.65)),
        ('barge_3_unloading', (-2.8, -3.4, 2.15), (-0.45, -0.55, 0.45)),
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

    # 04-03 Riverbend Fleet & NW Bank
    build_barge_1_mast()
    build_barge_2_small()
    build_barge_3_unloading()
    build_barge_4_wide()
    build_barge_5_sculling()
    build_skiff_6_north()
    build_nw_cottages_and_walkers()

    # 04-04 Riverside Teahouse & South Foreground Roofs
    build_riverside_teahouse()
    build_teahouse_east_annex()
    build_hollow_ancient_tree()
    build_street_porter_and_umbrellas()
    build_south_foreground_roofs()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        render_closeups(sys.argv[idx + 1])

    if '--check' in sys.argv:
        verify_glb(OUT, [
            'barge_1_mast', 'barge_1_mast_body',
            'barge_2_small', 'barge_2_small_body',
            'barge_3_unloading', 'barge_3_unloading_body',
            'barge_4_wide', 'barge_4_wide_body',
            'barge_5_sculling', 'barge_5_sculling_hull', 'barge_5_sculling_crew',
            'skiff_6_north', 'skiff_6_north_body',
            'nw_cottage_a', 'nw_cottage_b', 'nw_cottage_c', 'nw_bank_walkers',
            'riverside_teahouse', 'riverside_teahouse_body',
            'teahouse_east_annex', 'teahouse_east_annex_body',
            'hollow_ancient_tree', 'hollow_ancient_tree_body',
            'market_street_porter', 'south_eave_umbrella',
            'south_roof_main', 'south_roof_west', 'south_roof_mid',
            'south_roof_east', 'south_roof_sw_gable',
        ])


if __name__ == '__main__':
    main()
