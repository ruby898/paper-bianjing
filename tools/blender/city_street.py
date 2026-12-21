"""Blender source for the painted end of the scroll, 810..5400 px.
All measurements in game units. +Z is the shop front. Keep sign sockets and
moving parts in the same leaf as the structure that carries them.
"""
import sys
from math import cos, sin, pi, tau
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from card_lib import Card, group, export_glb, verify_glb
from gesture_card import GestureCard
from market_mansion_west import add_person, add_spoked_wheel
from paper_beast import beast
from paper_citizen import draw_body, sleeve

OUT = ROOT / 'public/scenes/06-city-street/street.glb'
wood, umber, oak, edge = '854e30', '523729', 'b0804e', 'dbb679'
tile, slate, dark = '566061', '42494b', '352d2a'
paper, plaster, tan = 'efe1bf', 'd7be91', 'b89c75'
red, rust, jade, gold = 'a8422c', '7d3326', '436c65', 'dda84e'
blue, ochre, sage = '43566a', 'b07a3e', '65795d'


def block(c, x, y, z, w, h, d, ink=wood, cap=None):
    a,b = x-w/2,x+w/2
    f,g = z-d/2,z+d/2
    base = [(a,y,f),(a,y,g),(b,y,g),(b,y,f)]
    top = [(u,y+h,v) for u,_,v in base]
    c.panel(base[::-1],ink)
    c.panel(top,cap or ink)
    for i in range(4):
        c.panel([base[i-1],base[i],top[i],top[i-1]],ink)


def rod(c, a, b, r, ink=wood, end=None, n=5):
    a,b = Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    rings=[[tuple(p+w*(u*cos(tau*i/n)+v*sin(tau*i/n))) for i in range(n)]
           for p,w in ((a,r),(b,r if end is None else end))]
    lo,hi=rings
    c.panel(lo[::-1],ink)
    c.panel(hi,ink)
    for i in range(n):
        c.panel([lo[i-1],lo[i],hi[i],hi[i-1]],ink)


def vessel(c,x,y,z,r,h,ink,lip=oak):
    last=None
    for t,k,col in [(0,.56,ink),(.15,.78,ink),(.68,1,ink),(.87,.64,ink),(.92,.57,lip),(1,.62,lip)]:
        row=[(x+r*k*cos(i*pi/5),y+t*h,z+r*k*sin(i*pi/5)) for i in range(10)]
        if last:
            for j in range(10):
                c.panel([last[j-1],row[j-1],row[j],last[j]],col)
        last=row
    c.panel(last,dark)


class Leaf(GestureCard):
    def __init__(self,name):
        super().__init__()
        self.name=name
        self.signs=[]

    def sign(self,text,x,y,z,w,h,ink=umber,cloth=paper,tilt=0):
        start=len(self.vertices)
        block(self,x,y-h/2,z,w+.046,h+.046,.048,ink)
        block(self,x,y-h/2,z+.026,w,h,.01,cloth)
        # Rotate both layers of card and their lettering around the same centre.
        if tilt:
            for i in range(start,len(self.vertices)):
                u,v,t=self.vertices[i]
                self.vertices[i]=(u,-z+(v+z)*cos(tilt)-(t-y)*sin(tilt),
                                  y+(v+z)*sin(tilt)+(t-y)*cos(tilt))
        self.signs.append((text,x,y,z,w,h,ink,cloth,tilt))

    def finish(self):
        root=group(self.name)
        body=self.export(self.name+'_leaf')
        body.parent=root
        body['hinge']=True
        body['foldAngle']=pi/2
        body['flatHeight']=.065
        body['wobble']=.15
        for i,(text,x,y,z,w,h,ink,cloth,tilt) in enumerate(self.signs):
            socket=group(self.name+'_ink_'+str(i))
            socket.parent=body
            socket.location=(x,-z-.033*cos(tilt),y-.033*sin(tilt))
            socket.rotation_euler.x=tilt
            socket['inscription']=text
            socket['width']=w
            socket['height']=h
            socket['ink']=ink
            socket['cloth']=cloth
        return body


def roof(c,x,z,w,d,y,rise):
    # Two folds in each slope, with an upswept hip at each end.
    hw,hd=w/2,d/2
    ridge=max(hw*.30,hw-hd*.61)

    def point(t,u,side):
        half=ridge+(hw-ridge)*t
        lift=.14*max(0,abs(u)*4-3)**2*t
        return x+u*half,y+rise*(1-t)**1.44+lift,z+side*hd*t

    for side in (-1,1):
        n=max(8,int(w/.126))
        for i in range(n):
            u,v=2*i/n-1,2*(i+1)/n-1
            for l,h in ((0,.54),(.54,1)):
                a,b,e,f=point(l,u,side),point(l,v,side),point(h,v,side),point(h,u,side)
                c.panel([a,b,e,f],tile if i%4 else '505859')
                rod(c,a,f,.013,slate,n=4)
            a,b=point(1,u,side),point(1,v,side)
            c.panel([a,b,(b[0],b[1]-.07,b[2]),(a[0],a[1]-.07,a[2])],slate)
            rod(c,(a[0],a[1]-.064,a[2]),(b[0],b[1]-.064,b[2]),.012,oak,n=4)
        for sign in (-1,1):
            a,b,v=point(0,sign,side),point(.54,sign,side),point(1,sign,side)
            foot=(x+sign*hw,y,z)
            c.panel([a,b,foot],slate)
            c.panel([b,v,foot],tile)
            rod(c,a,b,.04,slate)
            rod(c,b,v,.04,slate)
            rod(c,v,(v[0]+sign*.045,v[1]+.115,v[2]),.043,slate,.018)
            c.panel([a,foot,(x+sign*ridge,y-.022,z)],slate)
    block(c,x,y+rise-.018,z,ridge*2+.2,.082,.104,slate,tile)
    for s in (-1,1):
        rod(c,(x+s*ridge,y+rise,z),(x+s*(ridge+.143),y+rise+.134,z),.058,tile,.036)


def brackets(c,x,y,z,paint):
    for i in range(3):
        block(c,x,y+.054*i,z+.051*i,.12+.097*i,.054,.15+.079*i,paint if i!=1 else oak)
    for sign in (-1,1):
        rod(c,(x,y,z),(x+sign*.174,y+.155,z+.13),.025,paint,n=4)


