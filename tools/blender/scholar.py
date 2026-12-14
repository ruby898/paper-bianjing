"""Folded paper scholar for the walking rig. Build with Blender in background mode."""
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

# Hand-cut pattern coordinates (right, up, forward). 600 units = the existing 0.6 hero.
def xyz(p):
    x, y, z = p
    return Vector((x, -z, y)) * .001


def linear(h):
    def channel(v):
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055)**2.4
    return tuple(channel(v/255) for v in bytes.fromhex(h)) + (1,)


# The broad panels are for printed details. Narrow side folds turn the corner.
folds = [(-.60,1),(.60,1),(.91,.69),(1,.29),(1,-.38),(.78,-.83),
         (.43,-1),(-.43,-1),(-.78,-.83),(-1,-.38),(-1,.29),(-.91,.69)]
box = [(-1,1),(1,1),(1,-1),(-1,-1)]
ink, hair, shine = '272232', '302b32', '50434a'
cream, edge, gold = 'fff1cd', 'd3a675', 'e7b462'
skin, blush = 'f5c08c', 'd87858'
blue, shade, trim, light = '518e8c', '346a70', '234557', '9bc4ad'
red, darkred = 'b54730', '7b3527'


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

    def face(self, pts, color):
        n = len(self.vertices)
        self.vertices.extend(xyz(p)-self.origin for p in pts)
        self.faces.append(tuple(range(n, n+len(pts))))
        self.colors.append(linear(color))

    def fold(self, rows, color, shape=folds):
        # Each row gives height, half width, half depth, and centre x,z.
        rings = [[(x+w*u, y, z+d*v) for u,v in shape] for y,w,d,x,z in rows]
        self.face(rings[0][::-1], color if isinstance(color,str) else color[0])
        for i,(low,high) in enumerate(zip(rings,rings[1:])):
            for j in range(len(shape)):
                k = (j+1)%len(shape)
                self.face([low[j],low[k],high[k],high[j]],color if isinstance(color,str) else color[i])
        self.face(rings[-1], color if isinstance(color,str) else color[-1])

    def block(self,x,y,z,w,h,d,color):
        self.fold([(y-h/2,w/2,d/2,x,z),(y+h/2,w/2,d/2,x,z)],color,box)

    def cut(self, pts, depth, color, thick=0, rim=edge):
        # Decorative cut-outs sit on the card. A negative thickness faces the back.
        front = [(x,y,depth(x,y) if callable(depth) else depth) for x,y in pts]
        if (sum(a*v-b*u for (a,b),(u,v) in zip(pts,pts[1:]+pts[:1])) < 0) != (thick<0):
            front.reverse()
        self.face(front,color)
        if thick:
            back = [(x,y,z-thick) for x,y,z in front]
            self.face(back[::-1],color)
            for j in range(len(pts)):
                self.face([front[j-1],back[j-1],back[j],front[j]],rim)

    def spot(self,x,y,w,h,z,color,n=10):
        self.cut([(x+w*math.cos(i*math.tau/n),y+h*math.sin(i*math.tau/n)) for i in range(n)],z,color)

    def finish(self):
        mesh = self.obj.data
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        mesh.materials.append(paper)
        col = mesh.color_attributes.new(name='ink',type='FLOAT_COLOR',domain='CORNER')
        for face,color in zip(mesh.polygons,self.colors):
            for i in face.loop_indices:
                col.data[i].color = color
        for name in ['paper','art']:
            layer = mesh.uv_layers.new(name=name)
            for i,loop in enumerate(mesh.loops):
                x,_,z = self.vertices[loop.vertex_index]
                layer.data[i].uv = (x*.5+.5,z*.5) if name=='paper' else (-1,-1)


root = bpy.data.objects.new('traveller',None)
bpy.context.collection.objects.link(root)
body = Piece('body',pivot=(0,196,0))
body.obj.parent = root
# A long flared coat, open below the knee for the two moving paper shoes.
body.fold([(136,78,73,0,0),(140,80,74,0,0),(149,79,72,0,0),(152,78,71,0,0),
           (258,55,42,0,0),(280,54,41,0,0),(348,68,48,0,0),
           (361,65,46,0,0),(377,31,30,0,0)],
          [ink,trim,light,blue,shade,blue,blue,light])
# Tucked skirt pleats and a narrow overlap below the sash.
def skirt(x,y):
    return 72-(y-152)*29/106
for sign in [-1,1]:
    body.cut([(sign*x,y) for x,y in [(25,253),(42,152),(26,152)]],skirt,shade)
    body.cut([(sign*x,y) for x,y in [(24,248),(25,153),(21,153)]],skirt,light)
