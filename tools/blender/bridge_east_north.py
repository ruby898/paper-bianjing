"""Build Chapter 03 Parallel Line A cut-paper assets (03-01 East Approach & 03-03 North Bridgehead)
with Blender in background mode.

Assets exported to public/scenes/03-rainbow-bridge/east_north.glb:
  - ne_open_shop         : 03-01 north-bank 4-bay tiled open-front shop (一栅—二敞—一封 + interior table & basin)
  - ne_bamboo_fence      : 03-01 angled dense vertical-slat bamboo fence with courtyard gate gap
  - ne_moored_barge      : 03-01 inner moored Song cargo barge (arched canopy, roof mat rolls/coiled rope, rudder, crew)
  - ne_moored_barge_outer: 03-01 outer moored Song cargo barge (3-section hull, twin grain bins, jar, pointing roof boatman)
  - ne_mooring_post      : 03-01 shore mooring post with rope tie anchor
  - nb_teahouse_row      : 03-03 north-bridgehead continuous waterside open teahouse row (5 table/bench sets, blinds, patrons)
  - nb_umbrella_cart     : 03-03 north-bridgehead large market parasol stall + parked two-wheeled wooden cargo cart
  - nb_umbrella_stall    : 03-03 standalone large parasol goods stall (for secondary bridgehead stalls)
  - nb_pedestrian        : 03-03 articulated walking townsfolk figure (slotted torso/head, hinged arms & legs)
  - nb_porter            : 03-03 articulated shoulder-pole twin-basket porter figure
  - nb_seated_folk       : 03-03 seated roadside figure
  - nb_rider             : 03-03 Song official in futou cap riding horse (with articulated horse head & tail pivots)

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/bridge_east_north.py -- --check
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/bridge_east_north.py -- --render-dir <dir>
"""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import (  # noqa: E402
    Card,
    export_glb,
    group,
    hinges,
    oval,
    print_line,
    rect,
    stroke,
    verify_glb,
)

OUT = ROOT / 'public/scenes/03-rainbow-bridge/east_north.glb'

# Warm Xuan-paper & Song scroll palette consistent with wharf.py & rainbow_bridge.py.
rim, ink = 'efdbaf', '4a3326'
wood, bark, cream = '684532', '49362c', 'ede3c4'
tile, tile_dark, tile_mid = '566467', '3d484b', '707d7c'
thatch, thatch_dark, thatch_light = 'b59865', '896e43', 'd2b782'
hull_light, hull_dark, canopy, canopy_dark = 'a6794d', '6c4a2e', 'c9b183', '9e8357'
bamboo, bamboo_dark = 'c5a061', '8d6d3c'
sack_col, sack_dark = 'cbb488', '9c8359'
skin, hair, hair_edge = 'e6b88e', '3d3538', '544845'
jar_col, jar_dark = '7c573c', '563b28'


def build_roof_pair(h, name_prefix, width, ridge_h, run, drop, style='tile', yaw=0, cx=0, cz=0, delay=.38):
    """Ridge-centered two-slope folded roof matching wharf.py / inn.py."""
    length = hypot(run, drop)
    slope = atan2(drop, run)
    straw = style == 'straw'
    rng = Random(int(width * 137 + ridge_h * 91 + (1 if straw else 2)))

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
                           .025, rng.choice([thatch_dark, thatch_light]), .014)
            print_line(c, (left, .04), (width * .5, .04), .044, bark, .016)
            print_line(c, (left, length - .03), (width * .5, length - .03), .030, thatch_dark, .016)
        else:
            count = max(10, round(width / .105))
            step = width / count
            for i in range(count + 1):
                u = left + i * step
                print_line(c, (u, .01), (u, length - .01), .015, tile_dark, .014)
            for j in range(1, 5):
                v = j * length / 5
                print_line(c, (left, v), (width * .5, v), .011, tile_mid, .013)
            print_line(c, (left, .032), (width * .5, .032), .056, tile_dark, .016)
            print_line(c, (left, length - .025), (width * .5, length - .025), .032, wood, .016)
        if sign > 0:
            for i in range(first, len(c.vertices)):
                u, v, w = c.vertices[i]
                c.vertices[i] = (u, -v, w)
            for idx, f in enumerate(c.faces):
                if f[0] >= first:
                    c.faces[idx] = f[::-1]
        h(c, f'{name_prefix}{sign}', cx, cz, yaw, ridge_h, slope, sign, delay)


def make_back_wall(w, h, peak=0, windows=2):
    c = Card()
    shape = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    if peak > 0:
        shape = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + peak), (-w / 2, h)]
    c.profile(shape, cream, .020)
    c.add(rect(-w / 2, 0, w, .12), 'a39678', .018)
    n_posts = max(2, round(w / .78) + 1)
    for i in range(n_posts):
        x = -w / 2 + .03 + i * (w - .06) / (n_posts - 1)
        print_line(c, (x, 0), (x, h), .042, wood, .020)
    print_line(c, (-w / 2, h - .025), (w / 2, h - .025), .045, wood, .021)
    print_line(c, (-w / 2, .125), (w / 2, .125), .028, wood, .020)
    if peak > 0:
        print_line(c, (0, h), (0, h + peak), .034, wood, .021)
        print_line(c, (-w / 2, h), (0, h + peak), .042, wood, .021)
        print_line(c, (w / 2, h), (0, h + peak), .042, wood, .021)
    if windows > 0 and w >= 1.2:
        xs = [-w * .32, w * .32] if windows == 2 else [-w * .36, 0, w * .36]
        for wx in xs:
            c.add(rect(wx - .17, .28, .34, .30), '4c433a', .020)
            c.add(rect(wx - .14, .31, .28, .24), 'cab689', .023)
            for k in (-1, 0, 1):
                print_line(c, (wx + k * .07, .31), (wx + k * .07, .55), .012, wood, .026)
            print_line(c, (wx - .14, .43), (wx + .14, .43), .012, wood, .026)
    return c