def lattice(c,x,y,z,w,h):
    block(c,x,y,z,w,h,.058,umber)
    block(c,x,y+.04,z+.032,w-.077,h-.08,.014,tan)
    n=max(4,round(w/.094))
    for i in range(n+1):
        block(c,x-w/2+i*w/n,y,z+.058,.022,h,.033,wood)
    for f in (.22,.70,.83):
        block(c,x,y+f*h,z+.064,w,.021,.034,wood)


def house(c,w,d,bays,upper=False,paint=wood,shut=False):
    # Shops have a deep shaded sales floor and a narrow outer gallery.
    h=1.33 if upper else 1.18
    block(c,0,0,0,w+.13,.092,d+.16,slate,tan)
    block(c,0,.092,-d*.49,w,h-.092,.066,plaster)
    block(c,0,.092,-d*.44,w-.22,h-.15,.026,'91704e')
    for s in (-1,1):
        block(c,s*(w/2-.026),.092,-.18,.062,h-.095,d-.36,plaster)
        block(c,s*w/2,.11,0,.075,.12,d,umber)
        for z in (-d*.49,0,d*.49):
            block(c,s*w/2,.085,z,.077,h,.077,paint)
    for i in range(bays+1):
        x=w*(i/bays-.5)
        block(c,x,.082,d/2,.093,h-.08,.091,paint)
        block(c,x,.065,d/2,.133,.119,.133,slate)
        brackets(c,x,h-.229,d*.5,paint)
        if i<bays and (shut or i in (0,bays-1) and bays>3):
            lattice(c,x+w/bays*.5,.138,d/2-.23,w/bays-.066,h-.354)
    block(c,0,h-.158,d/2,w+.22,.14,.116,paint,oak)
    block(c,0,h-.085,d/2+.063,w+.24,.033,.027,edge)
    if upper:
        block(c,0,h-.05,0,w+.44,.121,d+.52,umber,oak)
        block(c,0,h-.044,d/2+.262,w+.5,.057,.051,red)
        block(c,0,h+.07,-.34,w,1.14,d-.68,plaster)
        for i in range(bays):
            x=w*((i+.5)/bays-.5)
            lattice(c,x,h+.133,d/2-.667,w/bays-.06,.886)
        for i in range(bays+1):
            x=w*(i/bays-.5)
            block(c,x,h+.07,d/2+.09,.083,1.16,.082,paint)
            brackets(c,x,h+1.02,d/2+.094,paint)
        for s in (-1,1):
            block(c,s*w/2,h+.07,-d/2,.085,1.15,.09,paint)
            for ry in (.15,.4):
                block(c,s*w/2,h+ry,d/2-.2,.048,.042,.88,paint)
        for i in range(bays*6+1):
            block(c,w*(i/(bays*6)-.5),h+.062,d/2+.209,.027,.36,.03,paint)
        for ry in (.132,.344,.418):
            block(c,0,h+ry,d/2+.209,w+.12,.038,.052,paint,edge)
        block(c,0,h+1.1,d/2+.11,w+.32,.124,.13,paint)
        h+=1.25
    block(c,0,h-.047,0,w+.45,.08,d+.52,umber)
    roof(c,0,0,w+.7,d+.85,h+.05,.49+w*.05)


def lantern(c,x,y,z,diamond):
    # Local origin is the suspension point, shared by the shade and tassels.
    lamp=c.joint('lantern',(x,y,z))
    rod(lamp,(x,y,z),(x,y-.12,z),.009,umber)
    rings=[(-.105,.018),(-.28,.134),(-.455,.02)] if diamond else [
        (-.114,.052),(-.165,.104),(-.27,.126),(-.369,.098),(-.41,.051)]
    for (h,r),(hh,rr) in zip(rings,rings[1:]):
        rod(lamp,(x,y+h,z),(x,y+hh,z),r,gold if diamond else 'df7040',rr,4 if diamond else 10)
        if not diamond:
            for j in range(8):
                a=pi*j/4
                rod(lamp,(x+r*cos(a),y+h,z+r*sin(a)),(x+rr*cos(a),y+hh,z+rr*sin(a)),.004,rust,n=3)
    low=y+rings[-1][0]
    rod(lamp,(x,low,z),(x,low-.035,z),.055,rust)
    for dx in (-.019,0,.019):
        rod(lamp,(x+dx,low-.029,z),(x+1.4*dx,low-.144,z),.01,red,.006)


def sunyang():
    c=Leaf('sunyang_hall')
    house(c,4.5,2.24,5,True,red)
    # Projecting bamboo festival arch, tied up in alternating silk rosettes.
    tips=[]
    for i in range(7):
        x=(i-3)*.646
        z=1.44+.48*(1-abs(i-3)/3)
        y=1.59+.105*abs(i-3)
        tips.append((x,y,z))
        if i in (0,2,4,6):
            block(c,x,0,z,.078,y,.078,rust)
            block(c,x,0,z,.147,.127,.147,tile)
        rod(c,(x,y,z),(x,1.395,1.14),.035,wood)
        rod(c,(x,y,z),(x,y+.566,z),.019,gold)
        for j in range(4):
            h=y+.088+j*.11
            rod(c,(x,h,z),(x,h+.146,z),.148-j*.021,(jade,red,ochre,jade)[j],.017,7)
        rod(c,(x,y+.54,z),(x,y+.67,z),.048,gold,.008)
    for a,b in zip(tips,tips[1:]):
        for j,col in enumerate((red,gold,jade,red)):
            rod(c,(a[0],a[1]+j*.038,a[2]),(b[0],b[1]+j*.038,b[2]),.025,col)
        for j in range(5):
            x,y,z=Vector(a).lerp(Vector(b),j*.2)
            rod(c,(x,y+.047,z+.025),(x,y+.047,z+.078),.061,(gold,red,jade)[j%3],.03,6)
        c.panel([a,b,(b[0],1.43,1.19),(a[0],1.43,1.19)],'c58258')
    for i in (1,2,4,5):
        lantern(c,*tips[i],i in (2,4))
    for side in (-1,1):
        x=side*1.94
        c.sign('正店' if side<0 else '香醪',x,.85,1.525,.31,.835,rust)
        for k in range(3):
            vessel(c,side*(.77+k*.305),.093,.64,.155,.48,umber,rust)
        for j in range(6):
            block(c,side*(.845+j*.176),.02,1.775,.035,.31,.043,rust)
        block(c,side*1.287,.301,1.775,.984,.036,.052,red)
    for x in (-.34,.34):
        rod(c,(x,1.627,1.84),(x,1.486,1.937),.013,oak)
    c.sign('孫羊正店',0,1.355,1.944,.817,.23,gold,umber)
    for x in (-1.32,.86):
        block(c,x,1.4,.876,.453,.218,.27,wood)
        vessel(c,x,1.618,.91,.048,.113,jade)
        for s in (-1,1):
            add_person(c,x+s*.315,1.397,.92,yaw=pi if s>0 else 0,pose='sit',
                       coat=blue if s<0 else ochre,gesture='speak')
            block(c,x+s*.315,1.4,.92,.141,.19,.15,umber)
    add_person(c,.37,.095,.94,yaw=-1.8,coat=jade,gesture='offer')
    c.finish()


