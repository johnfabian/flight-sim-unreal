"""Truman Little White House, reconstructed from the National Register update.

The 2014 inventory, section 7 pp. 1–2 and exterior photographs 3–6 document
the two pent porches, shingled roof, end and cross gables, enclosed galleries,
three white chimneys, and south sundeck. The mapped footprint locates the
porches. Heights, interior opening positions, slat pitches and colors are
visual estimates. No photographs or other external textures are in the mesh.
"""
import math

from KeyWestArchitecture import _Facade, _Geometry, _edges
from KeyWestHistoricHouses import PAINT, WHITE, doorway, roof_slab, sash, siding
from KeyWestRoofscape import _quad
from KeyWestWaterfrontBlock import GLASS, METAL, STONE, WOOD, ccw, center

FEATURE = 'way/83424979/0'
SELECTED_IDS = frozenset([FEATURE])
SURVEY = 'https://npgallery.nps.gov/GetAsset/cb5743cd-bed9-469c-a4be-8c5a15345ba2/'
OPERATOR = 'https://www.trumanlittlewhitehouse.org/key-west/florida-white-house-restoration-1'
SILVER = (.63,.65,.64)
JALOUSIE = (.76,.765,.72)
FRAME = (.80,.795,.73)


def layout(building):
    ring = ccw(building['outer'])
    base,end = max(_edges(ring),key=lambda e:math.dist(*e))
    w = math.dist(base,end)
    u = tuple((b-a)/w for a,b in zip(base,end))
    v = (-u[1],u[0])
    pts = [(sum((a-b)*d for a,b,d in zip(p,base,u)),
            sum((a-b)*d for a,b,d in zip(p,base,v))) for p in ring]
    depth = max(y for x,y in pts if x<.05 or x>w-.05)
    entries = sorted((min(a[0],b[0]),max(a[0],b[0]),(a[1]+b[1])/2)
                     for a,b in _edges(pts) if min(a[1],b[1])>depth+.8 and abs(a[0]-b[0])>4)
    if len(entries)!=2 or not (35<w<40 and 11<depth<14 and v[1]<-.95):
        raise ValueError('Expected two projecting porch roofs on the Truman House west side')
    return base,u,v,w,depth,entries


def jalousies(f, start, end, bottom, top, count):
    """Open, tilted louver blades on a shaded pane; deep posts divide each bay."""
    for i in range(count):
        a = start+(end-start)*i/count
        b = start+(end-start)*(i+1)/count
        inset = .10
        tone = (.065,.085,.084) if i%4 else (.106,.133,.13)
        _quad(f,a,b,.035,bottom,top,GLASS,tone)
        for level in range(12):
            h = bottom+(top-bottom)*(level+.14)/12
            pitch = (top-bottom)/12
            f.face([(a+inset,.155,h),(b-inset,.155,h),
                    (b-inset,.058,h+pitch*.57),(a+inset,.058,h+pitch*.57)],WOOD,JALOUSIE)
        f.box(a+.034,.097,(bottom+top)/2,.075,.17,top-bottom+.09,WOOD,FRAME)
    f.box(end-.034,.097,(bottom+top)/2,.075,.17,top-bottom+.09,WOOD,FRAME)
    for z in (bottom,top):
        f.box((start+end)/2,.10,z,end-start,.18,.11,WOOD,FRAME)