# ---- 1. 03-01 North-Bank 4-Bay Open-Front Tiled Shop (一栅—二敞—一封 + 室内条案圆盆) ------------
def build_ne_open_shop():
    root = group('ne_open_shop')
    h = hinges(root, 'neshop_')
    w, d, hh, peak = 2.84, 1.08, .86, .42

    # Rear solid wall & gable end walls
    h(make_back_wall(w, hh, windows=3), 'rear', 0, -d / 2, pi, sign=-1, delay=.05)
    for s in (-1, 1):
        h(make_back_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.12)

    # Front 4-bay open veranda facade strictly matching 03-01 slice:
    # Bay 0 (west/left): half-height vertical wood-slat partition (半高竖木栅隔断)
    # Bay 1 (mid-left): open bay revealing interior high-legged table + round basin
    # Bay 2 (mid-right): full open bay with hanging cornice valance
    # Bay 3 (east/right): woven bamboo/plank enclosed wall (编竹/木板封墙)
    fc = Card()
    bay_w = w / 4
    for i in range(5):
        px = -w / 2 + i * bay_w
        fc.profile(rect(px - .030, 0, .060, hh), wood, .024)
    # Top eaves lintel & decorative fascia board
    fc.profile(rect(-w / 2, hh - .065, w, .070), wood, .026)
    fc.profile(rect(-w / 2 + .03, hh - .13, w - .06, .065), bamboo_dark, .016)

    # Bay 0 (-w/2 .. -w/4): half-height vertical wooden slat screen
    b0_x0, b0_x1 = -w / 2 + .03, -w / 4 - .03
    fc.profile(rect(b0_x0, .02, b0_x1 - b0_x0, .04), wood, .018)
    fc.profile(rect(b0_x0, .44, b0_x1 - b0_x0, .04), wood, .018)
    for si in range(7):
        sx = b0_x0 + .05 + si * (b0_x1 - b0_x0 - .10) / 6
        fc.profile(rect(sx - .015, .04, .030, .42), bamboo, .016)

    # Bay 3 (+w/4 .. +w/2): enclosed woven bamboo/plank wall
    b3_x0, b3_x1 = w / 4 + .03, w / 2 - .03
    fc.profile(rect(b3_x0, 0, b3_x1 - b3_x0, hh - .065), 'baa176', .020)
    for gy in (.18, .36, .54, .70):
        print_line(fc, (b3_x0 + .02, gy), (b3_x1 - .02, gy), .016, bark, .015)
    for si in range(6):
        sx = b3_x0 + .06 + si * (b3_x1 - b3_x0 - .12) / 5
        print_line(fc, (sx, .02), (sx, hh - .08), .014, wood, .016)

    h(fc, 'front', 0, d / 2, 0, sign=1, delay=.10)

    # Interior high-legged counter/table with round basin in Bay 1 + bench in Bay 2
    ic = Card()
    tx = -w / 8
    # Table top & legs (3D panel + profiles)
    ic.panel([(tx - .26, .34, -.16), (tx + .26, .34, -.16),
              (tx + .26, .34, .16), (tx - .26, .34, .16)], bamboo)
    for lx in (tx - .21, tx + .17):
        ic.profile(rect(lx, 0, .040, .34), wood, .022)
    ic.profile(rect(tx - .21, .24, .42, .035), wood, .018)
    # Round wooden/ceramic basin resting on the table (案上圆盆)
    ic.profile(oval(tx + .08, .39, .095, .048, steps=10), 'c7b48a', .040)
    ic.profile(oval(tx + .08, .41, .078, .028, steps=10), '8a6c4e', .022)
    # Stool in bay 2
    sx = w / 8
    ic.panel([(sx - .14, .20, -.10), (sx + .14, .20, -.10),
              (sx + .14, .20, .10), (sx - .14, .20, .10)], bamboo_dark)
    ic.profile(rect(sx - .11, 0, .032, .20), wood, .018)
    ic.profile(rect(sx + .078, 0, .032, .20), wood, .018)
    h(ic, 'interior', 0, .02, 0, sign=1, delay=.16)

    # Tiled gable roof with ridge beam
    build_roof_pair(h, 'roof', w + .28, hh + peak, d / 2 + .16, peak + .05, 'tile', delay=.36)


# ---- 2. 03-01 Angled Dense Vertical-Slat Bamboo Fence (北岸曲折密编竖条竹篱笆) ------------------
def build_ne_bamboo_fence():
    root = group('ne_bamboo_fence')
    h = hinges(root, 'fence_')

    def make_fence_panel(length, height=.56):
        c = Card()
        # Base backing card so vertical bamboo slats read as dense woven fence
        c.profile(rect(-length / 2, .02, length, height - .04), 'bba170', .016)
        n_slats = max(8, round(length / .075))
        step = length / n_slats
        for i in range(n_slats + 1):
            x = -length / 2 + i * step
            col = bamboo if i % 2 == 0 else bamboo_dark
            for s in (-1, 1):
                print_line(c, (x, .01), (x, height + .03 * ((i % 3) - 1) * .4), .022, col, .013 * s)
        # Horizontal woven bamboo rails on both sides
        for ry in (.14, .34, height - .07):
            for s in (-1, 1):
                print_line(c, (-length / 2, ry), (length / 2, ry), .028, wood, .016 * s)
        # Heavy end posts
        for px in (-length / 2 + .02, length / 2 - .02):
            c.profile(rect(px - .030, 0, .060, height + .07), bark, .028)
        return c

    # East section + courtyard gate gap + angled west section
    h(make_fence_panel(1.38, .58), 'east', .92, .05, -.08, sign=1, delay=.08)
    h(make_fence_panel(1.42, .56), 'west', -.98, -.08, .12, sign=1, delay=.12)
    # Gate frame lintel posts framing the middle opening
    gate = Card()
    gate.profile(rect(-.26, 0, .065, .74), wood, .032)
    gate.profile(rect(.195, 0, .065, .74), wood, .032)
    gate.profile(rect(-.30, .68, .60, .065), wood, .030)
    h(gate, 'gate', -.03, -.01, .02, sign=1, delay=.10)


