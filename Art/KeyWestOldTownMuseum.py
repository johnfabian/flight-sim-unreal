"""Old Town's Custom House, laid out in the frame of its mapped waterfront wall.

HABS FL-187 pp. 4–6 describes the central gable, flanking hips, wooden
dormers, gallery, and three tall stacks. The cached NAIP mosaic provides the
roof color reference. Roof elevations, bay widths and colors are estimates.
"""
import math

from KeyWestArchitecture import _Facade, _Geometry, _edges
from KeyWestRoofscape import _quad
from KeyWestWaterfrontBlock import BRICK, TILE, STONE, WOOD, arch, ccw, center, window


FEATURE = 'way/83421475/0'
SURVEY = 'https://tile.loc.gov/storage-services/master/pnp/habshaer/fl/fl0100/fl0139/data/fl0139data.pdf'
RED = (.35, .105, .068)
CLAY = (.32, .082, .051)
BROWNSTONE = (.43, .25, .175)
CORNICE = (.28, .19, .135)


def rectangle(left, right, front, back):
    return [(left, front), (right, front), (right, back), (left, back)]


def gallery(g, ring, length, depth):
    # Roof rings share each hip vertex, including the stepped Front Street wing.
    # The higher, inside edge ends underneath the second-storey brickwork.
    def rim(p):
        return ((p[0] - length / 2) * 1.017 + length / 2,
                (p[1] - depth / 2) * 1.038 + depth / 2)

    def inner(p):
        return (2.7 + p[0] / length * (length - 5.4), 3.85 + p[1] / depth * 12.9)

    bays = 0
    for a, b in _edges(ring):
        f = _Facade(g, a, b)
        if f.length >= 3.0:
            count = max(1, round(f.length / 4.25))
            spacing = f.length / count
            for i in range(count):
                arch(f, i*spacing, (i+1)*spacing, 0, 4.65, 2.65)
                # The granite plinth and molded cap project toward the light.
                for x in (i*spacing + .16, (i+1)*spacing - .16):
                    f.box(x, .10, .48, .42, .42, .48, STONE, (.31,.29,.26))
                    f.box(x, .08, 2.30, .43, .35, .22, STONE, BROWNSTONE)
            bays += count
        else:
            _quad(f, 0, f.length, 0, 0, 4.65, BRICK, RED)
        pa, pb, ia, ib = rim(a), rim(b), inner(a), inner(b)
        g.face([(*pa,4.61),(*pb,4.61),(*pb,4.85),(*pa,4.85)], WOOD, CORNICE)
        g.face([(*pa,4.85),(*pb,4.85),(*ib,6.18),(*ia,6.18)], TILE, (.29,.094,.063))
        g.face([(*a,4.62),(*b,4.62),(*pb,4.61),(*pa,4.61)], WOOD, (.18,.11,.078))
    return bays


def wing_shell(g, length):
    front, back = 3.35, 17.65
    ring = rectangle(2.05, length-2.05, front, back)
    eave = 13.10
    for a, b in _edges(ring):
        f = _Facade(g, a, b)
        _quad(f, 0, f.length, 0, 4.55, eave, BRICK, RED)
        count = max(2, round(f.length / 3.5))
        for i in range(count):
            x = f.length*(i+.5)/count
            # The projecting central pavilion covers the middle of both long walls.
            if f.length > 20 and abs(x-f.length/2) < 5.95:
                continue
            for z in (6.40, 9.72):
                window(f, x, z, 1.14, 2.00)
        for z in (8.95, 12.87):
            f.box(f.length/2,.10,z,f.length,.27,.17,STONE,BROWNSTONE)
        for i in range(count*2):
            f.box((i+.5)*f.length/(count*2), .49, 12.91, .17, .97, .19, WOOD, CORNICE)
    # Wide soffits and dark fascia leave a readable overhang at flight altitude.
    corners = rectangle(.94, length-.94, 2.28, 18.72)
    for i, (a,b) in enumerate(_edges(corners)):
        inside_a, inside_b = ring[i], ring[(i+1)%4]
        g.face([(*a,eave),(*b,eave),(*b,eave+.20),(*a,eave+.20)], WOOD, CORNICE)
        g.face([(*inside_a,eave),(*inside_b,eave),(*b,eave),(*a,eave)], WOOD, (.21,.14,.092))
    half = (corners[2][1]-corners[0][1])/2
    ridge_z = eave + .20 + half*.88
    right = (corners[2][0]-half, 10.5, ridge_z)
    left = (corners[0][0]+half, 10.5, ridge_z)
    roof = [(*p,eave+.20) for p in corners]
    for face in ([roof[0],roof[1],right,left], [roof[1],roof[2],right],
                 [roof[2],roof[3],left,right], [roof[3],roof[0],left]):
        g.face(face,TILE,CLAY)


def dormer(g, x, front_y, facing, width, height, depth):
    # The face and two cheeks extend below the hip plane so there is no gap
    # where the dormer intersects the tile. The hipped hood has a front ridge.
    half = width/2
    f = _Facade(g, (x-facing*half, front_y), (x+facing*half, front_y))
    _quad(f, 0, width, 0, height-2.5, height, WOOD, (.35,.21,.15))
    for side in (0, width):
        face = [(side,0,height-2.5),(side,-depth,height-2.5),(side,-depth,height),(side,0,height)]
        f.face(face if side==0 else face[::-1],WOOD,(.28,.15,.105))
    window(f, half, height-1.54, width*.56, 1.22)
    front_l, front_r = (-.19,.23,height), (width+.19,.23,height)
    rear_l, rear_r = (-.19,-depth,height), (width+.19,-depth,height)
    crown, tail = (half,-.65,height+.69), (half,-depth,height+.69)
    # Local facade coordinates have a negative determinant.
    for face in ([front_l,front_r,crown],[front_r,rear_r,tail,crown],[crown,tail,rear_l,front_l]):
        f.face(face,TILE,(.36,.105,.064))


