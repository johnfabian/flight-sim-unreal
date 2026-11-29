"""Export the new Old Town architecture, grounds and edited neighboring mesh tiles."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestHarbour import Batch,export_scene
from GenerateKeyWestWaterfront import prepare_export_mesh
import KeyWestWaterfrontBlock as waterfront
import KeyWestOldTownBuildings as buildings
import KeyWestOldTownStreet as street
import KeyWestOldTownMuseum as museum
import KeyWestHistoricHouses as houses
import KeyWestChurch as church
import KeyWestTrumanHouse as truman
import KeyWestPortPlaces as port
import KeyWestPedestrians as people
import KeyWestStreetFrontages as streets
import KeyWestCommercialStreets as shops


def generate():
    pilot = '--old-town-corner' in sys.argv
    blocks_only = '--old-town-blocks-only' in sys.argv
    scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
    previous = json.loads((ROOT/'Art/KeyWestWaterfront/Exports/assets.json').read_bytes())
    materials = {**previous['materials'],**buildings.MATERIALS,**street.MATERIALS,**people.MATERIALS,**shops.MATERIALS}
    selected = buildings.PILOT_IDS if pilot else buildings.SELECTED_IDS

    def build(export):
        architecture = buildings.make_buildings(scene,Batch,export,feature_ids=selected)
        grounds = street.build(scene,Batch,export) if not pilot else {'foliage':[]}
        historic_sites=(houses,church,truman) if not pilot else ()
        house_models = houses.build(scene,Batch,export,existing_foliage=grounds['foliage']) if not pilot else []
        if not pilot:
            house_models.extend(church.build(scene,Batch,export))
            house_models.extend(truman.build(scene,Batch,export))
        port_models = port.build(scene,Batch,export) if not pilot else []
        crowd_models = people.build(Batch,export) if not pilot else {}
        removed = set(selected).union(*(site.SELECTED_IDS for site in historic_sites))
        neighborhoods=streets.build(scene,grounds,Batch,export) if not pilot else dict(frontages=[],views=[])
        shells = waterfront.filtered_shells(scene,Batch,export,additional_ids=removed)
        overlays = waterfront.filtered_overlays(scene,Batch,export,additional_ids=removed,frontages=neighborhoods['frontages'])
        landmark = museum.build(scene,Batch,export) if not pilot else {}
        dock_data = {}
        if not (pilot or blocks_only):
            import KeyWestOldTownDocks as docks
            dock_data = docks.build(scene,Batch,export)
        return dict(buildings=architecture,houses=house_models,port=port_models,crowd_models=crowd_models,museum=landmark,street=grounds,neighborhoods=neighborhoods,pilot=pilot,blocks_only=blocks_only,docks=dock_data,filtered_tiles=shells,
                    removed_overlay_faces=overlays)

    out = ROOT/'Art/KeyWestOldTown/Exports'
    count = export_scene(out,materials,'KeyWestOldTown.blend',build,prepare_export_mesh)
    print('AERONAUT_OLDTOWN_ART_READY',count)


if __name__=='__main__':
    generate()
