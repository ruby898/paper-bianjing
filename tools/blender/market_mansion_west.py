"""Build Chapter 04 Track D (04-07 Mansion Gate & Fortune Stall + 04-08 West Street Dual Sedans & Ox Cart)
cut-paper assets with Blender in background mode.

Assets exported to public/scenes/04-riverside-market/mansion_west.glb:
  04-07:
  - giant_ancient_willow : Massive knotty twisted willow trunk + layered drooping willow-twig fans
  - dozing_man           : Bare-chested man dozing against willow roots + carrying frame & twin baskets
  - fortune_stall        : Double-slope diamond-woven bamboo pavilion, table/benches, divination gear,
                           3 hanging plaques (神课 / 看命 / 决疑), fortune-teller + 2 seated clients + 3 onlookers
  - mansion_gate         : Long serrated-thorn compound wall, single-eave grey-tile gatehouse, half-open studded
                           crimson doors, inner courtyard balcony + pale saddled horse, 5 red-tasseled spears,
                           furled ceremonial umbrella, courtyard bare tree, 7 lounging/sleeping guards
  - ditch_bridge         : Low gently arched single-span wooden drainage ditch bridge
  - south_flag_shops     : Layered low-profile grey-tile roofs (y <= 1.80) + peeking scholar + SE round umbrella
  - wine_flag            : Tall slanted wooden pole + 3-vertical-stripe cloth wine banner (animated pivot)
  04-08:
  - dual_sedans          : Westbound procession: lead groom + saddled horse, robed steward + stool,
                           2 identical black-top openwork lattice square sedans with bearers, trailing gift-box porters
  - bamboo_ox_cart       : Eastbound high-wheel cart with diamond-woven arched bamboo-mat canopy,
                           2 sturdy oxen, south driver, rear pusher
  - wandering_monk       : Iconic bald bearded monk in flowing wide-sleeved kasaya robe
  - fan_man              : Pointed-hat man waving a round palm fan + 2 chatting townsfolk + donkey & driver
  - running_boy          : Black-capped servant boy sprinting forward with swinging arms
  - west_ox_cart_half    : Leading half of 2nd ox-cart entering from the west (ox + 2 rope-pulling farmers)
  - west_edge_awning     : West-edge diamond bamboo awning + big round umbrella + tethered donkey
  - nw_pig_alley         : 5 plump little pigs under willow branches, flat-basket farmer, 3 firewood donkeys,
                           shallow open corner shop
  - ne_willows           : Cluster of 3 thick gnarled ancient willows along north ditch bank
  - south_west_foreground: Low grey-tile roof (y <= 1.80), lush SE trees + cut-paper bamboo grove,
                           dark umbrella, and tree-gap open eatery with tables, benches & diners

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_mansion_west.py
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/market_mansion_west.py -- --check --render /path/to/scratch
"""
import sys
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, export_glb, group, oval, rect, stroke, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/04-riverside-market/mansion_west.glb'

# ---- Song-scroll cut-paper color palette ---------------------------------------------------------
rim = 'efdbaf'
ink = '352a22'
ink_soft = '6a5a4a'
wood = '6b4933'
wood_dark = '493426'
wood_light = '9c7852'
cream = 'efe5c8'
paper_white = 'f4ecd4'
wall_warm = 'dccca8'
wall_shade = 'c3b18a'
tile = '526064'
tile_dark = '394448'
tile_mid = '6c7b7e'
bamboo = 'c9a262'
bamboo_dark = '8c6b3d'
bamboo_light = 'dec086'
bamboo_leaf = '5d754c'
bamboo_leaf_lt = '799262'
willow_bark = '544030'
willow_bark_dk = '3a2b20'
willow_twig = '6b7048'
willow_twig_lt = '8a8c5e'
skin = 'e2b285'
skin_tan = 'cf9a6c'
hair = '30282a'
robe_dark = '3f4a52'
robe_blue = '637c82'
robe_ochre = 'b88e5a'
robe_cream = 'e2d6b7'
robe_brown = '7a5842'
robe_monk = '9a744c'
robe_monk_dk = '755436'
crimson = '8e372b'
crimson_dk = '63241c'
brass = 'c8a048'
ox_col = '7b5539'
ox_dark = '563925'
ox_belly = '9c7454'
horse_pale = 'dfd5be'
horse_shade = 'bfb39a'
donkey_col = '827668'
donkey_dk = '5b5247'
pig_col = 'c8a48c'
pig_dk = '9a7864'
umbrella_col = '5c5346'
umbrella_lt = '847762'
sedan_top = '323438'
sedan_body = '6c4d36'
flag_stripe_dk = '4d5d63'
flag_stripe_mid = 'a67b4f'


# ---- 3D Geometry Primitives (strictly NO duplicate coplanar reverse faces!) ----------------------
def add_box_3d(c, cx, y0, cz, sx, sy, sz, col_top, col_side, col_end=None):
    """Axis-aligned 3D box in Three.js coords (x, y_up, z_depth)."""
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
    c.panel([(p0[0] - wx, p0[1] + half_h, p0[2] - wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] - wz)], col_top)
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz)], col_side)
    c.panel([(p0[0] + wx, p0[1] - half_h, p0[2] + wz), (p1[0] + wx, p1[1] - half_h, p1[2] + wz),
             (p1[0] + wx, p1[1] + half_h, p1[2] + wz), (p0[0] + wx, p0[1] + half_h, p0[2] + wz)], col_side)
    c.panel([(p1[0] - wx, p1[1] - half_h, p1[2] - wz), (p0[0] - wx, p0[1] - half_h, p0[2] - wz),
             (p0[0] - wx, p0[1] + half_h, p0[2] + wz), (p1[0] - wx, p1[1] + half_h, p1[2] + wz)], col_side)


def add_quad_rotated(c, cx, y0, cz, yaw, pts_2d, color, z_offset=0.0):
    """Place a single-sided vertical polygon (local u, v_up) rotated by yaw around (cx, cz)."""
    ca, sa = cos(yaw), sin(yaw)
    pts_3d = []
    for u, v in pts_2d:
        wx = cx + u * ca + z_offset * sa
        wz = cz - u * sa + z_offset * ca
        pts_3d.append((wx, y0 + v, wz))
    c.panel(pts_3d, color)


def add_umbrella(c, cx, cz, pole_h=0.88, radius=0.48, dome_h=0.14, flat_top=False, segs=12, col=umbrella_col, col_lt=umbrella_lt):
    """Song-style round paper umbrella."""
    add_post(c, cx, cz, 0.0, pole_h, r=0.018, col=wood_dark)
    apex_y = pole_h + dome_h
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        x0, z0 = cx + radius * cos(a0), cz + radius * sin(a0)
        x1, z1 = cx + radius * cos(a1), cz + radius * sin(a1)
        shade = col if i % 2 == 0 else col_lt
        if flat_top:
            r_in = radius * 0.45
            ix0, iz0 = cx + r_in * cos(a0), cz + r_in * sin(a0)
            ix1, iz1 = cx + r_in * cos(a1), cz + r_in * sin(a1)
            c.panel([(ix0, apex_y, iz0), (ix1, apex_y, iz1), (x1, pole_h, z1), (x0, pole_h, z0)], shade)
            c.panel([(cx, apex_y + 0.015, cz), (ix0, apex_y, iz0), (ix1, apex_y, iz1)], col)
        else:
            c.panel([(cx, apex_y, cz), (x0, pole_h, z0), (x1, pole_h, z1)], shade)


def add_tile_roof(c, cx, cz, w, d, y_eave, y_ridge, rib_step=0.14, col_main=tile, col_rib=tile_dark):
    """Double-slope grey-tile roof with ridge beam and subtle tile ribs (offset above slope)."""
    hw, hd = w / 2, d / 2
    # Front (+z) and back (-z) roof slopes
    c.panel([(cx - hw, y_eave, cz + hd), (cx + hw, y_eave, cz + hd),
             (cx + hw, y_ridge, cz), (cx - hw, y_ridge, cz)], col_main)
    c.panel([(cx + hw, y_eave, cz - hd), (cx - hw, y_eave, cz - hd),
             (cx - hw, y_ridge, cz), (cx + hw, y_ridge, cz)], col_rib)
    # Gable triangles
    c.panel([(cx - hw, y_eave, cz - hd), (cx - hw, y_eave, cz + hd), (cx - hw, y_ridge, cz)], wall_warm)
    c.panel([(cx + hw, y_eave, cz + hd), (cx + hw, y_eave, cz - hd), (cx + hw, y_ridge, cz)], wall_shade)
    # Ridge cap & finials
    add_box_3d(c, cx, y_ridge - 0.01, cz, w + 0.08, 0.065, 0.065, tile_mid, tile_dark)
    for sx in (-1, 1):
        add_box_3d(c, cx + sx * (hw + 0.02), y_ridge + 0.04, cz, 0.06, 0.09, 0.06, tile_mid, tile_dark)
    # Tile ribs offset cleanly above slope by +0.014 in y
    n_ribs = max(3, int(w / rib_step))
    for i in range(n_ribs + 1):
        rx = cx - hw + i * (w / n_ribs)
        rw = 0.014
        c.panel([(rx - rw, y_eave + 0.014, cz + hd), (rx + rw, y_eave + 0.014, cz + hd),
                 (rx + rw, y_ridge + 0.014, cz), (rx - rw, y_ridge + 0.014, cz)], col_rib)
        c.panel([(rx + rw, y_eave + 0.014, cz - hd), (rx - rw, y_eave + 0.014, cz - hd),
                 (rx - rw, y_ridge + 0.014, cz), (rx + rw, y_ridge + 0.014, cz)], col_main)


