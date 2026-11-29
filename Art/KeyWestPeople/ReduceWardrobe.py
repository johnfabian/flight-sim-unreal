"""Collapse the fitted CC0 mesh while preserving its UVs and section assignments."""
from pathlib import Path
import json, sys
import bpy

path=Path(__file__).with_name('wardrobe.json')
data=json.loads(path.read_bytes())
for outfit,parts in data.items():
    for part,record in parts.items():
        points=record['points'];uv=record['uv'];faces=record['faces']
        mesh=bpy.data.meshes.new(part)
        mesh.from_pydata([tuple(n/100000 for n in p) for p in points],[],[f[1::2] for f in faces])
        mesh.update()
        for mat in ('cloth','skin'):
            mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
        tex=mesh.uv_layers.new(name='UVMap')
        skin_samples=[]
        for poly,f in zip(mesh.polygons,faces):
            cloth=f[0]=='cloth'
            poly.material_index=0 if cloth else 1
            if not cloth:
                pairs=[uv[i] for i in f[2::2]]
                skin_samples.append((sum(q[0] for q in pairs)/len(pairs),sum(q[1] for q in pairs)/len(pairs),f[0]))
            for loop,idx in zip(poly.loop_indices,f[2::2]):
                tex.data[loop].uv=tuple(v/65535 for v in uv[idx])
        obj=bpy.data.objects.new(part,mesh)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active=obj
        reduction=obj.modifiers.new('Sidewalk geometry budget','DECIMATE')
        reduction.ratio=.51
        reduction.use_collapse_triangulate=True
        bpy.ops.object.modifier_apply(modifier=reduction.name)
        mesh=obj.data;mesh.calc_loop_triangles()
        tex=mesh.uv_layers.active
        packed_points=[tuple(round(v*100000) for v in p.co) for p in mesh.vertices]
        coords={};triangles=[]
        for tri in mesh.loop_triangles:
            inds=[];samples=[]
            for loop in tri.loops:
                value=tuple(round(max(0,min(1,v))*65535) for v in tex.data[loop].uv)
                inds.extend([mesh.loops[loop].vertex_index,coords.setdefault(value,len(coords))])
                samples.append(value)
            value='cloth'
            if mesh.polygons[tri.polygon_index].material_index==1:
                u,v=(sum(p[i] for p in samples)/len(samples) for i in (0,1))
                value=min(skin_samples,key=lambda p:(p[0]-u)**2+(p[1]-v)**2)[2]
            triangles.append([value,*inds])
        parts[part]=dict(points=packed_points,uv=list(coords),faces=triangles)
path.write_text(json.dumps(data,separators=(',',':'))+'\n')
