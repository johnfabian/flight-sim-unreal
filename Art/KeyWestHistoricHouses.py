"""Two original, footprint-aligned house museums for the Key West flyover.

HABS FL-177 and FL-192 document the architecture. Roof eaves, floor heights,
paint, opening positions and porch depths are fitted to the mapped roofprints.
Only original geometry and the project's existing materials are exported.
"""
import math
import json
from pathlib import Path
import random

from KeyWestArchitecture import _Facade, _Geometry, _Safety, _edges, _overlaps
from KeyWestRoofscape import _quad
from KeyWestWaterfrontBlock import GLASS, METAL, STONE, WOOD, ccw, center

AUDUBON = 'way/337780988/0'
OLDEST = 'way/495297681/0'
SELECTED_IDS = frozenset((AUDUBON, OLDEST))
SURVEYS = {
    AUDUBON: ('HABS FL-177', 'https://tile.loc.gov/storage-services/master/pnp/habshaer/fl/fl0100/fl0137/data/fl0137data.pdf',
              'https://audubonhouse.org/about/audubon-house/'),
    OLDEST: ('HABS FL-192', 'https://tile.loc.gov/storage-services/master/pnp/habshaer/fl/fl0100/fl0153/data/fl0153data.pdf',
             'https://www.oirf.org/'),
}
PAINT = (.74, .729, .65)
WHITE = (.84, .83, .76)
DARK_GREEN = (.034, .113, .079)
BLACK = (.033, .046, .046)
METAL_ROOF = 'KWO_StandingSeam'
ROOT = Path(__file__).resolve().parents[1]
GARDEN_URLS = {AUDUBON:'https://audubonhouse.org/about/gardens/',
               OLDEST:'https://www.oirf.org/tom-majors-garden'}
COUNTY = 'https://mcgis4.monroecounty-fl.gov/public/rest/services/Parcels/MapServer/0'


def frontage(building):
    """Use the documented southwest and northeast street faces respectively."""
    ring = ccw(building['outer'])
    sign = -1 if building['id'] == AUDUBON else 1
    def street_score(edge):
        (n, e), (nn, ee) = edge
        return sign * ((ee - e) - (nn - n)) / math.dist(*edge)
    start, end = max(_edges(ring), key=street_score)
    width = math.dist(start, end)
    along = tuple((b - a) / width for a, b in zip(start, end))
    inside = (-along[1], along[0])
    depth = max(sum((v - s) * d for v, s, d in zip(p, start, inside)) for p in ring)
    return start, along, inside, width, depth


def siding(f, bottom, top, pitch=.15):
    # Each board overlaps the next. The lip catches direct sun at shallow angles.
    courses = max(1, round((top-bottom)/pitch))
    for i in range(courses):
        z = bottom + (top-bottom)*i/courses
        next_z = bottom + (top-bottom)*(i+1)/courses
        tone = 1 - .017 * ((i * 7) % 3)
        f.face([(0,.019,z), (f.length,.019,z), (f.length,0,next_z),
                (0,0,next_z)], WOOD, tuple(c*tone for c in PAINT))
        f.face([(0,0,z), (f.length,0,z), (f.length,.019,z), (0,.019,z)], WOOD, PAINT)