def add_person(c, cx, y0, cz, yaw=0.0, coat=robe_blue, hat=hair, scale=1.0,
               pose='stand', skin_col=skin, bare_chest=False, beard=False, pointed_hat=False,
               arms_out=False, sash=None):
    """Versatile Song cut-paper figure in 3D coordinates.
    pose: 'stand', 'sit', 'lean_fwd', 'doze', 'supine', 'run', 'monk'
    """
    ca, sa = cos(yaw), sin(yaw)

    def pt(lx, ly, lz):
        return (cx + (lx * ca + lz * sa) * scale, y0 + ly * scale, cz + (-lx * sa + lz * ca) * scale)

    def box_local(lx, ly0, lz, sx, sy, sz, ct, cs, ce=None):
        """Approximate rotated box using 6 panels."""
        if ce is None:
            ce = cs
        hx, hz = sx / 2, sz / 2
        ly1 = ly0 + sy
        p000 = pt(lx - hx, ly0, lz - hz)
        p100 = pt(lx + hx, ly0, lz - hz)
        p101 = pt(lx + hx, ly0, lz + hz)
        p001 = pt(lx - hx, ly0, lz + hz)
        p010 = pt(lx - hx, ly1, lz - hz)
        p110 = pt(lx + hx, ly1, lz - hz)
        p111 = pt(lx + hx, ly1, lz + hz)
        p011 = pt(lx - hx, ly1, lz + hz)
        c.panel([p010, p110, p111, p011], ct)
        c.panel([p001, p101, p100, p000], ce)
        c.panel([p001, p101, p111, p011], cs)
        c.panel([p100, p000, p010, p110], cs)
        c.panel([p000, p001, p011, p010], ce)
        c.panel([p101, p100, p110, p111], ce)

    if pose == 'supine':
        # Lying flat on back asleep! Length along local +x
        box_local(-0.22, 0.03, 0.0, 0.16, 0.10, 0.13, skin_col, skin_col)  # head
        if hat:
            box_local(-0.27, 0.04, 0.0, 0.08, 0.09, 0.12, hat, hat)
        box_local(0.02, 0.02, 0.0, 0.34, 0.11, 0.18, coat, coat)  # torso
        box_local(0.28, 0.02, -0.05, 0.24, 0.08, 0.07, robe_dark, robe_dark)  # leg L
        box_local(0.26, 0.03, 0.06, 0.24, 0.08, 0.07, robe_dark, robe_dark)  # leg R
        box_local(-0.04, 0.05, 0.11, 0.18, 0.05, 0.06, skin_col, skin_col)  # arm
        return

    if pose == 'doze':
        # Sitting leaning back, legs stretched forward (+x)
        box_local(0.16, 0.02, -0.04, 0.26, 0.07, 0.07, robe_dark, robe_dark)
        box_local(0.16, 0.02, 0.04, 0.26, 0.07, 0.07, robe_dark, robe_dark)
        torso_col = skin_col if bare_chest else coat
        box_local(-0.02, 0.06, 0.0, 0.15, 0.24, 0.17, torso_col, torso_col)
        if bare_chest:
            box_local(-0.01, 0.04, 0.0, 0.16, 0.10, 0.18, coat, coat)  # lower trousers/cloth
        box_local(-0.05, 0.30, 0.02, 0.11, 0.11, 0.11, skin_col, skin_col)  # head tilted
        if hat:
            box_local(-0.06, 0.38, 0.02, 0.11, 0.05, 0.11, hat, hat)
        return

    if pose == 'sit':
        # Seated on bench/stool
        box_local(0.05, 0.0, -0.04, 0.07, 0.18, 0.07, robe_dark, robe_dark)
        box_local(0.05, 0.0, 0.04, 0.07, 0.18, 0.07, robe_dark, robe_dark)
        box_local(0.02, 0.16, 0.0, 0.16, 0.08, 0.17, coat, coat)
        torso_col = skin_col if bare_chest else coat
        box_local(-0.02, 0.22, 0.0, 0.14, 0.22, 0.17, torso_col, torso_col)
        box_local(0.0, 0.44, 0.0, 0.11, 0.11, 0.11, skin_col, skin_col)
        if beard:
            box_local(0.05, 0.41, 0.0, 0.04, 0.07, 0.06, hair, hair)
        if hat:
            box_local(0.0, 0.53, 0.0, 0.12, 0.06, 0.12, hat, hat)
        # Arms forward
        box_local(0.08, 0.30, -0.09, 0.14, 0.06, 0.05, coat, coat)
        box_local(0.08, 0.30, 0.09, 0.14, 0.06, 0.05, coat, coat)
        return

    # Standing / leaning / running / monk
    lean = 0.07 if pose == 'lean_fwd' else (0.05 if pose == 'run' else 0.0)
    if pose == 'monk':
        # Flowing wide-sleeved kasaya robe, bald head, beard
        box_local(0.0, 0.0, 0.0, 0.19, 0.28, 0.21, robe_monk, robe_monk, robe_monk_dk)
        box_local(0.0, 0.26, 0.0, 0.17, 0.24, 0.19, robe_monk, robe_monk, robe_monk_dk)
        # Diagonal kasaya sash
        box_local(0.01, 0.30, 0.0, 0.185, 0.14, 0.20, robe_ochre, robe_ochre)
        # Wide flowing sleeves
        box_local(0.03, 0.28, -0.13, 0.14, 0.16, 0.08, robe_monk_dk, robe_monk)
        box_local(0.03, 0.28, 0.13, 0.14, 0.16, 0.08, robe_monk_dk, robe_monk)
        # Bald head + beard
        box_local(0.01, 0.50, 0.0, 0.12, 0.13, 0.12, skin_col, skin_col)
        box_local(0.06, 0.48, 0.0, 0.04, 0.06, 0.08, hair, hair)
        return

    # Legs
    if pose == 'run':
        box_local(0.08, 0.0, -0.04, 0.07, 0.22, 0.06, robe_dark, robe_dark)
        box_local(-0.08, 0.03, 0.04, 0.07, 0.20, 0.06, robe_dark, robe_dark)
    else:
        box_local(0.0, 0.0, -0.045, 0.065, 0.24, 0.065, robe_dark, robe_dark)
        box_local(0.0, 0.0, 0.045, 0.065, 0.24, 0.065, robe_dark, robe_dark)

    # Torso / tunic
    torso_col = skin_col if bare_chest else coat
    box_local(lean * 0.5, 0.22, 0.0, 0.15, 0.26, 0.18, torso_col, torso_col)
    if sash:
        box_local(lean * 0.5, 0.23, 0.0, 0.16, 0.07, 0.19, sash, sash)

    # Arms
    if pose == 'run' or arms_out:
        box_local(lean + 0.10, 0.36, -0.11, 0.16, 0.055, 0.055, coat, coat)
        box_local(lean - 0.08, 0.34, 0.11, 0.16, 0.055, 0.055, coat, coat)
    elif pose == 'lean_fwd':
        box_local(lean + 0.09, 0.32, -0.10, 0.14, 0.055, 0.055, coat, coat)
        box_local(lean + 0.09, 0.32, 0.10, 0.14, 0.055, 0.055, coat, coat)
    else:
        box_local(lean * 0.6, 0.28, -0.11, 0.065, 0.16, 0.055, coat, coat)
        box_local(lean * 0.6, 0.28, 0.11, 0.065, 0.16, 0.055, coat, coat)

    # Head
    box_local(lean, 0.48, 0.0, 0.11, 0.115, 0.11, skin_col, skin_col)
    if beard:
        box_local(lean + 0.05, 0.45, 0.0, 0.035, 0.065, 0.06, hair, hair)

    # Hat
    if pointed_hat:
        # Wide pointed conical bamboo hat (尖顶大竹笠)
        apex = pt(lean, 0.72, 0.0)
        segs = 8
        r_hat = 0.20
        for i in range(segs):
            a0 = 2 * pi * i / segs
            a1 = 2 * pi * (i + 1) / segs
            p0 = pt(lean + r_hat * cos(a0), 0.56, r_hat * sin(a0))
            p1 = pt(lean + r_hat * cos(a1), 0.56, r_hat * sin(a1))
            c.panel([apex, p0, p1], bamboo if i % 2 == 0 else bamboo_dark)
    elif hat:
        box_local(lean, 0.58, 0.0, 0.12, 0.055, 0.12, hat, hat)


def add_quadruped(c, cx, y0, cz, yaw=0.0, body_col=ox_col, dark_col=ox_dark, scale=1.0,
                  kind='ox', saddle=False, firewood=False):
    """Cut-paper quadruped: 'ox', 'horse', 'donkey', 'pig'."""
    ca, sa = cos(yaw), sin(yaw)

    def pt(lx, ly, lz):
        return (cx + (lx * ca + lz * sa) * scale, y0 + ly * scale, cz + (-lx * sa + lz * ca) * scale)

    def box_l(lx, ly0, lz, sx, sy, sz, ct, cs, ce=None):
        if ce is None:
            ce = cs
        hx, hz = sx / 2, sz / 2
        ly1 = ly0 + sy
        p000, p100 = pt(lx - hx, ly0, lz - hz), pt(lx + hx, ly0, lz - hz)
        p101, p001 = pt(lx + hx, ly0, lz + hz), pt(lx - hx, ly0, lz + hz)
        p010, p110 = pt(lx - hx, ly1, lz - hz), pt(lx + hx, ly1, lz - hz)
        p111, p011 = pt(lx + hx, ly1, lz + hz), pt(lx - hx, ly1, lz + hz)
        c.panel([p010, p110, p111, p011], ct)
        c.panel([p001, p101, p100, p000], ce)
        c.panel([p001, p101, p111, p011], cs)
        c.panel([p100, p000, p010, p110], cs)
        c.panel([p000, p001, p011, p010], ce)
        c.panel([p101, p100, p110, p111], ce)

    if kind == 'pig':
        # Plump little pig
        box_l(0.0, 0.08, 0.0, 0.28, 0.16, 0.15, body_col, body_col, dark_col)
        box_l(0.16, 0.10, 0.0, 0.10, 0.11, 0.10, body_col, dark_col)  # snout/head
        box_l(0.22, 0.11, 0.0, 0.04, 0.06, 0.06, dark_col, dark_col)  # nose
        for lx in (-0.09, 0.09):
            for lz in (-0.05, 0.05):
                box_l(lx, 0.0, lz, 0.04, 0.09, 0.04, dark_col, dark_col)
        return

    if kind == 'ox':
        # Heavy Song ox facing local +x
        for lx, lz in [(-0.26, -0.10), (-0.26, 0.10), (0.24, -0.10), (0.24, 0.10)]:
            box_l(lx, 0.0, lz, 0.075, 0.30, 0.075, dark_col, dark_col)
        box_l(0.0, 0.27, 0.0, 0.68, 0.33, 0.30, body_col, body_col, dark_col)
        # Shoulder hump
        box_l(0.16, 0.56, 0.0, 0.24, 0.10, 0.24, body_col, dark_col)
        # Neck & head
        box_l(0.40, 0.36, 0.0, 0.18, 0.20, 0.18, body_col, dark_col)
        box_l(0.52, 0.32, 0.0, 0.16, 0.15, 0.14, dark_col, dark_col)
        # Curved horns
        box_l(0.49, 0.47, -0.10, 0.04, 0.09, 0.04, cream, cream)
        box_l(0.49, 0.47, 0.10, 0.04, 0.09, 0.04, cream, cream)
        # Tail
        box_l(-0.36, 0.22, 0.0, 0.04, 0.28, 0.04, dark_col, dark_col)
        return

    # Horse or Donkey
    h_leg = 0.36 if kind == 'horse' else 0.26
    l_body = 0.62 if kind == 'horse' else 0.46
    h_body = 0.26 if kind == 'horse' else 0.22
    w_body = 0.24 if kind == 'horse' else 0.19
    for lx in (-l_body * 0.36, l_body * 0.36):
        for lz in (-w_body * 0.34, w_body * 0.34):
            box_l(lx, 0.0, lz, 0.055, h_leg, 0.055, dark_col, dark_col)
    box_l(0.0, h_leg - 0.02, 0.0, l_body, h_body, w_body, body_col, body_col, dark_col)
    # Neck & head
    box_l(l_body * 0.45, h_leg + h_body * 0.45, 0.0, 0.14, 0.26 if kind == 'horse' else 0.19, 0.12, body_col, dark_col)
    box_l(l_body * 0.58, h_leg + h_body * 0.95, 0.0, 0.18, 0.11, 0.10, body_col, dark_col)
    if kind == 'donkey':
        # Long donkey ears
        box_l(l_body * 0.50, h_leg + h_body * 1.35, -0.04, 0.03, 0.11, 0.03, dark_col, dark_col)
        box_l(l_body * 0.50, h_leg + h_body * 1.35, 0.04, 0.03, 0.11, 0.03, dark_col, dark_col)
    else:
        # Mane & tail
        box_l(l_body * 0.36, h_leg + h_body * 0.70, 0.0, 0.06, 0.24, 0.04, dark_col, dark_col)
        box_l(-l_body * 0.55, h_leg - 0.06, 0.0, 0.05, 0.28, 0.05, dark_col, dark_col)
    if saddle:
        box_l(0.02, h_leg + h_body - 0.02, 0.0, 0.22, 0.07, w_body + 0.04, crimson, crimson_dk)
    if firewood:
        # Twin firewood bundles slung across donkey's back
        for sz in (-0.14, 0.14):
            box_l(-0.02, h_leg + h_body * 0.35, sz, 0.34, 0.16, 0.13, wood_light, wood, wood_dark)


