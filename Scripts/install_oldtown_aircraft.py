"""Install the authored Sandpiper on the prepared inland map and preserve the comparison plane."""
import hashlib
import json
from pathlib import Path
import sys

import unreal as u


ROOT=Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(ROOT/'Scripts'))
from create_keywest_harbour import mesh_import
from showcase_material_api import checked,node,prop,sample,scalar


DEST='/Game/KeyWestOldTown/Aircraft'
MAP='/Game/KeyWestOldTown/KeyWestOldTown'
ART=ROOT/'Art/OldTownAircraft'
LIB=u.EditorAssetLibrary


def markings(digest):
    path=ART/'Markings.png'
    checked(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'Aircraft markings digest')
    task=u.AssetImportTask()
    task.filename=str(path); task.destination_path=DEST; task.destination_name='T_SandpiperMarkings'
    task.automated=task.replace_existing=task.replace_existing_settings=task.save=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=checked(u.load_asset(DEST+'/T_SandpiperMarkings'),'Aircraft markings atlas')
    tex.set_editor_property('srgb',True); tex.set_editor_property('never_stream',True)
    tex.set_editor_property('max_texture_size',1024)
    tex.set_editor_property('address_x',u.TextureAddress.TA_CLAMP)
    tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
    checked(LIB.save_loaded_asset(tex),'Save aircraft markings')
    return tex


def finish_materials(catalog):
    atlas=markings(catalog['markings_sha256'])
    materials={'Glass':checked(u.load_asset('/Game/Showcase/Materials/M_Glass'),'Source canopy glass')}
    for slot,(rough,metal) in catalog['materials'].items():
        if slot in materials:continue
        name='M_'+slot
        path=DEST+'/Materials/'+name
        m=u.load_asset(path) if LIB.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
            name,DEST+'/Materials',u.Material,u.MaterialFactoryNew())
        edit=u.MaterialEditingLibrary
        for expr in list(edit.get_material_expressions(m)):
            edit.delete_material_expression(m,expr)
        if slot=='SP_Markings':
            m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
            m.set_editor_property('opacity_mask_clip_value',.42)
            tex=sample(m,atlas)
            prop(tex,u.MaterialProperty.MP_BASE_COLOR,'RGB')
            prop(tex,u.MaterialProperty.MP_OPACITY_MASK,'A')
        else:
            prop(node(m,u.MaterialExpressionVertexColor),u.MaterialProperty.MP_BASE_COLOR)
        prop(scalar(m,rough),u.MaterialProperty.MP_ROUGHNESS)
        prop(scalar(m,metal),u.MaterialProperty.MP_METALLIC)
        checked(not list(edit.recompile_material(m)),'Compile '+slot)
        checked(LIB.save_loaded_asset(m),'Save '+slot)
        materials[slot]=m
    return materials


def blueprint_copy(source,name):
    dst=DEST+'/'+name
    bp=u.load_asset(dst) if LIB.does_asset_exist(dst) else LIB.duplicate_asset(source,dst)
    cls=checked(LIB.load_blueprint_class(dst),name+' class')
    return checked(bp,name),cls,u.get_default_object(cls)


def install():
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    checked(levels.load_level(MAP),'Load saved Old Town scene')
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    checked(world.get_path_name().split('.')[0]==MAP,'Resolve Old Town edition for aircraft')
    for sub in ('','/Materials','/Meshes'):
        LIB.make_directory(DEST+sub)
    catalog=json.loads((ART/'Exports/assets.json').read_bytes())
    mats=finish_materials(catalog)
    variant={}
    for spec in catalog['assets']:
        mesh=mesh_import(spec,mats,ART,DEST,bind_by_name=True)
        mesh.set_editor_property('never_stream',True)
        checked(LIB.save_loaded_asset(mesh),'Save resident aircraft part '+spec['name'])
        variant[spec['name']]=mesh

    settings=world.get_world_settings()
    old_mode=checked(settings.get_editor_property('default_game_mode'),'Source game mode')
    old_pawn=checked(u.get_default_object(old_mode).get_editor_property('default_pawn_class'),'Source pawn')
    pawn_bp,pawn_class,pawn=blueprint_copy(old_pawn.get_path_name().split('.')[0],'BP_Sandpiper')
    base_meshes={str(k):v for k,v in pawn.get_editor_property('visual_meshes').items()}
    pivots={str(k):v for k,v in pawn.get_editor_property('visual_pivots').items()}
    checked(len(base_meshes)==26 and set(variant)<=set(base_meshes),'Original live controls, gauges and named mesh keys')
    for spec in catalog['assets']:
        actual=pivots[spec['name']]
        checked(max(abs(a-b*100) for a,b in zip((actual.x,actual.y,actual.z),spec['pivot']))<.01,
                'Unchanged aircraft pivot '+spec['name'])
    base_meshes.update(variant)
    pawn_bp.modify(); pawn.set_editor_property('visual_meshes',base_meshes)
    pawn.set_editor_property('chase_distance',1520.)
    checked(LIB.save_loaded_asset(pawn_bp,only_if_is_dirty=False),'Save Old Town aircraft blueprint')
    mode_bp,mode_class,mode=blueprint_copy(old_mode.get_path_name().split('.')[0],'BP_SandpiperGameMode')
    mode_bp.modify(); mode.set_editor_property('default_pawn_class',pawn_class)
    checked(LIB.save_loaded_asset(mode_bp,only_if_is_dirty=False),'Save Old Town game mode')
    settings.modify(); settings.set_editor_property('default_game_mode',mode_class)
    checked(levels.save_current_level(),'Save aircraft selection to Old Town')
    checked(u.get_default_object(settings.get_editor_property('default_game_mode')).get_editor_property(
        'default_pawn_class')==pawn_class,'Saved map selects the Sandpiper')
    u.log('AERONAUT_OLDTOWN_AIRCRAFT_READY '+str(len(variant))+' new meshes in 26 flight parts')


if __name__=='__main__':
    install()
