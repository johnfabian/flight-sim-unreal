"""Street-side architecture placed on real building shells, in north/east metres."""
from collections import Counter, defaultdict
import hashlib
import math

from KeyWestArchitecture import (_Facade, _Geometry, _Safety, _Grid, _area, _bbox,
                                 _closest, _edges, _inside, _model, _segment_distance)
from KeyWestWaterfrontBlock import center, tile_for, tile_name

# Centers are mapped street intersections, except the Stock Island block on Maloney.
# Road names also constrain which wall can receive a frontage.
DISTRICTS = (
    ('Lower Duval',(-653.9,-3569.6),('Duval Street','Greene Street','Front Street','Whitehead Street')),
    ('Caroline Street',(-675.7,-3357.7),('Caroline Street','Simonton Street')),
    ('Fleming Street',(-672.4,-2860.7),('Fleming Street','Margaret Street')),
    ('Bahama Village',(-1570.8,-3441.8),('Petronia Street','Emma Street')),
    ('Duval at Fleming',(-997.8,-3335.1),('Duval Street','Fleming Street')),
    ('White Street',(-979.1,-2146.8),('White Street','Truman Avenue')),
    ('Flagler Avenue',(-1097.0,-1010.9),('Flagler Avenue','Bertha Street')),
    ('North Roosevelt',(-442.1,-905.6),('North Roosevelt Boulevard','5th Street')),
    ('Duck Avenue',(-116.5,718.7),('Duck Avenue','15th Street')),
    ('Stock Island',(675.5,3625.2),('Maloney Avenue','MacDonald Avenue','5th Avenue')),
)
BUSINESS={'retail','commercial','hotel','office','industrial','warehouse','hangar','supermarket'}
RESIDENTIAL={'house','detached','semidetached_house','apartments','residential','terrace','bungalow'}


def exclusions():
    import KeyWestChurch, KeyWestHistoricHouses, KeyWestOldTownBuildings, KeyWestTrumanHouse, KeyWestWaterfrontBlock
    return set().union(*(mod.SELECTED_IDS for mod in (KeyWestChurch,KeyWestHistoricHouses,KeyWestOldTownBuildings,
                                                       KeyWestTrumanHouse,KeyWestWaterfrontBlock)))


def building_use(b,model,street):
    tags=b['source_tags']
    kind=b['kind']
    if kind in BUSINESS or kind in RESIDENTIAL:
        return kind
    if tags.get('shop') or tags.get('amenity') in ('restaurant','bar','cafe','fast_food','bank','pharmacy'):
        return 'retail'
    if tags.get('tourism') in ('hotel','motel','guest_house'):
        return 'hotel'
    if kind!='yes' or tags.get('amenity') or tags.get('historic'):
        return None
    if street in ('Duval Street','Greene Street') and model['area']>=56:
        return 'retail'
    if street=='North Roosevelt Boulevard' and model['area']>175:
        return 'commercial'
    if b['zone']=='stock_island' and model['area']>320 and not model['pitched']:
        return 'warehouse'
    if 38<=model['area']<=330 and model['height']<12:
        return 'residential'
    return None


