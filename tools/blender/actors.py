"""Slot-together figures. Each cut has a printed face and a narrow raw edge."""
from math import pi, sin, cos


def build(Card, stroke, oval):
    def part(name, draw):
        c=Card()
        draw(c)
        # Sketch in profile facing left. Local +Z is forward in the walk rig.
        c.turn(0, pi/2)
        c.export(name)

    def body(c, mount=None):
        side=[(-.295,.083),(-.358,.23),(-.277,.298),(-.124,.153),
              (.187,.149),(.292,.108),(.314,-.013),(.257,-.082),
              (.136,-.056),(-.098,-.084),(-.235,-.053)]
        c.profile(side,'93887a',.016,.009)
        with c.paired():
            c.add([(-.311,.28),(-.279,.306),(-.14,.168),(-.19,.165)],'514439',.012)
        # Transverse card through the chest, two parallel saddle flaps,
        # then a bent strip across their tops.
        first=len(c.vertices)
        c.profile([(-.094,-.047),(-.105,.093),(0,.126),(.105,.093),(.094,-.047)],
                  'b4a38b',.018)
        c.turn(first,pi/2,-.192)
        first=len(c.vertices)
        c.profile([(-.093,-.04),(-.10,.093),(.10,.093),(.093,-.04)],
                  '97806a',.018)
        c.turn(first,pi/2,.196)
        if mount:
            # A folded saddle cloth across the two ribs. A loose horse
            # carries no passenger or baskets.
            if mount=='saddle':
                with c.paired():
                    c.outline([(-.164,.16),(.182,.16),(.146,-.035),(-.163,-.018)],'4d726c',.117,.018)
                    c.add(stroke([(-.153,.003),(.142,-.011)],.017),'e3bf8a',.12)
                    c.add(stroke([(.09,.144),(.084,-.032)],.022),'684436',.122)
                c.panel([(-.17,.16,-.116),(-.17,.16,.116),(.18,.16,.116),(.18,.16,-.116)],'845139')
            else:
                c.panel([(-.195,.144,-.098),(-.195,.144,.098),(.2,.12,.1),(.2,.12,-.1)],'867663')
            return
        # Make the whole stack once, from the blanket out to the binding.
        # Mirroring only its base depth buries the ink on the far side.
        with c.paired():
            d=.125
            c.outline([(-.142,-.034),(-.153,.172),(.177,.172),(.156,-.034)],
                      '50777a',d,.014)
            c.outline([(-.123,-.07),(-.153,.135),(.18,.135),(.154,-.07)],
                      'c59253',d+.022,.014)
            for i in range(4):
                y=-.046+i*.046
                c.add(stroke([(-.121-.006*i,y),(.145+.006*i,y)],.01),'f2cc89',d+.024)
            for j in range(7):
                x = -.111 + .041*j
                c.add(stroke([(x,-.053),(x+.012,.135)],.004),'89603c',d+.026)
            c.add(stroke([(-.153,.135),(.18,.135)],.012),'fff1c5',d+.027)
            for x in (-.075,.107):
                c.add(stroke([(x,-.066),(x,.155)],.018),'6c462f',d+.029)
            # Fold back the ends and bottom so the basket joins the blanket.
            for x,b in [(-.153,-.123),(.18,.154)]:
                c.panel([(b,-.07,.091),(b,-.07,.147),(x,.135,.147),(x,.135,.091)],'9c7040')
            c.panel([(-.123,-.07,.091),(.154,-.07,.091),(.154,-.07,.147),(-.123,-.07,.147)],'906336')
            c.panel([(-.153,.153,.153),(.18,.153,.153),
                     (.18,.221,0),(-.153,.221,0)],'dfb778')
            for x in (-.075,.107):
                c.panel([(x-.009,.154,.155),(x+.009,.154,.155),
                         (x+.009,.224,0),(x-.009,.224,0)],'765331')
        for x in (-.153,.18):
            c.panel([(x,.135,-.153),(x,.135,.153),(x,.153,.153),
                     (x,.221,0),(x,.153,-.153)],'bd8a51')
    part('donkey_body',body)

    for mount in ('saddle','loose'):
        part(mount+'_body',lambda c:body(c,mount))

    def head(c,horse=False):
        # Two cheek cards joined by one folded strip. Each ear splays
        # away from the crease so the pair separates in front view.
        profile=[(-.119,.05),(-.043,.09),(.042,.08),(.08,-.023),(-.017,-.092),
                 (-.146,-.165),(-.216,-.148),(-.23,-.109),(-.183,-.053)]
        with c.paired():
            c.outline(profile,'a39a88',.044,.012)
            c.outline([(-.183,-.053),(-.23,-.109),(-.216,-.148),(-.146,-.165),(-.117,-.116)],
                      'f7dfb2',.048,.005,.006)
            c.add(oval(-.079,.007,.016,.019),'322928',.047)
            c.add(oval(-.082,.013,.005,.006),'fff9ce',.049)
            c.add(stroke([(-.161,-.019),(-.109,-.115),(.057,.033)],.014),'a8412c',.051)
            first=len(c.vertices)
            c.outline([(-.028,.07),(-.063,.215),(-.054,.254),(-.016,.24),
                       (.023,.116),(.021,.07)],'a39a88',.044,.012,.006)
            c.add([(-.046,.228),(-.014,.1),(.006,.104),(-.029,.216)],'df9e79',.046)
            # A single planar tab keeps the inner ink above the ear on
            # both sides, regardless of how each polygon is triangulated.
            angle=-.48
            for i in range(first,len(c.vertices)):
                x,y,z=c.vertices[i]
                if horse:z=.07+.46*(z-.07)
                u,v=x+.016,y+.038
                c.vertices[i]=(u*cos(angle)-v*sin(angle)-.016,
                               u*sin(angle)+v*cos(angle)-.038-.36*(z-.08),z)
            # One nostril wraps over each crease. Independent dots on the
            # front and side would show up together at three-quarter angles.
            arc=[(sin(i*pi/8),cos(i*pi/8)) for i in range(9)]
            c.panel([(-.225+.0036*t+.014*u,-.129-.010*t,.049) for u,t in arc],'493736')
            c.panel([(-.225+.0036*t,-.129-.010*t,.049-.014*u) for u,t in arc[::-1]],'493736')
        for i,(x,y) in enumerate(profile):
            u,v=profile[(i+1)%len(profile)]
            c.panel([(x,y,-.043),(x,y,.043),(u,v,.043),(u,v,-.043)],
                    'ebd2a6' if 5<=i<=7 else '93887a')
        c.panel([(-.169,-.027,-.052),(-.169,-.027,.052),
                 (-.161,-.014,.052),(-.161,-.014,-.052)],'a8412c')
    part('donkey_head',head)

    part('horse_head',lambda c:head(c,True))

    def hoof(c):
        c.profile([(-.042,.044),(.042,.047),(.028,-.089),(.017,-.145),
                   (.026,-.264),(-.02,-.271),(-.031,-.149)],'897d6e',.029,edge_color='766352')
        c.profile([(-.021,-.255),(.026,-.261),(.031,-.299),(-.061,-.299)],
                  '4d3e36',.04,edge_color='43362f')
    part('hoof',hoof)

    def tail(c):
        c.profile([(0,.02),(.086,-.04),(.105,-.132),(.133,-.177),
                   (.121,-.221),(.082,-.18),(.061,-.053),(-.014,-.006)],
                  '5a463c',.017,edge_color='48362b')
    part('tail',tail)

    def drover(c,tone='b4673b',hat=True):
        c.outline([(-.139,-.085),(-.091,.193),(.009,.238),(.095,.195),(.145,-.083)],
                  tone,.012,.023)
        c.add(stroke([(-.114,.041),(.112,.041)],.03),'693b2a',.016)
        first=len(c.vertices)
        c.outline([(-.101,-.078),(-.065,.186),(0,.216),(.066,.187),(.101,-.08)],
                  tone,.009,.019)
        c.turn(first,pi/2)
        c.outline([(-.123,.307),(-.09,.385),(.037,.384),(.067,.29),(.013,.203),
                   (-.081,.216),(-.093,.258),(-.137,.27)],'e8ae7c',.015,.025)
        c.add(oval(-.09,.297,.01,.012),'352f32',.019)
        c.add([(-.04,.333),(.07,.336),(.073,.259),(.042,.233),(-.005,.259)],'403432',.018)
        # Both sides of the head need printed features when a walker turns.
        c.add(oval(-.09,.297,.01,.012),'352f32',-.014)
        c.add([(-.04,.333),(.07,.336),(.073,.259),(.042,.233),(-.005,.259)],'403432',-.014)
        if not hat:
            if tone!='486378':
                # The host walks towards the viewer. A transverse face and
                # folded headcloth keep a profile cut from vanishing end-on.
                first=len(c.vertices)
                c.profile([(-.064,.313),(-.052,.238),(-.026,.213),(.03,.213),
                           (.056,.239),(.063,.315)],'e7ae7e',.018,.006)
                c.profile([(-.073,.31),(-.068,.391),(0,.423),(.066,.382),
                           (.076,.31)],'454149',.022,.006)
                c.add(stroke([(-.063,.343),(.065,.343)],.012),'929187',.014)
                for x in [-.032,.032]:
                    c.add(oval(x,.282,.008,.01,0,8),'392e29',.012)
                c.turn(first,pi/2,-.076)
                first=len(c.vertices)
                c.profile([(-.063,.24),(-.075,.362),(0,.42),(.071,.373),
                           (.068,.251),(.046,.216),(-.033,.212)],'453e3f',.017,.006)
                c.turn(first,pi/2,.046)
            c.outline([(-.117,.322),(-.11,.4),(-.031,.437),(.08,.395),(.092,.313),
                       (.16,.211),(.089,.218),(.018,.323)],'424049',.027,.037)
            c.add(stroke([(-.115,.35),(.073,.34)],.016),'8c9390',.03)
            c.add(stroke([(-.083,.19),(-.022,.117),(.057,.193)],.022),'eee2c2',.02)
            return
        # A folded straw hat, not a solid cone.
        r=.146 if tone=='58776a' else .154
        for i in range(12):
            a,b=i*pi/6,(i+1)*pi/6
            c.panel([(-.018,.446,0),(-.018+r*sin(a),.353,r*cos(a)),
                     (-.018+r*sin(b),.353,r*cos(b))],['e8b961','d6a355'][i%2])
    part('drover',drover)
    for name,tone,hat in [('rear','486378',False),('host','8f553d',False),
                          ('farmer','58776a',True),('porter','847262',False),
                          ('rider','5a657c',False),('guide','975d48',False),
                          ('bearer','6b7758',False),('passenger','855951',False)]:
        part(name,lambda c: drover(c,tone,hat))

    def boot(c):
        c.outline([(-.04,0),(.042,0),(.028,-.192),(-.025,-.193)],'514439',.008,.017)
        c.outline([(-.027,-.178),(.029,-.184),(.042,-.224),(-.085,-.224),(-.088,-.207)],
                  '393031',.01,.017)
    part('boot',boot)

    def arm(c,tone='c47a42'):
        c.outline(oval(-.038,-.163,.031,.034),'f6bd87',.009,.019)
        c.outline([(-.036,.019),(.039,.013),(.059,-.15),(-.075,-.143)],
                  tone,.012,.018)
        c.add(stroke([(-.067,-.126),(.051,-.132)],.014),'f3c880',.015)
    part('sleeve',arm)
    part('blue_sleeve',lambda c: arm(c,'516879'))
    part('linen_sleeve',lambda c: arm(c,'b6a68a'))
    part('staff',lambda c: c.outline([(-.007,.079),(.007,.079),(.008,-.286),(-.008,-.286)],
                                     '7e5633',.007,.012,.004))

    def bucket(c):
        for i in range(8):
            a,b=i*pi/4,(i+1)*pi/4
            def edge(r,y):
                return [(r*cos(t),y,r*sin(t)) for t in (a,b)]
            c.panel(edge(.082,0)+edge(.105,.155)[::-1],['b67b42','c68e57'][i%2])
            for y,r in [(.025,.087),(.13,.103)]:
                c.panel(edge(r,y)+edge(r+.002,y+.012)[::-1],'69513a')
        c.add(oval(0,.11,.08,.008),'7fa59b',.041)
        c.add(stroke([(-.097,.143),(-.069,.24),(0,.265),(.071,.24),(.097,.143)],.013),'5f4330',0,.008)
    part('pail',bucket)
    part('pole',lambda c: c.outline(stroke([(-.53,-.05),(-.26,-.01),(0,0),(.26,-.01),(.53,-.05)],.026),'d5a663',.008,.015,.005))
    part('switch',lambda c: c.add(stroke([(0,0),(-.035,.18),(-.115,.34),(-.26,.43),(-.39,.444)],.012),'67442e',0,.006))

    def skiff(c):
        # Parallel side cards, a floor, two folded ends and three thwart strips.
        for side in (-1,1):
            c.outline([(-.84,.26),(-.6,.02),(.58,.02),(.82,.25),(.4,.155),(-.42,.155)],
                      '936241',side*.195,.016)
            c.add(stroke([(-.84,.26),(-.42,.155),(.4,.155),(.82,.25)],.026),'e4bc7a',side*.195+.002)
            c.panel([(.58*side,.02,-.195),(.82*side,.25,-.195),(.82*side,.25,.195),(.58*side,.02,.195)],'b28453')
        c.panel([(-.61,.04,-.19),(.61,.04,-.19),(.61,.04,.19),(-.61,.04,.19)],'654733')
        for x in (-.46,-.11,.35):
            c.panel([(x,.142,-.195),(x+.104,.142,-.195),(x+.104,.142,.195),(x,.142,.195)],'d1a06a')
        c.panel([(-.63,.195,-.146),(-.62,.195,-.112),(.53,.196,.156),(.54,.196,.12)],'d7b172')
    part('skiff',skiff)