def desk(c,x,z,w,y=.092):
    for s in (-1,1):
        for t in (-1,1):
            block(c,x+s*(w/2-.056),y,z+t*.119,.043,.291,.043,umber)
    block(c,x,y+.264,z,w,.046,.342,wood,oak)
    block(c,x,y+.128,z+.141,w-.036,.144,.026,wood)


def shops():
    c=Leaf('sunyang_wing')
    house(c,2.53,1.98,3)
    for i in range(9):
        x=(i-4)*.22
        block(c,x,.847,1.054,.217,.23 if i%2 else .275,.026,(rust,paper,jade)[i%3])
    c.sign('孫羊店',-.79,.7,1.18,.316,.861,blue)
    desk(c,.27,.67,1.21)
    for i in range(6):
        vessel(c,-.143+.166*i,.402,.683,.061,.135 if i%2 else .082,plaster if i%2 else jade)
    add_person(c,.305,.092,.373,yaw=-1.42,coat=rust,gesture='offer')
    c.finish()

    c=Leaf('wang_lodging')
    house(c,3.68,2.18,4,True,wood)
    for i in (-1,1):
        lattice(c,i*1.31,.121,1.042,.86,.97)
        lantern(c,i*.96,1.284,1.286,False)
        add_person(c,i*.46,1.397,.819,yaw=-1.6+i*.55,coat=ochre if i<0 else sage)
        block(c,i*.629,.094,.735,.4,.208,.33,umber,wood)
        for s in (-.112,.112):
            block(c,i*.629+s,.094,.735,.037,.218,.353,edge)
    c.sign('客邸',0,1.22,1.397,.584,.24,edge,umber)
    c.finish()

    c=Leaf('wang_post')
    for side in (-1,1):
        block(c,.19*side,0,0,.051,1.59,.075,wood)
        block(c,.19*side,0,0,.113,.172,.293,tile)
    c.sign('久住王員外家',0,.826,.014,.323,1.166)
    roof(c,0,0,.554,.263,1.6,.119)
    c.finish()

    c=Leaf('silk_shop')
    house(c,2.42,1.736,3)
    c.sign('羅錦匹帛鋪',.00,1.006,1.193,1.41,.248,edge,umber)
    desk(c,-.205,.702,1.57)
    for i,col in enumerate([jade,red,gold,blue,'986a6a',paper,sage]):
        x=-.857+i*.217
        rod(c,(x,.46,.55),(x,.46,.864),.083,col,n=9)
        rod(c,(x,.46,.86),(x,.46,.874),.033,edge)
        for y,h in ((.128,.664),(.37,.011),(.424,.01)):
            block(c,x,y,-.264,.179,h,.021,col if y==.128 else gold)
    add_person(c,.842,.092,.46,yaw=-1.98,coat=blue,gesture='speak')
    c.finish()

    c=Leaf('yang_shop')
    house(c,2.26,1.8,3,paint=rust)
    for y in (.4,1.035):
        rod(c,(.862,y,.908),(.862,y,1.347),.024,wood)
    c.sign('楊家應症',.862,.914,1.362,.25,1.18,rust)
    desk(c,-.132,.71,1.27)
    for i in range(5):
        vessel(c,-.6+i*.22,.402,.723,.083,.147,umber if i%2 else paper)
    add_person(c,-.15,.092,.418,yaw=-1.5,coat=sage)
    block(c,-.94,.094,1.424,.078,2.039,.079,red)
    block(c,-.94,1.19,1.424,.226,.937,.065,red,gold)
    for y in (1.24,2.025):
        block(c,-.94,y,1.462,.23,.027,.012,gold)
    c.finish()

    c=Leaf('liu_incense')
    house(c,2.92,2.28,3,paint=umber)
    for y in (.325,1.016):
        rod(c,(1.302,y,1.138),(1.302,y,1.862),.033,wood)
    c.sign('劉家上色沉檀揀香',1.302,1.013,1.889,.304,1.51,umber)
    for x in (-1.287,1.023):
        rod(c,(x,1.08,1.103),(x,.863,1.9),.022,oak)
    for i in range(12):
        x=-1.298+.195*i
        c.panel([(x,1.119,1.13),(x+.195,1.119,1.13),(x+.195,.883,1.93),(x,.883,1.93)],
                'cba96d' if i%2 else 'd7b981')
    rod(c,(-1.32,.874,1.92),(1.077,.874,1.92),.027,wood)
    desk(c,-.116,1.537,1.72)
    for i in range(6):
        x=-.79+i*.264
        vessel(c,x,.402,1.572,.096,.178,('9b5940','c99661','736049')[i%3])
        for j in range(5):
            rod(c,(x,.566,1.558),(x+(j-2)*.034,.701+.013*(j%3),1.57),.009,umber)
    add_person(c,-.28,.092,1.038,yaw=-1.86,coat=ochre,gesture='offer')
    c.finish()

    c=Leaf('pawn_canopy')
    house(c,2.22,1.41,3,shut=True)
    # Split bamboo mats lashed to rafters. Keep the outer bay open to the lane.
    for x in (-1.086,1.086):
        rod(c,(x,0,1.86),(x,1.148,1.86),.027,wood)
        for side in (-1,1):
            rod(c,(x,.86,1.86),(x+side*.16,1.112,1.86),.014,oak)
    for i in range(36):
        x=-1.188+i*.066
        col=[tan,'cfad76','dbbc83','d5b377'][i%4]
        c.panel([(x,1.236,.64),(x+.066,1.236,.64),(x+.066,1.122,1.96),(x,1.122,1.96)],col)
        rod(c,(x,1.239,.64),(x,1.125,1.96),.006,oak,n=4)
    for i in range(6):
        z=.71+i*.236
        block(c,0,1.238-(z-.64)*.086,z,2.398,.012,.016,wood)
    block(c,0,1.069,1.86,2.39,.052,.052,wood)
    desk(c,0,1.356,1.52,0)
    for x in (-.49,0,.48):
        block(c,x,.311,1.34,.247,.008,.172,paper)
        for k in range(3):
            block(c,x+.075-k*.033,.32,1.339,.009,.003,.102,umber)
    vessel(c,-.23,.312,1.37,.048,.093,jade)
    for i in range(4):
        rod(c,(-.23,.396,1.37),(-.266+i*.024,.51,1.38),.006,umber)
    # Two clerks, three seated visitors and four listeners on the short sides.
    for x,z,a,col,sit in [
        (-.31,1.016,-1.32,blue,False),(.29,1.018,-1.74,rust,False),
        (-.49,1.71,1.28,ochre,True),(-.04,1.73,1.62,jade,True),(.43,1.72,1.87,paper,True),
        (-.83,.998,-.42,red,False),(-.93,1.414,.1,sage,True),
        (.79,1.011,-2.64,ochre,False),(.937,1.391,-3.09,blue,True),
    ]:
        add_person(c,x,0,z,a,col,pose='sit' if sit else 'stand',gesture='speak' if x<0 else None)
        if sit:
            block(c,x,0,z,.184,.191,.183,wood,oak)
    c.finish()

    c=Leaf('courtyard_roof')
    house(c,2.75,1.941,3,shut=True)
    c.finish()


