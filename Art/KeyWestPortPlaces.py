"""Original Mallory Square models for the Old Town flight approach.

The footprints and pivots come from the shared scene. Heights other than the
museum lookout, facade subdivisions, paint and roof fittings are artistic
estimates informed by the records below and the project's 2023 NAIP imagery.
No photographic pixels or downloaded meshes are incorporated in these assets.
"""
import math

from GenerateKeyWest import split_polygon
from GenerateKeyWestDetail import Batch as GeometryBatch
from KeyWestArchitecture import _Facade, _Geometry, _edges
from KeyWestRoofscape import _quad
from KeyWestWaterfrontBlock import GLASS, METAL, STONE, WOOD, ccw, center, ridge_roof, window


FEATURES = {
    'way/281907625/0': ('KWO_PortShipwreck', 'KWQ_ShipwreckMuseum'),
    'way/281907639/0': ('KWO_PortAquarium', 'KWQ_Aquarium'),
    'way/233822439/0': ('KWO_PortStorehouse', 'KWQ_NavalStorehouse'),
}
REFERENCES = {
    'KWO_PortShipwreck': ['https://www.keywestshipwreck.com/',
                         'https://www.historictours.com/key-west/shipwreck-museum'],
    'KWO_PortAquarium': ['https://www.keywestaquarium.com/aquarium-history',
                         'https://www.floridamemory.com/items/show/67777'],
    'KWO_PortStorehouse': ['https://npgallery.nps.gov/NRHP/GetAsset/NRHP/73000590_text'],
}
TIMBER, PLASTER, HARDWARE = 'KWQ_Timber', 'KWQ_Plaster', 'KWQ_Hardware'
PALE, GLASS_BLUE = (.76,.71,.57), (.023,.066,.074)
OCHRE, STONE_TRIM = (.52,.38,.215), (.64,.51,.34)


def beam(g, a, b, radius, material=TIMBER, tint=(.25,.16,.087), sides=4):
    recorder = GeometryBatch()
    recorder.rod(a,b,radius,material,sides=sides)
    for face in recorder.faces:
        g.face([recorder.vertices[i] for i in face],material,tint)


def arched_bay(f, left, right, base, spring, radius, crown, depth, walls, trim):
    """Build a wall with an actual opening, rounded soffit and inset back plane."""
    x = (left+right)/2
    for start,end in ((left,x-radius),(x+radius,right)):
        _quad(f,start,end,0,base,crown,PLASTER,walls)
    for side in (-1,1):
        edge = x+side*radius
        f.box(edge+side*.072,.009,(base+spring)/2,.144,.12,spring-base,STONE,trim)
        pts = [(edge,0,base),(edge,-depth,base),(edge,-depth,spring),(edge,0,spring)]
        f.face(pts if side<0 else pts[::-1],PLASTER,tuple(c*.68 for c in walls))
    def arc(theta,r,d):
        return (x+r*math.cos(theta),d,spring+r*math.sin(theta))
    for i in range(12):
        # Move left to right along arch. Below is open; the panel above closes
        # against its neighbours without overlapping the vertical flanks.
        a,b = math.pi*(1-i/12), math.pi*(1-(i+1)/12)
        p,q = arc(a,radius,0),arc(b,radius,0)
        f.face([p,q,(q[0],0,crown),(p[0],0,crown)],PLASTER,walls)
        f.face([q,p,arc(a,radius,-depth),arc(b,radius,-depth)],PLASTER,
               tuple(c*.65 for c in walls))
        f.face([arc(a,radius,.065),arc(b,radius,.065),
                arc(b,radius+.145,.065),arc(a,radius+.145,.065)],STONE,trim)
    _quad(f,x-radius,x+radius,-depth,base,spring+radius,PLASTER,tuple(c*.42 for c in walls))


def four_sides(g,w,d):
    return [_Facade(g,a,b) for a,b in _edges([(0,0),(w,0),(w,d),(0,d)])]


