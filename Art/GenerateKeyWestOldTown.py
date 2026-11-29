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


def generate():
    pilot = '--old-town-corner' in sys.argv
    blocks_only = '--old-town-blocks-only' in sys.argv
    scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
    previous = json.loads((ROOT/'Art/KeyWestWaterfront/Exports/assets.json').read_bytes())
    materials = {**previous['materials'],**buildings.MATERIALS,**street.MATERIALS}
    selected = buildings.PILOT_IDS if pilot else buildings.SELECTED_IDS

    def build(export):
        architecture = buildings.make_buildings(scene,Batch,export,feature_ids=selected)
        shells = waterfront.filtered_shells(scene,Batch,export,additional_ids=selected)
        overlays = waterfront.filtered_overlays(scene,Batch,export,additional_ids=selected)
        grounds = street.build(scene,Batch,export) if not pilot else {'foliage':[]}
        landmark = museum.build(scene,Batch,export) if not pilot else {}
        dock_data = {}
        if not (pilot or blocks_only):
            import KeyWestOldTownDocks as docks
            dock_data = docks.build(scene,Batch,export)
        return dict(buildings=architecture,museum=landmark,street=grounds,pilot=pilot,blocks_only=blocks_only,docks=dock_data,filtered_tiles=shells,
                    removed_overlay_faces=overlays)

    out = ROOT/'Art/KeyWestOldTown/Exports'
    count = export_scene(out,materials,'KeyWestOldTown.blend',build,prepare_export_mesh)
    print('AERONAUT_OLDTOWN_ART_READY',count)


if __name__=='__main__':
    generate()