def south_corner():
    # A leaning frame at the edge of the shop, with a square white paper inset.
    c=Leaf('jie_board')
    angle=-.34
    def face(x,h,lift=0):
        return (x,h*cos(angle)-lift*sin(angle),.24+h*sin(angle)+lift*cos(angle))
    for x in (-.101,.439):
        rod(c,face(x,0),face(x,1.16),.022,wood,n=4)
        rod(c,(x,0,-.238),face(x,1.07),.019,umber,n=4)
    for h in (.07,.94,1.09):
        rod(c,face(-.126,h),face(.466,h),.02,oak,n=4)
    c.panel([face(x,h) for x,h in ((-.1,.079),(.44,.079),(.44,1.082),(-.1,1.082))],'b88851')
    c.sign('解',*face(.17,.779,.033),.314,.31,tilt=angle)
    # Tapered staves, three dark hoops and a recessed lid.
    for j in range(14):
        def stave(i,h,r):
            a=i*tau/14
            return (-.358+r*cos(a),h,r*sin(a))
        for h,r,top,t in [(0,.174,.31,.205),(.31,.205,.567,.169)]:
            c.panel([stave(j,h,r),stave(j,top,t),stave(j+1,top,t),stave(j+1,h,r)],
                    (oak,'c18c56','a67546')[j%3])
    for h,r in [(.055,.185),(.289,.209),(.511,.183)]:
        rod(c,(-.358,h,0),(-.358,h+.023,0),r,slate,n=14)
    rod(c,(-.358,.546,0),(-.358,.567,0),.172,wood,n=14)
    for j in range(-2,3):
        block(c,-.358+j*.059,.567,0,.055,.01,.292-.049*abs(j),oak)
    c.finish()

    c=Leaf('li_stall')
    desk(c,-.087,.085,.919,0)
    add_person(c,-.177,0,-.192,-1.362,blue,gesture='offer')
    # A low, shallow parasol above a counter and narrow shop board.
    rod(c,(.117,0,-.211),(.117,1.217,-.211),.024,wood)
    for i in range(16):
        def rim(j,r,h):
            a=j*tau/16
            return (.117+r*cos(a),h,-.211+r*sin(a))
        col=('91603c','a77547','b28251','9a6c40')[i%4]
        c.panel([(.117,1.217,-.211),rim(i,.698,1.033),rim(i+1,.698,1.033)],col)
        rod(c,(.117,1.22,-.211),rim(i,.7,1.033),.008,umber)
        rod(c,rim(i,.698,1.033),rim(i+1,.698,1.033),.014,edge)
        if i%2==0:
            rod(c,(.117,.818,-.211),rim(i,.46,1.084),.009,oak)
    rod(c,(.117,1.21,-.211),(.117,1.293,-.211),.071,wood,.016)
    for i,col in enumerate((jade,tan,rust)):
        vessel(c,-.415+.18*i,.312,.062,.067,.132+.024*(i%2),col)
    for i in range(3):
        rod(c,(.114+.093*i,.311,.136),(.114+.093*i,.352,.136),.026,paper,.045,10)
    block(c,-.577,0,.275,.064,1.187,.053,wood)
    block(c,-.577,0,.275,.221,.082,.183,slate)
    c.sign('李家輸賣',-.577,.674,.322,.22,.888)
    # White-robed man to the left of the counter, indicating the crossing.
    def local(x,y,z):
        return (-1.02+x,y,.746+z)
    draw_body(c,local,paper,slate,hat='cap',turn=-.44,
              head_card=c.joint('look',local(0,.46,0)))
    for side,elbow,hand in [
        (-1,(-.184,.413,.032),(-.303,.405,.054)),
        (1,(.092,.336,.035),(.032,.298,.111)),
    ]:
        rod(c,local(side*.074,.433,0),local(*elbow),.036,paper,.028)
        sleeve(c,local,elbow,hand,paper)
    c.finish()

    # One lead runs continuously from the donkey's cheek to the handler's palm.
    c=Leaf('held_donkey')
    beast(c,0,0,0,0,'9a7056','694739',1,'donkey',saddle=True)
    add_person(c,.074,0,.268,.69,paper,gesture='greet')
    add_person(c,.514,0,-.236,-2.19,ochre)
    hand=(.514+.052*cos(-2.19)-.08*sin(-2.19),.269,-.236-.052*sin(-2.19)-.08*cos(-2.19))
    rod(c,(.435,.532,-.035),(.462,.313,-.099),.007,umber)
    rod(c,(.462,.313,-.099),hand,.007,umber)
    c.finish()