def add_willow_tree(c, cx, cz, height=2.6, trunk_r=0.22, lean_x=0.18, seed=1, dense=True):
    """Sculptural cut-paper gnarled ancient willow with burls and layered drooping willow fans."""
    rng = Random(seed)
    # Multi-segment twisted trunk
    segs = 6
    pts = []
    for i in range(segs + 1):
        t = i / segs
        px = cx + lean_x * (t ** 1.4) + sin(t * 4.5 + seed) * 0.09
        pz = cz + cos(t * 3.8 + seed) * 0.06
        py = t * height * 0.62
        r = trunk_r * (1.0 - 0.48 * t) + (0.06 if i in (1, 3) else 0.0)
        pts.append((px, py, pz, r))

    for i in range(segs):
        x0, y0, z0, r0 = pts[i]
        x1, y1, z1, r1 = pts[i + 1]
        # Octagonal-like 6-sided tapered prism
        sides = 6
        for s in range(sides):
            a0 = 2 * pi * s / sides
            a1 = 2 * pi * (s + 1) / sides
            col = willow_bark if s % 2 == 0 else willow_bark_dk
            c.panel([
                (x0 + r0 * cos(a0), y0, z0 + r0 * sin(a0)),
                (x0 + r0 * cos(a1), y0, z0 + r0 * sin(a1)),
                (x1 + r1 * cos(a1), y1, z1 + r1 * sin(a1)),
                (x1 + r1 * cos(a0), y1, z1 + r1 * sin(a0)),
            ], col)

    # Knotted burls on lower/mid trunk
    for i in (1, 2, 3):
        bx, by, bz, br = pts[i]
        ang = rng.uniform(0, 2 * pi)
        add_box_3d(c, bx + br * 0.85 * cos(ang), by - 0.06, bz + br * 0.85 * sin(ang),
                   br * 0.72, br * 0.78, br * 0.65, willow_bark, willow_bark_dk)

    # Major upper limbs radiating from crown base
    top_x, top_y, top_z, _ = pts[-1]
    n_limbs = 6 if dense else 4
    for i in range(n_limbs):
        ang = (2 * pi * i / n_limbs) + rng.uniform(-0.22, 0.22)
        reach = height * rng.uniform(0.32, 0.52)
        lx1 = top_x + cos(ang) * reach
        lz1 = top_z + sin(ang) * reach * 0.68
        ly1 = top_y + height * rng.uniform(0.24, 0.40)
        add_beam_3d(c, (top_x, top_y, top_z), (lx1, ly1, lz1), 0.05, 0.05, willow_bark, willow_bark_dk)

        # Layered drooping willow twig curtains (thin non-overlapping vertical cut-paper strips)
        n_curtains = 5 if dense else 3
        for k in range(n_curtains):
            t = 0.35 + 0.65 * (k / max(1, n_curtains - 1))
            fx = top_x + (lx1 - top_x) * t + rng.uniform(-0.14, 0.14)
            fz = top_z + (lz1 - top_z) * t + rng.uniform(-0.14, 0.14)
            fy = top_y + (ly1 - top_y) * t
            drop = height * rng.uniform(0.26, 0.46)
            fan_yaw = ang + rng.uniform(-0.4, 0.4)
            # 3 slender drooping strips per curtain cluster, slightly offset in depth
            for j in (-1, 0, 1):
                u0 = j * 0.065
                w_strip = 0.024
                col = willow_twig if (k + j) % 2 == 0 else willow_twig_lt
                ca, sa = cos(fan_yaw), sin(fan_yaw)
                z_off = j * 0.025
                p_top_l = (fx + (u0 - w_strip) * ca + z_off * sa, fy + 0.08, fz - (u0 - w_strip) * sa + z_off * ca)
                p_top_r = (fx + (u0 + w_strip) * ca + z_off * sa, fy + 0.08, fz - (u0 + w_strip) * sa + z_off * ca)
                p_bot_r = (fx + (u0 + w_strip * 0.4 + j * 0.05) * ca + z_off * sa, fy - drop,
                           fz - (u0 + w_strip * 0.4 + j * 0.05) * sa + z_off * ca)
                p_bot_l = (fx + (u0 - w_strip * 0.4 + j * 0.05) * ca + z_off * sa, fy - drop,
                           fz - (u0 - w_strip * 0.4 + j * 0.05) * sa + z_off * ca)
                c.panel([p_top_l, p_top_r, p_bot_r, p_bot_l], col)


def add_spoked_wheel(c, cx, cy, cz, radius=0.40, spokes=10, rim_col=wood_dark, spoke_col=wood):
    """High spoked Song cart wheel in XY plane at depth cz."""
    # Hub
    add_box_3d(c, cx, cy - 0.05, cz, 0.10, 0.10, 0.10, wood_dark, wood)
    segs = 14
    r_in = radius - 0.048
    for i in range(segs):
        a0 = 2 * pi * i / segs
        a1 = 2 * pi * (i + 1) / segs
        c0, s0 = cos(a0), sin(a0)
        c1, s1 = cos(a1), sin(a1)
        # Front face (cz + 0.022) and outer tire tread
        c.panel([
            (cx + r_in * c0, cy + r_in * s0, cz + 0.022),
            (cx + radius * c0, cy + radius * s0, cz + 0.022),
            (cx + radius * c1, cy + radius * s1, cz + 0.022),
            (cx + r_in * c1, cy + r_in * s1, cz + 0.022),
        ], rim_col)
        c.panel([
            (cx + radius * c0, cy + radius * s0, cz - 0.022),
            (cx + radius * c0, cy + radius * s0, cz + 0.022),
            (cx + radius * c1, cy + radius * s1, cz + 0.022),
            (cx + radius * c1, cy + radius * s1, cz - 0.022),
        ], wood)
    for i in range(spokes):
        a = 2 * pi * i / spokes
        ca, sa = cos(a), sin(a)
        nx, ny = -sa * 0.014, ca * 0.014
        c.panel([
            (cx + nx, cy + ny, cz),
            (cx - nx, cy - ny, cz),
            (cx + r_in * ca - nx, cy + r_in * sa - ny, cz),
            (cx + r_in * ca + nx, cy + r_in * sa + ny, cz),
        ], spoke_col)


# ---- Calligraphy helper for Fortune Stall plaques (神课 / 看命 / 决疑) ---------------------------
def add_plaque_strokes(c, cx, cy, cz, pw, ph, strokes_list, col=ink):
    """Draw normalized [0..1]x[0..1] brush strokes on the +z face of a vertical plaque (offset by +0.012)."""
    z_front = cz + 0.012
    for seg in strokes_list:
        pts_xy = [(cx - pw / 2 + u * pw, cy - ph / 2 + v * ph) for u, v in seg]
        poly = stroke(pts_xy, 0.014)
        c.panel([(x, y, z_front) for x, y in poly], col)


# Stylized legible brush strokes for 神课, 看命, 决疑 (u in 0..1 left-to-right, v in 0..1 bottom-to-top)
GLYPH_SHEN = [  # 神 (upper half v: 0.54..0.92)
    [(0.24, 0.88), (0.30, 0.84)],
    [(0.18, 0.78), (0.36, 0.78), (0.20, 0.62)],
    [(0.28, 0.74), (0.28, 0.56)],
    [(0.30, 0.72), (0.38, 0.67)],
    [(0.48, 0.82), (0.82, 0.82), (0.82, 0.65), (0.48, 0.65), (0.48, 0.82)],
    [(0.50, 0.74), (0.80, 0.74)],
    [(0.65, 0.90), (0.65, 0.55)],
]
GLYPH_KE = [  # 课 (lower half v: 0.08..0.46)
    [(0.22, 0.42), (0.28, 0.38)],
    [(0.16, 0.32), (0.32, 0.32), (0.24, 0.14), (0.34, 0.20)],
    [(0.46, 0.42), (0.82, 0.42), (0.82, 0.28), (0.46, 0.28), (0.46, 0.42)],
    [(0.48, 0.35), (0.80, 0.35)],
    [(0.42, 0.22), (0.86, 0.22)],
    [(0.64, 0.44), (0.64, 0.09)],
    [(0.62, 0.22), (0.44, 0.10)],
    [(0.66, 0.22), (0.84, 0.10)],
]
GLYPH_KAN = [  # 看 (upper half v: 0.54..0.92)
    [(0.72, 0.90), (0.28, 0.86)],
    [(0.24, 0.80), (0.76, 0.80)],
    [(0.18, 0.73), (0.84, 0.73)],
    [(0.50, 0.87), (0.44, 0.70), (0.24, 0.58)],
    [(0.42, 0.68), (0.74, 0.68), (0.74, 0.55), (0.42, 0.55), (0.42, 0.68)],
    [(0.44, 0.62), (0.72, 0.62)],
]
GLYPH_MING = [  # 命 (lower half v: 0.08..0.46)
    [(0.50, 0.44), (0.20, 0.30)],
    [(0.50, 0.44), (0.82, 0.30)],
    [(0.34, 0.32), (0.66, 0.32)],
    [(0.22, 0.24), (0.44, 0.24), (0.44, 0.14), (0.22, 0.14), (0.22, 0.24)],
    [(0.56, 0.24), (0.78, 0.24), (0.78, 0.14)],
    [(0.56, 0.24), (0.56, 0.09)],
]
GLYPH_JUEYI = [  # 决疑 (softer ink)
    [(0.22, 0.84), (0.28, 0.78)],
    [(0.20, 0.68), (0.30, 0.62)],
    [(0.42, 0.80), (0.76, 0.80), (0.74, 0.68)],
    [(0.38, 0.70), (0.82, 0.70)],
    [(0.58, 0.88), (0.54, 0.66), (0.40, 0.56)],
    [(0.56, 0.68), (0.80, 0.56)],
    [(0.24, 0.40), (0.46, 0.36)],
    [(0.22, 0.28), (0.48, 0.28)],
    [(0.34, 0.42), (0.34, 0.14)],
    [(0.54, 0.38), (0.80, 0.38), (0.66, 0.26)],
    [(0.52, 0.22), (0.82, 0.22)],
    [(0.66, 0.26), (0.66, 0.10)],
]


