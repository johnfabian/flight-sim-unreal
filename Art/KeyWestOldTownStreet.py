"""Photo-registered paving, yards and planting between Front and Greene Streets."""
import json
import math
from pathlib import Path
import subprocess
import sys

import KeyWestWaterfrontStreet as waterfront


ROOT=Path(__file__).resolve().parents[1]
SCENE=ROOT/'Art/KeyWest/Data/scene.json'
ORIGIN=(-768.,-3840.,0.)
MATERIALS={slot:waterfront.MATERIALS[slot] for slot in
           (waterfront.PAVING,waterfront.ASPHALT,waterfront.SOIL,waterfront.STONE,waterfront.METAL,
            waterfront.PAINT,waterfront.GLASS)}
BRICK='KWO_FitzpatrickBrick'
MATERIALS[BRICK]=dict(color=[1,1,1],roughness=.86,vertex_color=True)
PERIMETER={'Whitehead Street','Fitzpatrick Street','Duval Street','Front Street','Greene Street'}
BLOCK_PROBES=((-689.9,-3657.3),(-631.4,-3628.5))

# The shop complex has a visible continuous roof in the January 2023 photo,
# but no outer building way in the cached OSM extract. Both art layers use
# this same outline with the cut-in on the Fitzpatrick side kept as a yard.
# Roof parallax overlaps the mapped street in the photo. The west wall is
# pulled back to maintain a 1.35m pedestrian clearance from the carriageway.
KINO_OUTER=[
    (-618.,-3644.25),(-613.25,-3648.25),(-611.25,-3653.75),(-618.25,-3664.25),
    (-608.75,-3672.),(-610.5,-3680.5),(-617.,-3683.5),(-621.21,-3683.88),
    (-621.54,-3683.15),(-622.17,-3682.16),(-624.41,-3679.74),(-624.98,-3679.22),
    (-628.16,-3676.79),(-651.91,-3660.56),
    (-643.5,-3644.),(-664.25,-3631.75),(-672.25,-3641.5),(-687.75,-3632.5),
    (-680.25,-3621.75),(-670.25,-3626.75),(-679.5,-3621.),(-672.25,-3609.),
    (-649.36,-3623.87),(-622.78,-3642.53),(-621.93,-3642.79),(-620.93,-3642.35),
]


def survey(scene):
    from shapely.geometry import LineString,Point,Polygon,box
    from shapely.ops import polygonize,unary_union
    vicinity=box(-746,-3727,-515,-3558)
    roads=[(r,LineString(r['points'])) for r in scene['roads'] if
           any(-1150<n<-225 and -4050<e<-3300 for n,e in r['points'])]
    roads=[(r,l) for r,l in roads if vicinity.intersects(l)]
    parcels=list(polygonize(unary_union([l for r,l in roads if r['source_tags'].get('name') in PERIMETER])))
    blocks=[next(p for p in parcels if p.covers(Point(*pt))) for pt in BLOCK_PROBES]
    area=unary_union(blocks)
    bound=area.buffer(6)
    buildings=[Polygon(b['outer'],b.get('holes',[])) for b in scene['buildings']
               if any(vicinity.bounds[0]-70<n<vicinity.bounds[2]+70 and vicinity.bounds[1]-70<e<vicinity.bounds[3]+70
                      for n,e in b['outer'])]
    walls=unary_union([p for p in buildings if p.intersects(bound.buffer(7))]+[Polygon(KINO_OUTER)])
    roads=[(r,l,l.buffer(r['width_m']/2,cap_style='flat',join_style='round',quad_segs=4))
           for r,l in roads if l.distance(area)<8 and r['kind'] not in ('footway','pedestrian','path')]
    lanes=unary_union([shape for _,_,shape in roads])
    edge=unary_union([g for r,_,g in roads if r['source_tags'].get('name') in PERIMETER])
    land=unary_union([Polygon(x['outer'],x['holes']).intersection(bound) for x in scene['land_polygons']])
    court=area.intersection(land).difference(walls.union(lanes))
    walk=unary_union([edge.buffer(2.20),lanes.buffer(.73),walls.buffer(1.20).intersection(edge.buffer(4.75))]).intersection(court)
    corners=[]
    for a,(r,l,_) in enumerate(roads):
        rname=r['source_tags'].get('name')
        if rname not in PERIMETER:continue
        for s,m,_ in roads[a+1:]:
            if s['source_tags'].get('name')==rname:continue
            cross=l.intersection(m)
            if cross.geom_type=='Point' and cross.distance(area)<.2:
                corners.append(cross)
    return dict(blocks=blocks,area=area,roads=roads,lanes=lanes,walk=walk,walls=walls,
                land=land,court=court,corners=unary_union(corners),edge=edge)


