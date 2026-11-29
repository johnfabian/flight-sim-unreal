"""Street and courtyard detail for the Custom House block, in north/east metres.

The OSM footways, roads, footprints and lagoon edge come from the cached project
scene. The pool outline, garden beds and parking rows are interpreted from the
January 2023 NAIP photograph. Fixtures and parked vehicles are original art.
"""
import json
import math
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT/'Art/KeyWest/Data/scene.json'
ORIGIN = (-768., -3840., 0.)
REGION = (-765., -3849., -637., -3700.)
MATERIALS = {
    'KWF_StreetStone': dict(color=[1,1,1], roughness=.86, vertex_color=True),
    'KWF_StreetLeaf': dict(color=[1,1,1], roughness=.79, vertex_color=True, two_sided=True),
    'KWF_StreetTimber': dict(color=[1,1,1], roughness=.76, vertex_color=True),
    'KWF_StreetPaint': dict(color=[1,1,1], roughness=.33, vertex_color=True),
    'KWF_StreetMetal': dict(color=[1,1,1], roughness=.40, metallic=.36, vertex_color=True),
    'KWF_StreetGlass': dict(color=[.047,.105,.14], roughness=.16, metallic=.23),
    'KWF_PoolWater': dict(color=[.041,.265,.29], roughness=.22),
}
STONE, LEAF, WOOD, PAINT, METAL, GLASS, WATER = MATERIALS
PAVING, SOIL, ASPHALT = 'KWF_StreetPaving','KWF_GardenSoil','KWF_VisitorAsphalt'
for slot in (PAVING, SOIL, ASPHALT):
    MATERIALS[slot] = dict(color=[1,1,1],roughness=.85,vertex_color=True)


def polygon_parts(geom):
    if geom.is_empty:
        return
    if geom.geom_type == 'Polygon':
        yield geom
    elif hasattr(geom,'geoms'):
        for child in geom.geoms:
            yield from polygon_parts(child)


def oriented(n,e,angle,length,width):
    c,s = math.cos(angle),math.sin(angle)
    return [(n+c*x-s*y,e+s*x+c*y) for x,y in
            [(-length/2,-width/2),(length/2,-width/2),(length/2,width/2),(-length/2,width/2)]]