def sash(f, x, z, width, height, shutters=None, pane_columns=3):
    left, right = x-width/2, x+width/2
    glass = (.046,.087,.097) if int(x*9) % 3 else (.067,.094,.093)
    _quad(f,left,right,.031,z,z+height,GLASS,glass)
    # Proud casings, real sill, meeting rail and fine six-over-six muntins.
    for side in (left-.047,right+.047):
        f.box(side,.073,z+height/2,.094,.12,height+.14,WOOD,WHITE)
    f.box(x,.073,z+height+.06,width+.19,.12,.12,WOOD,WHITE)
    f.box(x,.10,z-.045,width+.25,.19,.09,WOOD,WHITE)
    for i in range(1,pane_columns):
        t = left + width*i/pane_columns
        _quad(f,t-.013,t+.013,.039,z,z+height,WOOD,WHITE)
    for i in (1,2,3):
        dz = .026 if i == 2 else .014
        mid = z+height*i/4
        _quad(f,left,right,.041,mid-dz,mid+dz,WOOD,WHITE)
    if shutters:
        tint, louvred = shutters
        for side in (-1,1):
            w = width*.46
            t = x+side*(width/2+.12+w/2)
            f.box(t,.060,z+height/2,w,.068,height,WOOD,tint)
            edge = tuple(c*1.32 for c in tint)
            if louvred:
                for i in range(8):
                    h = z+height*(i+.8)/8.8
                    _quad(f,t-w*.39,t+w*.39,.098,h,h+.035,WOOD,edge)
            else:
                for frac in (.25,.75):
                    mid = z+height*frac
                    _quad(f,t-w*.36,t+w*.36,.098,mid-height*.195,mid+height*.195,
                          WOOD,tuple(c*.77 for c in tint))


def doorway(f, x, floor, double=False):
    width = 1.47 if double else .96
    height = 2.25 if double else 2.08
    f.box(x,.060,floor+height/2,width,.09,height,WOOD,BLACK)
    ends = (x-width*.25,x+width*.25) if double else (x,)
    for mid in ends:
        panel_width = width/(len(ends)*1.32)
        for fraction in (.24,.70):
            f.box(mid,.112,floor+height*fraction,panel_width,.042,height*.35,WOOD,
                  (.067,.076,.071))
    for sign in (-1,1):
        t = x+sign*(width/2+.06)
        f.box(t,.072,floor+height/2,.11,.12,height+.10,WOOD,WHITE)
        if double:
            sash(f,t+sign*.26,floor+.40,.29,1.65,pane_columns=1)
    f.box(x,.078,floor+height+.05,width+.18,.14,.10,WOOD,WHITE)


def rail(f, start, end, bottom):
    length = end-start
    mid = (end+start)/2
    for level,wide,high in ((.12,.090,.086),(.86,.13,.085)):
        f.box(mid,0,bottom+level,length,wide,high,WOOD,WHITE)
    count = max(2,round(length/.19))
    for i in range(count):
        f.box(start+(i+.5)*length/count,0,bottom+.49,.040,.052,.71,WOOD,PAINT)


def gallery(g, width, depth, floor, beam, front, return_depth, bays, stairs_at_start):
    y = .16 if front else depth-.16
    f = _Facade(g,(0,y),(width,y)) if front else _Facade(g,(width,y),(0,y))
    stations = [.23+(width-.46)*i/bays for i in range(bays+1)]
    for t in stations:
        f.box(t,0,(floor+beam)/2,.22,.22,beam-floor,WOOD,WHITE)
        for z,w,h in ((floor+.09,.29,.18),(beam-.16,.27,.09),(beam-.062,.34,.115)):
            f.box(t,0,z,w,w,h,WOOD,PAINT)
    for a,b in zip(stations,stations[1:]):
        rail(f,a+.105,b-.105,floor)
    f.box(width/2,0,beam+.065,width,.24,.13,WOOD,WHITE)
    # Openings at the first-floor ends lead to the side stairs. Upper galleries
    # need guardrails along both returns as well as the street-facing edge.
    back = y + (1 if front else -1)*return_depth
    for side in (.23,width-.23):
        side_f = _Facade(g,(side,y),(side,back))
        if floor > 1 or (side == .23) != stairs_at_start:
            rail(side_f,.105,side_f.length-.02,floor)
        else:
            for step in range(4):
                x = -.15-.29*step if stairs_at_start else width+.15+.29*step
                h = floor*(4-step)/5
                g.box((x,(y+back)/2,h/2),(.29,return_depth-.12,h),STONE,(.53,.51,.46))