def aerial(n,e):
    """The two local 0.30m NAIP tiles meet at north -585.6m."""
    from PIL import Image
    from functools import lru_cache
    # Retain both decoded native tiles during the offline composition pass.
    if not hasattr(aerial,'tiles'):
        @lru_cache(maxsize=2)
        def load(row):
            source=ROOT/f'Art/KeyWestDetail/Ground/Textures/oldtown_r{row}_c1.jpg'
            with Image.open(source) as im:
                return im.convert('RGB')
        aerial.tiles=load
    row=0 if n>=-585.6 else 1
    north_edge=28.8 if row==0 else -585.6
    return aerial.tiles(row).getpixel((int((e+3814.4)/.3),int((north_edge-n)/.3)))


def ground_plan(scene):
    import shapely
    from shapely.geometry import LineString,Point,Polygon
    from shapely.ops import unary_union
    source=survey(scene)
    blocks,area,roads,lanes,walk,walls,land,court,corners,edge=(source[k] for k in
        ('blocks','area','roads','lanes','walk','walls','land','court','corners','edge'))
    faces=[]
    def surface(shape,slot,tint,height,group):
        for part in waterfront.polygon_parts(shape):
            if part.area<.002:continue
            for face in shapely.constrained_delaunay_triangles(part).geoms:
                xy=list(face.exterior.coords)[:-1]
                if len(xy)!=3 or face.area<.0002: continue
                if not face.exterior.is_ccw: xy.reverse()
                points=[[round(n,5),round(e,5),round(height(n,e) if callable(height) else height,5)] for n,e in xy]
                faces.append((slot,tint,points,group))
    def walk_z(n,e):
        # Half a centimetre above the road at the corners, 12cm above base at the gallery thresholds.
        t=max(0.,min(1.,(corners.distance(Point(n,e))-4.4)/2.55))
        return 2.057+t*.063
    street_limit=area.buffer(4.0,quad_segs=3).intersection(land).difference(walls)
    brick=unary_union([g for r,_,g in roads if r['source_tags'].get('name')=='Fitzpatrick Street'])
    visible_roads=lanes.intersection(street_limit)
    surface(visible_roads.difference(brick),waterfront.ASPHALT,(.103,.111,.111),2.052,'lane')
    surface(visible_roads.intersection(brick),BRICK,(.215,.171,.140),2.053,'brick')
    # Intersections retain flush returns. Intermediate height contours keep
    # the sharpest grade change confined to the corner, not an entire block.
    near=corners.buffer(4.40,quad_segs=4)
    transition=corners.buffer(6.95,quad_segs=4)
    for region in (walk.intersection(near),walk.intersection(transition.difference(near)),walk.difference(transition)):
        surface(region,waterfront.PAVING,(.244,.232,.204),walk_z,'walk')
    gutter=walk.buffer(.20,quad_segs=2).intersection(visible_roads)
    surface(gutter,waterfront.PAVING,(.094,.094,.084),2.056,'gutter')
    # A 12 cm stone curb terminates at each dropped return. The gasket is
    # confined to the street side, leaving shop porches level with the walk.
    for part in waterfront.polygon_parts(walk):
        for ring in [part.exterior,*part.interiors]:
            exterior=ring==part.exterior
            coordinates=list(ring.coords)
            if ring.is_ccw!=exterior:coordinates.reverse()
            for p,q in zip(coordinates,coordinates[1:]):
                mid=Point((p[0]+q[0])/2,(p[1]+q[1])/2)
                if math.dist(p,q)<.08 or mid.distance(lanes)>.018:continue
                # Avoid a single 50m-long triangle for a 10mm riser. Sample
                # the dropped return in short curb sections at its actual grade.
                segments=math.ceil(math.dist(p,q)/1.8)
                left=p
                for i in range(1,segments+1):
                    right=(p[0]+(q[0]-p[0])*i/segments,p[1]+(q[1]-p[1])*i/segments)
                    z0,z1=walk_z(*left),walk_z(*right)
                    if max(z0,z1)>2.060:
                        faces.append((waterfront.PAVING,(.17,.168,.15),[
                            [*left,2.053],[*right,2.053],[*right,z1],[*left,z0]],'curb'))
                    left=right
    # Transverse expansion cuts follow each local street tangent, clipped
    # between the mapped road and door lines. Joint centers are 2.1m apart.
    for r,line,_ in roads:
        if r['source_tags'].get('name') not in PERIMETER:continue
        width=r['width_m']/2
        for i in range(1,math.ceil(line.length/2.10)):
            d=i*2.10
            p=line.interpolate(d)
            if p.distance(area)>4.3 or corners.distance(p)<7:continue
            q=line.interpolate(max(0,d-.3));a=math.atan2(p.y-q.y,p.x-q.x)
            for side in (-1,1):
                reach=width+1.22
                n,e=p.x-side*reach*math.sin(a),p.y+side*reach*math.cos(a)
                strip=Polygon(waterfront.oriented(n,e,a,.018,2.55)).intersection(walk)
                if not strip.is_empty:
                    surface(strip,waterfront.PAVING,(.121,.119,.103),lambda x,y:walk_z(x,y)+.0008,'seam')
    # One parking court is visible inside the V-shaped building at the
    # Front/Duval corner. Coordinates follow the open area in the NAIP.
    def ne(x,y):return -519-y/4,-3721+x/4
    lot_poly=Polygon([ne(x,y) for x,y in [(251,232),(286,227),(340,284),(379,292),(380,308),
                                           (336,334),(306,306),(274,296),(244,321),(227,314),(237,274)]])
    lot=lot_poly.intersection(court).difference(walk)
    surface(lot,waterfront.ASPHALT,(.147,.143,.127),2.057,'lot')
    cars=[]
    used=[]
    for x,y,deg in [(245,271,73),(250,256,71),(300,271,39),(309,282,37),(239,288,72),(235,302,72)]:
        n0,e0=ne(x,y); a=math.radians(deg)
        # Small displacement between photographed roofs and mapped walls is
        # visible in the ortho. Find the closest usable bay to each image anchor.
        shifts=sorted(((i*.30,j*.30) for i in range(-5,6) for j in range(-5,6)),
                      key=lambda p:math.hypot(*p))
        for dn,de in shifts:
            n,e=n0+dn,e0+de
            marker=Polygon(waterfront.oriented(n,e,a,4.25,1.76))
            if not lot.buffer(-.16).covers(marker) or any(marker.distance(prev)<.42 for prev in used):continue
            used.append(marker)
            cars.append(dict(kind='car',n=n,e=e,angle=a,length=4.25,width=1.76,z=2.057))
            for side in (-1,1):
                pn,pe=n-side*1.32*math.sin(a),e+side*1.32*math.cos(a)
                stripe=Polygon(waterfront.oriented(pn,pe,a,4.55,.068)).intersection(lot)
                surface(stripe,waterfront.PAVING,(.35,.33,.26),2.061,'stripe')
            break
    green,tree_pits=canopy(source,lot,used)
    # The native photo bakes canopy and building shadows into this service
    # court. Replace its blurred ground colors beneath the *live* tree shadows.
    alley_cover=Polygon([ne(x,y) for x,y in [
        (194,325),(244,296),(281,299),(312,320),(353,306),(398,321),(413,348),
        (386,379),(383,403),(419,438),(448,474),(447,508),(422,520),
        (381,483),(351,443),(321,405),(292,382),(247,386),(214,361),
    ]]).intersection(court).difference(walk.union(lot))
    bed_spine=LineString([ne(x,y) for x,y in [(254,349),(299,354),(342,385),
        (363,414),(395,449),(411,478),(419,500)]])
    alley_garden=alley_cover.intersection(bed_spine.buffer(3.45,quad_segs=5))
    alley_gravel=alley_cover.difference(alley_garden)
    # Keep the garden, compacted sand and tree wells on the same plane. Each
    # has its own polygon; adjacent surfaces meet instead of sharing triangles.
    floor_z=2.016
    low_plants=[]
    for x,y in [(252,350),(295,357),(327,372),(350,399),(366,418),(384,442),(408,473),(417,499)]:
        n,e=ne(x,y)
        for dn,de in ((0,0),(.7,0),(-.7,0),(0,.7),(0,-.7),(.7,.7),(-.7,-.7)):
            pn,pe=n+dn,e+de
            p=Point(pn,pe)
            if not alley_garden.covers(p.buffer(.98)):continue
            if any(p.distance(Point(*t['position_m'][:2]))<t['radius_m']+1.05 for t in green+low_plants):continue
            colors=[aerial(pn+dx,pe+dy) for dx,dy in ((0,0),(.38,0),(-.38,0),(0,.38),(0,-.38))]
            votes=sum(g>r*1.025 and g>b*1.095 and g>37 for r,g,b in colors)
            if votes<4:continue
            scale=.20+.015*(len(low_plants)%3)
            low_plants.append(dict(asset='KWH_Seagrape',position_m=[round(pn,3),round(pe,3),floor_z],
                scale=[scale,scale,.15+.015*(len(low_plants)%2)],yaw_deg=(x*13+y)%360,
                radius_m=round(3.830*scale,3),green_samples=votes,source='January 2023 NAIP understory'))
            tree_pits.append(p.buffer(.40,quad_segs=5))
            break
    green.extend(low_plants)
    pits=unary_union(tree_pits)
    surface(alley_gravel.difference(pits),waterfront.PAVING,(.115,.109,.087),floor_z,'service_yard')
    surface(alley_garden.difference(pits),waterfront.SOIL,(.052,.060,.035),floor_z,'alley_bed')
    garden=Polygon([ne(x,y) for x,y in [(251,533),(302,501),(345,561),(301,602),(278,612),(257,578)]])
    patio=garden.intersection(court).difference(walk).difference(pits)
    surface(patio,BRICK,(.245,.169,.127),floor_z,'patio')
    for pit in tree_pits:
        surface(pit,waterfront.SOIL,(.056,.051,.031),floor_z,'planting')
    grates=[]
    for r,line,_ in roads:
        if r['source_tags'].get('name') not in PERIMETER:continue
        width=r['width_m']/2
        for i in range(1,math.ceil(line.length/30)):
            d=i*30.0
            p=line.interpolate(d)
            if p.distance(area)>1.0 or corners.distance(p)<6.9:continue
            q=line.interpolate(d-.2)
            a=math.atan2(p.y-q.y,p.x-q.x)
            for side in (-1,1):
                reach=width-.23
                n,e=p.x-side*reach*math.sin(a),p.y+side*reach*math.cos(a)
                grate=Polygon(waterfront.oriented(n,e,a,.64,.29))
                if area.covers(grate) and visible_roads.covers(grate) and grate.distance(walk)<.20:
                    grates.append(dict(kind='grate',n=n,e=e,angle=a,length=.64,width=.29,z=2.061))
    # Flush utility access lids mark the pedestrian scale at the two shopping
    # fronts without introducing obstacles between a shop and the crossing.
    covers=[]
    for n,e in [(-705,-3652),(-696,-3646),(-687,-3640),(-715,-3675),(-643,-3589),(-602,-3604)]:
        viable=walk.buffer(-.49)
        if viable.is_empty:continue
        from shapely.ops import nearest_points
        p=nearest_points(Point(n,e),viable)[1]
        if p.distance(Point(n,e))>3.2 or corners.distance(p)<7 or any(p.distance(q)<9 for q in covers):continue
        covers.append(p)
        plate=p.buffer(.245,quad_segs=6)
        surface(plate,waterfront.METAL,(.13,.128,.108),2.124,'lid')
        surface(p.buffer(.222,quad_segs=6),waterfront.METAL,(.099,.104,.091),2.127,'lid')
        for i in (-1,0,1):
            strip=Polygon(waterfront.oriented(p.x+i*.08,p.y,0,.017,.43)).intersection(plate.buffer(-.041))
            surface(strip,waterfront.METAL,(.151,.15,.125),2.130,'lid')
    import OldTownApproachCanopy as approach
    radii,established=inherited_crowns(approach.extent())
    established.extend(Point(*tree['position_m'][:2]).buffer(tree['radius_m']) for tree in green)
    # These are the already-modeled fixtures on the adjoining waterfront block.
    # Preserve their clearances, including both the shaded garden and pool court.
    waterfront_plan=waterfront.layout(scene)
    waterfront_objects=[Polygon(waterfront.oriented(o['n'],o['e'],o['angle'],o['length'],o['width']))
                        for o in waterfront_plan['objects']]
    hardscape=unary_union([walls,walk,lot,alley_gravel,patio])
    approach_trees=approach.plan(scene,established,radii,hardscape,waterfront_objects)
    import KeyWestPedestrianRoutes
    walks=KeyWestPedestrianRoutes.plan(scene,source,[*used,*tree_pits,*waterfront_objects],waterfront_plan)
    return dict(faces=faces,cars=cars,grates=grates,foliage=green,approach_trees=approach_trees,covers=len(covers),pedestrians=walks,
                service_yard_m2=round(alley_cover.area,2),understory=len(low_plants),patio_m2=round(patio.area,2),
                walk_m2=round(walk.area,2),brick_m2=round(visible_roads.intersection(brick).area,2),
                parking_m2=round(lot.area,2))


