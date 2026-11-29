"""Flight-scale roof and facade details on the saved Key West footprints (metres).

Reuse the city shell's exact ridge and the preceding architecture layer's frontage
selection. The additions depict inferred regional architecture on OSM geography.
"""
from collections import Counter, defaultdict
import hashlib
import math

from KeyWestArchitecture import (
    _Facade, _Geometry, _Safety, _area, _edges, _in_shape, _inside,
    _intersects, _model, _windows,
)
from GenerateKeyWest import split_polygon


TILE = 512
CULL_DISTANCE = 1650
SHADES = ((.34, .52, .45), (.36, .50, .59), (.64, .43, .34), (.50, .57, .38))
ROOFS = ((.89, .89, .81), (.69, .81, .80), (.54, .64, .67), (.81, .64, .56))
MUSEUM = 'way/83421475/0'
MATERIALS = {
    'KWX_Brick': {'color':[1,1,1],'roughness':.83,'vertex_color':True},
    'KWX_Terracotta': {'color':[1,1,1],'roughness':.72,'vertex_color':True},
}


def _inset_ok(rect, model):
    outer, holes = model['outer'], model['holes']
    return (all(_in_shape(p, (outer, holes)) for p in rect)
            and not any(_inside(h[0], rect) for h in holes)
            and not any(_intersects(a, b, p, q) for ring in [outer] + holes
                        for a, b in _edges(ring) for p, q in _edges(rect)))


def _quad(f, left, right, depth, bottom, top, mat, color=(1, 1, 1)):
    f.face([(left, depth, bottom), (right, depth, bottom),
            (right, depth, top), (left, depth, top)], mat, color)


def _hood(f, left, right, reach, top, fall, color, striped=False):
    # Sloped canvas/Bahama shutter with side returns and a thick front valance.
    bands = max(1, round((right-left)/.38)) if striped else 1
    for i in range(bands):
        a = left+(right-left)*i/bands
        b = left+(right-left)*(i+1)/bands
        tint = (.96,.92,.82) if striped and i%2 else color
        f.face([(a,.09,top), (b,.09,top), (b,reach,top-fall),
                (a,reach,top-fall)][::-1], 'KWD_Shutter', tint)
        _quad(f, a, b, reach, top-fall-.11, top-fall, 'KWD_Shutter', tint)
    end = [(.09,top), (.09,top-fall-.11), (reach,top-fall-.11), (reach,top-fall)]
    f.face([(left,d,z) for d,z in end], 'KWD_Shutter',color)
    f.face([(right,d,z) for d,z in reversed(end)], 'KWD_Shutter',color)


