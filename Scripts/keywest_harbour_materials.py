"""Surface treatments for the harbour variant. Save only new-namespace assets."""
import json
import unreal as u
from showcase_material_api import checked, node, scalar, color, custom, prop, multiply, sample, link

BASE = '/Game/KeyWestDetail/Materials/M_'
DEST = '/Game/KeyWestHarbour/Materials'
MP = u.MaterialProperty


def build(root, definitions):
    tools = u.AssetToolsHelpers.get_asset_tools()
    edit = u.MaterialEditingLibrary
    def material(name):
        path = DEST+'/M_'+name
        mat = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else tools.create_asset(
            'M_'+name,DEST,u.Material,u.MaterialFactoryNew())
        checked(mat,path)
        for expr in list(edit.get_material_expressions(mat)):
            edit.delete_material_expression(mat,expr)
        mat.set_editor_property('used_with_instanced_static_meshes',True)
        return mat

    def finish(mat,base,rough):
        prop(base,MP.MP_BASE_COLOR)
        if isinstance(rough,tuple):
            prop(rough[0],MP.MP_ROUGHNESS,rough[1])
        else:
            prop(scalar(mat,rough),MP.MP_ROUGHNESS)
        errors = list(edit.recompile_material(mat))
        if errors:
            raise ValueError(str(errors))
        checked(u.EditorAssetLibrary.save_loaded_asset(mat),mat.get_name())
        return mat

    result = {}
    for name, wood in [('WallWood',True),('WallPlaster',False)]:
        mat = material(name)
        texture_path = '/Game/KeyWestDetail/Textures/T_'+('white_planks_clean' if wood else 'painted_plaster_wall')+'_'
        tex = u.load_asset(texture_path+'base')
        uv = node(mat,u.MaterialExpressionTextureCoordinate)
        coord = custom(mat,'return UV.yx*float2(2.78,-2.78);' if wood else 'return UV*2.5;',
                       {'UV':uv},u.CustomMaterialOutputType.CMOT_FLOAT2)
        # Painted siding uses light scattering from its paint. Preserve small surface
        # variation without doubling the darkness already present in the reference photo.
        base = custom(mat,'''
float3 c=saturate(V.rgb);
float level=max(max(c.r,c.g),max(c.b,.001));
float3 unit=c/level;
float3 paint=float3(.79,.77,.68);
if(unit.g>unit.r+.06) paint=float3(.41,.72,.59);
else if(unit.b>unit.r+.06) paint=float3(.48,.65,.78);
else if(unit.r>unit.g+.12) paint=float3(.82,.49,.36);
else if(unit.b>unit.g+.06) paint=float3(.75,.61,.66);
else if(unit.g>unit.b+.07) paint=float3(.88,.76,.54);
float y=dot(T.rgb,float3(.2126,.7152,.0722));
float footing=lerp(.80,1,smoothstep(215,300,W.z));
float lap=W.z/15.8, aa=max(fwidth(lap),.001);
float groove=(1-smoothstep(.016,.06+aa,abs(frac(lap+.5)-.5)))*(1-smoothstep(.25,.8,aa));
return paint*(.58+.42*sqrt(saturate(y)))*footing*(1-Siding*.22*groove);
''',{'V':node(mat,u.MaterialExpressionVertexColor),'T':sample(mat,tex,coord),
     'W':node(mat,u.MaterialExpressionWorldPosition),'Siding':scalar(mat,1 if wood else 0)})
        normal = sample(mat,u.load_asset(texture_path+'normal'),coord)
        tangent = 'float2(-N.y,N.x)' if wood else 'N.xy'
        prop(custom(mat,'return normalize(float3('+tangent+'*.42,max(.05,N.z)));',{'N':normal}),MP.MP_NORMAL)
        arm = sample(mat,u.load_asset(texture_path+'arm'),coord)
        prop(arm,MP.MP_AMBIENT_OCCLUSION,'R')
        result[name] = finish(mat,base,(arm,'G'))
    result['KWD_Wall'] = result['WallWood']
    mat = material('Window')
    glass = custom(mat,'''
float row=floor(W.z/290), bay=floor((W.x+W.y)/265);
float randomBay=frac(sin(fmod(bay*17.1+row*81.7,512))*4375.23);
float sheen=pow(1-saturate(abs(dot(normalize(View),normalize(N)))),3);
float blind=.5+.5*sin(W.z*.82);
return lerp(float3(.032,.070,.084),float3(.17,.18,.16),smoothstep(.62,.87,randomBay)*(.66+.12*blind))
     + sheen*float3(.14,.20,.24);
''',{'W':node(mat,u.MaterialExpressionWorldPosition),'View':node(mat,u.MaterialExpressionCameraVectorWS),
     'N':node(mat,u.MaterialExpressionVertexNormalWS)})
    result['KWD_Glass'] = finish(mat,glass,.17)
    for name,shades,rough in [
        ('KWB_Canvas',[(.76,.75,.66),(.026,.066,.13),(.075,.19,.17),(.32,.095,.065)],.82),
        ('KWB_Blue',[(.035,.12,.20),(.16,.35,.39),(.30,.12,.10),(.24,.31,.32)],.32),
        ('KWB_Teal',[(.08,.29,.26),(.15,.27,.31),(.34,.31,.20),(.07,.18,.20)],.36)]:
        mat = material(name)
        palette = ['float3('+','.join(map(str,tint))+')' for tint in shades]
        paint = custom(mat,f'return R<.40 ? {palette[0]} : (R<.68 ? {palette[1]} : (R<.89 ? {palette[2]} : {palette[3]}));',
                       {'R':node(mat,u.MaterialExpressionPerInstanceRandom)})
        result[name] = finish(mat,paint,rough)
    for name,spec in definitions.items():
        if name in result:
            continue
        if name.startswith('KWD_'):
            result[name] = checked(u.load_asset(BASE+name),name)
            continue
        mat = material(name)
        mat.set_editor_property('two_sided',spec.get('two_sided',False))
        base = color(mat,spec['color'])
        if spec.get('vertex_color'):
            base = multiply(mat,base,node(mat,u.MaterialExpressionVertexColor))
        if name == 'KWX_Brick':
            base = custom(mat,'''
float2 m=UV*5; float row=floor(m.y/.091);
float2 cell=float2(m.x/.225+frac(row*.5),m.y/.091);
float2 distance=abs(frac(cell+.5)-.5);
float2 aa=max(fwidth(cell),.002);
float2 body=smoothstep(.025-aa*.4,.035+aa*.4,distance);
float mortar=(1-body.x*body.y)*(1-smoothstep(.18,.75,max(aa.x,aa.y)));
float brick=frac(sin(dot(floor(cell),float2(23.7,47.3)))*4531.7);
return lerp(C*(.62+.14*brick)*float3(1.06,.78,.68),float3(.25,.17,.13),mortar);
''',{'C':base,'UV':node(mat,u.MaterialExpressionTextureCoordinate)})
        elif name == 'KWX_Terracotta':
            base = custom(mat,'''
float2 m=UV*5; float2 cell=float2(m.x/.225,m.y/.33);
float2 aa=fwidth(cell); float sheet=1-smoothstep(.22,.78,max(aa.x,aa.y));
float roll=.5+.5*cos(cell.x*6.28318);
float course=1-smoothstep(.025,.07+aa.y,abs(frac(cell.y+.5)-.5));
float tone=frac(sin(dot(floor(cell),float2(7.23,31.19)))*3175.3);
return C*float3(.77,.51,.38)*lerp(.92,.72+.24*roll+.12*tone-.12*course,sheet);
''',{'C':base,'UV':node(mat,u.MaterialExpressionTextureCoordinate)})
        result[name] = finish(mat,base,spec.get('roughness',.7))

    # A common shader and 1K geographic sheets keep shader and texture costs bounded.
    index = json.loads((root/'Art/KeyWestHarbour/Exports/Roofs/index.json').read_text())
    roof_materials = {}
    master = material('GeographicRoof')
    mapping = node(master,u.MaterialExpressionVectorParameter)
    mapping.set_editor_property('parameter_name','Origin')
    coord = custom(master,'return float2(W.y-O.y,O.x-W.x)/153600.;',
                   {'W':node(master,u.MaterialExpressionWorldPosition),'O':mapping},
                   u.CustomMaterialOutputType.CMOT_FLOAT2)
    ref = node(master,u.MaterialExpressionTextureSampleParameter2D)
    ref.set_editor_property('parameter_name','RoofSheet')
    ref.set_editor_property('texture',u.load_asset('/Engine/EngineResources/DefaultTexture'))
    link(coord,ref,'UVs')
    paint = custom(master,'''
float2 slope=N.xy; float a=dot(slope,slope);
float2 along=a>.004 ? normalize(float2(-slope.y,slope.x)) : float2(.707,.707);
float rib=dot(W.xy,along)/42., aa=max(fwidth(rib),.002);
float seam=(1-smoothstep(.022,.028+aa,abs(frac(rib+.5)-.5)))*(1-smoothstep(.20,.7,aa));
return (.035+.79*P.rgb)*(.99-.16*seam);
''',{'W':node(master,u.MaterialExpressionWorldPosition),'N':node(master,u.MaterialExpressionVertexNormalWS),'P':ref})
    finish(master,paint,.61)
    for name,(north,east,_) in index['tiles'].items():
        task = u.AssetImportTask()
        task.filename = str(root/'Art/KeyWestHarbour/Exports/Roofs'/(name+'.png'))
        task.destination_path = '/Game/KeyWestHarbour/Textures'
        task.automated = True
        task.replace_existing = task.save = True
        tools.import_asset_tasks([task])
        tex = checked(u.load_asset(task.destination_path+'/'+name),name)
        tex.set_editor_property('never_stream',True)
        checked(u.EditorAssetLibrary.save_loaded_asset(tex),name)
        path = DEST+'/MI_'+name
        inst = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else tools.create_asset(
            'MI_'+name,DEST,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(inst,master)
        origin = u.LinearColor(north*100,east*100,0,1)
        edit.set_material_instance_texture_parameter_value(inst,'RoofSheet',tex)
        edit.set_material_instance_vector_parameter_value(inst,'Origin',origin)
        edit.update_material_instance(inst)
        checked(edit.get_material_instance_texture_parameter_value(inst,'RoofSheet')==tex,name+' roof sheet')
        stored = edit.get_material_instance_vector_parameter_value(inst,'Origin')
        checked(abs(stored.r-origin.r)<.1 and abs(stored.g-origin.g)<.1,name+' projection origin')
        checked(u.EditorAssetLibrary.save_loaded_asset(inst),name)
        roof_materials[name] = inst
    return result,{mesh:roof_materials[tile] for mesh,tile in index['meshes'].items()}