# ==================================================================================================
# 04-07 ASSETS
# ==================================================================================================

def build_giant_ancient_willow():
    root = group('giant_ancient_willow')
    c = Card()
    add_willow_tree(c, 0.0, 0.0, height=3.35, trunk_r=0.34, lean_x=0.30, seed=4071, dense=True)
    # Extra lower weeping boughs arching west over the fortune stall
    for i in range(4):
        bx = -0.35 - i * 0.28
        by = 2.05 + (i % 2) * 0.22
        bz = 0.20 + (i - 1.5) * 0.14
        add_beam_3d(c, (0.05, 1.85, 0.0), (bx, by, bz), 0.04, 0.04, willow_bark, willow_bark_dk)
        for j in (-1, 0, 1):
            fx = bx + j * 0.11
            fz = bz + j * 0.04
            c.panel([
                (fx - 0.02, by + 0.04, fz),
                (fx + 0.02, by + 0.04, fz),
                (fx + 0.01, by - 0.85, fz),
                (fx - 0.01, by - 0.85, fz),
            ], willow_twig if j % 2 == 0 else willow_twig_lt)
    ob = c.export('giant_ancient_willow_body')
    ob.parent = root
    return root


def build_dozing_man():
    root = group('dozing_man')
    c = Card()
    # Bare-chested man sitting against east willow roots, legs stretched out, dozing
    add_person(c, 0.0, 0.0, 0.0, yaw=-0.35, coat=robe_cream, hat=None, scale=0.95,
               pose='doze', skin_col=skin_tan, bare_chest=True)
    # Wooden carrying frame (挑架) & twin woven bamboo baskets beside him
    add_beam_3d(c, (0.28, 0.04, 0.12), (0.68, 0.18, -0.05), 0.018, 0.018, wood, wood_dark)
    for bx, bz in [(0.34, 0.18), (0.58, 0.04)]:
        add_box_3d(c, bx, 0.0, bz, 0.20, 0.17, 0.20, bamboo_light, bamboo, bamboo_dark)
    ob = c.export('dozing_man_body')
    ob.parent = root
    return root


def build_fortune_stall():
    """A-grade 柳下卦摊 (神课 / 看命 / 决疑)."""
    root = group('fortune_stall')
    c = Card()

    # 4 corner bamboo posts
    w, d = 1.85, 1.12
    hw, hd = w / 2, d / 2
    eave_y, ridge_y = 1.18, 1.62
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_post(c, sx * (hw - 0.08), sz * (hd - 0.08), 0.0, eave_y, r=0.026, col=wood)
    # Eave beams
    add_beam_3d(c, (-hw, eave_y, hd - 0.08), (hw, eave_y, hd - 0.08), 0.025, 0.025, wood, wood_dark)
    add_beam_3d(c, (-hw, eave_y, -hd + 0.08), (hw, eave_y, -hd + 0.08), 0.025, 0.025, wood, wood_dark)

    # Double-slope diamond-woven bamboo-mat pavilion roof
    c.panel([(-hw - 0.08, eave_y, hd + 0.08), (hw + 0.08, eave_y, hd + 0.08),
             (hw + 0.08, ridge_y, 0.0), (-hw - 0.08, ridge_y, 0.0)], bamboo)
    c.panel([(hw + 0.08, eave_y, -hd - 0.08), (-hw - 0.08, eave_y, -hd - 0.08),
             (-hw - 0.08, ridge_y, 0.0), (hw + 0.08, ridge_y, 0.0)], bamboo_dark)
    # Gable triangles
    c.panel([(-hw, eave_y, -hd), (-hw, eave_y, hd), (-hw, ridge_y, 0.0)], bamboo_light)
    c.panel([(hw, eave_y, hd), (hw, eave_y, -hd), (hw, ridge_y, 0.0)], bamboo_dark)
    # Ridge pole
    add_box_3d(c, 0.0, ridge_y - 0.01, 0.0, w + 0.22, 0.05, 0.05, wood, wood_dark)

    # Crisp criss-cross diamond weave strips on front roof slope (offset +0.014 in y)
    n_diag = 8
    for i in range(n_diag):
        t0 = -hw + i * (w / n_diag)
        t1 = t0 + 0.42
        for dir_s in (-1, 1):
            x_bot = max(-hw, min(hw, t0))
            x_top = max(-hw, min(hw, t0 + dir_s * 0.42))
            rw = 0.012
            c.panel([
                (x_bot - rw, eave_y + 0.015, hd + 0.06),
                (x_bot + rw, eave_y + 0.015, hd + 0.06),
                (x_top + rw, ridge_y + 0.015, 0.0),
                (x_top - rw, ridge_y + 0.015, 0.0),
            ], bamboo_dark)

    # Long wooden divination table + cloth drape + benches
    add_box_3d(c, 0.05, 0.44, 0.02, 1.05, 0.05, 0.44, wood_light, wood, wood_dark)
    for lx in (-0.42, 0.52):
        for lz in (-0.16, 0.20):
            add_post(c, lx, lz, 0.0, 0.44, r=0.022, col=wood_dark)
    # Divination props on table: bamboo cylinder (卦筒), books (书册), counting rods
    add_box_3d(c, -0.14, 0.49, 0.05, 0.07, 0.13, 0.07, bamboo_dark, bamboo)
    add_box_3d(c, 0.08, 0.49, 0.06, 0.18, 0.025, 0.13, paper_white, cream)
    add_box_3d(c, 0.28, 0.49, 0.02, 0.15, 0.02, 0.10, cream, bamboo_light)
    # Benches east, west, and rear
    add_box_3d(c, -0.62, 0.22, 0.05, 0.22, 0.04, 0.52, wood_light, wood)
    add_box_3d(c, 0.72, 0.22, 0.05, 0.22, 0.04, 0.44, wood_light, wood)
    add_box_3d(c, 0.05, 0.22, -0.34, 0.56, 0.04, 0.22, wood_light, wood)

    # 2 seated clients (east & west of table) + 3 standing onlookers on west outside
    add_person(c, 0.70, 0.04, 0.06, yaw=pi, coat=robe_cream, hat=hair, scale=0.94, pose='sit')
    add_person(c, -0.62, 0.04, 0.08, yaw=0.12, coat=robe_ochre, hat=hair, scale=0.98, pose='sit')
    # 3 standing onlookers on west side (-x)
    add_person(c, -1.04, 0.0, 0.22, yaw=0.35, coat=robe_blue, hat=hair, scale=0.95, pose='stand', sash=cream)
    add_person(c, -1.24, 0.0, 0.14, yaw=0.20, coat=robe_brown, hat=hair, scale=0.93, pose='stand', sash=robe_cream)
    add_person(c, -1.14, 0.0, -0.16, yaw=0.45, coat=robe_cream, hat=hair, scale=0.92, pose='lean_fwd')

    ob = c.export('fortune_stall_body')
    ob.parent = root

    # Animated child 1: Bearded fortune-teller behind table
    mc = Card()
    add_person(mc, 0.0, 0.0, 0.0, yaw=-pi / 2, coat=robe_dark, hat=hair, scale=0.96, pose='sit', beard=True)
    mob = mc.export('fortune_stall_master')
    mob.parent = root
    mob.location = (0.05, 0.34, 0.04)  # Blender (x, -z, y) -> Three.js (0.05, 0.04, -0.34)

    # Animated child 2: 3 crisp vertical white-ground black-ink hanging plaques (right 神课, mid 看命, left 决疑)
    pc = Card()
    plaque_specs = [
        (0.46, GLYPH_SHEN + GLYPH_KE, ink),
        (0.02, GLYPH_KAN + GLYPH_MING, ink),
        (-0.42, GLYPH_JUEYI, ink_soft),
    ]
    for px, glyphs, gcol in plaque_specs:
        # Thin hanging strings
        add_post(pc, px - 0.07, 0.0, -0.02, 0.06, r=0.006, col=wood_dark)
        add_post(pc, px + 0.07, 0.0, -0.02, 0.06, r=0.006, col=wood_dark)
        # White plaque board with dark wood frame
        add_box_3d(pc, px, -0.44, 0.0, 0.24, 0.44, 0.016, wood_dark, paper_white, wood_dark)
        # Top & bottom wooden trim bars
        add_box_3d(pc, px, -0.02, 0.0, 0.26, 0.025, 0.024, wood_dark, wood)
        add_box_3d(pc, px, -0.46, 0.0, 0.26, 0.025, 0.024, wood_dark, wood)
        # Calligraphy strokes on +z face
        add_plaque_strokes(pc, px, -0.22, 0.0, 0.20, 0.38, glyphs, col=gcol)
    pob = pc.export('fortune_stall_plaques')
    pob.parent = root
    pob.location = (0.0, -(hd - 0.04), eave_y - 0.02)

    return root


