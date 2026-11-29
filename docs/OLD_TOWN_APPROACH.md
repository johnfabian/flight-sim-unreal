# Flying the Old Town approach

The 30-second guided flight comes in from Mallory Square. At first the pilot looks toward the red-brick Custom House. Between 13 and 19 seconds the view eases toward the two Old Town blocks on the way to Duval Street. Press **View** or **T** to try the approach. Press **A** or **Enter** to take the controls at the current position.

## Implementation plan

1. Keep the flight path, sun, lens positions and 720p Quality preset available for comparison. Model the museum on its mapped footprint in Blender, with a recessed gallery, separate porch roof and a roofline identifiable from the air.
2. Use the existing aerial imagery to place broad shade trees in suitable yards around the museum and along the two-block approach. Check modeled crown sizes against buildings, roads, water and existing trees. Export these as instances of the existing tree meshes.
3. Give manual pilots independent right-stick look in the cockpit and chase cameras. A right-stick click recenters. Soften small pitch and bank inputs on the left stick and retain the full response at its limits.
4. Build the saved map and Windows package. Inspect matched engine renders of the museum and nearby streets, replay the Xbox inputs through the game viewport, and time two complete tours at native 720p.

## Flying with an Xbox controller

Use the **left stick** to pitch and bank. Hold a shallow bank, then use the **right stick** to look through the cockpit side window or orbit the aircraft in chase view. Release the stick to hold that framing. Click the **right stick** to center it. **Y** changes cameras, **RT / LT** adjust power, **LB / RB** operate the rudder and **Menu** pauses. **H** on the keyboard shows controller detection.

The museum follows the mapped footprint and uses the Historic American Buildings Survey as a visual reference. The canopy placement is an interpretation of the January 2023 aerial imagery. [Library of Congress survey](https://tile.loc.gov/storage-services/master/pnp/habshaer/fl/fl0100/fl0139/data/fl0139data.pdf)

## What changed in the game

The Custom House now has a separate sloping gallery roof, four dormers and three chimney stacks. The 26 arched bays wrap a gallery recessed 2.65 metres. Seven new tree crowns sit around the museum and Front Street. Another 54 are spread along the Whitehead, Greene and Duval approach. The original flight path still covers 1.24 km.

These screenshots use the same camera positions and lenses. The left side shows the earlier Waterfront edition and the right side shows the rebuilt Old Town game. Look at the change in the roof silhouette and at the band of shade between the porch and the upper floor.

![Custom House roof from the harbor, before and after](screenshots/old-town-museum-roof.jpg)

![Depth of the Custom House porch, before and after](screenshots/old-town-museum-porch.jpg)

The new crowns are concentrated in yards that had room for a mature tree. They show up behind the museum and along the wider harbor approach. The tight views of the existing Whitehead and Duval storefronts look much as they did before this pass.

At 20.27 seconds, look through the side window toward the courtyard in the center of the frame. The earlier frame comes from the November 17 cockpit video with the preceding aircraft. The camera position, direction and field of view match.

![Broadleaf trees beside the Greene Street intersection from the cockpit](screenshots/old-town-museum-canopy.jpg)

The cockpit recording follows the same path you can fly with **T**. It contains 450 frames captured in the Windows game at 15 frames per second. [Watch the 30-second cockpit approach](screenshots/old-town-museum-flight.mp4)

## Windows verification

On November 29, 2026, the packaged game flew two uninterrupted 30-second tours after a 45-second warmup. The GTX 1650 ran Quality at a measured internal and output resolution of 1280 × 720 with a 30 FPS cap.

| Packaged tour | Average FPS | 1% low FPS | 95th-percentile frame | Frames over 100 ms |
| --- | ---: | ---: | ---: | ---: |
| Previous Sandpiper build | 30.000 | 29.322 | 33.521 ms | 0 |
| Updated approach | 29.996 | 28.923 | 33.701 ms | 0 |

The updated run rendered 1,800 measured frames offscreen. All 20 flight and collision checks passed, including the museum roof and tour clearance. The packaged viewport automation passed Xbox pitch, bank, throttle, cockpit look, chase orbit, recentering and tour takeover using synthesized gamepad input. Physical stick feel still needs a pilot's judgment.

## Build Old Town from a public checkout on Windows

Start from the published v0.2 editor assets. They contain the Key West Detail map, aerial tiles, source vectors and materials. The commands below create the harbor, waterfront and Old Town editions in dependency order. Use Windows with Unreal Engine 5.8, Visual Studio C++ build tools and Blender 4.5.15 LTS. The Blender executable goes at `Tools/blender-4.5.15-windows-x64/blender.exe`.

```powershell
.\Scripts\Install-ReleaseAssets.ps1 -Target Editor
py -3.11 -m venv Tools/KeyWestPython
.\Tools\KeyWestPython\Scripts\python.exe -m pip install numpy==2.4.6 Pillow==13.0.0 shapely==2.2.0 rasterio==1.4.4 pyproj==3.7.2
.\Scripts\KeyWestHarbour.ps1 -Action Generate
.\Scripts\KeyWestHarbour.ps1 -Action Prepare
.\Scripts\KeyWestHarbour.ps1 -Waterfront -Action Generate
.\Scripts\KeyWestHarbour.ps1 -Waterfront -Action Prepare
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Generate
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Prepare
.\Scripts\KeyWestHarbour.ps1 -OldTown -Action Package
.\Builds\KeyWestOldTown\Windows\PlayKeyWest.cmd
```

The finished Windows folder contains the game and its controls guide. Subsequent launches use the saved map. On an existing Old Town development checkout, changes to the museum or its surroundings only require the three Old Town build steps.