def layout(scene):
    import shapely
    from shapely.geometry import Polygon, LineString, Point, box
    from shapely.ops import unary_union
    from shapely.prepared import prep
    rng = random.Random(731943)
    roi = box(*REGION)
    near = roi.buffer(10)
    buildings = [(b,Polygon(b['outer'],b.get('holes',[]))) for b in scene['buildings']
                 if any(near.bounds[0]-80<n<near.bounds[2]+80 and near.bounds[1]-80<e<near.bounds[3]+80
                        for n,e in b['outer'])]
    walls = unary_union([p.buffer(2.5) for _,p in buildings if near.intersects(p)])
    land = unary_union([Polygon(l['outer'],l['holes']).intersection(roi) for l in scene['land_polygons']])
    legal = land.difference(walls)
    streets, pedestrian, crossing, road_envelopes = [], [], [], []
    for road in scene['roads']:
        line = LineString(road['points'])
        if not near.intersects(line):
            continue
        shape = line.buffer(road['width_m']/2,cap_style='flat',join_style='mitre').intersection(roi)
        road_envelopes.append(shape)
        tag = road.get('source_tags',{})
        if tag.get('footway')=='crossing':
            if tag.get('crossing')=='zebra':
                crossing.append((line,road['width_m']))
        elif road['kind'] in ('pedestrian','footway','path','steps','cycleway'):
            # A short shoulder falls away at the tips of each path. Through
            # intersections are filled continuously by adjacent mapped paths.
            radius=road['width_m']/2
            from shapely.ops import substring
            inset=min(1.15*radius,line.length*.22)
            middle=substring(line,inset,line.length-inset)
            shape=middle.buffer(radius,cap_style='round',join_style='round',quad_segs=3)
            shape=shape.intersection(line.buffer(radius,cap_style='flat',join_style='round',quad_segs=3))
            pedestrian.append((shape.intersection(roi),tag.get('surface',''),road['id']))
        else:
            streets.append(shape)
    carriage = unary_union(streets)
    walk = unary_union([p for p,_,_ in pedestrian]).intersection(legal).difference(carriage.buffer(.04))
    # Feather the pavement into the existing photographed footways where the
    # modeled block ends; keep the full width at local road/path junctions.
    walk=unary_union([walk.intersection(roi.buffer(-2.6)),
                      walk.buffer(-.14).intersection(roi.buffer(-1.5)),
                      walk.buffer(-.34).intersection(roi.buffer(-.7)),
                      walk.buffer(-.58)]).simplify(.035,preserve_topology=True).intersection(walk)
    stonewalk = walk.intersection(unary_union([p for p,s,_ in pedestrian if s in ('paving_stones','sett')]))
    paths = []
    def surface(shape,z,color,group):
        for poly in polygon_parts(shape):
            if poly.area < .015:
                continue
            if not poly.interiors and len(poly.exterior.coords)==5 and abs(poly.convex_hull.area-poly.area)<.00001:
                faces=[poly]
            else:
                faces=list(shapely.constrained_delaunay_triangles(poly).geoms)
            for face in faces:
                if face.area<.0001:
                    continue
                coords=list(face.exterior.coords)[:-1]
                if not face.exterior.is_ccw:
                    coords.reverse()
                paths.append([group,color,[[round(n,4),round(e,4),z] for n,e in coords]])
    # Slab seams and running-bond pavers follow the predominant local street grid.
    # Trimming each row against the union removes overlapping caps at intersections.
    def panels(shape, stone):
        if shape.is_empty:
            return
        from shapely.affinity import rotate
        shape=rotate(shape,-17,origin=ORIGIN[:2])
        a,b,c,d=shape.bounds
        length,width=(.48,.25) if stone else (1.85,1.55)
        colors=((.27,.20,.15),(.23,.18,.14),(.29,.23,.18),(.23,.17,.13)) if stone else (
            (.245,.24,.22),(.27,.25,.22),(.235,.23,.211),(.253,.241,.22))
        # Work on each disconnected walkway independently to avoid scanning the entire block.
        for part in polygon_parts(shape):
            a,b,c,d=part.bounds
            for row in range(math.floor(b/width),math.ceil(d/width)):
                y=row*width
                band=part.intersection(box(a-.01,y+.008,c+.01,y+width-.008))
                if band.is_empty:
                    continue
                offset=length*.5*(row%2) if stone else 0.
                for strip in polygon_parts(band):
                    left,_,right,_=strip.bounds
                    for col in range(math.floor((left-offset)/length),math.ceil((right-offset)/length)):
                        x=col*length+offset
                        slab=strip.intersection(box(x+.008,y,x+length-.008,y+width))
                        if not slab.is_empty:
                            surface(rotate(slab,17,origin=ORIGIN[:2]),2.155,rng.choice(colors),'walk')
    surface(walk,2.132,(.105,.10,.086),'walk')
    panels(stonewalk,True)
    panels(walk.difference(stonewalk),False)
    # Narrow threshold paving meets the actual walls below porch/stair height.
    # Use only the selected museum, shops, aquarium and gallery frontages.
    apron_ids={'way/83421475/0','way/233822439/0','way/281907639/0','way/83442084/0'}
    aprons=unary_union([p.buffer(1.65,join_style='mitre').difference(p)
                        for b,p in buildings if b['id'] in apron_ids])
    aprons=aprons.intersection(land).difference(carriage.union(walk))
    for _,p in buildings:
        aprons=aprons.difference(p)
    surface(aprons,2.047,(.27,.24,.20),'apron')
    # Visible risers along the edges, with crossings at road-surface level.
    for poly in polygon_parts(walk):
        for ring_index,ring in enumerate([poly.exterior,*poly.interiors]):
            coords=list(ring.coords)
            for (n,e),(n1,e1) in zip(coords,coords[1:]):
                if math.hypot(n1-n,e1-e)<.08:
                    continue
                p,q=[n,e],[n1,e1]
                if ring.is_ccw != (ring_index==0):
                    p,q=q,p
                paths.append(['curb',(.20,.19,.17),[[*p,2.02],[*q,2.02],[*q,2.15],[*p,2.15]]])
    for line,width in crossing:
        road_section=carriage.intersection(legal)
        for i in range(1,int(line.length)):
            p=line.interpolate(i); q=line.interpolate(min(line.length,i+.20))
            angle=math.atan2(q.y-p.y,q.x-p.x)
            shape=Polygon(oriented(p.x,p.y,angle,.37,width+.65)).intersection(road_section)
            surface(shape,2.063,(.43,.425,.36),'crossing')

    # Open visitor court from source imagery. Leave a setback at all existing mapped
    # structures, easements and traffic lanes, including the resort's courtyard hole.
    traffic_clearance=unary_union(road_envelopes).buffer(.13)
    use_ground=legal.difference(carriage.buffer(.20)).difference(traffic_clearance)
    parking_ground=land.difference(unary_union([p.buffer(1.4) for _,p in buildings]))
    parking_ground=parking_ground.difference(carriage.buffer(.20)).difference(traffic_clearance)
    objects=[]
    occupied=[]
    def place(kind,n,e,angle,length,width,z=2.02):
        shape=Polygon(oriented(n,e,angle,length,width))
        allowed=parking_ground if kind=='car' else use_ground
        if not allowed.covers(shape) or any(shape.distance(p)<.17 for p in occupied):
            return False
        occupied.append(shape)
        objects.append(dict(kind=kind,n=n,e=e,angle=angle,length=length,width=width,z=z))
        return True

    # Visitor parking beside the mapped parking aisle, then two compact parking
    # rows visible in the NAIP between the shops and Shipwreck Museum.
    for n in [-734.5,-729.2,-723.8]:
        place('car',n,-3756.21,0,4.25,1.76)
    for n,e,theta in [(-718.2,-3763.3,0),(-713.3,-3763.3,0),(-687,-3719,0),(-701,-3724,0)]:
        place('car',n,e,theta,4.22,1.74)

    # Resurface only the occupied bays and their short approach. The spaces
    # retain the nearby source road's alignment and share its ground elevation.
    parking_parts=[]
    for vehicle in objects:
        n,e=vehicle['n'],vehicle['e']
        bay=Polygon(oriented(n,e,vehicle['angle'],vehicle['length']+1.8,vehicle['width']+2.0))
        parking_parts.append(bay.buffer(.36,join_style='round',quad_segs=2))
        vehicle['z']=2.056
    parking=unary_union(parking_parts).intersection(land).difference(walk.union(aprons))
    use_ground=use_ground.difference(parking.buffer(.04))
    surface(parking,2.056,(.112,.111,.101),'parking')
    for vehicle in objects:
        for side in (-1,1):
            n,e=vehicle['n'],vehicle['e']+side*1.22
            segment=Polygon(oriented(n,e,vehicle['angle'],vehicle['length']*.81,.064))
            surface(segment.intersection(parking),2.069,(.31,.31,.26),'marking')

    # Observed strips of planting either side of the Custom House and in the
    # landscaped pockets at Front Street. Each bed is clipped to legal ground.
    # The original palms already cover scattered mapped streets. Shade canopies
    # on the museum's garden strips and in the resort court mark the groupings visible in NAIP.
    for n,e,size in [(-749,-3767.2,4.5),(-736.4,-3767.7,4.7),(-720.6,-3767.3,4.4),
                     (-744,-3726.0,3.7),(-727,-3726.1,3.85),(-715,-3776.2,3.4),
                     (-716,-3807.2,4.5),(-705.2,-3802.7,4.6),(-709,-3838.5,3.7),
                     (-696.6,-3830.2,4.25),(-669.7,-3762.5,4.0),(-684,-3718,3.6)]:
        place('shade',n,e,rng.random()*math.tau,size,size)
    beds=[]
    for n,e,theta,length,width in [
        (-738,-3767.0,0,36,3.65),(-735,-3726.2,0,25,2.5),
        (-706,-3763.0,.39,11,2),(-700,-3719.8,.40,17,2.15),
        (-716.2,-3706.0,-.30,13,1.9),(-673.5,-3760.5,1.80,11,2.3),
    ]:
        geom=Polygon(oriented(n,e,theta,length,width)).intersection(use_ground)
        for obstacle in occupied:
            geom=geom.difference(obstacle.buffer(.4))
        for part in polygon_parts(geom):
            if part.area<2:
                continue
            surface(part,2.07,(.062,.056,.035),'bed')
            beds.append(part)
            prepared=prep(part)
            a,b,c,d=part.bounds
            for _ in range(math.ceil(part.area*.9)):
                pn,pe=rng.uniform(a,c),rng.uniform(b,d)
                diameter=rng.uniform(.70,1.36)
                if prepared.covers(Point(pn,pe).buffer(diameter*.51,quad_segs=5)):
                    place('shrub',pn,pe,rng.random()*math.tau,diameter,diameter,2.07)
    # Small seats face the walk rather than blocking it. Body and furniture
    # dimensions double as conservative spatial exclusion rectangles.
    for n,e,theta in [(-738,-3764.7,0),(-744,-3764.7,0),(-725,-3723.6,0),
                      (-677.5,-3745.5,1.85),(-670.5,-3766,1.86),(-748,-3723.8,0)]:
        place('bench',n,e,theta,1.85,.67)
    for n,e,theta in [(-758,-3736,0),(-756,-3757.5,0),(-726,-3717.8,0),
                      (-713,-3718.8,0),(-688,-3719.8,0),(-672,-3770,0),(-673,-3739,0)]:
        place('lamp',n,e,theta,.86,.86)

    # The aerial photo locates the main pool in the west half of the mapped
    # hotel courtyard. The polygon hole is the authoritative available deck.
    courtyard=next((Polygon(b['holes'][0]) for b,_ in buildings
                    if b['id']=='relation/7265186/0' and b['holes']),None)
    if courtyard is not None:
        # Fit to the connected water pixels in the native 30cm NAIP, including
        # its eastern end near the join between oldtown_r1_c0 and c1.
        pool_angle=math.radians(94.4)
        pool_center=(-706.6,-3821.8)
        pool=Polygon(oriented(*pool_center,pool_angle,18.65,8.6)).buffer(.40,quad_segs=4)
        if not courtyard.buffer(-2.5).covers(pool.buffer(.45)):
            raise ValueError('Pool no longer fits the mapped resort courtyard')
        deck=pool.buffer(4.2,quad_segs=5).intersection(use_ground).difference(pool)
        # Existing tree trunks in the courtyard keep an open planting pocket.
        for o in objects:
            if o['kind']=='shade' and courtyard.covers(Point(o['n'],o['e'])):
                deck=deck.difference(Point(o['n'],o['e']).buffer(.71,quad_segs=5))
        surface(deck,2.12,(.34,.29,.22),'deck')
        surface(pool.buffer(.33).difference(pool),2.175,(.48,.46,.39),'coping')
        surface(pool,2.11,(1,1,1),'water')
        occupied.append(pool.buffer(.35))
        c,s=math.cos(pool_angle),math.sin(pool_angle)
        for side in [-1,1]:
            for k in [-7.8,-5.6,-3.4,-1.2,1.2,3.4,5.6,7.8]:
                y=side*6.45
                pn,pe=pool_center[0]+c*k-s*y,pool_center[1]+s*k+c*y
                if deck.covers(Polygon(oriented(pn,pe,pool_angle+math.pi/2,1.85,.65))):
                    place('chaise',pn,pe,pool_angle+side*math.pi/2,1.85,.65,2.12)
        for k,y in [(-12,-3.5),(12,2.4),(12,-2)]:
            n,e=pool_center[0]+c*k-s*y,pool_center[1]+s*k+c*y
            if deck.covers(Point(n,e).buffer(1.22)):
                place('umbrella',n,e,0,2.4,2.4,2.12)
    return dict(faces=paths,objects=objects,walk_m2=round(walk.area,2),stone_m2=round(stonewalk.area,2),
                planting_m2=round(sum(p.area for p in beds),2))


