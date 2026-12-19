"""Small folded figures for embedded groups. Retain each scene's gesture and contact points."""
from math import cos, sin, tau


def draw_body(c, pt, coat, trousers, *, hat=None, lean=0, half=False, sash=None,
              shoulder=None, bearded=False, bare=False, stride=.02, seated=False,
              crossed=False, child=False, turn=0, apron=False, shouting=False, head_card=None):
    """Coordinates in metres, +Z forward. pt transforms to the host asset's frame."""
    shoulder = shoulder if shoulder is not None else (.30 if half else .46)
    dark, hair, skin = '362e29', '392e2a', 'edb98b' if not bare else 'cc906b'
    child = child or hat == 'child'
    head = shoulder + (.071 if child else .063)
    sash = sash or ('ac4935' if child else '344c60' if apron else '6d4633')
    waist = shoulder - .156
    hem = max(.004, shoulder - (.258 if seated or half else .265))

    def front(points, depth, color):
        c.panel([pt(u,v,depth) for u,v in points],color)

    def rings(rows, colors, n=8, x=0):
        last=None
        for i,(y,w,d,z) in enumerate(rows):
            ring=[pt(x+w*sin(tau*(j+.5)/n),y,z+d*cos(tau*(j+.5)/n)) for j in range(n)]
            if not i:
                c.panel(ring[::-1],colors[0])
            else:
                for j in range(n):
                    c.panel([last[j-1],last[j],ring[j],ring[j-1]],colors[i-1])
            last=ring
        c.panel(last,colors[-1])

    if not half and not seated and not crossed:
        for side in (-1,1):
            foot=side*stride
            rings([(0,.025,.045,foot+.013),(.016,.026,.046,foot+.013),
                   (.037,.021,.031,foot),(.059,.026,.026,foot),
                   (.115,.029,.025,foot*.58),(.235,.033,.037,0)],
                  ['ac8864',dark,'736151',trousers,trousers],6,.037*side)

    # Sheet edges and diagonal lapels laid on the tapered chest plane.
    chest=skin if bare else coat
    rings([(hem,.091,.061,0),(hem+.011,.090,.06,.002),
           (waist,.069,.049,lean*.31),(waist+.021,.071,.051,lean*.38),
           (shoulder-.023,.089,.056,lean),(shoulder,.046,.035,lean)],
          [sash,coat,sash,chest,chest])
    c.panel([pt(-.056,waist,.049+lean*.31),pt(-.022,waist,.049+lean*.31),
             pt(-.043,hem+.01,.056),pt(-.062,hem+.012,.054)],sash)
    if apron:
        for side in (-1,1):
            c.panel([pt(0,waist,.05+lean*.31),pt(side*.064,waist,.027+lean*.31),
                     pt(side*.076,.125,.052),pt(0,.125,.077)],'39576f')
            c.panel([pt(0,.136,.078),pt(side*.076,.136,.053),
                     pt(side*.076,.143,.053),pt(0,.143,.078)],'b9ae8e')
    for side in [-1,1]:
        z1,z2=lean+.056,lean*.38+.054
        if bare and side>0:
            continue
        c.panel([pt(side*.05,shoulder-.013,z1),pt(side*.03,shoulder-.008,z1),
                 pt(-side*.037,waist+.022,z2),pt(-side*.052,waist+.022,z2)],
                'f4e1b8' if side<0 else 'b8a181')
    # Neck, cut cheeks, broader forehead, ink hair with a lower rear hairline.
    if head_card is not None:
        c = head_card
    hz=lean+.016
    body_pt=pt
    def turned(x,y,z):
        return body_pt(x*cos(turn)+(z-hz)*sin(turn),y,hz-x*sin(turn)+(z-hz)*cos(turn))
    pt=turned
    hw=.073 if child else .057
    rings([(shoulder-.02,.026,.023,lean),(head-.045,.029,.031,hz),
           (head-.022,hw,.05,hz),(head+.035,hw,.053,hz),
           (head+.044,hw*1.04,.054,hz),(head+.064,hw*.77,.043,hz-.006)],
          [skin,skin,skin,hair,hair])
    rings([(head-.028,.046,.018,hz-.033),(head+.033,hw,.026,hz-.033)],[hair],6)
    for side in (-1,1):
        x=side*(.016 if child else .013)
        z=hz+.05
        if child or apron:
            front([(x-.007,head+.001),(x,head+.011),(x+.007,head+.001),
                   (x,head+.005)],z,dark)
            front([(x-.006,head-.008),(x+.006,head-.008),(x+.006,head-.003),
                   (x-.006,head-.003)],z,'d88976')
        else:
            front([(x-.004,head),(x+.004,head),(x+.004,head+.011),(x-.004,head+.011)],z,dark)
        front([(x-.008,head+.016),(x+.008,head+.018),(x+.008,head+.022),(x-.008,head+.020)],z,dark)
        # Sideburn and ear.
        rings([(head-.014,.006,.008,hz),(head+.012,.008,.011,hz)],['dca07f'],5,side*hw*.91)
    c.panel([pt(-.004,head+.004,hz+.05),pt(.005,head+.004,hz+.05),pt(0,head-.009,hz+.062)],'cf8863')
    front([(-.010,head-.014),(0,head-(.026 if shouting or apron or child else .017)),(.01,head-.014),(0,head-(.018 if child or apron else .012))],hz+.049,'893f32')
    if bearded:
        front([(-.036,head-.012),(0,head-.022),(.036,head-.012),(.012,head-.082),(-.015,head-.073)],hz+.052,'645748')
    if hat in ('straw','wide_felt'):
        r=.15 if hat=='straw' else .114
        brim='bd9157' if hat=='straw' else dark
        rings([(head+.046,r,.94*r,hz),(head+.057,r,.94*r,hz),
               (head+.112,.022,.021,hz)],['96714f',brim],10)
    elif hat in ('cap','futou','tall','official'):
        rise=.112 if hat in ('tall','official') else .09
        rings([(head+.032,.061,.057,hz),(head+.046,.061,.057,hz),
               (head+.066,.056,.05,hz),(head+rise,.038,.033,hz-.013)],
              ['574941','2d2c32','373438'])
        if hat in ('official','futou'):
            front([(-.16,head+.062),(.16,head+.062),(.16,head+.08),(-.16,head+.08)],hz-.032,dark)
    else:
        for dx in (-.039,.039) if child else (0,):
            rings([(head+.05,.019,.018,hz-.016),(head+.061,.024,.023,hz-.016),
                   (head+.085,.025,.023,hz-.02),(head+.096,.012,.013,hz-.019)],
                  ['ac4935' if child else '92734c',dark,hair],6,dx)