def clinic():
    c=Leaf('zhao_clinic')
    house(c,2.99,2.186,3,paint=wood)
    # Shallow covered passage and projecting plaques under the eaves.
    for x in (-1.41,1.41):
        block(c,x,.007,1.593,.071,1.045,.068,wood)
        brackets(c,x,.908,1.588,wood)
    block(c,0,1.035,1.59,2.951,.084,.096,umber)
    roof(c,0,1.414,3.21,.764,1.158,.168)
    block(c,0,1.112,1.727,1.21,.114,.206,umber)
    c.sign('趙太丞家',0,1.108,1.856,1.303,.216,rust)
    for x,text in [(-1.368,'大理中丸醫腸胃冷'),(-1.008,'治酒所傷真方集香丸'),(1.385,'五勞七傷理小兒')]:
        c.sign(text,x,.55,1.721,.222,.986,umber)
    # Drawers, ceramic jars, a prescription on the table, and a seated family.
    for i in range(8):
        for j in range(4):
            x,y=(i-3.5)*.268,.111+j*.134
            block(c,x,y,-.6,.257,.126,.43,oak if (i+j)%2 else wood)
            block(c,x,y+.04,-.379,.057,.026,.026,gold)
        vessel(c,x,.644,-.556,.086,.17,jade if i%2 else paper)
    block(c,0,0,1.383,2.919,.092,.487,slate,tan)
    desk(c,.383,1.358,.691)
    block(c,.334,.404,1.379,.243,.009,.18,paper)
    vessel(c,.628,.403,1.354,.058,.112,jade)
    add_person(c,.287,.092,1.138,yaw=-1.95,coat=blue,beard=True,gesture='offer')
    add_person(c,-.292,.092,1.326,yaw=.14,coat=rust,pose='sit',hat=None)
    block(c,-.292,.092,1.326,.174,.194,.17,wood)
    draw_body(c,lambda x,y,z:(-.181+z*.435,.31+y*.435,1.316-x*.435),
              ochre,blue,child=True,seated=True)
    for side in (-1,1):
        rod(c,(-.169,.5,1.319+side*.03),(-.126,.434,1.317+side*.034),.013,ochre)
        rod(c,(-.179,.414,1.316+side*.021),(-.065,.351,1.31+side*.025),.017,blue)
    c.finish()


def well():
    c=Leaf('four_mouth_well')
    block(c,0,0,0,1.54,.074,1.282,tan,plaster)
    block(c,0,.074,0,1.362,.066,1.155,tile,edge)
    for x in (-.285,.285):
        for z in (-.234,.234):
            block(c,x,.14,z,.535,.051,.44,'344441','455958')
    for s in (-1,0,1):
        block(c,s*.56,.14,0,.083,.1,1.02,umber,oak)
        block(c,0,.14,s*.473,1.216,.098,.071,wood,edge)
    # Pail, handle and rope share the centre of the north-east opening.
    pail=c.joint('draw_water',(.282,.213,-.238))
    # Open staves, turned rim and two iron hoops. At rest the heel of
    # the pail dips just below the paper water at y=.191.
    def rim(radius,height):
        return [(.282+radius*cos(j*pi/6),height,-.238+radius*sin(j*pi/6)) for j in range(12)]
    foot=rim(.083,.177)
    lip=rim(.102,.371)
    inner=rim(.091,.371)
    water=rim(.088,.344)
    pail.panel(foot,umber)
    for j in range(12):
        pail.panel([foot[j-1],foot[j],lip[j],lip[j-1]],oak if j%2 else 'aa7649')
        pail.panel([lip[j-1],lip[j],inner[j],inner[j-1]],edge)
        pail.panel([inner[j-1],inner[j],water[j],water[j-1]],wood)
    pail.panel(water[::-1],'567571')
    for y,r in [(.214,.09),(.33,.101)]:
        rod(pail,(.282,y,-.238),(.282,y+.015,-.238),r,slate,r+.002,12)
    # Short broken arcs, confined to this one mouth of the well.
    wake=c.joint('well_ripple',(.282,.191,-.238))
    for start,count in [(0,6),(8,4),(15,8)]:
        for j in range(start,start+count):
            wake.panel([(.282+r*cos(a*pi/12),.191,-.238+r*sin(a*pi/12))
                       for a,r in [(j,.178),(j,.184),(j+1,.184),(j+1,.178)]],'8ea89a')
    for s in (-1,1):
        rod(pail,(.282+s*.094,.36,-.238),(.282,.46,-.238),.009,wood)
    rope=c.joint('well_line',(.282,.62,-.238))
    rod(rope,(.282,.46,-.238),(.282,.62,-.238),.006,umber)
    # A turn of rope above the upper hand leaves room to take up slack.
    for j in range(6):
        a=j*pi/6
        b=(j+1)*pi/6
        rod(rope,(.282+.022*sin(a),.62+.063*sin(a),-.215-.023*cos(a)),
            (.282+.022*sin(b),.62+.063*sin(b),-.215-.023*cos(b)),.005,umber)
    rod(rope,(.282,.62,-.192),(.282,.568,-.192),.005,umber)
    draw_body(c,lambda x,y,z:(.282+x,.144+y,z-.528),blue,umber,lean=.06,hat='cap',
              head_card=c.joint('well_watch',(.282,.604,-.468)))
    for side in (-1,1):
        shoulder=(.282+side*.076,.574,-.475)
        elbow=(.282+side*.098,.521,-.342)
        c.gripping_arm(rope,shoulder,elbow,(.282,.602+side*.021,-.238),blue,rod)
    vessel(c,-.569,.141,-.475,.1,.204,wood,slate)
    c.finish()


