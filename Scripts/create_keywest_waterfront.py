"""Build two independent maps with the same 30-second approach from the Gulf."""
import json
from pathlib import Path
import sys
import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(ROOT/'Scripts'))
from create_keywest_harbour import mesh_import, v
from showcase_material_api import checked, node, custom, color, scalar, sample, multiply, prop
from waterfront_building_materials import surface_color
from waterfront_street_materials import street_surface

DEST = '/Game/KeyWestWaterfront'
SOURCE = '/Game/KeyWestHarbour/KeyWestHarbour'
ART = ROOT/'Art/KeyWestWaterfront'
ROUTE = [(-150,-4440,108),(-345,-4170,98),(-530,-3970,91),(-654,-3850,87),
         (-752,-3807,87),(-896,-3822,92),(-1090,-3800,101)]


def make_materials(catalog,destination=DEST,extra_surface=None):
    materials = {}
    for name in {slot for asset in catalog['assets'] for slot in asset['materials']}:
        inherited = [(DEST,name)] if destination!=DEST else []
        for folder,alias in inherited+[('/Game/KeyWestHarbour',{'KWD_Wall':'WallWood','KWD_Glass':'Window'}.get(name,name)),
                                       ('/Game/KeyWestDetail',name)]:
            path = folder+'/Materials/M_'+alias
            if u.EditorAssetLibrary.does_asset_exist(path):
                materials[name] = u.load_asset(path)
                break
        if name in materials:
            continue
        spec = catalog['materials'][name]
        path = destination+'/Materials/M_'+name
        mat = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
            'M_'+name,destination+'/Materials',u.Material,u.MaterialFactoryNew())
        edit = u.MaterialEditingLibrary
        for expr in list(edit.get_material_expressions(mat)):
            edit.delete_material_expression(mat,expr)
        base = color(mat,spec['color'])
        if spec.get('vertex_color',False):
            base = multiply(mat,base,node(mat,u.MaterialExpressionVertexColor))
        mat.set_editor_property('two_sided',spec.get('two_sided',False))
        if spec.get('instanced'):
            mat.set_editor_property('used_with_instanced_static_meshes',True)
        # Coordinates from the Blender export repeat once per five metres.
        texture = None
        if name in ('KWQ_PaintedWood','KWQ_Timber'):
            texture = 'white_planks_clean'
        elif name in ('KWQ_Plaster','KWQ_Limestone'):
            texture = 'painted_plaster_wall'
        if texture:
            coord = custom(mat,'return UV.yx*float2(2.7,-2.7);' if texture=='white_planks_clean' else 'return UV*2.5;',
                           {'UV':node(mat,u.MaterialExpressionTextureCoordinate)},u.CustomMaterialOutputType.CMOT_FLOAT2)
            prefix = '/Game/KeyWestDetail/Textures/T_'+texture+'_'
            base = custom(mat,'return C*(.62+.38*sqrt(saturate(dot(T,float3(.21,.72,.07)))));',
                          {'C':base,'T':sample(mat,u.load_asset(prefix+'base'),coord)})
            tangent = 'float2(-N.y,N.x)' if texture=='white_planks_clean' else 'N.xy'
            normal = custom(mat,'return normalize(float3('+tangent+'*.55,max(.05,N.z)));',
                            {'N':sample(mat,u.load_asset(prefix+'normal'),coord)})
            prop(normal,u.MaterialProperty.MP_NORMAL)
        base = surface_color(mat,name,base)
        base,roughness = street_surface(mat,name,base,scalar(mat,spec.get('roughness',.72)))
        if extra_surface:
            base,roughness = extra_surface(mat,name,base,roughness)
        prop(base,u.MaterialProperty.MP_BASE_COLOR)
        prop(roughness,u.MaterialProperty.MP_ROUGHNESS)
        prop(scalar(mat,spec.get('metallic',0)),u.MaterialProperty.MP_METALLIC)
        checked(not list(edit.recompile_material(mat)),name)
        checked(u.EditorAssetLibrary.save_loaded_asset(mat),name)
        materials[name] = mat
    return materials


