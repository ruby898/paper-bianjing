"""Build the A-grade Non-Pier Timber Arch Rainbow Bridge (无墩木拱虹桥) and north-bank stone
revetment + waterside timber corridor (桥下北岸条石护岸与临水木廊) for Chapter 03.

Coordinate convention matches src/scenes/03-rainbow-bridge/terrain.js:
  Three.js local +Z = along bridge U (North -6.2 -> South +6.2)
  Three.js local +X = across bridge V (West -1.45 -> East +1.45, facing approaching barge)
  Three.js local +Y = up (deck height 0.012 at |u|=6.2 -> 2.05 at u=0)
In Card.panel((x_three, y_up, z_three)):
  Blender X = x_three (V), Blender Y = -z_three (-U), Blender Z = y_up (Y).

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/rainbow_bridge.py -- --check
"""
import math
import sys
from pathlib import Path
from math import cos, pi, sin
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, export_glb, group, print_line, rect, stroke, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/03-rainbow-bridge/bridge.glb'

# Palette faithful to Zhang Zeduan's Song scroll & paper-craft warm stock.
wood = '6f4e37'
wood_dark = '503727'
timber_light = '9c7852'
deck_col = 'd8c398'
deck_plank = 'bfa474'
rail_red = '7b4833'
stone = 'b7ac95'
stone_line = '6d6352'
tile = '48595f'
tile_line = '334046'
ink = '3b2e26'

HALF_LEN = 6.2
ARCH_SPAN = 4.6
HALF_W = 1.45
PEAK_Y = 2.05


def deck_y(u):
    a = abs(u)
    if a >= HALF_LEN:
        return 0.012
    t = a / HALF_LEN
    return 0.012 + (PEAK_Y - 0.012) * (0.5 + 0.5 * cos(pi * t))


def arch_under_y(u):
    """Underside curve of the woven timber arch (thickest near abutments, crisp 1.77u center clearance)."""
    dy = deck_y(u)
    a = abs(u)
    if a >= ARCH_SPAN + 0.5:
        return max(0.012, dy - 0.16)
    t = a / (ARCH_SPAN + 0.5)
    thick = 0.26 + 0.14 * (t * t)
    return max(0.012, dy - thick)


def timber(c, v, half_width, u0, u1, y0, y1, height, face, top, bottom):
    """A rectangular timber with a sloping axis following the bridge or the roof."""
    l, r = v - half_width, v + half_width
    a, b, d, e = (l,y0,u0), (r,y0,u0), (r,y1,u1), (l,y1,u1)
    at, bt, dt, et = [(x,y+height,z) for x,y,z in (a,b,d,e)]
    c.panel([a,b,d,e], bottom)
    c.panel([et,dt,bt,at], top)
    for lo,hi,lo1,hi1 in ((a,at,b,bt), (b,bt,d,dt), (d,dt,e,et), (e,et,a,at)):
        c.panel([lo,hi,hi1,lo1], face)


