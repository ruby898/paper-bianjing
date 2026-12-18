"""Slotted card scholar for the walking rig. Build with Blender in background mode.

Follows the Papertrails traveller: every part is a flat card with a cream paper core on its cut
edges, and front cards cross side cards through the centre. No hat, staff or lantern.
"""
import math
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError('Build in a separate background Blender process')
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public/scholar.glb'
paper = bpy.data.materials.new('paper')
paper.use_nodes = True
nodes = paper.node_tree.nodes
pigment = nodes.new('ShaderNodeVertexColor')
pigment.layer_name = 'ink'
paper.node_tree.links.new(pigment.outputs['Color'], nodes.get('Principled BSDF').inputs['Base Color'])

# Pattern coordinates in millimetres: (x, up, forward). +x is the scholar's left. 600 = hero height.
def xyz(p):
    x, y, z = p
    return Vector((x, -z, y)) * .001


def linear(h):
    def channel(v):
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055)**2.4
    return tuple(channel(v/255) for v in bytes.fromhex(h)) + (1,)


def shade(h, k=.91):
    return bytes(round(v*k) for v in bytes.fromhex(h)).hex()


# Card colours. The cream core shows on every cut edge, as on the traveller.
core = 'fbf6ea'
robe, ink, skin, hair, hair_edge = '6f8f8a', '3a3230', 'e4c4ab', '3b302c', '5a4b44'
trousers, shoe = 'ebdcc0', '3e2c22'
bamboo, cane, lid, wood = 'c9a262', '7f5a31', '9c7440', '6b4329'
rust, pin, scroll_paper, label = 'bb6140', 'd9b26a', 'efe3c6', 'f4ead2'
AXIS = {'side': (1, 0, 0), 'front': (0, 0, 1), 'top': (0, 1, 0)}


def lift(plane, u, v, w):
    # side: (forward, up) at x=w. front: (x, up) at forward=w. top: (x, forward) at up=w.
    if plane == 'side':
        return (w, v, u)
    if plane == 'front':
        return (u, v, w)
    return (u, w, v)


def newell(pts):
    n = [0, 0, 0]
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:] + pts[:1]):
        n[0] += (y0-y1)*(z0+z1)
        n[1] += (z0-z1)*(x0+x1)
        n[2] += (x0-x1)*(y0+y1)
    return n


def octagon(cu, cv, r, n=8, turn=.5):
    return [(cu + r*math.cos((i+turn)*math.tau/n), cv + r*math.sin((i+turn)*math.tau/n)) for i in range(n)]


def band(line, w):
    # A strip of width w on the left of a polyline (2D, mitred joins).
    def left(a, b):
        dx, dy = b[0]-a[0], b[1]-a[1]
        l = math.hypot(dx, dy)
        return (-dy/l, dx/l)
    side = []
    for i, p in enumerate(line):
        ns = [left(line[j], line[j+1]) for j in (i-1, i) if 0 <= j < len(line)-1]
        nx, ny = sum(n[0] for n in ns), sum(n[1] for n in ns)
        l = math.hypot(nx, ny)
        nx, ny = nx/l, ny/l
        k = w / max(.3, nx*ns[0][0] + ny*ns[0][1])
        side.append((p[0]+nx*k, p[1]+ny*k))
    return list(line) + side[::-1]