def gable_roof(g,w,d,eave,rise,color):
    mid = w/2
    for a,b,za,zb in ((0,mid,eave,eave+rise),(mid,w,eave+rise,eave)):
        strips = max(1,round(d/3.25))
        for i in range(strips):
            y0,y1 = d*i/strips,d*(i+1)/strips
            tint = tuple(c*(.962+.018*((i*7)%5)) for c in color)
            g.face([(a,y0,za),(b,y0,zb),(b,y1,zb),(a,y1,za)],METAL,tint)
            if i:
                # Raised standing seams must remain readable at approach height.
                beam(g,(a,y0,za+.016),(b,y0,zb+.016),.035,METAL,tuple(c*.83 for c in tint))
    g.box((mid,d/2,eave+rise+.025),(.17,d,.084),METAL,color)


def rect_frame(building):
    """Front is the narrow, Whitehead-facing (eastern) end of each real footprint."""
    points = ccw(building['outer'])
    corners = []
    for i,p in enumerate(points):
        prev,nxt = points[i-1],points[(i+1)%len(points)]
        v = (p[0]-prev[0],p[1]-prev[1])
        u = (nxt[0]-p[0],nxt[1]-p[1])
        if abs(v[0]*u[1]-v[1]*u[0]) > .045*math.hypot(*v)*math.hypot(*u):
            corners.append(p)
    if len(corners)!=4:
        raise ValueError(f"Expected four structural corners in {building['id']}")
    near,end = max(_edges(corners),key=lambda edge:(edge[0][1]+edge[1][1])/2)
    f = _Facade(None,near,end)
    depth = max(-sum((p[i]-near[i])*f.n[i] for i in (0,1)) for p in corners)
    return f,depth


def storehouse(g,w,d):
    # Section 7 of the National Register survey describes these surfaces,
    # arched recesses, sliding metal doors, wire-glass rooflights and cupola.
    eave,rise = 7.45,3.76
    for index,f in enumerate(four_sides(g,w,d)):
        end_wall = index%2==0
        count = 3 if end_wall else 10
        for i in range(count):
            left,right = f.length*i/count, f.length*(i+1)/count
            x = (left+right)/2
            if end_wall and i==1:
                arched_bay(f,left,right,0,3.35,2.60,eave,.82,OCHRE,STONE_TRIM)
                for side in (-1,1):
                    f.box(x+side*1.17,-.77,1.75,2.30,.08,3.48,METAL,(.19,.22,.18))
                    for j in range(4):
                        f.box(x+side*(.35+.49*j),-.719,1.76,.045,.035,3.42,METAL,(.29,.30,.24))
                f.box(x,-.69,3.59,5.05,.12,.15,HARDWARE,(.14,.14,.10))
            else:
                radius = 1.10 if end_wall else 1.71
                arched_bay(f,left,right,0,3.78,radius,eave,.46,OCHRE,STONE_TRIM)
                window(f,x,1.48,1.63,2.61,-.46)
                f.box(x,-.33,1.34,1.97,.25,.21,STONE,STONE_TRIM)
                if not end_wall:
                    f.box(left+.22,.12,3.38,.48,.32,6.76,PLASTER,(.56,.43,.266))
                    for level in (3.62,3.81):
                        f.box(x,.044,level,right-left,.16,.078,STONE,STONE_TRIM)
            if end_wall:
                # Shallow scored courses flank the recess; stop them at its
                # jamb rather than drawing lines across the door or glass.
                clear = 2.75 if i==1 else 1.25
                for j,level in enumerate((.83,1.63,2.43,3.23,4.03,4.83,5.63,6.43)):
                    for lo,hi in ((left,x-clear),(x+clear,right)):
                        _quad(f,lo,hi,.012,level,level+.029,PLASTER,(.43,.32,.204))
                        joint = lo+(hi-lo)*(.33 if j%2 else .68)
                        _quad(f,joint,joint+.023,.013,level,level+.78,PLASTER,(.455,.33,.21))
        for j in range(4):
            f.box(f.length/2,.024+j*.033,eave-.46+j*.118,f.length,.18+j*.079,.096,
                  PLASTER,STONE_TRIM)
        if end_wall:
            f.face([(0,0,eave),(w,0,eave),(w/2,0,eave+rise)],PLASTER,OCHRE)
            for x0,x1,z0,z1 in ((0,w/2,eave,eave+rise),(w/2,w,eave+rise,eave)):
                beam(g,f.point(x0,.065,z0),f.point(x1,.065,z1),.12,WOOD,STONE_TRIM)
            beam(g,f.point(w/2,0,eave+rise),f.point(w/2,0,eave+rise+.59),.078,HARDWARE,STONE_TRIM)
    gable_roof(g,w,d,eave,rise,(.49,.53,.52))
    mid = w/2
    def roof(x):
        return eave+rise*(1-abs(x-mid)/mid)
    for side in (-1,1):
        for j in range(6):
            y = d*(j+1)/7
            a,b = sorted((mid+side*2.5,mid+side*4.35))
            def panel(x0,x1,y0,y1,h,mat,tint):
                g.face([(x0,y0,roof(x0)+h),(x1,y0,roof(x1)+h),
                        (x1,y1,roof(x1)+h),(x0,y1,roof(x0)+h)],mat,tint)
            panel(a,b,y-.66,y+.66,.105,METAL,(.21,.25,.24))
            panel(a+.10,b-.10,y-.56,y+.56,.125,GLASS,(.19,.30,.31))
            panel(a+.10,b-.10,y-.025,y+.025,.14,METAL,(.31,.34,.31))
    # Raised octagon with projecting cornice, rooftop lookout and pipe handrail.
    cy,base = d*.5,eave+rise-.94
    count = 8
    def ring(radius,z):
        return [(mid+radius*math.cos(math.tau*i/count),cy+radius*math.sin(math.tau*i/count),z)
                for i in range(count)]
    for z0,z1,r0,r1,mat,tint in ((base,base+1.05,2.28,2.28,METAL,(.51,.48,.39)),
                                   (base+1.05,base+2.93,1.96,1.96,WOOD,(.56,.49,.35)),
                                   (base+2.93,base+3.23,1.96,2.25,WOOD,STONE_TRIM),
                                   (base+3.23,base+3.44,2.25,2.25,METAL,(.37,.39,.34))):
        lower,upper = ring(r0,z0),ring(r1,z1)
        for i in range(count):
            j = (i+1)%count
            g.face([lower[i],lower[j],upper[j],upper[i]],mat,tint)
        if z1 in (base+1.05,base+3.44):
            g.face(upper,mat,tint)
    for a,b in _edges([p[:2] for p in ring(1.96,0)]):
        f = _Facade(g,a,b)
        window(f,f.length/2,base+1.40,f.length*.62,1.05)
    for i,p in enumerate(ring(2.05,base+3.44)):
        top = (*p[:2],base+4.39)
        beam(g,p,top,.049,HARDWARE,(.12,.135,.12))
        beam(g,top,ring(2.05,base+4.39)[(i+1)%count],.047,HARDWARE,(.12,.135,.12))
    return dict(arched_bays=26,cupola_sides=8,rooflights=12)


