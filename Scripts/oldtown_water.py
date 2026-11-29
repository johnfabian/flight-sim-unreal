"""Build the edition-local single-layer ocean. The original harbour remains the reference."""
import hashlib
import json
from pathlib import Path

DEST = '/Game/KeyWestOldTown'
MAP = DEST+'/KeyWestOldTown'
SOURCE = '/Game/KeyWestWaterfront/Materials/M_SurveyWater'
OWNER = 'OldTownOpticsV1'


def author_water(root,actors,dest=DEST):
    import unreal as u
    from showcase_material_api import checked, custom, link, node, prop, sample
    root=Path(root)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    checked(dest==DEST and world.get_path_name()==MAP+'.KeyWestOldTown','Old Town water variant only')
    lib=u.EditorAssetLibrary
    edit=u.MaterialEditingLibrary
    for suffix in ('/Textures','/Materials'):
        lib.make_directory(dest+suffix)
    data=root/'Art/KeyWestOldTown/Data'
    record=json.loads((data/'water-optics.json').read_bytes())
    atlas=data/'OldTownWaterOptics.png'
    checked(hashlib.sha256(atlas.read_bytes()).hexdigest()==record['mask_sha256'],'Water atlas digest')
    task=u.AssetImportTask()
    task.filename=str(atlas)
    task.destination_path=dest+'/Textures'
    task.destination_name='T_OldTownWaterOptics'
    task.automated=task.replace_existing=task.save=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=checked(u.load_asset(task.destination_path+'/'+task.destination_name),'Local water atlas import')
    tex.set_editor_property('srgb',False)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
    tex.set_editor_property('compression_no_alpha',False)
    tex.set_editor_property('address_x',u.TextureAddress.TA_CLAMP)
    tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
    checked(lib.save_loaded_asset(tex),'Save local water atlas')

    path=dest+'/Materials/M_OldTownWater'
    mat=u.load_asset(path) if lib.does_asset_exist(path) else lib.duplicate_asset(SOURCE,path)
    checked(mat and mat.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_SINGLE_LAYER_WATER,'Single Layer Water copy')
    for expr in list(edit.get_material_expressions(mat)):
        if str(expr.get_editor_property('desc'))==OWNER:
            edit.delete_material_expression(mat,expr)
    original=list(edit.get_material_expressions(mat))
    custom_nodes=[e for e in original if isinstance(e,u.MaterialExpressionCustom)]
    def find(code):
        result=[e for e in custom_nodes if code in e.get_editor_property('code')]
        checked(len(result)==1,'Unexpected waterfront source shader: '+code)
        return result[0]
    normal=find('slope*=lerp(1.0,0.45')
    old_inputs=dict(zip(map(str,edit.get_material_expression_input_names(normal)),
                        edit.get_inputs_for_material_expression(mat,normal)))
    breakup=checked(old_inputs.get('Breakup'),'Reusable nine-metre wind patch field')
    base=find('float3(.018,.105,.115)')
    rough=find('.27+.07*smoothstep')
    scatter=find('float3(.0013,.0028,.0023)')
    absorb=find('float3(.0025,.00045,.00028)')
    legacy=find('float coverage=Survey.g;')
    output,=[e for e in original if isinstance(e,u.MaterialExpressionSingleLayerWaterMaterialOutput)]
    position=node(mat,u.MaterialExpressionWorldPosition)
    time=node(mat,u.MaterialExpressionTime)
    scalar=u.CustomMaterialOutputType.CMOT_FLOAT1
    n,e,N,E=record['bounds_ne_m']
    uv=custom(mat,f'return float2((P.y*.01-({e}))/{E-e},({N}-P.x*.01)/{N-n});',
              {'P':position},u.CustomMaterialOutputType.CMOT_FLOAT2)
    atlas_sample=sample(mat,tex,uv)
    # RGB texture sample and alpha share one lookup. Alpha denotes valid depth;
    # red is premultiplied so bilinear and mip interpolation do not darken gaps.
    palette=custom(mat,'''
float weight=saturate(Valid);
float depth=lerp(Old.g,saturate(Atlas.r/max(weight,.001)),weight);
float band=min(min(UV.x,1.-UV.x),min(UV.y,1.-UV.y));
return float4(depth,Atlas.g,Atlas.b,smoothstep(0.,.055,band));
''',{'Atlas':atlas_sample,'Valid':atlas_sample,'UV':uv,'Old':legacy},u.CustomMaterialOutputType.CMOT_FLOAT4)
    link(atlas_sample,palette,'Valid','A')
    localized=custom(mat,'''
float2 p=P.xy*.01, axis=float2(.383,.924), across=float2(-.924,.383);
float run=dot(p,axis), beam=dot(p,across);
// Smooth, advected nine-metre patches choose among crossing crest families.
// Bend their phase across the wind so nearby crests separate and rejoin.
float twist=sin(beam*.51+run*.17-Time*.24+Patch*2.);
float crossWind=sin(run*.37-beam*.56+Time*.21);
float group=smoothstep(.22,.80,Patch+.10*crossWind);
float a=run*1.57+beam*.86+twist*2.15+crossWind*.66+Patch*4.8-Time*3.74;
float b=run*5.65-beam*5.72+crossWind*2.47+twist*1.20-Patch*6.4-Time*8.;
float c=run*10.8+beam*15.6+twist*2.85-crossWind*1.77+Patch*4.1-Time*12.4;
// Integrate out unresolved crests rather than sending subpixel sun flashes.
float3 aa=saturate(1.-float3(fwidth(a),fwidth(b),fwidth(c))*.52);
float breeze=lerp(1.,.33,Q.z);
float2 fine=(.88*axis+.48*across)*.054*cos(a)*aa.x*(.20+.80*group)
           +(.70*axis-.71*across)*.063*cos(b)*aa.y*(1.04-.58*group)
           +(.56*axis+.82*across)*.039*cos(c)*aa.z;
float3 water=normalize(float3(Old.xy*lerp(.83,.31,Q.z)-breeze*fine,Old.z));
return normalize(lerp(Old,water,Q.w));
''',{'Q':palette,'P':position,'Time':time,'Old':normal,'Patch':breakup})
    prop(localized,u.MaterialProperty.MP_NORMAL)
    pigment=custom(mat,'''
float visibility=exp2(-4.25*Q.x);
float3 bottom=lerp(float3(.014,.094,.072),float3(.082,.309,.248),smoothstep(.20,.78,Q.y));
// Vary transmitted light through the resolved ripple slopes over shallows.
// Keep the response neutral and bounded; reflected sky/sun supply the highlights.
float lightFocus=clamp(dot(Wave.xy,float2(.45,.89))*.68,-.055,.065);
bottom*=1.+lightFocus*(1.-smoothstep(.15,.56,Q.x));
float3 body=lerp(float3(.006,.040,.060),bottom,visibility);
return lerp(Old,body,Q.w);
''',{'Q':palette,'Old':base,'Wave':localized})
    prop(pigment,u.MaterialProperty.MP_BASE_COLOR)
    roughness=custom(mat,'''
float sheltered=lerp(.231,.185,Q.z);
return lerp(Old,sheltered+.012*(1.-Q.y),Q.w);
''',{'Q':palette,'Old':rough},scalar)
    prop(roughness,u.MaterialProperty.MP_ROUGHNESS)
    volume_scatter=custom(mat,'''
float visible=exp2(-4.8*Q.x);
float3 shoal=lerp(float3(.0013,.0035,.0027),float3(.0036,.0068,.0049),Q.y);
return lerp(Old,lerp(float3(.00029,.00112,.00157),shoal,visible),Q.w);
''',{'Q':palette,'Old':scatter})
    volume_absorb=custom(mat,'''
float3 shoal=lerp(float3(.0051,.0016,.0021),float3(.0031,.0008,.00125),Q.y);
return lerp(Old,lerp(shoal,float3(.0125,.0041,.00265),smoothstep(.16,.85,Q.x)),Q.w);
''',{'Q':palette,'Old':absorb})
    background=custom(mat,'''
float3 seafloor=lerp(float3(.48,.70,.65),float3(.98,.99,.87),smoothstep(.22,.78,Q.y));
return lerp(float3(.85,.95,.92),seafloor*lerp(1.,.60,Q.x),Q.w);
''',{'Q':palette})
    link(volume_scatter,output,'ScatteringCoefficients')
    link(volume_absorb,output,'AbsorptionCoefficients')
    link(background,output,'ColorScaleBehindWater')
    for expr in (position,time,uv,atlas_sample,palette,localized,pigment,roughness,volume_scatter,volume_absorb,background):
        expr.set_editor_property('desc',OWNER)
    checked(not list(edit.recompile_material(mat)),'Compile Old Town surface and volume optics')
    checked(lib.save_loaded_asset(mat),'Save Old Town ocean')
    ocean,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='Key West ocean - sea level']
    ocean.static_mesh_component.set_material(0,mat)
    checked(ocean.static_mesh_component.get_material(0)==mat,'Apply Old Town water to the ocean')
    return dict(material=path,wet_pixels=record['wet_pixels'],chart_pixels=record['chart_coverage_wet_pixels'],
                aerial_pixels=record['eligible_aerial_pixels'],survey_pixels=record['previous_survey_wet_pixels'],
                chart=record['chart_cells'],texture=task.destination_path+'/'+task.destination_name)