class Piece:
    def __init__(self, name, parent=None, pivot=None):
        self.origin = xyz(pivot) if pivot else (parent.origin.copy() if parent else Vector())
        mesh = bpy.data.meshes.new(name)
        self.obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(self.obj)
        if parent:
            self.obj.parent = parent.obj
        self.obj.location = self.origin - (parent.origin if parent else Vector())
        self.vertices, self.faces, self.colors = [], [], []

    def face(self, pts, color, out):
        n = newell(pts)
        if sum(a*b for a, b in zip(n, out)) < 0:
            pts = pts[::-1]
        i = len(self.vertices)
        self.vertices.extend(xyz(p)-self.origin for p in pts)
        self.faces.append(tuple(range(i, i+len(pts))))
        self.colors.append(linear(color))

    def card(self, plane, pts, at, thick, color, back=None, edge=core):
        """Cut a card from a 2D outline and give it thickness. Faces point outward."""
        if back is None:
            back = shade(color) if plane == 'front' else color
        a = AXIS[plane]
        pos = [lift(plane, u, v, at+thick/2) for u, v in pts]
        neg = [lift(plane, u, v, at-thick/2) for u, v in pts]
        self.face(pos, color, a)
        self.face(neg, back, tuple(-c for c in a))
        area = sum(u0*v1-u1*v0 for (u0, v0), (u1, v1) in zip(pts, pts[1:]+pts[:1]))
        for j in range(len(pts)):
            k = (j+1) % len(pts)
            (u0, v0), (u1, v1) = pts[j], pts[k]
            nu, nv = (v1-v0, u0-u1) if area > 0 else (v0-v1, u1-u0)
            o = lift(plane, nu, nv, 0)
            self.face([pos[j], pos[k], neg[k], neg[j]], edge, o)

    def rect(self, plane, u0, u1, v0, v1, at, thick, color, **kw):
        self.card(plane, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], at, thick, color, **kw)

    def finish(self):
        mesh = self.obj.data
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        mesh.materials.append(paper)
        col = mesh.color_attributes.new(name='ink', type='FLOAT_COLOR', domain='CORNER')
        for face, color in zip(mesh.polygons, self.colors):
            for i in face.loop_indices:
                col.data[i].color = color
        for name in ['paper', 'art']:
            layer = mesh.uv_layers.new(name=name)
            for i, loop in enumerate(mesh.loops):
                x, _, z = self.vertices[loop.vertex_index]
                layer.data[i].uv = (x*.5+.5, z*.5) if name == 'paper' else (-1, -1)


root = bpy.data.objects.new('traveller', None)
bpy.context.collection.objects.link(root)

# ---- robe: a front panel and a back panel joined by the side profile card ------------------------
HEM = 82
body = Piece('body', pivot=(0, HEM, 0))
body.obj.parent = root
FRONT, BACK = 22, -40


def front_x(y, base=88):
    return base - (y-HEM)*26/168


body.card('front', [(-88, HEM), (88, HEM), (62, 250), (68, 330), (74, 360), (54, 374), (22, 382),
                    (-22, 382), (-54, 374), (-74, 360), (-68, 330), (-62, 250)], FRONT, 11, robe)
body.card('front', [(-86, HEM), (86, HEM), (60, 250), (66, 330), (70, 358), (44, 372),
                    (-44, 372), (-70, 358), (-66, 330), (-60, 250)], BACK, 11, shade(robe, .95))
body.card('side', [(42, HEM), (31, 190), (30, 256), (36, 322), (32, 360), (20, 380), (-12, 384),
                   (-34, 372), (-48, 340), (-50, 256), (-52, 190), (-60, HEM)], 0, 11, robe)
# Black edging at the hem and the knee seam (lan) that names the Song scholar's robe.
for y0, y1 in [(HEM, HEM+10), (126, 134)]:
    for at, base in [(FRONT, 88), (BACK, 86)]:
        body.card('front', [(-front_x(y0, base), y0), (front_x(y0, base), y0),
                            (front_x(y1, base), y1), (-front_x(y1, base), y1)], at, 15, ink)
    fwd = lambda y: 42 - (y-HEM)*11/108
    bwd = lambda y: -60 + (y-HEM)*8/108
    body.card('side', [(fwd(y0), y0), (bwd(y0), y0), (bwd(y1), y1), (fwd(y1), y1)], 0, 15, ink)
