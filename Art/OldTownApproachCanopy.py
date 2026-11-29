"""Place broadleaf crowns on photographed green patches along the Old Town approach."""
import json
import math
from pathlib import Path

from PIL import Image
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
# Local coordinates in north/east metres. The radii describe the part of each
# neighborhood visible from the harbor, and the final value caps its instances.
GARDENS = (
    ('Custom House and Front', -755, -3751, 112, 22),
    ('Whitehead and Greene', -845, -3608, 140, 28),
    ('Duval courtyards', -660, -3553, 128, 25),
    ('North end of Duval', -509, -3700, 86, 15),
)


def extent():
    return unary_union([Point(n,e).buffer(radius) for _,n,e,radius,_ in GARDENS])


def native_images(area):
    manifest = json.loads((ROOT/'Art/KeyWestDetail/Ground/Data/imagery.json').read_bytes())
    images = []
    for tile in manifest['tiles']:
        bounds = tile['bounds_ne']
        if tile['region']=='oldtown' and area.intersects(box(*bounds)):
            with Image.open(ROOT/tile['file']) as image:
                images.append((bounds,image.convert('RGB')))
    return images


SAMPLES = ((0,0),(1.2,0),(-1.2,0),(0,1.2),(0,-1.2),(2.4,2.4),(-2.4,2.4),(2.4,-2.4),(-2.4,-2.4))


def leaf_support(images,n,e):
    # Slightly wider than a car or an ornamental shrub. Require both leafy
    # hues and variation within the patch to avoid filling flat lawns.
    greens = []
    for dn,de in SAMPLES:
        north,east = n+dn,e+de
        for (n0,e0,n1,e1),image in images:
            if n0<north<=n1 and e0<=east<e1:
                x = int((east-e0)*image.width/(e1-e0))
                y = int((n1-north)*image.height/(n1-n0))
                r,g,b = image.getpixel((x,y))
                # The winter aerial has olive canopy, with very similar red
                # and green channels, and blue-gray directional shadows.
                if g>=r*.975 and g>b*1.105 and r>b*1.025 and 36<=g<200:
                    greens.append(g)
                elif dn==0 and de==0:
                    return 0
                break
    return len(greens) if len(greens)>=5 and max(greens)-min(greens)>=15 else 0


def plan(scene, inherited, radii, hardscape, street_objects):
    area = extent()
    images = native_images(area)
    margin = box(*area.bounds).buffer(15)
    obstacles = [hardscape, *inherited, *street_objects]
    for building in scene['buildings']:
        footprint = Polygon(building['outer'],building['holes'])
        if margin.intersects(footprint):
            obstacles.append(footprint)
    for line in scene['roads']+scene['piers']:
        spine = LineString(line['points'])
        if margin.intersects(spine):
            obstacles.append(spine.buffer(line['width_m']/2))
    land = unary_union([Polygon(p['outer'],p['holes']).intersection(margin) for p in scene['land_polygons']])
    obstacles.append(land.boundary)
    index = STRtree(obstacles)
    placed = []
    for zone,n0,e0,reach,budget in GARDENS:
        candidates = []
        for row in range(-reach,reach,4):
            for col in range(-reach,reach,4):
                if row*row+col*col > reach*reach:
                    continue
                # A small repeatable displacement avoids rows of planted street trees.
                seed = ((n0+row)*73856093 ^ (e0+col)*19349663) & 0xffffffff
                n = n0+row+((seed%29)-14)/10
                e = e0+col+(((seed//29)%29)-14)/10
                votes = leaf_support(images,n,e)
                if not votes:
                    continue
                center = Point(n,e)
                if not land.covers(center):
                    continue
                clear = center.distance(obstacles[index.nearest(center)])-.70
                if clear<2.75:
                    continue
                asset = ('KWH_GumboLimbo','KWH_ShadeCrown','KWH_Seagrape')[seed%3]
                scale = min(.85+((seed//97)%38)/100, clear/radii[asset])
                if scale<.61:
                    continue
                width = math.floor(scale*100)/100
                radius = width*radii[asset]
                score = votes + .38*radius + ((seed//997)%71)/100
                candidates.append((score,n,e,asset,width,radius,seed,votes))
        zone_count = 0
        for _,n,e,asset,width,radius,seed,votes in sorted(candidates,reverse=True):
            if any(math.hypot(n-p['position_m'][0],e-p['position_m'][1]) <
                   radius+p['radius_m']+1.25 for p in placed):
                continue
            height = round(width*(.89+((seed//113)%18)/100),3)
            placed.append(dict(asset=asset,position_m=[round(n,3),round(e,3),scene['terrain']['land_height_m']],
                               scale=[width,width,height],yaw_deg=seed%360,radius_m=round(radius,4),
                               green_samples=votes,zone=zone,source='January 2023 NAIP shade canopy'))
            zone_count += 1
            if zone_count==budget:
                break
    return placed
