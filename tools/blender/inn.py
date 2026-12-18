"""Creased roof leaves, printed walls and slotted roadside trees for 01-03."""
from math import pi, atan2, hypot, cos, sin
from random import Random
from parts import group, hinges


def build(Card, stroke, oval):
    rng = Random(103)
    wood, bark, cream = '684532', '49362c', 'ede3c4'

    inn = group('wayside_inn')
    hinge = hinges(inn, 'inn_')

    def rect(x, y, w, h):
        return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]

    def beam(c, a, b, w=.035, col=wood, d=.018):
        # Keep relief strips strictly clear of the base card surface so DoubleSide never z-fights.
        thick = 0 if w < .023 else min(.005, max(0, d - .013))
        c.add(stroke([a,b],w),col,d,thick,bark)

    def window(c, x, y, w, h):
        c.outline(rect(x,y,w,h),'48534a',.015,.006)
        c.add(rect(x+.024,y+.025,w-.048,h-.05),'cbb98c',.017)
        for i in range(1,6):
            u=x+i*w/6
            beam(c,(u,y),(u,y+h),.014,wood,.022)
        for v in (.33,.67):
            beam(c,(x,y+h*v),(x+w,y+h*v),.014,wood,.024)

    def wall(name,x,z,w,h,yaw=0,peak=0,door=False):
        c=Card()
        shape=rect(-w/2,0,w,h)
        if peak:
            shape.insert(3,(0,h+peak))
        c.profile(shape,cream,.021)
        c.add(rect(-w/2,0,w,.105),'a39678',.013)
        for u in [-w/2+.02,w/2-.02]:
            beam(c,(u,0),(u,h),.046)
        for y in (.109,h-.024):
            beam(c,(-w/2,y),(w/2,y),.047)
        if peak:
            beam(c,(0,h),(0,h+peak))
            for s in (-1,1):
                beam(c,(0,h+peak),(s*w/2,h),.044)
                beam(c,(s*.22*w,h),(s*.22*w,h+peak*.55),.022)
        if door:
            c.outline(rect(-.155,.008,.31,.62),'403930',.024)
            for i in range(4):
                u=-.15+i*.04
                c.add(rect(u,.018,.036,.595),'966441',.028)
            for v in [.08,.51]:
                beam(c,(-.15,v),(.003,v),.024,wood,.032)
            if w>1:
                for s in [-1,1]:
                    window(c,.49*s-.17,.25,.34,.36)
        else:
            window(c,-.22,.235,.44,.27)
            if w>1.25:
                for s in [-1,1]:
                    beam(c,(.39*s,.10),(.39*s,h))
                    window(c,.57*s-.11,.26,.22,.29)
        hinge(c,name,x,z,yaw,sign=-1 if name=='rear' else 1)

    # Back house. The front bay is lower, with its ridge at right angles.
    wall('rear',0,-.46,1.68,.92,pi)
    wall('hall',0,.46,1.68,.92,door=True)
    for s in (-1,1):
        wall('end'+str(s),.84*s,0,.92,.92,pi/2*s,.31)
        wall('return'+str(s),-.59+.43*s,.765,.61,.625,pi/2*s)
    wall('porch',-.59,1.07,.86,.625,peak=.27)

    def roof(name,x,z,width,height,run,drop,yaw,sign,style):
        c=Card()
        length=hypot(run,drop)
        straw=style!='tile'
        left=-width*.5
        count=round(width/(.052 if straw else .068))
        step=width/count
        eaves=[(left+i*step,length+rng.uniform(-.018,.039)) for i in range(count+1)]
        shape=[(left,0),(width/2,0)]+(eaves[::-1] if straw else [(width/2,length),(left,length)])
        c.profile(shape,'b29461' if straw else '57615d',.018,.011)
        # Print on the outward face, keeping a dark underside and a raw edge.
        first=len(c.vertices)
        if straw:
            for i in range(count):
                u=left+(i+.5)*step
                beam(c,(u-.012,.01),(u,eaves[i][1]-.014),rng.uniform(.017,.038),
                     rng.choice(['e2c88d','c6ad75','d4b883','ad905f']),.013)
                beam(c,(u+.015,length*.58),(u+.021,length+.017),.007,'8d6942',.016)
                if i%3:
                    u+=.013
                    c.add([(u-.021,length-.14),(u+.023,length-.136),
                           (u+.012,length+rng.uniform(.015,.063)),(u-.01,length+.015)],
                          rng.choice(['ab834f','d1ac69','c59957']),.019)
            for t in [.19,.63]:
                beam(c,(left,t*length),(-left,t*length),.019,'785338',.021)
        else:
            for j in range(1,7):
                v=j*length/7
                beam(c,(left,v),(-left,v),.009,'414f50',.012)
            for j in range(count+1):
                u=left+j*step
                beam(c,(u,0),(u,length),.017,'889087',.016)
                beam(c,(u+.009,0),(u+.009,length),.006,'374849',.018)
            beam(c,(left,0),(-left,0),.058,'414442',.027)
            beam(c,(left,length),(-left,length),.037,wood,.021)
        if sign>0:
            for i in range(first,len(c.vertices)):
                u,v,w=c.vertices[i]
                c.vertices[i]=(u,-v,w)
            for f in c.faces:
                if f[0]>=first:
                    f.reverse()
        hinge(c,name,x,z,yaw,height,atan2(drop,run),sign,.54)

    for s in (-1,1):
        roof('tile'+str(s),0,0,2.05,1.23,.59,.398,0,s,'tile')
        roof('straw'+str(s),-.59,.853,.84,.895,.55,.345,pi/2,s,'straw')
    roof('shade',.55,.528,1.315,.865,.56,.058,0,1,'mat')
    # Open frame under the mat. The shadow falls through real apertures.
    c=Card()
    for u in [-.572,.572]:
        c.profile(rect(u-.017,0,.034,.818),wood,.03)
        beam(c,(u,.701),(u-.118*(1 if u>0 else -1),.795),.024,bark,.02)
    c.profile(rect(-.61,.769,1.22,.043),wood,.028)
    hinge(c,'posts',.55,1.026,delay=.25)
    for n,(x,z) in enumerate([(.42,.72),(.79,1.035)]):
        c=Card()
        for u in [-.19,.19]:
            c.profile([(u-.042,0),(u-.014,.18),(u+.014,.18),(u-.01,0)] if u<0
                      else [(u+.042,0),(u+.014,.18),(u-.014,.18),(u+.01,0)],wood,.066)
        c.profile(rect(-.2,.073,.4,.021),'975c39',.015)
        hinge(c,'trestle'+str(n),x,z,delay=.18)
        c=Card()
        c.profile(rect(-.256,0,.512,.138),'b67d4a',.024)
        hinge(c,'seat'+str(n),x,z-.069,height=.18,delay=.31)

    # A fan of printed twig bundles on each of two interlocking silhouettes.
    for name in ['fan_tree','slender_tree']:
        root=group(name)
        for layer in range(2):
            c=Card()
            wide=name=='fan_tree'
            lean=.26 if wide else .042
            m=1 if layer==0 else .72
            h=1.1 if wide else 1.68
            c.profile([(-.105,0),(-.047,.19),(-.02,h*.6),(lean-.066,h),
                       (lean+.05,h),(.07,h*.59),(.05,.18),(.12,0)],'816040',.023)
            with c.paired():
                beam(c,(-.027,.065),(.017,h*.58),.016,'c99961',.014)
                beam(c,(.017,h*.58),(lean,h),.015,'c99961',.014)
            if not wide:
                # Separate the tiers of the older, upright tree on the left.
                for i in range(8):
                    y=.75+i*.131
                    side=1 if i%2 else -1
                    x=side*m*rng.uniform(.38,.66)
                    tip=y+rng.uniform(.17,.43)
                    c.add(stroke([(.026,y),(.48*x,y+.12),(x,tip)],.031),'714d32',.012,.015,bark)
                    for j in range(3):
                        u=x*(.5+.23*j)
                        v=y+(tip-y)*(.5+.23*j)
                        dx=side*rng.uniform(.09,.20)
                        dy=rng.uniform(.105,.24)
                        c.add(stroke([(u,v),(u+dx*.3,v+dy*.86),(u+dx,v+dy)],.013),
                              '694834',.009,.012,bark)
                        c.add(oval(u+dx,v+dy,.10,.048,side*.37,7),
                              rng.choice(['96a458','abb978','879c60']),.011,.016,'685637')
            for i in range(7 if wide else 0):
                a=(i-3)*.48
                u=lean+sin(a)*.43*m
                v=h+.43*cos(a)+rng.uniform(-.09,.07)
                y=h*(.83+.045*(i%3))
                c.profile(stroke([(lean*.72,y),(u*.82,v-.18),(u,v)],.047 if wide else .032),'6d4c36',.014,.005)
                for j in range(-3,4):
                    b=a+j*.17+rng.uniform(-.08,.08)
                    l=rng.uniform(.32,.64)*m
                    end=(u+sin(b)*l,v+cos(b)*l)
                    pts=[(u,v-.01),(u+sin(b-.26)*l*.44,v+cos(b)*l*.48),
                         (u+sin(b-.08)*l*.72,v+cos(b)*l*.77),end]
                    c.add(stroke(pts,.014 if j%2 else .021),'70523c',.007,.012,bark)
                    if j%2==0:
                        c.add(oval(*end,.045,.115,-b,7),rng.choice(['859356','a1ad67','b5b873']),.009,.014,'777448')
            ob=c.export(name+'_cut'+str(layer))
            ob.parent=root
            ob.rotation_euler.z=layer*pi/2
            ob['layer']=layer
            ob['delay']=layer*.12