# Crossed collar, left over right, with the white inner collar showing at the neck.
body.card('front', [(-27, 382), (-13, 382), (4, 345), (-10, 345)], 28.5, 2, ink)
body.card('front', [(27, 382), (35, 382), (9.8, 350), (1.8, 350)], 28.5, 2, core)
body.card('front', [(12, 382), (27, 382), (-44, 292), (-58, 292)], 29.5, 3, ink)
# Sash with a knot and two hanging tails.
body.rect('front', -63, 63, 247, 262, FRONT, 17, ink)
body.rect('front', -61, 61, 247, 262, BACK, 17, ink)
body.rect('side', -53, 33, 247, 262, 0, 17, ink)
body.card('front', octagon(10, 254, 8, 4, 0), 32, 3, rust)
body.card('front', [(6, 249), (13, 249), (11, 184), (4, 187)], 31.5, 2, ink)
body.card('front', [(15, 249), (22, 249), (26, 190), (19, 188)], 31.5, 2, ink)
# Book case straps over the shoulders.
for s in [-1, 1]:
    body.card('side', band([(-52, 356), (-30, 378), (0, 384), (22, 378), (32, 356)], 8),
              44*s, 6, wood)
body.finish()

# ---- head: profile card, face card, hair shell and a top knot with one pin ------------------------
head = Piece('head', body, (0, 382, 0))
head.card('side', [(-16, 366), (16, 366), (18, 400), (-16, 400)], 0, 14, skin)
head.card('side', [(10, 392), (34, 395), (42, 408), (44, 428), (48, 440), (44, 446), (53, 455),
                   (46, 463), (42, 470), (44, 496), (30, 514), (-22, 514), (-26, 404), (-14, 394)], 0, 14, skin)
head.card('front', [(-40, 392), (40, 392), (58, 410), (62, 488), (48, 514), (-48, 514), (-62, 488),
                    (-58, 410)], 22, 8, skin, back=hair)
for s in [-1, 1]:
    head.rect('front', 17*s, 27*s, 451, 463, 26.6, 1.2, '2e2622')
    head.card('front', [(15*s, 474), (30*s, 475), (30*s, 479), (15*s, 478)], 26.6, 1.2, ink)
    head.rect('side', 34, 42, 451, 463, 7.6*s, 1.2, '2e2622')
# Black hair card is dyed through, so its cut edges stay dark instead of showing a cream core.
head.card('front', [(-46, 406), (46, 406), (62, 430), (66, 500), (50, 534), (18, 546), (-18, 546),
                    (-50, 534), (-66, 500), (-62, 430)], -20, 12, hair, back=hair, edge=hair_edge)
head.card('side', [(30, 514), (26, 532), (0, 548), (-38, 544), (-64, 520), (-74, 472), (-66, 422),
                   (-44, 402), (-14, 404), (-6, 434), (-6, 472), (6, 496), (20, 508)], 0, 24, hair,
          edge=hair_edge)
head.card('front', [(-62, 486), (-56, 514), (-34, 528), (0, 532), (34, 528), (56, 514), (62, 486),
                    (54, 488), (42, 504), (18, 509), (0, 510), (-18, 509), (-42, 504), (-54, 488)],
          27.5, 3, hair, back=hair, edge=hair_edge)
head.card('front', octagon(0, 571, 26), -6, 12, hair, back=hair, edge=hair_edge)
head.card('side', octagon(-6, 571, 26), 0, 12, hair, edge=hair_edge)
head.rect('front', -18, 18, 546, 554, -6, 16, rust)
head.rect('side', -24, 12, 546, 554, 0, 16, rust)
head.card('front', [(-52, 570), (-46, 567), (44, 567), (44, 565), (54, 565), (54, 575), (44, 575),
                    (44, 573), (-46, 573)], -6, 5, pin, back=pin)
head.finish()

