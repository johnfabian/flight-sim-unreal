# Key West neighborhood streets

Open **VisitNeighborhoods.cmd** in the packaged Windows folder for the view from Fleming Street. Press **V** or **Xbox D-pad Right** to move to the next street, **D-pad Left** for the previous street, and **C** or **Y** to return to your aircraft. **F2** hides the overlay. **PlayKeyWest.cmd** starts in the air.

## Matched street views

Each pair uses the same camera position, lens and time of day. The earlier scene is on the left and the updated Windows game is on the right. [See all ten comparisons together](screenshots/november-streets-all-ten.jpg)

![A blank Greene Street wall becomes a storefront with striped canvas and stocked display windows](screenshots/november-streets-lower-duval.jpg)

![Raised porch and shaded entry on Petronia Street in Bahama Village](screenshots/november-streets-bahama-village.jpg)

| Old Town | New Town and Stock Island |
| --- | --- |
| [Caroline Street lodging gallery](screenshots/november-streets-caroline-street.jpg) | [Flagler Avenue bungalow](screenshots/november-streets-flagler-avenue.jpg) |
| [Fleming and Margaret](screenshots/november-streets-fleming-street.jpg) | [North Roosevelt shopping arcade](screenshots/november-streets-north-roosevelt.jpg) |
| [Duval at Fleming](screenshots/november-streets-duval-at-fleming.jpg) | [Duck Avenue](screenshots/november-streets-duck-avenue.jpg) |
| [White Street](screenshots/november-streets-white-street.jpg) | [Maloney Avenue service bays](screenshots/november-streets-stock-island.jpg) |

## What changed on the island

The map contains 12,270 mapped building footprints. The city building tiles now use directional clapboard, painted stucco, windows with sash and reflected light, and weathered roof finishes. The roof sheets retain color from the registered aerial imagery, so individual roofs keep their geographic variation from the air.

The street pass adds original Blender frontage geometry to 258 buildings across Lower Duval, Caroline Street, Fleming Street, Bahama Village, Duval at Fleming, White Street, Flagler Avenue, North Roosevelt, Duck Avenue and Stock Island. The ten neighborhood views sit alongside the earlier landmark views.

Across 176 residential fronts, the entrance and window spacing follow the width of the house. Porch forms include shorter offset galleries, gabled stoops and full-width verandas. Double galleries and eyebrow houses appear where the roof and footprint proportions allow them. The available depth depends on the neighbors, the street and the walking routes.

All 75 retail frontages have stocked display bays. Look through the glazing for camp shirts on rails, pottery on shelves or broad-brimmed hats on stands. Hotels and service buildings have separate balconies and roll-up doors. The ten gallery stops show examples of eight architectural types, from the lodging galleries on Caroline Street to the service bays on Stock Island.

## Street references

The city's architectural guide and survey photos of Duncan Street, Griffin Lane and Ashe Street informed porch depth, post spacing, gable shapes and the relationship between the porch floor and sidewalk. The Frances Street application supplied more recent residential street photographs. [Key West Historic Architectural Review Commission guidelines](https://cityofkeywest-fl.gov/DocumentCenter/View/1551/HARC-Guidelines-PDF) · [Bishop House historic structure report, page 95](https://www.floridabuilding.org/fbc/commission/FBC_1023/Acc_Adv_Council/637/637_1_ADDITION_DOC_Bishop-House-HSR-2020-0403-Part-1.pdf#page=95) · [Frances Street photographic record](https://keywest.legistar.com/View.ashx?GUID=624C337A-075B-4EF7-9278-C385493D833B&ID=13780681&M=F)

The Sunshine Club on Petronia Street and the Searstown property photographs show how the scale and shade of an Old Town storefront differ from a North Roosevelt shopping arcade. Library of Congress photographs informed material, sash and roof treatment. The photographs served as design references. All added geometry and shader patterns are original. [Petronia Street storefront](https://www.keywestsunshineclub.com/) · [Searstown property photographs](https://transformcoproperties.com/wp-content/uploads/2020/08/searstown-brochure-a.pdf) · [Key West street photograph](https://loc.gov/pictures/resource/cph.3b38945/) · [Naval Storehouse survey](https://www.loc.gov/item/fl0148/)

The map uses OpenStreetMap footprints and existing USGS/USDA aerial imagery. Most individual street elevations, colors and heights are inferred. Detail is concentrated along the ten streets, and other buildings retain simpler geometry.

## Build locally

Use the existing Windows checkout instructions to install the source data and prepare the earlier map layers. For an existing Old Town development copy, run the following commands from the project folder. The Windows game loads the saved level at startup. [Windows checkout instructions](OLD_TOWN_APPROACH.md#build-old-town-from-a-public-checkout-on-windows)

```powershell
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Generate
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Prepare
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Package
.\Builds\KeyWestOldTown\Windows\VisitNeighborhoods.cmd
```

## Windows verification

On November 29, 2026 the plugged-in GTX 1650 laptop ran the standalone Windows game at native 1280×720 on Quality, capped at 30 FPS. After a 150-second warmup, two uninterrupted flights averaged **30.00 FPS**. The 1% low was **27.94 FPS**, the 95th-percentile frame took 34.52 ms and 0 frames exceeded 100 ms. Peak GPU memory in use across the system was 720 MiB. The offscreen run excludes window presentation and streaming.

The package passed 27 scene and flight checks, and all 62 pedestrians loaded. The ten neighborhood comparisons have matching recorded camera positions and directions. The warmup also rendered the nineteen previously configured inspection views. An automated gamepad test exercised the flight and gallery controls. The neighborhood shortcut opened on Fleming Street.

At street height, nearby yards and verges still show soft aerial imagery. Some side walls have few openings, and the storefront glazing uses display models in front of an opaque backing.