def activate(levels,path,source=SOURCE):
    assets = u.EditorAssetLibrary
    if not assets.does_asset_exist(path):
        checked(levels.load_level(source),'Load source map '+source)
        world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
        checked(u.EditorLoadingAndSavingUtils.save_map(world,path),'Create '+path)
    checked(levels.load_level(path),'Load '+path)
    registry_path = path+'_BuiltData'
    registry = u.load_asset(registry_path) if assets.does_asset_exist(registry_path) else assets.duplicate_asset(source+'_BuiltData',registry_path)
    checked(u.ShowcaseEditor.attach_detail_build_data(registry),'Attach owned reflection data')
    checked(assets.save_loaded_asset(registry),'Save owned reflection data')


def configure_course(scene,label):
    spline = scene.tour
    spline.clear_spline_points(False)
    for point in ROUTE:
        spline.add_spline_point(v(point),u.SplineCoordinateSpace.WORLD,False)
    spline.set_closed_loop(False,True)
    scene.set_editor_property('tour_duration',30.)
    scene.set_editor_property('track_cockpit_landmark',True)
    scene.set_editor_property('cockpit_landmark',v((-716,-3745,13)))
    scene.set_editor_property('evidence_subdirectory',label)
    scene.set_editor_property('briefing_title','The Custom House approach')
    scene.set_editor_property('briefing_subtitle','T / View flies a 30-second cockpit pass from the Gulf.')
    scene.set_editor_property('region_label','KEY WEST  /  MALLORY SQUARE')
    # The same framing also supplies matched stills of the low arcade, the block
    # and the incoming waterfront, without running any art tools during play.
    views = []
    for eye,target,fov in [((-785,-3810,48),(-737,-3742,12),55),((-762,-3776,10),(-735,-3742,6),62),
                           ((-675,-3860,43),(-705,-3822,6),60),((-525,-3960,69),(-690,-3786,5),65),
                           ((-732,-4096,12),(-694,-4058,1.5),54)]:
        view = u.CoastalCaptureView()
        view.set_editor_property('world_camera',True)
        view.set_editor_property('camera_location',v(eye))
        view.set_editor_property('camera_target',v(target))
        view.set_editor_property('field_of_view',fov)
        views.append(view)
    scene.set_editor_property('capture_views',views)
    checked(scene.validate_tour(6000),'60 m clearance along museum approach')


def plant_courtyard(actors):
    # Local north/east metres, asset, canopy scale and trunk-height scale.
    # These five crowns fit the aerial canopy, courtyard furniture and street setbacks.
    trees = [
        (-708,-3836.5,'KWD_Palm1',.78,.88,18),
        (-716,-3802.5,'KWD_Palm0',.47,.76,97),
        (-747.5,-3783.5,'KWH_ShadeCrown',.9,.9,34),
        (-750.5,-3727.5,'KWD_Palm1',.65,.81,166),
        (-647,-3767,'KWH_Seagrape',.91,.91,85),
    ]
    for north,east,name,width,height,yaw in trees:
        folder = 'KeyWestDetail' if name.startswith('KWD_') else 'KeyWestHarbour'
        mesh = checked(u.load_asset(f'/Game/{folder}/Meshes/{name}'),name)
        actor = actors.spawn_actor_from_class(u.StaticMeshActor,v((north,east,2)),u.Rotator(yaw=yaw))
        actor.set_actor_label('Waterfront planting '+name)
        actor.set_editor_property('tags',['WaterfrontBlock'])
        actor.set_actor_scale3d(u.Vector(width,width,height))
        comp = actor.static_mesh_component
        comp.set_static_mesh(mesh)
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_collision_profile_name('NoCollision')
        comp.set_cull_distance(120000)
    return len(trees)