GLYPHS = {'A':('0110','1001','1111','1001','1001'),
          'Q':('0110','1001','1001','1011','0111'),
          'U':('1001','1001','1001','1001','0110'),
          'R':('1110','1001','1110','1010','1001'),
          'I':('111','010','010','010','111'),
          'M':('10001','11011','10101','10001','10001')}


def aquarium_sign(f):
    letters = [GLYPHS[c] for c in 'AQUARIUM']
    scale = .146
    width = (sum(len(rows[0])+1 for rows in letters)-1)*scale
    left = (f.length-width)/2
    f.box(f.length/2,.10,4.92,width+.60,.22,1.03,WOOD,(.024,.12,.15))
    for rows in letters:
        for j,row in enumerate(rows):
            for col,painted in enumerate(row):
                if painted=='1':
                    x = left+scale*col
                    z = 5.29-scale*j
                    # The geographic N/E mesh becomes Unreal's X/Y, a
                    # left-handed view. Reflection here keeps the word readable
                    # when standing outside the real eastern entrance.
                    _quad(f,f.length-x-scale,f.length-x,.22,z-scale,z,WOOD,(.88,.84,.64))
        left += scale*(len(rows[0])+1)


def aquarium(g,w,d):
    pale = (.79,.785,.68)
    blue = (.11,.32,.355)
    eave,rise = 5.10,1.18
    for index,f in enumerate(four_sides(g,w,d)):
        if index==0:
            # Operator's historic entrance photograph: single arched portal
            # below two upper quartered casements and a softly rising parapet.
            for i in range(3):
                left,right = w*i/3,w*(i+1)/3
                x = (left+right)/2
                central = i==1
                arched_bay(f,left,right,0,2.30 if central else 2.06,
                           1.93 if central else 1.27,eave+.50,1.48 if central else .38,pale,PALE)
                if central:
                    _quad(f,x-1.87,x+1.87,-1.45,.03,2.74,WOOD,(.064,.058,.042))
                    for side in (-1,1):
                        # Partly open timber leaves recessed into the entrance.
                        start,end = f.point(x+side*1.87,-.10,0),f.point(x+side*1.18,-1.28,0)
                        gate = _Facade(g,start[:2],end[:2])
                        for k in range(9):
                            gx = gate.length*(k+.5)/9
                            gate.box(gx,0,1.14,gate.length/9-.02,.082,2.24,WOOD,(.235,.17,.097))
                        for level in (.31,1.79):
                            gate.box(gate.length/2,.06,level,gate.length,.094,.12,WOOD,(.16,.113,.069))
                else:
                    window(f,x,.68,2.05,2.20,-.38)
            for i in range(2):
                left,right = w*i/2,w*(i+1)/2
                x = (left+right)/2
                arched_bay(f,left,right,eave+.5,7.27,1.12,8.69,.32,pale,PALE)
                window(f,x,5.89,1.84,1.72,-.32)
            def height(x):
                return 8.69+1.47*math.exp(-((x-w/2)/(w*.213))**2)
            for j in range(24):
                a,b = j*w/24,(j+1)*w/24
                za,zb = height(a),height(b)
                f.face([(a,0,8.69),(b,0,8.69),(b,0,zb),(a,0,za)],PLASTER,pale)
                f.face([(a,-.38,za),(b,-.38,zb),(b,-.38,eave),(a,-.38,eave)],PLASTER,pale)
                f.face([(a,.07,za+.09),(b,.07,zb+.09),(b,-.44,zb+.09),(a,-.44,za+.09)],STONE,PALE)
                f.face([(a,.07,za-.05),(b,.07,zb-.05),(b,.07,zb+.09),(a,.07,za+.09)],STONE,PALE)
            for x in (0,w):
                face = [(x,0,eave),(x,0,height(x)),(x,-.38,height(x)),(x,-.38,eave)]
                f.face(face if x==w else face[::-1],PLASTER,pale)
            aquarium_sign(f)
        else:
            bays = 4 if index==2 else 8
            for i in range(bays):
                left,right = f.length*i/bays,f.length*(i+1)/bays
                x = (left+right)/2
                radius = (right-left)*.32
                arched_bay(f,left,right,0,2.54,radius,eave,.40,pale,PALE)
                window(f,x,.90,radius*1.62,2.30,-.40)
                f.box(x,-.15,.73,radius*1.78,.36,.17,WOOD,blue)
            f.box(f.length/2,-.015,eave-.11,f.length,.22,.16,STONE,PALE)
            if index==2:
                f.face([(0,0,eave),(w,0,eave),(w/2,0,eave+rise)],PLASTER,pale)
    gable_roof(g,w,d,eave,rise,(.60,.64,.615))
    return dict(splayed_gate_leaves=2,upper_entrance_casements=2,sign='AQUARIUM')


