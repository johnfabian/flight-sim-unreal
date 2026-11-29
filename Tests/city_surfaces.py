"""Exercise map-local finish assignment and reversal without requiring Unreal."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import keywest_city_surfaces as finishes


class Asset:
    def __init__(self,path):
        self.path=path

    def get_name(self):
        return self.path.split('/')[-1]

    def get_path_name(self):
        return self.path


class Component:
    def __init__(self,mesh,defaults,overrides):
        self.static_mesh=Asset(mesh)
        self.defaults=defaults
        self.override_materials=overrides
        self.component_tags=['existing artist tag']

    def get_material_slot_names(self):
        return list(self.defaults)

    def get_material(self,i):
        return (self.override_materials[i] if i<len(self.override_materials) else None) or list(self.defaults.values())[i]

    def set_material(self,i,value):
        self.override_materials.extend([None]*max(0,i+1-len(self.override_materials)))
        self.override_materials[i]=value

    def get_editor_property(self,name):
        return getattr(self,name)

    def set_editor_property(self,name,value):
        setattr(self,name,value)


class Actor:
    def __init__(self,component):
        self.static_mesh_component=component


def checked(value,message):
    if not value:
        raise AssertionError(message)
    return value


class CitySurfaceTests(unittest.TestCase):
    def test_repeated_install_restores_exact_previous_overrides_and_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            dest='/Game/MyMap'
            folder=dest+'/Materials/Streets/'
            tile='KWD_City_Np000_Em003'
            registry=Counter()
            def asset(path):
                if not registry[path]:
                    registry[path]=Asset(path)
                return registry[path]
            for edition,body in [('KeyWestHarbour',{'tiles':{'Roof_a':[1,2,1536]},'meshes':{tile:'Roof_a'}}),
                                 ('KeyWestWaterfront',{'assets':[]}),
                                 ('KeyWestOldTown',{'assets':[{'name':'TestChurch','role':'historic_house'}]})]:
                sub='Exports/Roofs/index.json' if edition=='KeyWestHarbour' else 'Exports/assets.json'
                path=root/'Art'/edition/sub
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps(body))
            seen=[]
            u=SimpleNamespace(StaticMeshActor=Actor,Paths=SimpleNamespace(project_dir=lambda:tmp),
                              EditorAssetLibrary=SimpleNamespace(make_directory=lambda _:True),load_asset=registry.get,log=seen.append)
            mats={k:asset(folder+k) for k in ('Clapboard','CitySash','CityStucco','Stucco','Glazing','GeographicRoof')}
            default=asset('/Game/Shared/M_Default')
            wood=asset('/Game/Harbour/M_WallWood')
            old_roof=asset('/Game/Harbour/MI_Roof_a')
            roof=asset(folder+'MI_StreetRoof_a')
            city=Component('KWQ_Filtered_City_Np000_Em003',dict(KWD_Glass=default,KWD_Roof=default,KWD_Wall=default),
                           [None,old_roof,wood])
            shop=Component('TestChurch',{'KWO_DisplayGlass':default,'KWQ_Plaster':default},[])
            boats=Component('KWO_OpalMarinaDocks',{'KWQ_Plaster':default},[])
            layer=Component('KWS_Frontages_Np001_Em003',{'KWQ_Glass':default},[])
            actors=SimpleNamespace(get_all_level_actors=lambda:[Actor(c) for c in (city,shop,boats,layer)])
            with patch.dict(sys.modules,{'unreal':u,'showcase_material_api':SimpleNamespace(checked=checked)}), \
                 patch.object(finishes,'_make_surfaces',return_value=mats), \
                 patch.object(finishes,'_roof_instances',return_value={'Roof_a':roof}):
                for repeat in range(2):
                    stats=finishes.install(actors,dest)
                    self.assertEqual((stats['city_tiles'],stats['slots'],stats['frontage_actors']),(1,5,1))
                    self.assertIs(city.get_material(1),roof)
                    self.assertIs(shop.get_material(0),default)
                    self.assertEqual(boats.override_materials,[])
                    finishes.restore(actors,dest)
                    self.assertEqual(city.override_materials,[None,old_roof,wood])
                    self.assertEqual(shop.component_tags,['existing artist tag'])
                    self.assertIs(shop.get_material(1),default)
                finishes.install(actors,dest)
                replacement=asset('/Game/UserEdited/StudioPaint')
                shop.set_material(1,replacement)
                finishes.restore(actors,dest)
                self.assertIs(shop.get_material(1),replacement)

    def test_real_catalog_includes_every_city_tile_and_only_registered_sheets(self):
        catalog=ROOT/'Art/KeyWestDetail/Exports/assets.json'
        index=ROOT/'Art/KeyWestHarbour/Exports/Roofs/index.json'
        if not catalog.is_file() or not index.is_file():
            self.skipTest('Generate the geographic editor assets to check their registry')
        roofs=json.loads(index.read_bytes())
        city={a['name']:a for a in json.loads(catalog.read_bytes())['assets'] if a['role']=='city_shell'}
        self.assertEqual(set(city),set(roofs['meshes']))
        self.assertEqual(len(city),321)
        for name,spec in city.items():
            self.assertEqual(finishes.source_tile(name),name)
            self.assertEqual(finishes.source_tile(name.replace('KWD_','KWQ_Filtered_')),name)
            self.assertIn('KWD_Roof',spec['materials'])
            self.assertIn('KWD_Wall',spec['materials'])
            self.assertEqual(roofs['tiles'][roofs['meshes'][name]][2],1536)


if __name__=='__main__':
    unittest.main()
