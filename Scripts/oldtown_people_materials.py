"""Bind the walking figures' sRGB colors and tangent-space textile normals."""
import unreal as u
from showcase_material_api import checked, custom, node, prop, sample


def crowd_texture(art,destination,name,normal=False):
    task=u.AssetImportTask()
    task.filename=str(art/'KeyWestPeople'/(name+'.png'))
    task.destination_path=destination+'/Textures'
    task.automated=task.save=task.replace_existing=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture=checked(u.load_asset(task.destination_path+'/'+name),name)
    # Blue denim albedo can trigger Unreal's automatic normal-map detection.
    compression=(u.TextureCompressionSettings.TC_NORMALMAP if normal
                 else u.TextureCompressionSettings.TC_DEFAULT)
    texture.set_editor_property('compression_settings',compression)
    texture.set_editor_property('srgb',not normal)
    texture.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_CHARACTER)
    texture.set_editor_property('flip_green_channel',normal)
    checked(texture.get_editor_property('compression_settings')==compression and
            texture.get_editor_property('srgb')== (not normal),'Color space for '+name)
    checked(u.EditorAssetLibrary.save_loaded_asset(texture),'Save '+name)
    return texture


def finish(mat,name,base,rough,art,destination):
    if name=='KWP_AtlasSkin':
        base=sample(mat,crowd_texture(art,destination,'T_KeyWestFaces'))
    elif name in ('KWP_Boardwalk','KWP_Dockhand'):
        prefix='T_'+name.removeprefix('KWP_')
        base=sample(mat,crowd_texture(art,destination,prefix+'_Color'))
        normal=sample(mat,crowd_texture(art,destination,prefix+'_Normal',True))
        detail=custom(mat,'return normalize(float3(N.xy*.65,N.z));',{'N':normal})
        prop(detail,u.MaterialProperty.MP_NORMAL)
    elif name=='KWP_Cotton':
        value=node(mat,u.MaterialExpressionPerInstanceRandom)
        # A very slight dye variation is unobtrusive on independently batched sleeves.
        base=custom(mat,'return C*(.980+.040*R);',{'C':base,'R':value})
    return base,rough