def sleeve(c, xform, start, wrist, cloth, skin='edb98b', trim='d8c6a5'):
    """Taper the sleeve, trim and palm around the original gesture's axis (+X facing)."""
    from mathutils import Vector
    a, b = Vector(start), Vector(wrist)
    axis = (b-a).normalized()
    across = axis.cross(Vector((0,0,1))).normalized()
    normal = across.cross(axis)
    last = None
    for center, r, color in [(a-axis*.009,.022,cloth),(a.lerp(b,.64),.027,cloth),
                             (b-axis*.011,.026,cloth),(b,.026,trim),(b+axis*.006,.016,skin),
                             (b+axis*.026,.014,skin),(b+axis*.033,.009,skin)]:
        ring = [xform(*(center+r*(across*sin(tau*j/6)+normal*cos(tau*j/6)))) for j in range(6)]
        if last:
            for j in range(6):
                c.panel([last[j-1],last[j],ring[j],ring[j-1]],color)
        else:
            c.panel(ring[::-1],color)
        last=ring
    c.panel(last,skin)


def trouser_leg(c, hip, seated=False):
    """Leg in the -X facing rigs. Preserve the original hip pivot for walking."""
    steps = [(0,0,.033,.032)]
    if seated:
        steps += [(-.078,-.026,.035,.03),(-.093,-.054,.027,.026)]
    x = -.093 if seated else 0
    steps += [(x,-hip+.062,.029,.025),(x,-hip+.04,.025,.023),
              (x-.011,-hip+.026,.042,.025),(x-.013,-hip+.01,.046,.026),
              (x-.013,-hip,.045,.026)]
    previous=None
    for i,(x,y,w,d) in enumerate(steps):
        ring=[(x+w*cos(j*tau/8),y,d*sin(j*tau/8)) for j in range(8)]
        if previous:
            color={4:'88705a',3:'362e29',2:'362e29',1:'b89a71'}.get(len(steps)-i,'483e39')
            for j in range(8):
                c.panel([previous[j-1],previous[j],ring[j],ring[j-1]],color)
        else:
            c.panel(ring,'483e39')
        previous=ring
    c.panel(previous[::-1],'b89a71')