def inherited_crowns(area):
    from shapely.geometry import Point
    precanopy=json.loads((ROOT/'Art/KeyWestHarbour/Data/canopy.json').read_bytes())
    radii={m['asset']:m['radius_m'] for m in precanopy['models']}
    detail=json.loads((ROOT/'Art/KeyWestDetail/Exports/assets.json').read_bytes())
    for spec in detail['assets']:
        if spec['role']=='palm':
            a,b=spec['bounds_m']
            radii[spec['source_palm_asset']]=math.hypot(max(abs(a[0]),abs(b[0])),max(abs(a[1]),abs(b[1])))
    base=json.loads((ROOT/'Art/KeyWest/Exports/assets.json').read_bytes())
    established=[]
    for r in base['placements']+precanopy['placements']:
        if r['asset'] not in radii:continue
        p=Point(*r['position_m'][:2])
        if p.distance(area)<18:
            established.append(p.buffer(radii[r['asset']]*r['scale'][0]))
    # The closest five trees authored by the waterfront pass. Only one lies
    # near these new blocks, but check all crowns for future scene revision.
    for n,e,radius in [(-708,-3836.5,3.76),(-716,-3802.5,2.20),(-747.5,-3783.5,5.23),
                       (-750.5,-3727.5,3.14),(-647,-3767,3.49)]:
        established.append(Point(n,e).buffer(radius))
    return radii,established


