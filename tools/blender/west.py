"""Folded scenery and travelling props for the two roads beyond the village."""
from random import Random
from math import pi, cos, sin
from parts import group, hinges


def build(Card, stroke, oval):
    rng = Random(105)
    bark, light, ink = '785137', 'b68c5c', '503b30'
    leaves = ['85965a','90a361','a8b96a','b7be75','768b51']

    def rectangle(x,y,w,h):
        return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]

    def twig(c,points,width,tone,d=.012):
        c.add(stroke(points,width),tone,d,.012,ink)

    # Three offset crown cuts share a narrow spine. Alternate open light
    # between sprays with bent whips, scored tips and double-sided ink.
    tree=group('old_willow')
    sprays=[
        [(-.98,1.81,.95),(-.62,2.12,.82),(.24,2.16,.66),(.73,1.91,1.04)],
        [(-.82,1.74,1.12),(-.34,2.01,.81),(.19,2.32,.64),(.72,2.07,.97)],
        [(-.77,2.07,.96),(-.19,2.24,.71),(.45,1.92,.83),(.88,1.67,.91)],
    ]
    for layer,branches in enumerate(sprays):
        c=Card()
        lean=[-.188,-.064,-.069][layer]
        if layer==0:
            stem=[(-.354,0),(-.147,.138),(-.195,.338),(-.28,.432),(-.239,.51),
                  (-.32,.82),(-.349,.91),(-.304,1.09),(-.408,1.25),
                  (-.32,1.223),(-.255,1.295),(-.173,1.24),(-.086,1.311),
                  (-.033,1.217),(.05,1.161),(-.114,1.083),(-.133,.846),
                  (-.069,.593),(.022,.526),(-.006,.46),(.01,.324),
                  (.092,.137),(.315,.044),(.374,0)]
        else:
            stem=[(-.151,0),(-.055,.178),(-.08,.56),(-.14,.852),(-.12,1.21),
                  (.01,1.16),(-.041,.839),(.029,.377),(.045,.154),(.154,0)]
        c.profile(stem,'846041' if not layer else '765036',.023,.009)
        if not layer:
            with c.paired():
                for j in range(6):
                    x=-.16+j*.029
                    c.add(stroke([(x*1.35+.076,.07),(x+.04,.32),(x-.056,.62),
                                  (x-.13,.89),(x-.11,1.121)],.012),
                          light if j%2 else '513f30',.014)
                c.add([(-.217,.456),(-.184,.596),(-.149,.523),(-.117,.345),(-.146,.297)],
                      '473325',.016)
                for i in range(19):
                    y=rng.uniform(.19,1.08)
                    x=-min(.236,.23*y)+rng.uniform(-.065,.068)
                    c.add(oval(x,y,.024,.038,.24,6),rng.choice(['645336','996a41','94854a']),.018)
        for j,(x,y,length) in enumerate(branches):
            side=1 if x>lean else -1
            a=(lean,1.072+.056*(j%3))
            b=(lean*.58+x*.42,1.325+.18*rng.random())
            d=.018+j*.009
            shoulder=(x-.14*side,y-.112)
            twig(c,[a,b,shoulder,(x,y-.009)],.037,bark,d)
            # Each joined fan splits into staggered, narrow, downward tapers.
            count=5
            w=.347+rng.uniform(-.044,.034)
            shade=rng.choice(['78934f','8a9e56','8da967','799156','a0b767','a8b969'])
            tips=[length*(.72+.46*rng.random()) for _ in range(count)]
            def point(u,v):
                return (x+w*u+side*(.109*(1-(1-min(v*2,1))**2))+.049*sin(v*4+u)-.051*v*v,
                        y+.061-.44*u*u-v)
            edge=[point(i/12,0) for i in range(-6,7)]
            for k in range(count):
                u=.5-k/count
                end=tips[k]
                edge.extend([point(u,.135),point(u-.023,end*.58),point(u-.097,end),
                             point(u-.166,end*.64),point(u-.2,.132+rng.random()*.096)])
            c.add(edge,shade,d+.007,.012,'586437')
            for k,end in enumerate(tips):
                u=.4-k/count
                line=[point(u,end*t*.11) for t in range(9)]
                for depth in (d+.009,d-.007):
                    c.add(stroke(line,.009),'60793d',depth)
                    for n in range(4):
                        v=end*(.135+.134*n)
                        s=.112 if (k+n)%2 else -.112
                        c.add([point(u,v),point(u+.7*s,v+.037),point(u+s,v+.093),
                               point(u+.26*s,v+.073)],'b4be72' if n%3 else '68803f',depth+.0005)
        obj=c.export('pollard_'+str(layer))
        obj.parent=tree
        obj.rotation_euler.z=[0,1.01,-1.09][layer]
        obj['layer']=layer
        obj['delay']=layer*.113

    # Low earth wall with a paper cap, grasses and individual plaster repairs.
    wall=hinges(group('earth_wall'),'earth_')
    c=Card()
    c.profile([(-.5,0),(.5,0),(.5,.354),(.39,.367),(.31,.348),(.035,.372),(-.5,.347)],'c6a576',.085)
    with c.paired():
        for i in range(30):
            x=rng.uniform(-.47,.42)
            y=rng.uniform(.03,.31)
            c.add(stroke([(x,y),(x+rng.uniform(.015,.065),y+.003)],.011),'aa865d',.044)
        c.add(rectangle(-.5,.324,1.,.029),'806043',.047)
    wall(c,'face',0,0)
    c=Card()
    c.profile(rectangle(-.503,0,1.006,.13),'977452',.023)
    wall(c,'cap',0,-.065,height=.365)

    # Ox flank pair joined by chest, top and tail pieces.
    for rest in (False,True):
        c=Card()
        h=.14 if rest else .36
        side=[(-.38,h+.015),(-.365,h+.204),(-.215,h+.282),(.238,h+.269),
              (.363,h+.197),(.337,h-.011),(.167,h-.092),(-.222,h-.088)]
        with c.paired():
            c.outline(side,'b17b45' if rest else 'c59760',.155,.022)
            c.add(stroke([(-.25,h+.218),(.073,h+.22),(.25,h+.199)],.018),'dabb83',.157)
            for x in (-.23,.235):
                leg=[(x-.04,h+.04),(x-.052,h*.51),(x-.019,.005),(x+.05,0),(x+.036,h)]
                if rest:
                    leg=[(x-.15,.005),(x-.09,.052),(x+.036,.166),(x+.086,.13),(x+.063,.015)]
                c.outline(leg,'a07549',.163,.021)
                c.add(rectangle(x-.039,.004,.086,.046),'56413a',.165)
        for i,(x,y) in enumerate(side):
            X,Y=side[(i+1)%len(side)]
            c.panel([(x,y,-.15),(X,Y,-.15),(X,Y,.15),(x,y,.15)],'af804d' if rest else 'd4ad73')
        twig(c,[(.3,h+.186),(.398,h+.21),(.38,.069)],.029,ink)
        c.turn(0,pi/2)
        c.export('ox_rest' if rest else 'ox_stand')
    c=Card()
    c.profile([(-.139,.113),(-.096,-.129),(-.065,-.185),(.071,-.185),(.113,-.072),(.134,.108)],
              'ac7544',.157,.009)
    for s in [-1,1]:
        c.profile([(s*.089,.07),(s*.21,.103),(s*.236,.178),(s*.188,.139),(s*.079,.134)],'70513b',.022)
        c.add(oval(s*.137,.054,.079,.033,s*.24,9),'8f6443',.06,.02)
        c.add(oval(s*.065,.024,.012,.016,0,8),'3e312a',.083)
    c.add(oval(0,-.119,.106,.056,0,10),'665043',.093,.02)
    for s in [-1,1]:
        c.add(oval(.04*s,-.119,.011,.008,0,6),ink,.095)
    c.export('ox_face')

    # The screen, side curtains and rails form a rigid load carried on two poles.
    c=Card()
    for s in [-1,1]:
        c.profile(rectangle(.159*s-.012,.398,.024,.025),bark,1.48)
        c.add(rectangle(-.19,.222,.38,.637),'805240',s*.241,.013,ink)
        for j in range(6):
            c.add(rectangle(-.164+j*.056,.266,.048,.529),['9a5a3c','bc8151'][j%2],s*.26,.009)
        for h in [.227,.41,.77,.835]:
            c.add(rectangle(-.202,h,.404,.025),'61412f',s*.278,.013)
        start=len(c.vertices)
        c.profile(rectangle(-.254,.221,.508,.632),'8f583a',.018)
        with c.paired():
            c.add(rectangle(-.203,.274,.406,.481),'376459',.013)
            for j in range(7):
                c.add(rectangle(-.19+j*.056,.31,.029,.41),'5e8069',.015)
            for h in [.276,.538,.73,.814]:
                c.add(rectangle(-.246,h,.492,.021),'dcc08b',.019)
            for x in [-.238,.21]:
                c.add(rectangle(x,.215,.027,.65),'57382d',.02)
        c.turn(start,pi/2,.193*s)
        c.panel([(-.248,.84,.313*s),(.248,.84,.313*s),(.153,.977,.19*s),(-.153,.977,.19*s)],'785843')
        c.panel([(.248*s,.84,-.313),(.248*s,.84,.313),(.153*s,.977,.19),(.153*s,.977,-.19)],'997248')
    c.panel([(-.153,.977,-.19),(-.153,.977,.19),(.153,.977,.19),(.153,.977,-.19)],'b68d53')
    c.panel([(-.2,.226,-.25),(-.2,.226,.25),(.2,.226,.25),(.2,.226,-.25)],'62412d')
    for j in range(10):
        start=len(c.vertices)
        x=rng.uniform(.27,.4)
        y=rng.uniform(.978,1.123)
        twig(c,[(.03,.948),(.192,1.028),(x,y)],.011,'55472a')
        for k in range(6):
            u=k/6
            c.add(oval(.176+u*(x-.165),1.03+(y-1.03)*u,.056,.019,.76*(-1)**k,6),
                  rng.choice(leaves),.019,.007)
        if j%2:c.add(oval(.2,1.044,.027,.027,0,7),'ce805b',.032,.01)
        c.turn(start,j*pi/5)
    c.export('branch_litter')

    c=Card()
    c.profile(rectangle(-.109,-.15,.218,.221),'966044',.173,.008,'976538')
    with c.paired():
        c.add(rectangle(-.114,.016,.228,.042),'c6965d',.091)
        c.add(rectangle(-.012,-.145,.024,.225),'664233',.094)
    c.export('bundle')
