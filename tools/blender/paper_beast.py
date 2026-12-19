"""Shared folded stock for the procession, pack train and farmyard. Local +X is forward."""
from math import cos, sin, tau
from mathutils import Vector


def beast(card, cx, y0, cz, yaw, coat, shade, scale, kind, *, saddle=False,
          firewood=False, packs=False, skip_head=False, skip_tail=False, head_turn=0, head_only=False):
    ox, pig, horse = kind == 'ox', kind == 'pig', kind == 'horse'
    length, leg, depth, width = {
        'ox': (.68,.27,.33,.15), 'horse': (.62,.34,.26,.12),
        'donkey': (.46,.26,.21,.095), 'pig': (.28,.072,.16,.078)
    }[kind]
    ca, sa = cos(yaw), sin(yaw)
    ink, bone, mane = '332822', 'ebd6aa', '443029'

    def point(x,y,z):
        return (cx+(x*ca+z*sa)*scale, y0+y*scale, cz+(-x*sa+z*ca)*scale)

    def strip(rings, color, under=None):
        card.panel(rings[0][::-1],color)
        for a,b in zip(rings,rings[1:]):
            for i in range(len(a)):
                card.panel([a[i-1],a[i],b[i],b[i-1]], under if under and i in (4,5) else color)
        card.panel(rings[-1],color)

    def fold(a,b,r,end,color):
        a,b = Vector(a),Vector(b)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        strip([[point(*(p+w*(u*cos(i*tau/6)+v*sin(i*tau/6)))) for i in range(6)]
               for p,w in ((a,r),(b,end))],color)

    def barrel(sections, color, under=None):
        strip([[point(x,y+h*cos(i*tau/8),z+w*sin(i*tau/8)) for i in range(8)]
               for x,y,z,h,w in sections],color,under)

    top = leg+depth
    if not head_only:
        # Creased rump, waist and withers. The rising shoulder supports the yoke.
        barrel([(x*length,leg+depth*y,0,h*depth,w*width) for x,y,h,w in
                [(-.5,.54,.28,.56),(-.37,.54,.49,.94),(-.08,.48,.5,1),
                 (.16,.53,.44,.88),(.32,.61 if ox else .54,.59 if ox else .50,1),
                 (.49,.56,.32,.56)]],coat,shade)
        for end in (-1,1):
            for side in (-1,1):
                x,z=end*.345*length,side*.65*width
                step=side*end*length*.073
                knee=(x+step*.42+end*leg*.073,leg*.54,z)
                ankle=(x+step,leg*.11,z)
                fold((x,leg+depth*.39,z),knee,width*.36,width*.19,coat)
                fold(knee,ankle,width*.185,width*.123,shade)
                fold(ankle,(x+step+.01,0,z),width*.18,width*.235,ink)
        if not skip_tail:
            tip=(-length*.62,leg+depth*.22,0)
            fold((-.45*length,top-.055,0),tip,.016,.012,mane if not pig else shade)
            if pig:
                fold(tip,(-length*.68,leg+.07,0),.01,.004,shade)
            else:
                fold(tip,(-length*.69,leg*.69,.026),.018,.029,mane)
                fold((-length*.69,leg*.69,.026),(-length*.74,leg*.45,.055),.029,.004,mane)
        if saddle:
            barrel([(-.14,top+.006,0,.02,width),(-.09,top+.015,0,.033,width),
                    (.09,top+.015,0,.032,width),(.12,top+.024,0,.047,width*.8)],'884c31')
            for side in (-1,1):
                z=side*(width+.007)
                for hi,lo,col in ((top+.016,top-.125,'963f32'),(top-.125,top-.14,bone)):
                    card.panel([point(x,h,z) for x,h in [(-.144,hi),(.14,hi),(.14,lo),(-.144,lo)]],col)
                fold((0,top+.016,z),(0,leg+.02,z),.009,.01,shade)
        if firewood or packs:
            for side in (-1,1):
                z=side*(width+.047)
                if firewood:
                    for j in range(6):
                        h=leg+.062+.043*(j//2)
                        dz=z+(.024 if j%2 else -.024)
                        fold((-.2+.01*j,h,dz),(.155+.006*j,h,dz),.024,.021,('916240','bc8954','705035')[j%3])
                else:
                    barrel([(-.155,leg+.11,z,.075,.047),(-.12,leg+.11,z,.113,.078),
                            (.12,leg+.11,z,.113,.078),(.15,leg+.11,z,.078,.051)],'c1955c','986e44')
                for x in (-.095,.086):
                    outer=z+side*.078
                    fold((x,top+.019,0),(x,top+.02,outer),.009,.008,'614028')
                    fold((x,top+.02,outer),(x,leg+.019,outer),.009,.009,'614028')
                    fold((x,leg+.019,outer),(x,leg+.019,side*width),.009,.009,'614028')

    if skip_head:
        return
    hx,hy,r = {'ox':(.438,.46,.092),'horse':(.39,.765,.077),
               'donkey':(.302,.586,.061),'pig':(.154,.16,.057)}[kind]
    hz=head_turn*.12
    if not pig:
        fold((length*.32,leg+depth*.60,0),(hx,hy,hz),r*1.33,r*.82,coat)
        if not ox:
            fold((length*.22,top-.025,0),(hx-r*.56,hy+r*.74,hz),r*.46,r*.35,mane)
    reach=1.54 if pig else 1.87 if ox else 2.18
    drop=.22 if pig else .88
    barrel([(hx-r,hy,hz,.67*r,.54*r),(hx,hy,hz,r,.92*r),
            (hx+.65*r,hy-.2*r,hz,.78*r,.84*r),
            (hx+reach*r,hy-drop*r,hz,.48*r,.58*r)],coat,shade)
    nose=(hx+reach*r,hy-drop*r,hz)
    fold(nose,(nose[0]+.33*r,nose[1]-.12*r,hz),.61*r,.53*r,'c38572' if pig else shade)
    for side in (-1,1):
        def at(x,y,z):
            return hx+x*r,hy+y*r,hz+side*z*r
        fold(at(.35,.15,.76),at(.35,.15,.96),r*.16,r*.135,ink)
        fold(at(reach+.26,-drop,.22),at(reach+.38,-drop,.22),.088*r,.063*r,ink)
        if ox:
            fold(at(-.3,.58,.5),at(.04,1.66,1.74),.23*r,.125*r,bone)
            fold(at(.04,1.66,1.74),at(.76,2.35,1.48),.13*r,.01*r,ink)
            fold(at(-.3,.35,.64),at(-.93,.48,1.68),.32*r,.035*r,shade)
        else:
            ear=2.62 if kind=='donkey' else 1.7
            fold(at(-.33,.61,.47),at(-.61,ear,.93),.34*r,.024*r,shade)
        if not pig:
            fold(at(-.46,.78,.73),at(reach,-drop,.58),.006,.006,'973c2b')
            fold(at(reach,-drop,.58),at(reach-.26,.54-drop,0),.007,.007,'973c2b')
