"""Original island shade trees and offline NAIP-guided placements for Key West."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import random


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'Art/KeyWestHarbour/Data/canopy.json'
MATERIALS = {
    'KWH_Branch': dict(color=[.26, .175, .102], roughness=.93, vertex_color=True),
    'KWH_Leaves': dict(color=[.105, .235, .063], roughness=.78, vertex_color=True, two_sided=True),
}
VARIANTS = [
    ('KWH_Seagrape', 5.3, 2.05, 8),
    ('KWH_GumboLimbo', 8.4, 2.85, 9),
    ('KWH_ShadeCrown', 9.8, 3.30, 10),
]


def crown(batch, rng, center, width, depth, tint):
    """An asymmetric leafy spray with a shaded center and a broken leaf silhouette."""
    x,y,z = center
    count = 9
    phase = rng.random()*math.tau
    lower, outer, top = [], [], []
    for j in range(count):
        angle = phase + math.tau*(j+rng.uniform(-.18,.18))/count
        radius = width*rng.uniform(.72,1.19)
        dx,dy = radius*math.cos(angle), .80*radius*math.sin(angle)
        outer.append((x+dx,y+dy,z+rng.uniform(-.19,.16)*depth))
        lower.append((x+.60*dx,y+.56*dy,z-depth*rng.uniform(.39,.64)))
        top.append((x+.54*dx,y+.53*dy,z+depth*rng.uniform(.42,.88)))
    def shade(amount):
        return tuple(min(1., c*amount) for c in tint)
    for i in range(count):
        k = (i+1)%count
        tone = rng.uniform(.88,1.08)
        batch.face([outer[i],outer[k],top[k],top[i]],'KWH_Leaves',shade(tone*.81))
        batch.face([lower[i],lower[k],outer[k],outer[i]],'KWH_Leaves',shade(tone*.56))
        batch.face([top[i],top[k],(x+.07*width,y,z+.92*depth)],'KWH_Leaves',shade(tone))
        batch.face([lower[k],lower[i],(x,y,z-.68*depth)],'KWH_Leaves',shade(tone*.55))
        # One tapered folded leaf group extends from each outer facet.
        ox,oy,oz = outer[i]
        dx,dy = ox-x,oy-y
        dx,dy = dx/width,dy/width
        length = rng.uniform(.27,.53)*width
        base = (ox-.22*dx,oy-.22*dy,oz+.10)
        tip = (ox+length*dx,oy+length*dy,oz-.37*length)
        middle = (ox+.34*length*dx,oy+.34*length*dy,oz+.13)
        for sign in (-1,1):
            edge = (middle[0]-sign*length*.40*dy,middle[1]+sign*length*.40*dx,oz)
            points = [base,middle,tip,edge]
            batch.face(points if sign==1 else list(reversed(points)), 'KWH_Leaves', shade(tone*(.89 if sign==1 else .69)))


def make_models(Batch, export):
    catalog = []
    for i,(name,height,width,branches) in enumerate(VARIANTS):
        rng = random.Random(9874+i)
        b = Batch()
        trunk = (.14,-.12,height*.37)
        b.rod((0,0,-.08),trunk,height*.043,'KWH_Branch',sides=9,tip=height*.028)
        tint = ((.82,.96,.71),(.79,.88,.74),(.68,.83,.78))[i]
        for j in range(branches):
            angle = j*2.39996+rng.uniform(-.33,.33)
            dx,dy = math.cos(angle),math.sin(angle)
            reach = width*rng.uniform(.70,1.16)
            rise = height*rng.uniform(.54,.78)
            fork = (dx*reach*.45,dy*reach*.45,rise*.84)
            tip = (dx*reach,dy*reach,rise)
            b.rod(trunk,fork,height*.023,'KWH_Branch',sides=6,tip=height*.015)
            b.rod(fork,tip,height*.015,'KWH_Branch',sides=5,tip=.055)
            crown(b,rng,tip,width*rng.uniform(.46,.63),height*.16,tint)
            side = (-dy*.29*reach,dx*.29*reach)
            crown(b,rng,(fork[0]+side[0],fork[1]+side[1],rise+height*.10),width*.54,height*.145,tint)
        crown(b,rng,(.20, .09, height*.85),width*.63,height*.17,tint)
        radius = max(math.hypot(x,y) for x,y,z in b.vertices)
        triangles = sum(len(face)-2 for face in b.faces)
        metadata = dict(radius_m=radius, triangles_full=triangles, height_m=max(p[2] for p in b.vertices))
        export(name,b,role='tree',collision=False,metadata=metadata)
        catalog.append(dict(asset=name, **metadata))
    return catalog


def generate():
    from PIL import Image
    from shapely.geometry import LineString, Point, Polygon
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    from GenerateKeyWestDetail import Batch

    data = ROOT/'Art/KeyWest/Data'
    source = data/'scene.json'
    scene = json.loads(source.read_bytes())
    models = make_models(Batch,lambda *args,**kw: None)
    land = unary_union([Polygon(p['outer'], p['holes']) for p in scene['land_polygons']])
    land_edge = land.boundary
    exclusion = [Polygon(p['outer']) for p in scene['buildings']]
    exclusion += [LineString(r['points']).buffer(r['width_m']/2+.75) for r in scene['roads']+scene['piers']]
    airport = unary_union([LineString(r['points']) for r in scene['runways']]).convex_hull.buffer(125)
    exclusion.append(airport)
    for run in scene['runways']:
        if run['kind'] == 'runway':
            a,b = run['points'][0],run['points'][-1]
            dx,dy = (b[0]-a[0])/math.dist(a,b),(b[1]-a[1])/math.dist(a,b)
            exclusion.append(LineString([(a[0]-dx*450,a[1]-dy*450),(b[0]+dx*450,b[1]+dy*450)]).buffer(115))
    palm_source = ROOT/'Art/KeyWest/Exports/assets.json'
    for record in json.loads(palm_source.read_bytes())['placements']:
        if record['asset'].startswith('KW_Palm'):
            exclusion.append(Point(*record['position_m'][:2]).buffer(2.5))
    obstacles = STRtree(exclusion)
    boundaries = STRtree([land_edge])
    imagery = []
    for tile in scene['imagery_tiles']:
        path = data/tile['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != tile['sha256']:
            raise ValueError(f'Unexpected imagery {path.name}')
        with Image.open(path) as image:
            image.load()
            imagery.append((tile['bounds_ne'],image.convert('RGB')))
    def green_patch(n,e):
        for (n0,e0,n1,e1),image in imagery:
            if n0<=n<n1 and e0<=e<e1:
                x,y = int((e-e0)*image.width/(e1-e0)), int((n1-n)*image.height/(n1-n0))
                if not (1<=x<image.width-1 and 1<=y<image.height-1):
                    return False
                shades = [image.getpixel((x+dx,y+dy)) for dx,dy in ((0,0),(-1,0),(1,0),(0,1),(0,-1))]
                greens = [g>=r*1.08 and g>=b*1.12 and r+g+b>=100 for r,g,b in shades]
                # A green center + corona and real brightness variation reject
                # most bare lawns, asphalt and painted roofs.
                return greens[0] and sum(greens)>=4 and max(g for r,g,b in shades)-min(g for r,g,b in shades)>=10
        return False
    rng = random.Random(864127)
    cells = defaultdict(list)
    records = []
    regions = [('old_town',(-2450,-4290,500,-1770),840),
               ('new_town',(-1940,-1770,1600,1250),830),
               ('eastern_island',(-1750,1250,2810,4310),620)]
    for zone,(n0,e0,n1,e1),wanted in regions:
        count = 0
        for attempt in range(125000):
            if count >= wanted:
                break
            n,e = round(rng.uniform(n0,n1),3),round(rng.uniform(e0,e1),3)
            if not green_patch(n,e):
                continue
            model = rng.choice(models)
            scale = round(rng.uniform(.73,1.10),4)
            radius = model['radius_m']*scale
            point = Point(n,e)
            if (not land.contains(point) or len(boundaries.query(point,predicate='dwithin',distance=radius)) or
                    len(obstacles.query(point,predicate='dwithin',distance=radius+.50))):
                continue
            row,col = math.floor(n/16),math.floor(e/16)
            if any(math.hypot(n-nn,e-ee)<radius+rr+1 for i in range(row-1,row+2) for j in range(col-1,col+2)
                   for nn,ee,rr in cells.get((i,j),())):
                continue
            cells[row,col].append((n,e,radius))
            records.append(dict(asset=model['asset'], position_m=[n,e,scene['terrain']['land_height_m']],
                                yaw_deg=round(rng.uniform(0,359.99),3), scale=[scale]*3, placement_zone=zone))
            count += 1
    if not 1000<=len(records)<=3000:
        raise ValueError(f'Canopy density outside the budget: {len(records)}')
    return dict(schema=1, units='metres', axes=scene['axes'], models=models, placements=records,
                source_scene_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                imagery='USGS/USDA NAIP; inferred broadleaf canopy from green pixels and local tonal variation',
                geography='OpenStreetMap contributors, ODbL; mapped building/road/runway exclusions',
                asset_source='Original procedural branches and layers of leaf clusters',
                statistics=dict(placements=len(records),by_area=dict(Counter(r['placement_zone'] for r in records)),
                                by_model=dict(Counter(r['asset'] for r in records))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = generate()
    if args.verify:
        if json.loads(OUTPUT.read_bytes()) != result:
            raise ValueError('Saved canopy differs from regenerated canopy')
    else:
        from KeyWestGround import save_json
        save_json(OUTPUT,result)
    print(json.dumps(result['statistics']))
