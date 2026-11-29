# Key West pedestrian anatomy

The walking figures combine reduced MakeHuman heads and hands with original hair, eyes, hats and footwear. Two outfits use adapted CC0 garments and the other two use original clothing. Each outfit uses the same six animation pivots. The four walkers share a 1024 × 1024 skin-color atlas. The atlas contains only the regions mapped to the head and hands, with padding for texture filtering. Geometry, UVs and the texture are included in the project so ordinary builds and gameplay work offline.

## Source credits

**MakeHuman hm08 base mesh**, MakeHuman Team. The source header credits Data Collection AB, Joel Palmius and Jonas Hauquier. The MakeHuman project dedicated the base mesh and its core asset pack to **CC0 1.0 Universal**. Only asset data was adapted. [Pinned original OBJ](https://raw.githubusercontent.com/makehumancommunity/makehuman/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj) · [Project license](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.md) · [CC0 dedication](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md)

**Four skin albedos**, MakeHuman Team. The asset pack's manifest lists each skin under the creator name `makehuman_system` and the CC0 license. [Asset and license listing](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [Original core asset archive](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip)

| Original download or archive entry | SHA-256 |
| --- | --- |
| `base.obj` | `8e761e6624b8f54536409135d1636da63b32486a90d4897f84e121d144f6fb4c` |
| `skins/young_caucasian_female2/young_lightskinned_female_diffuse2.png` | `8d1fb3ceedf142fad32a3504eca1feb4539aecca6de66acde1514b9a61fc7ba0` |
| `skins/young_african_male/young_darkskinned_male_diffuse.png` | `e3f0dbb634e4c68561338f0087f7a122444e84ec56df102212f1222aa12e4d50` |
| `skins/middleage_caucasian_female/middleage_lightskinned_female_diffuse.png` | `bcb9c2c8ace23880bc4407602a249abbcf4608b6ba0894e423b031913012a363` |
| `skins/middleage_african_male/middleage_darkskinned_male_diffuse.png` | `ced478cfdd2b86391f0f92a4408b287ad70adb0dd0e9271ba606d0b028b47c6b` |

## Rebuilding the adapted assets

To recreate the checked-in intermediates, place the five source files together in `artifacts/people-art`, keeping their original filenames. From the root of the source checkout, run the following with Blender 4.5.15 and Python with Pillow.

```powershell
.\Tools\blender-4.5.15-windows-x64\blender.exe --background --factory-startup --python-exit-code 1 --python Art/KeyWestPeople/PrepareAnatomy.py -- --mesh artifacts/people-art
.\Tools\KeyWestPython\Scripts\python.exe Art/KeyWestPeople/PrepareAnatomy.py --atlas artifacts/people-art
```

The first step selects the head and one hand from the source body, aligns them to the walker joint frames, decimates the mesh with its UVs and quantizes the result. The second resamples the four diffuse maps and masks unused regions. The normal Old Town art generation then assembles the outfits, binds the atlas and exports each movable part.

## Fitted summer clothing

Coral wears a dyed cotton shirt and denim shorts derived from MakeHuman's `female_casualsuit02`. Harbor's white cotton shirt and short denim overalls derive from `male_worksuit01`. Both sets come from the same CC0 system asset archive credited above. The source OBJ, fitting and material headers record the September 2020 CC0 dedication by Data Collection AB, Joel Palmius and Jonas Hauquier. Both assets are listed under the MakeHuman system account. [Official archive inventory](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [CC0 source archive](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip)

The archive folders are `clothes/female_casualsuit02/` and `clothes/male_worksuit01/`. The following hashes identify each complete original input used by the offline fitting pipeline.

| Original file | SHA-256 |
| --- | --- |
| `female_casualsuit02.obj` | `569ce1a79f61c1a213fd813d14da656863e6832badaa41225543fcba93bbe1ce` |
| `female_casualsuit02.mhclo` | `dbbce782dcb95f2dc9d9b70fe66629c9a177fe0a8d14fd546961ed01eeb556c8` |
| `female_casualsuit02_diffuse.png` | `23bd3c8e4df3993fe3bdb849daba7a4dd0476f3a28fd8402cd28abbb26666f49` |
| `female_casualsuit02_normal.png` | `37143dabd78647ca37689f0b65d969c958a962d728dffd94e60c9beacf76a3df` |
| `female_casualsuit02_ao.png` | `8605b461e6179447908906352f7678bef914d7c48bbdbe2cf92af1791416ada4` |
| `male_worksuit01.obj` | `d8ef4bf71aa6bd386958921c17e0eed263ef63abc8b50a2c8be6d482f6e1d3f7` |
| `male_worksuit01.mhclo` | `77561689f0e9eb13537f67e0582ce4e8b93fc7291ea87f57fd86b38b9114d4e1` |
| `male_worksuit01_diffuse.png` | `4b59b50f7a8a0325c33e86e29f160f59b2385a6f413fccc88287a1c951c39901` |
| `male_worksuit01_normal.png` | `53f51fd31ec6760c26d377b250bfcdde84be46953f4c72821892b76d13055073` |
| `male_worksuit01_ao.png` | `1ed5f23c5efab316b98a295e1be7905009e61603657577eb922b4d1c99c46810` |

To regenerate the fitted geometry, place these ten files together in `artifacts/people-art/wardrobe`. The two original skin images and base OBJ used above must also be present in `artifacts/people-art`. Run these steps in order.

```powershell
.\Tools\KeyWestPython\Scripts\python.exe Art/KeyWestPeople/PrepareWardrobe.py artifacts/people-art
.\Tools\blender-4.5.15-windows-x64\blender.exe --background --factory-startup --python-exit-code 1 --python Art/KeyWestPeople/ReduceWardrobe.py
```

The clothing fitter applies each source garment's MakeHuman barycentric vertex mapping, places the fitted mesh on the walking rig, and preserves its UVs. It recolors the boardwalk jersey and removes its chest logo, crops and cuffs the dockhand's denim, combines a restrained amount of the original occlusion with the albedo, and prepares 1024-pixel albedo and tangent-space normal maps. The second step reduces the fitted geometry while keeping the fabric and exposed-skin sections distinct. The checked-in derivatives allow the normal Blender export and game build to run offline.