def build_rainbow_bridge():
    root = group('rainbow_bridge')

    # ---- 1. Multi-layer Non-Pier Woven Timber Arch Structure (无墩巨木虚架主拱与桥底纵椽横梁) ----
    arch = Card()
    segs = 22
    us = [-HALF_LEN + i * (2 * HALF_LEN) / segs for i in range(segs + 1)]

    # Woven ribs alternate above and below each transverse member. The two
    # runs meet at the same beam, leaving openings through which its underside reads.
    for k in range(-8, 9):
        for i in range(3, segs-3):
            u0, u1 = us[i], us[i+1]
            def level(u, station):
                return arch_under_y(u) + (.158 if (station+k) % 2 else .002)
            timber(arch,k*.17,.065,u0,u1,level(u0,i),level(u1,i+1),.064,
                   wood, timber_light, '8e6945' if k%2 else '735233')
    for side in (-1, 1):
        for i in range(3, segs-3):
            u0, u1 = us[i], us[i+1]
            y0, y1 = deck_y(u0), deck_y(u1)
            timber(arch,side*1.40,.05,u0,u1,y0-.117,y1-.117,.111,wood,timber_light,wood_dark)
            timber(arch,side*1.43,.03,u0,u1,y0-.066,y1-.066,.025,deck_plank,timber_light,wood)
            # Angled outer chord; the transverse heads pass through this layer.
            timber(arch,side*1.45,.023,u0,u1,arch_under_y(u0),arch_under_y(u1),.071,
                   '966f48', timber_light, wood_dark)

    # Interlocking transverse cross-beams with protruding square beam-ends (原画 03-02 外露方形横梁端头)
    for k in range(1, segs):
        u = us[k]
        if abs(u) > ARCH_SPAN + 0.35:
            continue
        yt = deck_y(u) - 0.05
        yb = arch_under_y(u) + 0.02
        if yt - yb < 0.08:
            continue
        bm_h = 0.10
        ym = yb + 0.04
        # Transverse beam spanning full width + protruding 0.14 outside each outer arch rib
        v0, v1 = -HALF_W - 0.14, HALF_W + 0.14
        arch.panel([(v0, ym, u - 0.055), (v1, ym, u - 0.055), (v1, ym + bm_h, u - 0.055), (v0, ym + bm_h, u - 0.055)], wood_dark)
        arch.panel([(v0, ym, u + 0.055), (v1, ym, u + 0.055), (v1, ym + bm_h, u + 0.055), (v0, ym + bm_h, u + 0.055)], wood_dark)
        arch.panel([(v0, ym, u - 0.055), (v1, ym, u - 0.055), (v1, ym, u + 0.055), (v0, ym, u + 0.055)], wood)
        arch.panel([(v0, ym+bm_h, u-.055), (v0, ym+bm_h, u+.055),
                    (v1, ym+bm_h, u+.055), (v1, ym+bm_h, u-.055)], timber_light)
        # Protruding square end-caps with protective collar (方框护板端头) on both east & west faces
        for side in (-1, 1):
            ve = side * (HALF_W + 0.14)
            timber(arch,ve-side*.028,.028,u-.083,u+.083,ym-.027,ym-.027,.154,
                   wood_dark, timber_light, ink)
            for width, offset, col in ((.059,.003,'bd9361'),(.025,.006,wood),(.011,.009,deck_col)):
                x=ve+side*offset
                arch.panel([(x,ym+.05-width,u-width),(x,ym+.05-width,u+width),
                            (x,ym+.05+width,u+width),(x,ym+.05+width,u-width)],col)

    # Stone-faced abutment piers ONLY on dry land at |u| > 4.65 (zero piers in water!)
    for side in (-1, 1):
        u_in = side * (ARCH_SPAN + 0.05)
        u_out = side * (HALF_LEN - 0.15)
        u0, u1 = min(u_in, u_out), max(u_in, u_out)
        y0, y1 = deck_y(u0) - 0.02, deck_y(u1) - 0.02
        for vx in (-HALF_W - 0.04, HALF_W + 0.04):
            arch.panel([(vx, 0.0, u0), (vx, y0, u0), (vx, y1, u1), (vx, 0.0, u1)], stone)
        # Vertical stone-face retaining wall facing the river at u_in
        y_face = deck_y(u_in) - 0.02
        arch.panel([(-HALF_W - 0.04, 0.0, u_in), (HALF_W + 0.04, 0.0, u_in),
                    (HALF_W + 0.04, y_face, u_in), (-HALF_W - 0.04, y_face, u_in)], stone)

        for course in range(2):
            y = y_face*course/2
            z = u_in-side*.005
            if course:
                arch.panel([(-1.49,y,z), (1.49,y,z), (1.49,y+.009,z), (-1.49,y+.009,z)], stone_line)
            for j in range(6):
                x = -1.36 + j*.49 + course*.22
                arch.panel([(x,y,z), (x+.009,y,z), (x+.009,y+y_face/2,z), (x,y+y_face/2,z)], stone_line)

    arch_ob = arch.export('rainbow_bridge_arch')
    arch_ob.parent = root
    arch_ob['hinge'] = True
    arch_ob['foldAngle'] = 0.0
    arch_ob['lift'] = 0.0
    arch_ob['delay'] = 0.0

    # ---- 2. Segmented Folded Arch Deck (连续分段折板桥面) ---------------------------------------
    deck = Card()
    for i in range(segs):
        u0, u1 = us[i], us[i + 1]
        y0, y1 = deck_y(u0), deck_y(u1)
        col = deck_col if i % 2 == 0 else deck_plank
        deck.panel([(-HALF_W, y0, u0), (HALF_W, y0, u0), (HALF_W, y1, u1), (-HALF_W, y1, u1)], col)
        # Subtle edge curb boards along both sides of the bridge deck
        for side in (-1, 1):
            vx0 = side * (HALF_W - 0.10)
            vx1 = side * HALF_W
            deck.panel([(vx0, y0 + 0.015, u0), (vx1, y0 + 0.015, u0),
                        (vx1, y1 + 0.015, u1), (vx0, y1 + 0.015, u1)], wood)

    deck_ob = deck.export('rainbow_bridge_deck')
    deck_ob.parent = root
    deck_ob['hinge'] = True
    deck_ob['foldAngle'] = 0.0
    deck_ob['lift'] = 0.0
    deck_ob['delay'] = 0.06

    # ---- 3. Dense Vertical-Slat Hollow Railings (两侧密排竖棂镂空木栏杆，带独立折轴) --------------
    rail_h = 0.42
    for side, sname in ((-1, 'west'), (1, 'east')):
        rc = Card()
        vx = side * (HALF_W - 0.06)
        # Continuous top & bottom handrail ribbons following the arch curve (stop at |u| <= 4.95 so bridgeheads stay wide open!)
        for i in range(segs):
            u0, u1 = us[i], us[i + 1]
            if abs((u0 + u1) / 2) > 4.95:
                continue
            y0, y1 = deck_y(u0), deck_y(u1)
            timber(rc,vx,.043,u0,u1,y0+rail_h-.055,y1+rail_h-.055,.055,rail_red,timber_light,wood_dark)
            timber(rc,vx,.023,u0,u1,y0+.19,y1+.19,.030,wood,timber_light,wood_dark)
            timber(rc,vx,.030,u0,u1,y0+.02,y1+.02,.046,wood_dark,wood,ink)
            # Dense vertical balusters (3 slats per segment + heavier main post at segment seam)
            for sub in range(4 if i==segs-3 else 3):
                um = u0 + (u1 - u0) * (sub / 3.0)
                ym = deck_y(um)
                bw = 0.032 if sub in (0,3) else 0.016
                bh = rail_h + (0.06 if sub in (0,3) else 0.0)
                col = rail_red if sub in (0,3) else wood
                timber(rc,vx,bw,um-bw,um+bw,ym+.012,ym+.012,bh-.012,col,timber_light,wood_dark)
                if sub in (0,3):
                    timber(rc,vx,.043,um-.043,um+.043,ym+bh-.02,ym+bh-.02,.023,
                           wood,timber_light,wood_dark)

        rob = rc.export(f'rainbow_bridge_rail_{sname}')
        rob.parent = root
        rob['hinge'] = True
        rob['foldAngle'] = 0.0
        rob['lift'] = 0.0
        rob['delay'] = 0.12