def foundation(g, width, depth, floor, audubon):
    trim = DARK_GREEN if audubon else (.29,.325,.33)
    g.box((width/2,depth/2,(floor-.12)/2),(width,depth,floor-.12),STONE,trim)
    g.box((width/2,depth/2,floor-.08),(width+.07,depth+.07,.16),WOOD,PAINT)
    for a,b in _edges([(0,0),(width,0),(width,depth),(0,depth)]):
        f = _Facade(g,a,b)
        bays = max(2,round(f.length/2.3))
        for i in range(bays):
            t = f.length*(i+.5)/bays
            grate = f.length/bays-.35
            _quad(f,t-grate/2,t+grate/2,.010,.13,floor-.19,WOOD,tuple(c*.45 for c in trim))
            for j in range(1,12):
                slat = t+grate*(j/12-.5)
                _quad(f,slat-.022,slat+.022,.020,.13,floor-.19,WOOD,trim)


def roof_slab(g, x0, x1, y0, y1, z0, z1, material, tint, thickness=.10):
    top = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)]
    g.face(top,material,tint)
    for a,b in _edges(top):
        g.face([(*a[:2],a[2]-thickness),(*b[:2],b[2]-thickness),b,a],WOOD,WHITE)
    g.face([(*p[:2],p[2]-thickness) for p in reversed(top)],WOOD,PAINT)


def gabled_dormer(g, x, face_y, into, w, roof_z, slope, cheek_height, mat, tint):
    """A gable with tapered cheeks and a roof ending exactly on the main slope."""
    front_curve = roof_z(face_y)
    brow = front_curve+cheek_height
    peak = brow+w*.31
    # The deep end of each roof plane is clipped on the main-roof intersection.
    flank_y = face_y+into*cheek_height/slope
    crest_y = face_y+into*(peak-front_curve)/slope
    left, right = x-w/2, x+w/2
    f = _Facade(g,(left,face_y),(right,face_y)) if into==1 else _Facade(g,(right,face_y),(left,face_y))
    f.face([(0,0,front_curve-.025),(w,0,front_curve-.025),(w,0,brow),
            (w/2,0,peak),(0,0,brow)],WOOD,PAINT)
    sash(f,w/2,front_curve+.09,w*.64,cheek_height-.19,pane_columns=2)
    for edge in (left,right):
        points = [(edge,face_y,front_curve-.025),(edge,flank_y,brow),(edge,face_y,brow)]
        if (edge==left) == (into==1):
            points.reverse()
        g.face(points,WOOD,PAINT)
    for edge in (left,right):
        pts = [(edge,face_y-into*.09,brow+.05),(x,face_y-into*.09,peak+.05),
               (x,crest_y,peak+.05),(edge,flank_y,brow+.05)]
        if (edge==right) == (into==1):
            pts.reverse()
        g.face(pts,mat,tint)
    for t0,t1,h0,h1 in ((0,w/2,brow,peak),(w/2,w,peak,brow)):
        f.face([(t0,.095,h0-.06),(t1,.095,h1-.06),(t1,.095,h1+.05),
                (t0,.095,h0+.05)],WOOD,WHITE)