def gate():
    c=Leaf('west_residence')
    for s in (-1,1):
        block(c,s*.881,0,-.526,.536,.874,.159,plaster)
        roof(c,s*.91,-.526,.69,.446,.854,.136)
        block(c,s*.582,0,.111,.128,1.342,.128,wood)
        block(c,s*.582,0,-.492,.128,1.342,.128,umber)
        brackets(c,s*.582,1.099,.12,red)
        block(c,s*.582,0,.112,.204,.182,.203,tile)
        block(c,s*.471,.091,-.361,.163,.969,.269,rust)
        for j in range(4):
            block(c,s*.47,.214+.198*j,-.211,.041,.041,.032,gold)
        # Two halved rails expose the raised sill and the door opening.
        for i in range(6):
            x=s*(.711+.087*i)
            block(c,x,.018,.327,.031,.586,.036,wood)
            rod(c,(x,.599,.327),(x,.672,.327),.028,edge,.003)
        for y in (.111,.463):
            block(c,s*.937,y,.327,.552,.047,.054,umber,oak)
    block(c,0,.008,.008,1.489,.083,1.235,slate,tan)
    block(c,0,.081,-.352,1.13,.042,.179,wood)
    for y in (1.053,1.241):
        block(c,0,y,.114,1.625,.097,.167,wood,edge)
    block(c,0,1.071,.211,.297,.212,.06,oak,edge)
    roof(c,0,-.115,1.964,1.356,1.357,.491)
    for side in (-1,1):
        x=side*.459
        block(c,x,.006,.698,.23,.188,.184,wood,oak)
        add_person(c,x,0,.698,-1.571-side*.82,blue if side<0 else sage,
                   pose='sit',gesture='speak',beard=side>0)
    c.finish()


def traffic():
    c=Leaf('barrel_cart')
    block(c,-.55,.332,0,1.284,.067,.734,wood,oak)
    for side in (-1,1):
        z=side*.425
        add_spoked_wheel(c,-.55,.368,z,.365,12)
        rod(c,(-1.257,.325,z*.8),(.91,.422,z*.19),.024,wood)
        beast(c,.758,0,side*.234,0,'957761' if side<0 else '786054',umber,1.07,'donkey')
        for u in (-1,1):
            rod(c,(.902,.535,side*.234+u*.104),(.86,.294,side*.234+u*.111),.014,rust)
    rod(c,(.909,.521,-.423),(.909,.521,.423),.026,wood)
    for x in (-.849,-.244):
        for j in range(14):
            a=j*tau/14
            b=a+tau/14
            def stave(t,y,r):
                return (x+r*cos(t),y,r*sin(t))
            for y,r,v,w in [(.399,.246,.75,.292),(.75,.292,1.13,.246)]:
                c.panel([stave(a,y,r),stave(a,v,w),stave(b,v,w),stave(b,y,r)],
                        [oak,'bd905b',tan][j%3])
        for y,r in [(.428,.256),(.724,.298),(1.081,.259)]:
            rod(c,(x,y,0),(x,y+.033,0),r,slate,n=14)
        rod(c,(x,1.121,0),(x,1.148,0),.25,wood,n=14)
        block(c,x,1.147,0,.466,.026,.081,edge)
    c.finish()

    rider('alley_rider','9a6748',jade,'cap')
    rider('straw_rider','c8a278',paper,'straw')

    c=Leaf('board_porter')
    draw_body(c,lambda x,y,z:(z,y,-x),ochre,slate,lean=.026,stride=.089,hat='cap')
    for j in range(3):
        block(c,-.066,.449+.033*j,.132,1.329,.031,.115,wood if j==1 else oak,edge)
    for x in (-.439,.358):
        block(c,x,.445,.132,.034,.108,.122,umber)
    for side in (-1,1):
        elbow=(side*.124,.364,.117)
        rod(c,(.029,.432,side*.071),elbow,.033,ochre)
        sleeve(c,lambda *p:p,elbow,(side*.198,.437,.14),ochre)
    c.finish()


def harness(c,x,z,coat,shade,grips,saddle=False):
    # Keep the hooves planted. The moving neck carries the bridle, the
    # reins pivot at the drivers' hands (or the last fixed guide on a cart).
    beast(c,x,0,z,0,coat,shade,1,'horse',saddle=saddle,skip_head=True,skip_tail=True)
    neck=c.joint('horse_neck',(x+.196,.496,z))
    beast(neck,x,0,z,0,coat,shade,1,'horse',head_only=True)
    tail=c.joint('horse_tail',(x-.279,.545,z))
    for a,b,r,end in [((-.279,.545,0),(-.384,.397,0),.018,.013),
                      ((-.384,.397,0),(-.428,.235,.026),.018,.029),
                      ((-.428,.235,.026),(-.459,.153,.055),.029,.005)]:
        rod(tail,(x+a[0],a[1],z+a[2]),(x+b[0],b[1],z+b[2]),r,'443029',end)
    for side,start in grips:
        tip=(x+.558,.697,z+side*.045)
        line=c.joint('rein',start)
        rod(line,start,tip,.005,umber)
        line.offset=[b-a for a,b in zip(start,tip)]


def rider(name,coat,robe,hat):
    c=Leaf(name)
    harness(c,0,0,coat,'71402c',[(s,(.17,.775,s*.037)) for s in (-1,1)],True)
    draw_body(c,lambda x,y,z:(z-.032,y+.569,-x),robe,dark,half=True,hat=hat,lean=.02,bearded=hat=='straw',
              head_card=c.joint('ride',(-.012,.869,0)))
    for s in (-1,1):
        hip=(-.036,.658,s*.063)
        knee=(.106,.561,s*.138)
        foot=(.077,.372,s*.148)
        rod(c,hip,knee,.055,robe)
        rod(c,knee,foot,.035,slate,.022)
        rod(c,foot,(.151,.361,s*.148),.03,dark)
        rod(c,(.058,.59,s*.138),(.088,.344,s*.175),.007,umber)
        rod(c,(.088,.344,s*.175),(.098,.344,s*.12),.009,oak)
        elbow=(.032,.742,s*.082)
        rod(c,(-.022,.843,s*.073),elbow,.031,robe)
        sleeve(c,lambda *p:p,elbow,(.153,.77,s*.043),robe)

    c.finish()

def driver(c,x,y,cloth,grips):
    # Sleeves end at the handles. Keep the hands attached as the head turns.
    pt=lambda u,v,w:(x+w,y+v,-u)
    draw_body(c,pt,cloth,slate,hat='cap',lean=.064,stride=.083,
              head_card=c.joint('drive' if x>0 else 'push_cart',pt(0,.46,.064)))
    for side in (-1,1):
        grip=Vector(grips(side))
        elbow=Vector((x+.093,y+.331,side*.108))
        rod(c,(x+.06,y+.431,side*.074),elbow,.032,cloth)
        sleeve(c,lambda *p:p,elbow,grip-(grip-elbow).normalized()*.021,cloth)