def build_mansion_gate():
    """A-grade 官府大宅院围墙、门楼、院内景、仪仗兵器与 7 名懒散门卒."""
    root = group('mansion_gate')
    c = Card()

    wall_w = 6.2
    wall_h = 1.46
    gate_w = 1.32
    gate_x = 0.25  # slightly east of wall center

    # East & West high compound walls flanking the central gatehouse
    west_x0, west_x1 = -wall_w / 2, gate_x - gate_w / 2
    east_x0, east_x1 = gate_x + gate_w / 2, wall_w / 2
    add_box_3d(c, (west_x0 + west_x1) / 2, 0.0, 0.0, west_x1 - west_x0, wall_h, 0.24, wall_shade, wall_warm, wall_shade)
    add_box_3d(c, (east_x0 + east_x1) / 2, 0.0, 0.0, east_x1 - east_x0, wall_h, 0.24, wall_shade, wall_warm, wall_shade)
    # Stone plinth along wall base
    add_box_3d(c, (west_x0 + west_x1) / 2, 0.0, 0.0, west_x1 - west_x0 + 0.02, 0.16, 0.28, tile_mid, tile)
    add_box_3d(c, (east_x0 + east_x1) / 2, 0.0, 0.0, east_x1 - east_x0 + 0.02, 0.16, 0.28, tile_mid, tile)

    # Serrated anti-theft thorns/spikes (墙头防盗棘刺) along both wall crests!
    for seg_x0, seg_x1 in [(west_x0 + 0.08, west_x1 - 0.06), (east_x0 + 0.06, east_x1 - 0.08)]:
        x = seg_x0
        while x < seg_x1:
            # Criss-cross V/X spikes (thin cut-paper blades)
            c.panel([(x - 0.012, wall_h, 0.02), (x + 0.012, wall_h, 0.02),
                     (x + 0.06, wall_h + 0.22, 0.02), (x + 0.04, wall_h + 0.22, 0.02)], wood_dark)
            c.panel([(x + 0.03, wall_h, -0.02), (x + 0.05, wall_h, -0.02),
                     (x - 0.02, wall_h + 0.22, -0.02), (x - 0.04, wall_h + 0.22, -0.02)], ink)
            x += 0.14

    # Central single-eave grey-tile gatehouse (硬山门楼)
    gh_w = gate_w + 0.42
    add_post(c, gate_x - gate_w / 2 + 0.05, 0.12, 0.0, 1.56, r=0.055, col=wood_dark)
    add_post(c, gate_x + gate_w / 2 - 0.05, 0.12, 0.0, 1.56, r=0.055, col=wood_dark)
    add_post(c, gate_x - gate_w / 2 + 0.05, -0.28, 0.0, 1.56, r=0.055, col=wood_dark)
    add_post(c, gate_x + gate_w / 2 - 0.05, -0.28, 0.0, 1.56, r=0.055, col=wood_dark)
    # Lintel beam & small hanging gate plaque
    add_box_3d(c, gate_x, 1.38, 0.10, gate_w, 0.14, 0.12, wood_dark, wood)
    add_box_3d(c, gate_x - 0.22, 1.18, 0.18, 0.22, 0.18, 0.02, wood_dark, paper_white)
    # Gatehouse single-eave grey-tile roof
    add_tile_roof(c, gate_x, -0.06, gh_w, 0.96, 1.54, 2.08, rib_step=0.14)

    # Half-open studded crimson-lacquer double doors
    door_w = (gate_w - 0.18) / 2
    door_h = 1.36
    # Right leaf closed (east side)
    add_box_3d(c, gate_x + door_w / 2, 0.02, 0.06, door_w, door_h, 0.045, crimson_dk, crimson, crimson_dk)
    # Left leaf half-open inward (~55 deg)
    lx0, lz0 = gate_x - door_w, 0.06
    ang_open = 0.95
    lx1 = lx0 + door_w * cos(ang_open)
    lz1 = lz0 - door_w * sin(ang_open)
    c.panel([(lx0, 0.02, lz0), (lx1, 0.02, lz1), (lx1, door_h, lz1), (lx0, door_h, lz0)], crimson)
    # Horizontal rows of brass door studs on closed right leaf (offset +0.032 in z)
    for row_y in (0.28, 0.56, 0.84, 1.12):
        for col_i in range(4):
            sx = gate_x + 0.09 + col_i * 0.12
            add_box_3d(c, sx, row_y, 0.095, 0.03, 0.03, 0.018, brass, brass)

    # Shallow inner courtyard glimpse behind gate (2nd-floor balcony railing + canopy)
    add_box_3d(c, gate_x - 0.30, 1.60, -0.95, 1.35, 0.85, 0.22, wall_shade, wall_warm)
    add_tile_roof(c, gate_x - 0.30, -0.95, 1.55, 0.65, 2.38, 2.75, rib_step=0.16)
    # Wooden balcony railing visible above gate
    for rx in range(7):
        add_post(c, gate_x - 0.72 + rx * 0.14, -0.78, 1.62, 1.98, r=0.015, col=wood_dark)
    add_beam_3d(c, (gate_x - 0.76, 1.98, -0.78), (gate_x + 0.16, 1.98, -0.78), 0.02, 0.02, wood, wood_dark)

    # 5 red-tasseled spears (红缨长矛) leaning diagonally against west wall
    for i in range(5):
        sx = -0.68 - i * 0.44
        add_beam_3d(c, (sx + 0.16, 0.0, 0.42), (sx, 1.72, 0.15), 0.012, 0.012, wood_light, wood)
        # Iron spearhead & crimson tassel
        add_box_3d(c, sx - 0.01, 1.70, 0.14, 0.03, 0.14, 0.018, tile_mid, tile_dark)
        add_box_3d(c, sx, 1.60, 0.15, 0.06, 0.10, 0.04, crimson, crimson_dk)

    # Furled dark ceremonial umbrella (收拢仪仗大伞) + 2 staff poles leaning at east gatepost
    add_beam_3d(c, (gate_x + 0.88, 0.0, 0.34), (gate_x + 0.82, 1.65, 0.18), 0.018, 0.018, wood_dark, wood)
    add_box_3d(c, gate_x + 0.83, 0.96, 0.22, 0.14, 0.62, 0.14, umbrella_col, umbrella_col, umbrella_lt)
    add_beam_3d(c, (gate_x + 1.06, 0.0, 0.36), (gate_x + 0.98, 1.58, 0.18), 0.013, 0.013, wood, wood_dark)

    # Twisted bare/sparse courtyard tree just east of gatepost
    add_willow_tree(c, gate_x + 1.48, 0.42, height=2.25, trunk_r=0.16, lean_x=0.14, seed=4072, dense=False)

    # 6 lounging / chatting / nodding-off guards (7th is supine sleeper child!)
    # East side: 1 black-capped robed guard sitting knees-hugged + 2 nodding off by tree
    add_box_3d(c, gate_x + 0.56, 0.0, 0.62, 0.28, 0.20, 0.24, wood_light, wood)
    add_person(c, gate_x + 0.56, 0.02, 0.62, yaw=-1.3, coat=robe_brown, hat=hair, scale=0.92, pose='sit')
    add_person(c, gate_x + 1.05, 0.0, 0.72, yaw=-1.9, coat=robe_ochre, hat=hair, scale=0.90, pose='doze')
    add_person(c, gate_x + 1.68, 0.0, 0.58, yaw=-1.5, coat=robe_blue, hat=hair, scale=0.88, pose='doze')

    # West of gate steps: 2 guards sitting side-by-side on long wooden chest/bench chatting
    add_box_3d(c, -0.82, 0.0, 0.64, 0.78, 0.22, 0.32, wood_light, wood, wood_dark)
    add_person(c, -0.62, 0.04, 0.64, yaw=-1.8, coat=robe_cream, hat=hair, scale=0.92, pose='sit', bare_chest=True)
    add_person(c, -1.00, 0.04, 0.64, yaw=-1.2, coat=robe_blue, hat=hair, scale=0.92, pose='sit')

    # Far west wall: 1 guard sitting cross-legged hugging knees
    add_person(c, -1.88, 0.0, 0.62, yaw=-1.4, coat=robe_ochre, hat=hair, scale=0.90, pose='doze')

    ob = c.export('mansion_gate_body')
    ob.parent = root

    # Animated child 1: Pale saddled horse inside the courtyard glimpsed above the gate/east wall
    hc = Card()
    add_quadruped(hc, 0.0, 0.0, 0.0, yaw=pi, body_col=horse_pale, dark_col=horse_shade, scale=0.95,
                  kind='horse', saddle=True)
    hob = hc.export('mansion_gate_horse')
    hob.parent = root
    hob.location = (gate_x + 0.72, 0.75, 1.56)  # glimpsed clearly above east wall/gatehouse!

    # Animated child 2: Famous supine sleeping guard lying flat on his back at far west end
    sc = Card()
    add_person(sc, 0.0, 0.0, 0.0, yaw=0.08, coat=robe_cream, hat=hair, scale=0.95, pose='supine')
    sob = sc.export('mansion_gate_sleeper')
    sob.parent = root
    sob.location = (-2.62, -0.78, 0.0)  # Three.js (-2.62, 0.0, +0.78)

    return root


def build_ditch_bridge():
    """Low gently arched single-span wooden ditch bridge crossing DITCH_Z = -2.65."""
    root = group('ditch_bridge')
    c = Card()

    bw = 1.28   # width along x (walkable width)
    span = 0.96 # span along z across ditch
    segs = 6
    arch_h = 0.14
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        z0, z1 = -span / 2 + t0 * span, -span / 2 + t1 * span
        y0 = arch_h * sin(pi * t0)
        y1 = arch_h * sin(pi * t1)
        # Deck plank
        col = wood_light if i % 2 == 0 else bamboo
        c.panel([(-bw / 2, y0 + 0.03, z0), (bw / 2, y0 + 0.03, z0),
                 (bw / 2, y1 + 0.03, z1), (-bw / 2, y1 + 0.03, z1)], col)
        # Side arch stringers
        for sx in (-bw / 2, bw / 2):
            c.panel([(sx, y0 - 0.04, z0), (sx, y0 + 0.05, z0),
                     (sx, y1 + 0.05, z1), (sx, y1 - 0.04, z1)], wood_dark)
    # 4 low timber abutment posts
    for sx in (-bw / 2 - 0.03, bw / 2 + 0.03):
        for sz in (-span / 2, span / 2):
            add_post(c, sx, sz, 0.0, 0.24, r=0.032, col=wood_dark)

    ob = c.export('ditch_bridge_body')
    ob.parent = root
    return root


def build_south_flag_shops():
    """South row of low-profile grey-tile roofs (y <= 1.80) + peeking scholar + SE umbrella."""
    root = group('south_flag_shops')
    c = Card()

    # 3 staggered low-profile grey-tile roofs along x: -2.8 .. +2.8
    # Main center hall
    add_box_3d(c, 0.0, 0.0, 0.25, 2.6, 0.95, 1.35, wall_shade, wall_warm)
    add_tile_roof(c, 0.0, 0.25, 2.85, 1.65, 0.94, 1.56, rib_step=0.16)
    # West higher-ridge gable wing (capped at y <= 1.78)
    add_box_3d(c, -2.05, 0.0, 0.15, 1.75, 1.05, 1.30, wall_shade, wall_warm)
    add_tile_roof(c, -2.05, 0.15, 1.95, 1.55, 1.04, 1.74, rib_step=0.16)
    # East angled tile roof wing
    add_box_3d(c, 2.05, 0.0, 0.35, 1.85, 0.88, 1.35, wall_shade, wall_warm)
    add_tile_roof(c, 2.05, 0.35, 2.05, 1.60, 0.86, 1.48, rib_step=0.16)

    # Peeking black-capped white-robed scholar behind the center ridge
    add_person(c, 0.65, 0.96, -0.35, yaw=pi / 2, coat=paper_white, hat=hair, scale=0.92, pose='stand')

    # Dark flat-top round umbrella at SE corner (linking to 04-06)
    add_umbrella(c, 2.45, -0.85, pole_h=0.92, radius=0.58, dome_h=0.14, flat_top=True, col=umbrella_col, col_lt=umbrella_lt)

    ob = c.export('south_flag_shops_body')
    ob.parent = root
    return root


