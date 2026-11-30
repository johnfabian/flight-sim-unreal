"""Install the exported airport into the saved Old Town map, independently of city authoring."""
import json
import sys
from pathlib import Path
import unreal as u

ROOT=Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(ROOT/'Scripts'))
sys.path.insert(0,str(ROOT/'Art'))
from KeyWestAirportSurfaces import PEDESTRIANS
from create_keywest_harbour import mesh_import, v
from create_keywest_waterfront import make_materials
from oldtown_pedestrians import install as install_person
from showcase_material_api import checked, custom, link, node, prop, sample

ART=ROOT/'Art/KeyWestAirport'
DEST='/Game/KeyWestAirport'
MAP='/Game/KeyWestOldTown/KeyWestOldTown'
OWNER='KeyWestAirportGenerated'


def aircraft_contact(mat,world,base):
    transform=node(mat,u.MaterialExpressionVectorParameter)
    transform.set_editor_property('parameter_name','AirportAircraftContact')
    transform.set_editor_property('default_value',u.LinearColor(0.,0.,0.,0.))
    transform.set_editor_property('use_custom_primitive_data',True)
    transform.set_editor_property('primitive_data_index',0)
    result=custom(mat,'''
float2 delta=P.xy*.01-Aircraft.xy;
if (Aircraft.w<=0. || dot(delta,delta)>25.) return C;
float s,c;
sincos(Aircraft.z,s,c);
float2 local=float2(dot(delta,float2(c,s)),dot(delta,float2(-s,c)));
float2 nose=(local-float2(2.035,0.))/float2(.36,.21);
float2 main=(float2(local.x,abs(local.y))-float2(-.11,1.14))/float2(.39,.23);
float tyre=1.-smoothstep(.10,1.,min(dot(nose,nose),dot(main,main)));
float2 body=(local-float2(-.44,0.))/float2(3.04,.94);
float belly=1.-smoothstep(.025,1.,dot(body,body));
return C*(1.-saturate(Aircraft.w)*max(.68*tyre,.20*belly));
''',{'P':world,'Aircraft':transform,'C':base})
    # A vector parameter's default output contains RGB. Select all four
    # custom primitive data channels so W carries the runtime strength.
    link(transform,result,'Aircraft','RGBA')
    return result


def airport_materials(catalog):
    task=u.AssetImportTask()
    task.filename=str(ART/'EYW_Signs.png')
    task.destination_path=DEST+'/Textures'
    task.destination_name='T_EYW_Signs'
    task.automated=task.replace_existing=task.save=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    signs=checked(u.load_asset(DEST+'/Textures/T_EYW_Signs'),'Import airport sign atlas')
    asphalt='/Game/KeyWestDetail/Textures/T_aerial_asphalt_01_'
    asphalt_base=checked(u.load_asset(asphalt+'base'),'Cooked asphalt albedo')
    asphalt_n=checked(u.load_asset(asphalt+'normal'),'Cooked asphalt normal')
    corrugated=checked(u.load_asset('/Game/KeyWestDetail/Textures/T_corrugated_iron_base'),'Cooked metal')
    def surface(mat,name,base,roughness):
        if name=='KWA_Signs':
            return sample(mat,signs),roughness
        if name=='KWA_Glass':
            mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
            opacity=custom(mat,'return .34+.37*pow(1.-saturate(abs(dot(normalize(N),normalize(V)))),3.);',
                           {'N':node(mat,u.MaterialExpressionPixelNormalWS),'V':node(mat,u.MaterialExpressionCameraVectorWS)},
                           u.CustomMaterialOutputType.CMOT_FLOAT1)
            prop(opacity,u.MaterialProperty.MP_OPACITY)
        if name in ('KWA_Asphalt','KWA_Taxi','KWA_Concrete'):
            world=node(mat,u.MaterialExpressionWorldPosition)
            uv=custom(mat,'return P.xy*.0015;',{'P':world},u.CustomMaterialOutputType.CMOT_FLOAT2)
            inputs={'P':world,'C':base,'T':sample(mat,asphalt_base,uv)}
            code='float grain=sqrt(saturate(dot(T,float3(.21,.72,.07))));'
            if name=='KWA_Concrete':
                code+='''
float2 xy=P.xy*.01;
float row=floor(xy.x/5.);
float2 cell=float2(xy.x/5.,xy.y/5.+fmod(abs(row),2.)*.5);
float2 d=abs(frac(cell+.5)-.5);
float2 aa=max(fwidth(cell),float2(.0001,.0001));
float2 seam=(1.-smoothstep(.001,.003+aa*.55,d))*(1.-smoothstep(.09,.3,aa));
float tile=frac(sin(dot(floor(cell),float2(13.16,7.19)))*138.17);
return C*(.74+.35*grain+.057*tile-.22*max(seam.x,seam.y));'''
            elif name=='KWA_Asphalt':
                code+='''
float2 xy=P.xy*.01;
float along=xy.y-327.714;
float across=xy.x+990.950-along*.010576;
float touchdown=max(exp(-abs(along-225.)/95.),exp(-abs(along-1230.)/95.));
float wheels=exp(-abs(abs(across)-2.35)/1.08);
return C*(.64+.81*grain)*(1.-.39*touchdown*wheels);'''
            else:
                code+='return C*(.66+.76*grain);'
            base=aircraft_contact(mat,world,custom(mat,code,inputs))
            normal=custom(mat,'return normalize(float3(N.xy*.35,max(.1,N.z)));',{'N':sample(mat,asphalt_n,uv)})
            prop(normal,u.MaterialProperty.MP_NORMAL)
        elif name in ('KWA_Roof','KWA_Shell'):
            base=custom(mat,'return C*(.84+.25*sqrt(saturate(dot(T,float3(.21,.72,.07)))));',
                        {'T':sample(mat,corrugated),'C':base})
        elif name in ('KWA_Lens','KWA_BlueLens'):
            prop(custom(mat,'return C*.6;',{'C':base}),u.MaterialProperty.MP_EMISSIVE_COLOR)
        return base,roughness
    return make_materials(catalog,DEST,surface)


