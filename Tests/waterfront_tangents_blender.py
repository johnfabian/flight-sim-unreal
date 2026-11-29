"""Run in headless Blender on the editable KeyWestWaterfront.blend; writes only temporary FBX files."""
from pathlib import Path
import json
import sys
import tempfile

def verify():
    import bpy
    import bmesh
    from mathutils import Matrix
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'Art'))
    from GenerateKeyWestWaterfront import prepare_export_mesh

    objects = [o for o in bpy.data.objects if o.name.startswith(('KWQ_', 'KWF_'))]
    catalog = json.loads((Path(bpy.data.filepath).parent/'Exports/assets.json').read_text())
    roles = {asset['name']:asset['role'] for asset in catalog['assets']}
    assert {o.name for o in objects} == set(roles), 'Open the current editable KeyWestWaterfront.blend first'
    with tempfile.TemporaryDirectory() as temp:
        for obj in objects:
            mesh = obj.data.copy()
            if obj.name.startswith('KWQ_Filtered_'):
                pointers = tuple(poly.as_pointer() for poly in mesh.polygons)
                prepare_export_mesh(mesh, 'block_replacement')
                assert pointers == tuple(poly.as_pointer() for poly in mesh.polygons)
                bpy.data.meshes.remove(mesh)
                continue
            mesh.transform(Matrix.Diagonal((1,-1,1,1)))
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
            bm.to_mesh(mesh)
            bm.free()
            mesh.calc_loop_triangles()
            original_count = len(mesh.loop_triangles)
            prepare_export_mesh(mesh, roles[obj.name])
            name = obj.name
            proxy = bpy.data.objects.new('FBX_tangent_test', mesh)
            bpy.context.collection.objects.link(proxy)
            bpy.ops.object.select_all(action='DESELECT')
            proxy.select_set(True)
            bpy.context.view_layer.objects.active = proxy
            path = str(Path(temp)/(name+'.fbx'))
            bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'},
                apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='X',
                axis_up='Z', bake_space_transform=True, mesh_smooth_type='FACE', bake_anim=False)
            bpy.ops.import_scene.fbx(filepath=path)
            imported = bpy.context.selected_objects[0]
            received = imported.data
            assert len(received.polygons) == len(mesh.polygons)
            assert all(len(p.vertices)==3 for p in received.polygons)
            received.calc_tangents(uvmap='UVMap')
            assert all(loop.tangent.length_squared > .99 and abs(loop.bitangent_sign) > .99
                       for loop in received.loops), f'{name} has an unstable FBX tangent frame'
            removed = original_count-len(received.polygons)
            assert 0 <= removed < .002*original_count, f'{name} unexpectedly lost {removed} triangles'
            print(f'TANGENT PASS {name}: {len(received.polygons)} triangles, {removed} slivers removed', flush=True)
            bpy.data.objects.remove(imported, do_unlink=True)
            bpy.data.objects.remove(proxy, do_unlink=True)
            bpy.data.meshes.remove(mesh)
            bpy.data.meshes.remove(received)


if __name__ == '__main__':
    verify()