def lookout(g,cx,cy):
    def pt(x,y,z):
        return (cx+x,cy+y,z)
    corners = [(-1,-1),(1,-1),(1,1),(-1,1)]
    levels = [(4.9,2.88),(9.75,2.56),(14.10,2.27),(18.66,2.04)]
    for (bottom,r0),(top,r1) in zip(levels,levels[1:]):
        for (x,y),(xx,yy) in _edges(corners):
            beam(g,pt(x*r0,y*r0,bottom),pt(x*r1,y*r1,top),.255)
            beam(g,pt(x*r0,y*r0,bottom+.13),pt(xx*r1,yy*r1,top-.16),.145)
            beam(g,pt(xx*r0,yy*r0,bottom+.13),pt(x*r1,y*r1,top-.16),.121,TIMBER,(.215,.14,.081))
            beam(g,pt(x*r1,y*r1,top),pt(xx*r1,yy*r1,top),.202)
    for j in range(4):
        bottom = 8.74+j*2.48
        direction = 1 if j%2==0 else -1
        y = -.69 if j%2 else .69
        for sign in (-1,1):
            beam(g,pt(-direction*1.67,y+sign*.55,bottom-.09),
                 pt(direction*1.67,y+sign*.55,bottom+2.39),.10)
        for k in range(13):
            g.box(pt(direction*(-1.66+3.32*k/12),y,bottom+2.48*k/12),
                  (.315,1.14,.115),TIMBER,(.34,.24,.145))
        if j!=3:
            g.box(pt(direction*1.68,0,bottom+2.48),(.72,2.58,.15),TIMBER,(.29,.195,.106))
    for side in (-1,1):
        g.box(pt(0,side*2.53,18.44),(5.74,.25,.43),TIMBER,(.29,.18,.097))
        g.box(pt(side*2.53,0,18.44),(.25,5.74,.43),TIMBER,(.29,.18,.097))
        for delta in (-1.49,1.49):
            beam(g,pt(side*1.99,delta,17.06),pt(side*2.72,delta,18.43),.145)
    # Solid platform with a gap above the last stair flight.
    for k in range(19):
        x = -2.70+k*.30
        a,b = (-2.81,-1.34) if x<-1.18 else (-2.81,2.81)
        g.box(pt(x,(a+b)/2,18.59),(.287,b-a,.18),TIMBER,(.31+.014*(k%3),.213,.134))
        if x<-1.18:
            g.box(pt(x,1.51,18.59),(.287,2.60,.18),TIMBER,(.325,.218,.133))
    for (x,y),(xx,yy) in _edges(corners):
        for h,r in ((18.95,.054),(19.33,.064),(19.81,.088)):
            beam(g,pt(x*2.74,y*2.74,h),pt(xx*2.74,yy*2.74,h),r,WOOD,(.40,.29,.173))
        for k in range(8):
            t = k/8
            a,b = 2.74*(x+(xx-x)*t),2.74*(y+(yy-y)*t)
            g.box(pt(a,b,19.21),(.107,.107,1.27),TIMBER,(.36,.26,.16))
    # Two-sided folded pennant geometry; each segment uses the same wave so
    # stripes meet exactly and a flypast from either side shows the canton.
    mast = pt(2.48,2.40,22.48)
    beam(g,pt(2.48,2.40,18.43),mast,.068,HARDWARE,(.43,.42,.36),8)
    def cloth(u,v,offset=0):
        return (mast[0]+3.12*u,mast[1]+.30*math.sin(7.3*u)+offset,
                mast[2]-.12-1.64*v-.21*u+.08*u*math.sin(8*u))
    for side in (-1,1):
        for j in range(13):
            for i in range(8):
                lo,hi=i/8,(i+1)/8
                pts=[cloth(lo,(j+1)/13,.009*side),cloth(hi,(j+1)/13,.009*side),
                     cloth(hi,j/13,.009*side),cloth(lo,j/13,.009*side)]
                tint = (.073,.116,.213) if i<3 and j<7 else ((.51,.062,.049) if j%2==0 else (.80,.755,.64))
                g.face(pts if side<0 else pts[::-1],'KWQ_Canvas',tint)
        for row in range(5):
            for col in range(6-row%2):
                u,v=.026+col*.059+(row%2)*.029,.055+row*.104
                pts=[cloth(u-.010,v,.026*side),cloth(u,v+.015,.026*side),
                     cloth(u+.010,v,.026*side),cloth(u,v-.015,.026*side)]
                g.face(pts if side<0 else pts[::-1],'KWQ_Canvas',(.78,.74,.63))


