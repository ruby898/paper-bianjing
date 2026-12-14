"""Build the cut-paper pieces from scratch with Blender 5.3 in background mode."""
from contextlib import contextmanager
from pathlib import Path
from math import pi, sin, cos, hypot
from random import Random
import bpy
import sys
import struct
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parent))
import actors
import inn
import yard
import west

OUT = Path(__file__).resolve().parents[2] / 'public/scenes/01-countryside/paper.glb'
if not bpy.app.background:
    raise RuntimeError('Run with --background in a separate Blender process')
bpy.ops.wm.read_factory_settings(use_empty=True)
paper = bpy.data.materials.new('paper')
rim, ink = 'efdbaf', '583929'


def linear(hex_color):
    def channel(c):
        v = int(c, 16) / 255
        return v/12.92 if v < .04045 else ((v+.055)/1.055)**2.4
    return (*[channel(hex_color[i:i+2]) for i in (0,2,4)], 1)


def oval(x, y, rx, ry, angle=0, steps=18):
    pts = []
    for i in range(steps):
        a = 2*pi*i/steps
        u, v = rx*cos(a), ry*sin(a)
        pts.append((x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle)))
    return pts


def stroke(points, width):
    # Strip following a drawn centreline.
    left, right = [], []
    for i, (x,y) in enumerate(points):
        a, b = points[max(0,i-1)], points[min(i+1,len(points)-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        w = width / max(.0001,hypot(dx,dy)) / 2
        left.append((x-w*dy,y+w*dx))
        right.append((x+w*dy,y-w*dx))
    return left + right[::-1]


class Card:
    """Draw in the vertical XZ plane. Thickness runs towards the viewer along -Y."""
    def __init__(self):
        self.vertices, self.faces, self.colors = [], [], []

    def face(self, indices, color):
        self.faces.append(indices)
        self.colors.append(linear(color))

    def add(self, pts, color, depth=0, thickness=0, edge_color=rim):
        n, start = len(pts), len(self.vertices)
        if sum(x*v-y*u for (x,y),(u,v) in zip(pts, pts[1:]+pts[:1])) < 0:
            pts = pts[::-1]
        self.vertices.extend((x,-depth,z) for x,z in pts)
        self.face(list(range(start,start+n)), color)
        if thickness:
            self.vertices.extend((x,thickness-depth,z) for x,z in pts)
            self.face(list(reversed(range(start+n,start+2*n))), color)
            for i in range(n):
                a,b = start+i, start+(i+1)%n
                self.face([a,a+n,b+n,b],edge_color)

    def outline(self, pts, color, depth, thickness=.012, edge=.008):
        self.add(pts,color,depth,thickness)
        self.trace(pts,depth,edge)

    def trace(self, pts, depth, edge=.008):
        for a,b in zip(pts,pts[1:]+pts[:1]):
            self.add(stroke([a,b],edge),ink,depth+.0006)

    @contextmanager
    def paired(self):
        """Mirror an outward-facing assembly across the profile before rig rotation."""
        start, face_start = len(self.vertices), len(self.faces)
        yield
        offset = len(self.vertices) - start
        self.vertices.extend((x,-y,z) for x,y,z in self.vertices[start:])
        # Reflection swaps winding. Give both printed faces outward normals.
        for i in range(face_start, len(self.faces)):
            self.faces.append([index+offset for index in reversed(self.faces[i])])
            self.colors.append(self.colors[i])

    def profile(self, pts, color, thickness, edge=.008, edge_color=rim):
        """One centered card, with a printed line on each face."""
        self.add(pts,color,thickness/2,thickness,edge_color)
        with self.paired():
            self.trace(pts,thickness/2,edge)

    def turn(self, first, angle, shift=0):
        # Rotate only the new cuts around the vertical axis, keeping print and edge together.
        for i in range(first,len(self.vertices)):
            x,y,z=self.vertices[i]
            self.vertices[i]=(x*cos(angle)-y*sin(angle)+shift,x*sin(angle)+y*cos(angle),z)

    def panel(self, points, color):
        start=len(self.vertices)
        self.vertices.extend((x,-d,y) for x,y,d in points)
        self.face(list(range(start,len(self.vertices))),color)

    def export(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(paper)
        col = mesh.color_attributes.new(name='ink',type='FLOAT_COLOR',domain='CORNER')
        for face, color in zip(mesh.polygons,self.colors):
            for i in face.loop_indices:
                col.data[i].color = color
        # The upstream shader samples its illustration atlas only for positive U on UV1.
        for uv_name in ('paper','art'):
            uv = mesh.uv_layers.new(name=uv_name)
            for i,loop in enumerate(mesh.loops):
                x,_,z = self.vertices[loop.vertex_index]
                uv.data[i].uv = (x*.5+.5,z*.5) if uv_name=='paper' else (-1,-1)
        return obj


def willow():
    c = Card()
    rng = Random(723)
    root = bpy.data.objects.new('willow', None)
    bpy.context.collection.objects.link(root)

    def slot(card, layer, angle):
        ob = card.export('willow_slot_%d' % layer)
        ob.parent = root
        ob.rotation_euler.z = angle
        ob["hinge"] = True
        ob["layer"] = layer
        ob["delay"] = layer * .13
        ob["foldAngle"] = -pi/2

    # Bending trunk with branch forks and ochre printed bark.
    stem = [(-.13,0),(-.095,.29),(-.16,.77),(-.13,.98),(-.36,1.37),
            (-.26,1.33),(-.055,1.11),(.025,1.6),(.07,1.57),(.04,1.03),
            (.41,1.37),(.36,1.24),(.016,.83),(.047,.49),(.038,.18),(.117,0)]
    c.outline(stem,'805136',.01,.036,.017)
    c.add([(-.082,.02),(-.057,.43),(-.115,.82),(-.087,.99),(-.04,.78),(-.02,.35)],'bd8553',.012)
    for i in range(7):
        x = rng.uniform(-.075,.025)
        y = rng.uniform(.02,.68)
        c.add(stroke([(x,y),(x-.024,y+.11),(x-.042,y+.21)],.009),ink,.013)
    # A second trunk slots into the first and carries the crosswise crown.
    panels = [c, Card(), Card(), Card()]
    for i,scale in enumerate([.72,.51,.46]):
        panels[i+1].outline([(x*scale,y*.97) for x,y in stem],'956440',.01,.022,.013)
    # Keep the cut outlines legible from above. Each set of leaves lies on a
    # separate upright plane with the grain running down the fold.
    sprays = [
        (-.46,1.6,.33,.98,-.28),(.36,1.64,.37,1.06,.36),
        (-.16,1.73,.39,.84,.02),(.04,1.8,.33,.88,.19),
        (-.48,1.48,.31,.96,-.12),(.46,1.48,.31,1.00,.13),
        (-.24,1.71,.30,1.04,-.12),(.195,1.73,.31,.93,.12),
        (-.03,1.83,.26,.76,.02)]
    greens = ['71905b','839b58','a4ad60','829d5c','99b56d','9fb367','8faa5e','96b76d','bacc84']
    for j,(x,y,w,h,slope) in enumerate(sprays):
        c = panels[[0,0,1,1,2,2,3,3,0][j]]
        d = .046 + (j%2)*.019 + (j==8)*.038
        def branch(u,t):
            return (x + w*u*(.74+.26*t)+slope*t*t+.024*sin(t*5+u*2),
                    y - h*t - .15*u*u*(1-t))
        pts = [branch(i/10,0) for i in range(-10,11)]
        for k in range(4):
            u = 1-.5*k
            end = .80+.39*rng.random()-.075*abs(u)
            pts.extend([branch(u,.3),branch(u-.025,.65),branch(u-.13,end-.115),
                        branch(u-.22,end),branch(u-.29,end-.12),
                        branch(u-.43,end-.14),branch(u-.5,.65)])
        pts += [branch(-1,.3)]
        c.outline(pts,greens[j],d,.014,.012)
        c.add(stroke([branch(i/10,.04) for i in range(-8,8)],.015),'e1dd8a',d+.001)
        for a in range(4):
            u = -.75+.5*a
            c.add(stroke([branch(u,t/20) for t in range(2,16)],.008),'63763d',d+.0015)
            for i in range(7):
                sign = 1 if i%2 else -1
                s = u+sign*.15
                t = .14+i*.076+rng.uniform(-.022,.022)
                leaf = [branch(u,t),branch(s,t+.03),branch(s+sign*.035,t+.115),branch(u+sign*.03,t+.068)]
                c.add(leaf,rng.choice(['668641','879e45','e2df95','557d43']),d+.002)
    for i,angle in enumerate([0,1.47,-.82,.70]):
        slot(panels[i],i,angle)


def flowers():
    c = Card()
    for i in range(7):
        u = (i-3)/3
        c.outline(oval(u*.35,.08,.09,.19-.05*abs(u),-u*.78),['7e974c','59784c','9ba85a'][i%3],.009*i,.008,.005)
    for i,(x,y) in enumerate([(-.27,.19),(-.06,.31),(.085,.16),(.235,.25),(-.155,.11)]):
        color = ['fff0cd','f59b79','fff5dc'][i%3]
        for k in range(5):
            t = k*pi*.4
            c.add(oval(x+.043*sin(t),y+.043*cos(t),.035,.038,-t,9),color,.085+i*.003)
        c.add(oval(x,y,.025,.025,0,9),'d6913f',.087+i*.003)
    c.export('flowers')


def reed():
    c=Card()
    for i in range(-4,5):
        x=i*.061
        y=.207+.15*cos(i*.86)**2
        c.outline([(x*.44,0),(x*.74-.033,y*.55),(x,y),(x*.69+.024,.18),(x*.39+.045,0)],
                  ['8c9c4e','597b49','b1aa4d'][i%3],i*.008,.005,.003)
    for i in [-1,1]:
        c.add(stroke([(0,0),(i*.085,.38)],.013),'707440',.046)
        c.outline(oval(i*.087,.38,.022,.081,-i*.22),'b26535',.05,.004,.004)
    c.export('reed')


def copse():
    # A paired cut with angular branches and small clusters of early leaves.
    root=bpy.data.objects.new('copse', None)
    bpy.context.collection.objects.link(root)
    for i in range(2):
        c=Card()
        c.outline([(-.112,0),(-.038,.34),(-.071,.74),(.012,1.29),(.056,1.17),
                   (.005,.71),(.066,.32),(.118,0)],'74513e',.012,.023,.01)
        c.add(stroke([(-.034,.03),(.008,.32),(-.031,.68)],.016),'c79965',.014)
        for j,(s,y,w) in enumerate([(-1,.47,.47),(1,.56,.49),(-1,.81,.33),(1,1,.28)]):
            x=s*w
            c.add(stroke([(0,y),(x*.64,y+.28),(x,y+.52)],.052),'78503b',.006,.012)
            c.add(stroke([(x*.6,y+.26),(x*1.05,y+.34),(x*1.19,y+.48)],.024),'79563d',.008,.012)
            c.add(stroke([(x*.74,y+.33),(x*.57,y+.55)],.018),'684839',.009,.012)
            pts=[(x*.51,y+.42),(x*.38,y+.58),(x*.59,y+.66),(x*.72,y+.61),
                 (x*.97,y+.73),(x*1.2,y+.65),(x*1.17,y+.59),(x*1.36,y+.53),
                 (x*1.23,y+.43),(x*.99,y+.49),(x*.83,y+.4)]
            c.outline(pts,['84905b','9aa568','a4ad65','b5bf7e'][j],.01,.014,.007)
            c.add(stroke([(x*.69,y+.43),(x*.9,y+.52),(x*1.15,y+.6)],.018),'666c43',.012)
        ob=c.export('copse_card_%d'%i)
        ob.parent=root
        ob.rotation_euler.z=i*pi/2
        ob['layer']=i
        ob['delay']=i*.19

def bank_tree():
    """Two crossing cards with an open fork and layered spring foliage."""
    root = bpy.data.objects.new('bank_tree', None)
    bpy.context.collection.objects.link(root)
    rng = Random(817)

    def crown(card, x, y, w, h, angle, tone, depth):
        # Cut a gently scalloped silhouette. The small leaf marks are printed,
        # so the shapes still hold together when cut from a sheet.
        def point(u, v):
            return (x+w*u*cos(angle)-h*v*sin(angle),
                    y+w*u*sin(angle)+h*v*cos(angle))
        edge = []
        for i in range(8):
            radius = rng.uniform(.89,1.06)
            for phase,r in [(0,.79),(.26,.97),(.58,1),(.84,.94)]:
                a = (i+phase)*pi/4
                edge.append(point(cos(a)*radius*r,sin(a)*radius*r))
        card.outline(edge, tone, depth, .013, .007)
        # A second printed tint follows the lower margin of each cut.
        shade = [point(-.72,-.16),point(-.35,-.39),point(.02,-.34),
                 point(.31,-.48),point(.68,-.14)] + edge[30:17:-1]
        card.add(shade,'759052',depth+.001)
        for u,v in [(-.47,.18),(.04,.49),(.39,.07)]:
            for s in [-1,1]:
                leaf = [point(u,v),point(u+.04*s,v+.16),
                        point(u+.21*s,v+.24),point(u+.13*s,v+.04)]
                card.add(leaf,'d4dd92' if s<0 else '607e45',depth+.002)

    for layer in range(2):
        c = Card()
        def trunk(pts):
            return [(u*(.66 if layer else 1),v) for u,v in pts]
        c.outline(trunk([(-.145,0),(-.074,.13),(-.096,.49),(-.045,.83),
                         (-.069,1.02),(-.22,1.35),(-.18,1.40),(-.015,1.14),
                         (.052,1.46),(.093,1.48),(.031,1.05),(.055,.83),
                         (.013,.50),(.043,.14),(.139,0)]),'78543a',.014,.023,.009)
        c.add(trunk([(-.10,.035),(-.044,.17),(-.071,.49),(-.022,.84),
                     (-.044,1.02),(.012,.84),(-.035,.49),(-.016,.14)]),'c59a62',.016)
        # The widest sprays are high on the trunk to keep the bend visible.
        for s,base in [(-1,.93),(1,1.08)]:
            c.add(stroke([(0,base),(.23*s,base+.27),(.34*s,base+.35),
                          (.44*s,base+.54)],.046),'745237',.012,.016)
            c.add(stroke([(.26*s,base+.28),(.30*s,base+.53)],.027),'805734',.013,.016)
        sprays = [
            (-.43,1.63,.34,.29,.35,'8fab61'),
            (.42,1.71,.29,.32,-.26,'82a660'),
            (.08,1.84,.37,.39,.12,'9dbb6b'),
            (-.22,1.99,.32,.32,.28,'b1c976'),
            (-.19,1.68,.26,.21,-.21,'a7bd68'),
            (.30,1.92,.24,.20,-.24,'bbcf7a'),
        ]
        for j,(x,y,w,h,angle,tone) in enumerate(sprays):
            if layer:
                x,y = -x*.78,y-.10+.17*x
                angle = -angle
            crown(c,x,y,w,h,angle,tone,.034+.016*j)
        if layer == 0:
            # A raised tip breaks the cross-shaped silhouette from the follow camera.
            crown(c,-.055,2.13,.29,.27,-.13,'b7ce79',.131)
        ob = c.export('bank_tree_card_%d'%layer)
        ob.parent = root
        ob.rotation_euler.z = layer*pi/2
        ob['layer'] = layer
        ob['delay'] = layer*.19

bank_tree()

copse()

willow()
flowers()
actors.build(Card, stroke, oval)
inn.build(Card, stroke, oval)
yard.build(Card, stroke, oval)
west.build(Card, stroke, oval)
reed()
OUT.parent.mkdir(parents=True,exist_ok=True)
# Never leave the running scene with a partial export on cancellation.
check_only = '--' in sys.argv and '--check' in sys.argv[sys.argv.index('--')+1:]
with TemporaryDirectory(dir=None if check_only else OUT.parent) as folder:
    tmp = Path(folder) / OUT.name
    result = bpy.ops.export_scene.gltf(filepath=str(tmp),export_format='GLB',export_yup=True,
        export_extras=True,export_texcoords=True,export_vertex_color='ACTIVE')
    if 'FINISHED' not in result:
        raise RuntimeError('Blender cancelled the paper export')
    with tmp.open('rb') as f:
        magic, version, size = struct.unpack('<4sII', f.read(12))
    if magic != b'glTF' or version != 2 or size != tmp.stat().st_size:
        raise RuntimeError('Incomplete GLB export')
    if check_only:
        if tmp.read_bytes() != OUT.read_bytes():
            raise RuntimeError('Generated GLB differs from the checked-in scene')
        print('Verified GLB', size)
    else:
        tmp.replace(OUT)