def house(g, width, depth, audubon, south_at_start):
    floor = .78 if audubon else .83
    porch = 1.85 if audubon else 1.95
    rear = depth-porch if audubon else depth-.12
    eave = 7.32 if audubon else 3.63
    ridge = 10.32 if audubon else 6.96
    slope = (ridge-eave)/(depth/2)
    roof_z = lambda y: ridge-abs(y-depth/2)*slope
    sides = [(0,porch),(width,porch),(width,rear),(0,rear)]
    foundation(g,width,depth,floor,audubon)
    for i,(a,b) in enumerate(_edges(sides)):
        f = _Facade(g,a,b)
        # Wide gable ends, or sheltered front and rear wall.
        top = roof_z(a[1])-.10 if i in (0,2) else min(roof_z(p[1]) for p in (a,b))-.10
        siding(f,floor,top)
        if i in (1,3):
            apex_t = abs(depth/2-a[1])
            gable = [(0,0,top),(f.length,0,top)]
            if roof_z(b[1])-.10 > top+.0001:
                gable.append((f.length,0,roof_z(b[1])-.10))
            gable.append((apex_t,0,ridge-.10))
            if roof_z(a[1])-.10 > top+.0001:
                gable.append((0,0,roof_z(a[1])-.10))
            f.face(gable,WOOD,PAINT)
            sash(f,apex_t,top+.21,.63,.88,(DARK_GREEN if audubon else BLACK,True))
        floors = (floor,3.97) if audubon else (floor,)
        for level,z in enumerate(floors):
            shutter = (DARK_GREEN if audubon else BLACK, bool(level) or not audubon)
            if i in (0,2):
                for fraction in (.15,.32,.68,.85):
                    sash(f,f.length*fraction,z+.53,.81,1.54,shutter)
                doorway(f,f.length*.50,z,audubon and level==0)
            else:
                for fraction in (.24,.72):
                    sash(f,f.length*fraction,z+.56,.85,1.40,shutter)
    for x,y in sides:
        g.box((x,y,(floor+roof_z(y)-.12)/2),(.13,.13,roof_z(y)-floor-.12),WOOD,WHITE)
    for front in ((True,False) if audubon else (True,)):
        levels = [(floor,3.73),(3.97,eave-.21)] if audubon else [(floor,eave-.19)]
        for z,beam in levels:
            gallery(g,width,depth,z,beam,front,porch-.16,4 if audubon else 5,not audubon)
            if z > 1:
                y = porch/2 if front else depth-porch/2
                g.box((width/2,y,z-.12),(width,porch+.06,.24),WOOD,PAINT)
    mat = METAL if audubon else METAL_ROOF
    tint = (.26,.29,.29) if audubon else (.44,.47,.465)
    for y0,y1 in ((-.15,depth/2),(depth/2,depth+.15)):
        roof_slab(g,-.16,width+.16,y0,y1,roof_z(y0),roof_z(y1),mat,tint)
    # Slightly raised metal seams on Duval catch glancing sun. The Audubon roof
    # has overlapping courses instead. Stop all detail at the ridge.
    if audubon:
        for i in range(1,int(depth/.32)):
            y = i*.32
            if abs(y-depth/2)<.05:
                continue
            g.face([(-.16,y,roof_z(y)+.014),(width+.16,y,roof_z(y)+.014),
                    (width+.16,y+.023,roof_z(y+.023)+.013),(-.16,y+.023,roof_z(y+.023)+.013)],
                   mat,tuple(c*.88 for c in tint))
    else:
        for i in range(1,round(width/.44)):
            x = width*i/round(width/.44)
            for y0,y1 in ((-.15,depth/2),(depth/2,depth+.15)):
                for a,b,za,zb in ((x-.019,x,0,.038),(x,x+.019,.038,0)):
                    g.face([(a,y0,roof_z(y0)+za),(b,y0,roof_z(y0)+zb),
                            (b,y1,roof_z(y1)+zb),(a,y1,roof_z(y1)+za)],mat,tint)
    front_y = 1.24 if audubon else 1.14
    for index,fraction in enumerate((.19,.50,.81)):
        w = 1.48 if audubon else (.245,.17,.12)[index if south_at_start else 2-index]*width
        h = 1.13 if audubon else (1.43 if w>2.4 else 1.15 if w>1.6 else .93)
        gabled_dormer(g,width*fraction,front_y,1,w,roof_z,slope,h,mat,tint)
        if audubon:
            gabled_dormer(g,width*fraction,depth-front_y,-1,w,roof_z,slope,h,mat,tint)
    if not audubon:
        # Watlington's side office and private entrance, visible at the north
        # gable. Its projecting bay remains clear of the adjacent mapped lot.
        wing = 1.48
        wing_front = depth*.48
        office = [(-wing,wing_front),(0,wing_front),(0,depth-.28),(-wing,depth-.28)]
        for index,(a,b) in enumerate(_edges(office)):
            if index == 1:
                continue
            f = _Facade(g,a,b)
            siding(f,.12,3.02)
            if index == 0:
                doorway(f,f.length/2,.24)
            elif index == 3:
                for t in (.27,.73):
                    sash(f,t*f.length,1.14,.76,1.08)
        roof_slab(g,-wing-.10,.04,wing_front-.12,depth-.18,3.16,3.40,METAL_ROOF,tint)