def canopy(source,lot,car_shapes):
    from shapely.geometry import Point
    from shapely.ops import unary_union
    radii,established=inherited_crowns(source['area'])
    crowns=unary_union(established)
    hard=unary_union([source['walls'].buffer(.37),source['lanes'].buffer(.2),lot.buffer(.1),*car_shapes])
    planting_ground=source['court'].difference(source['walk'].buffer(.19)).difference(lot)
    mask=unary_union([hard,crowns])
    # These search neighborhoods are individual, observable trees/shade beds
    # on the native aerial. Within each, prefer a green measured canopy center
    # and enforce clearance using the model's conservative actual radius.
    seeds=[
        (102,607,'KWH_Seagrape'),(112,561,'KWD_Palm0'),(209,644,'KWD_Palm0'),
        (259,353,'KWH_Seagrape'),(319,350,'KWD_Palm0'),(351,386,'KWD_Palm0'),
        (350,413,'KWH_GumboLimbo'),(379,448,'KWD_Palm1'),(410,495,'KWH_Seagrape'),
        (276,551,'KWD_Palm0'),(283,572,'KWH_Seagrape'),(408,301,'KWD_Palm0'),
        (374,330,'KWD_Palm0'),(402,356,'KWH_Seagrape'),(193,330,'KWH_Seagrape'),
        (474,394,'KWD_Palm0'),(505,457,'KWD_Palm0'),(530,516,'KWD_Palm0'),
    ]
    trees=[]; pits=[]
    for i,(px,py,asset) in enumerate(seeds):
        n0,e0=-519-py/4,-3721+px/4
        palm=asset.startswith('KWD_')
        radius=radii[asset.replace('KWD_Palm','KW_Palm')]
        choices=[]
        for v in range(-6,7):
            for w in range(-6,7):
                n,e=n0+v*.48,e0+w*.48; p=Point(n,e)
                if not planting_ground.covers(p) or p.distance(planting_ground.boundary)<.48: continue
                clear=p.distance(mask)
                if clear<radius*(.43 if palm else .49)+.08:continue
                colors=[aerial(n+dn,e+de) for dn,de in ((0,0),(.6,0),(-.6,0),(0,.6),(0,-.6))]
                green=sum(g>r*1.025 and g>b*1.095 and g>37 for r,g,b in colors)
                if green<4:continue
                scale=min(.90,(clear-.09)/radius)
                quality=scale+.09*green-.025*math.hypot(v,w)
                choices.append((quality,n,e,scale,green))
        if not choices:continue
        _,n,e,scale,samples=max(choices)
        scale=math.floor(scale*100)/100
        height=max(scale,.73) if palm else scale
        physical=radius*scale
        trees.append(dict(asset=asset,position_m=[round(n,3),round(e,3),2.01],
                          scale=[scale,scale,height],yaw_deg=(43+i*137)%360,
                          radius_m=round(physical,3),green_samples=samples,source='January 2023 NAIP crown'))
        p=Point(n,e)
        mask=unary_union([mask,p.buffer(physical+.30)])
        pits.append(p.buffer(min(1.12,physical*.41),quad_segs=6).intersection(planting_ground))
    return trees,pits