def build_north_corridor():
    """North-bank stone-block revetment base & waterside lattice-railing timber corridor
    sitting cleanly along the north bank waterline behind the arch."""
    root = group('north_corridor')
    w, d, base_h, corr_h = 2.6, 0.85, 0.36, 0.62

    # Stone masonry retaining wall & top deck (条石砌筑护岸台基)
    base = Card()
    base.panel([(-w / 2, base_h, -d / 2), (w / 2, base_h, -d / 2),
                (w / 2, base_h, d / 2), (-w / 2, base_h, d / 2)], stone)
    base.panel([(-w / 2, 0, d / 2), (w / 2, 0, d / 2),
                (w / 2, base_h, d / 2), (-w / 2, base_h, d / 2)], stone)
    for side in (-1,1):
        x=side*w/2
        base.panel([(x,0,-d/2),(x,0,d/2),(x,base_h,d/2),(x,base_h,-d/2)],'a2957e')
    for j in range(2):
        for i in range(6):
            x = -w/2+.145+i*.40+j*.20
            z = d/2+.008
            base.panel([(x,.16*j,z),(x+.012,.16*j,z),(x+.012,.16*j+.16,z),(x,.16*j+.16,z)],stone_line)
    # Stone course lines
    for y in (0.16, 0.32):
        base.panel([(-w / 2, y, d / 2 + 0.012), (w / 2, y, d / 2 + 0.012),
                    (w / 2, y + 0.018, d / 2 + 0.012), (-w / 2, y + 0.018, d / 2 + 0.012)], stone_line)
    # Timber corridor posts, lattice railing & sloping tile eaves
    for i in range(6):
        px = -w / 2 + 0.14 + i * (w - 0.28) / 5
        base.panel([(px - 0.028, base_h, d / 2 - 0.04), (px + 0.028, base_h, d / 2 - 0.04),
                    (px + 0.028, base_h + corr_h, d / 2 - 0.04), (px - 0.028, base_h + corr_h, d / 2 - 0.04)], wood)
    # Lattice waterside railing
    base.panel([(-w / 2 + 0.1, base_h + 0.28, d / 2 - 0.02), (w / 2 - 0.1, base_h + 0.28, d / 2 - 0.02),
                (w / 2 - 0.1, base_h + 0.33, d / 2 - 0.02), (-w / 2 + 0.1, base_h + 0.33, d / 2 - 0.02)], rail_red)
    for bi in range(14):
        bx = -w / 2 + 0.16 + bi * (w - 0.32) / 13
        base.panel([(bx - 0.012, base_h, d / 2 - 0.02), (bx + 0.012, base_h, d / 2 - 0.02),
                    (bx + 0.012, base_h + 0.28, d / 2 - 0.02), (bx - 0.012, base_h + 0.28, d / 2 - 0.02)], wood_dark)
    # Rear dark wall & sloping tile roof
    base.panel([(-w / 2, base_h, -d / 2), (w / 2, base_h, -d / 2),
                (w / 2, base_h + corr_h + 0.22, -d / 2), (-w / 2, base_h + corr_h + 0.22, -d / 2)], wood_dark)
    base.panel([(-w / 2 - 0.12, base_h + corr_h + 0.24, -d / 2 - 0.06),
                (w / 2 + 0.12, base_h + corr_h + 0.24, -d / 2 - 0.06),
                (w / 2 + 0.12, base_h + corr_h - 0.04, d / 2 + 0.12),
                (-w / 2 - 0.12, base_h + corr_h - 0.04, d / 2 + 0.12)], tile)

    for i in range(23):
        timber(base, (i-11)*.125, .012, -d/2-.06, d/2+.12, base_h+corr_h+.235,
               base_h+corr_h-.045, .024, tile_line, '75817c', tile_line)

    ob = base.export('north_corridor_body')
    ob.parent = root
    ob['hinge'] = True
    ob['foldAngle'] = pi / 2
    ob['flatHeight'] = 0.03
    ob['delay'] = 0.05


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_rainbow_bridge()
    build_north_corridor()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)
    if '--check' in sys.argv:
        verify_glb(OUT, ['rainbow_bridge', 'rainbow_bridge_arch', 'rainbow_bridge_deck',
                         'rainbow_bridge_rail_east', 'rainbow_bridge_rail_west', 'north_corridor'])


if __name__ == '__main__':
    main()