def build_wine_flag():
    """Tall slanted wooden pole with iconic 3-vertical-stripe cloth wine banner."""
    root = group('wine_flag')
    c = Card()

    # Tall slanted wooden pole + stone base
    add_box_3d(c, 0.0, 0.0, 0.0, 0.22, 0.16, 0.22, tile_mid, tile)
    add_beam_3d(c, (0.0, 0.12, 0.0), (0.08, 2.45, -0.18), 0.026, 0.026, wood, wood_dark)
    # Diagonal top crossbar
    add_beam_3d(c, (-0.12, 2.18, -0.14), (0.62, 2.42, -0.22), 0.018, 0.018, wood_dark, wood)
    ob = c.export('wine_flag_pole')
    ob.parent = root

    # Animated banner pivot hanging from crossbar
    fc = Card()
    # 3 crisp vertical stripes: cream | dark indigo-slate | ochre/cream
    bw, bh = 0.56, 1.02
    s_w = bw / 3.0
    stripes = [
        (0.0, paper_white),
        (s_w, flag_stripe_dk),
        (2 * s_w, flag_stripe_mid),
    ]
    for sx, scol in stripes:
        fc.panel([(sx, 0.0, 0.0), (sx + s_w, 0.0, 0.0),
                  (sx + s_w, -bh, 0.03), (sx, -bh, 0.03)], scol)
    # Subtle dark border edge at bottom
    fc.panel([(0.0, -bh, 0.03), (bw, -bh, 0.03), (bw, -bh - 0.035, 0.032), (0.0, -bh - 0.035, 0.032)], wood_dark)
    fob = fc.export('wine_flag_banner')
    fob.parent = root
    fob.location = (0.04, 0.16, 2.24)  # Blender (x, -z, y) -> Three.js (0.04, 2.24, -0.16)
    return root


# ==================================================================================================
# 04-08 ASSETS
# ==================================================================================================

def add_square_sedan(c, cx, cz):
    """Black-top openwork lattice square Song sedan (黑顶木格窗方轿) with carrying poles."""
    sw, sh, sd = 0.52, 0.92, 0.46
    y_base = 0.24
    # Lower solid wood dado panels
    add_box_3d(c, cx, y_base, cz, sw, 0.34, sd, sedan_body, sedan_body, wood_dark)
    # 4 corner posts for upper openwork lattice windows
    for sx in (-sw / 2 + 0.025, sw / 2 - 0.025):
        for sz in (-sd / 2 + 0.025, sd / 2 - 0.025):
            add_post(c, cx + sx, cz + sz, y_base + 0.34, y_base + sh, r=0.022, col=wood_dark)
    # Lattice window muntins on front (+z) and back (-z)
    for sz in (-sd / 2 + 0.01, sd / 2 - 0.01):
        for mx in (-0.12, 0.0, 0.12):
            add_post(c, cx + mx, cz + sz, y_base + 0.34, y_base + sh - 0.04, r=0.009, col=wood)
        for my in (y_base + 0.52, y_base + 0.70):
            add_beam_3d(c, (cx - sw / 2 + 0.03, my, cz + sz), (cx + sw / 2 - 0.03, my, cz + sz), 0.009, 0.009, wood)
    # Arched black sedan roof (黑顶)
    add_box_3d(c, cx, y_base + sh, cz, sw + 0.06, 0.08, sd + 0.06, sedan_top, sedan_top)
    add_box_3d(c, cx, y_base + sh + 0.08, cz, sw - 0.06, 0.07, sd - 0.06, sedan_top, ink)
    # Long twin horizontal carrying poles extending east & west (cleanly separated between twin sedans)
    for sz in (-sd / 2 - 0.04, sd / 2 + 0.04):
        add_beam_3d(c, (cx - 0.64, y_base + 0.18, cz + sz), (cx + 0.64, y_base + 0.18, cz + sz),
                    0.016, 0.016, wood_light, wood)


def build_dual_sedans():
    """North-lane westbound dual-sedan procession (x span ~4.4u, z compact)."""
    root = group('dual_sedans')
    c = Card()

    # West front: lead groom + saddled horse heading west (yaw = pi)
    add_quadruped(c, -1.95, 0.0, 0.02, yaw=pi, body_col=horse_pale, dark_col=horse_shade, scale=0.88,
                  kind='horse', saddle=True)
    add_person(c, -1.62, 0.0, 0.24, yaw=pi, coat=robe_cream, hat=hair, scale=0.92, pose='stand')
    add_person(c, -1.78, 0.0, -0.24, yaw=pi, coat=robe_dark, hat=hair, scale=0.90, pose='stand')

    # Robed steward with small square sedan stool
    add_person(c, -1.16, 0.0, 0.08, yaw=pi, coat=robe_cream, hat=hair, scale=0.95, pose='stand')
    add_box_3d(c, -1.36, 0.0, 0.12, 0.16, 0.18, 0.16, wood_light, wood)

    # Bearers & escort
    add_person(c, -0.02, 0.0, 0.02, yaw=pi, coat=robe_cream, hat=hair, scale=0.92, pose='lean_fwd', sash=robe_dark)
    add_person(c, 0.16, 0.0, -0.26, yaw=pi, coat=robe_dark, hat=hair, scale=0.92, pose='stand')
    add_person(c, 1.38, 0.0, 0.02, yaw=pi, coat=robe_ochre, hat=hair, scale=0.92, pose='lean_fwd', sash=cream)

    # Trailing porters carrying rectangular gift boxes & bundles (east tail)
    add_person(c, 1.82, 0.0, 0.06, yaw=pi, coat=robe_blue, hat=hair, scale=0.92, pose='stand')
    add_beam_3d(c, (1.58, 0.44, 0.08), (2.08, 0.44, 0.08), 0.014, 0.014, wood_light, wood)
    add_box_3d(c, 1.62, 0.14, 0.08, 0.22, 0.18, 0.16, crimson, crimson_dk)
    add_box_3d(c, 2.04, 0.14, 0.08, 0.22, 0.18, 0.16, crimson, crimson_dk)

    add_person(c, 2.24, 0.0, 0.20, yaw=pi, coat=robe_cream, hat=hair, scale=0.90, pose='stand')
    add_beam_3d(c, (2.02, 0.44, 0.22), (2.48, 0.44, 0.22), 0.014, 0.014, wood, wood_dark)
    add_box_3d(c, 2.44, 0.16, 0.22, 0.20, 0.20, 0.18, bamboo, bamboo_dark)

    ob = c.export('dual_sedans_body')
    ob.parent = root

    # Front sedan (animated subtle sway child)
    fc = Card()
    add_square_sedan(fc, 0.0, 0.0)
    fob = fc.export('dual_sedans_front')
    fob.parent = root
    fob.location = (-0.66, 0.0, 0.0)

    # Rear sedan (animated subtle sway child)
    rc = Card()
    add_square_sedan(rc, 0.0, 0.0)
    rob = rc.export('dual_sedans_rear')
    rob.parent = root
    rob.location = (0.76, 0.0, 0.0)

    return root


def build_bamboo_ox_cart():
    """South-lane eastbound (+x) double-ox cart with diamond-woven arched bamboo-mat canopy."""
    root = group('bamboo_ox_cart')
    c = Card()

    # Cart bed & rear vertical wooden-slat tailgate (cart centered around x = -0.65)
    cx = -0.65
    add_box_3d(c, cx, 0.38, 0.0, 1.24, 0.10, 0.72, wood_light, wood, wood_dark)
    # Cargo sacks visible inside rear
    add_box_3d(c, cx - 0.18, 0.48, 0.0, 0.48, 0.30, 0.52, cream, bamboo_light)
    # Rear vertical wooden-slat tailgate
    for sz in (-0.28, -0.14, 0.0, 0.14, 0.28):
        add_post(c, cx - 0.60, sz, 0.46, 0.96, r=0.016, col=wood_dark)
    add_beam_3d(c, (cx - 0.60, 0.94, -0.32), (cx - 0.60, 0.94, 0.32), 0.018, 0.018, wood, wood_dark)

    # High spoked wooden wheels on north (-z) and south (+z) sides
    add_spoked_wheel(c, cx, 0.40, 0.40, radius=0.40, spokes=10)
    add_spoked_wheel(c, cx, 0.40, -0.40, radius=0.40, spokes=10)
    # Axle & forward draft shafts
    add_beam_3d(c, (cx, 0.40, -0.44), (cx, 0.40, 0.44), 0.025, 0.025, wood_dark)
    for sz in (-0.26, 0.26):
        add_beam_3d(c, (cx + 0.56, 0.42, sz), (cx + 1.55, 0.46, sz * 0.85), 0.020, 0.020, wood, wood_dark)

    # Arched diamond-woven bamboo-mat canopy (distinct from 04-06 felt-tassel canopy!)
    arch_segs = 8
    r_z = 0.42
    r_y = 0.56
    y_base = 0.78
    len_c = 1.32
    for i in range(arch_segs):
        a0 = pi * i / arch_segs
        a1 = pi * (i + 1) / arch_segs
        z0, y0 = -r_z * cos(a0), y_base + r_y * sin(a0)
        z1, y1 = -r_z * cos(a1), y_base + r_y * sin(a1)
        col = bamboo if i % 2 == 0 else bamboo_light
        c.panel([
            (cx - len_c / 2, y0, z0),
            (cx + len_c / 2, y0, z0),
            (cx + len_c / 2, y1, z1),
            (cx - len_c / 2, y1, z1),
        ], col)
        # Criss-cross diamond bamboo weave strips offset +0.014 outward
        nz = -cos((a0 + a1) * 0.5) * 0.014
        ny = sin((a0 + a1) * 0.5) * 0.014
        for k in range(5):
            kx0 = cx - len_c / 2 + k * (len_c / 5)
            kx1 = kx0 + (len_c / 5)
            c.panel([
                (kx0, y0 + ny, z0 + nz),
                (kx0 + 0.036, y0 + ny, z0 + nz),
                (kx1, y1 + ny, z1 + nz),
                (kx1 - 0.036, y1 + ny, z1 + nz),
            ], bamboo_dark)
            # Counter-diagonal strip offset slightly further (+0.004) so zero coplanar overlap
            c.panel([
                (kx1 - 0.036, y0 + ny * 1.25, z0 + nz * 1.25),
                (kx1, y0 + ny * 1.25, z0 + nz * 1.25),
                (kx0 + 0.036, y1 + ny * 1.25, z1 + nz * 1.25),
                (kx0, y1 + ny * 1.25, z1 + nz * 1.25),
            ], bamboo_dark)

    # Rear pusher leaning forward behind tailgate
    add_person(c, cx - 0.84, 0.0, 0.08, yaw=0.0, coat=robe_cream, hat=hair, scale=0.90, pose='lean_fwd')
    # South-side driver walking alongside oxen raising hand
    add_person(c, 0.25, 0.0, 0.44, yaw=0.05, coat=robe_cream, hat=hair, scale=0.94,
               pose='run', bare_chest=True, sash=robe_dark)

    # Rear ox (closer to cart, x = 0.48)
    add_quadruped(c, 0.48, 0.0, -0.04, yaw=0.0, body_col=ox_col, dark_col=ox_dark, scale=0.95, kind='ox')

    ob = c.export('bamboo_ox_cart_body')
    ob.parent = root

    # Lead ox (front east, x = 1.48) as animated child for gentle head/stride bob
    oc = Card()
    add_quadruped(oc, 0.0, 0.0, 0.0, yaw=0.0, body_col=ox_belly, dark_col=ox_col, scale=1.0, kind='ox')
    oob = oc.export('bamboo_ox_cart_lead_ox')
    oob.parent = root
    oob.location = (1.48, 0.02, 0.0)

    return root