# ---- Helper: Small Boat Crew Figure (for barges) ------------------------------------------------
def add_boatman_to_card(c, x, y_base, z_d, coat_col='5e6f75', pointing_left=False, seated=False):
    """Build a crisp cut-paper boatman directly onto a barge Card so it folds with the vessel."""
    if seated:
        # Torso & head seated under canopy
        c.panel([(x - .055, y_base, z_d - .02), (x + .055, y_base, z_d - .02),
                 (x + .048, y_base + .22, z_d - .02), (x - .048, y_base + .22, z_d - .02)], coat_col)
        c.panel([(x - .055, y_base, z_d + .02), (x + .055, y_base, z_d + .02),
                 (x + .048, y_base + .22, z_d + .02), (x - .048, y_base + .22, z_d + .02)], coat_col)
        c.panel([(x - .042, y_base + .23, z_d), (x + .042, y_base + .23, z_d),
                 (x + .042, y_base + .31, z_d), (x - .042, y_base + .31, z_d)], skin)
        c.panel([(x - .046, y_base + .29, z_d), (x + .046, y_base + .29, z_d),
                 (x + .044, y_base + .34, z_d), (x - .044, y_base + .34, z_d)], hair)
        return

    # Standing / leaning boatman (like the iconic roof pointer on the 03-01 outer barge)
    # Two legs
    for sx in (-.035, .035):
        c.panel([(x + sx - .018, y_base, z_d - .015), (x + sx + .018, y_base, z_d - .015),
                 (x + sx + .018, y_base + .20, z_d - .015), (x + sx - .018, y_base + .20, z_d - .015)], '483e39')
        c.panel([(x + sx - .018, y_base, z_d + .015), (x + sx + .018, y_base, z_d + .015),
                 (x + sx + .018, y_base + .20, z_d + .015), (x + sx - .018, y_base + .20, z_d + .015)], '483e39')
    lean = -.09 if pointing_left else -.03
    # Torso leaning left toward the crisis barge
    c.panel([(x - .062, y_base + .19, z_d - .022), (x + .062, y_base + .19, z_d - .022),
             (x + lean + .055, y_base + .42, z_d - .022), (x + lean - .055, y_base + .42, z_d - .022)], coat_col)
    c.panel([(x - .062, y_base + .19, z_d + .022), (x + .062, y_base + .19, z_d + .022),
             (x + lean + .055, y_base + .42, z_d + .022), (x + lean - .055, y_base + .42, z_d + .022)], coat_col)
    # Head & dark cloth cap
    hx = x + lean - .02
    c.panel([(hx - .042, y_base + .42, z_d), (hx + .042, y_base + .42, z_d),
             (hx + .042, y_base + .51, z_d), (hx - .042, y_base + .51, z_d)], skin)
    c.panel([(hx - .046, y_base + .49, z_d), (hx + .046, y_base + .49, z_d),
             (hx + .044, y_base + .54, z_d), (hx - .044, y_base + .54, z_d)], hair)
    # Pointing arm extended straight to the left (-X, toward the Rainbow Bridge crisis barge!)
    if pointing_left:
        c.panel([(x + lean - .04, y_base + .38, z_d + .026), (x + lean - .26, y_base + .35, z_d + .026),
                 (x + lean - .26, y_base + .40, z_d + .026), (x + lean - .04, y_base + .42, z_d + .026)], coat_col)
        c.panel([(x + lean - .26, y_base + .35, z_d + .026), (x + lean - .31, y_base + .36, z_d + .026),
                 (x + lean - .31, y_base + .39, z_d + .026), (x + lean - .26, y_base + .40, z_d + .026)], skin)


# ---- 3. 03-01 Inner Moored Song Cargo Barge (靠北岸大泊舟：拱篷+席卷+粗绳卷+舵楼+船工) ---------
def build_ne_moored_barge():
    root = group('ne_moored_barge')
    length, width = 3.00, .92
    hl, hw = length / 2, width / 2
    cx0, cx1 = -hl * .46, hl * .50

    c = Card()
    # Closed floor deck & fore/aft raked decks
    c.panel([(-hl + .26, .16, -hw), (hl - .28, .16, -hw), (hl - .28, .16, hw), (-hl + .26, .16, hw)], '7b5739')
    c.panel([(-hl, .34, -hw * .82), (-hl + .26, .16, -hw), (-hl + .26, .16, hw), (-hl, .34, hw * .82)], hull_light)
    c.panel([(hl - .28, .16, -hw), (hl, .38, -hw * .82), (hl, .38, hw * .82), (hl - .28, .16, hw)], hull_light)

    # Main arched woven canopy (中段高拱形编席大船舱)
    arch = [(-hw * .92, .38), (-hw * .74, .74), (-hw * .30, .90), (hw * .30, .90), (hw * .74, .74), (hw * .92, .38)]
    for i in range(len(arch) - 1):
        y0, z0 = arch[i]
        y1, z1 = arch[i + 1]
        c.panel([(cx0, z0, y0), (cx1, z0, y0), (cx1, z1, y1), (cx0, z1, y1)], canopy if i % 2 == 0 else canopy_dark)
    for k in range(5):
        rx = cx0 + .10 + k * (cx1 - cx0 - .20) / 4
        for i in range(len(arch) - 1):
            y0, z0 = arch[i]
            y1, z1 = arch[i + 1]
            c.panel([(rx - .020, z0 + .012, y0), (rx + .020, z0 + .012, y0),
                     (rx + .020, z1 + .012, y1), (rx - .020, z1 + .012, y1)], bark)
    for cx in (cx0, cx1):
        c.panel([(cx, .38, -hw * .92), (cx, .38, hw * .92), (cx, .74, hw * .74),
                 (cx, .90, hw * .30), (cx, .90, -hw * .30), (cx, .74, -hw * .74)], hull_dark)

    # Bow lower woven awning on the west (-X) end with a huge coiled rope on top (原画左端弧顶席篷上盘放粗绳)
    bx0, bx1 = -hl + .24, cx0 - .04
    bow_arch = [(-hw * .80, .36), (-hw * .50, .62), (.0, .68), (hw * .50, .62), (hw * .80, .36)]
    for i in range(len(bow_arch) - 1):
        y0, z0 = bow_arch[i]
        y1, z1 = bow_arch[i + 1]
        c.panel([(bx0, z0, y0), (bx1, z0, y0), (bx1, z1, y1), (bx0, z1, y1)], canopy_dark if i % 2 == 0 else canopy)
    # Big coiled hawser on the bow awning roof
    rcx, rcy, rrad, rh = (bx0 + bx1) * .5, .0, .17, .065
    for si in range(8):
        a0, a1 = si * pi / 4, (si + 1) * pi / 4
        p00 = (rcx + rrad * cos(a0), .68, rcy + rrad * sin(a0))
        p01 = (rcx + rrad * cos(a1), .68, rcy + rrad * sin(a1))
        p10 = (rcx + rrad * cos(a0), .68 + rh, rcy + rrad * sin(a0))
        p11 = (rcx + rrad * cos(a1), .68 + rh, rcy + rrad * sin(a1))
        c.panel([p00, p01, p11, p10], sack_col if si % 2 == 0 else sack_dark)
    c.panel([(rcx + rrad * cos(si * pi / 4), .68 + rh, rcy + rrad * sin(si * pi / 4)) for si in range(8)], 'b89e72')

    # Raised stern helm cabin / flat aft awning on east (+X) end (右端舵楼与平顶尾棚)
    sx0, sx1 = cx1 + .04, hl - .22
    c.panel([(sx0, .78, -hw * .72), (sx1, .78, -hw * .72), (sx1, .78, hw * .72), (sx0, .78, hw * .72)], hull_dark)
    for s in (-1, 1):
        c.panel([(sx0, .38, s * hw * .72), (sx1, .38, s * hw * .72),
                 (sx1, .78, s * hw * .72), (sx0, .78, s * hw * .72)], wood)
    c.panel([(sx1, .38, -hw * .72), (sx1, .38, hw * .72), (sx1, .78, hw * .72), (sx1, .78, -hw * .72)], hull_dark)

    # Rooftop mat rolls, rope coils & spare gangplank/oar lashed on main canopy roof
    for rx, ry, rlen, rrad, rcol in (
        (cx0 + .34, -.06, .34, .078, sack_col),
        (cx1 - .34, .06, .32, .074, 'c6b082'),
    ):
        segs = 8
        for si in range(segs):
            a0, a1 = si * 2 * pi / segs, (si + 1) * 2 * pi / segs
            y0, z0 = ry + rrad * cos(a0), .91 + rrad + rrad * sin(a0)
            y1, z1 = ry + rrad * cos(a1), .91 + rrad + rrad * sin(a1)
            c.panel([(rx - rlen / 2, z0, y0), (rx + rlen / 2, z0, y0),
                     (rx + rlen / 2, z1, y1), (rx - rlen / 2, z1, y1)], rcol if si % 2 == 0 else sack_dark)
        for ex in (rx - rlen / 2, rx + rlen / 2):
            c.panel([(ex, .91 + rrad + rrad * sin(si * 2 * pi / segs),
                      ry + rrad * cos(si * 2 * pi / segs)) for si in range(segs)], bark)
    # Gangplank / long oar resting along the canopy roof
    c.panel([(cx0 + .08, .93, .18), (cx1 - .06, .93, .18), (cx1 - .06, .93, .28), (cx0 + .08, .93, .28)], bamboo)

    # Stern balanced rudder on +X (east/stern)
    c.profile([(hl + .36, .08), (hl - .04, .38), (hl - .04, .06), (hl + .32, .01)], hull_dark, .028)
    c.profile(rect(hl - .04, .30, .055, .28), wood, .024)

    # Boatman peeking out from the open mid-hull window/foredeck
    add_boatman_to_card(c, cx1 - .22, .38, hw * .68, '6e7f76', seated=True)

    ob = c.export('ne_moored_barge_core')
    ob.parent = root

    # Hull side cards with plank strakes & cabin openings
    for s in (-1, 1):
        sc = Card()
        hull = [(-hl, .34), (-hl + .26, .02), (hl - .28, .02), (hl, .38),
                (hl - .08, .50), (hl - .34, .40), (-hl + .34, .40), (-hl + .06, .48)]
        sc.profile(hull, hull_light, .022)
        for y in (.13, .24, .34):
            print_line(sc, (-hl + .28, y), (hl - .30, y), .014, hull_dark, .016 * s)
        for wx in (-.22, .12, .44):
            sc.add(rect(wx - .09, .45, .18, .18), hull_dark, .016 * s)
            sc.add(rect(wx - .068, .475, .136, .136), cream, .018 * s)
            print_line(sc, (wx, .475), (wx, .611), .011, wood, .020 * s)
        sob = sc.export(f'ne_moored_barge_side_{"l" if s > 0 else "r"}')
        sob.parent = root
        sob.location = (0, -s * hw, 0)

    # Bow mooring tie anchor on the west (-X) bow pointing to north shore
    tie = bpy.data.objects.new('ne_moored_barge_bow_tie', None)
    bpy.context.collection.objects.link(tie)
    tie.parent = root
    tie.location = (-hl + .08, hw * .35, .36)