class Fixture:
    def __init__(self,batch,record):
        self.batch=batch
        self.n=record['n']-ORIGIN[0]
        self.e=record['e']-ORIGIN[1]
        self.z=record['z']
        self.c=math.cos(record['angle'])
        self.s=math.sin(record['angle'])

    def p(self,x,y,z):
        return self.n+self.c*x-self.s*y,self.e+self.s*x+self.c*y,self.z+z

    def face(self,points,material,color=(1,1,1)):
        self.batch.face([self.p(*p) for p in points],material,color)

    def rod(self,a,b,radius,mat,sides=7,tip=None,color=None):
        # Batch.rod has no tint parameter; fill the corner colors on its new faces.
        start=len(self.batch.colors)
        self.batch.rod(self.p(*a),self.p(*b),radius,mat,sides=sides,tip=tip)
        tint=color or {METAL:(.21,.24,.23),WOOD:(.24,.16,.085),PAINT:(.43,.46,.43)}[mat]
        self.batch.colors[start:]=[tint]*(len(self.batch.colors)-start)

    def box(self,x,y,z,l,w,h,mat,col):
        ring=[(x-l/2,y-w/2),(x+l/2,y-w/2),(x+l/2,y+w/2),(x-l/2,y+w/2)]
        self.loft([[(px,py,z) for px,py in ring],[(px,py,z+h) for px,py in ring]],mat,col)

    def loft(self,rings,mat,col):
        self.face(rings[0][::-1],mat,col)
        for lower,upper in zip(rings,rings[1:]):
            for j in range(len(lower)):
                k=(j+1)%len(lower)
                self.face([lower[j],lower[k],upper[k],upper[j]],mat,col)
        self.face(rings[-1],mat,col)