body.cut([(-22,258),(-33,152),(-28,152),(-17,258)],skirt,trim)
body.fold([(358,24,23,0,1),(400,26,24,0,2)],skin)
# The lapel follows the creases at shoulder and chest. Each span is planar.
def lapel(rows):
    for (y0,x0,z0),(y1,x1,z1) in zip(rows,rows[1:]):
        for w,d,c in [(11,0,trim),(7,1.4,cream)]:
            body.cut([(x0-w,y0),(x0+w,y0),(x1+w,y1),(x1-w,y1)],
                     lambda x,y:z0+d+(y-y0)*(z1-z0)/(y1-y0), c,1.6,trim)

lapel([(374,-26,36),(361,-21,48),(348,-14,50),(321,4,48)])
lapel([(374,26,38),(361,21,51),(348,14,53),(321,-4,51),(282,-26,46)])
body.fold([(255,59,46,0,0),(260,60,47,0,0),(277,60,47,0,0),(281,58,46,0,0)],
          [darkred,red,gold])
body.cut([(-14,270),(-6,217),(5,205),(-2,267)],lambda x,y:50+(265-y)*.31,red,3,darkred)
body.cut([(-9,268),(6,235),(17,232),(0,270)],lambda x,y:51+(264-y)*.31,darkred,2)
body.spot(-7,268,11,11,53,gold,8)
body.spot(-7,268,6,6,54,'a2c7aa',8)
# Shoulder tapes run back to the book case.
for s in [-1,1]:
    body.cut([(s*x,y) for x,y in [(48,365),(57,361),(41,281),(32,281)]],
             lambda x,y:49-(y-339)*.04-max(0,y-350)*.6,'81513b',3)
    body.block(51*s,361,0,10,6,85,'996740')
body.finish()

head = Piece('head',body,(0,380,2))
# Softly faceted folded face. Keep the printed expression on the flat front.
head.fold([(380,28,35,0,18),(389,52,53,0,13),(407,72,66,0,6),
           (433,80,70,0,2),(481,80,70,0,2),(502,67,66,0,0)],skin)
for s in [-1,1]:
    head.fold([(408,7,7,77*s,0),(420,14,13,79*s,0),(439,12,11,79*s,0),
               (445,5,5,78*s,0)],skin)
    head.spot(84*s,427,4,8,14,blush)
    head.spot(26*s,437,6.7,10,73,'35262a')
    head.spot(26*s-1.6,441,2,2.5,74,cream)
    head.cut([(s*x,y) for x,y in [(15,455),(27,461),(36,460),(39,457),(28,457),(16,451)]],73,hair)
    head.spot(35*s,419,8,4,73,'e89671')
head.cut([(-10,412),(-2,409),(5,410),(10,414),(6,408),(0,406),(-7,408)],73,'98493a')
# Swept hair and cut side locks, a tied indigo band, two flyaway tails.
head.fold([(465,81,73,0,1),(485,86,76,0,0),(506,84,75,0,-1),
           (524,70,65,0,-4),(538,44,46,0,-7),(542,24,26,0,-8)],hair)
head.fold([(388,48,19,0,-39),(410,71,33,0,-43),(459,82,39,0,-39),
           (484,84,39,0,-38)],hair)
for s in [-1,1]:
    head.fold([(422,3,6,72*s,24),(455,12,30,71*s,21),(483,17,32,68*s,20)],hair)
    head.cut([(s*x,y) for x,y in [(67,484),(69,438),(55,460),(34,472),(4,480),(4,492)]],
             lambda x,y:78-max(abs(x)-46,0)*.98,hair,3,ink)
head.cut([(-43,486),(-38,459),(-11,471),(11,488),(25,488),(38,477),(28,495)],78,hair,2,ink)
head.cut([(-41,489),(-24,482),(-9,483),(7,492),(-22,488)],79,shine)
head.fold([(482,87,78,0,0),(485,88,79,0,0),(499,88,79,0,0),(502,86,78,0,0)],
          [ink,trim,'608b89'])
head.cut([(-10,492),(0,500),(10,492),(0,484)],80,gold,2)
head.spot(0,492,4,4,81,'aadde0',6)
head.fold([(532,29,27,0,-9),(541,32,30,0,-9),(547,37,33,0,-11),
           (561,43,39,0,-13),(581,39,35,0,-13),(594,25,23,0,-13),(598,12,13,0,-13)],
          [trim,red,hair,hair,hair,shine])