def pavement(points,width):
    entry=u.AirportPavementPath()
    entry.set_editor_property('points',[u.Vector2D(*p) for p in points])
    entry.set_editor_property('width_meters',width)
    return entry


def pedestrian_library():
    parts=('Body','Arm','Forearm','Thigh','Shin','Shoe')
    folder='/Game/KeyWestOldTown/Meshes/KWP_'
    return {outfit:{part:checked(u.load_asset(folder+outfit+'_'+part),outfit+' '+part) for part in parts}
            for outfit in {person[0] for person in PEDESTRIANS}}


def populate_airport(actors,library,height):
    total=0
    for outfit,label,start,end,speed,phase,scale in PEDESTRIANS:
        route=dict(start=(*start,height),end=(*end,height),speed=speed,phase=phase,scale=scale)
        # The city helper assigns materials via each saved body-part mesh and
        # verifies every animated limb instance. Its new actor receives our tag.
        counts=install_person(actors,OWNER,library,[route],[outfit])
        total+=counts[outfit]
        # City actors can have the same default label. The group origin is its
        # first route start, unique among our three generated pedestrian groups.
        actor,=(a for a in actors.get_all_level_actors() if isinstance(a,u.OldTownPedestrians)
                and OWNER in [str(t) for t in a.tags] and (a.get_actor_location()-v(route['start'])).length()<.1)
        actor.set_actor_label('EYW '+label)
    checked(total==len(PEDESTRIANS),'Saved airport pedestrian count')
    return total


def author():
    catalog=json.loads((ART/'Exports/assets.json').read_text())
    data=catalog['layout']
    assets=u.EditorAssetLibrary
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    checked(levels.load_level(MAP),'Load saved Old Town map')
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    checked(world.get_path_name().split('.')[0]==MAP,'Airport authoring world')
    for suffix in ('','/Textures','/Materials','/Meshes'):
        assets.make_directory(DEST+suffix)
    mats=airport_materials(catalog)
    prepared=[(s,mesh_import(s,mats,ART,DEST,bind_by_name=True)) for s in catalog['assets']]
    people=pedestrian_library()
    # All asset imports and materials must succeed before changing a level actor.
    for actor in actors.get_all_level_actors():
        if OWNER in [str(t) for t in actor.tags]:
            checked(actors.destroy_actor(actor),'Replace previous airport actor')
    runway_pavement=None
    for spec,mesh in prepared:
        actor=actors.spawn_actor_from_class(u.StaticMeshActor,v(spec['position_m']))
        actor.set_editor_property('tags',[OWNER])
        actor.set_actor_label(spec['name'])
        comp=actor.static_mesh_component
        comp.set_static_mesh(mesh)
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_collision_profile_name('BlockAll' if spec['collision'] else 'NoCollision')
        comp.set_cull_distance(spec['metadata']['cull_distance_m']*100)
        if spec['name']=='EYW_Pavement':
            runway_pavement=actor
    field=actors.spawn_actor_from_class(u.KeyWestAirfield,u.Vector(0,0,0))
    field.set_actor_label('EYW Runway 09-27 and general aviation apron')
    field.set_editor_property('tags',[OWNER])
    field.set_editor_property('pavement_actor',checked(runway_pavement,'Airport wheel contact receiver'))
    runway=data['runway']
    field.set_editor_property('west_threshold',u.Vector2D(*runway['points'][0]))
    field.set_editor_property('east_threshold',u.Vector2D(*runway['points'][-1]))
    field.set_editor_property('runway_width_meters',runway['width_meters'])
    field.set_editor_property('elevation_meters',data['surface_height_m'])
    field.set_editor_property('parking_stand',u.Vector2D(*data['stand_ne']))
    field.set_editor_property('taxiways',[pavement(line['points'],line['width_meters']) for line in data['taxiways']])
    field.set_editor_property('aprons',[pavement(ring,0.) for ring in data['aprons']])
    checked(len(field.get_editor_property('taxiways'))==len(data['taxiways']),'Save mapped taxiways')
    checked(len(field.get_editor_property('aprons'))==len(data['aprons']),'Save playable aprons')
    pedestrians=populate_airport(actors,people,data['surface_height_m'])
    checked(levels.save_current_level(),'Save airport into Old Town')
    u.log('AERONAUT_AIRPORT_READY meshes=%d taxiways=%d aprons=%d pedestrians=%d triangles=%d' %
          (len(prepared),len(data['taxiways']),len(data['aprons']),pedestrians,sum(s['triangles'] for s,_ in prepared)))


if __name__=='__main__':
    author()
