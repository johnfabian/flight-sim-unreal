# Key West International Airport scenery

Runway 09/27, 52 taxiway segments and three GA hangars follow the project's geographic scene. Two connected aprons, a transient aircraft stand and a furnished pilot lounge support the walking loop. The glazed concourse has eight individual jet bridges. The airport scales, roof construction, rooms, service vehicles, signs, parked aircraft and equipment placements are original approximations for this game.

## Coordinates and collision

Positions use the scene's north/east origin and metres. The west threshold is at (-990.9498, 327.7138), the east at (-975.4757, 1790.9384). The strip is 30.5 m wide. The playable pavement is a continuous triangulated surface at 2.14 m above the scene datum. The earlier geographic strip and its paint lie at 2.08 m and 2.105 m. The new paint has collision disabled.

The player parks at (-1173, 1390). The open lounge door at (-1194, 1370) is 2.7 m wide. Walk through the covered entry to find the briefing boards, check-in counter and seating. A parked light aircraft and apron equipment occupy separate areas of the ramp. The adjacent Concourse A models the terminal exterior and elevated boarding bridges. The airport's existing tower remains visible to the south.

A traveler walks along the lounge frontage. Two employees use short paths beside the concourse service doors. Their animation reuses three original Old Town outfits and the existing distance-culled pedestrian system. A clearance test checks the paths against the stand, lounge entrance, mapped buildings and modeled equipment.

## Geographic and artistic sources

- The runway, taxiways, concourse and hangar outlines come from the project's local OpenStreetMap snapshot. OpenStreetMap contributors retain attribution under ODbL 1.0. The acquisition manifest, attribution text and ODbL data copy are in `Art/KeyWest/Data`. [OpenStreetMap copyright and database license](https://www.openstreetmap.org/copyright)
- The Florida Keys & Key West tourism office documents the concourse's tall electrochromic glass walls and eight glass jet bridges. Those features informed the silhouettes, glazing and jet bridge layout. All game geometry and signs were authored for this project. [Concourse opening and architecture](https://media.visitfloridakeys.com/key-wests-new-airport-terminal-isnt-just-for-the-birds/)
- Rob Tuytel's **Aerial Asphalt 01** supplies the existing diffuse and normal maps. The airport shader remaps brightness, adds touchdown rubber and draws the concrete apron joints in world coordinates. [Aerial Asphalt 01](https://polyhaven.com/a/aerial_asphalt_01)
- Dimitrios Savva and Jenelle van Heerden's **Corrugated Iron** supplies subtle roof and siding variation. The prepared source manifest is in `Art/KeyWestDetail/Textures/CC0/manifest.json`. Both Poly Haven assets are CC0. [Corrugated Iron](https://polyhaven.com/a/corrugated_iron) · [Poly Haven license](https://polyhaven.com/license)
- The 1024 × 2048 signage atlas contains 24 original designs rendered with Pillow's bundled font. It is regenerated with the airport export. The right-hand column includes hold-position signs and gate IDs. The two rectangular apron outlines and lounge position were chosen for play.

## Authoring and checks

The Blender export uses the existing `Art/KeyWest/Data/scene.json` and the project's geographic Python environment with Shapely 2.1+ and Pillow. From the project root, run

```powershell
Tools/KeyWestPython/Scripts/python.exe Tests/keywest_airport.py -v
Tools/blender-4.5.15-windows-x64/blender.exe --background --factory-startup --python-exit-code 1 --python Art/KeyWestAirportExport.py
```

The export produces the editable `KeyWestAirport.blend`, eight FBX batches, the atlas and a catalog with geometry hashes. The structural tests check taxi continuity, runway and stand clearance, the route through the open doorway and source geometry overlaps. Old Town preparation runs `Scripts/create_keywest_airport.py` after the city is ready. The installer imports the models, saves mesh collision, and stores the same runway, taxiways and aprons on the `KeyWestAirfield` actor. Ordinary play loads the saved level.