def car(g,record,i):
    l,w=record['length'],record['width']
    dark=(.047,.052,.054)
    bright=(.90,.85,.70)
    paint=[(.64,.69,.67),(.16,.28,.34),(.63,.17,.12),(.23,.25,.23),(.66,.58,.43)][i%5]
    def rim(front,rear,half,h,corner):
        # Cut-back bumpers and shoulder panel keep the front/rear discernible.
        return [(rear+corner,-half,h),(front-corner,-half,h),(front,-half*.77,h),
                (front,half*.77,h),(front-corner,half,h),(rear+corner,half,h),
                (rear,half*.77,h),(rear,-half*.77,h)]
    g.loft([rim(.47*l,-.47*l,.44*w,.24,.16),rim(.5*l,-.5*l,.47*w,.47,.19),
            rim(.482*l,-.485*l,.475*w,.66,.22),rim(.44*l,-.46*l,.456*w,.78,.22)],PAINT,paint)
    rear=-.345*l if i%3==0 else -.26*l
    front=.26*l
    height=1.51 if i%3==0 else 1.39
    bottom=[(rear,-.434*w,.775),(front,-.434*w,.775),(front,.434*w,.775),(rear,.434*w,.775)]
    top=[(rear+.15,-.355*w,height),(front-.58,-.355*w,height),
         (front-.58,.355*w,height),(rear+.15,.355*w,height)]
    for j in range(4):
        k=(j+1)%4
        panel=[bottom[j],bottom[k],top[k],top[j]]
        g.face(panel,GLASS)
        g.rod(top[j],top[k],.035,PAINT,5,color=paint)
        # Pillars are body-colored trim with a shaded lower gasket.
        g.rod(bottom[j],top[j],.036,PAINT,5,color=paint)
        if j in (0,2):
            lower=tuple((a+b)/2 for a,b in zip(bottom[j],bottom[k]))
            upper=tuple((a+b)/2 for a,b in zip(top[j],top[k]))
            g.rod(lower,upper,.047,METAL,5)
    g.face(top,PAINT,paint)
    for side in (-1,1):
        for x in (-l*.303,l*.306):
            tire=.29
            y=.46*w*side
            # Cylinder axis east-west, with rubber and inset machined hubs.
            ring=[(x+tire*math.cos(k*math.tau/12),y,tire+tire*math.sin(k*math.tau/12)) for k in range(12)]
            if side==1:
                ring.reverse()
            outer=[(px,.499*w*side,pz) for px,_,pz in ring]
            g.loft([ring,outer],STONE,dark)
            g.rod((x,.499*w*side,tire),(x,.50*w*side,tire),.152,METAL,8)
        for end,shoulder,lens in [(1,.482,bright),(-1,.485,(.59,.036,.026))]:
            # Follow the bumper taper and keep the lens just proud of its skin.
            def light_x(z):
                return end*(l*(.50+(shoulder-.50)*(z-.47)/(.66-.47))+.012)
            left,right=sorted([side*.20*w,side*.35*w])
            panel=[(light_x(z),y,z) for y,z in ((left,.565),(right,.565),(right,.644),(left,.644))]
            g.face(panel if end==1 else panel[::-1],PAINT,lens)
    g.box(.491*l,0,.43,.018,.41,.085,METAL,dark)


