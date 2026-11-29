"""Place independent walking circuits on the actual modeled sidewalk polygons."""
import math
import random


def plan(scene, source, obstacles, waterfront):
    from shapely.geometry import LineString
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    safe=source['walk'].buffer(-.36).difference(source['corners'].buffer(7.3))
    safe=safe.difference(unary_union(obstacles).buffer(.43)).difference(source['walls'].buffer(.55))
    routes=[]
    occupied=[]
    rng=random.Random(33040)
    def lines(shape):
        if shape.geom_type=='LineString':
            yield shape
        elif hasattr(shape,'geoms'):
            for part in shape.geoms:
                yield from lines(part)
    def populate(center, mask, street, height):
        for path in lines(center.intersection(mask)):
            if path.length<8.2:
                continue
            count=math.ceil(path.length/17)
            for idx in range(count):
                lo=path.interpolate((idx+.06)*path.length/count)
                hi=path.interpolate((idx+.94)*path.length/count)
                segment=LineString([lo,hi])
                if segment.length<6 or not mask.covers(segment) or any(segment.distance(old)<1.15 for old in occupied):
                    continue
                occupied.append(segment)
                position=lambda p:[round(p.x,3),round(p.y,3),height]
                routes.append(dict(street=street,start=position(lo),end=position(hi),
                                   speed=round(rng.uniform(.99,1.42),3),phase=round(rng.random(),4),
                                   scale=round(rng.uniform(.94,1.065),3)))
    for road,center,_ in source['roads']:
        street=road['source_tags'].get('name')
        if street:
            for side in (-1,1):
                populate(center.offset_curve(side*(road['width_m']/2+1.12)),safe,street,2.12)
    # Use the continuous underlay of the authored pavers, excluding its beds and furniture.
    surfaces=[Polygon([p[:2] for p in xyz]) for group,_,xyz in waterfront['faces']
              if group=='walk' and xyz[0][2]==2.132]
    plaza=unary_union(surfaces).buffer(-.44).difference(unary_union(obstacles).buffer(.55))
    for road in scene['roads']:
        if road['kind'] in ('pedestrian','footway','path') and road['source_tags'].get('footway')!='crossing':
            center=LineString(road['points'])
            if center.intersects(plaza):
                populate(center,plaza,'Mallory Square waterfront',2.155)
    return routes
