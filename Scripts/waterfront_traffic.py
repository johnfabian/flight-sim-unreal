"""Attach validated harbour motion and the local NOAA optical-depth mask to the waterfront copy."""
import hashlib
import json
from pathlib import Path

MAP = '/Game/KeyWestWaterfront/KeyWestWaterfront'
OWNER = 'WaterfrontBoatV1'


def _wake_material(u,folder):
    from showcase_material_api import checked,node,scalar,color,prop,custom
    path=folder+'/M_TrailingFoam'
    tools=u.AssetToolsHelpers.get_asset_tools()
    edit=u.MaterialEditingLibrary
    mat=u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else tools.create_asset(
        'M_TrailingFoam',folder,u.Material,u.MaterialFactoryNew())
    for expr in list(edit.get_material_expressions(mat)):
        edit.delete_material_expression(mat,expr)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('two_sided',True)
    prop(color(mat,(.48,.65,.61)),u.MaterialProperty.MP_EMISSIVE_COLOR)
    alpha=custom(mat,'''
float end=saturate(UV.y), x=abs(2*UV.x-1), t=Time*.8;
float wave=.5+.5*sin(end*70.-t*5.+sin(UV.x*16.+end*20.));
float crest=exp(-pow((x-.80+.045*sin(end*36.+t))*8.,2.));
float churn=exp(-x*x*12.)*exp(-end*4.);
float ends=smoothstep(.0,.045,end)*(1.-smoothstep(.48,1.,end));
return ends*(.26+.35*wave)*(.8*crest+.92*churn);
''',{'UV':node(mat,u.MaterialExpressionTextureCoordinate),'Time':node(mat,u.MaterialExpressionTime)},
                 u.CustomMaterialOutputType.CMOT_FLOAT1)
    prop(alpha,u.MaterialProperty.MP_OPACITY)
    checked(not list(edit.recompile_material(mat)),'Trailing foam shader')
    checked(u.EditorAssetLibrary.save_loaded_asset(mat),'Save foam')
    return mat


def _survey_material(u,root,dest,actors,record):
    from showcase_material_api import checked,node,sample,custom,link
    library=u.EditorAssetLibrary
    edit=u.MaterialEditingLibrary
    folder=dest+'/Materials'
    data=root/'Art/KeyWestWaterfront/Data'
    file=data/'WaterfrontSurveyMask.png'
    checked(hashlib.sha256(file.read_bytes()).hexdigest()==record['mask_sha256'],'NOAA depth mask digest')
    task=u.AssetImportTask()
    task.filename=str(file)
    task.destination_name='T_WaterfrontSurveyMask'
    task.destination_path=dest+'/Textures'
    task.automated=task.replace_existing=task.save=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=checked(u.load_asset(task.destination_path+'/'+task.destination_name),'Local survey import')
    tex.set_editor_property('srgb',False)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
    tex.set_editor_property('address_x',u.TextureAddress.TA_CLAMP)
    tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
    checked(library.save_loaded_asset(tex),'Save survey')
    path=folder+'/M_SurveyWater'
    mat=u.load_asset(path) if library.does_asset_exist(path) else library.duplicate_asset('/Game/KeyWest/Materials/M_Water',path)
    checked(mat,'Copy water')
    # Find only the original three optical-response nodes. Existing uses of
    # animated normals, atmospheric specular and Single Layer Water stay intact.
    expressions=list(edit.get_material_expressions(mat))
    targets=[x for x in expressions if isinstance(x,u.MaterialExpressionCustom) and 'Mask.g' in x.get_editor_property('code')]
    checked(len(targets)==3,'Unexpected baseline water graph')
    old_sample,=[x for x in expressions if isinstance(x,u.MaterialExpressionTextureSample) and
                 x.get_editor_property('texture') and x.get_editor_property('texture').get_name()=='T_ShoreModel']
    for expr in expressions:
        if str(expr.get_editor_property('desc'))==OWNER:
            edit.delete_material_expression(mat,expr)
    n0,e0,n1,e1=record['local_bounds_ne']
    p=node(mat,u.MaterialExpressionWorldPosition)
    uv=custom(mat,f'return float2((P.y*.01-({e0}))/{e1-e0},({n1}-P.x*.01)/{n1-n0});',
              {'P':p},u.CustomMaterialOutputType.CMOT_FLOAT2)
    survey=sample(mat,tex,uv)
    optical=custom(mat,'''
float edge=saturate(18.*min(min(UV.x,UV.y),min(1.-UV.x,1.-UV.y)));
float coverage=Survey.g;
// The red channel is premultiplied by validity. Undo partial-pixel filtering
// before smoothly returning to the original optics outside measured cells.
float depth=saturate(Survey.r/max(coverage,.001));
return float3(Old.r,lerp(Old.g,depth,edge*coverage),Old.b);
''',{'UV':uv,'Survey':survey,'Old':old_sample})
    for expr in (p,uv,survey,optical):
        expr.set_editor_property('desc',OWNER)
    for target in targets:
        link(optical,target,'Mask')
    checked(not list(edit.recompile_material(mat)),'Survey water shader')
    checked(library.save_loaded_asset(mat),'Save water')
    ocean,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='Key West ocean - sea level']
    ocean.static_mesh_component.set_material(0,mat)


