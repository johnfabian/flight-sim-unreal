"""Author the prepared Key West Harbour map using the local geographic detail map."""
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(ROOT/'Scripts'))
from showcase_material_api import checked
import keywest_harbour_materials

DEST = '/Game/KeyWestHarbour'
MAP = DEST+'/KeyWestHarbour'
SOURCE = '/Game/KeyWestDetail/KeyWestDetail'
OWNER = 'KeyWestHarbourGenerated'
ART = ROOT/'Art/KeyWestHarbour'


def mesh_import(spec, materials, art=ART, dest=DEST, bind_by_name=False):
    name = spec['name']
    source = art/'Exports'/(name+'.fbx')
    checked(hashlib.sha256(source.read_bytes()).hexdigest()==spec['sha256'],name)
    task = u.AssetImportTask()
    task.filename = str(source)
    task.destination_name = name
    task.destination_path = dest+'/Meshes'
    task.automated = task.replace_existing = task.replace_existing_settings = task.save = True
    task.factory = u.FbxFactory()
    options = u.FbxImportUI()
    options.import_mesh = True
    options.import_materials = options.import_textures = False
    options.set_editor_property('automated_import_should_detect_type',False)
    options.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    data = options.static_mesh_import_data
    for key,value in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,
                          convert_scene=True,convert_scene_unit=True,remove_degenerates=False).items():
        data.set_editor_property(key,value)
    data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
    data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.options = options
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = checked(u.load_asset(dest+'/Meshes/'+name),name)
    tree = spec['role']=='tree'
    preserve=spec['role'] not in ('tree','pedestrian_part')
    u.ShowcaseEditor.configure_geographic_mesh(mesh,spec['collision'],tree,preserve)
    slots = spec['materials']
    if bind_by_name:
        # Unreal preserves the old slot order on reimport and appends new slots.
        slots = [str(entry.material_slot_name) for entry in mesh.static_materials]
        checked(len(slots)==len(spec['materials']) and set(slots)==set(spec['materials']),
                'Named FBX slots disagree with the source for '+name+' '+str(slots))
    for i,slot in enumerate(slots):
        mesh.set_material(i,materials[slot])
    if bind_by_name:
        checked(all(entry.material_interface==materials[str(entry.material_slot_name)] for entry in mesh.static_materials),
                'Saved section material does not match its source name for '+name)
    checked(u.EditorAssetLibrary.save_loaded_asset(mesh),name)
    box = mesh.get_bounds()
    for i,axis in enumerate(('x','y','z')):
        center,radius = getattr(box.origin,axis),getattr(box.box_extent,axis)
        checked(abs((center-radius)/100-spec['bounds'][0][i])<.04 and
                abs((center+radius)/100-spec['bounds'][1][i])<.04,'FBX pivot or size '+name)
    return mesh


def v(point):
    return u.Vector(*(value*100 for value in point))