def cross_gable(g, mid, y_front, width, roof_z, slope):
    bottom = roof_z(y_front)-.02
    brow,peak = bottom+.19,bottom+1.79
    f = _Facade(g,(mid+width/2,y_front),(mid-width/2,y_front))
    f.face([(0,0,bottom),(width,0,bottom),(width,0,brow),
            (width/2,0,peak),(0,0,brow)],WOOD,PAINT)
    _quad(f,width/2-.5,width/2+.5,.021,bottom+.08,bottom+.90,WOOD,(.21,.23,.225))
    for i in range(7):
        _quad(f,width/2-.45,width/2+.45,.039,bottom+.12+i*.10,bottom+.17+i*.10,WOOD,WHITE)
    for edge in (-1,1):
        x = mid+edge*width/2
        end_y = y_front-(brow-bottom)/slope
        ridge_y = y_front-(peak-bottom)/slope
        roof = [(x,y_front+.13,brow+.09),(mid,y_front+.13,peak+.09),
                (mid,ridge_y,peak+.09),(x,end_y,brow+.09)]
        if edge<0:
            roof.reverse()
        g.face(roof,METAL,SILVER)
        # The decorative verge has a cut fringe, as seen in the west photo.
        for i in range(12):
            t0 = width/2*(1+edge*i/12)
            t1 = width/2*(1+edge*(i+1)/12)
            z0 = peak+(brow-peak)*i/12
            z1 = peak+(brow-peak)*(i+1)/12
            a,b = sorted(((t0,z0),(t1,z1)))
            f.face([(a[0],.137,a[1]-.075),((a[0]+b[0])/2,.137,(a[1]+b[1])/2-.17),
                    (b[0],.137,b[1]-.075),(b[0],.137,b[1]+.09),(a[0],.137,a[1]+.09)],WOOD,WHITE)


def bench(f, x):
    f.box(x,.01,.58,1.65,.48,.10,WOOD,WHITE)
    for sign in (-1,1):
        f.box(x+sign*.67,.0,.31,.09,.39,.54,WOOD,PAINT)
    for i in range(10):
        f.box(x-.72+i*.16,-.20,.84,.088,.07,.47,WOOD,WHITE)
    f.box(x,-.20,1.08,1.64,.075,.082,WOOD,WHITE)


