"""Run with Blender --background --python-exit-code 1 --python Tests/waterfront_docks.py."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def verify():
    import bpy
    from mathutils import Vector
    sys.path.insert(0,str(ROOT/'Art'))
    from GenerateKeyWest import projected_uv
    from GenerateKeyWestDetail import Batch
    import KeyWestWaterfrontDocks as docks
    data = ROOT/'Art/KeyWest/Data'
    scene = json.loads((data/'scene.json').read_bytes())
    raw = json.loads((data/'raw/osm_d0670b3989335d56.json').read_bytes())
    tags = [r['tags'] for r in raw['elements'] if 'way/'+str(r['id'])+'/0' in docks.SOURCE_IDS]
    assert len(tags)==3 and all(t['surface']=='concrete' and t['area']=='yes' and t['floating']=='yes' for t in tags)
    batches = {}
    def collect(name, batch, **kwargs):
        batches[name] = batch
    docks.build(scene,Batch,collect)
    with bpy.data.libraries.load(str(ROOT/'Art/KeyWest/KeyWest.blend'),link=False) as (_,lib):
        lib.meshes = ['KW_Geo_piers']
    mesh, = lib.meshes
    colors,uv = mesh.color_attributes['Color'].data,mesh.uv_layers[0].data
    original = Counter()
    for poly in mesh.polygons:
        corners = tuple((tuple(mesh.vertices[mesh.loops[i].vertex_index].co),tuple(colors[i].color)[:3],
                         tuple(uv[i].uv)) for i in poly.loop_indices)
        original[mesh.materials[poly.material_index].name.split('.')[0],corners] += 1
    batch = batches['KWQ_Filtered_GeoPiers']
    retained = Counter()
    for face,index,tint in zip(batch.faces,batch.face_slots,batch.colors):
        points = [batch.vertices[i] for i in face]
        normal = (Vector(points[1])-Vector(points[0])).cross(Vector(points[2])-Vector(points[0]))
        corners = tuple((p,tint,tuple(Vector(projected_uv(p,normal)))) for p in points)
        retained[batch.slots[index],corners] += 1
    assert not retained-original and sum((original-retained).values())==12
    assert sum(retained.values())==1545

    platforms = batches['KWQ_ConcreteFloats']
    assert len(platforms.faces)==90
    for i,source_id in enumerate(docks.SOURCE_IDS):
        ring = next(p['points'] for p in scene['piers'] if p['id']==source_id)
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]))<0:
            ring = ring[::-1]
        for face in platforms.faces[30*i:30*(i+1)]:
            for index in face:
                n,e,_ = platforms.vertices[index]
                n += docks.ORIGIN[0]
                e += docks.ORIGIN[1]
                assert all((b[0]-a[0])*(e-a[1])-(b[1]-a[1])*(n-a[0])>=-1e-6
                           for a,b in zip(ring,ring[1:]))
    print('PASS 3 true concrete footprints, 12 old ribbons removed, 1545 exact neighboring faces')


if __name__=='__main__':
    verify()