def plant(g,record,rng):
    size=record['width']
    if record['kind']=='shade':
        from KeyWestCanopy import crown
        height=size*rng.uniform(1.16,1.48)
        g.rod((0,0,0),(.10,0,height*.54),.115,WOOD,7,tip=.081)
        # Reuse the existing irregular crown geometry; map its leaf slot to the
        # street palette and bake its shades into the photo-placed small canopy.
        class Leaves:
            def face(self,points,slot,color):
                g.batch.face(points,LEAF,(color[0]*.13,color[1]*.27,color[2]*.083))
        for k in range(6):
            a=k*math.tau/6+rng.uniform(-.21,.21)
            reach=size*rng.uniform(.19,.27)
            point=g.p(reach*math.cos(a),reach*math.sin(a),height*rng.uniform(.67,.82))
            g.rod((.10,0,height*.54),(reach*math.cos(a),reach*math.sin(a),point[2]-g.z),
                  .062,WOOD,5,tip=.028)
            crown(Leaves(),rng,point,size*.177,height*.14,(.86,1,.75))
        crown(Leaves(),rng,g.p(0,0,height*.86),size*.24,height*.15,(.85,1,.77))
        return
    # Dense, arched saw-palmetto-like fans retain a short garden silhouette.
    for k in range(8):
        a=k*math.tau/8+rng.uniform(-.16,.16)
        reach=size*rng.uniform(.29,.43)
        h=size*rng.uniform(.34,.61)
        tip=(reach*math.cos(a),reach*math.sin(a),h*.69)
        mid=(reach*.59*math.cos(a),reach*.59*math.sin(a),h)
        left=(mid[0]-.13*size*math.sin(a),mid[1]+.13*size*math.cos(a),h*.81)
        right=(mid[0]+.13*size*math.sin(a),mid[1]-.13*size*math.cos(a),h*.81)
        for wing,tone in [(left,.85),(right,1.1)]:
            col=(.10*tone,.235*tone,.075*tone)
            g.face([(.01,0,.04),wing,mid],LEAF,col)
            g.face([mid,wing,tip],LEAF,col)