def build_wandering_monk():
    """Iconic bald bearded wandering monk in flowing wide-sleeved kasaya robe."""
    root = group('wandering_monk')
    c = Card()
    add_person(c, 0.0, 0.0, 0.0, yaw=pi, coat=robe_monk, hat=None, scale=1.02, pose='monk')
    ob = c.export('wandering_monk_body')
    ob.parent = root
    return root


def build_fan_man():
    """Pointed-hat man waving a round palm fan + 2 chatting townsfolk + donkey & driver."""
    root = group('fan_man')
    c = Card()
    add_person(c, 0.0, 0.0, 0.0, yaw=-0.15, coat=robe_cream, hat=None, scale=0.98,
               pose='stand', pointed_hat=True)
    # 2 chatting townsfolk & donkey slightly west/north
    add_person(c, -0.42, 0.0, -0.22, yaw=0.6, coat=robe_blue, hat=hair, scale=0.92, pose='stand')
    add_person(c, -0.66, 0.0, -0.14, yaw=-0.4, coat=robe_ochre, hat=hair, scale=0.92, pose='stand')
    add_quadruped(c, -0.34, 0.0, 0.28, yaw=0.1, body_col=donkey_col, dark_col=donkey_dk, scale=0.82, kind='donkey')
    ob = c.export('fan_man_body')
    ob.parent = root

    # Round palm fan (圆蒲扇) as animated child!
    fc = Card()
    add_post(fc, 0.0, 0.0, -0.06, 0.05, r=0.008, col=wood_dark)
    pts = oval(0.0, 0.13, 0.095, 0.095, steps=10)
    fc.panel([(u, v, 0.0) for u, v in pts], bamboo_light)
    fob = fc.export('fan_man_fan')
    fob.parent = root
    fob.location = (0.12, -0.11, 0.34)
    return root


def build_running_boy():
    """Black-capped short-tunic servant boy sprinting forward with swinging arms."""
    root = group('running_boy')
    c = Card()
    add_person(c, 0.0, 0.0, 0.0, yaw=0.12, coat=robe_cream, hat=hair, scale=0.86, pose='run', sash=robe_dark)
    ob = c.export('running_boy_body')
    ob.parent = root
    return root


def build_west_ox_cart_half():
    """Leading half of 2nd ox-cart entering from the west (ox + 2 rope-pulling farmers)."""
    root = group('west_ox_cart_half')
    c = Card()
    add_quadruped(c, 0.35, 0.0, 0.0, yaw=0.08, body_col=ox_col, dark_col=ox_dark, scale=0.94, kind='ox')
    add_person(c, -0.22, 0.0, 0.24, yaw=0.15, coat=robe_ochre, hat=hair, scale=0.92, pose='lean_fwd')
    add_person(c, -0.46, 0.0, -0.18, yaw=0.05, coat=robe_blue, hat=hair, scale=0.92, pose='lean_fwd')
    # Draft shafts extending west
    for sz in (-0.20, 0.20):
        add_beam_3d(c, (-0.55, 0.38, sz), (0.28, 0.42, sz), 0.018, 0.018, wood, wood_dark)
    ob = c.export('west_ox_cart_half_body')
    ob.parent = root
    return root


def build_west_edge_awning():
    """West-edge diamond bamboo awning + big round umbrella + tethered donkey."""
    root = group('west_edge_awning')
    c = Card()
    # Slanted diamond bamboo awning
    for sx in (-0.55, 0.45):
        add_post(c, sx, -0.35, 0.0, 1.22, r=0.024, col=wood)
        add_post(c, sx, 0.35, 0.0, 1.02, r=0.024, col=wood)
    c.panel([(-0.62, 1.02, 0.42), (0.52, 1.02, 0.42), (0.52, 1.24, -0.42), (-0.62, 1.24, -0.42)], bamboo)
    # Big round umbrella beside awning
    add_umbrella(c, 0.12, 0.48, pole_h=0.86, radius=0.46, dome_h=0.14, flat_top=False, col=bamboo_dark, col_lt=bamboo)
    # Tethered donkey + seated vendor
    add_quadruped(c, 0.24, 0.0, -0.05, yaw=-0.4, body_col=donkey_col, dark_col=donkey_dk, scale=0.80, kind='donkey')
    add_person(c, -0.25, 0.0, 0.05, yaw=0.2, coat=robe_cream, hat=hair, scale=0.90, pose='sit')
    ob = c.export('west_edge_awning_body')
    ob.parent = root
    return root


def build_nw_pig_alley():
    """NW city-wall alley: 5 plump little pigs, flat-basket farmer, 3 firewood donkeys, open corner shop."""
    root = group('nw_pig_alley')
    c = Card()

    # Shallow open corner shop at alley head (north-back, local z = -1.25)
    add_box_3d(c, 0.35, 0.0, -1.35, 1.55, 1.05, 0.58, wall_shade, wall_warm)
    add_tile_roof(c, 0.35, -1.35, 1.72, 0.85, 1.04, 1.48, rib_step=0.16)
    # Front bamboo awning & stacked baskets + shopkeeper
    c.panel([(-0.35, 0.88, -0.68), (1.05, 0.88, -0.68), (1.05, 1.05, -1.06), (-0.35, 1.05, -1.06)], bamboo)
    for bx in (-0.15, 0.08, 0.32):
        add_box_3d(c, bx, 0.0, -0.82, 0.18, 0.16, 0.18, bamboo_light, bamboo)
    add_person(c, 0.55, 0.0, -0.95, yaw=-pi / 2, coat=robe_dark, hat=hair, scale=0.90, pose='stand')

    # 3 firewood-laden donkeys walking in file + robed bystander
    for i, (dx, dz) in enumerate([(0.55, -0.15), (0.18, -0.30), (-0.18, -0.45)]):
        add_quadruped(c, dx, 0.0, dz, yaw=-0.35, body_col=donkey_col, dark_col=donkey_dk,
                      scale=0.78, kind='donkey', firewood=True)
    add_person(c, -0.45, 0.0, -0.78, yaw=-0.4, coat=robe_ochre, hat=hair, scale=0.90, pose='stand')

    # Flat-basket carrying farmer (挑大扁筐农夫)
    add_person(c, -0.75, 0.0, 0.52, yaw=1.1, coat=robe_cream, hat=hair, scale=0.92, pose='stand')
    add_beam_3d(c, (-1.12, 0.44, 0.62), (-0.38, 0.44, 0.42), 0.014, 0.014, wood, wood_dark)
    add_box_3d(c, -1.08, 0.16, 0.60, 0.28, 0.09, 0.28, bamboo_light, bamboo)
    add_box_3d(c, -0.42, 0.16, 0.44, 0.28, 0.09, 0.28, bamboo_light, bamboo)

    # Overhanging willow tree at west edge of alley above the pigs
    add_willow_tree(c, -1.55, -0.35, height=2.20, trunk_r=0.16, lean_x=0.22, seed=4081, dense=False)

    ob = c.export('nw_pig_alley_body')
    ob.parent = root

    # 5 plump little pigs trotting in a cluster (animated child!)
    pc = Card()
    pig_spots = [
        (-0.22, -0.18, -0.42, 0.95),
        (0.05, -0.24, -0.35, 1.02),
        (0.24, -0.05, -0.50, 0.90),
        (-0.08, 0.08, -0.38, 0.98),
        (0.16, 0.16, -0.45, 0.88),
    ]
    for px, pz, pyaw, psc in pig_spots:
        add_quadruped(pc, px, 0.0, pz, yaw=pyaw, body_col=pig_col, dark_col=pig_dk, scale=psc, kind='pig')
    pob = pc.export('nw_pig_alley_pigs')
    pob.parent = root
    pob.location = (-1.15, 0.35, 0.0)  # Three.js (-1.15, 0.0, -0.35)

    return root