# ---- 4. 03-01 Outer Moored Song Cargo Barge (外侧偏南泊舟：粮囤+陶缸+篷顶伸臂指点船工) ---------
def build_ne_moored_barge_outer():
    root = group('ne_moored_barge_outer')
    length, width = 2.84, .88
    hl, hw = length / 2, width / 2

    c = Card()
    # Closed floor deck & fore/aft raked decks
    c.panel([(-hl + .24, .15, -hw), (hl - .26, .15, -hw), (hl - .26, .15, hw), (-hl + .24, .15, hw)], '7b5739')
    c.panel([(-hl, .32, -hw * .80), (-hl + .24, .15, -hw), (-hl + .24, .15, hw), (-hl, .32, hw * .80)], hull_light)
    c.panel([(hl - .26, .15, -hw), (hl, .36, -hw * .80), (hl, .36, hw * .80), (hl - .26, .15, hw)], hull_light)

    # Section 1 (Left / West -X): Flat-roofed woven awning (左平顶席棚)
    lx0, lx1 = -hl + .26, -.42
    c.panel([(lx0, .68, -hw * .84), (lx1, .68, -hw * .84), (lx1, .68, hw * .84), (lx0, .68, hw * .84)], canopy)
    for sx in (lx0 + .05, lx1 - .05):
        for sy in (-hw * .78, hw * .78):
            c.panel([(sx - .02, .34, sy - .02), (sx + .02, .34, sy - .02),
                     (sx + .02, .68, sy - .02), (sx - .02, .68, sy - .02)], wood)

    # Section 2 (Center): Open cargo hold with TWO large round woven grain bins (中敞舱两只圆编粮囤)
    for gx, gy, gr, gh in ((-.20, -.04, .19, .38), (.20, .04, .19, .40)):
        segs = 8
        for si in range(segs):
            a0, a1 = si * 2 * pi / segs, (si + 1) * 2 * pi / segs
            p00 = (gx + gr * cos(a0), .24, gy + gr * sin(a0))
            p01 = (gx + gr * cos(a1), .24, gy + gr * sin(a1))
            p10 = (gx + gr * cos(a0), .24 + gh, gy + gr * sin(a0))
            p11 = (gx + gr * cos(a1), .24 + gh, gy + gr * sin(a1))
            c.panel([p00, p01, p11, p10], sack_col if si % 2 == 0 else sack_dark)
        c.panel([(gx + gr * cos(si * 2 * pi / segs), .24 + gh, gy + gr * sin(si * 2 * pi / segs))
                 for si in range(segs)], 'd8c395')

    # Section 3 (Right / East +X): Pitched gable woven awning (右人字席篷) + large ceramic jar (大陶缸)
    rx0, rx1 = .44, hl - .24
    c.panel([(rx0, .54, -hw * .86), (rx1, .54, -hw * .86), (rx1, .92, 0), (rx0, .92, 0)], canopy)
    c.panel([(rx0, .92, 0), (rx1, .92, 0), (rx1, .54, hw * .86), (rx0, .54, hw * .86)], canopy_dark)
    for sx in (rx0 + .04, rx1 - .04):
        for sy in (-hw * .80, hw * .80):
            c.panel([(sx - .018, .34, sy), (sx + .018, .34, sy),
                     (sx + .018, .54, sy), (sx - .018, .54, sy)], wood)
    # Large ceramic jar at the stern deck
    jx, jy, jr, jh = hl - .36, .08, .11, .22
    for si in range(6):
        a0, a1 = si * pi / 3, (si + 1) * pi / 3
        c.panel([(jx + jr * cos(a0), .24, jy + jr * sin(a0)), (jx + jr * cos(a1), .24, jy + jr * sin(a1)),
                 (jx + jr * .85 * cos(a1), .24 + jh, jy + jr * .85 * sin(a1)),
                 (jx + jr * .85 * cos(a0), .24 + jh, jy + jr * .85 * sin(a0))], jar_col if si % 2 == 0 else jar_dark)
    c.panel([(jx + jr * .85 * cos(si * pi / 3), .24 + jh, jy + jr * .85 * sin(si * pi / 3))
             for si in range(6)], bark)

    # 5 crew members matching 03-01 slice:
    # 1. Iconic roof boatman bending & pointing left (-X) toward the crisis barge!
    add_boatman_to_card(c, -.52, .68, .02, 'b48350', pointing_left=True)
    # 2 & 3. Two boatmen leaning/peeking from the left awning opening
    add_boatman_to_card(c, -.90, .28, hw * .44, '5e6f75', seated=True)
    add_boatman_to_card(c, -.64, .28, hw * .46, '8a6045', seated=True)
    # 4 & 5. Two boatmen sitting side-by-side watching under the right gable awning (clear of roof slope)
    add_boatman_to_card(c, .62, .22, hw * .22, '6b7b62', seated=True)
    add_boatman_to_card(c, .88, .22, hw * .22, '566775', seated=True)

    # Stern rudder on +X
    c.profile([(hl + .32, .06), (hl - .04, .34), (hl - .04, .05), (hl + .28, .01)], hull_dark, .026)

    ob = c.export('ne_moored_barge_outer_core')
    ob.parent = root

    for s in (-1, 1):
        sc = Card()
        hull = [(-hl, .32), (-hl + .24, .02), (hl - .26, .02), (hl, .36),
                (hl - .08, .48), (hl - .32, .38), (-hl + .32, .38), (-hl + .06, .44)]
        sc.profile(hull, hull_light, .022)
        for y in (.13, .24, .33):
            print_line(sc, (-hl + .26, y), (hl - .28, y), .014, hull_dark, .016 * s)
        sob = sc.export(f'ne_moored_barge_outer_side_{"l" if s > 0 else "r"}')
        sob.parent = root
        sob.location = (0, -s * hw, 0)


