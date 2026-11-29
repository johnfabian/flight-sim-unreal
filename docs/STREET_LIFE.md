# Key West at sidewalk height

Open **VisitStreetLife.cmd** in the packaged Windows folder to stand on Greene Street and watch pedestrians pass the shops. Press Xbox D-pad Right or keyboard V once to see the Bahama shutters and garden walk on Truman Avenue. There are 25 places to visit. F2 hides the labels. Press Y on the controller or C on the keyboard to return to the aircraft. **VisitNeighborhoods.cmd** starts on Fleming Street and **PlayKeyWest.cmd** starts in flight.

The six-second clip follows a pedestrian past the bakery. It was captured from the packaged Windows game at 1280 × 720. [Watch the Greene Street footage](screenshots/street-life-walk.mp4)

![Walking past the bakery on Greene Street](screenshots/street-life-greene.jpg)

## People

The 62 pedestrians share four outfits. Look for the faded denim overalls and the red jersey with denim shorts next to the Greene Street curb. The two garments have fitted geometry, pockets, seams and 1024-pixel fabric and normal maps. All four looks share a separate 1024-pixel face and hand atlas. Their feet roll from heel to toe and stay planted as their weight shifts. Fifteen walkers occasionally pause and glance along the street before turning. [Model credits and rebuild instructions](../Art/KeyWestPeople/README.md)

![Blender fitting comparison of the cotton jersey, denim shorts and overalls](screenshots/street-life-wardrobe.jpg)

## Buildings

The ten featured neighborhoods have 383 detailed side elevations. Windows sit inside their frames, some top-hinged Bahama shutters cast shade over the glass, and downpipes run to ground level. The lot geometry adds entrance paths, planted beds and forecourts where the space between the building, sidewalk and adjacent lots permits them. The historic city's design guide informed the shutter construction. The individual arrangements and colors are interpretations. [Key West architectural guidelines](https://www.cityofkeywest-fl.gov/DocumentCenter/View/1551/HARC-Guidelines-PDF)

Seventy-seven porches have slatted rockers or garden chairs. The Truman Avenue house has two angled rockers with a potted plant between them. A local home-tour photograph informed the arrangement. [Key West home-tour photography](https://www.opalcollection.com/blog/key-west-historic-homes-tours/)

![Truman Avenue porch with slatted rockers and top-hinged shutters](screenshots/street-life-truman.jpg)

The 75 retail frontages have 176 windows onto two photographic interiors. Shelves shift behind the window frames as the camera moves, with modeled goods in the foreground. Seventy-three shops carry painted signs describing the goods on display. The designs and shop names are illustrative. The panoramas depict sample shops outside Key West. The Greene Street landmark shops retain individually built interiors. The bakery has a glazed brass display case and trays of layered pastries. [Decor Shop](https://polyhaven.com/a/decor_shop) · [Witsand Woolshop](https://polyhaven.com/a/witsand_woolshop) · [Asset credits and processing](../Art/StreetLife/retail_rooms.json)

![Earlier and updated residential and retail buildings photographed from matching cameras](screenshots/street-life-buildings.jpg)

## Build on Windows

For a fresh checkout, follow the asset installation and preparation steps through the Old Town edition. The new face and interior textures ship in source. An existing Old Town checkout can rebuild from these commands. [Windows setup](OLD_TOWN_APPROACH.md#build-old-town-from-a-public-checkout-on-windows)

```powershell
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Generate
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Prepare
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Package
.\Builds\KeyWestOldTown\Windows\VisitStreetLife.cmd
```

## Measured Windows performance

On November 29, 2026, the plugged-in NVIDIA GeForce GTX 1650 laptop ran the standalone Windows game on **Quality** at native **1280x720** with a 30 FPS cap. After a 160-second warmup, two uninterrupted 30-second tours averaged **29.99 FPS**. The 1% low was **27.64 FPS**, the 95th-percentile frame took 34.05 ms, and 0 frames exceeded 100 ms. Peak GPU memory in use across the system was 751 MiB. Offscreen capture excludes monitor presentation.

The game rendered 31 inspection views and passed 27 scene and flight checks. The Xbox input automation passed, and the packaged street shortcut opened on stop 24 of 25. Eleven comparison cameras retained the same positions and directions. [Before and after across ten neighborhoods](screenshots/street-life-neighborhoods.jpg)

At close range, the four character designs recur and their elbow and knee joints are visible. Side streets outside the detailed blocks have simpler buildings and ground surfaces.
