"""Inspect the editable Sandpiper scene and check printed ink against the curved aircraft skin."""
import json
from pathlib import Path


def verify():
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    root=Path(__file__).resolve().parents[1]
    records=json.loads((root/'Art/OldTownAircraft/Exports/assets.json').read_bytes())['assets']
    originals=json.loads((root/'Art/Exports/assets.json').read_bytes())['assets'][:26]
    pivots={s['name']:s['pivot'] for s in originals}
    assert len(records)==13 and len(pivots)==26
    for r in records:
        mesh=bpy.data.objects[r['name']].data
        assert (bpy.data.objects[r['name']].location-Vector(pivots[r['name']])).length<.0001
        assert all(p.area>1e-10 for p in mesh.polygons), 'Degenerate face in '+r['name']
        if r['name'] not in ('Airframe','WingRight'):continue
        decals={i for i,m in enumerate(mesh.materials) if m.name=='SP_Markings'}
        skin=[list(p.vertices) for p in mesh.polygons if p.material_index not in decals]
        bvh=BVHTree.FromPolygons([v.co for v in mesh.vertices],skin)
        visible=covered=0
        most_buried=0
        for p in mesh.polygons:
            if p.material_index not in decals:continue
            for vertex in p.vertices:
                center=p.center*.55+mesh.vertices[vertex].co*.45
                hit,_,_,distance=bvh.ray_cast(center+p.normal*.035,-p.normal,.035)
                if distance is not None and distance<.0348:
                    covered+=1
                    if covered<=8:
                        print('Covered sample',tuple(round(v,4) for v in center),'at',tuple(round(v,4) for v in hit))
                    most_buried=max(most_buried,.035-distance)
                else:visible+=1
        print(r['name'],'surface decal samples',visible,'clear',covered,'covered, max submergence',most_buried,flush=True)
        assert covered==0, 'Paint markings penetrate the skin on '+r['name']
    print('AERONAUT_SANDPIPER_GEOMETRY_PASS',flush=True)


if __name__=='__main__':
    verify()