def prepare():
    assets = u.EditorAssetLibrary
    for folder in ('','/Materials','/Textures','/Meshes'):
        assets.make_directory(DEST+folder)
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    if not assets.does_asset_exist(MAP):
        checked(levels.load_level(SOURCE),'Missing reference map')
        checked(u.EditorLoadingAndSavingUtils.save_map(editor.get_editor_world(),MAP),'Save harbour copy')
    checked(levels.load_level(MAP),'Load harbour map')
    checked(editor.get_editor_world().get_path_name()==MAP+'.KeyWestHarbour','Active world mismatch')
    build_path = MAP+'_BuiltData'
    registry = u.load_asset(build_path) if assets.does_asset_exist(build_path) else assets.duplicate_asset(SOURCE+'_BuiltData',build_path)
    checked(registry and u.ShowcaseEditor.attach_detail_build_data(registry),'Isolated harbour reflection data')
    checked(assets.save_loaded_asset(registry),'Save harbour reflection data')
    catalog = json.loads((ART/'Exports/assets.json').read_text())
    fleet = json.loads((ART/'Data/fleet.json').read_text())
    canopy = json.loads((ART/'Data/canopy.json').read_text())
    materials,roofs = keywest_harbour_materials.build(ROOT,catalog['materials'])
    meshes = {s['name']:mesh_import(s,materials) for s in catalog['assets']}
    current = actors.get_all_level_actors()
    scene, = [a for a in current if isinstance(a,u.CoastalScene)]
    shell_count = 0
    removed_boats = 0
    for actor in current:
        if OWNER in map(str,actor.tags):
            actors.destroy_actor(actor)
            continue
        if isinstance(actor,u.InstancedScenery):
            mesh = actor.instances.get_editor_property('static_mesh')
            if mesh and mesh.get_path_name().startswith('/Game/KeyWestDetail/Meshes/KWB_'):
                removed_boats += actor.instances.get_instance_count()
                actors.destroy_actor(actor)
            continue
        if not isinstance(actor,u.StaticMeshActor):
            continue
        component = actor.static_mesh_component
        mesh = component.get_editor_property('static_mesh')
        if not mesh:
            continue
        shell = mesh.get_name() in roofs
        shell_count += int(shell)
        for slot in range(component.get_num_materials()):
            mat = component.get_material(slot)
            if not mat:
                continue
            # On repeated authoring accept the material assigned by the last run.
            name = mat.get_name().removeprefix('M_')
            if shell and (name=='KWD_Roof' or name.startswith('MI_Roof_')):
                component.set_material(slot,roofs[mesh.get_name()])
            elif name in ('KWD_Glass','WallWood','WallPlaster'):
                component.set_material(slot,materials[name])
    checked(shell_count==len(roofs) and removed_boats in (0,120),'Unexpected city/fleet in copied scene')
    for spec in catalog['assets']:
        if spec['role']=='tree':
            continue
        actor = actors.spawn_actor_from_class(u.StaticMeshActor,v(spec['position_m']))
        actor.set_actor_label(spec['name'])
        actor.set_editor_property('tags',[OWNER])
        c = actor.static_mesh_component
        c.set_static_mesh(meshes[spec['name']])
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_collision_profile_name('BlockAll' if spec['collision'] else 'NoCollision')
        c.set_cull_distance(spec['metadata'].get('cull_distance_m',1650)*100)
    for group,is_tree in [(fleet['placements'],False),(canopy['placements'],True)]:
        groups = defaultdict(list)
        for record in group:
            groups[record['asset'],*(math.floor(k/768) for k in record['position_m'][:2])].append(record)
        for (asset,north,east),records in groups.items():
            if asset not in meshes:
                meshes[asset] = checked(u.load_asset('/Game/KeyWestDetail/Meshes/'+asset),asset)
            actor = actors.spawn_actor_from_class(u.InstancedScenery,u.Vector())
            actor.set_actor_label(f'{asset} {north} {east}')
            actor.set_editor_property('tags',[OWNER])
            actor.set_editor_property('allow_density_scaling',is_tree)
            component = actor.instances
            component.set_static_mesh(meshes[asset])
            if not is_tree:
                for i in range(component.get_num_materials()):
                    original = component.get_material(i)
                    name = original.get_name().removeprefix('M_') if original else ''
                    if name in materials:
                        component.set_material(i,materials[name])
            component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            component.set_cull_distances(130000 if is_tree else 170000,190000 if is_tree else 250000)
            component.add_instances([u.Transform(location=v(r['position_m']),rotation=u.Rotator(yaw=r['yaw_deg']),
                                    scale=u.Vector(*r['scale'])) for r in records],False,False)
            checked(component.get_instance_count()==len(records),'Missing '+asset+' instances')
    views = list(scene.get_editor_property('capture_views'))[:7]
    moorings = [r['position_m'] for r in fleet['placements'] if r.get('state')=='moored']
    def nearby(p):
        return sum(math.dist(p[:2],q[:2])<130 for q in moorings)
    n,e,_ = max(moorings,key=nearby)
    for eye,target,fov in [((-785,-3810,48),(-737,-3742,12),55),
                           ((n+93,e-111,68),(n,e,1),59)]:
        view = u.CoastalCaptureView()
        view.set_editor_property('world_camera',True)
        view.set_editor_property('camera_location',v(eye))
        view.set_editor_property('camera_target',v(target))
        view.set_editor_property('field_of_view',fov)
        views.append(view)
    scene.set_editor_property('capture_views',views)
    scene.set_editor_property('region_label','KEY WEST  /  HISTORIC HARBOUR')
    scene.set_editor_property('airborne_spawn',v((-390,-4270,100)))
    scene.set_editor_property('spawn_rotation',u.Rotator(yaw=123.3))
    scene.set_editor_property('briefing_subtitle','Fly in from the Gulf toward the red-brick Custom House and Old Town.')
    scene.set_editor_property('evidence_subdirectory','KeyWestHarbour')
    checked(scene.validate_tour(6000),'60-metre swept tour clearance')
    checked(levels.save_current_level(),'Save harbour scene')
    dependencies = u.AssetRegistryHelpers.get_asset_registry().get_dependencies(MAP,u.AssetRegistryDependencyOptions(include_hard_package_references=True))
    checked(build_path in map(str,dependencies),'Saved reflection registry missing')
    report = dict(map=MAP,roof_meshes=shell_count,fleet=len(fleet['placements']),trees=len(canopy['placements']),
                  architecture=catalog['architecture'],docks=catalog['docks'],capture_views=len(views),tour_seconds=scene.tour_duration)
    evidence = ROOT/'artifacts/keywest-harbour'
    evidence.mkdir(parents=True,exist_ok=True)
    (evidence/'authored-scene.json').write_text(json.dumps(report,indent=2))
    u.log('AERONAUT_HARBOUR_READY')


if __name__ == '__main__':
    prepare()