def pavilion(g, mid):
    half, foot, peak = 6.02, 13.50, 23.10
    west, east = 1.85, 20.30
    def height(x):
        return peak-abs(x-mid)*(peak-foot)/half
    for a,b in ((mid-half,mid),(mid,mid+half)):
        g.face([(a,west-.50,height(a)),(b,west-.50,height(b)),
                (b,east+.50,height(b)),(a,east+.50,height(a))],TILE,(.37,.106,.062))
    for facing,y in ((1,west),(-1,east)):
        f = _Facade(g, (mid-facing*half,y), (mid+facing*half,y))
        f.face([(0,0,4.85),(2*half,0,4.85),(2*half,0,foot),(half,0,peak),(0,0,foot)],BRICK,RED)
        for x in (0,2*half):
            side = [(x,0,4.85),(x,-2.85,4.85),(x,-2.85,foot),(x,0,foot)]
            f.face(side if x==0 else side[::-1],BRICK,RED)
        for j in range(5):
            x = half+(j-2)*1.89
            if j != 2:
                window(f,x,6.16,1.14,2.15)
            window(f,x,9.58,1.22,2.11)
            for i in range(10):
                t0,t1 = math.pi*i/10, math.pi*(i+1)/10
                def curve(t,r):
                    return (x+r*math.cos(t),.22,11.75+r*math.sin(t))
                f.face([curve(t0,.66),curve(t0,.86),curve(t1,.86),curve(t1,.66)],STONE,BROWNSTONE)
            vent = half+(j-2)*.80
            _quad(f, vent-.23, vent+.23, .035, 15.06, 17.02, 'KWQ_Timber', (.038,.024,.019))
            f.box(vent,.10,14.98,.63,.26,.13,STONE,BROWNSTONE)
        # Patterned terra-cotta field underneath the small heraldic plaque.
        for i in range(-3,4):
            x = half+i*.62
            f.face([(x-.31,.09,17.99),(x,.09,17.65),(x+.31,.09,17.99),(x,.09,18.33)],STONE,BROWNSTONE)
        f.box(half,.10,19.12,1.10,.24,.86,STONE,(.48,.27,.16))
        for x0,x1,z0,z1 in ((0,half,foot,peak),(half,2*half,peak,foot)):
            f.face([(x0,.60,z0),(x1,.60,z1),(x1,.60,z1+.26),(x0,.60,z0+.26)],STONE,BROWNSTONE)
            f.face([(x0,.60,z0+.26),(x1,.60,z1+.26),(x1,-.29,z1+.26),(x0,-.29,z0+.26)],STONE,BROWNSTONE)
        for x in (.12,2*half-.12):
            f.box(x,.18,foot,.62,.82,.46,STONE,BROWNSTONE)
        for z in (8.97,13.30):
            f.box(half,.10,z,2*half,.36,.18,STONE,BROWNSTONE)


def build(scene, Batch, export):
    building, = [b for b in scene['buildings'] if b['id']==FEATURE]
    outer = ccw(building['outer'])
    base, end = max(_edges(outer),key=lambda edge:math.dist(*edge))
    length = math.dist(base,end)
    along = tuple((end[i]-base[i])/length for i in (0,1))
    across = (-along[1],along[0])
    ring = [(sum((p[i]-base[i])*along[i] for i in (0,1)),
             sum((p[i]-base[i])*across[i] for i in (0,1))) for p in outer]
    # Merge nearly straight surveyed way segments before spacing the arcade.
    def turns(prev, p, nxt):
        dx, dy = p[0]-prev[0], p[1]-prev[1]
        twice_area = dx*(nxt[1]-p[1])-dy*(nxt[0]-p[0])
        return abs(twice_area) > .045*math.hypot(dx,dy)*math.dist(p,nxt)
    ring = [p for i,p in enumerate(ring) if turns(ring[i-1], p, ring[(i+1)%len(ring)])]
    g = _Geometry()
    bays = gallery(g,ring,length,max(p[1] for p in ring))
    wing_shell(g,length)
    mid = length/2
    pavilion(g, mid)
    for x in (7.15, length-7.15):
        for y, facing in ((4.0,1),(17.0,-1)):
            dormer(g, x, y, facing, 2.43, 16.69, 3.4)
    for x,y in ((mid-4.3,5.8),(mid+4.3,5.8),(mid-4.3,16.1)):
        for z,h,w in ((18.57,5.85,.95),(21.42,.26,1.20),(21.70,.30,1.37)):
            g.box((x,y,z),(w,w*1.18,h),BRICK,RED if w<1.2 else BROWNSTONE)
        g.box((x,y,21.86),(.70,.85,.04),'KWQ_Timber',(.033,.026,.021))
    pivot = center(outer)
    batch = Batch()
    for points,material,tint in g.faces:
        batch.face([(base[0]-pivot[0]+along[0]*x+across[0]*y,
                     base[1]-pivot[1]+along[1]*x+across[1]*y,
                     building['ground_m']+z) for x,y,z in points],material,tint)
    details = dict(osm_feature=FEATURE, replaces_mesh='KWQ_CustomHouse', cull_distance_m=4300,
                   open_arcade_bays=bays, gallery_recess_m=2.65, dormers=4, chimneys=3,
                   roof_ridge_above_ground_m=23.10, survey=SURVEY)
    export('KWO_CustomHouseApproach',batch,position=(*pivot,0),role='landmark_replacement',
           collision=True,metadata=details)
    return dict(**details,triangles=g.triangles)