def warehouse_roof(g,b,eave):
    """Split the fitted gable into standing-seam sheets, including the annex."""
    shape = _Geometry()
    roof_z = ridge_roof(shape,b,eave,.46,METAL,(.32,.32,.28))
    edge = max(_edges(ccw(b['outer'])),key=lambda pair:math.dist(*pair))
    axis = _Facade(None,*edge).u
    def along(p):
        return p[0]*axis[0]+p[1]*axis[1]
    for points,material,tint in shape.faces:
        if material!=METAL:
            g.face(points,material,tint)
            continue
        poly = [p[:2] for p in points]
        step = 1.13
        for k in range(math.floor(min(map(along,poly))/step), math.ceil(max(map(along,poly))/step)):
            start = k*step
            for lo,hi,seam in ((start,start+.042,True),(start+.042,start+step,False)):
                part = split_polygon(poly,lambda p:along(p)-lo,True)
                part = split_polygon(part,lambda p:along(p)-hi,False)
                fading = (.81 if seam else .93+.024*((k*13)%7))
                color = tuple(c*fading for c in tint)
                for a,bb in zip(part[1:-1],part[2:]):
                    p = part[0]
                    if abs((a[0]-p[0])*(bb[1]-p[1])-(a[1]-p[1])*(bb[0]-p[0]))>1e-6:
                        g.face([(*q,roof_z(q)) for q in (p,a,bb)],material,color)