def freight():
    # Axle under the load, high sideboards and two shafts flanking the driver.
    c=Leaf('four_horse_cart')
    axle=-.593
    rod(c,(axle,.394,-.489),(axle,.394,.489),.035,umber)
    for j in range(8):
        block(c,-1.067+j*.139,.419,0,.136,.048,.688,wood,oak if j%2 else tan)
    for side in (-1,1):
        z=side*.335
        add_spoked_wheel(c,axle,.394,side*.414,.391,14)
        for j in range(4):
            block(c,axle,.456+j*.073,z,1.126,.069,.023,oak if j%2 else '99633d')
        for x in (-1.125,-.799,-.39,-.064):
            block(c,x,.394,z+side*.017,.031,.418,.031,umber)
        rod(c,(-1.16,.786,z),(-.022,.786,z),.021,wood)
        rod(c,(-1.318,.377,side*.092),(-.042,.408,side*.19),.022,wood)
        rod(c,(-.042,.408,side*.19),(.367,.405,side*.19),.022,wood,.019)
        for j in range(3):
            x=-.92+j*.28
            rod(c,(x,.473,side*.15),(x,.637,side*.15),.129,plaster,.106,8)
            rod(c,(x,.625,side*.15),(x,.681,side*.15),.054,oak,.035)
    # Four abreast. Each horse has a breast strap, two traces to the
    # crossbar and a rein running above its back to the driver's grip.
    rod(c,(.367,.405,-.704),(.367,.405,.704),.022,rust)
    horses=[]
    for z,coat,lead in [(-.531,'a87953',-.016),(-.177,'705247',.03),
                        (.177,'bc9165',.008),(.531,'906045',-.033)]:
        horse=GestureCard()
        x=.906+lead
        horses.append(horse)
        for dz in (-.125,.125):
            rod(c,(x+.099,.571,z+dz),(x+.18,.354,z+dz),.014,rust)
            rod(c,(x+.18,.354,z+dz),(.367,.405,z+dz),.008,umber)
            rod(c,(.367,.405,z+dz),(.367,.405,z+dz+.019),.026,edge)
        rod(c,(x+.18,.354,z-.125),(x+.18,.354,z+.125),.012,rust)
        rod(c,(x+.099,.571,z-.125),(x+.099,.627,z),.014,rust)
        rod(c,(x+.099,.571,z+.125),(x+.099,.627,z),.014,rust)
        side=-1 if z<0 else 1
        rein=(x-.342,.612,z+side*.13)
        rod(c,(.238,.439,side*.076),rein,.005,umber)
        harness(horse,x,z,coat,umber,[(side,rein)])
    driver(c,.057,0,ochre,lambda side:(.238,.439,side*.076))
    driver(c,-1.484,0,blue,lambda side:(-1.283,.378,side*.095))
    add_person(c,-.59,.674,.042,yaw=.05,coat=sage,pose='supine',scale=.94)
    leaf=c.finish()
    for i,h in enumerate(horses):
        h.export(f'cart_horse_{i+1}').parent=leaf

    c=Leaf('street_wheelbarrow')
    add_spoked_wheel(c,.153,.253,0,.251,10)
    rod(c,(.153,.253,-.183),(.153,.253,.183),.019,umber)
    for side in (-1,1):
        z=side*.132
        rod(c,(-.524,.324,z),(.433,.25,z),.017,wood)
        for x in (-.119,.144,.362):
            rod(c,(x,.256,z),(x,.413,z),.013,wood)
        for j in range(5):
            block(c,-.14+j*.124,.315,z*1.28,.121,.028,.194,oak,edge)
        for j in range(2):
            x=-.065+j*.294
            rod(c,(x,.34,z*1.32),(x,.537,z*1.32),.111,
                ['95704c',slate,jade,plaster][j+(2 if side>0 else 0)],.085,9)
            rod(c,(x,.54,z*1.32),(x,.574,z*1.32),.043,edge,.023)
            rod(c,(x,.339,z*2.07),(x,.545,z*1.31),.005,umber)
        rod(c,(-.194,.417,z*2),(.406,.417,z*2),.012,wood)
    driver(c,-.675,0,plaster,lambda side:(-.479,.321,side*.132))
    c.finish()


def street_performers():
    c=Leaf('street_storyteller')
    # A dark cape, split beard and a moving right sleeve above the listeners.
    add_person(c,0,0,0,yaw=-pi/2,coat=rust,beard=True,gesture='speak',scale=1.09)
    for side in (-1,1):
        c.panel([(0,.504,-.047),(.086*side,.468,-.019),(.148*side,.202,-.081),
                 (0,.184,-.112)],'513c35')
        rod(c,(.081*side,.46,-.02),(.146*side,.2,-.081),.007,ochre)
    head=c.joints[0][0]
    for j in range(-2,3):
        rod(head,(j*.017,.555,.071),(j*.011,.442+abs(j)*.026,.096),.013,dark,.003)
    c.finish()

    c=Leaf('basket_hawker')
    draw_body(c,lambda x,y,z:(z,y,-x),tan,slate,hat='cap',lean=.019,
              head_card=c.joint('look',(.019,.46,0)))
    yoke=c.joint('balance',(0,.462,-.074))
    # One hand steadies the beam just ahead of the shoulder. The other arm
    # hangs on its own side rather than reaching through the chest.
    rod(c,(.019,.427,.073),(.013,.332,.1),.03,tan)
    sleeve(c,lambda *p:p,(.013,.332,.1),(.045,.244,.089),tan)
    c.gripping_arm(yoke,(.019,.427,-.073),(.101,.353,-.108),(.165,.4523,-.074),tan,rod)
    for side in (-1,1):
        end=side*.409
        rod(yoke,(0,.462,-.074),(end,.438,-.074),.012,oak)
        load=c.joint('hanging_basket',(end,.438,-.074))
        for j in range(3):
            a=j*tau/3
            rod(load,(end,.438,-.074),(end+.123*cos(a),.254,-.074+.123*sin(a)),.004,umber)
        for j in range(8):
            r=.091+.0046*j
            h=.094+.02*j
            rod(load,(end,h,-.074),(end,h+.02,-.074),r,oak if j%2 else 'c29861',r+.005,12)
        for j in range(12):
            a=j*tau/12
            rod(load,(end+.094*cos(a),.094,-.074+.094*sin(a)),
                (end+.13*cos(a),.254,-.074+.13*sin(a)),.003,umber)
        rod(load,(end,.252,-.074),(end,.268,-.074),.134,wood,n=12)
        for j in range(7):
            a=j*tau/7
            x,z=end+.079*cos(a),-.074+.079*sin(a)
            rod(load,(x,.266,z),(x,.312,z),.031,sage if side>0 else ochre,.018,6)
    c.finish()

    c=Leaf('trinket_vendor')
    add_person(c,0,0,0,coat='94603f',hat=None,gesture='offer')
    # Reed frame strapped to the back, with a fan of tassels and hanging wares.
    for side in (-1,1):
        rod(c,(-.14,.187,side*.088),(-.14,.816,side*.088),.01,oak)
        rod(c,(-.14,.444,side*.07),(.044,.402,side*.066),.011,edge)
    for j in range(5):
        rod(c,(-.14,.227+.075*j,-.127),(-.14,.227+.075*j,.127),.016,wood)
    for j in range(12):
        a,b=j*tau/12,(j+1)*tau/12
        c.panel([(-.14,.889,0),(-.14+.242*cos(a),.78,.242*sin(a)),
                 (-.14+.242*cos(b),.78,.242*sin(b))],edge if j%3 else rust)
        x,z=-.14+.221*cos(a),.221*sin(a)
        h=.625+.04*(j%3)
        fringe=c.joint('fringe',(x,.789,z),a)
        rod(fringe,(x,.789,z),(x,h,z),.003,umber)
        vessel(fringe,x,h-.064,z,.027,.064,[red,jade,ochre,paper][j%4])
    c.finish()