# ---- 5. 03-01 Shore Mooring Post (岸边木系缆桩) -------------------------------------------------
def build_ne_mooring_post():
    root = group('ne_mooring_post')
    c = Card()
    c.profile(rect(-.042, 0, .084, .44), wood, .065)
    c.profile(rect(-.052, .26, .104, .065), sack_dark, .072)
    ob = c.export('ne_mooring_post_core')
    ob.parent = root
    tie = bpy.data.objects.new('ne_mooring_post_tie', None)
    bpy.context.collection.objects.link(tie)
    tie.parent = root
    tie.location = (0, 0, .30)


# ---- 6. 03-03 North-Bridgehead Continuous Waterside Open Teahouse Row (连排临水敞开茶肆) --------
def build_nb_teahouse_row():
    root = group('nb_teahouse_row')
    h = hinges(root, 'tea_')
    w, d, hh, peak = 3.60, 1.14, .88, .42

    # Rear wall & gable ends
    h(make_back_wall(w, hh, windows=3), 'rear', 0, -d / 2, pi, sign=-1, delay=.05)
    for s in (-1, 1):
        h(make_back_wall(d, hh, peak=peak, windows=0), f'end{s}', s * w / 2, 0, pi / 2 * s, delay=.12)

    # Open colonnaded front with 6 timber posts + rolled bamboo sun-blinds under eaves (敞廊木柱与遮阳帘)
    fc = Card()
    n_posts = 6
    for i in range(n_posts):
        px = -w / 2 + .04 + i * (w - .08) / (n_posts - 1)
        fc.profile(rect(px - .028, 0, .056, hh), wood, .024)
    fc.profile(rect(-w / 2, hh - .065, w, .070), wood, .026)
    # Bamboo sunshade valance / rolled blinds across the bays (compact so seated patrons stay clearly visible)
    for i in range(n_posts - 1):
        bx0 = -w / 2 + .06 + i * (w - .08) / (n_posts - 1)
        bx1 = -w / 2 + .02 + (i + 1) * (w - .08) / (n_posts - 1)
        drop = .11 if i % 2 == 0 else .08
        fc.profile(rect(bx0, hh - .065 - drop, bx1 - bx0, drop), 'c8aa74', .014)
        for ry in (.035, drop - .02):
            print_line(fc, (bx0 + .02, hh - .065 - ry), (bx1 - .02, hh - .065 - ry), .012, bark, .012)
    h(fc, 'front', 0, d / 2, 0, sign=1, delay=.10)

    # Interior 5 neatly arranged square tables + benches + 4 seated tea patrons (原画 03-03 檐下五套方桌条凳与食客)
    ic = Card()
    patron_cols = ['566978', '8a6045', '65785d', '967651', '5b6a6e']
    for i in range(5):
        tx = -w * .39 + i * (w * .78 / 4)
        # Square wooden table top & legs
        ic.panel([(tx - .19, .26, -.16), (tx + .19, .26, -.16),
                  (tx + .19, .26, .16), (tx - .19, .26, .16)], bamboo)
        ic.profile(rect(tx - .16, 0, .032, .26), wood, .020)
        ic.profile(rect(tx + .128, 0, .032, .26), wood, .020)
        # Teapot / cups on table
        ic.profile(oval(tx - .03, .29, .034, .028, steps=8), 'dfd3b8', .020)
        ic.profile(oval(tx + .06, .285, .022, .018, steps=8), '6c5848', .018)
        # Front & back long wooden benches
        for bz in (-.26, .26):
            ic.panel([(tx - .21, .14, bz - .05), (tx + .21, .14, bz - .05),
                      (tx + .21, .14, bz + .05), (tx - .21, .14, bz + .05)], bamboo_dark)
            ic.panel([(tx - .17, 0, bz), (tx - .13, 0, bz), (tx - .13, .14, bz), (tx - .17, .14, bz)], wood)
            ic.panel([(tx + .13, 0, bz), (tx + .17, 0, bz), (tx + .17, .14, bz), (tx + .13, .14, bz)], wood)
        # Seated patron at 4 of the 5 tables (leaving 1 open like the scroll)
        if i != 2:
            px = tx + (.05 if i % 2 == 0 else -.05)
            pcol = patron_cols[i]
            ic.panel([(px - .055, .14, -.26), (px + .055, .14, -.26),
                      (px + .048, .38, -.26), (px - .048, .38, -.26)], pcol)
            ic.panel([(px - .042, .38, -.26), (px + .042, .38, -.26),
                      (px + .042, .47, -.26), (px - .042, .47, -.26)], skin)
            ic.panel([(px - .046, .45, -.26), (px + .046, .45, -.26),
                      (px + .044, .50, -.26), (px - .044, .50, -.26)], hair)
    h(ic, 'interior', 0, .04, 0, sign=1, delay=.16)

    # Long continuous tiled gable roof
    build_roof_pair(h, 'roof', w + .28, hh + peak, d / 2 + .18, peak + .05, 'tile', delay=.36)


