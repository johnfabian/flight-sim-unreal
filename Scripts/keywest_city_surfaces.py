"""Material finishes for the Old Town level. All writable assets live in that edition.

The city's published historic design guidelines show metal shingle and V-crimp
roofs, wood siding, divided-light sash and lime/stucco masonry. Finishes are
original interpretations using the project's existing licensed PBR textures.

Architectural references used to model the buildings:
https://cityofkeywest-fl.gov/DocumentCenter/View/1551/HARC-Guidelines-PDF
https://www.loc.gov/item/fl0148/
https://www.loc.gov/pictures/item/2013634179/
https://loc.gov/pictures/resource/cph.3b38945/
"""
import json
from pathlib import Path


TAG = 'KWStreetFinish|'
SURFACES = {
    'KWQ_PaintedWood': 'Joinery', 'KWQ_Timber': 'Timber', 'KWQ_Limestone': 'Stone',
    'KWQ_Plaster': 'Stucco', 'KWQ_Glass': 'Glazing', 'KWQ_WeatheredMetal': 'Sheet',
    'KWO_StandingSeam': 'Sheet', 'KWQ_Canvas': 'Canvas',
    'KWS_ShopRoom': 'RetailRoom', 'KWS_PaintedSign':'PaintedSign',
}
BUILDING_ROLES = {'block_building','historic_house','landmark_replacement'}


def source_tile(name):
    if name.startswith('KWQ_Filtered_City_'):
        return name.replace('KWQ_Filtered_', 'KWD_', 1)
    if name.startswith('KWD_City_'):
        return name
    return None


def target_slot(slot, current, is_city, is_architecture, is_building):
    if is_city:
        if slot=='KWD_Wall':
            if current not in ('M_WallWood','M_WallPlaster'):
                raise ValueError('Missing inherited city wall classification: '+current)
            return 'Clapboard' if current=='M_WallWood' else 'CityStucco'
        return {'KWD_Glass':'CitySash','KWD_Roof':'GeographicRoof'}.get(slot)
    if is_building:
        return SURFACES.get(slot)
    if is_architecture and slot=='KWD_Glass':
        return 'Glazing'
    return None