def _roof_element(g, model, key, broad):
    # Work in the shell's ridge frame. Test the roof's entire overhanging
    # rectangle against real boundaries, including concavities and courtyard holes.
    outer = model['outer']
    a,b = max(_edges(outer), key=lambda pair: math.dist(*pair))
    length = math.dist(a,b)
    u = ((b[0]-a[0])/length, (b[1]-a[1])/length)
    v = (-u[1],u[0])
    along = [sum(p[i]*u[i] for i in (0,1)) for p in outer]
    across = [sum(p[i]*v[i] for i in (0,1)) for p in outer]
    mid = (min(across)+max(across))/2
    long_span, short_span = max(along)-min(along), max(across)-min(across)
    if broad:
        width,depth = min(16,long_span*.38), min(6.4,short_span*.25)
    else:
        width = min(4.5 if key%3==0 else 3.0,long_span*.34)
        depth = min(3.6,short_span*.31)
    if width<2.3 or depth<1.55:
        return
    color = ROOFS[(key//7)%len(ROOFS)]
    for sign in (1,-1) if key%2 else (-1,1):
        # On a pitched roof face the dormer downhill toward the eave.
        ux,uy = -sign*u[0],-sign*u[1]
        for offset in (.29,.67,.48):
            x = min(along)+long_span*offset
            y = mid+sign*short_span*(.23 if model['pitched'] else .22)
            cx,cy = x*u[0]+y*v[0],x*u[1]+y*v[1]
            f = _Facade(g, (cx-ux*width/2,cy-uy*width/2), (cx+ux*width/2,cy+uy*width/2))
            rect = f.strip(-.2,width+.2,-depth/2-.23,depth/2+.23)
            if not _inset_ok(rect,model):
                continue
            # Even an untagged, commercial-size flat roof may have an existing
            # service unit centred on its mean vertex. Keep its coping footprint clear.
            center = tuple(sum(p[i] for p in outer)/len(outer) for i in (0,1))
            if not model['pitched']:
                delta = (center[0]-f.q[0],center[1]-f.q[1])
                t = sum(delta[i]*f.u[i] for i in (0,1))
                d = sum(delta[i]*f.n[i] for i in (0,1))
                if -1.6<t<width+1.6 and abs(d)<depth/2+1.7:
                    continue
            back,front = -depth/2,depth/2
            corners = [(0,front),(width,front),(width,back),(0,back)]
            feet = [model['top'](f.point(t,d,0)[:2])-.035 for t,d in corners]
            eave = max(max(feet)+.23,feet[0]+(1.1 if broad else .98))
            rise = min(1.45,width*.31) if not broad else min(1.6,depth*.27)
            for i in range(4):
                j=(i+1)%4
                f.face([(*corners[i],feet[i]),(*corners[j],feet[j]),
                        (*corners[j],eave),(*corners[i],eave)], 'KWD_Wall',model['wall_color'])
            if broad:
                # A long glazed roof monitor with a hipped metal cap.
                lo,hi = -.16,width+.16
                d = front+.18
                hipped = [(lo,d,eave),(hi,d,eave),(hi,-d,eave),(lo,-d,eave)]
                ridge1,ridge2 = (lo+d*.8,0,eave+rise),(hi-d*.8,0,eave+rise)
                for poly in ([hipped[0],hipped[1],ridge2,ridge1],[hipped[1],hipped[2],ridge2],
                             [hipped[2],hipped[3],ridge1,ridge2],[hipped[3],hipped[0],ridge1]):
                    f.face(poly,'KWD_Roof', color)
                panes = max(2, round(width/1.6))
                for i in range(panes):
                    _quad(f, width*i/panes+.11,width*(i+1)/panes-.11,
                          front+.02,eave-.63,eave-.10,'KWD_Glass')
                return 'clerestories'
            for d,flip in ((front,False),(back,True)):
                tri = [(0,d,eave),(width,d,eave),(width/2,d,eave+rise)]
                f.face(tri[::-1] if flip else tri,'KWD_Wall',model['wall_color'])
            lo,hi = -.16,width+.16
            front+=.16
            back-=.16
            peak = width/2
            f.face([(lo,front,eave-.06),(peak,front,eave+rise+.04),
                    (peak,back,eave+rise+.04),(lo,back,eave-.06)],'KWD_Roof',color)
            f.face([(peak,front,eave+rise+.04),(hi,front,eave-.06),
                    (hi,back,eave-.06),(peak,back,eave+rise+.04)],'KWD_Roof',color)
            glazing = min(.80, eave-feet[0]-.15)
            for pane in range(2):
                left = width*(.21+.30*pane)
                _quad(f,left,left+width*.28,front-.13,eave-glazing,eave-.05,'KWD_Glass')
            return 'gable_dormers'


def _gallery(f, ground, top, color):
    # Single-storey Key West gallery. Open in the middle for street access.
    width, center, reach = min(13,f.length-1.5), f.length/2,1.58
    a,b = center-width/2,center+width/2
    f.box(center,.82,ground+.24,width,1.59,.20,'KWD_Trim')
    _hood(f,a-.1,b+.1,reach+.17,top,.39,(.76,.83,.78))
    bays = max(2,round(width/2.8))
    for i in range(bays+1):
        t = a+(b-a)*i/bays
        f.box(t,reach,ground+(top-ground-.39)/2,.14,.14,top-ground-.39,'KWD_Trim')
        if i == bays or i==bays//2:
            continue
        span = width/bays
        f.box(t+span/2,reach,ground+1.18,span,.105,.12,'KWD_Trim')
        # Painted diagonal rails form an open X, visible against the shadow.
        for z0,z1 in ((.39,1.12),(1.12,.39)):
            f.face([(t,reach+.025,ground+z0),(t+span,reach+.025,ground+z1),
                    (t+span,reach+.025,ground+z1+.09),(t,reach+.025,ground+z0+.09)],'KWD_Shutter',color)


def _facades(g, model, key, safety, index, commercial):
    candidates = [(q,r) for q,r,outside in model['segments'] if outside and math.dist(q,r)>4]
    candidates.sort(key=lambda pair:(safety.road_score(pair),-math.dist(*pair),pair))
    counts = Counter()
    color = SHADES[(key//13)%len(SHADES)]
    primary = True
    for q,r in candidates:
        f = _Facade(g,q,r)
        if not safety.clear(f.strip(.75,f.length-.75,.055,.17),index):
            continue
        if primary:
            primary = False  # the preserved overlay owns this wall, including its porch
            continue
        if f.length < 7:
            continue
        windows = _windows(model,q,r)
        if not windows:
            continue
        # Protect the complete added facade, its returns and neighbouring lots.
        reach = 1.18 if commercial else .8
        if not safety.clear(f.strip(.24,f.length-.24,.07,reach+.12),index):
            continue
        ground = model['ground']
        gallery = (not commercial and model['area']>75 and f.length>=8 and key%4==0
                   and safety.clear(f.strip(.50,f.length-.50,.07,1.90),index))
        if gallery:
            _gallery(f,ground,ground+2.94,color)
            counts['side_galleries']+=1
        for t,z,floor in windows:
            if t+1.30>f.length-.25 or floor>3:
                continue
            w = 1.16 if commercial else .70
            # Dark border and a contrasting upper sash increase apparent depth.
            _quad(f,t-w-.08,t+w+.08,.075,z-.10,z+1.19,'KWD_Trim')
            _quad(f,t-w,t+w,.09,z-.04,z+1.10,'KWD_Glass')
            _quad(f,t-w,t+w,.112,z+.63,z+.71,'KWD_Trim')
            if commercial:
                _quad(f,t-.048,t+.048,.113,z-.04,z+1.10,'KWD_Trim')
            if floor==0 and not gallery:
                _hood(f,t-w-.12,t+w+.12,reach,z+1.30,.52,color,commercial and key%2==0)
                counts['shop_canopies' if commercial else 'bahama_shades']+=1
            counts['side_windows']+=1
        counts['side_facades']+=1
        if counts['side_facades'] >= (2 if commercial else 1):
            break
    return counts


def _arched_bay(f, t, z, radius, spring, brick):
    # Opaque shade behind the arch; the proud wedge-shaped voussoirs cast shadows.
    outline = [(t-radius,.44,z),(t+radius,.44,z)]
    arc = [(math.cos(i*math.pi/12),math.sin(i*math.pi/12)) for i in range(13)]
    outline.extend((t+radius*x,.44,z+spring+radius*y) for x,y in arc)
    f.face(outline,'KWD_Glass')
    stone = (.54,.26,.15)
    for i, ((x,y),(xx,yy)) in enumerate(zip(arc,arc[1:])):
        inner,outer = radius,radius+.28
        f.face([(t+inner*x,.51,z+spring+inner*y),(t+outer*x,.51,z+spring+outer*y),
                (t+outer*xx,.51,z+spring+outer*yy),(t+inner*xx,.51,z+spring+inner*yy)],
               'KWX_Brick',stone if i%3 else brick)
    for sign in (-1,1):
        f.box(t+sign*(radius+.13),.42,z+spring/2,.25,.23,spring,'KWX_Brick',stone)
    f.box(t,.46,z-.10,2*radius+.42,.31,.19,'KWX_Brick',stone)


def _custom_house(b,Batch,export):
    """Inferred architectural model at the museum's actual OSM footprint.

    KWAHS documents the four storeys, red brick, stone surrounds and arches.
    State Archives photograph DM6644 supplies the hipped/gabled roof reference.
    Height, fenestration, roof pitches and chimney sizes are artist estimates.
    Reference only: https://www.floridamemory.com/items/show/102152
    https://www.kwahs.org/brick-by-brick-after-20-years-custom-house-nears-restoration-completion/
    """
    outer = list(map(tuple,b['outer']))
    if _area(outer)<0:
        outer.reverse()
    g = _Geometry()
    ground = b['ground_m']
    eave = ground+13.1
    brick,stone,tile = (.45,.115,.063),(.55,.27,.17),(.48,.136,.075)
    for q,r in _edges(outer):
        f = _Facade(g,q,r)
        _quad(f,0,f.length,.19,ground,eave,'KWX_Brick',brick)
        # Return the facing to the original corners and beneath the hip's drip edge.
        f.box(f.length/2,.115,eave-.12,f.length+.16,.67,.27,'KWX_Brick',stone)
        for z in (ground+.55,ground+5.0,ground+9.1):
            f.box(f.length/2,.18,z,f.length+.08,.40,.15,'KWX_Brick',stone)
        bays = int(f.length/3.1)
        for i in range(bays):
            span = f.length/bays
            t=(i+.5)*span
            _arched_bay(f,t,ground+.67,min(1.18,span*.31),2.04,brick)
            for level in (5.45,9.45):
                if level>9 and i%3==1:
                    _arched_bay(f,t,ground+level,.66,1.44,brick)
                else:
                    f.box(t,.28,ground+level+1.10,1.44,.21,2.35,'KWX_Brick',stone)
                    _quad(f,t-.59,t+.59,.403,ground+level+.06,ground+level+2.12,'KWD_Glass')
                    _quad(f,t-.59,t+.59,.42,ground+level+1.44,ground+level+1.51,'KWX_Brick',stone)
        # A short corner pier closes the gap between the slightly proud brick faces.
        g.box((q[0],q[1],(eave+ground)/2),(.47,.47,eave-ground),'KWX_Brick',brick)

    q,r = max(_edges(outer),key=lambda edge:math.dist(*edge))
    length = math.dist(q,r)
    u = ((r[0]-q[0])/length,(r[1]-q[1])/length)
    v = (-u[1],u[0])
    def project(p):
        return (sum((p[i]-q[i])*u[i] for i in (0,1)),sum((p[i]-q[i])*v[i] for i in (0,1)))
    def world(x,y,z):
        return (q[0]+x*u[0]+y*v[0],q[1]+x*u[1]+y*v[1],z)
    local = [project(p) for p in outer]
    xmin,xmax=min(p[0] for p in local),max(p[0] for p in local)
    ymin,ymax=min(p[1] for p in local),max(p[1] for p in local)
    center = ((xmin+xmax)/2,(ymin+ymax)/2)
    planes = [lambda p:p[0]-xmin,lambda p:xmax-p[0],lambda p:p[1]-ymin,lambda p:ymax-p[1]]
    def surface(p):
        return eave+.73*min(plane(p) for plane in planes)
    # Four hip planes are clipped against the footprint's original triangles.
    # The small irregular east wing also needs vertical walls under the roof.
    for a,c in _edges(local):
        ts={0.,1.}
        for i,first in enumerate(planes):
            for second in planes[:i]:
                p,qv = first(a)-second(a),first(c)-second(c)
                if p*qv<0:
                    ts.add(p/(p-qv))
        ts=sorted(ts)
        for t0,t1 in zip(ts,ts[1:]):
            lo=tuple(a[i]+t0*(c[i]-a[i]) for i in (0,1))
            hi=tuple(a[i]+t1*(c[i]-a[i]) for i in (0,1))
            points=[world(*lo,eave),world(*hi,eave)]
            if surface(hi)>eave+.0001:
                points.append(world(*hi,surface(hi)))
            if surface(lo)>eave+.0001:
                points.append(world(*lo,surface(lo)))
            if len(points)>2 and math.dist(lo,hi)>.0001:
                g.face(points,'KWX_Brick',brick)
    for tri in b['roof_triangles_ne']:
        for index,plane in enumerate(planes):
            polygon = [project(p) for p in tri]
            for j,other in enumerate(planes):
                if j!=index and len(polygon)>=3:
                    polygon=split_polygon(polygon,lambda p:other(p)-plane(p),True)
            polygon=[p for i,p in enumerate(polygon) if math.dist(p,polygon[i-1])>.0001]
            if len(polygon)<3 or abs(_area(polygon))<.001:
                continue
            if _area(polygon)<0:
                polygon.reverse()
            g.face([world(x,y,eave+.73*plane((x,y))) for x,y in polygon],'KWX_Terracotta',tile)

    # Intersect the main hip with perpendicular gables on the opposite long faces.
    for sign in (-1,1):
        outer_y = center[1]+sign*(ymax-ymin)*.39
        inner_y = center[1]+sign*(ymax-ymin)*.055
        x = center[0]-.9
        half_width = 4.05
        e = min(surface((x,outer_y)),eave+1.5)
        peak = e+5.2
        left,right = x-half_width,x+half_width
        front = [world(left,outer_y,e),world(right,outer_y,e),world(x,outer_y,peak)]
        g.face(front if sign<0 else front[::-1],'KWX_Brick',brick)
        if sign>0:
            gable = _Facade(g,front[1][:2],front[0][:2])
        else:
            gable = _Facade(g,front[0][:2],front[1][:2])
        _arched_bay(gable,half_width,e+.3,.66,1.4,brick)
        for a,c,az,cz in ((left,x,e,peak),(x,right,peak,e)):
            points=[world(a,outer_y+sign*.2,az),world(c,outer_y+sign*.2,cz),
                    world(c,inner_y,cz),world(a,inner_y,az)]
            g.face(points if sign<0 else points[::-1],'KWX_Terracotta',tile)
    for x,y in ((center[0]-8,center[1]-3.1),(center[0]+7,center[1]+2.7)):
        z=surface((x,y))
        chimney=world(x,y,z+1.16)
        g.box(chimney,(1.16,1.22,3.7),'KWX_Brick',brick)
        g.box((chimney[0],chimney[1],z+2.91),(1.37,1.43,.25),'KWX_Brick',stone)

    batch = Batch()
    origin = world(*center,0)[:2]
    for points,mat,tint in g.faces:
        batch.face([(x-origin[0],y-origin[1],z) for x,y,z in points],mat,tint)
    export('KWD_CustomHouseMuseum',batch, position=(*origin,0), collision=True,
           derived=True,role='landmark',metadata={'cull_distance_m':4400,'osm_feature':b['id']})
    return {'triangles':g.triangles,'position_m':list(world(*center,surface(center))),'osm_feature':b['id']}


def build(scene,Batch,export):
    """Export sparse 512 m batches with existing KWD slots and JSON-safe statistics."""
    if scene.get('axes') != {'x':'north','y':'east','z':'up'} or scene.get('units') not in ('metres','meters'):
        raise ValueError('Expected a metre north/east/up scene')
    safety = _Safety(scene)
    groups = defaultdict(list)
    museum = None
    for index,b in enumerate(scene['buildings']):
        if b['id']==MUSEUM:
            museum = _custom_house(b,Batch,export)
            continue
        kind, tags = b.get('kind',''),b.get('source_tags',{})
        commercial = (kind in ('retail','commercial','hotel','apartments','office','warehouse','industrial',
                               'airport','hangar') or bool(tags.get('shop')) or tags.get('amenity')=='restaurant')
        if not commercial and kind not in ('yes','house','terrace','detached','residential','semidetached_house'):
            continue
        if tags.get('military') or tags.get('historic') in ('fort','bunker') or tags.get('ruins')=='yes':
            continue
        key = int.from_bytes(hashlib.sha256(b['id'].encode()).digest()[:6],'big')
        centroid = tuple(sum(p[j] for p in b['outer'])/len(b['outer']) for j in (0,1))
        old_town = b.get('zone')=='old_town'
        mallory = scene.get('landmarks',{}).get('mallory_square',{}).get('position_m',())
        harbour = len(mallory)>=2 and math.dist(centroid,mallory[:2])<680
        # Treat adjacent historic streets as neighbourhoods around the harbour.
        # Further east, conch-house dormers and full galleries are less common.
        if not commercial and key%100 >= (70 if harbour else 40 if old_town else 12):
            continue
        tile = tuple(math.floor(c/TILE) for c in centroid)
        groups[tile].append((index,key,commercial,centroid))
    stats, anchors = Counter(), {}
    for tile, buildings in sorted(groups.items()):
        batch, tile_stats = Batch(), Counter()
        n,e = (v*TILE for v in tile)
        for index,key,commercial,centroid in buildings:
            b = scene['buildings'][index]
            model = _model(b)
            if model['area']<36 or model['height']<3.0:
                continue
            g = _Geometry()
            features = _facades(g,model,key,safety,index,commercial)
            pitched = model['pitched'] and model['area']>=68 and b.get('zone')=='old_town'
            broad = not model['pitched'] and model['area']>280
            if (pitched and key%3!=1) or (broad and (commercial or key%3==0)):
                feature = _roof_element(g,model,key,broad)
                if feature:
                    features[feature]+=1
            if not g.faces:
                continue
            for points,mat,color in g.faces:
                batch.face([(x-n,y-e,z) for x,y,z in points],mat,color)
            for tag in features:
                if tag not in anchors and tag not in ('side_facades','side_windows'):
                    anchors[tag] = dict(building=b['id'],position_m=[*centroid,model['height']+model['ground']])
            tile_stats.update(features)
            tile_stats.update(buildings=1,triangles=g.triangles)
        if not batch.faces:
            continue
        def label(v):
            return ('p' if v>=0 else 'm')+f'{abs(v):03d}'
        export(f'KWD_Roofscape_N{label(tile[0])}_E{label(tile[1])}',batch,
               position=(n,e,0), collision=False, derived=True, role='roofscape',
               metadata={'cull_distance_m':CULL_DISTANCE,'tile_statistics':dict(tile_stats)})
        stats.update(tile_stats)
        stats['tiles']+=1
    return {**stats,'anchors':anchors,'custom_house':museum}
