# Visiting historic Key West

Open `Builds/KeyWestOldTown/Windows/PlayKeyWest.cmd` to fly. Open `VisitKeyWest.cmd` in the same folder to start in front of the shops on Greene Street. These launchers use the same local Windows game.

| While playing | What happens |
| --- | --- |
| V or Xbox D-pad Right | Visit the first place or advance to the next one |
| Xbox D-pad Left | Visit the previous place |
| C, Y, B or Backspace from a place | Return to the aircraft and resume the previous flight |
| F2 | Hide or restore the overlay |
| T or Xbox View from the aircraft | Fly the 30-second Old Town approach |
| Enter or Xbox A during the approach | Take control of the aircraft |

The landmark cameras hold the aircraft in place. Pedestrians continue walking, so you can spend time outside a storefront or on the waterfront. The town has 62 walkers. Each follows an individual route, turns at the ends, and walks at its own pace. The routes follow five downtown streets and the paved footpaths around Mallory Square.

[Watch the pedestrians on Greene Street in the Windows game](screenshots/places-greene-street.mp4)

## What to look for

| Area | Places and details |
| --- | --- |
| Mallory Square | Key West Aquarium's curved parapet and open entry gates, the Shipwreck Treasure Museum's timber lookout and stairs, and the old Naval Storehouse's arched bays, rooflights and cupola |
| Greene, Duval and Fitzpatrick | The Baklava's awnings, the open counter at Amigos Tortilla Bar, the narrow recess of Smallest Bar, and Kino Sandals' covered showroom |
| Whitehead and Duval | Audubon House's stacked galleries and tropical garden, the Oldest House's front porch and fenced garden, and the asymmetric towers and stained-glass window at St. Paul's Episcopal Church |
| Truman Annex | Truman Little White House's porticos, white louvered galleries, cross gables and sun deck |

![Greene Street in the earlier and updated game](screenshots/places-greene-comparison.jpg)

![The two towers and stained-glass facade of St. Paul's](screenshots/places-st-pauls.jpg)

![Audubon House before and after the garden pass](screenshots/places-audubon-comparison.jpg)

![The Shipwreck Museum lookout in the packaged game](screenshots/places-shipwreck.jpg)

## Art and geography

The buildings and people are original Blender models. The artists used mapped footprints and public records to place the architecture. Roof heights, small facade details, colors, planting and walking routes are interpretations. The landmark edition concentrates detail around the named places. The neighborhood edition adds 258 detailed street fronts and updated building finishes across the island. [Neighborhood views and sources](KEY_WEST_STREETS.md)

The two historic homes use historic building surveys. The parcel and garden references informed the garden boundaries, brick paths, tropical beds and fences. [Audubon House survey](https://www.loc.gov/item/fl0137/) · [Oldest House survey](https://www.loc.gov/item/fl0153/) · [Audubon gardens](https://audubonhouse.org/about/gardens/) · [Oldest House garden](https://www.oirf.org/tom-majors-garden)

The church, presidential residence and port buildings use architectural and operator references. Source links for the shops are also saved in the exported art catalog. [St. Paul's](https://www.fundforsacredplaces.org/participants/st-pauls-episcopal-church-of-key-west/) · [Truman Little White House](https://www.trumanlittlewhitehouse.org/key-west/florida-white-house-restoration-1) · [Naval Storehouse survey](https://npgallery.nps.gov/NRHP/GetAsset/NRHP/73000590_text) · [Aquarium history](https://www.keywestaquarium.com/aquarium-history) · [Shipwreck Museum](https://www.keywestshipwreck.com/)

## Build and verification

On November 29, 2026 the plugged-in GTX 1650 laptop ran two uninterrupted approaches at native 1280×720 on Quality. After a 100-second warmup, the game averaged **29.998 FPS** with the 30 FPS cap. The 1% low was **28.292 FPS**, the 95th-percentile frame took **33.834 ms**, and zero frames exceeded 100 ms. The system GPU monitor peaked at 703 MiB during this run.

The standalone game passed 27 scene, collision and flight checks. The automated Xbox test exercised the landmark viewer, including returning to a running tour and restoring a paused cockpit view. The game rendered 19 inspection shots. Review caught a gray fallback material on the walkers and a mirrored Aquarium sign, both corrected in this build. Close to the ground, aerial texture is still blurry in parts of town and vegetation has simple silhouettes.

Use the existing public Windows build instructions for a clean checkout. For an up-to-date development copy with the earlier waterfront assets installed, regenerate, prepare and package the Old Town edition. Normal play loads the saved map and its cooked models. [Windows build instructions](OLD_TOWN_APPROACH.md#build-old-town-from-a-public-checkout-on-windows)

```powershell
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Generate
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Prepare
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Package
.\Builds\KeyWestOldTown\Windows\VisitKeyWest.cmd
```