# ---- 7. 03-03 Large Parasol Goods Stall & Parked Wooden Cargo Cart (大伞摊档与木轮大车) ---------
def _add_parasol_stall_to_card(c, ox=0.0, oz=0.0, scale=1.0):
    """Build a large Song market parasol + wooden goods counter laden with jars & bottles."""
    r = .52 * scale
    pole_h = .96 * scale
    # Central bamboo pole
    c.panel([(ox - .022, 0, oz - .022), (ox + .022, 0, oz - .022),
             (ox + .022, pole_h, oz - .022), (ox - .022, pole_h, oz - .022)], bamboo_dark)
    c.panel([(ox - .022, 0, oz + .022), (ox + .022, 0, oz + .022),
             (ox + .022, pole_h, oz + .022), (ox - .022, pole_h, oz + .022)], bamboo)
    # 10-rib wide parasol canopy
    segs = 10
    for i in range(segs):
        a, b = i * 2 * pi / segs, (i + 1) * 2 * pi / segs
        c.panel([(ox, pole_h + .09 * scale, oz),
                 (ox + r * cos(a), pole_h - .16 * scale, oz + r * sin(a)),
                 (ox + r * cos(b), pole_h - .16 * scale, oz + r * sin(b))],
                'd1b481' if i % 2 == 0 else 'b99762')
        c.panel([(ox, pole_h + .10 * scale, oz),
                 (ox + (r + .01) * cos(a) - .007 * sin(a), pole_h - .155 * scale, oz + (r + .01) * sin(a) + .007 * cos(a)),
                 (ox + (r + .01) * cos(a) + .007 * sin(a), pole_h - .155 * scale, oz + (r + .01) * sin(a) - .007 * cos(a))],
                bark)
    # Wooden counter table under the parasol
    cw, cd, ch = .36 * scale, .22 * scale, .30 * scale
    c.panel([(ox - cw, ch, oz - cd), (ox + cw, ch, oz - cd),
             (ox + cw, ch, oz + cd), (ox - cw, ch, oz + cd)], bamboo)
    for sx in (-cw + .04, cw - .04):
        for sz in (-cd + .03, cd - .03):
            c.panel([(ox + sx - .018, 0, oz + sz), (ox + sx + .018, 0, oz + sz),
                     (ox + sx + .018, ch, oz + sz), (ox + sx - .018, ch, oz + sz)], wood)
    # Rows of tiny Song ceramic bottles, bowls & goods on the counter (密密麻麻小件瓶罐杂货)
    for gx, gz, gh, gcol in (
        (-.24, -.06, .11, 'd9ceb2'), (-.14, .05, .09, jar_col), (-.04, -.05, .12, '8ea09a'),
        (.07, .04, .10, 'd9ceb2'), (.17, -.04, .11, jar_col), (.25, .06, .08, 'b89260'),
    ):
        gx, gz, gh = ox + gx * scale, oz + gz * scale, gh * scale
        c.panel([(gx - .026, ch, gz), (gx + .026, ch, gz),
                 (gx + .020, ch + gh, gz), (gx - .020, ch + gh, gz)], gcol)


def build_nb_umbrella_stall():
    root = group('nb_umbrella_stall')
    h = hinges(root, 'ustall_')
    c = Card()
    _add_parasol_stall_to_card(c, 0.0, 0.0, 1.0)
    h(c, 'body', 0, 0, 0, delay=.12)


def build_nb_umbrella_cart():
    """Large two-wheeled wooden Song cargo cart with spoked wheels & twin shafts (03-03 双轮木货车)."""
    root = group('nb_umbrella_cart')
    h = hinges(root, 'ucart_')
    c = Card()

    # Cart bed, end boards & slatted wooden cargo sides
    bw, bd, base_y, side_h = .56, .28, .28, .30
    c.panel([(-bw, base_y, -bd), (bw, base_y, -bd), (bw, base_y, bd), (-bw, base_y, bd)], wood)
    for ex in (-bw, bw):
        c.panel([(ex, base_y, -bd), (ex, base_y, bd), (ex, base_y + side_h, bd), (ex, base_y + side_h, -bd)], hull_dark)
    # Closed 3D cargo sacks & crates stacked snugly inside the wooden cart box (no floating sheets!)
    for cx0, cx1, cy0, cy1, cz0, cz1, col_top, col_side in (
        (-bw + .06, bw - .06, base_y, base_y + .24, -bd + .04, bd - .04, sack_col, sack_dark),
        (-.36, .30, base_y + .24, base_y + .38, -.18, .18, 'd6c298', sack_col),
    ):
        c.panel([(cx0, cy1, cz0), (cx1, cy1, cz0), (cx1, cy1, cz1), (cx0, cy1, cz1)], col_top)
        c.panel([(cx0, cy0, cz0), (cx1, cy0, cz0), (cx1, cy1, cz0), (cx0, cy1, cz0)], col_side)
        c.panel([(cx0, cy0, cz1), (cx1, cy0, cz1), (cx1, cy1, cz1), (cx0, cy1, cz1)], col_side)
        c.panel([(cx0, cy0, cz0), (cx0, cy0, cz1), (cx0, cy1, cz1), (cx0, cy1, cz0)], col_side)
        c.panel([(cx1, cy0, cz0), (cx1, cy0, cz1), (cx1, cy1, cz1), (cx1, cy1, cz0)], col_side)
    for s in (-1, 1):
        # Slatted side rails
        c.panel([(-bw, base_y, s * bd), (bw, base_y, s * bd),
                 (bw, base_y + side_h, s * bd), (-bw, base_y + side_h, s * bd)], hull_light)
        for rx in (-bw + .04, -.26, .0, .26, bw - .04):
            c.panel([(rx - .02, base_y, s * (bd + .012)), (rx + .02, base_y, s * (bd + .012)),
                     (rx + .02, base_y + side_h + .03, s * (bd + .012)), (rx - .02, base_y + side_h + .03, s * (bd + .012))], wood)
        # Twin shafts extending left (-X) resting forward
        c.add(rect(-bw - .68, base_y + .06, .72, .042), wood, .18 * s, .022)
        # High spoked wooden cart wheel (高大双轮木车轮)
        wy, wr = .32, .31
        wz = (bd + .06) * s
        segs = 12
        for i in range(segs):
            a0, a1 = i * 2 * pi / segs, (i + 1) * 2 * pi / segs
            r_in, r_out = wr - .038, wr
            c.panel([(r_in * cos(a0), wy + r_in * sin(a0), wz),
                     (r_out * cos(a0), wy + r_out * sin(a0), wz),
                     (r_out * cos(a1), wy + r_out * sin(a1), wz),
                     (r_in * cos(a1), wy + r_in * sin(a1), wz)], hull_dark)
        for i in range(6):
            a = i * pi / 3
            dx, dy = .012 * sin(a), .012 * cos(a)
            c.panel([(-wr * .9 * cos(a) - dx, wy - wr * .9 * sin(a) + dy, wz),
                     (-wr * .9 * cos(a) + dx, wy - wr * .9 * sin(a) - dy, wz),
                     (wr * .9 * cos(a) + dx, wy + wr * .9 * sin(a) - dy, wz),
                     (wr * .9 * cos(a) - dx, wy + wr * .9 * sin(a) + dy, wz)], hull_light)
        c.add(oval(0, wy, .055, .055, steps=8), wood, -wz, .024)
    # Front crossbar between shafts
    c.panel([(-bw - .64, base_y + .06, -.19), (-bw - .58, base_y + .06, -.19),
             (-bw - .58, base_y + .10, .19), (-bw - .64, base_y + .10, .19)], wood)
    h(c, 'cart', 0, 0, 0, delay=.14)


