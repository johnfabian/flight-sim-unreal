"""Restore the mapped outlines of three floating concrete platforms off Mallory Square."""
from collections import Counter
import math
from pathlib import Path
import struct

from GenerateKeyWest import MATERIALS as ORIGINAL_MATERIALS


ROOT = Path(__file__).resolve().parents[1]
SOURCE_IDS = ('way/1158807128/0', 'way/1158807129/0', 'way/1158807130/0')
MATERIALS = {'KW_Wood': ORIGINAL_MATERIALS['KW_Wood']}
ORIGIN = (-640., -3872., 0.)


def old_strip_key(points):
    # Stored coordinates are 32-bit floats. Ignore winding for matching only.
    return tuple(sorted(struct.pack('<fff', *p) for p in points))


def filtered_piers(piers, Batch):
    import bpy
    keys = Counter()
    for pier in piers:
        for a, b in zip(pier['points'], pier['points'][1:]):
            length = math.dist(a, b)
            nx = -(b[1]-a[1])/length * pier['width_m']/2
            ny = (b[0]-a[0])/length * pier['width_m']/2
            keys[old_strip_key([(p[0]+nx*s,p[1]+ny*s,1.15)
                                for p,s in ((a,1),(a,-1),(b,-1),(b,1))])] += 1
    with bpy.data.libraries.load(str(ROOT/'Art/KeyWest/KeyWest.blend'), link=False) as (_, loaded):
        loaded.meshes = ['KW_Geo_piers']
    mesh, = loaded.meshes
    out = Batch()
    count = len(mesh.polygons)
    try:
        colors = mesh.color_attributes['Color'].data
        for face in mesh.polygons:
            points = [tuple(mesh.vertices[i].co) for i in face.vertices]
            key = old_strip_key(points)
            if keys[key]:
                keys[key] -= 1
                continue
            slot = mesh.materials[face.material_index].name.split('.')[0]
            out.face(points,slot,tuple(colors[face.loop_start].color)[:3])
    finally:
        bpy.data.meshes.remove(mesh)
    if any(keys.values()) or count - len(out.faces) != 12 or out.slots != ['KW_Wood']:
        raise ValueError('Expected exactly twelve old wood ribbons on three concrete floats')
    return out


def build(scene, Batch, export):
    source = {p['id']:p for p in scene['piers']}
    piers = [source[i] for i in SOURCE_IDS]
    if any(p['points'][0] != p['points'][-1] or len(p['points']) != 5 for p in piers):
        raise ValueError('Each mapped concrete float must be a closed quadrilateral')
    retained = filtered_piers(piers,Batch)
    export('KWQ_Filtered_GeoPiers',retained,position=(0,0,0),role='block_replacement',collision=True,
           metadata=dict(replaces_mesh='KW_Geo_piers',original_slots=['KW_Wood'],removed_faces=12))
    batch = Batch()
    for pier in piers:
        points = pier['points'][:-1]
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1])) < 0:
            points = points[::-1]
        cx = sum(p[0] for p in points)/4
        cy = sum(p[1] for p in points)/4
        def ring(scale, height):
            return [(cx+(x-cx)*scale-ORIGIN[0],cy+(y-cy)*scale-ORIGIN[1],height) for x,y in points]
        # Lower stained concrete, rubbing strip, upper rim and eased top edge.
        # The widest dimension of the fender remains inside the mapped polygon.
        bottom = ring(.90,-.44)
        for scale,z,material,tint in [
            (.97,.20,'KWF_StreetStone',(.16,.21,.19)),
            (.97,.69,'KWQ_Limestone',(.43,.42,.35)),
            (1.,.72,'KWD_DockRubber',(1,1,1)),
            (1.,.86,'KWD_DockRubber',(1,1,1)),
            (.975,.89,'KWD_DockRubber',(1,1,1)),
            (.975,1.105,'KWF_StreetStone',(.53,.52,.46)),
            (.95,1.15,'KWF_StreetStone',(.64,.63,.56)),
        ]:
            top = ring(scale,z)
            for i in range(4):
                j = (i+1)%4
                batch.face([bottom[i],bottom[j],top[j],top[i]],material,tint)
            bottom = top
        batch.face(top,'KWF_StreetStone',(.53,.52,.45))
        batch.face(ring(.90,-.44)[::-1],'KWF_StreetStone',(.14,.16,.14))
    export('KWQ_ConcreteFloats',batch,position=ORIGIN,role='dock',collision=True,
           metadata=dict(source_piers=list(SOURCE_IDS),cull_distance_m=1900))
    return dict(source_piers=list(SOURCE_IDS),surface='concrete',floating=True,removed_faces=12,
                unchanged_pier_faces=len(retained.faces),source_tags_file='raw/osm_d0670b3989335d56.json',
                detail='Waterline, side profiles and rubbing strips are artistic interpretations.')