def shipwreck(g,b):
    ring = ccw(b['outer'])
    eave = 5.82
    warehouse_roof(g,b,eave)
    for a,end in _edges(ring):
        f = _Facade(g,a,end)
        _quad(f,0,f.length,0,0,eave,TIMBER,(.25,.19,.129))
        boards = max(1,round(f.length/.39))
        for i in range(boards):
            x0,x1 = f.length*i/boards,f.length*(i+1)/boards
            tint = (.32+.024*(i%5),.251+.011*((i*3)%5),.169+.017*((i*7)%5))
            _quad(f,x0+.014,x1-.014,.014,.13,eave-.08,TIMBER,tint)
        f.box(f.length/2,0,eave-.11,f.length,.25,.22,TIMBER,(.23,.16,.10))
        bays = int(f.length//2.7)
        for i in range(bays):
            x=f.length*(i+.5)/bays
            window(f,x,3.66,1.19,1.41,.022)
            if i%3!=1:
                window(f,x,.88,1.30,1.78,.022)
            else:
                f.box(x,.047,1.31,1.60,.14,2.62,TIMBER,(.137,.092,.053))
                for level in (.28,2.18):
                    f.box(x,.142,level,1.57,.11,.14,TIMBER,(.29,.20,.116))
            if f.length>8:
                f.face([(x-1.14,.02,3.26),(x+1.14,.02,3.26),
                        (x+1.14,1.02,2.88),(x-1.14,1.02,2.88)][::-1],METAL,(.31,.27,.186))
                for offset in (-1.01,1.01):
                    beam(g,f.point(x+offset,.04,2.40),f.point(x+offset,.91,2.89),.081)
    # The broad main warehouse bay supports this platform; avoid the narrow
    # eastern annexes. b is already expressed in local north/east metres.
    cx = (min(p[0] for p in ring)+max(p[0] for p in ring))/2-.68
    cy = center(ring)[1]-1.42
    lookout(g,cx,cy)
    return dict(lookout_rail_m=19.81,flag_mast_m=22.48,stair_flights=4)


def build(scene,Batch,export):
    rows = {b['id']:b for b in scene['buildings'] if b['id'] in FEATURES}
    if set(rows)!=set(FEATURES):
        raise ValueError('Port landmark footprints are missing from the scene')
    report = []
    for feature,(name,former) in FEATURES.items():
        b = rows[feature]
        pivot = center(b['outer'])
        g = _Geometry()
        if former=='KWQ_ShipwreckMuseum':
            def relative(p):
                return (p[0]-pivot[0],p[1]-pivot[1])
            local = dict(b,outer=[relative(p) for p in b['outer']],
                         roof_triangles_ne=[[relative(p) for p in tri] for tri in b['roof_triangles_ne']])
            stats = shipwreck(g,local)
            def vertex(p):
                return (p[0],p[1],p[2]+b['ground_m'])
        else:
            frame,depth = rect_frame(b)
            stats = (aquarium if former=='KWQ_Aquarium' else storehouse)(g,frame.length,depth)
            def vertex(p):
                n,e,z = frame.point(p[0],-p[1],p[2]+b['ground_m'])
                return (n-pivot[0],e-pivot[1],z)
        batch = Batch()
        for points,mat,tint in g.faces:
            batch.face([vertex(p) for p in points],mat,tint)
        details = dict(osm_feature=feature,replaces_mesh=former,cull_distance_m=4300,
                       references=REFERENCES[name],**stats)
        export(name,batch,position=(*pivot,0),role='landmark_replacement',collision=True,metadata=details)
        report.append(dict(name=name,triangles=g.triangles,**details))
    return report
