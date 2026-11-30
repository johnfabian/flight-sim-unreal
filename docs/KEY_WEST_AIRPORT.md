# Land and walk at Key West International

Open **LandAtKeyWest.cmd** for a short final to runway 27. Leave the sticks centered to let the aircraft fly the approach and flare. Hold **Xbox B** or **Space** after the wheels touch down. **ParkAtKeyWest.cmd** starts at the general aviation stand if you want to step outside immediately. Both shortcuts use the same Old Town map as ordinary free flight.

| Action | Xbox controller | Keyboard and mouse |
| --- | --- | --- |
| Show or hide all controls | D-pad Down | H |
| Restart on final to runway 27 | D-pad Up while in the aircraft | F6 |
| Add or reduce power | RT / LT | Shift / Ctrl |
| Steer on the ground | Left stick sideways or LB / RB | A / D or Q / E |
| Hold wheel brakes | B | Space |
| Step out when stopped or board at a cabin door | X | F |
| Walk and look | Left stick and right stick | WASD and mouse |
| Return beside your parked plane while on foot | View | R |
| Pause | Menu | P or Esc |
| Rotate for takeoff | Pull the left stick back | Hold S |

On arrival, follow the yellow taxi markings through A3 to the apron south of the runway. The ground HUD shows the aircraft and the GA stand on a north-up diagram. Stop, step outside and follow the marked walkway to the open pilot lounge. You can walk inside and back to the plane. The aircraft stays where you leave it.

The GA stand faces the lounge. For departure, add a little power and make a slow left U-turn into the open apron. Follow the yellow line back to A3, then turn left onto runway 27. Line up, add full power and pull back as the speed passes **74 knots**. Both ends of the runway support landings and departures. Excessive descent speed, landing across the runway and striking an obstacle can end the flight.

## Airport scenery

The airport uses a mapped runway, taxiways and building footprints. The glass-fronted Concourse A, boarding bridges, GA hangars, taxi signs, ramp equipment and parked aircraft are original Blender models. The walk-in lounge and the parking layout are interpretations for gameplay. The passenger concourse can be viewed from the apron. [Airport terminal maps](https://eyw.com/airport-terminal-maps) · [Concourse glazing reference](https://eyw.com/article-detail/post_detail/Concourse-A-Glass)

A traveler walks past the lounge and two workers move along the terminal service doors. The same saved scenery supports flying, taxiing and walking. [Art sources and modeling notes](../Art/KeyWestAirport/README.md)

![The parked aircraft seen from the apron](screenshots/eyw-apron-aircraft.jpg)

![Concourse A and its boarding bridges from the apron](screenshots/eyw-concourse.jpg)

![The open doorway to the furnished pilot lounge](screenshots/eyw-pilots-lounge.jpg)

[Runway 27 on final](screenshots/eyw-runway-27-final.jpg) · [Climbing out after reboarding](screenshots/eyw-key-west-departure.jpg)

## Build and check

Follow the Old Town build instructions for the geographic sources, Blender environment and prepared Unreal content. The Old Town **Generate**, **Prepare** and **Package** actions also build and install the airport. The generated airport model is editable at `Art/KeyWestAirport/KeyWestAirport.blend`. [Old Town build instructions](OLD_TOWN_APPROACH.md)

Run the following from the repository root after packaging. The packaged checks run offscreen and save reports under `artifacts/airport-loop`.

```powershell
.\Scripts\Test.ps1
.\Scripts\TestKeyWestAirport.ps1
.\Scripts\TestKeyWestAirport.ps1 -Suite Xbox
.\Scripts\MeasureKeyWestAirport.ps1
```

### Windows results

The packaged Development game ran on a plugged-in GTX 1650 laptop using DirectX 11, the Quality preset, native 1280 × 720 and a 30 FPS cap.

| Scenario | Measured time | Mean FPS | 99th-percentile frame time |
| --- | ---: | ---: | ---: |
| Landing, braking, leaving and reboarding the plane, then taking off | 36.57 s | 29.86 | 35.23 ms |
| Parked at the GA stand, chase camera, after warmup | 60.00 s | 30.00 | 35.18 ms |

At the stand, all 1,800 measured frames finished within 50 ms and the game logged zero texture-pool warnings. The four airport scenarios passed, including an Xbox-input arrival and taxi through A3 to GA parking, and a first-person walk through the lounge doorway. The existing Xbox flight-input test, native simulation and gait tests, and 89 scenery tests also passed. Controller tests injected inputs through the packaged game's Unreal viewport.