def bench(g):
    for j in range(5):
        g.box(0,-.24+j*.11,.42,1.80,.093,.052,WOOD,(.29,.185,.109))
    for j in range(3):
        g.box(0,.253,.57+j*.113,1.79,.063,.09,WOOD,(.31,.210,.116))
    for x in (-.66,.66):
        g.box(x,0,0,.08,.47,.42,METAL,(.08,.096,.091))
        g.box(x,.249,.39,.07,.07,.52,METAL,(.08,.096,.091))


def chaise(g):
    g.box(.25,0,.29,1.22,.62,.065,PAINT,(.66,.69,.61))
    panel=[(-.89,-.31,.74),(-.35,-.31,.355),(-.35,.31,.355),(-.89,.31,.74)]
    g.face(panel,PAINT,(.64,.69,.65))
    for side in (-1,1):
        g.rod((-.88,side*.30,.75),(-.33,side*.30,.33),.031,METAL,5)
        for x in (-.44,.62):
            g.rod((x,side*.27,.03),(x,side*.27,.31),.029,METAL,5)


def lamp(g):
    g.rod((0,0,.01),(0,0,.34),.16,METAL,8,tip=.095)
    g.rod((0,0,.34),(0,0,2.78),.078,METAL,7,tip=.060)
    def ring(radius,z):
        return [(radius*math.cos(k*math.tau/6),radius*math.sin(k*math.tau/6),z) for k in range(6)]
    g.loft([ring(.105,2.77),ring(.28,3.15),ring(.29,3.23)],PAINT,(.63,.60,.46))
    g.loft([ring(.32,3.23),ring(.17,3.37),ring(.045,3.51)],METAL,(.075,.098,.090))
    for p,q in zip(ring(.11,2.77),ring(.28,3.18)):
        g.rod(p,q,.014,METAL,5)