def plan(scene,grounds,safety=None):
    excluded=exclusions()
    safety=safety or _Safety(scene)
    roads=[]
    index=_Grid()
    names=set().union(*(streets for _,_,streets in DISTRICTS))
    for road in scene['roads']:
        if road['name'] in names:
            for a,b in zip(road['points'],road['points'][1:]):
                index.add(len(roads),_bbox((a,b)))
                roads.append((a,b,road['name'],road['width_m']/2))
    walks=[(r['start'][:2],r['end'][:2]) for r in grounds.get('pedestrians',[])]
    trees=[(r['position_m'][:2],max(.27,r['radius_m']*.19)) for r in grounds.get('foliage',[])]
    candidates=defaultdict(list)
    for i,b in enumerate(scene['buildings']):
        if b['id'] in excluded or b['kind'] not in RESIDENTIAL|BUSINESS|{'yes'}:
            continue
        loc=center(b['outer'])
        near=sorted((math.dist(loc,p),zone,streets) for zone,p,streets in DISTRICTS)
        if near[0][0]>220:
            continue
        model=_model(b)
        if model['area']<36 or model['area']>5100:
            continue
        border=model['outer'] if _area(model['outer'])>0 else model['outer'][::-1]
        options=[]
        for q,r in _edges(border):
            length=math.dist(q,r)
            if not 4.8<=length<=90:
                continue
            facade=_Facade(None,q,r)
            mid=facade.point(length/2,0,0)[:2]
            for j in index.query(_bbox([mid],36)):
                a,c,street,half=roads[j]
                pos=_closest(mid,a,c)
                d=math.dist(mid,pos)
                if d<.1 or d-half>26 or sum((pos[k]-mid[k])*facade.n[k] for k in (0,1))<d*.78:
                    continue
                district=next(((dist,z) for dist,z,streets in near if dist<=220 and street in streets),None)
                if district:
                    use=building_use(b,model,street)
                    if use:
                        options.append((round(max(0,d-half)-min(24,length)*.12,3),-length,q,r,street,district,use))
        if not options:
            continue
        _,_,q,r,street,(distance,zone),use=min(options)
        candidates[zone].append((distance,b['id'],i,q,r,street,use))
    records=[]
    for zone,_,_ in DISTRICTS:
        accepted=0
        for _,feature,i,q,r,street,use in sorted(candidates[zone]):
            f=_Facade(None,q,r)
            for reach in (2.10,1.50,.85,.34):
                strip=f.strip(.18,f.length-.18,.065,reach+.03)
                if not safety.clear(strip,i):
                    continue
                bounds=_bbox(strip,2)
                def near_bounds(p,margin):
                    return all(bounds[k]-margin<=p[k]<=bounds[k+2]+margin for k in (0,1))
                if any((near_bounds(a,20) or near_bounds(b,20)) and
                       (_inside(a,strip) or any(_segment_distance(a,b,c,d)<.42 for c,d in _edges(strip))) for a,b in walks):
                    continue
                if any(near_bounds(p,rad) and (_inside(p,strip) or
                       any(math.dist(p,_closest(p,c,d))<rad for c,d in _edges(strip))) for p,rad in trees):
                    continue
                records.append(dict(feature=feature,index=i,q=q,r=r,street=street,district=zone,use=use,reach=reach))
                accepted+=1
                break
            if accepted>=32:
                break
    return records


def on_frontage(points,record):
    """Only retire ornaments on the front and on explicitly rebuilt side walls."""
    for wall in [record]+record.get('lot',{}).get('sides',[]):
        f=_Facade(None,wall['q'],wall['r'])
        for x,y,z in points:
            dx,dy=x-f.q[0],y-f.q[1]
            t,d=dx*f.u[0]+dy*f.u[1],dx*f.n[0]+dy*f.n[1]
            if not (-.02<=t<=f.length+.02 and -.002<=d<=2.65):
                break
        else:
            return True
    return False


