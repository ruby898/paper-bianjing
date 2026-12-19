"""Produce original folded paper studies for the scroll gallery and wharf.
Blender -b --factory-startup --python-exit-code 1 -P tools/blender/bianjing_collection.py [-- --check]
Units: 100 drawing units per world unit, Y up. The point identifies the local
scene inspiring the prop, not a claim that hidden details can be read in the painting.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
from math import sin, cos, tau, pi
import bpy
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
from card_lib import Card, export_glb, verify_glb, oval

BASE=Path(__file__).resolve().parents[2]
INK='402d29'
RUSSET='984833'
LACQUER='b54e37'
CINNABAR='d16b40'
CLAY='b67d4a'
WOOD='88553a'
OAK='ac7445'
GOLD='d9a65e'
STRAW='e5c28a'
PAPER='fff0d0'
PINE='424e41'
SAGE='839262'
MOSS='68794f'
JASPER='47736c'
JADE='8eb0a1'
CELADON='c4d7bd'
INDIGO='3c5663'
SLATE='596670'
ASH='a59578'
STONE='bbb299'
BLUE='6c8891'
TAN='c99c6b'
registry={}
card=None
asset=None

def commit():
    global card
    if card:
        card.vertices=[tuple(p*.01 for p in v) for v in card.vertices]
        obj=card.export(asset)
        obj['paperStudy']=True
        obj['point']=items[asset]['point']
        card=None

def new(key,title,point,kind):
    global asset,card
    commit()
    assert key not in items
    items[key]=dict(name=title,point=point,category=kind)
    asset=key
    card=Card()

def panel(points,color):
    card.panel(points,color if isinstance(color,str) else color[0])

def tube(a,b,r,color,r2=None,n=6):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    assert axis.length>.99
    u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((1,0,0))).normalized()
    v=axis.cross(u)
    dirs=[u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
    lo=[tuple(a+r*d) for d in dirs]
    hi=[tuple(b+(r if r2 is None else r2)*d) for d in dirs]
    panel(lo[::-1],color)
    panel(hi,color)
    for i in range(n):
        panel([lo[i-1],lo[i],hi[i],hi[i-1]],color)

def path(pts,r,c):
    for a,b in zip(pts,pts[1:]):
        tube(a,b,r,c,n=5)

def box(x,y,z,w,h,d,col,top=None,edge=None):
    a,b=x-w/2,x+w/2
    l,r=z-d/2,z+d/2
    lo=[(a,y,l),(a,y,r),(b,y,r),(b,y,l)]
    hi=[(u,y+h,v) for u,_,v in lo]
    panel(lo[::-1],col)
    panel(hi,top or col)
    for i in range(4):
        panel([lo[i-1],lo[i],hi[i],hi[i-1]],(edge or col) if i%2 else col)

def lathe(x,y,z,profile,n=12,squash=1):
    # (height, radius, ink up to next crease). Last ring caps the interior.
    rings=[[(x+r*cos(i*tau/n),y+h,z-r*squash*sin(i*tau/n)) for i in range(n)]
           for h,r,_ in profile]
    panel(rings[0][::-1],profile[0][2])
    for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
        for i in range(n):
            color=profile[j][2]
            panel([lo[i-1],lo[i],hi[i],hi[i-1]],color if isinstance(color,str) else color[i%len(color)])
    panel(rings[-1],profile[-1][2])

def hoop(x,y,z,r,t,c,n=12):
    # Continuous paper band. There are no hidden end caps between segments.
    for j in range(4):
        a,b=j*pi/2,(j+1)*pi/2
        def pt(i,angle):
            radius=r+t*cos(angle)
            return (x+radius*cos(i*tau/n),y+t*sin(angle),z+radius*sin(i*tau/n))
        for i in range(n):
            panel([pt(i,a),pt(i,b),pt(i+1,b),pt(i+1,a)],c)

def handle(x,y,z,r,h,c,w=.55):
    path([(x+r*cos(i*pi/8),y+h*sin(i*pi/8),z) for i in range(9)],w,c)

def vessel(x,y,z,r,h,col,shape,trim=PAPER):
    # profiles use fractions of radius and height
    forms={
        'bowl':[(0,.32),(.14,.32),(.19,.50),(.53,.79),(.94,1)],
        'urn':[(0,.63),(.08,.68),(.50,1),(.75,.94),(.87,.62),(.93,.58)],
        'ewer':[(0,.44),(.12,.57),(.3,1),(.58,.83),(.72,.42),(.94,.38)],
        'vase':[(0,.42),(.18,.52),(.61,1),(.73,.96),(.85,.35),(.94,.25)],
        'vat':[(0,.67),(.12,.68),(.72,.94),(.93,1)],
        'jar':[(0,.75),(.16,.83),(.75,1),(.89,.86),(.95,.68)],
        'platter':[(0,.5),(.2,.5),(.43,.83),(.87,1)]}
    pts=forms[shape]
    rim=pts[-1][1]
    profile=[(a*h,b*r,INK if i==0 else col) for i,(a,b) in enumerate(pts)]
    profile.extend([(h,r*(rim+.04),trim),(h,r*(rim-.06),col),(.65*h,r*min(.62,rim-.1),WOOD if shape not in ('bowl','platter') else trim)])
    lathe(x,y,z,profile,16)
    if shape=='ewer':
        path([(x+.76*r,y+h*.4,z),(x+1.2*r,y+h*.6,z),(x+1.42*r,y+h*.86,z),(x+1.63*r,y+h*.9,z)],.17*r,col)
        path([(x-.4*r,y+.83*h,z),(x-1.17*r,y+.83*h,z),(x-1.35*r,y+.56*h,z),(x-.87*r,y+.34*h,z)],.10*r,col)
        lathe(x,y+h,z,[(0,.53*r,col),(.12*h,.21*r,trim),(.19*h,.14*r,col)])
    if shape in ('vase','urn','jar','vat'):
        for a,b in pts[1:3]:hoop(x,y+a*h,z,b*r,.025*r,trim,16)

def basket(x,y,z,r,h,grip=True):
    lathe(x,y,z,[(0,r*.74,(OAK,TAN)),(h*.46,r*.94,(TAN,STRAW)),(h,r,WOOD),(h,r*.94,TAN),(h*.35,r*.80,OAK)])
    for i in range(6):
        a=i/5
        hoop(x,y+h*a,z,r*(.74+.44*min(.45,a)+.115*max(0,a-.45)),.038*r,WOOD if i in (0,5) else GOLD)
    if grip:handle(x,y+h,z,r,r*.88,WOOD,.065*r)

def furniture(x,y,z,w,h,d,c=OAK):
    leg=min(3.1,w/7,d/6)
    for sx in [-1,1]:
        a=x+sx*(w*.5-leg)
        for sz in [-1,1]:
            b=z+sz*(d*.5-leg)
            box(a,y,b,leg,h-1,leg,WOOD,edge=OAK)
            box(a,y,b,leg+.18,1.25,leg+.18,INK)
        box(a,y+h*.32,z,leg*.53,1.4,d-leg*2,WOOD)
    box(x,y+h*.38,z,w-leg*2,1.5,1.6,WOOD)
    box(x,y+h-4,z,w-2,3,d-2,WOOD)
    box(x,y+h-2,z,w,2,d,CLAY,c,WOOD)
    for sz in [-1,1]:
        box(x,y+h-1.7,z+sz*.5*d,w,.32,.19,STRAW)
        box(x,y+h+.03,z+sz*d/6,w-1,.08,.18,WOOD)

def meal():
    new('wine_table','酒肆方桌双凳','02-01','生活器具')
    furniture(0,0,0,52,30,44,TAN)
    for s in (-1,1):
        furniture(0,0,s*36,56,17,12)
        vessel(12*s,30,s*10,4.4,4,CELADON,'bowl')
        box(s*17,30.12,s*10,.46,.4,10,WOOD)
        box(s*18,30.12,s*10,.46,.4,10,WOOD)
    vessel(0,30,0,5.6,10,RUSSET,'ewer')
    new('rest_seat','歇脚凳与柳编篓','02-01','生活器具')
    furniture(0,0,0,72,22,14,TAN)
    basket(50,0,0,10,17)

def ceramics():
    for key,name,r,h,col,shape,point in [
        ('tea_cup','青瓷小盏',5,4,CELADON,'bowl','04-04'),
        ('wine_ewer','带盖执壶',6,12,JADE,'ewer','03-06'),
        ('wine_vat','阔口酒缸',18,33,INDIGO,'vat','02-01'),
        ('plum_vase','小口长颈瓶',6,22,BLUE,'vase','06-01'),
        ('wide_dish','折沿浅盘',10,3,JADE,'platter','04-04'),
        ('oil_jar','双耳陶罐',10,16,CLAY,'jar','02-02'),
        ('sealed_wine','封泥酒坛',13,25,WOOD,'urn','04-01')]:
        new(key,name,point,'生活器具')
        vessel(0,0,0,r,h,col,shape)
        if shape=='jar':
            for s in [-1,1]:handle(s*9,12,0,2.3,3.3,CLAY,1)
        if shape=='urn':
            lathe(0,25,0,[(0,9,LACQUER),(2,8,RUSSET),(2.6,5,GOLD)])
            panel([(0,11,13.25),(4,15,13.25),(0,19,13.25),(-4,15,13.25)],CINNABAR)

def produce(filename,build):
    global items
    bpy.ops.wm.read_factory_settings(use_empty=True)
    items={}
    build()
    commit()
    key='shared/bianjing_'+filename+'.glb'
    registry[key]=dict(script='bianjing_collection',items=items)
    dest=BASE/'public'/key
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        out=Path(work)/dest.name
        export_glb(out)
        verify_glb(out,list(items))
        if '--check' in sys.argv:
            assert out.read_bytes()==dest.read_bytes(),key
        else:
            os.replace(out,dest)
    print('Generated',filename,len(items))

def catalog():
    output=BASE/'tools/gallery/collection.json'
    text=json.dumps(registry,indent=2,ensure_ascii=False)+'\n'
    if '--check' in sys.argv:
        assert output.read_text()==text
    else:
        output.write_text(text)


def wheel(x,y,z,r,n=12):
    rim=[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z) for i in range(n)]
    for i,pt in enumerate(rim):
        tube((x,y,z),pt,.038*r,OAK,.024*r,4)
        tube(rim[i-1],pt,.079*r,WOOD)
        a,b=rim[i-1],pt
        tube((a[0],a[1],z+r*.068),(b[0],b[1],z+r*.068),.017*r,GOLD)
    tube((x,y,z-r*.16),(x,y,z+r*.16),r*.15,CLAY,n=10)
    tube((x,y,z-r*.18),(x,y,z+r*.18),r*.08,INK,n=8)

def furnishings():
    ceramics()
    def item(key,name,point='04-04'):
        new(key,name,point,'生活器具')
    item('round_stool','鼓形圆凳')
    lathe(0,0,0,[(0,11,WOOD),(2,11,OAK),(3,9,(WOOD,TAN)),(14,12,(WOOD,CLAY)),(20,9,WOOD),(21,12,OAK),(23,12,TAN)])
    for y,r in [(3,9),(14,12),(20,9)]:hoop(0,y,0,r,.45,GOLD)
    item('back_chair','搭脑木椅','04-07')
    furniture(0,0,0,23,19,22)
    for x in (-9,9):box(x,18,-10,2,22,2,WOOD)
    box(0,20,-10,7,16,1.4,CLAY)
    path([(-14,40,-9),(-9,39,-10),(0,38,-11),(9,39,-10),(14,40,-9)],1.6,WOOD)
    item('altar','翘头长案','05-06')
    furniture(0,0,0,62,34,21,WOOD)
    for s in [-1,1]:
        box(30*s,34,0,2,3,21,RUSSET)
        tube((28*s,30,8),(21*s,22,8),1,WOOD,n=4)
    item('arm_screen','折屏','04-07')
    for i in range(-1,2):
        for j in range(8):
            box(i*20,2+j*8,abs(i)*4,19,7.9,.9,CELADON if j%2 else JADE)
        for s in [-1,1]:
            x=i*20+9.4*s
            box(x,0,abs(i)*4,1.9,68,2.2,WOOD)
            if i==s:box(x,0,4,2.2,2,14,WOOD)
        for y in [2,64]:box(i*20,y,abs(i)*4,20,2,2,WOOD)
    item('woven_basket','提梁竹篮','03-05')
    basket(0,0,0,11,9)
    item('grain_bin','藤编粮囤','02-02')
    basket(0,0,0,19,40,False)
    lathe(0,40,0,[(0,21,STRAW),(8,3,OAK),(9,1,CLAY)])
    item('pail_staves','箍木提桶','01-06')
    lathe(0,0,0,[(0,8,(OAK,TAN)),(17,10,WOOD),(17,9,TAN),(2,7,WOOD)])
    for y in [2,14]:hoop(0,y,0,8+y*2/17,.59,INK)
    handle(0,17,0,10,10,WOOD,.9)
    item('travel_chest','包角木箱','05-06')
    box(0,0,0,36,16,20,OAK)
    box(0,16,0,37,3,21,WOOD,TAN)
    for x in [-13,13]:box(x,0,0,2,19.5,21.4,INK)
    for s in [-1,1]:
        box(0,10,s*10.6,4,7,.7,GOLD)
        box(0,11,s*11,1.6,3,.4,INK)
    item('bedroll','束绳行卷','01-01')
    for y,z in [(6,6),(6,-6),(16,0)]:
        tube((-15,y,z),(15,y,z),6,STRAW,n=12)
        tube((-15.2,y,z),(15.2,y,z),4.3,TAN,n=12)
        tube((-15.4,y,z),(15.4,y,z),3,STRAW,n=12)
    for x in [-9,9]:
        path([(x,1,-9),(x,1,9),(x,7,13),(x,22,4),(x,22,-4),(x,7,-13),(x,1,-9)],.9,WOOD)
    item('grain_sack','束口粮包','02-01')
    lathe(0,0,0,[(0,11,TAN),(5,14,STRAW),(22,11,TAN),(27,4,WOOD),(29,4,STRAW),(33,7,TAN)],10,.73)
    path([(0,30,1),(4,23,7),(6,22,8)],.4,WOOD)
    item('wrapped_cargo','布包货捆','05-05')
    box(0,0,0,30,16,20,JADE,CELADON)
    for i in [-8,8]:box(i,0,0,1.2,16.6,20.8,WOOD)
    box(0,0,0,30.6,17,1.3,WOOD)
    path([(-4,20,1),(0,17,0),(4,21,1)],1,GOLD)
    item('pitcher_stove','提梁炉壶')
    lathe(0,0,0,[(0,7,INDIGO),(11,9,INK),(13,7,SLATE),(15,9,INK)])
    handle(0,21,0,9,10,INK,1)
    lathe(0,15,0,[(0,7,SLATE),(5,10,INDIGO),(10,6,INK),(11,2,WOOD),(13,2,WOOD)])
    tube((7,18,0),(15,24,0),2.6,INDIGO,1.3)
    for x in [-4,0,4]:box(x,4,7.7-abs(x)*.15,2,5,1.1,INK)
    item('bamboo_tray','竹编食盘','03-06')
    lathe(0,0,0,[(0,12,STRAW),(4,14,WOOD),(4,13,TAN),(1,11,STRAW)],16)
    for i in range(-8,9,2):
        w=(11**2-i*i)**.5
        box(0,1.1,i,2*w,.2,.5,TAN)
    item('eating_set','碗箸','03-06')
    vessel(0,0,0,6,5,CELADON,'bowl')
    for z in [1,2]:tube((-7,5.4,z),(8,5.4,z),.29,WOOD,.15)
    item('carrying_box','提梁食盒','04-05')
    for i in range(3):
        box(0,6*i,0,21,5,15,RUSSET,CINNABAR)
        box(0,6*i+5,0,22,1,16,WOOD,GOLD)
    path([(-11,0,0),(-11,25,0),(11,25,0),(11,0,0)],1.25,WOOD)
    item('paper_fan','团扇','04-08')
    tube((0,0,0),(0,18,0),.65,WOOD)
    card.profile(oval(0,19,7,8,steps=18),GOLD,.7)
    card.profile(oval(0,19,6.5,7.6,steps=18),PAPER,.8)
    path([(-3,14,.5),(1,20,.5),(4,22,.5)],.19,WOOD)
    for x,y in [(0,18),(-2,17),(2,21),(4,22)]:
        card.add(oval(x,y,.96,.43,.5),MOSS,.62,.08)
    item('walking_staff','弯柄手杖','03-05')
    path([(0,0,0),(.4,18,0),(-.7,36,0),(0,42,0),(3,44,0),(7,43,0),(8,41,0)],.97,WOOD)
    tube((0,0,0),(0,4,0),1.12,INK)
    tube((0,40,0),(0,42,0),1.12,GOLD)
    item('pack_frame','背架与行囊','01-07')
    for x in [-9,9]:box(x,0,-6,2,33,2,WOOD)
    for y in [1,11,23,31]:box(0,y,-6,23,2,2,CLAY)
    box(0,1,1,22,2,16,OAK)
    basket(0,3,1,9,20,False)
    for i in [-6,6]:path([(i,28,-6),(i,26,-14),(i,10,-11),(i,6,-6)],.9,ASH)
    item('drawers','药柜','06-05')
    box(0,0,0,66,57,21,WOOD)
    for x in range(-24,25,12):
        for y in range(3,52,10):
            box(x,y,11,11.4,9.2,2.1,OAK)
            box(x,y+5,12.2,6,2,.3,STRAW)
            tube((x,y+3,12),(x,y+3,13),.91,INK)
    box(0,57,0,69,3,24,WOOD,OAK)

def agriculture():
    def tool(k,n,p='01-06'):
        new(k,n,p,'农具与工具')
    tool('draw_well','井栏与绞盘')
    lathe(0,0,0,[(0,24,(ASH,STONE)),(16,23,STONE),(16,19,ASH),(0,18,INK)],10)
    for i in [-22,22]:box(i,8,0,4,49,4,WOOD)
    tube((-27,51,0),(29,51,0),3,OAK)
    tube((29,51,0),(29,41,0),1.5,WOOD)
    tube((29,41,0),(36,41,0),1.3,WOOD)
    tube((-8,51,0),(8,51,0),4,STRAW,n=10)
    # The live drop line follows the animated bucket (villagers.js).
    tool('panniers','扁担双篓')
    for x in [-26,26]:
        basket(x,0,0,10,17,False)
        for s in [-1,1]:tube((x+s*10,16,0),(x,35,0),.4,WOOD)
    path([(-30,34,0),(0,37,0),(30,34,0)],1.34,OAK)
    tool('millstone','石磨与转柄','01-04')
    furniture(0,0,0,46,18,46)
    lathe(0,18,0,[(0,22,STONE),(5,22,ASH),(5,18,INK),(6,18,STONE),(15,18,ASH),(15,4,INK)])
    tube((11,30,0),(11,40,0),1.5,WOOD)
    tube((11,37,0),(39,37,0),1.4,OAK)
    tool('stone_drum','木架石碾','01-04')
    tube((-20,14,0),(20,14,0),14,ASH,n=16)
    tube((-25,14,0),(25,14,0),3,WOOD)
    for s in [-22,22]:box(s,12,19,3,4,46,WOOD)
    box(0,12,41,49,4,3,OAK)
    tool('rake','长齿耙')
    tube((0,8,0),(0,62,0),.93,OAK)
    box(0,7,0,26,3,3,WOOD)
    for i in range(-12,13,3):tube((i,8,0),(i,0,1),.74,SLATE,.35)
    tool('hoe','曲柄锄')
    tube((0,8,0),(3,62,0),1,OAK)
    tube((0,8,0),(0,8,7),1.4,INK)
    card.add([(-5,0),(5,0),(2,9),(-2,9)],SLATE,8,1)
    box(0,0,7.55,10,.6,1.2,STONE)
    tool('sickle','弯刃镰')
    tube((0,0,0),(0,23,0),1.13,OAK)
    tube((0,19,0),(0,24,0),1.25,INK)
    card.profile([(-1,23),(4,27),(12,28),(19,24),(21,20),(14,24),(5,24),(1,21)],SLATE,.8)
    path([(1,21,.4),(5,24,.4),(14,24,.4),(21,20,.4)],.25,STONE)
    tool('plough','木犁')
    path([(-20,35,0),(-5,22,0),(-2,5,0),(21,3,0)],2,WOOD)
    path([(-10,23,0),(14,23,0),(40,18,0)],1.7,OAK)
    tube((8,4,0),(8,23,0),1.3,WOOD)
    card.profile([(-1,0),(26,0),(11,8),(-4,11)],SLATE,6)
    tube((-20,35,-7),(-20,35,7),1.3,WOOD)
    tool('ladder','绑扎竹梯','02-02')
    for x in [-10,10]:tube((x,0,0),(x,87,-7),1.55,GOLD)
    for i in range(8):
        y=7+i*10
        box(0,y,-y*.08,25,2.4,3,OAK)
        for x in [-10,10]:box(x,y-.7,-y*.08,3,4,3.4,WOOD)
    tool('maul','车匠木槌','04-05')
    tube((0,0,0),(0,32,0),1.4,WOOD,.9)
    tube((-7,27,0),(7,27,0),4.3,OAK,n=8)
    for x in [-6,6]:tube((x-.5,27,0),(x+.5,27,0),4.6,INK,n=8)
    tool('wheel_stand','辐轮装配架','04-05')
    wheel(0,25,0,22,14)
    for z in [-4,4]:
        box(0,0,z,46,3,3,WOOD)
        for x in [-20,20]:tube((x,2,z),(0,26,z),1.5,WOOD,n=4)
    tool('saw_bench','木工刨台','04-05')
    furniture(0,0,0,57,26,18)
    box(0,26,1,63,2,10,STRAW)
    box(5,28,0,11,3,6,WOOD)
    tube((5,28,0),(7,35,0),1.3,SLATE,n=4)
    tube((4,31,-8),(4,31,8),.9,OAK)
def umbrella(x,y,z,h,r,col=STRAW):
    tube((x,y,z),(x,y+h+4,z),1.25,WOOD,.92)
    lathe(x,y+h,z,[(-r*.31,r,(col,TAN,col,col)),(-r*.1,r*.45,col),(0,r*.06,WOOD),(2,r*.04,GOLD)],16)
    for i in range(16):
        a=i*tau/16
        tube((x,y+h,z),(x+r*cos(a),y+h-r*.31,z+r*sin(a)),.31,OAK,n=4)
        if i%2==0:
            tube((x,y+h-r*.5,z),(x+.67*r*cos(a),y+h-r*.18,z+.67*r*sin(a)),.5,OAK,n=4)

def lantern(x,y,z,r,h):
    lathe(x,y,z,[(0,r*.49,WOOD),(.12*h,r*.49,CINNABAR),(.3*h,r,(STRAW,GOLD,PAPER,GOLD)),(.7*h,r,LACQUER),(.88*h,r*.49,WOOD),(h,r*.49,INK)],12)
    for dy in [.12,.3,.7,.88]:hoop(x,y+h*dy,z,r*(1 if .2<dy<.8 else .5),r*.045,RUSSET)

def wharf():
    meal()
    new('jar_stand','酒瓮摊','02-01','商业摊位')
    furniture(0,0,0,84,31,29,TAN)
    for i,c in enumerate((WOOD,INDIGO,RUSSET)):
        x=(i-1)*24
        vessel(x,31,0,9.5,19,c,'jar',GOLD)
        lathe(x,50,0,[(0,7,CINNABAR),(1.8,6,RUSSET),(2.3,3,GOLD)])
    new('lot_stand','悬幡卦摊','02-01','商业摊位')
    furniture(17,0,0,54,32,27)
    tube((-30,0,0),(-30,118,0),1.9,GOLD)
    tube((-32,113,0),(-3,113,0),1.2,WOOD)
    box(-16,62,0,20,51,.9,PAPER)
    for y in [63,108]:box(-16,y,0,20,2,1.1,RUSSET)
    # Six broken or unbroken strokes printed on the cloth
    for i in range(6):
        if i in (0,3,4):
            for x in (-20,-12):box(x,72+5*i,0,6,2,1.3,INK)
        else:box(-16,72+5*i,0,14,2,1.3,INK)
    box(17,10,13.6,31,22,1,INDIGO)
    box(17,11,13.6,31,1.4,1.1,GOLD)
    lathe(17,32,0,[(0,3,CLAY),(10,4,WOOD),(10,3,INK)])
    for i in range(7):tube((16+i/3,38,0),(12+i*1.7,46+i%3,1),.54,STRAW,n=4)
    new('dock_tie','系舟桩','02-02','道路设施')
    tube((0,0,0),(0,42,0),5.5,WOOD,5,8)
    tube((0,42,0),(0,42.6,0),4.6,TAN,n=8)
    box(0,30,0,18,4,9,INK,OAK)
    for y in [20,22,24,26,28]:hoop(0,y,0,6,1,TAN if y%4 else GOLD)
    path([(0,27,6),(6,21,6),(4,13,5)],1,STRAW)
    new('freight_barrow','辐轮载包推车','02-01','车辆')
    wheel(0,21,0,19.5)
    for z in (-14,14):
        box(-12,23,z,92,4,3,WOOD,OAK)
        box(-45,0,z,4,24,3,OAK)
        box(-1,27,z,52,2,18,CLAY,TAN)
        box(-1,29,z,45,20,17,STRAW)
        for x in [-14,12]:box(x,29,z,2,21,17.6,OAK)
    for x in [-31,29]:box(x,23,0,4,4,39,WOOD)
    tube((0,21,-18),(0,21,18),2.5,WOOD)
    lathe(0,49,0,[(0,16,TAN),(6,19,STRAW),(14,12,ASH)],10,.73)

def market():
    def booth(k,n,p='03-04'):
        new(k,n,p,'商业摊位')
    booth('oil_paper','油纸撑伞')
    umbrella(0,0,0,77,36)
    booth('market_parasol','双层檐摊伞','03-05')
    umbrella(0,0,0,102,57,JADE)
    lathe(0,109,0,[(-12,26,WOOD),(-11,27,TAN),(0,3,WOOD),(6,1,WOOD)],16)
    tube((0,98,0),(0,112,0),2,WOOD)
    for s in [-1,1]:box(0,0,s*3,34,6,6,WOOD)
    booth('shade_mat','竹席篷','05-01')
    for x in [-44,44]:
        box(x,0,-23,3,95,3,WOOD)
        box(x,0,23,3,84,3,WOOD)
        tube((x,97,-30),(x,82,30),1.9,OAK)
    for i in range(21):tube((-50,98-i*.75,-30+i*3),(50,98-i*.75,-30+i*3),1.6,STRAW if i%4 else GOLD,n=6)
    for x in [-41,-13,13,41]:tube((x,100,-30),(x,85,30),.66,WOOD)
    booth('round_lantern','纱灯','04-01')
    lantern(0,7,0,11,23)
    for x in [-1,0,1]:tube((x,7,0),(x*1.6,0,0),.38,RUSSET)
    handle(0,30,0,4,4,INK)
    booth('lamps','对悬灯架','06-01')
    for x in [-17,17]:
        lantern(x,37,0,10,21)
        tube((x,58,0),(x,67,0),.5,INK)
    tube((-27,67,0),(27,67,0),1.5,WOOD)
    tube((0,0,0),(0,73,0),2,RUSSET)
    box(0,0,0,26,5,14,WOOD,TAN)
    booth('store_banner','挑竿布幌','04-01')
    tube((0,0,0),(0,128,0),1.8,WOOD,1.2)
    tube((-4,115,0),(48,132,0),1.1,GOLD)
    panel([(7,119,0),(43,130,0),(40,84,4),(5,77,4)],STRAW)
    for a,b,c in [(80,87,LACQUER),(103,112,INDIGO),(109,118,INDIGO)]:
        left=4*(119-a)/42
        right=4*(130-b)/46
        tube((7,a,left),(40,b,right),1.8,c)
    for x in [7,16,26,36]:tube((x,117+x*.31,0),(x,114+x*.31,0),.7,WOOD)
    booth('bamboo_shade','半卷竹帘','02-01')
    for i in range(18):tube((-29,6+1.6*i,0),(29,6+1.6*i,0),.75,GOLD if i%3 else TAN,n=4)
    for x in [-23,-8,8,23]:box(x,4,0,1,31,1.7,WOOD)
    tube((-30,4,0),(30,4,0),4,STRAW,n=12)
    for x in [-27,27]:tube((x-1,4,0),(x+1,4,0),4.1,WOOD,n=12)
    booth('street_counter','铺面柜台','02-01')
    box(0,0,0,71,38,22,WOOD)
    for x in [-24,0,24]:
        box(x,3,11,20,31,2,OAK)
        box(x,7,12,15,22,1,GOLD)
        box(x,8,12,13,20,1.4,CLAY)
    box(0,38,0,78,3,28,INK,TAN)
    booth('pottery_shelf','陶器架','04-05')
    for x in [-31,31]:
        for z in [-9,9]:box(x,0,z,3,74,3,WOOD)
    for y in [5,29,53]:
        box(0,y,0,68,2,21,OAK,TAN)
        for x in [-22,0,22]:
            vessel(x,y+2,0,7,14 if y<53 else 19,JADE if y==29 else CLAY,'jar' if y<53 else 'vase')
    booth('buns','饼食摊')
    furniture(0,0,0,62,30,32)
    for x in [-15,15]:
        basket(x,30,0,13,5,False)
        for i in range(7):
            a=i*tau/6
            r=0 if i==6 else 7.6
            lathe(x+r*cos(a),34,r*sin(a),[(0,3,TAN),(2,3.2,STRAW),(3,1.9,GOLD)],8)
    booth('peddler','货郎担','03-05')
    for x in [-32,32]:
        box(x,0,0,25,17,25,OAK,TAN)
        for i in [-10,10]:
            for z in [-11,11]:tube((x+i,15,z),(x,41,0),.45,WOOD)
        for z in [-6,6]:
            tube((x-11,21,z),(x+11,21,z),4,JADE if z>0 else STRAW,n=10)
    path([(-39,41,0),(0,44,0),(39,41,0)],1.35,OAK)
    booth('cutlery','刀具摊','03-05')
    furniture(0,0,0,65,31,27)
    for i,x in enumerate(range(-25,26,10)):
        box(x,31,-4,3+i%3,1,13,SLATE,STONE)
        tube((x-1,32,2),(x-1,32,11),.9,INK)
    booth('steelyard','带盘杆秤','05-06')
    tube((-24,25,0),(24,25,0),.88,WOOD,.6)
    for x in range(0,23,2):box(x,24,0,.4,2,1.65,GOLD)
    lathe(-17,0,0,[(0,4,GOLD),(4,10,WOOD),(4,9,GOLD),(.55,4,TAN)])
    for i in range(3):
        a=i*tau/3
        tube((-17,25,0),(-17+9*cos(a),4,9*sin(a)),.27,INK)
    handle(-10,25,0,2,6,WOOD)
    tube((16,25,0),(16,13,0),.29,INK)
    lathe(16,7,0,[(0,3,INDIGO),(6,1.3,INK)],8)
    booth('slips','竹签筒','04-07')
    lathe(0,0,0,[(0,4,WOOD),(10,4,GOLD),(12,4.2,INK)],12)
    for i in range(9):
        a=i*tau/9
        tube((3*cos(a),11,3*sin(a)),(5*cos(a),17+i%3,5*sin(a)),.62,STRAW,n=4)
    booth('mortar','捣药杵臼','06-05')
    lathe(0,0,0,[(0,6,ASH),(2,6,STONE),(10,9,ASH),(10,7,STONE),(3,3,ASH)])
    tube((0,5,0),(11,22,0),2.8,WOOD,1.8)
    tube((10,20.5,0),(11,22,0),2.2,TAN)

def roadside():
    def road(k,n,p='02-02'):
        new(k,n,p,'道路设施')
    road('piles','桩木护岸')
    for i in range(-4,5):
        tube((i*9,0,0),(i*9,30+i%4,(i%2)*2),4.65,WOOD if i%3 else OAK,4,n=7)
    for y in (6,21):box(0,y,5,86,4,3,OAK,TAN)
    road('gangway','登船踏板','02-01')
    for x in (-8,0,8):box(x,0,0,7.8,3,130,TAN if x else GOLD)
    for z in range(-57,58,14):box(0,3,z,24,1.3,3,OAK)
    road('wattle','交织竹篱','01-04')
    for i in range(11):
        x=i*8-40
        tube((x,0,0),(x+i%3-1,29+i%4,0),1,TAN)
    for y in range(3,27,5):
        path([(x,y,(-1)**(y+x//8)*1.5) for x in range(-40,41,8)],1,OAK)
    road('earthen_wall','覆瓦夯土墙','01-07')
    box(0,0,0,105,56,11,TAN)
    for i in range(5):box(0,i*11,0,105,1,11.2,CLAY)
    for j in range(-10,11):
        for s in (-1,1):tube((j*5,62,0),(j*5,56,10*s),2.6,SLATE,n=6)
    tube((-54,63,0),(54,63,0),3.4,INDIGO)
    road('post_rail','临水木栏','02-03')
    for x in [-45,0,45]:
        box(x,0,0,4,41,4,WOOD)
        lathe(x,41,0,[(0,3,WOOD),(2,3,GOLD),(5,.8,OAK)],4)
    for y in [8,31,36]:box(0,y,0,96,3,4.4,OAK,TAN)
    for x in range(-40,41,10):
        if x:box(x,10,0,2,21,2,WOOD)
    road('stone_steps','水榭石阶','02-03')
    for i in range(5):
        for x in [-18,18]:box(x,0,20-i*10,35.5,6+6*i,10,ASH,STONE if (i+x//18)%3 else ASH)
    road('hitch','拴马桩','04-01')
    lathe(0,0,0,[(0,7,ASH),(6,7,STONE),(8,4,WOOD),(46,4,INK),(49,5,WOOD),(55,4,OAK)],6)
    handle(0,32,4,7,10,INK,1.3)
    tube((-7,32,4),(7,32,4),1.3,INK)
    road('foot_planks','沟上木板桥','04-07')
    # Six sloped sections match the two lane crossings in 04/terrain.js.
    # Split each into two boards with a dark seam, leaving the walk surface continuous.
    for i in range(6):
        a,b=-48+i*16,-32+i*16
        h,k=3+14*sin(pi*i/6),3+14*sin(pi*(i+1)/6)
        for left,right,y0,y1,c in [(a,a+8,h,(h+k)/2,TAN),(a+8,b,(h+k)/2,k,STRAW)]:
            panel([(-64,y0,left),(-64,y1,right),(64,y1,right),(64,y0,left)],c)
            panel([(-64,y0,left),(64,y0,left),(64,y0-2,left),(-64,y0-2,left)],WOOD)
            panel([(-64,y0-2,left),(64,y0-2,left),(64,y1-2,right),(-64,y1-2,right)],OAK)
        for x in [-64,64]:
            panel([(x,h-7,a),(x,h+2,a),(x,k+2,b),(x,k-7,b)],WOOD)
            tube((x,h+2,a),(x,k+2,b),1.4,OAK)
    for x in [-67,67]:
        for z in [-48,48]:
            box(x,0,z,6,24,6,WOOD,TAN)
            box(x,19,z,7,2,7,OAK)
        tube((x,17,-48),(x,26,0),1.45,WOOD)
        tube((x,26,0),(x,17,48),1.45,WOOD)


def hull(l,w,h):
    # Stations along the keel: sheer, half-beam. Separate interior and exterior
    # planks let an open boat be viewed from either bank and from above.
    frames=[(-1,.48,.34),(-.73,.04,.91),(-.34,0,1),(.49,0,1),(.82,.12,.83),(1,.67,.26)]
    for s in [-1,1]:
        def station(t):
            a,b,c=t
            x,y,z=a*l/2,b*h,s*c*w/2
            return [(x*.95,y,z*.56),(x*.99,y+h*.4,z*.86),(x,y+h,z),
                    (x,y+h,z-s*2),(x*.99,y+h*.43,z*.86-s*2),(x*.95,y+2,z*.56-s*2)]
        ribs=list(map(station,frames))
        for a,b in zip(ribs,ribs[1:]):
            for i,col in enumerate((INK,WOOD,GOLD,OAK,WOOD)):
                panel([a[i],a[i+1],b[i+1],b[i]],col)
            tube(a[2],b[2],1.65,OAK)
            tube(a[1],b[1],.8,INK)
            for i,col in [(0,WOOD),(5,TAN)]:
                panel([a[i],b[i],(*b[i][:2],0),(*a[i][:2],0)],col)
        for rib in (ribs[0],ribs[-1]):
            panel([rib[0],rib[1],rib[2],(*rib[2][:2],0),(*rib[0][:2],0)],WOOD)
            tube(rib[2],(*rib[2][:2],0),1.65,OAK)
    for a in (-.32,-.14,.12,.33):
        box(a*l,h*.83,0,8,2,w*.91,OAK,TAN)

def canopy(x,y,w,l,h):
    def rib(u):
        return [(u,y+h*sin(i*pi/8),w*.5*cos(i*pi/8)) for i in range(9)]
    for j in range(5):
        u=x+l*(j/4-.5)
        path(rib(u),1.7,WOOD)
        if j:
            a,b=rib(u-l/4),rib(u)
            for i in range(8):
                panel([a[i],a[i+1],b[i+1],b[i]],(STRAW,GOLD,TAN,STRAW)[(i+2*j)%4])

def oar(x,y,z,length,rise):
    a=(x,y,z)
    b=(x+length*.72,y+rise*.72,z)
    tube(a,b,1.25,OAK,1.85)
    card.add([(b[0]-2,b[1]-1),(b[0]+3,b[1]-4),(x+length,y+rise-4),
              (x+length+1,y+rise+2),(b[0],b[1]+2)],WOOD,z+1.4,2.8)

def river():
    def boat(k,t,p):new(k,t,p,'船只与船具')
    boat('crossing_skiff','溪头敞舟','01-02')
    hull(168,38,13)
    oar(-62,16,13,104,4)
    boat('rush_skiff','竹篷划子','02-01')
    hull(198,44,17)
    canopy(-15,16,44,92,36)
    basket(58,16,0,12,16)
    boat('sculling_ferry','尾橹渡船','02-04')
    hull(245,53,20)
    for s in [-1,1]:
        for x in [-92,-40,30,83]:
            box(x,18,s*22,2,16,2,WOOD)
        box(0,32,s*22,190,3,2,OAK)
    box(-95,14,0,6,28,6,WOOD)
    oar(-53,56,0,-118,-48)
    boat('mat_barge','连篷货船','03-02')
    hull(360,70,25)
    for x in [-80,41]:canopy(x,24,71,117,52)
    for z in [-25,25]:box(-22,24,z,250,5,3,WOOD)
    for x in [-112,53]:
        for z in [-32,32]:tube((x,23,z),(x,82,z),1.7,WOOD)
        box(x,80,0,3,3,76,CLAY)
    boat('cargo_punt','载包驳船','02-02')
    hull(248,64,20)
    for k in range(2):
        for i in range(5-k):
            x=(i-2+k*.5)*32
            for z in [-13,13]:
                lathe(x,19+k*20,z,[(0,13,TAN),(8,17,STRAW),(15,16,GOLD),(20,11,STRAW)],8,.76)
                path([(x,18+k*20,z-13),(x,40+k*20,z-10),(x,40+k*20,z+10),(x,18+k*20,z+13)],1,WOOD)
    boat('towed_lighter','纤行桅船','02-03')
    hull(310,62,24)
    canopy(-37,23,64,144,46)
    tube((61,9,0),(61,184,0),3.7,OAK,2)
    box(61,156,0,5,4,85,WOOD)
    for z in [-25,25]:
        for x in [-105,122]:tube((61,173,0),(x,25,z),.8,INK,n=4)
    card.add([(61,180),(42,177),(28,180),(14,168),(36,170),(61,166)],LACQUER,1,2)
    boat('river_pole','带铁箍船篙','03-02')
    tube((-54,1,0),(54,10,0),1.25,GOLD)
    tube((-54,1,0),(-49,1.4,0),1.6,SLATE)
    tube((32,8.2,0),(38,8.7,0),1.5,OAK)
    boat('stern_oar','长柄尾橹','02-04')
    oar(-67,32,0,134,-28)
    tube((-65,32,-5),(-65,32,5),1.5,WOOD)
    boat('rope_coil','盘缆','02-02')
    for i in range(5):
        hoop(0,1+i*1.6,0,12-i*.35,1,OAK if i%2 else TAN)
    path([(0,8,11),(-7,7,12),(-15,2,8),(-24,1,15)],1,TAN)
    boat('wooden_capstan','船首绞缆辘轳','03-02')
    for z in [-15,15]:box(0,0,z,7,23,5,WOOD,OAK)
    tube((0,17,-22),(0,17,22),5,OAK,n=10)
    for z in range(-10,11,3):tube((0,17,z),(0,17,z+2.6),6,STRAW,n=10)
    for angle in (0,pi/3,2*pi/3):
        dx,dy=16*cos(angle),16*sin(angle)
        tube((-dx,17-dy,21),(dx,17+dy,21),1.4,WOOD)

def transport():
    def carriage(k,t,p):new(k,t,p,'车辆')
    carriage('slatted_wagon','敞栏牛车','04-06')
    for z in (-31,31):
        wheel(0,29,z,27,16)
    tube((0,29,-36),(0,29,36),3,WOOD)
    for z in (-21,21):
        box(56,31,z,210,5,4,WOOD)
        for x in range(-48,49,24):box(x,37,z,3,30,3,WOOD)
        for y in [48,57,65]:box(0,y,z,106,3,4,OAK,TAN)
    box(0,36,0,103,4,49,CLAY,TAN)
    box(148,34,0,6,4,59,WOOD)
    carriage('covered_wagon','篷车','05-06')
    tube((0,24,-35),(0,24,35),3,WOOD)
    for z in [-28,28]:wheel(0,24,z,22)
    box(0,27,0,94,5,48,OAK)
    for z in [-18,18]:box(52,27,z,181,4,4,WOOD)
    canopy(-5,32,48,81,54)
    box(-45,32,0,2,32,40,TAN)
    carriage('curtained_litter','垂帘肩舆','01-08')
    box(0,0,0,51,5,44,RUSSET)
    box(0,5,0,45,18,41,INDIGO)
    for z in [-22,22]:
        box(0,12,z,200,4,4,WOOD)
        for x in [-21,21]:
            box(x,5,z,3,67,3,RUSSET)
            box(x/1.5,23,z,12,43,1,JADE)
        box(0,57,z,39,12,2,JASPER)
    for x in [-21,21]:box(x,20,0,1,46,42,INDIGO)
    for y,w,c in [(64,59,LACQUER),(67,56,INK),(70,45,INDIGO),(73,35,SLATE)]:
        box(0,y,0,w,3,w-7,c)
    lathe(0,76,0,[(0,8,GOLD),(4,3,WOOD),(8,2,GOLD)],8)
    carriage('open_litter','竹坐轿','03-04')
    furniture(0,0,0,31,14,28)
    for z in [-16,16]:
        box(0,4,z,157,3,3,GOLD)
        path([(-14,9,z),(-17,39,z),(13,32,z),(13,11,z)],1.4,OAK)
    for i in range(9):box(-14-i*.4,13+i*3,0,2,2.6,31,TAN)


def beasts():
    # Side planes on both faces of the cutout. A narrow darker return runs
    # around the contour. Legs are layered in front of / behind the belly.
    def animal(k,t,p):new(k,t,p,'动物')
    def body(points,c,depth=7,edge=None):
        card.profile(points,c,depth,edge or c)
    def ink(pts,col,offset):
        for z in [offset+.15,-offset]:
            card.add(pts,col,z,.15,col)
    def eye(x,y,z,r=1):
        ink(oval(x,y,r*1.25,r*.96),INK,z)
        ink(oval(x+.25*r,y+.24*r,r*.38,r*.38),PAPER,z+.22)
    def hoof(x,y,z,w=4):
        card.add([(x-w*.53,y),(x+w*.73,y),(x+w*.26,y+3.2),(x-w*.36,y+3.2)],INK,z+1.8,3.6,INK)
    def feet(x,y,width,stride,col,back=False):
        for s in [-1,1]:
            z=s*width
            at=x+(stride*s)
            knee=x+(-3 if back else 2)+s*stride*.54
            tube((x,y,z),(knee,y*.53,z),4.4,col,2.2)
            tube((knee,y*.55,z),(at,2,z),2.15,col,1.4)
            hoof(at,0,z)
    def horns(x,y):
        for s in [-1,1]:
            a=(x,y,s*3)
            b=(x-4,y+2,s*8)
            tube(a,b,1.8,STRAW,1.4)
            tube(b,(x-5,y+7,s*11),1.5,ASH,.1)
    def ox_head(x,y):
        body([(x-7,y-1),(x-2,y+6),(x+5,y+4),(x+12,y-4),
              (x+11,y-9),(x+4,y-10),(x-3,y-6)],WOOD,10,OAK)
        ink(oval(x+8,y-6,4.7,3,-.3),TAN,5)
        ink(oval(x+10,y-5.5,.9,.6),INK,5.3)
        ink([(x-2,y+1),(x-10,y+2),(x-8,y-2),(x-3,y-3)],INK,5)
        eye(x+3,y,5)
        horns(x,y+4)
    animal('standing_ox','田头黄牛','01-06')
    body([(-29,38),(-21,45),(4,43),(17,48),(30,43),(40,46),(40,34),
          (25,25),(18,24),(5,21),(-12,22),(-22,18),(-28,24)],OAK,15,WOOD)
    ink(oval(-4,28,17,5),TAN,7.5)
    feet(-22,32,6,4,WOOD,True)
    feet(21,32,6,-2,WOOD)
    ox_head(40,41)
    path([(-24,40,0),(-30,32,0),(-34,17,0)],1.4,WOOD)
    body([(-34,21),(-37,14),(-35,9),(-31,16)],INK,3)
    animal('resting_calf','卧犊','01-06')
    body([(-22,4),(-23,14),(-20,21),(-10,24),(6,23),(22,29),
          (26,17),(21,4),(17,0),(-14,0)],TAN,16,OAK)
    for s in [-1,1]:
        z=s*7
        tube((-15,12,z),(-5,4,z),5,OAK,3)
        tube((-6,3,z),(-18,2,z),2,TAN,1.8)
        tube((13,9,z),(16,2,z),4,OAK,2)
        tube((16,2,z),(28,2,z),2,TAN,1.3)
        hoof(28,0,z)
    ox_head(24,24)
    def tack(x,y):
        ink([(x-14,y),(x+12,y),(x+10,y-13),(x-12,y-14)],RUSSET,7.2)
        ink([(x-13,y-1),(x+11,y-1),(x+9,y-10),(x-11,y-11)],INDIGO,7.45)
        ink([(x-8,y+3),(x+7,y+3),(x+10,y+7),(x+11,y),(x-11,y-1),(x-11,y+6)],WOOD,7.67)
        for z in [-8,8]:
            tube((x,y+2,z),(x+1,y-21,z),.62,GOLD)
            tube((x-2,y-21,z),(x+4,y-21,z),.58,INK)
        box(x,y-2,0,21,5,15,WOOD,TAN)
    def equine_head(x,y,c,long_ear=0):
        body([(x-6,y-1),(x-3,y+7),(x+5,y+5),(x+14,y-6),
              (x+13,y-10),(x+8,y-11),(x+2,y-6),(x-4,y-5)],c,8)
        for s in [-1,1]:
            z=s*2
            tube((x,y+4,z),(x-3+s*2,y+12+long_ear,z*2),1.9,c,.52)
            tube((x-1,y+5,z*2.2),(x+3,y-7,z*2.2),.7,RUSSET)
            tube((x+7,y-10,z*2.2),(x+12,y-4,z*2.2),.87,RUSSET)
            path([(x+10,y-7,z*2.2),(x-3,y-14,z*3),(x-22,y-7,z*4)],.51,WOOD)
        ink(oval(x+12,y-6.8,.9,.7),INK,4)
        eye(x+4,y+1,4)
    animal('load_donkey','驮炭长耳驴','01-01')
    body([(-23,31),(-19,38),(9,37),(17,40),(28,49),(30,44),(23,27),
          (14,20),(-12,18),(-18,16),(-22,20)],SLATE,12,INDIGO)
    body([(12,39),(15,44),(27,52),(29,49),(16,38)],INK,5)
    equine_head(29,46,SLATE,6)
    feet(-16,26,5,-4,SLATE,True)
    feet(15,26,5,5,SLATE)
    path([(-20,34,0),(-26,24,0),(-28,10,0)],1,INK)
    for z in [-10,10]:
        basket(-3,25,z,12,17,False)
        for i in [-7,0,7]:
            tube((i-4,39,z),(i,48-i%3,z+1),3.5,INK,2.5)
    for x in [-10,5]:path([(x,27,-20),(x,47,0),(x,27,20)],.8,TAN)
    animal('draft_mule','套轭骡','02-02')
    body([(-24,37),(-19,45),(11,44),(29,51),(39,52),(27,31),(15,24),(-18,23),(-23,28)],ASH,14,WOOD)
    body([(9,44),(22,52),(37,55),(32,50),(18,44)],INK,6)
    feet(-18,32,5,-6,WOOD,True)
    feet(19,32,5,4,WOOD)
    equine_head(37,50,ASH,4)
    for z in [-8,8]:
        tube((11,48,z),(26,26,z),2,WOOD)
        tube((19,35,z),(-29,28,z),1.15,GOLD)
    tube((11,48,-10),(11,48,10),2,WOOD)
    body([(-21,42),(-27,38),(-28,17),(-33,8),(-25,10),(-23,29)],INK,4)
    animal('bridled_horse','桥头鞍马','03-04')
    body([(-30,39),(-24,51),(-15,53),(2,49),(16,53),(25,68),(34,73),(39,65),
          (32,49),(28,34),(20,27),(-8,26),(-21,22),(-28,29)],PAPER,14,STONE)
    body([(9,52),(19,64),(17,59),(26,73),(34,75),(29,66),(18,52)],INDIGO,7)
    feet(-20,36,6,-5,ASH,True)
    feet(21,36,6,7,ASH)
    equine_head(35,68,PAPER)
    tack(-2,50)
    body([(-23,49),(-34,47),(-39,32),(-49,18),(-42,21),(-42,15),
          (-32,25),(-28,39),(-24,44)],INDIGO,6)
    animal('grazing_pony','低头歇马','04-04')
    body([(-24,35),(-19,44),(-9,46),(6,44),(20,47),(31,42),(43,15),(36,12),
          (19,28),(4,23),(-11,24),(-20,19),(-23,29)],RUSSET,14,WOOD)
    body([(11,45),(23,51),(32,43),(39,26),(32,36),(30,35),(25,43)],INK,6)
    feet(-17,30,6,-3,WOOD,True)
    feet(19,33,6,3,WOOD)
    body([(35,18),(44,21),(46,13),(43,1),(37,2),(37,10)],CLAY,8)
    body([(40,16),(47,23),(50,25),(48,19),(44,16)],RUSSET,5)
    eye(42,14,4,.9)
    ink(oval(42,4,1,.8),INK,4)
    body([(-22,40),(-27,36),(-28,16),(-31,8),(-24,12),(-23,31)],INK,5)
    animal('caravan_camel','双峰驼','05-05')
    body([(-34,46),(-33,59),(-24,65),(-20,77),(-14,81),(-5,66),
          (2,67),(10,80),(16,77),(25,61),(39,57),(44,66),(47,82),(55,80),
          (54,58),(50,47),(35,41),(24,42),(6,34),(-12,35),(-28,30)],TAN,17,OAK)
    feet(-25,44,7,-8,OAK,True)
    feet(25,45,7,7,OAK)
    body([(46,78),(45,89),(53,87),(64,84),(66,78),(60,76),(53,77),(51,72)],OAK,9)
    eye(54,83,4.5)
    ink(oval(63,81,1,.7),INK,4.5)
    body([(-30,56),(-38,48),(-36,25),(-30,22),(-34,39)],WOOD,4)
    ink([(30,51),(46,46),(41,37),(34,40),(33,36)],WOOD,8.5)
    for z in [-10,10]:
        box(-6,41,z,37,25,11,CLAY,STRAW)
        for x in [-17,4]:box(x,41,z,2,26,12,WOOD)
        box(-6,50,z,38,2,12,WOOD)
    animal('alley_hog','巷口肥猪','04-08')
    body([(-19,15),(-14,23),(-3,25),(11,23),(23,14),(26,14),(25,8),
          (13,7),(8,5),(-9,6),(-17,9)],SLATE,14,INDIGO)
    for z in [-4,4]:
        for x in [12,-13]:
            tube((x,10,z),(x+z*.6,2,z),2.7,SLATE,1.5)
            hoof(x+z*.6,0,z,3.5)
    ink([(9,22),(16,24),(15,16),(12,14)],INDIGO,7.2)
    eye(18,14,7,.76)
    box(25,8,0,2,6,8,ASH)
    path([(-17,17,0),(-22,20,0),(-21,24,0),(-18,22,0),(-22,20,0),(-25,21,0)],.7,INDIGO)
    animal('courtyard_bird','巢边小雀','01-04')
    body(oval(0,5,5,3,.36),TAN,3)
    body(oval(3,8,2.6,2.4),WOOD,3.4)
    eye(4,8,1.7,.49)
    body([(5,8.4),(8,7.6),(5,7)],GOLD,1)
    body([(-2,5),(-10,4),(-9,2),(-3,3)],INK,1.9)
    ink([(-6,4),(-2,7),(1,6),(0,4)],WOOD,1.72)
    for x in [-1,1]:path([(x,4,0),(x,0,0),(x+1,0,0)],.2,WOOD)
    animal('river_swallow','掠水燕','02-04')
    body([(-8,3),(-2,6),(4,6),(6,4),(0,2),(-9,0),(-4,3)],INDIGO,2.4)
    body([(5,5),(8,4),(5,4)],GOLD,.8)
    ink(oval(1,3.8,2.7,.76),PAPER,1.2)
    eye(4,5,1.2,.4)
    for s in [-1,1]:
        panel([(-3,5,0),(2,5,0),(-2,10,s*5),(-8,14,s*9),(-5,9,s*5)],INDIGO)
        panel([(-3,5,0),(-4,6,s*4),(-8,14,s*9),(-5,9,s*5)],SLATE)

def botanical():
    def plant(k,t,p):new(k,t,p,'植物')
    def blade(origin,angle,length,lift,width,a,b,arch=0):
        # Scored midrib with two differently inked folded faces.
        x,y,z=origin
        def pt(t,w,dy):
            return (x+length*t*cos(angle)-w*sin(angle),y+t*lift+dy+arch*4*t*(1-t),
                    z+length*t*sin(angle)+w*cos(angle))
        stem=pt(0,0,0)
        tip=pt(1,0,0)
        fold=pt(.45,0,width*.44)
        for s,col in [(-1,a),(1,b)]:
            edge=pt(.4,s*width,0)
            panel([stem,edge,fold],col)
            panel([fold,edge,tip],col)
    plant('market_greens','田畦青菜','01-06')
    for j in range(3):
        for i in range(7):
            blade((0,j*1.4,0),i*tau/7+j,14-j*4,7+j*3,4-j*.6,(PINE,MOSS,SAGE)[j],
                  (MOSS,SAGE,CELADON)[j],j)
    plant('leaf_onion','畦边青葱','01-06')
    for i in range(5):
        x=i*5-10
        tube((x,0,0),(x,6,0),1.8,CELADON,1.3)
        for j in range(3):
            tube((x,5,0),(x+3*cos(j*2),15+(i+j)%4*3,5*sin(j*2)),1,MOSS if j%2 else SAGE,.13)
    plant('reed_tips','水岸芦苇','01-02')
    for i in range(11):
        x=i*4-20
        z=5*sin(i*2)
        v=sin(i*1.6)
        y=22+cos(i*3.8)*9
        tube((x,0,z),(x+6*v,y,z),.64,MOSS,.37)
        for j in range(3):
            blade((x+v*j*1.4,y*j*.23,z),j*2+i,15,8,1.51,SAGE,MOSS,3)
        if i%2:
            for j in range(4):
                blade((x+6*v,y-4+j*1.6,z),j*2.2,3.3,8,1.22,STRAW,GOLD)
    plant('river_rush','河滩莎草','02-03')
    for k in range(4):
        for i in range(13):
            blade((8*k-12,0,k%2*6),i*tau/13,6+5*sin(i),12+cos(i+k)*6,1,SAGE,PINE,3)
    plant('willow_switch','新发柳条','05-02')
    tube((0,0,0),(-3,44,0),2.8,WOOD,1.5)
    for x,y,z in [(-16,53,3),(21,65,-2),(-7,70,0),(12,47,4)]:
        tube((-2,32,0),(x,y,z),1.6,OAK,.58)
        for i in range(3):
            h=y-4*i
            u=x*.9-i*.1*x
            tube((u,h,z),(u-3,h-19,z),.46,MOSS,.22)
            for j in range(6):
                blade((u-j*.45,h-j*2.7,z),i+j*pi,6,-8,1.3,SAGE,MOSS,1)
    plant('yard_bamboo','院角修竹','04-07')
    for k in range(5):
        x,z=k*6-12,sin(k*4)*6
        lean=(k-2)*.92
        for i in range(6+k%3):
            a=(x+lean*i,15*i,z)
            b=(a[0]+lean,a[1]+15,z)
            tube(a,b,1.58,MOSS,1.41)
            tube(a,(a[0],a[1]+1,z),1.77,SAGE)
            if i>2:
                end=(a[0]+(-1)**i*17,a[1]+15,a[2]+5*cos(i))
                tube(a,end,.74,MOSS,.46)
                for j in range(5):
                    blade(end,j*1.24,13,-9+6*cos(j),1.8,MOSS,PINE,4)
    plant('nesting_elm','鹊巢枯榆','01-04')
    for branch in [
        [(0,0,0),(-5,41,0),(-2,72,4),(20,100,4),(25,124,0),(39,147,0)],
        [(-4,48,1),(-29,70,3),(-49,74,2),(-73,93,0)],
        [(-3,69,3),(-17,96,2),(-13,126,0),(-36,149,0)],
        [(15,96,5),(46,103,9),(73,123,0)],
        [(-27,67,4),(-38,96,8),(-54,118,0)]]:
        for i,(a,b) in enumerate(zip(branch,branch[1:])):
            r=(len(branch)-i-1)*1.7
            tube(a,b,r,WOOD,max(.55,r-1.4))
            for j in range(3):
                if b[1]<74:continue
                u=b[0]+(-1)**j*(6+i*2)
                v=b[1]+16+j*4
                z=b[2]+(j-1)*11
                tube(b,(u,v,z),1.2,WOOD,.43)
                tube((u,v,z),(u+7,v+8,z),.65,WOOD,.2)
    lathe(33,101,7,[(0,7,WOOD),(7,16,INK),(13,18,WOOD),(14,14,INK),(6,6,INK)],8)
    for i in range(9):
        a=i*tau/9
        tube((33+22*cos(a),109,7+22*sin(a)),(33+18*cos(a+1.8),114,7+18*sin(a+1.8)),.91,OAK,n=4)
    plant('blossom_branch','春花枝','01-08')
    for k in range(6):
        x=13*sin(k*4)
        z=7*cos(k*4)
        y=21+13*sin(k)
        tube((0,0,0),(x,y,z),1,WOOD,.5)
        for j in range(4):
            blade((x*.6,y*.6,z*.6),j*1.6,7,4,2,SAGE,MOSS)
        for i in range(5):
            blade((x,y,z),i*tau/5,6,2,2.5,'e4ae85',PAPER)
        tube((x,y,z),(x,y+3,z),1.22,GOLD)
    plant('old_stump','河岸老树根','02-01')
    lathe(0,0,0,[(0,19,(WOOD,OAK,INK)),(12,13,(OAK,WOOD)),(26,11,WOOD),(26,9,TAN),(26,6,STRAW)],9)
    for i in range(7):tube((8*cos(i),10,8*sin(i)),(29*cos(i),1,29*sin(i)),4,WOOD,1)
    for i in [-1,1]:
        tube((5*i,15,0),(17*i,34,0),2.2,WOOD,.42)
        for k in range(5):blade((17*i,34,0),k*1.3,9,4+cos(k)*3,2.5,MOSS,SAGE)
    plant('straw_rick','场院草垛','01-04')
    lathe(0,0,0,[(0,29,(GOLD,TAN,STRAW)),(32,33,(TAN,GOLD)),(54,15,(STRAW,TAN)),(62,4,OAK)],14)
    for y,r in [(17,31),(34,32),(56,13)]:hoop(0,y,0,r,1.25,OAK,14)
    for i in range(14):
        a=i*tau/14
        tube((.4*cos(a),66,.4*sin(a)),(33*cos(a),32,33*sin(a)),.83,GOLD)


def roof(y,w,d,h,reed=False):
    # An extruded ridge and swaying verge boards bracket two shallow concave
    # slopes. Unit strips share an edge, keeping the underside closed.
    cols=round(w/7)
    for side in [-1,1]:
        def row(i):
            u=i*2/cols-1
            tip=abs(u)**4
            return [(u*w/2,y+h+tip*2,0),
                    (u*(w+4)/2,y+h*.37+tip*3,d*.28*side),
                    (u*(w+8)/2,y+tip*7,d*.5*side)]
        for i in range(cols):
            a,b=row(i),row(i+1)
            for j in (0,1):
                col=(TAN,STRAW,GOLD) if reed else (SLATE,INDIGO,SLATE)
                panel([a[j],a[j+1],b[j+1],b[j]],col[i%3])
            path(a,1.02,GOLD if reed else BLUE)
            tube(a[2],b[2],2.25,OAK if reed else INK)
        path(row(cols),1.3,GOLD if reed else BLUE)
    c=WOOD if reed else INDIGO
    path([(-w*.53,y+h+8,0),(-w*.49,y+h+2,0),(0,y+h,0),(w*.49,y+h+2,0),(w*.53,y+h+8,0)],3.1,c)

def colonnade(w,d,h,col=WOOD):
    for s in [-1,1]:
        x,z=w*s/2,d*s/2
        for u in [-w/2,w/2]:
            lathe(u,0,z,[(0,7,ASH),(5,7,STONE),(8,5,WOOD)],8)
            tube((u,8,z),(u,h-4,z),3.7,col,3.2,8)
            box(u,h-12,z,11,4,11,OAK)
            box(u,h-8,z,22,4,6,col)
            box(u,h-4,z,8,4,21,WOOD)
        box(x,h-2,0,6,4,d+13,WOOD)
        box(0,h,z,w+17,4,6,OAK)
        box(0,h-16,z,w,4,5,col)

def lattice(x,y,z,w,h):
    box(x,y,z,w,h,2,WOOD)
    box(x,y+3,z+1,w-5,h-6,1.5,ASH)
    for j in range(1,7):box(x-w/2+w*j/7,y+2,z+2,1.3,h-4,1.2,WOOD)
    for j in range(1,5):box(x,y+h*j/5,z+2,w,1.2,1.5,WOOD)

def architecture():
    def unit(k,t,p):new(k,t,p,'建筑店铺')
    unit('tea_bay','敞廊茶棚','02-01')
    colonnade(134,67,93)
    roof(96,157,109,26,True)
    box(0,4,-33,132,73,3,TAN)
    furniture(-28,0,1,55,32,40)
    for z in [-26,28]:furniture(-28,0,z,54,17,12)
    vessel(-28,32,0,6,14,INDIGO,'ewer')
    for x in [-42,-14]:vessel(x,32,5,4.2,4,CELADON,'bowl')
    for z in [-14,13]:vessel(42,0,z,13,32,CLAY,'jar')
    unit('mat_warehouse','板门货栈','02-02')
    colonnade(173,83,106)
    box(0,0,0,172,106,81,TAN)
    roof(108,196,123,35)
    for x in range(-36,40,8):box(x,2,42,7.6,80,4,OAK if x<0 else WOOD)
    for s in [-1,1]:
        lattice(s*63,39,41,32,37)
        box(s*40,0,44,6,86,6,WOOD)
    for y in [13,62,80]:box(0,y,45,82,4,3,INK)
    unit('yard_cottage','场院茅舍','01-04')
    box(0,0,0,132,79,70,STRAW)
    colonnade(130,70,81)
    roof(83,162,113,34,True)
    box(-24,0,37,41,64,3,INK)
    box(-35,0,39,20,64,2,WOOD)
    for y in [13,48]:box(-35,y,40,20,3,3,OAK)
    lattice(29,26,36,41,30)
    unit('garden_gate','覆瓦院门','04-07')
    colonnade(82,24,98,RUSSET)
    roof(101,111,65,23)
    for x in [-19,19]:
        box(x,0,0,37,85,5,WOOD)
        box(x,4,3,33,74,2,RUSSET)
        tube((x*.36,37,3),(x*.36,37,6),4,GOLD,n=8)
        handle(x*.36,33,6,3,5,INK,.81)
        tube((x*.36-3,33,6),(x*.36+3,33,6),.86,INK)
    box(0,0,0,79,5,21,ASH,STONE)
    unit('inspection_bay','验货廊房','05-06')
    colonnade(142,72,102)
    roof(105,164,111,31)
    box(0,0,-36,141,100,3,STRAW)
    for x in [-48,0,48]:lattice(x,31,-34,41,44)
    box(-28,0,32,79,38,22,WOOD)
    box(-28,38,32,84,3,25,OAK,TAN)
    for x in [-52,-29,-6]:box(x,4,43,20,29,2,CLAY)
    for z in [-12,22]:basket(41,0,z,16,28,False)
    unit('water_porch','临河木廊','02-03')
    for x in [-56,0,56]:
        for z in [-31,31]:tube((x,0,z),(x,38,z),4,WOOD)
    box(0,32,0,124,7,73,WOOD,TAN)
    for z in [-32,32]:
        for x in range(-56,57,14):box(x,39,z,3,29,3,WOOD)
        box(0,64,z,117,4,4,OAK)
    for i in range(5):box(-66-i*9,0,0,9,35-i*7,48,WOOD,TAN)
    unit('silk_front','匹帛铺面','06-02')
    colonnade(120,55,94)
    roof(98,142,89,23)
    box(0,0,-27,117,90,3,WOOD)
    tube((-55,74,6),(55,74,6),1.6,GOLD)
    for i,c in enumerate((RUSSET,JADE,INDIGO,STRAW)):
        x=-39+i*26
        box(x,18+i*3,6,22,56-i*3,1.5,c)
        tube((x-11,18+i*3,6),(x+11,18+i*3,6),2.4,c)
        for y in [67,70]:box(x,y,6,22,1,2,GOLD)
    furniture(0,0,31,95,33,24)
    for i,c in enumerate((INDIGO,JADE,RUSSET)):tube((-43,37,23+i*8),(-5,37,23+i*8),4,c)
    unit('wine_arch','酒肆欢门','04-01')
    colonnade(112,18,131,RUSSET)
    for s in [-1,1]:
        x=56*s
        tube((x,121,0),(x,157,0),2.4,WOOD)
        box(x,137,0,29,5,5,RUSSET)
        lantern(x*1.25,88,0,10,32)
        tube((x*1.25,118,0),(x*1.25,137,0),.92,WOOD)
        for i in [-1,1]:tube((x,155,0),(x+14*i,139,0),2.8,GOLD)
    for y,c in [(102,JASPER),(110,GOLD),(118,LACQUER)]:
        path([(-55,y+12,14),(-32,y,14),(0,y+17,14),(32,y,14),(55,y+12,14)],3.4,c)
    box(0,133,0,88,7,10,WOOD)
    roof(139,81,53,17)

if __name__=='__main__':
    produce('table',wharf)
    produce('home',furnishings)
    produce('fields',agriculture)
    produce('market',market)
    produce('road',roadside)
    produce('boats',river)
    produce('transport',transport)
    produce('animals',beasts)
    produce('flora',botanical)
    produce('buildings',architecture)
    catalog()