def garden_bed(g,cx,cy,rx,ry,rng):
    """A raised soil bed and a cluster of cupped bromeliad / croton rosettes."""
    soil = 'KWF_GardenSoil'
    leaf = 'KWF_StreetLeaf'
    rim = [(cx+rx*math.cos(i*math.tau/14),cy+ry*math.sin(i*math.tau/14)) for i in range(14)]
    for a,b in _edges(rim):
        g.face([(*a,.095),(*b,.095),(cx,cy,.17)],soil,(.25,.20,.12))
        g.face([(*a,.03),(*b,.03),(*b,.095),(*a,.095)],STONE,(.45,.40,.30))
    for plant in range(max(6,round(rx*ry*2.8))):
        a = rng.uniform(0,math.tau)
        rad = .64*math.sqrt(rng.random())
        x = cx+rx*rad*math.cos(a)
        y = cy+ry*rad*math.sin(a)
        size = rng.uniform(.44,.73)*min(1,rx,ry)
        palette = [(.10,.24,.086),(.15,.30,.077),(.21,.31,.14),(.20,.26,.087),(.25,.14,.07)]
        tint = rng.choice(palette)
        for j in range(8):
            a += math.tau/8+rng.uniform(-.12,.12)
            cs,sn = math.cos(a),math.sin(a)
            dx,dy = size*cs,size*sn
            tip = (x+dx*.91,y+dy*.91,.16+size*rng.uniform(.42,1.03))
            p=(x,y,.14)
            mid=(x+dx*.43,y+dy*.43,.17+size*.58)
            l=(mid[0]+dy*.16,mid[1]-dx*.16,mid[2]-.085)
            r=(mid[0]-dy*.16,mid[1]+dx*.16,mid[2]-.085)
            # A folded leaf with separately lit halves, visible from above.
            g.face([p,l,tip,mid],leaf,tint)
            g.face([p,mid,tip,r],leaf,tuple(c*1.16 for c in tint))
        if plant%3==0:
            # The colored central bracts are smaller than the green leaves.
            for j in range(5):
                a+=math.tau/5
                cs,sn=math.cos(a),math.sin(a)
                g.face([(x-.04*sn,y+.04*cs,.42),(x+.04*sn,y-.04*cs,.42),
                        (x+.13*cs,y+.13*sn,.62)],leaf,(.54,.155,.088))


def pickets(g,a,b):
    f = _Facade(g,a,b)
    for z in (.26,.68):
        f.box(f.length/2,-.025,z,f.length,.065,.085,WOOD,WHITE)
    count = max(2,round(f.length/.16))
    for i in range(count):
        t = (i+.5)*f.length/count
        f.box(t,.013,.43,.091,.053,.86,WOOD,PAINT)
        f.face([(t-.045,.040,.86),(t+.045,.040,.86),(t,.040,.97)],WOOD,WHITE)
        f.face([(t+.045,-.014,.86),(t-.045,-.014,.86),(t,-.014,.97)],WOOD,WHITE)
    for t in (0,f.length):
        f.box(t,0,.53,.13,.13,1.06,WOOD,WHITE)


