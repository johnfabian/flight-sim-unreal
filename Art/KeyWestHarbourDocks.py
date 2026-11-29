"""Layer planking, rub rails and dock fittings on the mapped active berths."""
import math
from collections import defaultdict

TILE = 256


def box(batch, pos, x0,x1,y0,y1,z0,z1,material):
    points = [pos(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
    for face in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        batch.face([points[k] for k in face],material)


def build(scene, fleet, Batch, export):
    piers = {p['id']:p for p in scene['piers'] if p['kind']=='pier' and not p.get('bridge')
             and p['points'][0]!=p['points'][-1]}
    berths = defaultdict(list)
    for r in fleet['placements']:
        if r.get('state')=='moored':
            berths[r['pier_id'],r['segment_index']].append(r)
    groups = {}
    # The detail map has existing bollards at midpoints of selected 12m
    # stations. Reserve every possible previous station before placing fixtures.
    occupied = defaultdict(list)
    def reserve(n,e):
        occupied[math.floor(n/3),math.floor(e/3)].append((n,e))
    def space(n,e):
        cn,ce = math.floor(n/3),math.floor(e/3)
        return all(math.hypot(n-x,e-y)>1.55 for i in range(cn-1,cn+2)
                   for j in range(ce-1,ce+2) for x,y in occupied[i,j])
    for pier in piers.values():
        width = min(8,max(1.5,pier['width_m']))
        for a,b in zip(pier['points'],pier['points'][1:]):
            length = math.dist(a,b)
            if length<7:
                continue
            dx,dy = (b[0]-a[0])/length,(b[1]-a[1])/length
            steps = max(1,int(length/12))
            for k in range(steps):
                x = (k+.5)*length/steps
                for side in (-1,1):
                    y = side*(width/2-.33)
                    reserve(a[0]+dx*x-dy*y,a[1]+dy*x+dx*y)
    counts = dict(berth_segments=0, planks=0, piles=0, pedestals=0)
    total_m = 0.
    for (pier_id,index),records in sorted(berths.items()):
        pier = piers[pier_id]
        a,b = pier['points'][index:index+2]
        length = math.dist(a,b)
        dx,dy = (b[0]-a[0])/length,(b[1]-a[1])/length
        tile = (math.floor((a[0]+b[0])/(2*TILE)),math.floor((a[1]+b[1])/(2*TILE)))
        if tile not in groups:
            groups[tile] = (Batch(), set())
        batch,sources = groups[tile]
        sources.add(pier_id)
        def pos(x,y,z):
            return (a[0]+dx*x-dy*y-tile[0]*TILE,a[1]+dy*x+dx*y-tile[1]*TILE,z)
        # Keep corners away from junctions. Model the occupied stretch of each
        # segment, keeping unsupported continuation/shore connections original.
        centers = [(r['position_m'][0]-a[0])*dx+(r['position_m'][1]-a[1])*dy for r in records]
        half = pier['width_m']/2
        left,right = max(half+.35,min(centers)-18), min(length-half-.35,max(centers)+18)
        if right-left<3:
            raise ValueError('Berth segment is too short for dock detailing')
        total_m += right-left
        counts['berth_segments'] += 1
        # Closed shallow timber courses. A thin strip of the existing underlying
        # wood is visible between boards. Tops clear the older 1.175m skins.
        planks = max(1,round((right-left)/.255))
        counts['planks'] += planks
        for i in range(planks):
            start = left+(right-left)*i/planks
            end = left+(right-left)*(i+1)/planks
            box(batch,pos,start+.006,end-.006,-half+.11,half-.11,1.184,1.234,'KWD_DockWood')
        for side in (-1,1):
            # A visible timber edge (~half a metre deep), dark rubbing wale,
            # and continuous hardwood perimeter board, all within mapped width.
            def band(y1,y2,z1,z2,mat):
                ys = sorted((side*y1,side*y2))
                box(batch,pos,left,right,ys[0],ys[1],z1,z2,mat)
            band(half-.12,half-.045,.65,1.225,'KWD_DockWood')
            band(half-.046,half-.012,.88,1.037,'KWD_DockRubber')
            band(half-.101,half-.040,1.225,1.244,'KWD_DockWood')
            intervals = max(1,int((right-left)/7.0))
            for k in range(intervals+1):
                x = left+.33+(right-left-.66)*k/intervals
                y = side*(half-.30)
                n,e = pos(x,y,0)[:2]
                n += tile[0]*TILE; e += tile[1]*TILE
                if not space(n,e):
                    continue
                reserve(n,e)
                batch.rod(pos(x,y,-1.35),pos(x,y,1.83),.16,'KWD_DockWood',sides=8,tip=.153)
                batch.rod(pos(x,y,1.83),pos(x,y,1.93),.17,'KWD_Trim',sides=8,tip=.10)
                counts['piles'] += 1
                # Occasional shore-power cabinet; set back from its pile.
                if counts['piles']%8==3 and half>=1.65:
                    y = side*(half-1.0)
                    box(batch,pos,x-.18,x+.18,y-.17,y+.17,1.234,1.92,'KWD_Trim')
                    box(batch,pos,x-.20,x+.20,y-.19,y+.19,1.92,1.98,'KWD_DockMetal')
                    sy = sorted((y+side*.171,y+side*.181))
                    box(batch,pos,x-.097,x+.097,*sy,1.46,1.71,'KWD_DockRubber')
                    counts['pedestals'] += 1
    triangles = 0
    def label(k):
        return ('p' if k>=0 else 'm')+str(abs(k)).zfill(3)
    for (n,e),(batch,sources) in sorted(groups.items()):
        triangles += sum(len(face)-2 for face in batch.faces)
        export('KWH_Berths_N'+label(n)+'_E'+label(e),batch,position=(n*TILE,e*TILE,0),
               role='dock',collision=False,metadata=dict(cull_distance_m=1050,source_piers=sorted(sources)))
    return dict(**counts,source_piers=len({p for p,i in berths}),tiles=len(groups),
                detailed_length_m=round(total_m,2),triangles=triangles)