# ---- 8. 03-03 Articulated Paper Figures (行人、挑担脚夫、路边坐者) -------------------------------
def build_figure(name, coat_col, hat_type='cap', has_pole=False, sitting=False):
    root = group(name)

    # Torso & head (slotted card + crossed depth spine)
    tc = Card()
    base_z = .16 if sitting else .20
    tc.profile([(-.075, base_z), (.075, base_z), (.062, base_z + .28), (-.062, base_z + .28)], coat_col, .022)
    tc.add(rect(-.068, base_z + .10, .136, .035), ink, .016)
    tc.add(rect(-.068, base_z + .10, .136, .035), ink, -.016)
    # Neck & head
    tc.profile(oval(0, base_z + .345, .046, .054), skin, .020)
    if hat_type == 'straw':
        tc.profile([(-.12, base_z + .37), (.12, base_z + .37), (0, base_z + .44)], thatch, .022)
    else:
        tc.profile([(-.048, base_z + .36), (.048, base_z + .36), (.050, base_z + .415), (-.046, base_z + .415)],
                   hair, .022, edge_color=hair_edge)
    # Crossed depth card so figure reads solidly from all angles
    tc.panel([(0, base_z, -.045), (0, base_z, .045), (0, base_z + .27, .040), (0, base_z + .27, -.040)], coat_col)

    if has_pole:
        # Shoulder carrying pole (扁担) & twin woven baskets (双筐)
        tc.profile(rect(-.38, base_z + .26, .76, .026), bamboo, .018)
        for bx in (-.32, .32):
            tc.profile(stroke([(bx, base_z + .26), (bx - .05, base_z + .08)], .010), bark, .010)
            tc.profile(stroke([(bx, base_z + .26), (bx + .05, base_z + .08)], .010), bark, .010)
            tc.profile([(bx - .08, base_z + .09), (bx + .08, base_z + .09),
                        (bx + .06, base_z - .05), (bx - .06, base_z - .05)], sack_col, .040)
            for s in (-1, 1):
                print_line(tc, (bx - .065, base_z + .02), (bx + .065, base_z + .02), .012, bark, .024 * s)

    tob = tc.export(f'{name}_torso')
    tob.parent = root

    # Hinged arms
    for side, sy in (('l', .042), ('r', -.042)):
        ac = Card()
        if has_pole:
            ac.profile([(-.032, .02), (.032, .02), (.08, .08), (-.03, .08)], coat_col, .016)
            ac.profile(oval(.08, .08, .022, .022), skin, .016)
        else:
            ac.profile([(-.034, .02), (.034, .02), (.040, -.16), (-.044, -.15)], coat_col, .016)
            ac.profile(oval(0, -.17, .022, .024), skin, .016)
        aob = ac.export(f'{name}_arm_{side}')
        aob.parent = root
        aob.location = (0, sy, base_z + .23)

    # Legs (or seated posture on ground)
    if sitting:
        for side, sy in (('l', .034), ('r', -.034)):
            lc = Card()
            lc.profile([(-.03, .16), (.03, .16), (-.10, .06), (-.11, 0), (-.04, 0), (-.03, .09)], '483e39', .016)
            lob = lc.export(f'{name}_leg_{side}')
            lob.parent = root
            lob.location = (0, sy, 0)
    else:
        for side, sy in (('l', .032), ('r', -.032)):
            lc = Card()
            lc.profile([(-.030, -.21), (.030, -.21), (.034, 0), (-.034, 0)], '483e39', .016)
            lc.profile([(-.052, -.22), (.032, -.22), (.032, -.18), (-.044, -.18)], ink, .018)
            lob = lc.export(f'{name}_leg_{side}')
            lob.parent = root
            lob.location = (0, sy, .22)