head.cut([(-16,554),(-9,580),(2,589),(-5,569),(-8,554)],lambda x,y:28-(y-554)*.4,shine)
head.cut([(-64,550),(57,543),(66,547),(60,553),(-62,555)],-6,gold,6,'905633')
head.spot(61,548,8,8,-4,'82b797',8)
for pts,z in [
    ([(-30,493),(-68,452),(-108,440),(-95,435),(-99,424),(-59,438),(-14,481)],-81),
    ([(-18,490),(-41,433),(-72,403),(-56,404),(-55,395),(-26,429),(-6,488)],-85)]:
    head.cut(pts,z,trim,-4,'628383')
head.block(-21,489,-81,26,21,14,shade)
head.finish()

# Fitted backpack with separate flap, stitched binding and a rolled text.
pack = Piece('book_case',body)
pack.block(0,316,-74,113,125,55,'8c4f2f')
pack.block(0,310,-103,102,98,4,'bc7841')
for s in [-1,1]:
    pack.block(50*s,316,-104,6,122,6,'613a2b')
    pack.block(32*s,322,-78,9,130,64,'66392c')
    pack.block(32*s,320,-111,5,121,3,'d69653')
pack.block(0,356,-107,118,46,9,'ca884b')
pack.block(0,337,-112,118,7,4,'683b2b')
pack.block(0,328,-113,18,34,5,darkred)
pack.block(0,324,-116,12,11,3,gold)
pack.block(0,256,-78,118,8,65,'603c32')
pack.block(0,381,-78,120,9,65,'653b2b')
pack.finish()
scroll = Piece('scroll',pack)
def tube(x,y,z,r,h,c):
    shape = [(math.cos(a*math.tau/10),-math.sin(a*math.tau/10)) for a in range(10)]
    scroll.fold([(y,r,r,x,z),(y+h,r,r,x,z)],c,shape)
tube(70,271,-95,19,166,cream)
tube(70,437,-95,15,1,'ba8048')
tube(70,438,-95,11,1,'ffe6a6')
tube(70,439,-95,6,9,'71412b')
for y in [290,355,413]:
    tube(70,y,-95,20,9,red if y==413 else '81482e')
    if y < 400:
        scroll.block(57,y+4.5,-95,19,9,40,'81482e')
scroll.finish()

for side,s in [('l',1),('r',-1)]:
    leg = Piece('leg_'+side,pivot=(s*33,196,0))
    leg.obj.parent = root
    leg.fold([(19,16,18,s*33,0),(66,20,22,s*33,0),(72,21,24,s*33,0),
              (85,25,25,s*33,0),(196,23,24,s*33,0)],[cream,edge,trim,shade])
    leg.fold([(0,24,45,s*33,15),(5,26,47,s*33,15),(11,26,47,s*33,15),
              (23,25,45,s*33,15),(32,22,32,s*33,4)],[ink,edge,hair,hair])
    leg.finish()
    arm = Piece('arm_'+side,body,(s*71,350,0))
    # Broad sleeve, white turned cuff, hand at the lifted front corner.
    arm.fold([(206,28,38,105*s,18),(212,30,42,104*s,18),
              (222,32,45,103*s,17),(227,32,45,103*s,16),
              (272,30,42,95*s,8),(332,28,36,80*s,1),
              (353,24,29,72*s,0),(362,14,18,67*s,0)],
             [ink,trim,light,blue,blue,blue,light])
    arm.fold([(198,20,23,105*s,28),(204,23,26,104*s,25),
              (222,18,25,103*s,22)],cream)
    arm.fold([(178,10,10,106*s,32),(187,16,17,106*s,32),
              (205,15,15,105*s,31)],skin)
    arm.finish()

# Save the editable hierarchy only on request. Never overwrite manual Blender edits on rebuild.
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
with TemporaryDirectory(dir=None if '--check' in args else OUT.parent) as folder:
    tmp = Path(folder) / OUT.name
    result = bpy.ops.export_scene.gltf(filepath=str(tmp),export_format='GLB',export_yup=True,
        export_extras=True,export_texcoords=True,export_vertex_color='ACTIVE')
    data = tmp.read_bytes()
    if 'FINISHED' not in result or struct.unpack('<4sII', data[:12]) != (b'glTF',2,len(data)):
        raise RuntimeError('Incomplete scholar export')
    if '--check' in args:
        if data != OUT.read_bytes():
            raise RuntimeError('Scholar differs from the runtime model')
        print('Verified scholar GLB',len(data))
    else:
        tmp.replace(OUT)
        if '--blend' in args:
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type == 'VIEW_3D':
                        view = area.spaces.active
                        view.region_3d.view_distance = 1.25
                        view.region_3d.view_location = (0,0,.30)
                        view.shading.color_type = 'VERTEX'
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_suffix('.blend')),compress=True)