def author_traffic(root,actors,dest='/Game/KeyWestWaterfront'):
    import unreal as u
    from showcase_material_api import checked
    root=Path(root)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    checked(world.get_path_name()==MAP+'.KeyWestWaterfront' and dest==MAP.rsplit('/',1)[0],
            'Traffic may only be authored on the waterfront variant.')
    data=json.loads((root/'Art/KeyWestWaterfront/Data/waterfront-traffic.json').read_bytes())
    for suffix in ('/Materials','/Textures'):
        u.EditorAssetLibrary.make_directory(dest+suffix)
    _survey_material(u,root,dest,actors,data['depth'])
    foam=_wake_material(u,dest+'/Materials')
    def v(pos): return u.Vector(*(a*100 for a in pos))
    groups={}
    previous={}
    for actor in actors.get_all_level_actors():
        if isinstance(actor,u.HarbourTraffic) and OWNER in map(str,actor.tags):
            previous[actor.get_actor_label()]=actor
        elif isinstance(actor,u.InstancedScenery):
            component=actor.instances
            mesh=component.get_editor_property('static_mesh')
            if mesh and mesh.get_path_name().startswith('/Game/KeyWestDetail/Meshes/KWB_'):
                groups.setdefault(mesh.get_name(),[]).append(component)

    def vessel(label,position,yaw,asset,underway):
        boat=previous.pop(label,None)
        if not boat:
            boat=actors.spawn_actor_from_class(u.HarbourTraffic,v(position),u.Rotator(yaw=yaw))
        boat.set_actor_location_and_rotation(v(position),u.Rotator(yaw=yaw),False,True)
        boat.set_actor_label(label)
        boat.set_editor_property('tags',[OWNER])
        boat.set_editor_property('underway',underway)
        hull=boat.get_editor_property('hull')
        checked(hull.set_static_mesh(u.load_asset('/Game/KeyWestDetail/Meshes/'+asset)) or
                hull.get_editor_property('static_mesh').get_name()==asset,'Assign hull '+label)
        boat.set_actor_enable_collision(False)
        return boat

    for index,r in enumerate(data['circuits']):
        boat=vessel(r['label'],[*r['center_m'],0],r['yaw'],r['asset'],True)
        for key,field in [('straight_half_length','half_m'),('turn_radius','radius_m'),('speed','speed_mps'),
                          ('initial_distance','initial_distance_m'),('hull_length','length_m'),('beam','beam_m')]:
            boat.set_editor_property(key,r[field]*100)
        boat.set_editor_property('wave_phase',index*1.4)
        boat.get_editor_property('wake').set_material(0,foam)
        boat.preview_pose()
    for index,r in enumerate(data['rocking_moorings']):
        label='Rocking '+r['id']
        pos=v(r['position_m'])
        found=[]
        for c in groups.get(r['asset'],[]):
            for i in range(c.get_instance_count()):
                p=c.get_instance_transform(i,world_space=True).translation
                if max(abs(getattr(p,axis)-getattr(pos,axis)) for axis in ('x','y','z'))<1:
                    found.append((c,i))
        checked(len(found)==1 or (not found and label in previous),'Missing or duplicate fleet berth '+r['id'])
        boat=vessel(label,r['position_m'],r['yaw_deg'],r['asset'],False)
        hull=boat.get_editor_property('hull')
        hull.set_relative_scale3d(u.Vector(*r['scale']))
        if found:
            c,i=found[0]
            for slot in range(c.get_num_materials()):
                hull.set_material(slot,c.get_material(slot))
            checked(c.remove_instance(i),'Preserve a single vessel per berth')
        boat.set_editor_property('wave_phase',index*1.31)
        boat.preview_pose()
    checked(not previous,'Unexpected owned traffic; reconcile placement data')
    return dict(moving=len(data['circuits']),rocking_moorings=len(data['rocking_moorings']),
                water_depth_coverage_fraction=data['depth']['wet_coverage'],circuits=data['circuits'])
