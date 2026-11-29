"""Blender entry point for the additional harbour meshes and editable scene."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'Art'))
import bpy
import bmesh
from mathutils import Matrix
from GenerateKeyWest import projected_uv
from GenerateKeyWestDetail import Batch, DOCK_MATERIALS
import KeyWestArchitecture
import KeyWestCanopy
import KeyWestRoofscape
import KeyWestHarbourDocks


def orient_painted_sign_preview(material):
    # The editable geographic scene and Unreal use opposite handedness.
    # Flip within each atlas column only in Blender's saved preview material.
    nodes=material.node_tree.nodes
    tex=next(node for node in nodes if node.type=='TEX_IMAGE')
    coords=nodes.new('ShaderNodeTexCoord')
    mapping=nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value=(-1,1,1)
    mapping.inputs['Location'].default_value=(1.5,0,0)
    material.node_tree.links.new(coords.outputs['UV'],mapping.inputs['Vector'])
    material.node_tree.links.new(mapping.outputs['Vector'],tex.inputs['Vector'])


def export_scene(out, definitions, blend_name, build, prepare_export_mesh=None):
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.preferences.filepaths.save_version = 0
    mats = {}
    for name,spec in definitions.items():
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*spec['color'],1)
        if name=='KWS_PaintedSign':
            m.use_nodes=True
            bsdf=m.node_tree.nodes.get('Principled BSDF')
            tex=m.node_tree.nodes.new('ShaderNodeTexImage')
            tex.image=bpy.data.images.load(str(ROOT/'Art/StreetLife/PaintedSigns.png'),check_existing=True)
            tex.image.pack()
            m.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
            bsdf.inputs['Roughness'].default_value=spec['roughness']
        if name.startswith('KWP_'):
            m.use_nodes=True
            shader=m.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Roughness'].default_value=spec['roughness']
            color_texture = 'T_KeyWestFaces' if name=='KWP_AtlasSkin' else spec.get('color_texture')
            if color_texture:
                paint=m.node_tree.nodes.new('ShaderNodeTexImage')
                paint.image=bpy.data.images.load(str(ROOT/'Art/KeyWestPeople'/(color_texture+'.png')),check_existing=True)
                paint.image.pack()
            else:
                paint=m.node_tree.nodes.new('ShaderNodeVertexColor')
                paint.layer_name='Color'
            m.node_tree.links.new(paint.outputs['Color'],shader.inputs['Base Color'])
            if spec.get('normal_texture'):
                fabric=m.node_tree.nodes.new('ShaderNodeTexImage')
                fabric.image=bpy.data.images.load(str(ROOT/'Art/KeyWestPeople'/(spec['normal_texture']+'.png')),check_existing=True)
                fabric.image.colorspace_settings.name='Non-Color'
                fabric.image.pack()
                bump=m.node_tree.nodes.new('ShaderNodeNormalMap')
                bump.inputs['Strength'].default_value=.65
                m.node_tree.links.new(fabric.outputs['Color'],bump.inputs['Color'])
                m.node_tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
        mats[name] = m
    assets = []

    def export(name, batch, position=(0,0,0), collision=False, role='roofscape', **kwargs):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(batch.vertices, [], batch.faces)
        mesh.update()
        for slot in batch.slots:
            mesh.materials.append(mats[slot])
        vertex = mesh.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
        uv = mesh.uv_layers.new(name='UVMap')
        custom_uvs=getattr(batch,'face_uvs',{})
        for poly,slot,tint in zip(mesh.polygons,batch.face_slots,batch.colors):
            poly.material_index = slot
            room=batch.slots[slot]=='KWS_ShopRoom'
            sign=batch.slots[slot]=='KWS_PaintedSign'
            if (room or sign) and len(poly.loop_indices)!=4:
                raise ValueError('Retail textures require one complete rectangle')
            for corner,loop in enumerate(poly.loop_indices):
                vertex.data[loop].color = (*tint,1)
                if room:
                    uv.data[loop].uv=((0,0),(1,0),(1,1),(0,1))[corner]
                elif sign:
                    design=int(tint[2]*16)
                    # The geographic facade axis runs to the viewer's left.
                    s,t=((1.,1.),(0.,1.),(0.,0.),(1.,0.))[corner]
                    uv.data[loop].uv=((design%2+.004+.992*s)/2.,1.-(design//2+.008+.984*t)/8.)
                elif poly.index in custom_uvs:
                    uv.data[loop].uv=custom_uvs[poly.index][corner]
                else:
                    uv.data[loop].uv = projected_uv(mesh.vertices[mesh.loops[loop].vertex_index].co, poly.normal)
        if role=='pedestrian_part':
            bm=bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
            bm.normal_update()
            for face in bm.faces:
                face.smooth=True
            for edge in bm.edges:
                edge.smooth=edge.is_manifold and edge.calc_face_angle(0)<.85
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        copy = mesh.copy()
        obj.data = copy
        copy.transform(Matrix.Diagonal((1,-1,1,1)))
        bm = bmesh.new()
        bm.from_mesh(copy)
        bmesh.ops.reverse_faces(bm,faces=bm.faces)
        bm.to_mesh(copy)
        bm.free()
        if prepare_export_mesh:
            prepare_export_mesh(copy, role)
        copy.calc_loop_triangles()
        triangles = len(copy.loop_triangles)
        path = out/(name+'.fbx')
        # UE samples the render buffer's bytes directly. The new buildings and
        # walking figures specify shader-linear albedos for their materials.
        bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={'MESH'},
            apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='X',
            axis_up='Z', bake_space_transform=True, mesh_smooth_type='FACE', bake_anim=False,
            colors_type='LINEAR' if role in ('street_frontages','pedestrian_part') else 'SRGB')
        obj.data = mesh
        bpy.data.meshes.remove(copy)
        obj.location = position
        bounds = [[f(p[i] for p in batch.vertices) for i in range(3)] for f in (min,max)]
        assets.append(dict(name=name, role=role, position_m=list(position), materials=batch.slots,
            bounds=bounds,collision=collision,triangles=triangles,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),metadata=kwargs.get('metadata',{})))

    stats = build(export)
    if 'KWS_PaintedSign' in mats:
        orient_painted_sign_preview(mats['KWS_PaintedSign'])
    bpy.ops.wm.save_as_mainfile(filepath=str(out.parent/blend_name))
    (out/'assets.json').write_text(json.dumps(dict(assets=assets,materials=definitions,**stats),indent=2))
    return len(assets)


def generate():
    out = ROOT/'Art/KeyWestHarbour/Exports'
    definitions = {**KeyWestArchitecture.MATERIALS, **KeyWestCanopy.MATERIALS, **DOCK_MATERIALS,
                   **getattr(KeyWestRoofscape,'MATERIALS',{})}
    def build(export):
        scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text())
        stats = KeyWestRoofscape.build(scene,Batch,export)
        fleet = json.loads((out.parent/'Data/fleet.json').read_text())
        docks = KeyWestHarbourDocks.build(scene,fleet,Batch,export)
        KeyWestCanopy.make_models(Batch,export)
        return dict(architecture=stats,docks=docks)
    print('AERONAUT_HARBOUR_ART_READY',export_scene(out,definitions,'KeyWestHarbour.blend',build))


if __name__ == '__main__':
    generate()