# Internal functions use the local material API, imported only in Unreal.
def _make_surfaces(folder):
    import unreal as u
    from showcase_material_api import checked, custom, link, node, prop, sample, scalar
    edit=u.MaterialEditingLibrary
    mp=u.MaterialProperty
    ft=u.CustomMaterialOutputType
    materials={}

    def make(name):
        asset='M_Street'+name
        path=folder+'/'+asset
        mat=(u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else
             u.AssetToolsHelpers.get_asset_tools().create_asset(asset,folder,u.Material,u.MaterialFactoryNew()))
        checked(mat and mat.get_path_name().startswith(folder+'/'),path)
        for expression in list(edit.get_material_expressions(mat)):
            edit.delete_material_expression(mat,expression)
        materials[name]=mat
        return mat

    def finish(mat):
        errors=list(edit.recompile_material(mat))
        checked(not errors,mat.get_name()+' '+str(errors))
        checked(u.EditorAssetLibrary.save_loaded_asset(mat),mat.get_path_name())

    def texture(asset,channel):
        path='/Game/KeyWestDetail/Textures/T_'+asset+'_'+channel
        return checked(u.load_asset(path),path)

    def uv(mat):
        return node(mat,u.MaterialExpressionTextureCoordinate)

    def position(mat):
        return node(mat,u.MaterialExpressionWorldPosition)

    def vertex(mat):
        return node(mat,u.MaterialExpressionVertexColor)

    def normal(mat):
        return node(mat,u.MaterialExpressionVertexNormalWS)

    # City shell colors encode five family tints, while individually modeled
    # buildings already carry final linear colors on every face, including signs.
    palette='''
float3 unit=V.rgb/max(max(V.r,V.g),max(V.b,.001));
float3 paint=float3(.80,.73,.59);
if(unit.g>max(unit.r,unit.b)+.025) paint=float3(.31,.57,.48);
else if(unit.b>unit.r+.075 && unit.b>unit.g+.055) paint=float3(.36,.53,.65);
else if(min(unit.r,unit.b)>unit.g+.06) paint=float3(.64,.48,.55);
else if(unit.r-unit.g>.50*(unit.r-unit.b) && unit.r>unit.b+.11) paint=float3(.73,.43,.29);
'''
    for name in ('Clapboard','CityStucco','Joinery','Timber','Stucco','Stone'):
        mat=make(name)
        wood=name in ('Clapboard','Joinery','Timber')
        asset='white_planks_clean' if wood else 'painted_plaster_wall'
        texcoord=uv(mat)
        coord=custom(mat,'return UV.yx*float2(2.86,-2.86);' if wood else 'return UV*2.32;',
                     {'UV':texcoord},ft.CMOT_FLOAT2)
        detail=sample(mat,texture(asset,'base'),coord)
        macro=sample(mat,texture('painted_plaster_wall','base'),
                     custom(mat,'return UV*.69+float2(.28,.57);',{'UV':texcoord},ft.CMOT_FLOAT2))
        head=palette if name in ('Clapboard','CityStucco') else 'float3 paint=V.rgb;'
        # Face projection is one UV unit per five metres. Give a clapboard's
        # upper lip light and its underside a thin shadow with footprint filtering.
        code=head+'''
float z=W.z*.01;
float row=z/.147, spread=max(fwidth(row),.002), t=frac(row);
float vis=1.-smoothstep(.20,.76,spread);
float groove=(1.-smoothstep(.035,.11+spread*.45,min(t,1.-t)))*vis;
float light=(1.-smoothstep(.01,.10+spread*.45,abs(t-.19)))*vis;
float grain=dot(D,float3(.24,.65,.11));
float stain=dot(M,float3(.23,.65,.12));
float low=(1.-smoothstep(2.12,2.84+.36*stain,z))*saturate(1.-abs(N.z));
float wash=saturate(.70+.31*stain);
return max(float3(.002,.002,.002),paint*(.60+.37*grain)*wash*(1.-low*.27)
       *(1.+Lap*(.10*light-.43*groove)));
'''
        lap={'Clapboard':1.,'Timber':.20,'Joinery':.26}.get(name,0.)
        prop(custom(mat,code,{'V':vertex(mat),'D':detail,'M':macro,'N':normal(mat),'W':position(mat),
                             'Lap':scalar(mat,lap)}),mp.MP_BASE_COLOR)
        bump=sample(mat,texture(asset,'normal'),coord)
        slope='float2(-B.y,B.x)' if wood else 'B.xy'
        amount=.57 if wood else (.77 if name=='Stone' else .51)
        prop(custom(mat,f'return normalize(float3({slope}*{amount}, max(.12,B.z)));',{'B':bump}),mp.MP_NORMAL)
        arm=sample(mat,texture(asset,'arm'),coord)
        prop(custom(mat,'return saturate(.40+.51*A.g);',{'A':arm},ft.CMOT_FLOAT1),mp.MP_ROUGHNESS)
        prop(arm,mp.MP_AMBIENT_OCCLUSION,'R')
        finish(mat)

    from oldtown_shop_rooms import build_room,build_sign
    room=make('RetailRoom')
    build_room(room,folder)
    finish(room)
    sign=make('PaintedSign')
    build_sign(sign,folder)
    finish(sign)

    for name in ('CitySash','Glazing'):
        mat=make(name)
        # The basic mapped panes begin one metre above each storey, and the
        # entire dataset uses a two-metre land height. The historic shop glass
        # already has individual modeled mullions and receives only reflections.
        body='''
float3 face=normalize(N), eye=normalize(E);
float2 tangent=normalize(float2(-face.y,face.x)+float2(.0001,0));
float along=dot(W.xy*.01,tangent);
float side=dot(face,eye);
float2 reflected=reflect(-eye,face).xz;
float sky=smoothstep(-.16,.55,reflected.y);
float facing=1.-saturate(abs(side));
float h=frac((W.z*.01-2.98)/3.)*3.;
float behind=along+.17*dot(eye.xy,tangent)/max(abs(side),.25);
float curtain=.5+.5*sin(behind*2.3+1.7*sin(behind*.71)+floor((W.z+4.)/300.)*.83);
float folds=.88+.12*cos(behind*12.);
float shade=smoothstep(.62,.80,curtain)*folds;
float3 room=lerp(float3(.022,.042,.045),float3(.13,.125,.102),shade*.87);
float3 glass=room+float3(.055,.094,.115)*(sky*.79+facing*facing*.71);
'''
        if name=='CitySash':
            body+='''
float aa=clamp(fwidth(W.z)*.01,.002,.18);
float edge=min(abs(h-.52),min(abs(h-.032),abs(h-1.007)));
float sash=(1.-smoothstep(.015,.027+aa*.5,edge))*(1.-smoothstep(.08,.26,aa));
return lerp(glass,float3(.44,.43,.35),sash*.94);
'''
        else:
            body+='''
float hi=max(V.r,max(V.g,V.b));
float neutral=step(.96,min(V.r,min(V.g,V.b)));
float3 tint=lerp(V.rgb*min(1.,.40/max(.001,hi)),float3(.035,.065,.074),neutral);
return .58*glass+.72*tint;
'''
        graph={'W':position(mat),'E':node(mat,u.MaterialExpressionCameraVectorWS),'N':normal(mat)}
        if name=='Glazing':
            graph['V']=vertex(mat)
        prop(custom(mat,body,graph),mp.MP_BASE_COLOR)
        prop(scalar(mat,.18 if name=='CitySash' else .22),mp.MP_ROUGHNESS)
        finish(mat)

    for name in ('GeographicRoof','Sheet'):
        mat=make(name)
        world=position(mat)
        if name=='GeographicRoof':
            origin=node(mat,u.MaterialExpressionVectorParameter)
            origin.set_editor_property('parameter_name','Origin')
            roofuv=custom(mat,'return float2(W.y-O.y,O.x-W.x)/153600.;',{'W':world,'O':origin},ft.CMOT_FLOAT2)
            ref=node(mat,u.MaterialExpressionTextureSampleParameter2D)
            ref.set_editor_property('parameter_name','RoofSheet')
            ref.set_editor_property('texture',checked(u.load_asset('/Engine/EngineResources/DefaultTexture'),'roof default'))
            link(roofuv,ref,'UVs')
        # The eave axis comes from the geometric normal so ridges turn with
        # each actual roof plane. Flat roof membranes use wider lapped strips.
        variation=custom(mat,'''
float2 n=N.xy;
float slope=dot(n,n);
float2 along=slope>.004 ? normalize(float2(-n.y,n.x)) : float2(.806,.592);
float2 m=float2(dot(W.xy,along),dot(W.xy,float2(-along.y,along.x)))*.01;
float pan=m.x/(slope>.004?.56:1.12);
float course=m.y/.277;
float row=floor(course);
float pattern=slope>.004 && V.r>V.b+.06 && IsCity>.5 ? 1.:0.;
float2 tile=float2(m.x/.44+frac(row*.5),course);
float2 ta=max(abs(ddx(m))+abs(ddy(m)),.001)/float2(.44,.277);
float2 e=abs(frac(tile+.5)-.5);
float2 edge=(1.-smoothstep(float2(.013,.023),float2(.038,.060)+ta*.45,e))*(1.-smoothstep(.22,.77,ta));
float aa=max(fwidth(pan),.001);
float seam=(1.-smoothstep(.021,.046+aa*.50,abs(frac(pan+.5)-.5)))*(1.-smoothstep(.17,.72,aa));
float stripe=frac(sin(fmod(floor(pan),223.)*37.13)*1301.);
float panel=(stripe-.5)*(1.-smoothstep(.20,.68,aa));
float iron=dot(T,float3(.24,.64,.12));
return float3(lerp(seam,max(edge.x,edge.y),pattern),panel,iron);
''',{'W':world,'N':normal(mat),'V':vertex(mat),'IsCity':scalar(mat,1 if name=='GeographicRoof' else 0),
     'T':sample(mat,texture('corrugated_iron','base'),custom(mat,'return UV*3.10;',{'UV':uv(mat)},ft.CMOT_FLOAT2))})
        if name=='GeographicRoof':
            base=custom(mat,'''float3 paint=.026+.83*saturate(P.rgb);
return paint*(.78+.24*sqrt(saturate(F.z))+.085*F.y-.32*F.x);''',{'P':ref,'F':variation})
        else:
            base=custom(mat,'return V.rgb*(.68+.30*sqrt(saturate(F.z))+.11*F.y-.38*F.x);',
                        {'V':vertex(mat),'F':variation})
        prop(base,mp.MP_BASE_COLOR)
        prop(custom(mat,'return clamp(.54+.16*(1.-F.z)+.065*F.x+.05*F.y,.46,.84);',
                    {'F':variation},ft.CMOT_FLOAT1),mp.MP_ROUGHNESS)
        prop(scalar(mat,.13),mp.MP_METALLIC)
        finish(mat)

    mat=make('Canvas')
    prop(custom(mat,'''float z=frac(UV.y*6.2);
float weave=dot(T,float3(.22,.67,.11));
return V.rgb*(.65+.29*weave+.045*z);
''',{'V':vertex(mat),'UV':uv(mat),'T':sample(mat,texture('painted_plaster_wall','base'),uv(mat))}),mp.MP_BASE_COLOR)
    prop(scalar(mat,.87),mp.MP_ROUGHNESS)
    finish(mat)
    return materials