def build(scene,Batch,export):
    try:
        import shapely
    except ImportError:
        python=ROOT/'Tools/KeyWestPython/Scripts/python.exe'
        result=subprocess.run([str(python),'-B',__file__,'--geometry'],input=json.dumps(scene).encode(),
                              capture_output=True,check=True)
        plan=json.loads(result.stdout)
    else:
        plan=ground_plan(scene)
    batch=Batch()
    for material,tint,points,_ in plan['faces']:
        batch.face([(n-ORIGIN[0],e-ORIGIN[1],z) for n,e,z in points],material,tint)
    for i,record in enumerate(plan['cars']):
        waterfront.car(waterfront.Fixture(batch,record),record,i)
    for record in plan['grates']:
        g=waterfront.Fixture(batch,record)
        g.box(0,0,0,.64,.29,.004,waterfront.METAL,(.066,.064,.058))
        g.box(0,0,.004,.582,.24,.002,waterfront.STONE,(.031,.033,.028))
        for i in range(8):
            g.box(-.252+.072*i,0,.006,.021,.235,.004,waterfront.METAL,(.107,.101,.083))
    stats={k:plan[k] for k in ('walk_m2','brick_m2','parking_m2','covers','patio_m2','service_yard_m2','understory','foliage')}
    stats['foliage']=plan['foliage']+plan['approach_trees']
    stats['approach_trees']=len(plan['approach_trees'])
    stats['pedestrians']=plan['pedestrians']
    stats.update(parked_cars=len(plan['cars']),drains=len(plan['grates']),triangles=sum(len(f)-2 for f in batch.faces))
    export('KWO_OldTownStreet',batch,position=ORIGIN,role='street',collision=False,
           metadata={'cull_distance_m':1150,'source':'OSM road geometry + native January 2023 30cm NAIP; inferred curb and drain details'})
    return stats


if __name__=='__main__' and '--geometry' in sys.argv:
    print(json.dumps(ground_plan(json.load(sys.stdin.buffer)),separators=(',',':')))
