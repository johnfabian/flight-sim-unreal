"""Verify camera-visible wharf coverage and retention of the previous pier meshes with Blender."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWest import area,projected_uv
from GenerateKeyWestDetail import Batch
import KeyWestOldTownDocks as docks


def original(folder,name):
    import bpy
    with bpy.data.libraries.load(str(ROOT/'Art'/folder/(folder+'.blend')),link=False) as (_,lib):
        lib.meshes=[name]
    mesh,=lib.meshes
    colors,uv=mesh.color_attributes['Color'].data,mesh.uv_layers[0].data
    faces=Counter()
    for p in mesh.polygons:
        corners=tuple((tuple(mesh.vertices[mesh.loops[i].vertex_index].co),tuple(colors[i].color)[:3],
                       tuple(uv[i].uv)) for i in p.loop_indices)
        faces[mesh.materials[p.material_index].name.split('.')[0],corners]+=1
    bpy.data.meshes.remove(mesh)
    return faces


def source_key(batch):
    from mathutils import Vector
    result=Counter()
    for f,index,tint in zip(batch.faces,batch.face_slots,batch.colors):
        coords=[batch.vertices[i] for i in f]
        n=(Vector(coords[1])-Vector(coords[0])).cross(Vector(coords[2])-Vector(coords[0]))
        corners=tuple((v,tint,tuple(Vector(projected_uv(v,n)))) for v in coords)
        result[batch.slots[index],corners]+=1
    return result


def verify():
    s=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
    tags={w['id']:w.get('tags',{}) for w in json.loads(
        (ROOT/'Art/KeyWest/Data/raw/osm_d0670b3989335d56.json').read_bytes())['elements'] if w['type']=='way'}
    assert all(tags[i]['area']=='yes' for i in docks.AREAS)
    assert all(tags[i]['surface']=='concrete' for i in docks.AREAS[:4])
    assert all('width' not in tags[i] for i in docks.FINGERS)
    batches={}
    def collect(name,batch,**kw):
        batches[name]=batch
    stats=docks.build(s,Batch,collect)
    absent={'KWD_Dock_Nm004_Em015','KWH_Berths_Nm004_Em015'}
    assert set(stats['hidden_source_meshes'])==absent
    for name,removed in stats['removed_faces'].items():
        folder='KeyWestWaterfront' if name.startswith('KWQ') else 'KeyWestDetail' if name.startswith('KWD') else 'KeyWestHarbour'
        before=original(folder,name)
        if name in absent:
            assert sum(before.values())==removed
            continue
        after=source_key(batches['KWO_Filtered_'+name])
        assert not after-before and sum((before-after).values())==removed,name
    assert stats['removed_faces']['KWQ_Filtered_GeoPiers']==47

    # Real mapped polygons used to have only a wood ribbon along each edge.
    # The combined area is now covered once, including both concave platforms.
    piers=docks.source_piers(s)
    deck=batches['KWO_OpalMarinaDocks']
    concrete=sum(area([deck.vertices[i][:2] for i in f]) for f,sl in zip(deck.faces,deck.face_slots)
        if deck.slots[sl]==docks.CONCRETE and len({round(deck.vertices[i][2],6) for i in f})==1)
    assert abs(concrete-sum(abs(area(piers[i]['points'][:-1])) for i in docks.AREAS))<.03
    wood=sum(area([deck.vertices[i][:2] for i in f]) for f,sl in zip(deck.faces,deck.face_slots)
        if deck.slots[sl]==docks.WOOD and all(abs(deck.vertices[i][2]-1.225)<.00001 for i in f))
    expected=sum(docks.frame(*piers[i]['points'])[0]*width for i,width in docks.FINGERS.items())
    assert abs(wood-expected)<.001 and all(width<2.4 for width in docks.FINGERS.values())
    print('PASS exact original neighbours, no duplicate old skins, mapped concrete and finger top areas',
          stats['removed_faces'],round(concrete,1),round(wood,1))


if __name__=='__main__':
    verify()