def _roof_instances(folder, master, index):
    import unreal as u
    from showcase_material_api import checked
    instances={}
    edit=u.MaterialEditingLibrary
    for tile,(north,east,span) in index['tiles'].items():
        checked(span==1536,tile+' geographic roof scale')
        asset='MI_Street'+tile
        path=folder+'/'+asset
        inst=(u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else
              u.AssetToolsHelpers.get_asset_tools().create_asset(asset,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew()))
        checked(inst and inst.get_path_name().startswith(folder+'/'),path)
        photo=checked(u.load_asset('/Game/KeyWestHarbour/Textures/'+tile),tile)
        edit.set_material_instance_parent(inst,master)
        edit.set_material_instance_texture_parameter_value(inst,'RoofSheet',photo)
        edit.set_material_instance_vector_parameter_value(inst,'Origin',u.LinearColor(north*100,east*100,0,1))
        edit.update_material_instance(inst)
        origin=edit.get_material_instance_vector_parameter_value(inst,'Origin')
        checked(abs(origin.r-north*100)<.1 and abs(origin.g-east*100)<.1 and
                edit.get_material_instance_texture_parameter_value(inst,'RoofSheet')==photo,tile+' roof registration')
        checked(u.EditorAssetLibrary.save_loaded_asset(inst),path)
        instances[tile]=inst
    return instances