def review_views(scene,records):
    # Feature the architecture that distinguishes each street. The placement
    # list deliberately includes many ordinary houses of similar dimensions.
    preferred={
        'Lower Duval':('duval_shop','timber_shop'),
        'Caroline Street':('lodging_gallery','double_gallery'),
        'Fleming Street':('eyebrow','single_gallery'),
        'Bahama Village':('cigar_cottage','single_gallery'),
        'Duval at Fleming':('timber_shop','duval_shop'),
        'White Street':('double_gallery','eyebrow'),
        'Flagler Avenue':('bungalow',),
        'North Roosevelt':('shopping_arcade',),
        'Duck Avenue':('bungalow',),
        'Stock Island':('service_bays',),
    }
    buildings=scene['buildings']
    footprints=[b['outer'] for b in buildings]
    grid=_Grid()
    for i,ring in enumerate(footprints):
        grid.add(i,_bbox(ring))

    def visible(f,row,eye):
        # Check the whole field between the two outer jambs, including any wing
        # of the target building itself. Treat each footprint as a solid column:
        # a street camera should see the frontage without looking over a roof.
        wedge=[eye[:2],f.point(.15,.12,0)[:2],f.point(f.length-.15,.12,0)[:2]]
        for i in grid.query(_bbox(wedge,1.1)):
            ring=footprints[i]
            clearance=.03 if i==row['index'] else 1.05
            if (_inside(eye[:2],ring) or _inside(ring[0],wedge) or
                any(_segment_distance(a,b,c,d)<clearance
                    for a,b in _edges(ring) for c,d in _edges(wedge))):
                return False
        return True

    choices=[]
    for zone,_,_ in DISTRICTS:
        eligible=[row for row in records if row['district']==zone]
        if not eligible:
            continue
        def rank(row):
            styles=preferred[zone]
            style=row.get('style')
            priority=styles.index(style) if style in styles else len(styles)
            return (priority,row['reach']<1.49, abs(math.dist(row['q'],row['r'])-12),row['feature'])
        for row in sorted(eligible,key=rank):
            f=_Facade(None,row['q'],row['r'])
            model=_model(buildings[row['index']])
            ground,height=model['ground'],model['height']
            look=f.point(f.length*.50,0,ground+height*.48)
            # At 73° horizontal FOV, vertical coverage at 16:9 is about 0.83
            # times the viewing distance. Leave room for the roof and steps.
            distance=max(10.,1.03*f.length,1.52*(height+.5)+row['reach'])
            eye_height=min(5.2,max(2.3,height*.52))
            poses=(f.point(f.length*t,distance,ground+eye_height) for t in (-.08,1.08,.23,.77,.50))
            eye=next((p for p in poses if visible(f,row,p)),None)
            if eye:
                choices.append(dict(name=zone+' | '+row['street'] if zone!=row['street'] else zone,
                                    eye=eye,look=look,fov=73,feature=row['feature'],district=zone))
                break
        else:
            raise ValueError('No unobstructed street review camera in '+zone)
    return choices


def build(scene,grounds,Batch,export):
    import KeyWestBuildingLots, KeyWestCommercialStreets, KeyWestResidentialStreets
    groups={}
    styles=Counter()
    records=[]
    safety=_Safety(scene)
    planned=plan(scene,grounds,safety)
    lots=KeyWestBuildingLots.LotClearance(safety,grounds,planned)
    lot_details=Counter()
    for row in planned:
        b=scene['buildings'][row['index']]
        model=_model(b)
        model.update(street_reach_m=row['reach'],street_legacy_porch=False,street_use=row['use'])
        g=_Geometry()
        f=_Facade(g,row['q'],row['r'])
        f.clearance_m=row['reach']
        key=int.from_bytes(hashlib.sha256(b['id'].encode()).digest()[:6],'big')
        artist=KeyWestCommercialStreets if row['use'] in BUSINESS else KeyWestResidentialStreets
        style=artist.decorate(g,b,model,f,key,2)
        if not style or not g.faces:
            continue
        lot,counts=KeyWestBuildingLots.decorate(g,row,model,style,key,lots)
        lot_details.update(counts)
        tile=tile_for(b,256)
        batch=groups.setdefault(tile,Batch())
        for pts,mat,tint in g.faces:
            batch.face([(x-tile[0]*256,y-tile[1]*256,z) for x,y,z in pts],mat,tint)
        records.append(dict(row,style=style,triangles=g.triangles,lot=lot))
        styles[style]+=1
    for (n,e),batch in sorted(groups.items()):
        export(tile_name('KWS_Frontages_',(n,e)),batch,position=(n*256,e*256,0),
               role='street_frontages',collision=False,metadata=dict(cull_distance_m=920))
    if len(styles)<4 or len(records)<100:
        raise ValueError('Insufficient street architecture coverage: '+str(styles))
    return dict(frontages=records,styles=dict(styles),views=review_views(scene,records),
                triangles=sum(r['triangles'] for r in records),tiles=len(groups),lot_details=dict(lot_details))
