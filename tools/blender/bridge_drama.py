"""Build Chapter 03 Rainbow Bridge core drama cut-paper assets (03-02 & 03-04) in Blender.

Exports:
  public/scenes/03-rainbow-bridge/drama.glb

Assets (strictly faithful to 1:1 original scroll slices 03-02 & 03-04):
  - crisis_barge: 3.6u Song cargo barge with woven bamboo canopy, stern rudder cabin,
      47-deg semi-lowered mast (peak y <= 1.66, strictly clear of arch!), fan of 12+ taut
      rigging lines, and 4 groups of 16 paper crewmen (bow poling/shouting, canopy-top
      poling/catching, mid-cabin window/climbing, stern windlass & side poling).
  - bridge_onlooker_group (plus single / pair / trio variants): east-railing leaning citizens.
  - rescue_rope: wavy spiral-coiled rescue rope thrown from the east bridge crest railing.
  - corridor_watcher: 2 leaning figures inside the north-bank waterside timber corridor.
  - bridge_mat_stall: diamond-lattice woven bamboo mat square awning stall + goods + vendor.
  - bridge_umbrella_stall: large radial bamboo-ribbed oiled-paper umbrella stall + goods + vendor.
  - bridge_cross_pole: tall timber lantern/watch pole with upper cross-bars outside east rail.
  - bridge_foot_skiff: slender pointed open wooden skiff moored by the south bridge foot.
  - bridge_sedan: tall narrow black-topped curtained bamboo sedan with EXACTLY 2 pole bearers
      (1 front, 1 rear, per 1:1 scroll slice) + 2 gesturing retainers.
  - bridge_official_rider: tall-hatted official on horseback + 1 gesturing footman ahead.

Coordinate convention in Card.panel((x, y_up, z)):
  Directly maps to Three.js (x, y_up, z) after glTF Y-up export.

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/bridge_drama.py -- --check
  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/bridge_drama.py -- --check --render <dir>
"""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, export_glb, group, verify_glb  # noqa: E402

OUT = ROOT / 'public/scenes/03-rainbow-bridge/drama.glb'

# Song scroll warm cut-paper palette (consistent with rainbow_bridge.py & wharf.py)
wood = '6f4e37'
wood_dark = '4e3525'
timber_light = '9c7852'
hull_light = 'a6794d'
hull_mid = '8c613b'
hull_dark = '66452b'
canopy = 'cbb282'
canopy_dark = '9e8255'
bamboo = 'c9a262'
bamboo_dark = '8c6a3b'
rope_col = 'b89d70'
rope_dark = '7c6240'
mat_light = 'd6be8e'
mat_mid = 'b89b67'
mat_line = '6b5234'
umb_light = 'd4b783'
umb_dark = 'b6935d'
sedan_black = '2c292b'
sedan_frame = '5b3f2b'
curtain_col = 'c8b38a'
curtain_dark = '8e7a58'
skin = 'e6b88e'
hair = '362f32'
ink = '3b2e26'
cream = 'ece1c2'
robe_indigo = '465c6b'
robe_ochre = 'b5824a'
robe_rust = '9c533c'
robe_sage = '6b7b66'
robe_slate = '566368'
robe_cream = 'dfd2b2'
robe_brown = '7d5d42'
trouser_dark = '453b36'
horse_coat = 'c8b79e'
horse_shade = 'a8967b'
horse_mane = '4b3c32'
saddle_red = '914436'


# ---- 3D Paper Geometry Primitives (in Three.js x, y_up, z) --------------------------------------
def add_box(c, x0, y0, z0, x1, y1, z1, col, side_col=None, top_col=None):
    """Closed 6-sided folded paper box in Three.js coordinates."""
    sc = side_col or col
    tc = top_col or col
    # Front (+z1) & back (z0)
    c.panel([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], col)
    c.panel([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], col)
    # Left (x0) & right (x1)
    c.panel([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], sc)
    c.panel([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], sc)
    # Top (y1) & bottom (y0)
    c.panel([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], tc)
    c.panel([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], sc)