def add_song_pine(c, cx, cz, scale=1.0, yaw=0.0):
    """Song Dynasty ink-paper pine tree (透空放射状车轮松针苍松) using add_beam_3d."""
    pine_bark = '5b412c'
    pine_bark_dk = '3c2a1c'
    needle_dk = '2a3c2a'
    needle_md = '3a4f34'
    needle_lt = '4b613e'
    cy, sy = cos(yaw), sin(yaw)

    def pt(lx, ly, lz):
        return (cx + (lx * cy - lz * sy) * scale, ly * scale, cz + (lx * sy + lz * cy) * scale)

    # Gnarled S-curving trunk + flared roots
    add_beam_3d(c, pt(0.0, 0.0, 0.0), pt(0.07, 0.65, -0.05), 0.13 * scale, 0.13 * scale, pine_bark, pine_bark_dk)
    add_beam_3d(c, pt(0.07, 0.63, -0.05), pt(-0.05, 1.32, 0.06), 0.10 * scale, 0.10 * scale, pine_bark, pine_bark_dk)
    add_beam_3d(c, pt(-0.05, 1.30, 0.06), pt(0.05, 1.92, -0.02), 0.075 * scale, 0.075 * scale, pine_bark_dk, pine_bark_dk)
    add_beam_3d(c, pt(0.05, 1.88, -0.02), pt(0.01, 2.26, 0.02), 0.05 * scale, 0.05 * scale, pine_bark_dk, pine_bark_dk)
    for ang in (0.3, 2.1, 3.9, 5.4):
        add_beam_3d(c, pt(0.0, 0.16, 0.0), pt(0.16 * cos(ang), 0.0, 0.16 * sin(ang)), 0.05 * scale, 0.045 * scale, pine_bark_dk, pine_bark_dk)

    def add_burst(bx, by, bz, rad, n_rays=14, col=needle_md, tilt=0.0):
        hub = pt(bx, by, bz)
        for i in range(n_rays):
            a = (i / n_rays) * 2.0 * pi + tilt
            r_len = rad * (0.86 + 0.18 * sin(i * 2.3 + tilt))
            rise = r_len * (0.24 + 0.08 * cos(i * 1.7))
            end = pt(bx + r_len * cos(a), by + rise, bz + r_len * sin(a))
            cn = col if i % 2 == 0 else needle_dk
            add_beam_3d(c, hub, end, 0.018 * scale, 0.016 * scale, cn, needle_dk)
        n_in = max(8, n_rays - 4)
        hub_hi = pt(bx, by + 0.015, bz)
        for i in range(n_in):
            a = ((i + 0.5) / n_in) * 2.0 * pi + tilt * 1.3
            r_len = rad * 0.65
            end = pt(bx + r_len * cos(a), by + r_len * 0.56, bz + r_len * sin(a))
            add_beam_3d(c, hub_hi, end, 0.016 * scale, 0.014 * scale, needle_lt, needle_md)

    boughs = [
        ((0.04, 0.96, -0.02), (0.46, 1.10, 0.16), [((0.34, 0.08, 0.15), 0.40, 14, needle_dk, 0.1), ((0.16, 0.18, -0.20), 0.34, 12, needle_md, 0.7)]),
        ((0.01, 1.12, 0.02), (-0.50, 1.26, -0.14), [((-0.34, 0.08, -0.14), 0.42, 14, needle_md, 0.4), ((-0.14, 0.18, 0.22), 0.34, 12, needle_dk, 1.1)]),
        ((-0.02, 1.38, 0.04), (0.18, 1.54, -0.44), [((0.16, 0.10, -0.28), 0.38, 13, needle_dk, 0.3), ((-0.22, 0.14, -0.16), 0.32, 11, needle_md, 0.9)]),
        ((-0.02, 1.52, 0.04), (-0.18, 1.66, 0.42), [((-0.16, 0.10, 0.26), 0.38, 13, needle_md, 0.6), ((0.22, 0.14, 0.16), 0.32, 11, needle_dk, 1.3)]),
        ((0.03, 1.82, -0.01), (0.38, 1.98, -0.20), [((0.24, 0.10, -0.12), 0.36, 13, needle_md, 0.2)]),
        ((0.03, 1.94, 0.00), (-0.34, 2.10, 0.14), [((-0.22, 0.10, 0.10), 0.36, 13, needle_md, 0.5)]),
    ]
    for start, mid, forks in boughs:
        add_beam_3d(c, pt(*start), pt(*mid), 0.05 * scale, 0.046 * scale, pine_bark_dk, pine_bark_dk)
        for off, rad, nr, col, tilt in forks:
            tip = (mid[0] + off[0], mid[1] + off[1], mid[2] + off[2])
            add_beam_3d(c, pt(*mid), pt(*tip), 0.03 * scale, 0.028 * scale, pine_bark_dk, pine_bark_dk)
            add_burst(tip[0], tip[1], tip[2], rad, n_rays=nr, col=col, tilt=tilt)
    add_burst(0.01, 2.28, 0.02, 0.42, n_rays=15, col=needle_md, tilt=0.25)
    add_burst(-0.18, 2.16, -0.14, 0.32, n_rays=11, col=needle_dk, tilt=0.85)


def build_ne_willows():
    """Cluster of 3 staggered Song ink-paper pine trees along the north ditch & Mansion Gate (04-07/08)."""
    root = group('ne_willows')
    c = Card()
    add_song_pine(c, 0.95, 0.0, scale=1.18, yaw=0.25)
    add_song_pine(c, -0.15, -0.25, scale=1.06, yaw=-0.85)
    add_song_pine(c, -1.25, -0.15, scale=0.94, yaw=1.40)
    ob = c.export('ne_willows_body')
    ob.parent = root
    return root


def build_south_west_foreground():
    """04-08 South foreground: low grey-tile roof (y <= 1.80), SE trees + bamboo grove, umbrella & tree-gap eatery."""
    root = group('south_west_foreground')
    c = Card()

    # SW low-profile grey-tile roof with ridge finials (y <= 1.76)
    add_box_3d(c, -1.65, 0.0, 0.25, 2.55, 0.98, 1.45, wall_shade, wall_warm)
    add_tile_roof(c, -1.65, 0.25, 2.75, 1.75, 0.96, 1.72, rib_step=0.16)

    # SE dark umbrella & rear roof peek
    add_umbrella(c, 0.35, -0.65, pole_h=0.88, radius=0.52, dome_h=0.14, flat_top=True, col=umbrella_col, col_lt=umbrella_lt)
    add_box_3d(c, 1.65, 0.0, 0.55, 1.75, 0.86, 1.15, wall_shade, wall_warm)
    add_tile_roof(c, 1.65, 0.55, 1.92, 1.35, 0.84, 1.46, rib_step=0.16)

    # SE tree-gap open eatery (方桌条凳与 3 名食客)
    add_box_3d(c, 2.15, 0.42, -0.25, 0.62, 0.04, 0.46, wood_light, wood)
    for lx in (1.90, 2.40):
        for lz in (-0.42, -0.08):
            add_post(c, lx, lz, 0.0, 0.42, r=0.018, col=wood_dark)
    add_box_3d(c, 2.15, 0.22, -0.62, 0.58, 0.04, 0.18, wood_light, wood)
    add_box_3d(c, 2.15, 0.22, 0.12, 0.58, 0.04, 0.18, wood_light, wood)
    add_person(c, 2.02, 0.04, -0.62, yaw=-pi / 2, coat=robe_cream, hat=hair, scale=0.88, pose='sit')
    add_person(c, 2.32, 0.04, -0.62, yaw=-pi / 2, coat=robe_blue, hat=hair, scale=0.88, pose='sit')
    add_person(c, 2.15, 0.04, 0.12, yaw=pi / 2, coat=robe_ochre, hat=hair, scale=0.88, pose='sit')

    # SE Song pine & cut-paper bamboo grove (苍松与翠竹)
    add_song_pine(c, 0.85, -0.15, scale=0.96, yaw=-0.45)
    rng = Random(4086)
    for i in range(9):
        bx = 0.05 + i * 0.22 + rng.uniform(-0.05, 0.05)
        bz = -0.35 + rng.uniform(-0.28, 0.28)
        bh = rng.uniform(1.35, 1.95)
        add_post(c, bx, bz, 0.0, bh, r=0.012, col=bamboo_leaf)
        # Sharp cut-paper bamboo leaf fans
        for ly in (bh * 0.58, bh * 0.78, bh * 0.94):
            for dir_l in (-1, 1):
                c.panel([
                    (bx, ly, bz),
                    (bx + dir_l * 0.18, ly + 0.05, bz + 0.02),
                    (bx + dir_l * 0.22, ly - 0.02, bz + 0.02),
                ], bamboo_leaf if dir_l > 0 else bamboo_leaf_lt)

    ob = c.export('south_west_foreground_body')
    ob.parent = root
    return root


# ---- Quick Cycles CPU Close-up Self-Check Renderer -----------------------------------------------
def render_closeups(render_dir):
    render_dir = Path(render_dir)
    render_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 18
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640

    # Hook up vertex color attribute 'ink' to paper material so Cycles renders actual colors
    mat = bpy.data.materials.get('paper')
    if mat:
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.inputs['Roughness'].default_value = 0.88
        vcol = nt.nodes.new('ShaderNodeAttribute')
        vcol.attribute_name = 'ink'
        nt.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # Warm parchment world & sun light
    scene.world = bpy.data.worlds.new('paper_world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.86, 0.80, 0.66, 1.0)
    bg.inputs['Strength'].default_value = 0.75

    sun = bpy.data.lights.new('sun', type='SUN')
    sun.energy = 2.6
    sun_ob = bpy.data.objects.new('sun', sun)
    bpy.context.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (0.65, 0.25, -0.55)

    cam = bpy.data.cameras.new('cam')
    cam.lens = 42
    cam_ob = bpy.data.objects.new('cam', cam)
    bpy.context.collection.objects.link(cam_ob)
    scene.camera = cam_ob

    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.005))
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
        ('fortune_stall', (0.35, -3.15, 1.35), (0.0, 0.0, 0.78)),
        ('mansion_gate', (-0.35, -5.65, 2.35), (-0.15, 0.0, 0.95)),
        ('dual_sedans', (0.15, -4.65, 1.85), (0.15, 0.0, 0.65)),
        ('bamboo_ox_cart', (0.65, -3.45, 1.45), (0.10, 0.0, 0.65)),
    ]
    for name, cam_pos, target_pt in views:
        set_visibility(name)
        cam_ob.location = cam_pos
        direction = Vector(target_pt) - Vector(cam_pos)
        cam_ob.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / f'track_d_{name}.png')
        bpy.ops.render.render(write_still=True)
        print(f'Rendered closeup: {render_dir / f"track_d_{name}.png"}')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    build_giant_ancient_willow()
    build_dozing_man()
    build_fortune_stall()
    build_mansion_gate()
    build_ditch_bridge()
    build_south_flag_shops()
    build_wine_flag()
    build_dual_sedans()
    build_bamboo_ox_cart()
    build_wandering_monk()
    build_fan_man()
    build_running_boy()
    build_west_ox_cart_half()
    build_west_edge_awning()
    build_nw_pig_alley()
    build_ne_willows()
    build_south_west_foreground()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        render_closeups(sys.argv[idx + 1])

    if '--check' in sys.argv:
        verify_glb(OUT, [
            'giant_ancient_willow', 'giant_ancient_willow_body',
            'dozing_man', 'dozing_man_body',
            'fortune_stall', 'fortune_stall_body', 'fortune_stall_master', 'fortune_stall_plaques',
            'mansion_gate', 'mansion_gate_body', 'mansion_gate_horse', 'mansion_gate_sleeper',
            'ditch_bridge', 'ditch_bridge_body',
            'south_flag_shops', 'south_flag_shops_body',
            'wine_flag', 'wine_flag_pole', 'wine_flag_banner',
            'dual_sedans', 'dual_sedans_body', 'dual_sedans_front', 'dual_sedans_rear',
            'bamboo_ox_cart', 'bamboo_ox_cart_body', 'bamboo_ox_cart_lead_ox',
            'wandering_monk', 'wandering_monk_body',
            'fan_man', 'fan_man_body', 'fan_man_fan',
            'running_boy', 'running_boy_body',
            'west_ox_cart_half', 'west_ox_cart_half_body',
            'west_edge_awning', 'west_edge_awning_body',
            'nw_pig_alley', 'nw_pig_alley_body', 'nw_pig_alley_pigs',
            'ne_willows', 'ne_willows_body',
            'south_west_foreground', 'south_west_foreground_body',
        ])


if __name__ == '__main__':
    main()