def restore(actors,destination):
    """Restore inherited slot bindings before the importer copies or swaps meshes."""
    import unreal as u
    from showcase_material_api import checked
    folder=destination+'/Materials/Streets/'
    for actor in actors.get_all_level_actors():
        if not isinstance(actor,u.StaticMeshActor):
            continue
        comp=actor.static_mesh_component
        tags=list(map(str,comp.get_editor_property('component_tags')))
        owned=[t for t in tags if t.startswith(TAG)]
        if not owned:
            continue
        names=list(map(str,comp.get_material_slot_names()))
        for tag in owned:
            _,slot,previous=tag.split('|',2)
            if slot in names:
                i=names.index(slot)
                current=comp.get_material(i)
                if current and current.get_path_name().startswith(folder):
                    previous_mat=checked(u.load_asset(previous),previous) if previous else None
                    comp.set_material(i,previous_mat)
        comp.set_editor_property('component_tags',[t for t in tags if not t.startswith(TAG)])


def install(actors,destination):
    """Apply component overrides in the open showcase level and verify tile coverage."""
    import unreal as u
    from showcase_material_api import checked
    root=Path(u.Paths.project_dir()).resolve()
    index=json.loads((root/'Art/KeyWestHarbour/Exports/Roofs/index.json').read_bytes())
    building_names=set()
    for edition in ('KeyWestWaterfront','KeyWestOldTown'):
        catalog=json.loads((root/'Art'/edition/'Exports/assets.json').read_bytes())
        building_names.update(s['name'] for s in catalog['assets'] if s['role'] in BUILDING_ROLES)
    folder=destination+'/Materials/Streets'
    u.EditorAssetLibrary.make_directory(folder)
    material=_make_surfaces(folder)
    roofs=_roof_instances(folder,material['GeographicRoof'],index)
    stats=dict(city_tiles=0,roof_sheets=len(roofs),building_actors=0,frontage_actors=0,slots=0)
    seen=set()
    for actor in actors.get_all_level_actors():
        if not isinstance(actor,u.StaticMeshActor):
            continue
        comp=actor.static_mesh_component
        mesh=comp.get_editor_property('static_mesh')
        if not mesh:
            continue
        name=mesh.get_name()
        tile=source_tile(name)
        facade=name.startswith('KWS_Frontages_')
        architecture=name.startswith(('KWD_Architecture_','KWQ_Filtered_Architecture_','KWD_Roofscape_','KWQ_Filtered_Roofscape_'))
        building=facade or name in building_names
        if not (tile or architecture or building):
            continue
        overrides=list(comp.get_editor_property('override_materials'))
        tags=list(map(str,comp.get_editor_property('component_tags')))
        checked(not any(t.startswith(TAG) for t in tags),'Restore old street finishes before reinstalling')
        assigned=set()
        for i,slot in enumerate(map(str,comp.get_material_slot_names())):
            current=comp.get_material(i)
            target=target_slot(slot,current.get_name() if current else '',bool(tile),architecture,building)
            if not target:
                continue
            if target=='GeographicRoof':
                replacement=roofs[index['meshes'][tile]]
            else:
                replacement=material[target]
            previous=overrides[i] if i<len(overrides) else None
            tags.append(TAG+slot+'|'+(previous.get_path_name() if previous else ''))
            comp.set_material(i,replacement)
            checked(comp.get_material(i)==replacement,'Street finish assignment failed '+name+' '+slot)
            assigned.add(slot)
            stats['slots']+=1
        if assigned:
            comp.set_editor_property('component_tags',tags)
            stats['building_actors']+=int(building and not facade)
            stats['frontage_actors']+=int(facade)
        if tile:
            checked(tile not in seen and {'KWD_Wall','KWD_Roof'}<=assigned,'Incomplete city finish coverage '+name)
            seen.add(tile)
    checked(seen==set(index['meshes']),'Street materials did not reach the complete geographic city')
    stats['city_tiles']=len(seen)
    u.log('KEYWEST_STREET_FINISHES '+json.dumps(stats,sort_keys=True))
    return stats