def model(g, width, depth, entries):
    # The approximately ten-foot one-story extension has a sun deck above.
    end_upper = width-3.05
    floor,mid,eave,ridge = .35,3.76,7.40,9.63
    end_y = depth/2
    slope = (ridge-eave)/end_y
    roof_z = lambda y: ridge-abs(y-end_y)*slope
    ring = [(0,0),(width,0),(width,depth),(0,depth)]
    g.box((width/2,end_y,floor/2),(width,depth,floor),STONE,(.49,.51,.48))
    for idx,(a,b) in enumerate(_edges(ring)):
        f = _Facade(g,a,b)
        siding(f,floor,mid-.10,.20)
        if idx==0:
            for j in range(12):
                sash(f,(j+.5)*width/12,1.18,.97,1.64)
        else:
            count = 19 if idx==2 else 6
            for j in range(count):
                x0,x1 = f.length*j/count,f.length*(j+1)/count
                if idx == 2 and any(x0<width-(a+b)/2<x1 for a,b,_ in entries):
                    doorway(f,(x0+x1)/2,floor)
                else:
                    for mul in (.20,.53):
                        lo = x0+(x1-x0)*mul
                        _quad(f,lo,lo+(x1-x0)*.31,.035,1.14,2.93,GLASS,(.071,.093,.092))
                    f.box((x0+x1)/2,.049,1.99,x1-x0-.16,.065,.060,WOOD,FRAME)
                    f.box(x0+.03,.081,1.98,.10,.12,2.08,WOOD,FRAME)
        f.box(f.length/2,.042,mid-.11,f.length,.14,.21,WOOD,WHITE)
    upper = [(0,0),(end_upper,0),(end_upper,depth),(0,depth)]
    g.box((width-1.52,depth/2,mid-.04),(3.09,depth+.14,.16),METAL,SILVER)
    for a,b in _edges([(end_upper,0),(width,0),(width,depth),(end_upper,depth)]):
        if a[0]==b[0]==end_upper:
            continue
        f = _Facade(g,a,b)
        for dz in (.16,.52,.89):
            f.box(f.length/2,0,mid+dz,f.length,.05,.047,'KWQ_Hardware',WHITE)
        for i in range(round(f.length/1.50)+1):
            f.box(f.length*i/round(f.length/1.50),0,mid+.46,.058,.064,.92,'KWQ_Hardware',WHITE)
    for idx,(a,b) in enumerate(_edges(upper)):
        f = _Facade(g,a,b)
        siding(f,mid,eave-.10,.20)
        if idx==0:
            for j in range(12):
                sash(f,(j+.5)*end_upper/12,mid+.67,.99,1.58)
        else:
            jalousies(f,.16,f.length-.16,mid+.67,eave-.26,19 if idx==2 else 6)
        if idx in (1,3):
            f.face([(0,0,eave-.10),(f.length,0,eave-.10),(f.length/2,0,ridge-.07)],WOOD,PAINT)
            for j in range(7):
                _quad(f,f.length/2-.42,f.length/2+.42,.035,eave+.37+j*.11,eave+.43+j*.11,
                      WOOD,(.32,.34,.32))
    for y0,y1 in ((-.28,end_y),(end_y,depth+.28)):
        roof_slab(g,-.27,end_upper+.27,y0,y1,roof_z(y0),roof_z(y1),METAL,SILVER,.14)
    for i in range(1,int(depth/.41)):
        y=i*.41
        if abs(y-end_y)<.05:
            continue
        g.face([(-.27,y,roof_z(y)+.022),(end_upper+.27,y,roof_z(y)+.022),
                (end_upper+.27,y+.024,roof_z(y+.024)+.021),(-.27,y+.024,roof_z(y+.024)+.021)],
               METAL,(.54,.56,.54))
    for left,right,front in entries:
        center_x = (left+right)/2
        cross_gable(g,center_x,depth-1.15,(right-left)*.84,roof_z,slope)
        roof_slab(g,left-.16,right+.16,depth-.06,front+.12,3.86,3.00,METAL,SILVER,.135)
        for fraction in (.025,.52,.975):
            x=left+(right-left)*fraction
            g.box((x,front-.17,1.43),(.16,.16,2.86),WOOD,WHITE)
            g.box((x,front-.17,2.82),(.22,.22,.14),WOOD,FRAME)
        front_edge = _Facade(g,(right,front-.91),(left,front-.91))
        bench(front_edge,front_edge.length*.23)
        bench(front_edge,front_edge.length*.77)
    for x,y in ((4.15,end_y-.2),(end_upper-4.0,end_y+.20),(end_upper*.51,end_y-3.9)):
        bottom = roof_z(y)-.30
        top = ridge+1.05 if y>end_y-1 else ridge+.37
        g.box((x,y,(top+bottom)/2),(.56,.72,top-bottom),STONE,(.73,.72,.66))
        for z,w,h in ((top-.20,.65,.14),(top-.05,.76,.16)):
            g.box((x,y,z),(w,w+.15,h),STONE,WHITE)
        g.box((x,y,top+.039),(.39,.48,.025),METAL,(.13,.15,.15))


def build(scene,Batch,export):
    b, = [b for b in scene['buildings'] if b['id']==FEATURE]
    base,u,v,w,d,entries = layout(b)
    pivot = center(ccw(b['outer']))
    g = _Geometry()
    model(g,w,d,entries)
    batch = Batch()
    for pts,slot,color in g.faces:
        batch.face([(base[0]-pivot[0]+x*u[0]+y*v[0],base[1]-pivot[1]+x*u[1]+y*v[1],
                     b['ground_m']+z) for x,y,z in pts],slot,color)
    name = 'KWO_TrumanLittleWhiteHouse'
    metadata = dict(osm_feature=FEATURE,street='111 Front Street',reference_urls=[SURVEY,OPERATOR],
                    survey='National Register 74000652, 2014 additional documentation, section 7, photos 3–6',
                    reconstruction='Mapped porch projections, documented white jalousies, twin cross gables, three chimneys, and south sundeck. Heights and unmeasured detail inferred.',
                    cull_distance_m=3200,triangles=g.triangles)
    export(name,batch,position=(*pivot,0),role='historic_house',collision=True,metadata=metadata)
    return [dict(name=name,**metadata)]