def garden(g,feature,footprint,safety,occupied):
    base,u,v,w,d=frontage(footprint)
    audubon=feature==AUDUBON
    # Original layout stays inside conservative rectangles checked against
    # Monroe County parcel polygons. The garden is behind the Duval facade.
    lot=(-19,-3.3,19.7,25.8) if audubon else (-7.0,.4,15.8,53.)
    transformed=lambda x,y:(base[0]+x*u[0]+y*v[0],base[1]+x*u[1]+y*v[1])
    def clear(box):
        x0,y0,x1,y1=box
        if not (lot[0]<=x0<x1<=lot[2] and lot[1]<=y0<y1<=lot[3]):
            return False
        ring=[transformed(x,y) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        return safety.clear(ring,-1)

    if audubon:
        walks=[(-8.9,-1.9,16.2,-.65),(-8.9,-.65,-7.55,15.7),(-8.9,15.7,16.2,17.1),
               (14.8,-.65,16.2,15.7),(-14.1,21.0,3,22.3),(-14.1,10.8,-12.8,21.)]
        beds=[(-5.4,2,1.7,2.7),(-5.0,9.4,1.9,3.6),(-12.0,4,2.0,3.6),(-11.3,12.9,1.25,2.0),
              (-15.5,17.5,1.35,2.2),(-3.4,19.8,2.2,.98),(6.2,20.8,2.6,1.5),
              (7.8,14.,2.2,.80),(17.8,4.,1.15,2.2),(17.8,11.8,1.2,2.4),(-1.7,-2.5,1.6,.46)]
        trees=[(-15,4,'KWD_Palm1',.72),(-5.3,8.7,'KWD_Palm0',.58),
               (-15.8,17.5,'KWH_GumboLimbo',.55),(-2,22.7,'KWH_Seagrape',.68),
               (9.,21.7,'KWD_Palm2',.61),(17.5,19.8,'KWD_Palm0',.50),
               (-15.4,10.9,'KWH_Seagrape',.69),(17.1,4.0,'KWD_Palm0',.46),
               (-5.4,2.6,'KWH_Seagrape',.55)]
        fence=[]
    else:
        walks=[(-3.9,.47,-2.65,13.4),(-3.9,13.4,13.5,14.8),
               (12.2,14.8,13.5,29.2),(-3.9,14.8,-2.65,29.2),(-3.9,29.2,13.5,30.5),
               (-1.35,31.6,4.7,35.6)]
        beds=[(-5.65,3.6,.95,2.2),(13.85,3.05,1.05,1.8),(-5.85,9.3,.84,2.9),
              (2.9,11.7,2.05,.88),(9.65,11.7,1.55,.79),(-.1,18.3,1.35,2.7),
              (10.1,23.1,1.35,3.1),(0.3,26.1,1.40,2.05),(7.0,32.6,1.55,2.06)]
        trees=[(-4.2,6.6,'KWD_Palm0',.50),(13.7,13.1,'KWD_Palm0',.42),
               (2.0,19.0,'KWH_GumboLimbo',.70),(9.3,24.0,'KWD_Palm1',.70),
               (.0,26.4,'KWH_Seagrape',.65),(8.55,34.7,'KWH_GumboLimbo',.66),
               (6.1,42.0,'KWD_Palm0',.79)]
        fence=[(-6.85,-4.15),(-2.4,-.30),(w+.26,15.60)]
    rng=random.Random(812 if audubon else 322)
    paved=[]
    for box in walks:
        x0,y0,x1,y1=box
        if clear(box):
            g.face([(x0,y0,.066),(x1,y0,.066),(x1,y1,.066),(x0,y1,.066)],
                   'KWO_FitzpatrickBrick',(.375,.210,.144) if audubon else (.295,.195,.142))
            paved.append(box)
    plantings=[]
    for x,y,rx,ry in beds:
        box=(x-rx,y-ry,x+rx,y+ry)
        if clear(box) and not any(_overlaps(box,p) for p in paved):
            garden_bed(g,x,y,rx,ry,rng)
            plantings.append(box)
    fences=0
    for lx,rx in fence:
        if clear((lx-.075,.47,rx+.075,.65)):
            pickets(g,(lx,.55),(rx,.55))
            fences+=1
    # Conservative horizontal radii from the committed asset bounds cover
    # every yaw. Side plantings frame the house without covering its facade.
    radii={'KWD_Palm0':4.68,'KWD_Palm1':4.83,'KWD_Palm2':6.02,
           'KWH_GumboLimbo':5.36,'KWH_Seagrape':3.84}
    foliage=[]
    for x,y,asset,scale in trees:
        shifts=[(0,0)]+[(step*math.cos(j*math.tau/12),step*math.sin(j*math.tau/12))
                         for step in (1.6,3.0,4.40) for j in range(12)]
        choice=None
        for ox,oy in shifts:
            px,py=x+ox,y+oy
            if any(a-.27<px<c+.27 and b-.27<py<d+.27 for a,b,c,d in paved):
                continue
            n,e=transformed(px,py)
            r=radii[asset]*scale
            if clear((px-r,py-r,px+r,py+r)) and all(
                    math.hypot(n-nn,e-ee)>=r+rr+.16 for nn,ee,rr in occupied):
                choice=(n,e,r)
                break
        if choice is None:
            continue
        n,e,r=choice
        foliage.append(dict(asset=asset,position_m=[round(n,3),round(e,3),footprint['ground_m']+.012],
                            scale=[scale,scale,max(scale,.72)],yaw_deg=rng.randrange(360),radius_m=round(r,3)))
        occupied.append((n,e,r))
    return dict(foliage=foliage,garden_beds=len(plantings),picket_fence_runs=fences,
                garden_path_area_m2=round(sum((c-a)*(d-b) for a,b,c,d in paved),1))


def nearby_crowns():
    # Read only the earlier, independent vegetation passes for reproducibility.
    catalog=json.loads((ROOT/'Art/KeyWest/Exports/assets.json').read_bytes())
    canopy=json.loads((ROOT/'Art/KeyWestHarbour/Data/canopy.json').read_bytes())
    radii={m['asset']:m['radius_m'] for m in canopy['models']}
    radii.update(KW_Palm0=4.68,KW_Palm1=4.83,KW_Palm2=6.02)
    return [(r['position_m'][0],r['position_m'][1],radii[r['asset']]*r['scale'][0])
            for r in catalog['placements']+canopy['placements'] if r['asset'] in radii
            and -940<r['position_m'][0]<-665 and -3730<r['position_m'][1]<-3390]


def build(scene, Batch, export, existing_foliage=()):
    buildings = {b['id']: b for b in scene['buildings'] if b['id'] in SELECTED_IDS}
    if buildings.keys() != SELECTED_IDS:
        raise ValueError('Expected the mapped Audubon House and Oldest House footprints')
    reports = []
    safety = _Safety(scene)
    occupied = nearby_crowns()
    occupied.extend((p['position_m'][0],p['position_m'][1],p['radius_m']) for p in existing_foliage)
    for feature,name,street in ((AUDUBON,'AudubonHouse','205 Whitehead Street'),
                                (OLDEST,'OldestHouse','322 Duval Street')):
        b = buildings[feature]
        origin,u,v,width,depth = frontage(b)
        pivot = center(ccw(b['outer']))
        g = _Geometry()
        house(g,width,depth,feature==AUDUBON,u[0]>0)
        grounds = garden(g,feature,b,safety,occupied)
        batch = Batch()
        for pts,material,tint in g.faces:
            batch.face([(origin[0]-pivot[0]+x*u[0]+y*v[0],origin[1]-pivot[1]+x*u[1]+y*v[1],
                         b['ground_m']+z) for x,y,z in pts],material,tint)
        survey,record,operator = SURVEYS[feature]
        metadata = dict(osm_feature=feature,street=street,survey=survey,reference_urls=[record,operator,GARDEN_URLS[feature],COUNTY],
                        reconstruction='Documented massing, porch arrangement, sash and dormers. Estimated heights, colors and bay spacing fitted to the mapped roof footprint.',
                        cull_distance_m=2500,frontage_m=round(width,2),depth_m=round(depth,2),
                        dormers=6 if feature==AUDUBON else 3,triangles=g.triangles,**grounds)
        export('KWO_'+name,batch,position=(*pivot,0),role='historic_house',collision=True,metadata=metadata)
        reports.append(dict(name='KWO_'+name,**metadata))
    return reports
