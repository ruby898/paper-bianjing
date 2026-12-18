"""01-04. A low thatch house, woven hurdles, stone roller and a tree with an empty nest."""
from math import pi, sin, cos, hypot, atan2
from random import Random
from parts import group, hinges


def build(Card, stroke, oval):
    rng = Random(104)
    timber, dark, lime = '805536', '49372d', 'e0c89b'

    def rect(x, y, w, h):
        return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]

    def ink(c, a, b, width, tone, d):
        c.add(stroke([a,b],width),tone,d)

    hut = hinges(group('thatch_house'), 'thatch_')
    for side in [-1,1]:
        c=Card()
        c.profile(rect(-.74,0,1.48,.676),lime,.018)
        c.add(rect(-.74,0,1.48,.103),'9d9170',.011)
        for u in [-.714,-.197,.197,.714]:
            c.add(rect(u-.023,0,.046,.678),timber,.024,.010,dark)
        c.add(rect(-.75,.605,1.5,.052),dark,.025,.011)
        if side==1:
            c.outline(rect(-.174,.012,.348,.597),'3e3730',.018)
            for j in range(5):
                c.add(rect(-.167+j*.041,.017,.038,.574),['91603e','a67349'][j%2],.025)
            for v in [.068,.412,.547]:
                c.add(rect(-.171,v,.212,.022),dark,.027)
            c.add(rect(-.189,.005,.378,.031),timber,.051,.038)
        for x in [-.46,.46]:
            c.outline(rect(x-.144,.255,.288,.241),'63533d',.017,.006)
            for j in range(-2,3):
                c.add(rect(x+j*.052-.006,.263,.012,.222),'c69968',.021)
            c.add(rect(x-.16,.23,.32,.027),timber,.031,.016)
        for j in range(23):
            x=rng.uniform(-.67,.67)
            if abs(x)>.23:
                ink(c,(x,.163),(x+.033,.167),.008,'bda176',.013)
        hut(c,'wall'+str(side),0,side*.46,yaw=0 if side==1 else pi,sign=side)
        c=Card()
        c.profile([(-.46,0),(.46,0),(.46,.676),(0,1.012),(-.46,.676)],'d5b883',.021)
        for u in [-.43,0,.43]:
            c.add(rect(u-.021,0,.042,.99 if not u else .675),timber,.02,.006)
        for u in [-1,1]:
            ink(c,(0,.992),(.45*u,.66),.043,dark,.023)
            for j in range(3):
                ink(c,(.06*u,.75+j*.044),((.25-j*.045)*u,.75+j*.044),.02,timber,.021)
        c.add(rect(-.46,.608,.92,.047),dark,.022)
        c.add(rect(-.46,.024,.92,.073),'9e8965',.013)
        hut(c,'gable'+str(side),.74*side,0,side*pi/2,delay=.08)

        # Three courses of staggered straw. Extra thickness is confined to
        # the cut outlines. The straw strokes themselves are printed ink.
        c=Card()
        length=hypot(.67,.49)
        for row,(a,b,tone) in enumerate([(0,1,'967145'),(0,.71,'ad8757'),(0,.385,'bd985e')]):
            half=.81+.118*b
            line=[(-half+2*half*j/46, b*length+rng.uniform(-.023,.038)) for j in range(47)]
            outline=[(-.81,a),(.81,a)]+line[::-1]
            d=.014*row+.009
            c.add(outline,tone,d,.012,'69482f')
            for j in range(46):
                x,y=line[j]
                p=x+half/46
                u=p/half*.808
                c.add([(u-.011,0),(u+.014,0),(p+.016,y-.012),(p-.012,y+.004)],
                      rng.choice(['cfab6e','e1c486','d8b274','ba915b','b78850']),d+.001)
                ink(c,(u+.017,0),(p+.018,y-.021),.005,'735337',d+.002)
            c.add(stroke(line,.009),'684732',d+.003)
        for t in [.23,.56,.86]:
            w=.804+.122*t
            c.add(rect(-w,t*length,2*w,.017),'705034',.049)
        for j in range(-4,5):
            ink(c,(j*.187,0),(j*.214,length*.9),.012,'916037',.051)
        c.add(rect(-.877,-.022,1.754,.059),'684832',.057,.019)
        if side>0:
            c.vertices=[(x,-y,z) for x,y,z in c.vertices]
            for f in c.faces:
                f.reverse()
        hut(c,'roof'+str(side),0,0,height=1.012,slope=atan2(.49,.67),sign=side,delay=.48)['thinFold']=True

    # One metre module. Front and back alternate at the upright ribs.
    hedge=hinges(group('wattle'), 'wattle_')
    c=Card()
    for j in range(10):
        x=-.47+j*.104
        h=rng.uniform(.274,.351)
        c.add(stroke([(x,.003),(x+rng.uniform(-.027,.027),h)],.022),
              '765233',.013,.026,'513526')
    for j in range(7):
        y=.038+j*.035
        for side in [-1,1]:
            for k in range(5):
                x=-.5+k*.2
                dy=.008*sin(k*2+j)
                c.add(stroke([(x,y+dy),(x+.1,y-dy),(x+.206,y-.008*sin(k*2+2+j))],.024),
                      ['ad8150','93673d','c19a59'][(k+j)%3],side*(.017 if (j+k)%2 else .008),.004)
    hedge(c,'screen',0,0,delay=.04)

    # The base is a stack of paper discs. The roller has two end cards
    # and a strip folded on twelve scores, all fixed while walking past.
    mill=hinges(group('stone_roller'),'stone_')
    for i in range(3):
        c=Card()
        radius=[.472,.452,.465][i]
        c.profile(oval(0,0,radius,radius,steps=24),['797567','96907c','b5ac91'][i],.037,.009)
        if i==2:
            for j in range(24):
                a=2*pi*j/24
                ink(c,(.392*cos(a),.392*sin(a)),(.449*cos(a),.449*sin(a)),.009,'716955',-.02)
            for j in range(56):
                a=rng.random()*2*pi
                r=.38*rng.random()
                c.add(oval(r*cos(a),r*sin(a),.012,.006,a,5),'938c76',-.021)
        mill(c,'course'+str(i),0,0,height=.019+i*.037,delay=i*.04)
    c=Card()
    for side in [-1,1]:
        start=len(c.vertices)
        c.profile(oval(0,.289,.18,.18,steps=12),'a09a84',.019,.014)
        with c.paired():
            c.add(oval(0,.289,.063,.063,steps=12),'6e6655',.012)
            c.add(rect(-.029,.26,.058,.058),timber,.015)
        c.turn(start,pi/2,side*.188)
    for j in range(12):
        a,b=j*pi/6,(j+1)*pi/6
        c.panel([(x,.289+.179*cos(t),.179*sin(t)) for x,t in
                 [(-.19,a),(.19,a),(.19,b),(-.19,b)]],['928e80','b1a996','a5a18c'][j%3])
    for side in [-1,1]:
        start=len(c.vertices)
        c.profile(stroke([(-.035,.292),(.29,.236)],.038),timber,.024)
        c.turn(start,pi/2,side*.22)
    c.profile(rect(-.232,.274,.464,.03),timber,.027)
    c.add(rect(-.235,.216,.47,.04),timber,-.277,.025,dark)
    mill(c,'drum',0,0,delay=.32)['flatHeight']=.018

    # A slotted silhouette with a fork well above the eaves.
    tree=group('nest_tree')
    for layer in range(2):
        c=Card()
        c.profile([(-.15,0),(-.065,.17),(-.026,.89),(.09,1.44),(.065,2.08),
                   (.13,2.22),(.177,1.35),(.069,.86),(.044,.13),(.14,0)],
                  '755239',.024)
        with c.paired():
            c.add(stroke([(-.026,.11),(.006,.856),(.116,1.41),(.102,2.02)],.024),'bc905b',.015)
        for i in range(7):
            s=1 if i%2 else -1
            y=1.06+i*.187
            x=.056 if i<2 else .11
            w=rng.uniform(.42,.82)*s*(.77 if layer else 1)
            tip=y+rng.uniform(.33,.55)
            c.add(stroke([(x,y),(x+w*.38,y+.26),(x+w,tip)],.046),'6c4c39',.012,.018,'513c2f')
            for j in range(4):
                t=.38+j*.19
                u=x+w*t
                v=y+.26+(tip-y-.26)*(t-.38)/.62
                h=rng.uniform(.115,.35)
                c.add(stroke([(u,v-.01),(u-.018*s,v+h*.7),(u+.102*s,v+h)],.02),
                      '5f4833',.012,.018)
                c.add([(u-.117,v+h),(u-.061,v+h+.076),(u+.007,v+h+.059),
                       (u+.047,v+h+.108),(u+.19,v+h+.062),(u+.216,v+h-.009),
                       (u+.086,v+h-.018),(u+.03,v+h+.011)],
                      rng.choice(['92a25f','a5b673','b3bc78','849857']),.015,.02,'5e5f3b')
        if layer==0:
            cx,cy=.35,2.245
            c.profile([(cx-.18,cy),(cx+.182,cy+.014),(cx+.108,cy-.117),
                       (cx-.111,cy-.117)],'765334',.042)
            with c.paired():
                for k in range(6):
                    ink(c,(cx-.16,cy-.014*k),(cx+.16,cy-.085+.017*k),.012,'cda26b',.023)
        ob=c.export('nest_cut'+str(layer))
        ob.parent=tree
        ob.rotation_euler.z=layer*pi/2
        ob['layer']=layer
        ob['delay']=layer*.14