# ---- bamboo book case with a rolled scroll on the lid ------------------------------------------
pack = Piece('book_case', body)
for s in [-1, 1]:
    pack.rect('side', -150, -50, 220, 366, 56*s, 10, bamboo)
    for f0, f1 in [(-150, -140), (-60, -50)]:
        pack.rect('side', f0, f1, 216, 372, 61.5*s, 3, cane)
    for y in [256, 296, 336]:
        pack.rect('side', -140, -60, y, y+7, 61.5*s, 3, cane)
    pack.rect('front', 50*s, 61*s, 216, 372, -153, 4, cane, back=cane)
pack.rect('front', -61, 61, 220, 366, -146, 10, bamboo, back=bamboo)
pack.rect('top', -61, 61, -150, -50, 224, 8, shade(bamboo, .8))
pack.rect('top', -66, 66, -155, -46, 369, 8, lid)
for y in [256, 296, 336]:
    pack.rect('front', -50, 50, y, y+7, -152.5, 3, cane, back=cane)
pack.rect('front', -14, 14, 288, 336, -155, 2, label, back=label)
pack.rect('front', -6, 6, 294, 306, -156.5, 1.5, rust, back=rust)
pack.finish()
scroll = Piece('scroll', pack)
scroll.card('side', octagon(-104, 394, 21), 0, 140, scroll_paper, edge=scroll_paper)
for s in [-1, 1]:
    scroll.card('side', octagon(-104, 394, 12), 76*s, 12, wood, edge=wood)
scroll.card('side', octagon(-104, 394, 22.5), 16, 7, rust, edge=rust)
scroll.finish()

# ---- limbs: profile cards on hinges ----------------------------------------------------------------
for side, s in [('l', 1), ('r', -1)]:
    leg = Piece('leg_'+side, pivot=(s*30, HEM+2, 0))
    leg.obj.parent = root
    leg.card('side', [(-20, 24), (20, 24), (14, HEM+8), (-18, HEM+8)], 30*s, 12, trousers)
    leg.card('side', [(-34, 0), (54, 0), (64, 10), (68, 30), (56, 26), (40, 30), (14, 36),
                      (-28, 34), (-36, 18)], 30*s, 15, shoe)
    leg.finish()
    arm = Piece('arm_'+side, body, (s*80, 366, 0))
    # Wide sleeve hanging from the shoulder, black-edged opening, the hand just showing in front.
    arm.card('side', [(-26, 376), (24, 376), (34, 330), (50, 264), (58, 238), (52, 214), (28, 203),
                      (-24, 205), (-44, 222), (-46, 264), (-36, 330)], 80*s, 12, robe)
    arm.card('side', band([(58, 238), (52, 214), (28, 203), (-24, 205), (-44, 222)], 10),
             80*s, 16, ink)
    arm.card('side', [(36, 214), (52, 212), (64, 200), (58, 190), (42, 192), (32, 202)], 80*s, 14, skin)
    arm.finish()

# Save the editable hierarchy only on request. Never overwrite manual Blender edits on rebuild.
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
with TemporaryDirectory(dir=None if '--check' in args else OUT.parent) as folder:
    tmp = Path(folder) / OUT.name
    result = bpy.ops.export_scene.gltf(filepath=str(tmp), export_format='GLB', export_yup=True,
        export_extras=True, export_texcoords=True, export_vertex_color='ACTIVE')
    data = tmp.read_bytes()
    if 'FINISHED' not in result or struct.unpack('<4sII', data[:12]) != (b'glTF', 2, len(data)):
        raise RuntimeError('Incomplete scholar export')
    if '--check' in args:
        if data != OUT.read_bytes():
            raise RuntimeError('Scholar differs from the runtime model')
        print('Verified scholar GLB', len(data))
    else:
        tmp.replace(OUT)
        if '--blend' in args:
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type == 'VIEW_3D':
                        view = area.spaces.active
                        view.region_3d.view_distance = 1.25
                        view.region_3d.view_location = (0, 0, .30)
                        view.shading.color_type = 'VERTEX'
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_suffix('.blend')), compress=True)