def add_rod(c, p0, p1, r, col, shade_col=None):
    """4-sided folded paper rod/pole/rope from p0=(x,y,z) to p1=(x,y,z) with half-width r."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = (dx * dx + dy * dy + dz * dz) ** 0.5
    if length < 1e-5:
        return
    ux, uy, uz = dx / length, dy / length, dz / length
    # Build two orthogonal basis vectors perpendicular to u
    if abs(uy) < 0.92:
        rx, ry, rz = 0.0, 1.0, 0.0
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
    # a = normalize(u x r)
    ax = uy * rz - uz * ry
    ay = uz * rx - ux * rz
    az = ux * ry - uy * rx
    al = (ax * ax + ay * ay + az * az) ** 0.5 or 1.0
    ax, ay, az = ax / al * r, ay / al * r, az / al * r
    # b = normalize(u x a)
    bx = uy * az - uz * ay
    by = uz * ax - ux * az
    bz = ux * ay - uy * ax
    bl = (bx * bx + by * by + bz * bz) ** 0.5 or 1.0
    bx, by, bz = bx / bl * r, by / bl * r, bz / bl * r

    offs = [
        (ax + bx, ay + by, az + bz),
        (-ax + bx, -ay + by, -az + bz),
        (-ax - bx, -ay - by, -az - bz),
        (ax - bx, ay - by, az - bz),
    ]
    sc = shade_col or col
    for i in range(4):
        o0 = offs[i]
        o1 = offs[(i + 1) % 4]
        q0 = (p0[0] + o0[0], p0[1] + o0[1], p0[2] + o0[2])
        q1 = (p0[0] + o1[0], p0[1] + o1[1], p0[2] + o1[2])
        q2 = (p1[0] + o1[0], p1[1] + o1[1], p1[2] + o1[2])
        q3 = (p1[0] + o0[0], p1[1] + o0[1], p1[2] + o0[2])
        c.panel([q0, q1, q2, q3], col if i % 2 == 0 else sc)
    # Closed end-caps so no hollow dark openings appear on poles, muzzles, or arms
    c.panel([(p0[0] + o[0], p0[1] + o[1], p0[2] + o[2]) for o in offs[::-1]], sc)
    c.panel([(p1[0] + o[0], p1[1] + o[1], p1[2] + o[2]) for o in offs], col)


def add_quad_xform(c, pts, col, ox, oy, oz, yaw, pitch=0.0):
    """Transform local (x, y, z) points by pitch(X), then yaw(Y), then translate (ox, oy, oz)."""
    cy, sy = cos(yaw), sin(yaw)
    cp, sp = cos(pitch), sin(pitch)
    out = []
    for lx, ly, lz in pts:
        # Pitch around X
        y1 = ly * cp - lz * sp
        z1 = ly * sp + lz * cp
        x1 = lx
        # Yaw around Y (Three.js right-handed: x' = x*cy + z*sy, z' = -x*sy + z*cy)
        xw = x1 * cy + z1 * sy + ox
        zw = -x1 * sy + z1 * cy + oz
        yw = y1 + oy
        out.append((xw, yw, zw))
    c.panel(out, col)


def add_figure(
    c,
    ox,
    oy,
    oz,
    yaw=0.0,
    coat=robe_indigo,
    trouser=trouser_dark,
    hat='bun',
    lean=0.0,
    arm_l='down',
    arm_r='down',
    scale=1.0,
    half_body=False,
    sash=None,
):
    """Build a crisp folded-paper Song figure standing at (ox, oy, oz), facing local +Z.

    Total height ~0.62 * scale (matching wharf.py / scholar.py).
    Local +Z = forward (facing direction), +Y = up, +X = figure's left.
    """
    s = scale
    cy, sy = cos(yaw), sin(yaw)

    def pt(lx, ly, lz):
        lx, ly, lz = lx * s, ly * s, lz * s
        return (lx * cy + lz * sy + ox, ly + oy, -lx * sy + lz * cy + oz)

    def box_loc(x0, y0, z0, x1, y1, z1, col, scol=None, tcol=None):
        sc = scol or col
        tc = tcol or col
        c.panel([pt(x0, y0, z1), pt(x1, y0, z1), pt(x1, y1, z1), pt(x0, y1, z1)], col)
        c.panel([pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y1, z0), pt(x1, y1, z0)], col)
        c.panel([pt(x0, y0, z0), pt(x0, y0, z1), pt(x0, y1, z1), pt(x0, y1, z0)], sc)
        c.panel([pt(x1, y0, z1), pt(x1, y0, z0), pt(x1, y1, z0), pt(x1, y1, z1)], sc)
        c.panel([pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y1, z0), pt(x0, y1, z0)], tc)
        c.panel([pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x0, y0, z1)], sc)

    # Legs (unless half-body window watcher)
    if not half_body:
        for sx in (-0.036, 0.036):
            box_loc(sx - 0.022, 0.0, -0.026, sx + 0.022, 0.22, 0.026, trouser, ink)
            # Song cloth shoes
            box_loc(sx - 0.024, 0.0, -0.026, sx + 0.024, 0.036, 0.046, ink)

    # Torso (leaning forward along +Z by lean)
    hip_y = 0.04 if half_body else 0.20
    sh_y = 0.46 if not half_body else 0.30
    sh_z = lean * 0.24
    # Front/back slanted torso quads
    tw, td = 0.078, 0.040
    c.panel([pt(-tw, hip_y, td), pt(tw, hip_y, td), pt(tw * 0.92, sh_y, sh_z + td), pt(-tw * 0.92, sh_y, sh_z + td)], coat)
    c.panel([pt(tw, hip_y, -td), pt(-tw, hip_y, -td), pt(-tw * 0.92, sh_y, sh_z - td), pt(tw * 0.92, sh_y, sh_z - td)], coat)
    c.panel([pt(-tw, hip_y, -td), pt(-tw, hip_y, td), pt(-tw * 0.92, sh_y, sh_z + td), pt(-tw * 0.92, sh_y, sh_z - td)], wood_dark if coat == robe_brown else coat)
    c.panel([pt(tw, hip_y, td), pt(tw, hip_y, -td), pt(tw * 0.92, sh_y, sh_z - td), pt(tw * 0.92, sh_y, sh_z + td)], wood_dark if coat == robe_brown else coat)
    c.panel([pt(-tw * 0.92, sh_y, sh_z + td), pt(tw * 0.92, sh_y, sh_z + td), pt(tw * 0.92, sh_y, sh_z - td), pt(-tw * 0.92, sh_y, sh_z - td)], coat)

    if sash and not half_body:
        box_loc(-tw - 0.006, 0.25, -td - 0.006 + sh_z * 0.2, tw + 0.006, 0.285, td + 0.006 + sh_z * 0.2, sash)

    # Head & headwear
    hd_y = sh_y + 0.015
    hd_z = sh_z + lean * 0.06
    box_loc(-0.044, hd_y, hd_z - 0.042, 0.044, hd_y + 0.105, hd_z + 0.046, skin)
    if hat == 'bun':
        box_loc(-0.047, hd_y + 0.072, hd_z - 0.046, 0.047, hd_y + 0.116, hd_z + 0.036, hair)
        box_loc(-0.022, hd_y + 0.112, hd_z - 0.022, 0.022, hd_y + 0.145, hd_z + 0.016, hair)
    elif hat == 'cap':
        box_loc(-0.049, hd_y + 0.074, hd_z - 0.049, 0.049, hd_y + 0.125, hd_z + 0.044, ink)
        box_loc(-0.032, hd_y + 0.122, hd_z - 0.032, 0.032, hd_y + 0.150, hd_z + 0.015, ink)
    elif hat == 'official':
        # Song tall futou official cap with stiff horizontal wings (高冠幞头)
        box_loc(-0.050, hd_y + 0.076, hd_z - 0.050, 0.050, hd_y + 0.142, hd_z + 0.046, sedan_black)
        box_loc(-0.036, hd_y + 0.140, hd_z - 0.036, 0.036, hd_y + 0.188, hd_z + 0.026, sedan_black)
        # Signature Song horizontal futou wings
        box_loc(-0.185, hd_y + 0.105, hd_z - 0.018, 0.185, hd_y + 0.125, hd_z + 0.002, sedan_black)
    elif hat == 'straw':
        # Broad conical bamboo hat
        top_p = pt(0, hd_y + 0.165, hd_z)
        r_hat = 0.115
        for i in range(8):
            a0, a1 = i * pi / 4, (i + 1) * pi / 4
            c.panel([top_p, pt(r_hat * cos(a0), hd_y + 0.095, hd_z + r_hat * sin(a0)),
                     pt(r_hat * cos(a1), hd_y + 0.095, hd_z + r_hat * sin(a1))],
                    bamboo if i % 2 == 0 else canopy_dark)

    # Arms (returns world hand positions so poles/ropes can attach cleanly)
    hands = {}
    for side, sx, pose in (('l', 0.088, arm_l), ('r', -0.088, arm_r)):
        p_sh = pt(sx, sh_y - 0.025, sh_z)
        if pose == 'point_fwd':
            p_hd = pt(sx * 0.7, sh_y - 0.01, sh_z + 0.22)
        elif pose == 'point_up':
            p_hd = pt(sx * 0.9, sh_y + 0.15, sh_z + 0.16)
        elif pose == 'both_up':
            p_hd = pt(sx * 0.85, sh_y + 0.20, sh_z + 0.08)
        elif pose == 'lean_rail':
            p_hd = pt(sx * 0.75, sh_y - 0.08, sh_z + 0.18)
        elif pose == 'pole_low':
            p_hd = pt(sx * 0.65, sh_y - 0.13, sh_z + 0.16)
        elif pose == 'pole_high':
            p_hd = pt(sx * 0.6, sh_y + 0.16, sh_z + 0.14)
        elif pose == 'pull_back':
            p_hd = pt(sx * 0.7, sh_y - 0.04, sh_z + 0.15)
        elif pose == 'carry_shoulder':
            p_hd = pt(sx * 0.95, sh_y + 0.03, sh_z + 0.06)
        elif pose == 'reins':
            p_hd = pt(sx * 0.55, sh_y - 0.07, sh_z + 0.14)
        else:  # 'down'
            p_hd = pt(sx * 1.05, sh_y - 0.18, sh_z + 0.02)
        add_rod(c, p_sh, p_hd, 0.022 * s, coat, ink)
        add_rod(c, p_hd, (p_hd[0], p_hd[1] - 0.018 * s, p_hd[2]), 0.020 * s, skin)
        hands[side] = p_hd
    return hands


# ---- 1. Crisis Barge (03-02 核心大漕船 + 半倒桅杆 + 16 名四组船工) -------------------------------
def build_crisis_barge():
    """3.6u long x 1.06u wide Song cargo barge.
    Local -X = bow (pointing toward bridge arch), +X = stern, +Y = up, Z = width (-0.53..+0.53).
    Mast tilts ~47 deg toward stern (+X), peak strictly y <= 1.65 (never clips bridge arch!).
    """
    root = group('crisis_barge')
    c = Card()

    half_l = 1.80
    half_w = 0.53

    # 1. Hull bottom, deck, high flared wooden sides & double hull binding cables
    # Tapered bow (-1.80..-1.15) and stern (+1.20..+1.80)
    hull_pts = [
        (-1.80, 0.24, 0.24), (-1.45, 0.10, 0.44), (-1.10, 0.04, 0.52),
        (1.10, 0.04, 0.52), (1.48, 0.12, 0.46), (1.80, 0.28, 0.30),
    ]
    top_pts = [
        (-1.82, 0.40, 0.28), (-1.45, 0.34, 0.48), (-1.10, 0.32, 0.53),
        (1.10, 0.32, 0.53), (1.48, 0.38, 0.49), (1.80, 0.52, 0.34),
    ]
    # Deck surface at y = 0.24
    for i in range(len(hull_pts) - 1):
        x0, _, w0 = top_pts[i]
        x1, _, w1 = top_pts[i + 1]
        c.panel([(x0, 0.24, -w0 * 0.92), (x1, 0.24, -w1 * 0.92),
                 (x1, 0.24, w1 * 0.92), (x0, 0.24, w0 * 0.92)], hull_dark)
    # Port (-Z) and starboard (+Z) hull planks
    for s in (-1, 1):
        for i in range(len(hull_pts) - 1):
            bx0, by0, bw0 = hull_pts[i]
            bx1, by1, bw1 = hull_pts[i + 1]
            tx0, ty0, tw0 = top_pts[i]
            tx1, ty1, tw1 = top_pts[i + 1]
            col = hull_light if i % 2 == 0 else hull_mid
            c.panel([(bx0, by0, s * bw0), (bx1, by1, s * bw1),
                     (tx1, ty1, s * tw1), (tx0, ty0, s * tw0)], col)
            # Outer gunwale trim strip
            add_rod(c, (tx0, ty0, s * (tw0 + 0.012)), (tx1, ty1, s * (tw1 + 0.012)), 0.018, wood_dark)
        # Two thick binding cables wrapped around the hull waist (原画两道箍船粗缆)
        for cx_band in (-0.85, 0.35):
            add_rod(c, (cx_band, 0.08, s * 0.535), (cx_band, 0.34, s * 0.545), 0.016, rope_dark)

    # Bow & stern transoms
    c.panel([(-1.80, 0.24, -0.24), (-1.80, 0.24, 0.24), (-1.82, 0.40, 0.28), (-1.82, 0.40, -0.28)], hull_mid)
    c.panel([(1.80, 0.28, -0.30), (1.80, 0.28, 0.30), (1.80, 0.52, 0.34), (1.80, 0.52, -0.34)], hull_mid)
    # Bow mooring bitts & coiled hawser
    add_box(c, -1.62, 0.24, -0.14, -1.46, 0.42, 0.14, wood, wood_dark, rope_col)

    # 2. Forward Arched Woven Bamboo Canopy (x in [-1.18, -0.20], peak y = 0.72)
    arch_prof = [(-0.44, 0.34), (-0.34, 0.58), (-0.16, 0.70), (0.0, 0.73),
                 (0.16, 0.70), (0.34, 0.58), (0.44, 0.34)]
    cx0, cx1 = -1.16, -0.18
    for i in range(len(arch_prof) - 1):
        z0, y0 = arch_prof[i]
        z1, y1 = arch_prof[i + 1]
        col = canopy if i % 2 == 0 else canopy_dark
        c.panel([(cx0, y0, z0), (cx1, y0, z0), (cx1, y1, z1), (cx0, y1, z1)], col)
    # Bamboo ribs across forward canopy
    for rx in (-1.12, -0.88, -0.64, -0.40, -0.20):
        for i in range(len(arch_prof) - 1):
            z0, y0 = arch_prof[i]
            z1, y1 = arch_prof[i + 1]
            add_rod(c, (rx, y0 + 0.012, z0), (rx, y1 + 0.012, z1), 0.011, wood_dark)
    # Dark interior bulkhead at bow end of canopy
    c.panel([(cx0, 0.24, -0.42), (cx0, 0.24, 0.42), (cx0, 0.66, 0.24), (cx0, 0.66, -0.24)], wood_dark)

    # 3. Mid-section Timber Cabin with Lattice Windows & Spare Bamboo Poles on Gunwale (x in [-0.18, +0.92])
    add_box(c, -0.18, 0.24, -0.42, 0.92, 0.84, 0.42, hull_mid, wood, canopy_dark)
    # Subtle arched cabin roof
    for s in (-1, 1):
        c.panel([(-0.20, 0.84, s * 0.45), (0.94, 0.84, s * 0.45),
                 (0.94, 0.92, 0.0), (-0.20, 0.92, 0.0)], canopy if s > 0 else canopy_dark)
        # Timber window frames & dark window openings on both sides
        for wx in (0.04, 0.36, 0.68):
            c.panel([(wx - 0.11, 0.46, s * 0.432), (wx + 0.11, 0.46, s * 0.432),
                     (wx + 0.11, 0.72, s * 0.432), (wx - 0.11, 0.72, s * 0.432)], wood_dark)
            # Lattice mullions
            add_rod(c, (wx, 0.46, s * 0.44), (wx, 0.72, s * 0.44), 0.009, timber_light)
            add_rod(c, (wx - 0.11, 0.59, s * 0.44), (wx + 0.11, 0.59, s * 0.44), 0.009, timber_light)
        # Bundle of spare bamboo poles lashed outside mid-hull gunwale (原画船帮外挂备用长篙束)
        for pz_off, py_off in ((0.03, 0.25), (0.055, 0.29), (0.04, 0.33)):
            add_rod(c, (-0.32, py_off, s * (0.51 + pz_off)), (1.06, py_off + 0.06, s * (0.51 + pz_off)), 0.012, bamboo, bamboo_dark)

    # 4. High Stern Rudder Cabin / Helmsman Deck & Long Balanced Rudder (x in [0.92, 1.72])
    add_box(c, 0.92, 0.24, -0.40, 1.66, 0.98, 0.40, wood, wood_dark, timber_light)
    # Stern rail around windlass platform
    for s in (-1, 1):
        add_rod(c, (0.94, 1.14, s * 0.38), (1.64, 1.14, s * 0.38), 0.015, wood)
        for px in (0.96, 1.30, 1.62):
            add_rod(c, (px, 0.98, s * 0.38), (px, 1.16, s * 0.38), 0.015, wood_dark)
    # Windlass drum on stern deck (船尾绞盘)
    add_box(c, 1.18, 0.98, -0.22, 1.34, 1.16, 0.22, timber_light, wood_dark, rope_col)
    # Long balanced stern rudder blade entering water
    c.panel([(1.74, 0.44, 0.02), (2.18, 0.14, 0.02), (2.14, -0.02, 0.02), (1.72, 0.10, 0.02)], wood_dark)
    c.panel([(1.74, 0.44, -0.02), (2.18, 0.14, -0.02), (2.14, -0.02, -0.02), (1.72, 0.10, -0.02)], wood_dark)
    add_rod(c, (1.60, 0.98, 0.0), (1.84, 0.34, 0.0), 0.024, wood)

    # 5. Half-Lowered Mast (tilted ~47 deg toward stern +X; peak strictly y = 1.64 <= 1.68!)
    mast_base = (-0.24, 0.42, 0.0)
    mast_len = 1.72
    mast_ang = 46.5 * pi / 180.0  # from vertical toward +X (stern)
    mast_top = (
        mast_base[0] + mast_len * sin(mast_ang),  # ~+1.01
        mast_base[1] + mast_len * cos(mast_ang),  # ~1.60 (strictly <= 1.68!)
        0.0,
    )
    add_rod(c, mast_base, mast_top, 0.036, wood, wood_dark)
    # Pulley block & small pennant tassel at masthead
    add_box(c, mast_top[0] - 0.04, mast_top[1] - 0.03, -0.03,
            mast_top[0] + 0.05, mast_top[1] + 0.05, 0.03, wood_dark, ink)
    c.panel([
        (mast_top[0] + 0.04, mast_top[1] + 0.04, 0.0),
        (mast_top[0] + 0.20, mast_top[1] - 0.02, 0.02),
        (mast_top[0] + 0.16, mast_top[1] - 0.09, -0.01),
    ], robe_rust)

    # Fan of 12 taut rigging lines & halyards between mast and stern windlass / gunwales
    rig_anchors = [
        (0.95, (1.24, 1.08, -0.18)), (0.95, (1.24, 1.08, 0.18)),
        (0.88, (1.42, 1.04, -0.34)), (0.88, (1.42, 1.04, 0.34)),
        (0.78, (1.12, 1.02, -0.36)), (0.78, (1.12, 1.02, 0.36)),
        (0.68, (0.88, 0.84, -0.42)), (0.68, (0.88, 0.84, 0.42)),
        (0.56, (0.62, 0.82, -0.44)), (0.56, (0.62, 0.82, 0.44)),
        (0.82, (0.28, 0.86, 0.0)),   (0.45, (1.26, 1.12, 0.0)),
    ]
    for frac, target in rig_anchors:
        mp = (
            mast_base[0] + (mast_top[0] - mast_base[0]) * frac,
            mast_base[1] + (mast_top[1] - mast_base[1]) * frac,
            0.0,
        )
        add_rod(c, mp, target, 0.007, rope_col, rope_dark)

    # 6. Four Groups of Crewmen (16 figures total, distinct poses, zero canopy clipping)
    # Group 1: Bow foredeck (4 crewmen: 2 shouting/pointing toward bridge arch, 2 poling into water)
    add_figure(c, -1.62, 0.24, -0.12, yaw=-pi / 2 - 0.18, coat=robe_cream, hat='bun', lean=0.45,
               arm_l='point_fwd', arm_r='point_up', scale=0.92)
    add_figure(c, -1.52, 0.24, 0.15, yaw=-pi / 2 + 0.12, coat=robe_ochre, hat='cap', lean=0.40,
               arm_l='point_up', arm_r='point_fwd', scale=0.92)
    h_p1 = add_figure(c, -1.32, 0.24, -0.22, yaw=-pi / 2 - 0.35, coat=robe_indigo, hat='bun', lean=0.35,
                      arm_l='pole_low', arm_r='pole_low', scale=0.92)
    h_p2 = add_figure(c, -1.26, 0.24, 0.24, yaw=-pi / 2 + 0.35, coat=robe_sage, hat='bun', lean=0.35,
                      arm_l='pole_low', arm_r='pole_low', scale=0.92)
    # 3 long bamboo poles thrusting into water at the bow
    add_rod(c, (-1.10, 0.66, -0.18), (-1.75, -0.04, -0.58), 0.011, bamboo, bamboo_dark)
    add_rod(c, (-1.04, 0.68, 0.20), (-1.70, -0.04, 0.56), 0.011, bamboo, bamboo_dark)
    add_rod(c, (h_p1['l'][0] + 0.16, h_p1['l'][1] + 0.18, h_p1['l'][2]), (-1.82, -0.04, -0.32), 0.010, bamboo, bamboo_dark)

    # Group 2: Forward canopy top (4 crewmen: 1 lunging/pointing, 2 bracing long poles upward/catching rope, 1 pulling mast line)
    add_figure(c, -1.00, 0.72, -0.05, yaw=-pi / 2, coat=robe_cream, hat='bun', lean=0.42,
               arm_l='point_fwd', arm_r='point_up', scale=0.90)
    h_top1 = add_figure(c, -0.74, 0.73, 0.08, yaw=-pi / 2 + 0.10, coat=robe_slate, hat='cap', lean=0.18,
                        arm_l='pole_high', arm_r='pole_high', scale=0.90)
    add_figure(c, -0.54, 0.73, -0.08, yaw=-pi / 2 - 0.10, coat=robe_ochre, hat='bun', lean=0.15,
               arm_l='both_up', arm_r='both_up', scale=0.90)
    add_figure(c, -0.38, 0.72, 0.06, yaw=pi / 2, coat=robe_brown, hat='bun', lean=0.22,
               arm_l='pull_back', arm_r='pull_back', scale=0.90)
    # Long bamboo pole held aloft by canopy-top crewman (tip y = 1.62 <= 1.68, x = -1.42 well inside bow envelope!)
    add_rod(c, (h_top1['r'][0] + 0.22, h_top1['r'][1] - 0.24, h_top1['r'][2]),
            (-1.42, 1.62, 0.14), 0.011, bamboo, bamboo_dark)

    # Group 3: Mid-cabin window & side walkways (3 crewmen: 1 warm-rust half-body peering from cabin window, 2 on gunwale)
    add_figure(c, 0.36, 0.46, 0.43, yaw=0.0, coat=robe_rust, hat='bun', lean=0.25,
               arm_l='lean_rail', arm_r='lean_rail', scale=0.86, half_body=True)
    add_figure(c, -0.02, 0.35, 0.46, yaw=-pi / 2 + 0.18, coat=robe_cream, hat='bun', lean=0.22,
               arm_l='pole_high', arm_r='pull_back', scale=0.88)
    add_figure(c, 0.62, 0.35, -0.46, yaw=-pi / 2 - 0.18, coat=robe_indigo, hat='cap', lean=0.24,
               arm_l='pull_back', arm_r='pull_back', scale=0.88)

    # Group 4: Stern high deck & starboard side-poler (5 crewmen: 4 hauling mast ropes around windlass, 1 poling sideways)
    add_figure(c, 1.04, 0.98, -0.18, yaw=-pi / 2 + 0.15, coat=robe_ochre, hat='bun', lean=0.35,
               arm_l='point_fwd', arm_r='pull_back', scale=0.90)
    add_figure(c, 1.18, 0.98, 0.18, yaw=-pi / 2 - 0.25, coat=robe_indigo, hat='cap', lean=0.28,
               arm_l='pull_back', arm_r='pull_back', scale=0.90)
    add_figure(c, 1.42, 0.98, -0.14, yaw=-pi / 2 + 0.10, coat=robe_cream, hat='bun', lean=0.30,
               arm_l='pull_back', arm_r='pull_back', scale=0.90)
    add_figure(c, 1.50, 0.98, 0.18, yaw=-pi / 2 - 0.15, coat=robe_sage, hat='bun', lean=0.30,
               arm_l='pull_back', arm_r='pull_back', scale=0.90)
    # Starboard side-poler bracing a long horizontal pole outward into the water
    h_side = add_figure(c, 1.24, 0.34, 0.47, yaw=0.0, coat=robe_brown, hat='bun', lean=0.45,
                        arm_l='pole_low', arm_r='pole_low', scale=0.90)
    add_rod(c, (h_side['l'][0], h_side['l'][1] + 0.12, h_side['l'][2] - 0.22),
            (1.38, -0.02, 1.38), 0.011, bamboo, bamboo_dark)

    ob = c.export('crisis_barge_body')
    ob.parent = root
    return root


# ---- 2. Organic Multi-Facing Bridge Crowds & Rescue Rope (03-02/03-04 桥上密密麻麻自然人群) ----
def build_onlookers_and_rope():
    """Irregular, organic Song bridge crowds:
    - East railing groups face +X (east toward the crisis barge) with natural rail-resting/varied postures (not stiff zombie arms!).
    - West side crowds face varied natural directions (west toward stalls, uphill, downhill, chatting) with relaxed arms.
    """
    # Specs tuple: (dx, dz, yaw, coat, hat, lean, arm_l, arm_r, scale)
    for gname, specs in (
        ('bridge_onlooker_group', [
            (-0.04, -0.34, pi / 2 + 0.12, robe_indigo, 'cap',   0.26, 'down',      'lean_rail', 0.96),
            ( 0.05, -0.05, pi / 2 - 0.08, robe_cream,  'straw', 0.30, 'lean_rail', 'down',      0.92),
            (-0.08,  0.22, pi / 2 + 0.22, robe_ochre,  'bun',   0.20, 'down',      'point_fwd', 0.98),
            ( 0.04,  0.46, pi / 2 - 0.16, robe_slate,  'bun',   0.28, 'down',      'down',      0.90),
        ]),
        ('bridge_onlooker_pair', [
            (-0.06, -0.18, pi / 2 + 0.18, robe_sage,   'bun',   0.24, 'down',      'lean_rail', 0.94),
            ( 0.05,  0.14, pi / 2 - 0.12, robe_rust,   'cap',   0.22, 'lean_rail', 'down',      0.98),
        ]),
        ('bridge_onlooker_single', [
            ( 0.00,  0.00, pi / 2 + 0.05, robe_slate,  'straw', 0.28, 'down',      'lean_rail', 0.95),
        ]),
        ('bridge_crowd_west', [
            (-0.06, -0.38, -pi / 2 + 0.20, robe_cream,  'bun',   0.08, 'down', 'down', 0.94),
            ( 0.08, -0.12,  pi - 0.22,     robe_indigo, 'straw', 0.12, 'down', 'down', 0.98),
            (-0.05,  0.16,  0.18,          robe_rust,   'cap',   0.10, 'down', 'down', 0.91),
            ( 0.09,  0.42, -pi / 2 - 0.25, robe_sage,   'bun',   0.06, 'down', 'down', 0.96),
        ]),
        ('bridge_crowd_west_b', [
            ( 0.06, -0.28,  0.25,          robe_ochre,  'cap',   0.10, 'down', 'down', 0.95),
            (-0.07,  0.02, -pi / 2 + 0.10, robe_slate,  'bun',   0.12, 'down', 'down', 0.90),
            ( 0.05,  0.30,  pi + 0.18,     robe_brown,  'straw', 0.14, 'down', 'down', 0.97),
        ]),
    ):
        root = group(gname)
        c = Card()
        for dx, dz, yaw, coat, hat, lean, al, ar, sc in specs:
            add_figure(c, dx, 0.0, dz, yaw=yaw, coat=coat, hat=hat, lean=lean,
                       arm_l=al, arm_r=ar, scale=sc, sash=wood_dark)
        ob = c.export(f'{gname}_body')
        ob.parent = root

    # Rescue rope: originates at (0, 0, 0) on top of east rail, cascades down & east (+X) with wavy spiral coils
    rope_root = group('rescue_rope')
    rc = Card()
    segs = 26
    pts = []
    for i in range(segs + 1):
        t = i / segs
        # Drops 1.35u down (-Y) and reaches 0.78u east (+X) toward barge bow with signature spiral wave
        rx = 0.08 + 0.72 * (t ** 0.85) + 0.11 * sin(t * pi * 3.5) * sin(t * pi)
        ry = -1.35 * t + 0.04 * cos(t * pi * 4.0) * sin(t * pi)
        rz = 0.14 * cos(t * pi * 3.5) * sin(t * pi) - 0.12 * t
        pts.append((rx, ry, rz))
    for i in range(segs):
        add_rod(rc, pts[i], pts[i + 1], 0.011, rope_col, rope_dark)
    # Natural wavy hanging tail end (no stiff circular ring)
    p_end = pts[-1]
    add_rod(rc, p_end, (p_end[0] + 0.04, p_end[1] - 0.12, p_end[2] - 0.02), 0.010, rope_col, rope_dark)
    rob = rc.export('rescue_rope_body')
    rob.parent = rope_root


# ---- 3. Corridor Watchers (03-02 桥下北岸木廊内 2 名探身接应人物) --------------------------------
def build_corridor_watcher():
    root = group('corridor_watcher')
    c = Card()
    # Two figures leaning forward (+Z toward river) over the corridor railing
    add_figure(c, -0.22, 0.0, 0.0, yaw=0.12, coat=robe_cream, hat='bun', lean=0.48,
               arm_l='point_fwd', arm_r='lean_rail', scale=0.92)
    add_figure(c, 0.22, 0.0, 0.0, yaw=-0.15, coat=robe_ochre, hat='cap', lean=0.52,
               arm_l='lean_rail', arm_r='point_fwd', scale=0.92)
    ob = c.export('corridor_watcher_body')
    ob.parent = root


# ---- 4. Bridge Mat Stall (03-04 菱格编织竹席方棚摊位) -------------------------------------------
def build_bridge_mat_stall():
    """Compact square bamboo-mat awning stall (depth X=0.56, width Z=0.92, height Y=0.96).
    Open side faces -X (toward bridge center when placed on east side; rotate pi for west side).
    """
    root = group('bridge_mat_stall')
    c = Card()

    dx, dz = 0.26, 0.44
    h_back, h_front = 0.78, 0.96
    # 4 bamboo corner posts
    for sx, h in ((-dx, h_front), (dx, h_back)):
        for sz in (-dz, dz):
            add_rod(c, (sx, 0.0, sz), (sx, h, sz), 0.018, bamboo_dark, wood_dark)
    # Cross braces
    add_rod(c, (-dx, h_front - 0.03, -dz), (-dx, h_front - 0.03, dz), 0.015, wood)
    add_rod(c, (dx, h_back - 0.03, -dz), (dx, h_back - 0.03, dz), 0.015, wood)
    for sz in (-dz, dz):
        add_rod(c, (-dx, h_front - 0.03, sz), (dx, h_back - 0.03, sz), 0.015, wood)

    # Sloping diamond-lattice woven bamboo mat canopy (菱格编织竹席棚顶)
    x_f, x_b = -dx - 0.12, dx + 0.10
    z_n, z_p = -dz - 0.10, dz + 0.10
    y_f, y_b = h_front + 0.04, h_back - 0.04
    c.panel([(x_f, y_f, z_n), (x_b, y_b, z_n), (x_b, y_b, z_p), (x_f, y_f, z_p)], mat_light)
    # Border bamboo edging
    add_rod(c, (x_f, y_f + 0.008, z_n), (x_f, y_f + 0.008, z_p), 0.014, wood)
    add_rod(c, (x_b, y_b + 0.008, z_n), (x_b, y_b + 0.008, z_p), 0.014, wood)
    add_rod(c, (x_f, y_f + 0.008, z_n), (x_b, y_b + 0.008, z_n), 0.014, wood)
    add_rod(c, (x_f, y_f + 0.008, z_p), (x_b, y_b + 0.008, z_p), 0.014, wood)
    # Crisp raised diamond-lattice weave strips on top of mat roof
    def roof_pt(u, v):
        # u in [0,1] from front to back, v in [0,1] from z_n to z_p
        return (x_f + (x_b - x_f) * u, y_f + (y_b - y_f) * u + 0.012, z_n + (z_p - z_n) * v)

    for k in range(-4, 6):
        # Diagonal family A: u - v = k * 0.25
        c_val = k * 0.25
        u0 = max(0.0, c_val)
        u1 = min(1.0, 1.0 + c_val)
        if u1 > u0 + 0.02:
            add_rod(c, roof_pt(u0, u0 - c_val), roof_pt(u1, u1 - c_val), 0.007, mat_line)
        # Diagonal family B: u + v = 0.25 * (k + 4)
        s_val = 0.25 * (k + 4)
        u0 = max(0.0, s_val - 1.0)
        u1 = min(1.0, s_val)
        if u1 > u0 + 0.02:
            add_rod(c, roof_pt(u0, s_val - u0), roof_pt(u1, s_val - u1), 0.007, mat_line)

    # Counter table & displayed shallow round trays/goods (长案与圆形浅盘、货筐)
    add_box(c, -0.22, 0.30, -0.36, 0.06, 0.34, 0.36, timber_light, wood)
    for lx in (-0.19, 0.03):
        for lz in (-0.33, 0.33):
            add_rod(c, (lx, 0.0, lz), (lx, 0.30, lz), 0.014, wood_dark)
    # 3 shallow round wares trays on counter
    for tz, col in ((-0.22, cream), (0.0, robe_ochre), (0.22, mat_mid)):
        add_box(c, -0.17, 0.34, tz - 0.08, 0.01, 0.38, tz + 0.08, col, wood_dark)
    # Wicker basket & rope bundle beside table
    add_box(c, -0.18, 0.0, -0.26, 0.02, 0.19, -0.08, canopy_dark, wood_dark, canopy)
    add_box(c, -0.16, 0.0, 0.12, 0.04, 0.16, 0.30, rope_col, rope_dark)

    # Vendor standing behind counter facing bridge center (-X => yaw = -pi/2)
    add_figure(c, 0.14, 0.0, 0.02, yaw=-pi / 2, coat=robe_brown, hat='cap', lean=0.15,
               arm_l='pole_low', arm_r='point_fwd', scale=0.90)

    ob = c.export('bridge_mat_stall_body')
    ob.parent = root


# ---- 5. Bridge Umbrella Stall (03-04 竹骨大圆伞摊位) --------------------------------------------
def build_bridge_umbrella_stall():
    """Large 12-rib bamboo oiled-paper umbrella stall with low goods table & vendor."""
    root = group('bridge_umbrella_stall')
    c = Card()

    # Central pole & heavy timber base block
    add_box(c, -0.07, 0.0, -0.07, 0.07, 0.08, 0.07, wood_dark, wood)
    add_rod(c, (0.0, 0.0, 0.0), (0.0, 1.04, 0.0), 0.020, bamboo_dark, wood)

    # 12-panel radial umbrella canopy (radius 0.48, rim y = 0.80, crown y = 1.05)
    segs = 12
    r_umb = 0.48
    y_top, y_rim = 1.05, 0.80
    for i in range(segs):
        a0 = i * 2 * pi / segs
        a1 = (i + 1) * 2 * pi / segs
        p0 = (r_umb * cos(a0), y_rim, r_umb * sin(a0))
        p1 = (r_umb * cos(a1), y_rim, r_umb * sin(a1))
        c.panel([(0.0, y_top, 0.0), p0, p1], umb_light if i % 2 == 0 else umb_dark)
        # Raised bamboo rib
        add_rod(c, (0.0, y_top + 0.012, 0.0), (p0[0] * 1.02, y_rim + 0.008, p0[2] * 1.02), 0.007, wood_dark)
    # Finial cap
    add_box(c, -0.03, y_top, -0.03, 0.03, y_top + 0.05, 0.03, wood_dark)

    # Small display stand & wares under umbrella
    add_box(c, -0.22, 0.26, -0.22, -0.02, 0.30, 0.22, timber_light, wood)
    for lx in (-0.20, -0.04):
        for lz in (-0.19, 0.19):
            add_rod(c, (lx, 0.0, lz), (lx, 0.26, lz), 0.012, wood_dark)
    add_box(c, -0.19, 0.30, -0.15, -0.05, 0.36, -0.02, cream, mat_line)
    add_box(c, -0.19, 0.30, 0.04, -0.05, 0.37, 0.17, robe_rust, wood_dark)

    # Vendor standing beside pole
    add_figure(c, 0.14, 0.0, -0.04, yaw=-pi / 2, coat=robe_sage, hat='bun', lean=0.14,
               arm_l='down', arm_r='point_fwd', scale=0.90)

    ob = c.export('bridge_umbrella_stall_body')
    ob.parent = root


# ---- 6. Bridge Cross Pole (03-04 东桥栏南段外侧十字交叉横木高望杆/路灯杆) -----------------------
def build_bridge_cross_pole():
    """Tall slender Song bridgehead watch/lantern pole with signature upper X/cross bars."""
    root = group('bridge_cross_pole')
    c = Card()
    # Base plinth + tall tapered pole (height 2.58)
    add_box(c, -0.07, 0.0, -0.07, 0.07, 0.18, 0.07, wood_dark, ink)
    add_rod(c, (0.0, 0.0, 0.0), (0.0, 2.58, 0.0), 0.028, wood, wood_dark)
    # Signature upper cross-bars (十字交叉横木) at y = 2.08..2.22 (faithful to 03-04 slice)
    add_rod(c, (-0.30, 2.18, 0.0), (0.30, 2.18, 0.0), 0.018, timber_light, wood_dark)
    add_rod(c, (0.0, 2.14, -0.30), (0.0, 2.14, 0.30), 0.018, timber_light, wood_dark)
    # Diagonal X-braces just beneath the cross-bars
    add_rod(c, (-0.22, 2.02, 0.0), (0.22, 2.30, 0.0), 0.014, wood, wood_dark)
    add_rod(c, (0.22, 2.02, 0.0), (-0.22, 2.30, 0.0), 0.014, wood, wood_dark)
    # Collar & top finial
    add_box(c, -0.045, 2.10, -0.045, 0.045, 2.24, 0.045, wood_dark)
    add_box(c, -0.032, 2.56, -0.032, 0.032, 2.66, 0.032, timber_light, wood_dark)
    ob = c.export('bridge_cross_pole_body')
    ob.parent = root


# ---- 7. Bridge Foot Skiff (03-04 南桥脚东侧无篷尖头小船) ----------------------------------------
def build_bridge_foot_skiff():
    """Slender pointed open wooden skiff (length 1.56, width 0.38)."""
    root = group('bridge_foot_skiff')
    c = Card()
    pts = [(-0.78, 0.16, 0.02), (-0.52, 0.03, 0.16), (0.0, 0.02, 0.19),
           (0.52, 0.03, 0.16), (0.78, 0.16, 0.02)]
    tops = [(-0.80, 0.22, 0.02), (-0.52, 0.17, 0.18), (0.0, 0.16, 0.20),
            (0.52, 0.17, 0.18), (0.80, 0.22, 0.02)]
    # Watertight raked bottom floor following the upturned bow & stern
    for i in range(len(pts) - 1):
        x0, by0, w0 = pts[i]
        x1, by1, w1 = pts[i + 1]
        c.panel([(x0, by0 + 0.015, -w0), (x1, by1 + 0.015, -w1),
                 (x1, by1 + 0.015, w1), (x0, by0 + 0.015, w0)], hull_dark)
    # Closed bow & stern end transoms so no water ever leaks through the tips
    for idx in (0, -1):
        bx, by, bw = pts[idx]
        tx, ty, tw = tops[idx]
        c.panel([(bx, by, -bw), (bx, by, bw), (tx, ty, tw), (tx, ty, -tw)], hull_mid)
    # Sides
    for s in (-1, 1):
        for i in range(len(pts) - 1):
            bx0, by0, bw0 = pts[i]
            bx1, by1, bw1 = pts[i + 1]
            tx0, ty0, tw0 = tops[i]
            tx1, ty1, tw1 = tops[i + 1]
            c.panel([(bx0, by0, s * bw0), (bx1, by1, s * bw1),
                     (tx1, ty1, s * tw1), (tx0, ty0, s * tw0)], hull_light if i % 2 == 0 else hull_mid)
    # 3 wooden thwarts + resting paddle
    for tx in (-0.30, 0.0, 0.30):
        add_box(c, tx - 0.04, 0.13, -0.17, tx + 0.04, 0.15, 0.17, timber_light, wood)
    add_rod(c, (-0.42, 0.17, -0.05), (0.44, 0.18, 0.08), 0.010, bamboo, wood_dark)
    ob = c.export('bridge_foot_skiff_body')
    ob.parent = root


# ---- 8. Bridge Sedan (03-04 黑顶垂帘竹木轿 + 严格前后共 2 名轿夫 + 2 名举手喝道随从) --------------
def build_bridge_sedan():
    """Tall narrow Song black-topped curtained bamboo sedan moving uphill along -Z (-U).
    Strictly 2 shoulder-pole bearers (1 front at z=-0.56, 1 rear at z=+0.56) per 1:1 scroll slice!
    Plus 2 gesturing retainers flanking the front/side.
    """
    root = group('bridge_sedan')
    c = Card()

    # Sedan cabin body (tall & narrow: X in [-0.19, +0.19], Z in [-0.24, +0.24], Y in [0.24, 0.96])
    cx, cz = 0.19, 0.24
    y_bot, y_top = 0.24, 0.94
    # Base floor & interior dark core
    add_box(c, -cx, y_bot, -cz, cx, y_bot + 0.05, cz, sedan_frame, wood_dark)
    add_box(c, -cx + 0.03, y_bot + 0.05, -cz + 0.03, cx - 0.03, y_top - 0.02, cz - 0.03, curtain_col, curtain_dark)

    # 4 corner timber stiles & vertical bamboo-slat curtain strips on all 4 sides
    for sx in (-cx, cx):
        for sz in (-cz, cz):
            add_rod(c, (sx, y_bot, sz), (sx, y_top, sz), 0.016, sedan_frame, ink)
    for sx in (-1, 1):
        for kz in (-0.14, 0.0, 0.14):
            add_rod(c, (sx * (cx + 0.005), y_bot + 0.05, kz), (sx * (cx + 0.005), y_top - 0.02, kz), 0.007, sedan_frame)
        add_rod(c, (sx * (cx + 0.006), 0.56, -cz), (sx * (cx + 0.006), 0.56, cz), 0.011, sedan_frame)
    for sz in (-1, 1):
        for kx in (-0.09, 0.0, 0.09):
            add_rod(c, (kx, y_bot + 0.05, sz * (cz + 0.005)), (kx, y_top - 0.02, sz * (cz + 0.005)), 0.007, sedan_frame)
        add_rod(c, (-cx, 0.56, sz * (cz + 0.006)), (cx, 0.56, sz * (cz + 0.006)), 0.011, sedan_frame)

    # Arched tortoise-shell black canopy roof (圆拱黑顶)
    arch_roof = [(-cx - 0.04, y_top - 0.01), (-cx * 0.72, y_top + 0.10), (0.0, y_top + 0.15),
                 (cx * 0.72, y_top + 0.10), (cx + 0.04, y_top - 0.01)]
    for i in range(len(arch_roof) - 1):
        x0, y0 = arch_roof[i]
        x1, y1 = arch_roof[i + 1]
        c.panel([(x0, y0, -cz - 0.04), (x1, y1, -cz - 0.04),
                 (x1, y1, cz + 0.04), (x0, y0, cz + 0.04)], sedan_black)
    # Front & rear black gable panels under arch
    for sz in (-cz - 0.04, cz + 0.04):
        c.panel([(-cx - 0.03, y_top - 0.01, sz), (cx + 0.03, y_top - 0.01, sz),
                 (cx * 0.72, y_top + 0.10, sz), (0.0, y_top + 0.15, sz),
                 (-cx * 0.72, y_top + 0.10, sz)], sedan_black)

    # Twin long carrying poles running through sedan sides (Z from -0.78 to +0.78) at shoulder height y = 0.46
    for sx in (-0.16, 0.16):
        add_rod(c, (sx, 0.46, -0.78), (sx, 0.46, 0.78), 0.016, bamboo, wood_dark)
    # Cross-yoke straps at front & rear bearer shoulders
    add_rod(c, (-0.16, 0.46, -0.56), (0.16, 0.46, -0.56), 0.012, rope_dark)
    add_rod(c, (-0.16, 0.46, 0.56), (0.16, 0.46, 0.56), 0.012, rope_dark)

    # EXACTLY 2 Sedan Bearers (1 front at z=-0.56, 1 rear at z=+0.56), facing -Z (yaw = pi)
    add_figure(c, 0.0, 0.0, -0.56, yaw=pi, coat=robe_cream, hat='bun', lean=0.22,
               arm_l='carry_shoulder', arm_r='carry_shoulder', scale=0.94, sash=wood_dark)
    add_figure(c, 0.0, 0.0, 0.56, yaw=pi, coat=robe_ochre, hat='bun', lean=0.30,
               arm_l='carry_shoulder', arm_r='carry_shoulder', scale=0.94, sash=wood_dark)

    # 2 Gesturing Retainers shouting & pointing ahead (-Z) at the oncoming official
    add_figure(c, 0.30, 0.0, -0.44, yaw=pi - 0.18, coat=robe_indigo, hat='cap', lean=0.24,
               arm_l='point_up', arm_r='point_fwd', scale=0.92, sash=cream)
    add_figure(c, -0.28, 0.0, -0.32, yaw=pi + 0.20, coat=robe_rust, hat='cap', lean=0.18,
               arm_l='point_fwd', arm_r='point_up', scale=0.92, sash=wood_dark)

    ob = c.export('bridge_sedan_body')
    ob.parent = root


# ---- 9. Bridge Official Rider (03-04 戴高冠幞头骑马官宦 + 马前 1 名仆役) -------------------------
def build_bridge_official_rider():
    """Tall-hatted Song official riding a folded-paper horse facing +Z (+U, downhill),
    with 1 gesturing footman ahead pointing at the oncoming sedan."""
    root = group('bridge_official_rider')
    c = Card()

    # Folded-paper Song horse (centered at x=0, z=-0.05, facing +Z)
    # 4 legs planted cleanly on y = 0
    for sx in (-0.085, 0.085):
        for sz in (-0.24, 0.24):
            add_rod(c, (sx, 0.0, sz), (sx, 0.38, sz), 0.026, horse_coat, horse_shade)
            add_box(c, sx - 0.028, 0.0, sz - 0.032, sx + 0.028, 0.042, sz + 0.032, ink)
    # Horse barrel torso
    add_box(c, -0.115, 0.36, -0.30, 0.115, 0.58, 0.30, horse_coat, horse_shade)
    # Crimson saddle cloth & saddle
    add_box(c, -0.128, 0.42, -0.14, 0.128, 0.60, 0.14, saddle_red, wood_dark)
    add_box(c, -0.095, 0.59, -0.10, 0.095, 0.64, 0.10, wood_dark, ink)
    # Neck & head facing +Z
    add_rod(c, (0.0, 0.52, 0.24), (0.0, 0.78, 0.39), 0.068, horse_coat, horse_shade)
    add_rod(c, (0.0, 0.54, 0.20), (0.0, 0.80, 0.35), 0.022, horse_mane)  # Mane
    add_rod(c, (0.0, 0.78, 0.39), (0.0, 0.70, 0.56), 0.052, horse_coat, horse_shade)  # Muzzle
    # Ears
    for sx in (-0.036, 0.036):
        add_rod(c, (sx, 0.82, 0.38), (sx, 0.90, 0.40), 0.012, horse_shade)
    # Tail
    add_rod(c, (0.0, 0.54, -0.30), (0.0, 0.24, -0.42), 0.022, horse_mane)

    # Ordinary Song merchant/traveler rider seated cleanly astride saddle (plain round cap, not court official!)
    add_figure(c, 0.0, 0.54, -0.02, yaw=0.0, coat=robe_ochre, trouser=trouser_dark,
               hat='cap', lean=0.10, arm_l='reins', arm_r='reins', scale=0.95,
               half_body=True, sash=wood_dark)
    # Stirrup legs along saddle flanks
    for sx in (-0.135, 0.135):
        add_rod(c, (sx, 0.54, -0.02), (sx, 0.30, 0.04), 0.024, trouser_dark, ink)
        add_box(c, sx - 0.024, 0.27, 0.01, sx + 0.024, 0.31, 0.09, ink)
    # Reins from hands to horse bit
    for sx in (-0.05, 0.05):
        add_rod(c, (sx, 0.78, 0.14), (sx * 0.9, 0.70, 0.52), 0.006, rope_dark)

    # Horse groom leading the front horse by the bridle (+Z = 0.74)
    add_figure(c, -0.16, 0.0, 0.74, yaw=0.30, coat=robe_slate, hat='bun', lean=0.14,
               arm_l='reins', arm_r='down', scale=0.92, sash=cream)
    add_rod(c, (-0.10, 0.42, 0.68), (0.0, 0.68, 0.52), 0.007, rope_dark)

    # Second mounted traveler/farmer right behind in the dense bridge crowd (z = -0.82)
    for sx in (-0.078, 0.078):
        for sz in (-1.04, -0.60):
            add_rod(c, (sx + 0.12, 0.0, sz), (sx + 0.12, 0.35, sz), 0.024, hull_mid, wood_dark)
    add_box(c, 0.02, 0.34, -1.08, 0.22, 0.54, -0.56, hull_mid, wood_dark)
    add_rod(c, (0.12, 0.50, -0.60), (0.12, 0.72, -0.46), 0.060, hull_mid, wood_dark)
    add_rod(c, (0.12, 0.72, -0.46), (0.12, 0.65, -0.32), 0.045, hull_mid, wood_dark)
    add_figure(c, 0.12, 0.50, -0.84, yaw=-0.10, coat=robe_sage, trouser=trouser_dark,
               hat='straw', lean=0.12, arm_l='reins', arm_r='down', scale=0.92, half_body=True)

    ob = c.export('bridge_official_rider_body')
    ob.parent = root


# ---- 10. Cargo-Laden Donkeys & South-Slope Porters/Rider (北边下桥驮货驴队 + 南边挑担与骑驴) ----
def build_bridge_extra_traffic():
    """Authentic extra Song bridge traffic observed in the user's magnified original slice:
    - bridge_cargo_donkeys: 2 pack donkeys carrying loaded baskets + driver walking downhill
    - bridge_south_porters: 2 shoulder-pole porters carrying twin baskets + south-slope donkey rider & groom
    """
    # 1. Cargo-laden pack donkeys + driver
    d_root = group('bridge_cargo_donkeys')
    dc = Card()
    for ox, oz, yaw, dcol in ((0.0, -0.36, 0.08, horse_shade), (0.12, 0.38, -0.06, hull_mid)):
        cy, sy = cos(yaw), sin(yaw)
        def dpt(lx, ly, lz):
            return (lx * cy + lz * sy + ox, ly, -lx * sy + lz * cy + oz)
        for sx in (-0.065, 0.065):
            for sz in (-0.18, 0.18):
                add_rod(dc, dpt(sx, 0.0, sz), dpt(sx, 0.30, sz), 0.020, dcol, wood_dark)
        add_box(dc, ox - 0.09, 0.28, oz - 0.22, ox + 0.09, 0.46, oz + 0.22, dcol, wood_dark)
        # Loaded pannier cargo packs on both sides of donkey
        for side in (-1, 1):
            add_box(dc, ox + side * 0.10 - 0.06, 0.26, oz - 0.13,
                    ox + side * 0.10 + 0.06, 0.48, oz + 0.13, bamboo, canopy_dark)
        # Donkey neck, head & long ears
        add_rod(dc, dpt(0.0, 0.42, 0.18), dpt(0.0, 0.60, 0.30), 0.048, dcol, wood_dark)
        add_rod(dc, dpt(0.0, 0.60, 0.30), dpt(0.0, 0.54, 0.44), 0.036, dcol, wood_dark)
        for ex in (-0.03, 0.03):
            add_rod(dc, dpt(ex, 0.63, 0.28), dpt(ex, 0.74, 0.29), 0.011, wood_dark)
    # Donkey handler walking right ahead of the lead donkey, clearly holding a lead rope to its halter!
    add_figure(dc, -0.06, 0.0, 0.96, yaw=0.22, coat=robe_cream, hat='bun', lean=0.14,
               arm_l='reins', arm_r='down', scale=0.92, sash=wood_dark)
    add_rod(dc, (-0.02, 0.42, 0.88), (0.12, 0.54, 0.82), 0.008, rope_dark)
    # Second rope linking rear donkey to front donkey's pack
    add_rod(dc, (0.0, 0.54, 0.08), (0.12, 0.42, 0.22), 0.007, rope_dark)
    dob = dc.export('bridge_cargo_donkeys_body')
    dob.parent = d_root

    # 2. South-slope shoulder-pole porters (挑担子的) + uphill rider & groom
    p_root = group('bridge_south_porters')
    pc = Card()
    for px, pz, coat, hat in ((-0.12, -0.26, robe_ochre, 'straw'), (0.14, 0.30, robe_cream, 'bun')):
        add_figure(pc, px, 0.0, pz, yaw=pi - 0.12, coat=coat, hat=hat, lean=0.16,
                   arm_l='carry_shoulder', arm_r='carry_shoulder', scale=0.92, sash=wood_dark)
        # Bamboo shoulder pole + twin hanging baskets
        add_rod(pc, (px + 0.04, 0.45, pz - 0.42), (px + 0.04, 0.45, pz + 0.42), 0.012, bamboo, wood_dark)
        for bz in (pz - 0.36, pz + 0.36):
            add_rod(pc, (px + 0.04, 0.45, bz), (px + 0.04, 0.22, bz), 0.006, rope_dark)
            add_box(pc, px - 0.05, 0.10, bz - 0.08, px + 0.13, 0.23, bz + 0.08, bamboo, canopy_dark)
    pob = pc.export('bridge_south_porters_body')
    pob.parent = p_root


# ---- Cycles CPU Closeup Renderer for Self-Inspection -------------------------------------------
def render_closeups(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Wire vertex color attribute 'ink' into the paper material so Cycles renders true colors
    mat = bpy.data.materials.get('paper')
    if mat:
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_node = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.inputs['Roughness'].default_value = 0.85
        attr = nt.nodes.new('ShaderNodeAttribute')
        attr.attribute_name = 'ink'
        nt.links.new(attr.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(bsdf.outputs['BSDF'], out_node.inputs['Surface'])

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.render.image_settings.file_format = 'PNG'

    # Warm Song paper studio world background
    world = bpy.data.worlds.new('Studio')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.76, 0.69, 0.55, 1.0)
        bg.inputs['Strength'].default_value = 0.85

    # Soft directional sun light
    sun_data = bpy.data.lights.new('Sun', type='SUN')
    sun_data.energy = 2.6
    sun_obj = bpy.data.objects.new('Sun', sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (0.78, 0.22, -0.65)

    cam_data = bpy.data.cameras.new('Cam')
    cam_data.lens = 45
    cam_obj = bpy.data.objects.new('Cam', cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    from mathutils import Vector

    def aim_camera(pos, target):
        cam_obj.location = Vector(pos)
        direction = Vector(target) - Vector(pos)
        cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    # Note: In Blender coordinates before glTF export, (x_three, y_up, z_three) -> (x_three, -z_three, y_up).
    targets = [
        ('crisis_barge', (2.6, -4.6, 2.3), (0.0, 0.0, 0.72)),
        ('bridge_sedan', (1.8, -1.9, 1.05), (0.0, 0.0, 0.50)),
        ('bridge_official_rider', (1.9, -1.8, 1.05), (0.0, -0.15, 0.52)),
        ('bridge_mat_stall', (-1.7, -1.6, 1.65), (0.0, 0.0, 0.50)),
    ]

    all_roots = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']
    for name, cam_pos, tgt in targets:
        for r in all_roots:
            hide = (r.name != name)
            r.hide_render = hide
            for ch in r.children_recursive:
                ch.hide_render = hide
        aim_camera(cam_pos, tgt)
        scene.render.filepath = str(out_dir / f'{name}.png')
        bpy.ops.render.render(write_still=True)
        print(f'Rendered closeup: {scene.render.filepath}')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_crisis_barge()
    build_onlookers_and_rope()
    build_corridor_watcher()
    build_bridge_mat_stall()
    build_bridge_umbrella_stall()
    build_bridge_cross_pole()
    build_bridge_foot_skiff()
    build_bridge_sedan()
    build_bridge_official_rider()
    build_bridge_extra_traffic()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    export_glb(OUT)

    if '--render' in sys.argv:
        idx = sys.argv.index('--render')
        render_dir = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else '/tmp/drama_renders'
        render_closeups(render_dir)

    if '--check' in sys.argv:
        verify_glb(OUT, [
            'crisis_barge',
            'bridge_onlooker_group',
            'bridge_onlooker_pair',
            'bridge_onlooker_single',
            'rescue_rope',
            'corridor_watcher',
            'bridge_mat_stall',
            'bridge_umbrella_stall',
            'bridge_cross_pole',
            'bridge_foot_skiff',
            'bridge_sedan',
            'bridge_official_rider',
            'bridge_crowd_west',
            'bridge_crowd_west_b',
            'bridge_cargo_donkeys',
            'bridge_south_porters',
        ])


if __name__ == '__main__':
    main()