# ---- 9. 03-03 Song Official Rider on Horse (北桥头戴幞头官宦骑马纸偶) ---------------------------
def build_nb_rider():
    root = group('nb_rider')

    # Horse body (slotted layered cut-paper side silhouettes + saddle + 4 planted legs)
    hc = Card()
    horse_col, horse_dark, saddle_col = '9c7a56', '78593c', '7e4835'
    # Main body profile
    body = [(-.34, .34), (.32, .34), (.36, .48), (.26, .62), (-.26, .62), (-.38, .48)]
    hc.profile(body, horse_col, .085)
    # Saddle blanket & red-brown Song saddle
    hc.profile([(-.14, .46), (.14, .46), (.12, .64), (-.12, .64)], saddle_col, .100)
    hc.profile([(-.10, .62), (.10, .62), (.08, .68), (-.08, .68)], wood, .090)
    # Four legs planted cleanly at z = 0
    for lx, sy in ((-.24, .035), (-.19, -.035), (.20, .035), (.25, -.035)):
        hc.add([(-0.024 + lx, 0), (0.024 + lx, 0), (0.032 + lx, .38), (-0.032 + lx, .38)],
               horse_dark if sy < 0 else horse_col, sy, .022)
        hc.add(rect(lx - .026, 0, .052, .045), ink, sy, .024)
    hob = hc.export('nb_rider_horse_body')
    hob.parent = root

    # Articulated horse neck & head pivot facing -X (toward bridge/sedan)
    head_piv = bpy.data.objects.new('nb_rider_head_pivot', None)
    bpy.context.collection.objects.link(head_piv)
    head_piv.parent = root
    head_piv.location = (-.28, 0, .54)

    nh = Card()
    nh.profile([(-.04, -.04), (.06, -.02), (-.10, .24), (-.18, .20)], horse_col, .056)
    # Horse head & muzzle
    nh.profile([(-.10, .24), (-.24, .16), (-.22, .10), (-.09, .16)], horse_col, .048)
    # Mane & upright ears
    nh.profile([(-.02, .04), (.04, .02), (-.08, .25), (-.12, .25)], bark, .032)
    nh.profile([(-.11, .23), (-.08, .23), (-.09, .30)], horse_dark, .022)
    # Bridle rein line
    nh.profile(stroke([(-.21, .13), (.18, .12)], .010), ink, .012)
    nhob = nh.export('nb_rider_horse_head')
    nhob.parent = head_piv

    # Articulated horse tail pivot on +X rump
    tail_piv = bpy.data.objects.new('nb_rider_tail_pivot', None)
    bpy.context.collection.objects.link(tail_piv)
    tail_piv.parent = root
    tail_piv.location = (.34, 0, .54)
    tc = Card()
    tc.profile([(-.02, 0), (.04, -.02), (.12, -.24), (.05, -.26)], bark, .024)
    tob = tc.export('nb_rider_horse_tail')
    tob.parent = tail_piv

    # Rider: Song official in pale scholarly robe & black winged futou cap (黑色展脚幞头长袍官宦)
    rc = Card()
    robe_col = 'cfc3a4'
    rc.profile([(-.09, .58), (.09, .58), (.07, .88), (-.07, .88)], robe_col, .048)
    rc.panel([(0, .60, -.042), (0, .60, .042), (0, .86, .036), (0, .86, -.036)], robe_col)
    # Hanging robe lap over saddle
    rc.profile([(-.10, .42), (.06, .42), (.08, .60), (-.08, .60)], 'b8ab8b', .108)
    # Head & iconic black Song official futou hat with crisp horizontal wings (展脚幞头)
    rc.profile(oval(-.01, .945, .046, .054), skin, .032)
    rc.profile([(-.055, .96), (.055, .96), (.050, 1.045), (-.050, 1.045)], '2d2729', .038, edge_color=hair_edge)
    # Crisp 3D horizontal futou wings (展脚) visible from all angles
    rc.panel([(-.012, .99, -.16), (.012, .99, -.16), (.012, .99, .16), (-.012, .99, .16)], '2d2729')
    rc.panel([(-.012, 1.012, -.16), (.012, 1.012, -.16), (.012, 1.012, .16), (-.012, 1.012, .16)], '2d2729')
    rc.panel([(-.012, .99, -.16), (-.012, .99, .16), (-.012, 1.012, .16), (-.012, 1.012, -.16)], '2d2729')
    rc.panel([(.012, .99, -.16), (.012, .99, .16), (.012, 1.012, .16), (.012, 1.012, -.16)], '2d2729')
    # Rider arms holding reins forward toward -X
    for sy in (-.046, .046):
        rc.add([(-.02, .80), (.03, .80), (-.16, .68), (-.18, .72)], robe_col, sy, .020)
        rc.add(oval(-.18, .70, .022, .022), skin, sy, .018)
    rob = rc.export('nb_rider_official')
    rob.parent = root


def render_previews(out_dir: Path):
    """Render Cycles CPU close-up thumbnails for self-inspection."""
    out_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.render.image_settings.file_format = 'PNG'

    # Setup simple paper material using vertex color 'ink' so Cycles renders exact colors
    mat = bpy.data.materials.get('paper')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_node = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.85
    vc = nt.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'ink'
    nt.links.new(vc.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out_node.inputs['Surface'])

    # Warm sunlight + soft world
    world = bpy.data.worlds.new('preview_world')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.88, 0.84, 0.74, 1.0)
        bg.inputs['Strength'].default_value = 0.65

    sun_data = bpy.data.lights.new('sun', type='SUN')
    sun_data.energy = 3.2
    sun = bpy.data.objects.new('sun', sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (0.75, 0.25, 0.65)

    cam_data = bpy.data.cameras.new('cam')
    cam_data.lens = 45
    cam = bpy.data.objects.new('cam', cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    all_roots = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.parent is None]

    def set_tree_hide(root_obj, hide):
        root_obj.hide_render = hide
        for ch in root_obj.children_recursive:
            ch.hide_render = hide

    shots = [
        ('ne_moored_barge_outer', (-1.8, -3.4, 1.9), (-0.1, 0.0, 0.50)),
        ('nb_teahouse_row', (2.4, -4.0, 2.1), (0.0, 0.0, 0.55)),
        ('nb_umbrella_cart', (1.4, -2.0, 1.2), (-0.1, 0.0, 0.35)),
        ('nb_umbrella_stall', (1.3, -1.8, 1.15), (0.0, 0.0, 0.45)),
        ('nb_rider', (-1.2, -1.7, 1.1), (-0.05, 0.0, 0.52)),
    ]
    for name, cam_loc, target in shots:
        for r in all_roots:
            set_tree_hide(r, r.name != name)
        cam.location = cam_loc
        direction = Vector(target) - Vector(cam_loc)
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(out_dir / f'{name}.png')
        bpy.ops.render.render(write_still=True)


def main():
    if not bpy.app.background:
        raise RuntimeError('Run with --background in a separate Blender process')
    bpy.ops.wm.read_factory_settings(use_empty=True)

    build_ne_open_shop()
    build_ne_bamboo_fence()
    build_ne_moored_barge()
    build_ne_moored_barge_outer()
    build_ne_mooring_post()
    build_nb_teahouse_row()
    build_nb_umbrella_stall()
    build_nb_umbrella_cart()
    build_figure('nb_pedestrian', '5c6d78', hat_type='cap', has_pole=False)
    build_figure('nb_porter', '8c6747', hat_type='straw', has_pole=True)
    build_figure('nb_seated_folk', '766552', hat_type='cap', sitting=True)
    build_nb_rider()

    export_glb(OUT)

    if '--render-dir' in sys.argv:
        idx = sys.argv.index('--render-dir')
        render_previews(Path(sys.argv[idx + 1]))

    if '--check' in sys.argv:
        verify_glb(OUT, [
            'ne_open_shop',
            'ne_bamboo_fence',
            'ne_moored_barge',
            'ne_moored_barge_outer',
            'ne_mooring_post',
            'nb_teahouse_row',
            'nb_umbrella_stall',
            'nb_umbrella_cart',
            'nb_pedestrian',
            'nb_porter',
            'nb_seated_folk',
            'nb_rider',
        ])


if __name__ == '__main__':
    main()