def umbrella(g):
    g.rod((0,0,0),(0,0,2.36),.045,WOOD,7)
    for k in range(8):
        a,b=k*math.tau/8,(k+1)*math.tau/8
        p,q=(1.19*math.cos(a),1.19*math.sin(a),2.03),(1.19*math.cos(b),1.19*math.sin(b),2.03)
        col=(.65,.63,.50) if k%2 else (.11,.34,.36)
        g.face([p,q,(0,0,2.44)],PAINT,col)
        g.face([p,(p[0],p[1],1.94),(q[0],q[1],1.94),q],PAINT,col)


def build(scene,Batch,export):
    # Stock Blender on this laptop has no GEOS; only the offline layout step
    # needs it. The project provides a Python environment with the GIS packages.
    try:
        import shapely
    except ImportError:
        executable=ROOT/'Tools/KeyWestPython/Scripts/python.exe'
        output=subprocess.run([str(executable),'-B',__file__,'--layout-stdin'],check=True,capture_output=True,
                              input=json.dumps(scene,separators=(',',':')).encode('utf-8'))
        drawing=json.loads(output.stdout)
    else:
        drawing=layout(scene)
    batch=Batch()
    ground_slots={'water':WATER,'bed':SOIL,'parking':ASPHALT}
    for group,col,points in drawing['faces']:
        batch.face([(n-ORIGIN[0],e-ORIGIN[1],z) for n,e,z in points],ground_slots.get(group,PAVING),col)
    counts={}
    rng=random.Random(4937213)
    for record in drawing['objects']:
        g=Fixture(batch,record)
        kind=record['kind']
        counts[kind]=counts.get(kind,0)+1
        if kind=='car':
            car(g,record,counts[kind]-1)
        elif kind in ('shade','shrub'):
            plant(g,record,rng)
        else:
            {'bench':bench,'chaise':chaise,'lamp':lamp,'umbrella':umbrella}[kind](g)
    stats=dict(walk_m2=drawing['walk_m2'],stone_m2=drawing['stone_m2'],planting_m2=drawing['planting_m2'],
               triangles=sum(len(f)-2 for f in batch.faces),fixtures=counts,regulated_extent_ne=list(REGION))
    export('KWF_CustomHouseStreets',batch,position=ORIGIN,role='street',collision=False,derived=True,
           metadata={'cull_distance_m':1100,'source':'OSM street/footprint geometry and January 2023 NAIP; inferred street fixtures'})
    return stats


if __name__=='__main__' and '--layout-stdin' in sys.argv:
    print(json.dumps(layout(json.load(sys.stdin.buffer)),separators=(',',':')))
