# AERONAUT — Key West Flight Showcase

An experimental Unreal Engine flight game around Key West and Stock Island: real geographic outlines, original Blender aircraft and scenery, a live cockpit, free flight and a guided tour.

Buildings and heights are inferred. The scenery remains a prototype with simplified architecture and materials.

![Actual Key West gameplay](docs/screenshots/keywest-overview.png)

## Land and walk at Key West International

In the Windows package built from the current source, open **LandAtKeyWest.cmd** for an assisted approach to runway 27, or **ParkAtKeyWest.cmd** to start at the GA stand. Land, brake, step out with **Xbox X / keyboard F**, walk into the pilot lounge, then board the same aircraft and take off. [Airport controls, scenery and Windows checks](docs/KEY_WEST_AIRPORT.md)

Press **D-pad Down** on Xbox or **H** on the keyboard to open or close the controls screen. Keyboard and mouse work with the controller disconnected. [View the in-game controls](docs/screenshots/key-west-controls.jpg)

## Visit Greene Street at sidewalk height

Open **VisitStreetLife.cmd** in the newly packaged Windows folder to see people walking through Old Town. Use Xbox D-pad Right or keyboard V to visit the Bahama shutters on Truman Avenue. [Street footage, comparison pictures and Windows instructions](docs/STREET_LIFE.md)

![Pedestrians on the Greene Street sidewalk in the Windows game](docs/screenshots/street-life-greene.jpg)

## Explore the neighborhoods

The current source build adds 258 modeled street fronts and new wall, window and roof finishes across the island. Open **VisitNeighborhoods.cmd** in the built Windows folder to start on Fleming Street. Use **V** or **Xbox D-pad Right** to visit the other neighborhoods. [Matched game screenshots, street references and build instructions](docs/KEY_WEST_STREETS.md)

![Earlier and updated Greene Street storefront in the game](docs/screenshots/november-streets-lower-duval.jpg)

## Old Town landmarks and pedestrians

The landmark edition introduced eleven individually modeled places and walking pedestrians on five downtown streets and the Mallory Square waterfront. Fly the existing approach, or press **V / Xbox D-pad Right** to visit the storefronts and landmarks up close. In the newly packaged Windows folder, **VisitKeyWest.cmd** starts at street level. [Locations, screenshots, controls and build instructions](docs/OLD_TOWN_PLACES.md)

![Walking pedestrians outside the Greene Street shops](docs/screenshots/places-greene-street.jpg)

## Old Town approach on main

Fly in over the Custom House toward Duval Street. The museum has a recessed gallery and a modeled porch roof, and the nearby courtyards have broad shade trees. In manual flight the Xbox right stick lets you look out the side window or orbit the plane. Click the stick to recenter. Small movements of the left stick give finer control over a shallow bank.

The latest Old Town edition builds from source on Windows using the published editor assets. After packaging, open `Builds/KeyWestOldTown/Windows/PlayKeyWest.cmd`. [Build instructions, matched screenshots and Xbox controls](docs/OLD_TOWN_APPROACH.md)

![Looking toward the Custom House from the Sandpiper at 16 seconds](docs/screenshots/old-town-museum-flight.jpg)

## Play the v0.2 Key West Detail preview on Windows

Unreal Engine, Blender and a compiler are unnecessary for the packaged game.

