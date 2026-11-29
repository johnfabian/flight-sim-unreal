"""Export the local Custom House block. The two preceding editions supply the context."""
import json
from pathlib import Path
import sys

import bmesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestHarbour import export_scene, Batch
import KeyWestWaterfrontBlock as block
import KeyWestWaterfrontStreet as street
import KeyWestWaterfrontDocks as docks


def prepare_export_mesh(mesh, role):
    """Reject sub-centimetre roof and paving slivers in the FBX, retaining editable source faces."""
    if role == 'block_replacement':
        return
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        mesh.update()
        mesh.calc_tangents(uvmap='UVMap')
        unstable = []
        for face in mesh.polygons:
            a,b,c = (mesh.vertices[i].co for i in face.vertices)
            longest = max((b-a).length, (c-a).length, (c-b).length)
            altitude = (b-a).cross(c-a).length/max(longest, 1e-30)
            zero_tangent = any(mesh.loops[i].tangent.length_squared < .5 for i in face.loop_indices)
            # At very acute corners, MikkTSpace's single-precision angle can round
            # to zero after FBX converts metres to centimetres. The same issue
            # can occur on the reflected FBX even when the source basis is valid.
            if zero_tangent or (altitude < .01 and altitude < longest*.0006):
                if altitude >= .01:
                    raise ValueError(f'{mesh.name} has an unstable tangent on a visible face {face.index}')
                unstable.append(face.index)
        if unstable:
            bm.clear()
            bm.from_mesh(mesh)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in unstable], context='FACES')
            bm.to_mesh(mesh)
            mesh.update()
    finally:
        bm.free()


def generate():
    harbour = json.loads((ROOT/'Art/KeyWestHarbour/Exports/assets.json').read_text())
    definitions = {**harbour['materials'],**block.MATERIALS,**street.MATERIALS,**docks.MATERIALS}
    scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text())
    def build(export):
        return dict(block=block.build(scene,Batch,export),street=street.build(scene,Batch,export),
                    docks=docks.build(scene,Batch,export))
    out = ROOT/'Art/KeyWestWaterfront/Exports'
    print('AERONAUT_WATERFRONT_ART_READY',export_scene(out,definitions,'KeyWestWaterfront.blend',build,prepare_export_mesh))


if __name__ == '__main__':
    generate()