def author():
    assets = u.EditorAssetLibrary
    for folder in ('','/Meshes','/Materials','/Textures'):
        assets.make_directory(DEST+folder)
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    reference = DEST+'/HarbourReference'
    activate(levels,reference)
    scene, = [a for a in actors.get_all_level_actors() if isinstance(a,u.CoastalScene)]
    configure_course(scene,'HarbourReference')
    checked(levels.save_current_level(),'Save reference approach')
    if '-WaterfrontReferenceOnly' in u.SystemLibrary.get_command_line().split():
        u.log('AERONAUT_WATERFRONT_REFERENCE_READY')
        return
    from waterfront_traffic import author_traffic
    catalog = json.loads((ART/'Exports/assets.json').read_text())
    path = DEST+'/KeyWestWaterfront'
    activate(levels,path)
    materials = make_materials(catalog)
    current = actors.get_all_level_actors()
    scene, = [a for a in current if isinstance(a,u.CoastalScene)]
    existing = {}
    for actor in current:
        if 'WaterfrontBlock' in map(str,actor.tags):
            actors.destroy_actor(actor)
            continue
        if isinstance(actor,u.StaticMeshActor):
            mesh = actor.static_mesh_component.get_editor_property('static_mesh')
            if mesh:
                existing.setdefault(mesh.get_name(),[]).append(actor)
    for actor in existing.get('KWD_CustomHouseMuseum',[]):
        actors.destroy_actor(actor)
    for spec in catalog['assets']:
        mesh = mesh_import(spec,materials,ART,DEST,bind_by_name=True)
        name = spec['name']
        if spec['role']=='block_replacement':
            src = spec['metadata']['replaces_mesh']
            actor, = existing.get(src,[]) or existing[name]
            comp = actor.static_mesh_component
            # Each slot retains its original section name even if every face
            # in a section was removed from this particular geographic tile.
            old_slots = list(map(str,comp.get_material_slot_names()))
            previous = {s:comp.get_material(i) for i,s in enumerate(old_slots)}
            comp.set_static_mesh(mesh)
            for i,s in enumerate(comp.get_material_slot_names()):
                checked(str(s) in previous,'Unknown original material slot '+str(s)+' '+name)
                comp.set_material(i,previous[str(s)])
            continue
        actor = actors.spawn_actor_from_class(u.StaticMeshActor,v(spec['position_m']))
        actor.set_actor_label(name)
        actor.set_editor_property('tags',['WaterfrontBlock'])
        c = actor.static_mesh_component
        c.set_static_mesh(mesh)
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_collision_profile_name('BlockAll' if spec['collision'] else 'NoCollision')
        c.set_cull_distance(spec['metadata'].get('cull_distance_m',2000)*100)
        if name=='KWQ_CustomHouse':
            probe = u.CoastalCollisionProbe()
            probe.set_editor_property('name','Custom House roof collision')
            probe.set_editor_property('target',actor)
            probe.set_editor_property('start',v((-737,-3741,42)))
            probe.set_editor_property('end',v((-737,-3741,6)))
            probes = [p for p in scene.collision_probes if str(p.name)!='Custom House roof collision']
            scene.set_editor_property('collision_probes',probes+[probe])
    tree_count = plant_courtyard(actors)
    traffic = author_traffic(ROOT,actors,DEST)
    configure_course(scene,'KeyWestWaterfront')
    checked(levels.save_current_level(),'Save detailed approach')
    report = dict(assets=len(catalog['assets']),block=catalog['block'],street=catalog['street'],traffic=traffic,
                  docks=catalog['docks'],planted_trees=tree_count,
                  route_metres=ROUTE,course_length_m=scene.tour.get_spline_length()/100,duration_seconds=30,clearance_m=60)
    (ROOT/'artifacts/keywest-waterfront/authored.json').write_text(json.dumps(report,indent=2))
    u.log('AERONAUT_WATERFRONT_READY')


if __name__=='__main__':
    author()