1. Open the [preview release](https://github.com/johnfabian/flight-sim-unreal/releases/tag/v0.2.0-preview).
2. Download **`Aeronaut-Windows-KeyWest-v0.2.0.zip`**.
3. Extract the complete ZIP into a writable folder.
4. Open its **`Windows`** folder and double-click **`PlayKeyWest.cmd`**.
5. Press **Enter** to fly, or **T** for the guided tour.

Keep the entire extracted folder together. The game starts in a 1280×720 window. `PlayKeyWestPerformance.cmd` selects a lighter preset. These launchers explicitly select the Key West detail map; the bare executable has a different default map.

If Windows reports a missing Microsoft C++ runtime, install the included `Engine\Extras\Redist\en-us\vc_redist.x64.exe`, then retry.

![Aircraft and airfield](docs/screenshots/keywest-aircraft.png)

## Controls in the v0.2 preview

| Keyboard / Xbox controller | Action |
| --- | --- |
| Enter / A | Start or resume flight |
| S / W | Pitch up / down |
| A / D | Bank |
| Q / E | Rudder |
| Shift / Ctrl | Increase / decrease power |
| T / View | Enter or leave the guided tour |
| C / Y | Change camera |
| P / Esc / Menu | Pause or resume |
| R | Return to the airborne briefing position |
| F2 | Show or hide the overlay |
| F4 | Switch Quality / Performance |
| Alt+F4 | Exit |

Click the game window to focus its controls. Windows play pauses when the game loses focus. Controller mappings are implemented; physical USB-controller operation was not independently retested for this release.

![Live cockpit](docs/screenshots/keywest-cockpit.png)

## What is included

- Key West and Stock Island coastline, streets, airfield and inferred buildings.
- Added building facades, fuller palms and sharper ground around Old Town and the airfield.
- Six boat types and **120 anchored fishing/recreational boats**.
- Original aircraft with chase, cockpit and wing cameras and live instruments.
- Assisted airborne flight and an approximately **5-minute-21-second guided tour**.
- Earlier geographic Key West, North Coast and original Pelagos maps in the prepared content.

Boats are decorative anchored vessels. Takeoff, landing and boat driving remain outside this prototype. Professional photorealism is unfinished.

![Building detail](docs/screenshots/keywest-building.png)

![Fishing boat](docs/screenshots/keywest-boat.png)

## Measured performance

The existing local game was tested on Windows with an Intel Core i9, 32 GB RAM and GTX 1650 4 GB.

| Preset | Internal rendering | Output | Result |
| --- | --- | --- | --- |
| Quality | 1280×720 | 1280×720 | 29.998 FPS average; 29.430 FPS slowest 1%; zero frames over 100 ms |
| Performance | 1088×612 | 1280×720 | Short visual and control checks |

Quality was measured with a 30 FPS cap over two complete tours after a 40-second warmup. This was an offscreen native test; window presentation and browser encoding were excluded. Results vary by computer. The public download retains the same game executable and cooked scene data; its unused vendor SDK credential setting was cleared during publication preparation. A fresh-machine runtime test of this archive has not been performed.

The project uses DirectX 11 and conventional meshes and shadows. Key West uses a movable sun and HDR ambient lighting, with Lumen, Nanite, ray tracing and baked global illumination disabled.

See [before/after views and limitations](docs/KEY_WEST_DETAIL.md) and the [publication scan](docs/PUBLICATION_SCAN.md).

## Open and edit the source project

The repository contains code, safe configuration, documentation and screenshots. Prepared Unreal content and editable art are available as **`Aeronaut-EditorAssets-v0.2.0.zip`** on the same release.

Requirements: **Windows**, **Unreal Engine 5.8** (tested with 5.8.4), **Visual Studio 2022 with C++ build tools**, and a **Windows SDK**.

```powershell
git clone https://github.com/johnfabian/flight-sim-unreal.git
Set-Location flight-sim-unreal

# Downloads, verifies and installs prepared Content and Art into this checkout.
.\Scripts\Install-ReleaseAssets.ps1 -Target Editor

.\Scripts\Unreal.ps1 -Action Build
.\Scripts\Unreal.ps1 -Action Editor -Map /Game/KeyWestDetail/KeyWestDetail
```

For a custom engine location, add `-EngineRoot 'D:\Epic Games\UE_5.8'` to the Unreal script commands. Opening the saved level does not require regenerating artwork. The first C++ build and shader compilation can take time.

To run the source project through the installed engine:

```powershell
.\Scripts\Unreal.ps1 -Action Play -Map /Game/KeyWestDetail/KeyWestDetail
```

The repository-root `PlayKeyWest.cmd` expects an installed Windows package. To install that package into the checkout, use `Install-ReleaseAssets.ps1 -Target Windows`, then run the launcher. The installation helper checks SHA256 and refuses to overwrite different existing files.

| Folder | Purpose |
| --- | --- |
| `Source/Aeronaut` | C++ flight simulation, aircraft, cameras and presentation |
| `Source/AeronautTools` | Editor support |
| `Scripts` | Build, art preparation, packaging and streaming tools |
| `Content` | Saved maps, Blueprints, meshes and materials from the editor-assets download |
| `Art` | Blender sources, FBX exports, textures, geographic data and generation scripts |
| `Tests` | Engine-independent flight tests; run `.\Scripts\Test.ps1` |
| `Streaming` | Local browser-streaming wrapper and dependency instructions |

## Blender and optional browser streaming

**Blender 4.5 LTS** is needed for modifying/regenerating models. Editable sources include `Art/KeyWestDetail/KeyWestDetail.blend`, `Art/KeyWestDetail/Ground/KeyWestGround.blend` and `Art/AeronautCoast.blend` in the editor-assets download.

Development tools and engine installations are not redistributed. See [authoring notes](docs/AUTHORING.md) before using generation actions, which can overwrite generated artwork.

Local browser streaming requires the source/editor setup, Node and the pinned dependency in [Streaming/DEPENDENCIES.md](Streaming/DEPENDENCIES.md). Run `BrowserKeyWest.cmd`, then `StopStreaming.cmd` when finished. Listeners bind to localhost. This streams from your Windows computer; no cloud or native Xbox deployment is included.

## Sources and attribution

- Geographic data: [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), with raw and derived geographic data under ODbL.
- Aerial imagery: public-domain USGS/USDA NAIP, acquired January 16, 2023.
- Supplemental textures: [Poly Haven, CC0](https://polyhaven.com/license).
- Aircraft, buildings, vegetation and boats: original Blender geometry.

Downloads retain source records and texture provenance. See [third-party notices](THIRD_PARTY_NOTICES.md), [art notes](Art/README.md), and [geographic data notes](Art/KeyWest/README_DATA.md). Unreal Engine use remains subject to Epic's terms. No project-wide open-source license has been selected for the original project files.

Native Xbox, Mac and cloud builds remain future work.
