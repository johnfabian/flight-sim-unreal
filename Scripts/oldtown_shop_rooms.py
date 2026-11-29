"""Photographic, view-dependent interiors behind the modeled retail displays."""
from pathlib import Path
import unreal as u
from showcase_material_api import checked, custom, node, prop, sample, scalar


def load_retail_texture(folder,filename,name):
    path=folder+'/'+name
    task=u.AssetImportTask()
    task.filename=str(Path(u.Paths.project_dir()).resolve()/'Art/StreetLife'/filename)
    task.destination_path=folder
    task.destination_name=name
    task.automated=task.replace_existing=task.save=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    image=checked(u.load_asset(path),path)
    checked(image.blueprint_get_size_x()==2048 and image.blueprint_get_size_y()==2048,'Retail atlas size '+name)
    return image


def build_sign(mat,folder):
    paint=load_retail_texture(folder,'PaintedSigns.png','T_PaintedSigns')
    prop(sample(mat,paint),u.MaterialProperty.MP_BASE_COLOR)
    prop(scalar(mat,.69),u.MaterialProperty.MP_ROUGHNESS)


def build_room(mat,folder):
    image=load_retail_texture(folder,'RetailRooms.jpg','T_RetailRooms')
    coord=custom(mat,'''
float3 n=normalize(N);
float3 tangent=normalize(float3(-n.y,n.x,0.));
float3 eye=normalize(E);
float3 ray=float3(-dot(eye,tangent),-eye.z,max(.015,dot(n,eye)));
float w=max(1.,Size.r*24.);
float h=max(1.,Size.g*6.);
float3 origin=float3((UV.x-.5)*w,(.5-UV.y)*h,0.);
float3 halfRoom=float3(.5*w+.80,.5*h+.52,3.65);
float3 t=(halfRoom-sign(ray)*origin)/max(abs(ray),.0001);
float3 hit=origin+ray*min(t.x,min(t.y,t.z));
float3 dir=normalize(hit-float3(0.,.02,1.26));
int id=min(7,(int)floor(Size.b*8.));
float row=(id>=4)?1.:0.;
float facing=(id%4)*.087+(row>.5?.43:.20);
float pan=frac(facing+atan2(dir.x,dir.z)*.159154943);
float lat=clamp(.5-asin(clamp(dir.y,-1.,1.))*.318309886,.004,.996);
return float2(pan,(lat+row)*.5);
''',{'N':node(mat,u.MaterialExpressionVertexNormalWS),'E':node(mat,u.MaterialExpressionCameraVectorWS),
     'UV':node(mat,u.MaterialExpressionTextureCoordinate),'Size':node(mat,u.MaterialExpressionVertexColor)},
        u.CustomMaterialOutputType.CMOT_FLOAT2)
    photo=sample(mat,image,coord)
    # Lit glass supplies the exterior highlight. Soft interior illumination
    # keeps shelves visible when the facade is in building shade.
    prop(custom(mat,'return .008+P.rgb*.20;',{'P':photo}),u.MaterialProperty.MP_BASE_COLOR)
    prop(custom(mat,'return P.rgb*.27;',{'P':photo}),u.MaterialProperty.MP_EMISSIVE_COLOR)
    prop(scalar(mat,.19),u.MaterialProperty.MP_ROUGHNESS)
    prop(scalar(mat,.43),u.MaterialProperty.MP_SPECULAR)