def street_life():
    c=Leaf('umbrella_stall')
    rod(c,(0,0,-.147),(0,1.248,-.147),.027,wood)
    for i in range(18):
        a=i*tau/18
        b=a+tau/18
        def rim(t,r,h):
            return (cos(t)*r,h,sin(t)*r-.147)
        tone=['d5b16b','cea264','e2c279','d6b366','d6af69','cd9f60'][i%6]
        c.panel([(0,1.263,-.147),rim(a,.719,.971),rim(b,.719,.971)],tone)
        c.panel([rim(a,.719,.971),rim(b,.719,.971),rim(b,.716,.943),rim(a,.716,.943)],wood)
        rod(c,(0,.824,-.147),rim(a,.456,1.069),.007,oak)
        rod(c,(0,1.256,-.147),rim(a,.72,.969),.006,wood)
    rod(c,(0,1.206,-.147),(0,1.281,-.147),.159,rust,.034,12)
    rod(c,(0,1.272,-.147),(0,1.353,-.147),.033,wood,.01)
    desk(c,0,.193,.922,0)
    add_person(c,-.209,0,-.106,-1.204,sage,gesture='speak')
    for j,ink in enumerate([blue,plaster,rust,jade]):
        x=-.314+.21*j
        vessel(c,x,.31,.157,.078,.122 if j%2 else .184,ink,paper)
        rod(c,(x,.31,.287),(x,.343,.287),.044,tan,.069,8)
    c.finish()

    c=Leaf('old_elm')
    def branch(p,a,h,r,depth):
        x,y,z=p
        q=(x+h*sin(a),y+h*cos(a),z+.29*h*sin(a*7+depth))
        rod(c,p,q,r,umber if depth>2 else wood,r*.69)
        if depth:
            branch(q,a*.62+.52,h*.784,r*.658,depth-1)
            branch(q,a*.71-.48,h*.712,r*.604,depth-1)
            if depth==2:
                branch(q,a+.1,h*.71,r*.5,0)
        else:
            for bend in (-.475,.319):
                end=(q[0]+h*.84*sin(a+bend),q[1]+h*.75*cos(a+bend),q[2]+bend*.14)
                rod(c,q,end,.008,umber,.003)
    branch((0,0,0),-.21,.957,.141,5)
    branch((-.138,.605,-.05),.947,.871,.079,4)
    for i in range(6):
        rod(c,(0,.307,0),(.275*cos(i),.021,.246*sin(i)),.075,umber,.025)
    c.finish()


def noodle_stand():
    c=Leaf('street_kitchen')
    # Two covered steamers, small bowls and a brazier behind a split awning.
    desk(c,.06,.049,1.056,0)
    for side in (-1,1):
        x=side*.573
        block(c,x,.002,-.218,.037,1.043,.038,wood)
        rod(c,(x,1.018,-.279),(x,.894,.392),.022,umber)
        rod(c,(x,.562,-.224),(x,.951,.172),.016,wood)
    for i in range(10):
        x=(i-5)*.131
        col=jade if i%2==0 else '648675'
        c.panel([(x,1.055,-.371),(x+.131,1.055,-.371),(x+.131,.902,.402),(x,.902,.402)],col)
        c.panel([(x,.903,.402),(x+.131,.903,.402),(x+.122,.801,.411),(x+.003,.801,.411)],col)
    rod(c,(-.678,.897,.397),(.678,.897,.397),.019,wood)
    for x in (-.266,-.025):
        for j in range(3 if x<-.1 else 1):
            y=.31+j*.051
            rod(c,(x,y,.071),(x,y+.055,.071),.105,edge,n=12)
            rod(c,(x,y+.04,.071),(x,y+.053,.071),.111,oak,n=12)
        for k in range(6):
            xx=x+.061*cos(k*tau/6)
            z=.071+.061*sin(k*tau/6)
            rod(c,(xx,y+.055,z),(xx,y+.083,z),.029,paper,.018,7)
    for x in (.189,.368):
        for z in (.003,.139):
            rod(c,(x,.311,z),(x,.351,z),.035,jade,.062,10)
            rod(c,(x,.351,z),(x,.356,z),.055,paper,n=10)
    vessel(c,.498,.309,.018,.053,.143,umber)
    c.finish()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sunyang()
    shops()
    south_corner()
    clinic()
    well()
    gate()
    traffic()
    freight()
    street_performers()
    street_life()
    noodle_stand()
    export_glb(OUT)
    verify_glb(OUT,['sunyang_hall','sunyang_wing','wang_lodging','wang_post',
                    'silk_shop','yang_shop','liu_incense','pawn_canopy','jie_board','li_stall','held_donkey','courtyard_roof',
                    'zhao_clinic','four_mouth_well','west_residence','barrel_cart',
                    'alley_rider','board_porter','umbrella_stall','old_elm','street_kitchen',
                    'four_horse_cart','street_wheelbarrow','street_storyteller',
                    'straw_rider','basket_hawker','trinket_vendor'])


if __name__=='__main__':
    main()
