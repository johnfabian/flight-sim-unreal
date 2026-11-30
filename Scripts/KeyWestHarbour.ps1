[CmdletBinding()]
param(
    [ValidateSet('Generate','Prepare','Package','Play','Capture','Benchmark','Frames')]
    [string]$Action = 'Play',
    [ValidateSet('Quality','Performance')][string]$Preset = 'Quality',
    [string]$EngineRoot = $env:UE_ROOT,
    [switch]$Waterfront,
    [switch]$OldTown,
    [ValidateSet('Approach','Parking')][string]$Airport,
    [switch]$Reference
)
$ErrorActionPreference = 'Stop'
if ($Airport -and (!$OldTown -or $Reference -or $Action -ne 'Play')) { throw 'Choose airport starts with OldTown Play.' }
$root = Split-Path $PSScriptRoot -Parent
$project = Join-Path $root 'Aeronaut.uproject'
if ($OldTown -and $Waterfront) { throw 'Choose one edition.' }
$shortTour = $Waterfront -or $OldTown
$edition = if ($OldTown) { 'KeyWestOldTown' } elseif ($Waterfront) { 'KeyWestWaterfront' } else { 'KeyWestHarbour' }
$referenceWorld = if ($OldTown) { 'WaterfrontReference' } else { 'HarbourReference' }
if ($Reference -and -not $shortTour) { throw 'Choose a short tour for a matched reference.' }
$world = if ($Reference) { $referenceWorld } else { $edition }
$playMode = if ($OldTown -and -not $Reference) { '-AeronautManualFlight' } elseif ($shortTour) { '-AeronautAutoTour' }
$archive = Join-Path $root "Builds/$edition"
$windows = Join-Path $archive 'Windows'
$game = Join-Path $windows 'Aeronaut.exe'
$map = "/Game/$edition/$world"
$mapFile = Join-Path $root "Content/$edition/$world.umap"
$art = Join-Path $root 'Art'
$folder = if ($OldTown) { 'keywest-old-town' } elseif ($Waterfront) { 'keywest-waterfront' } else { 'keywest-harbour' }
$evidence = Join-Path $root "artifacts/$folder"
if (-not $EngineRoot) { $EngineRoot = 'C:\Program Files\Epic Games\UE_5.8' }

if ($Action -eq 'Generate') {
    $python = Join-Path $root 'Tools/KeyWestPython/Scripts/python.exe'
    $preparations = if ($OldTown) { 'KeyWestOldTownWater.py' } elseif ($Waterfront) { 'WaterfrontTrafficData.py' } else { 'KeyWestHarbourFleet.py','KeyWestCanopy.py','KeyWestRoofImagery.py' }
    foreach ($source in $preparations) {
        & $python -B (Join-Path $art $source)
        if ($LASTEXITCODE -ne 0) { throw "Geographic preparation failed in $source." }
    }
    $blender = Join-Path $root 'Tools/blender-4.5.15-windows-x64/blender.exe'
    $generators = @("Generate$edition.py")
    if ($OldTown) { $generators += 'GenerateOldTownAircraft.py','KeyWestAirportExport.py' }
    foreach ($generator in $generators) {
        & $blender --background --threads 2 --factory-startup --python-exit-code 1 --python (Join-Path $art $generator)
        if ($LASTEXITCODE -ne 0) { throw "Blender export failed in $generator." }
    }
    return
}

$unused = [Math]::Max(1,[Environment]::ProcessorCount-2)
$limits = @("-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=$unused",
    "-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=$unused",
    '-ini:Engine:[DevOptions.Shaders]:ShaderCompilerCoreCountThreshold=999')
$ready = if ($OldTown) { 'AERONAUT_OLDTOWN_READY' } elseif ($Waterfront) { 'AERONAUT_WATERFRONT_READY' } else { 'AERONAUT_HARBOUR_READY' }
if ($Action -eq 'Prepare') {
    & (Join-Path $PSScriptRoot 'KeyWestDetail.ps1') -Action Build -EngineRoot $EngineRoot
    New-Item -ItemType Directory -Force -Path $evidence | Out-Null
    $log = Join-Path $evidence 'prepare.log'
    $cmdEditor = Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    $script = Join-Path $PSScriptRoot ('create_'+$folder.Replace('-','_')+'.py')
    & $cmdEditor $project -run=pythonscript "-script=$script" -nullrhi -unattended -nop4 -nosplash "-abslog=$log" @limits
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $mapFile) -or
        -not (Select-String -LiteralPath $log -SimpleMatch $ready -Quiet)) {
        throw "Harbour authoring failed. See $log."
    }
    if ($OldTown) {
        $airportLog = Join-Path $evidence 'prepare-airport.log'
        $airportScript = Join-Path $PSScriptRoot 'create_keywest_airport.py'
        & $cmdEditor $project -run=pythonscript "-script=$airportScript" -nullrhi -unattended -nop4 -nosplash "-abslog=$airportLog" @limits
        if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath $airportLog -SimpleMatch 'AERONAUT_AIRPORT_READY' -Quiet)) {
            throw "Airport authoring failed. See $airportLog."
        }
    }
    return
}
if ($Action -eq 'Package') {
    $prepared = Join-Path $evidence 'prepare.log'
    if (-not (Test-Path -LiteralPath $mapFile) -or -not (Test-Path -LiteralPath $prepared) -or
        -not (Select-String -LiteralPath $prepared -SimpleMatch $ready -Quiet)) {
        throw 'Finish Harbour Prepare before packaging.'
    }
    if ($OldTown) {
        # The saved map carries these names in its Unreal package name table.
        $mapNames=[Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($mapFile))
        if (!$mapNames.Contains('KeyWestAirfield') -or !$mapNames.Contains('KeyWestAirportGenerated')) {
            throw 'The saved Old Town map has no playable airport. Run OldTown Prepare.'
        }
    }
    $uat = Join-Path $EngineRoot 'Engine/Build/BatchFiles/RunUAT.bat'
    $maps = "$map+/Game/KeyWestDetail/KeyWestDetail+/Game/KeyWest/KeyWest+/Game/Showcase/CoastalShowcase+/Game/Aeronaut/FlightMap"
    if ($Waterfront) { $maps = "/Game/KeyWestWaterfront/KeyWestWaterfront+/Game/KeyWestWaterfront/HarbourReference+/Game/KeyWestHarbour/KeyWestHarbour" }
    if ($OldTown) { $maps = "/Game/KeyWestOldTown/KeyWestOldTown+/Game/KeyWestOldTown/WaterfrontReference+/Game/KeyWestWaterfront/KeyWestWaterfront" }
    $cook = '-AdditionalCookerOptions=-nullrhi -unattended -nosplash '+($limits -join ' ')
    & $uat BuildCookRun "-project=$project" -noP4 -utf8output -unattended -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" "-map=$maps" '-UbtArgs=-MaxParallelActions=2' $cook -prereqs
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $game)) { throw 'Harbour packaging failed.' }
    $modeOption = if ($playMode) { ' '+$playMode } else { '' }
    foreach ($entry in @(@('PlayKeyWest.cmd','Quality'),@('PlayKeyWestPerformance.cmd','Performance'))) {
        @('@echo off',('"%~dp0Aeronaut.exe" '+$map+$modeOption+' -dx11 -windowed -ResX=1280 -ResY=720 -AeronautPreset='+$entry[1])) |
            Set-Content -LiteralPath (Join-Path $windows $entry[0]) -Encoding ascii
    }
    foreach ($entry in @(@('KeyWest/Data','KeyWest-source-data'),@('KeyWestDetail/Data','KeyWestDetail-data'),
                         @('KeyWestHarbour/Data','KeyWestHarbour-data'))) {
        $dest = Join-Path $windows $entry[1]
        New-Item -ItemType Directory -Force -Path $dest | Out-Null
        Get-ChildItem -LiteralPath (Join-Path $art $entry[0]) | Copy-Item -Destination $dest -Recurse -Force
    }
    foreach ($entry in @(@('KeyWest/README_DATA.md','GEOGRAPHIC-DATA.md'),
                         @('KeyWestDetail/Ground/Data/imagery.json','Ground-imagery-records.json'),
                         @('KeyWestDetail/Textures/CC0/manifest.json','KeyWestDetail-CC0-records.json'),
                         @('Textures/CC0/manifest.json','Original-CC0-records.json'))) {
        Copy-Item -LiteralPath (Join-Path $art $entry[0]) -Destination (Join-Path $windows $entry[1]) -Force
    }
    @'
KEY WEST HARBOUR - Windows Development
Keep the complete Windows folder. Run PlayKeyWest.cmd for Quality or PlayKeyWestPerformance.cmd for Performance.
Enter / controller A starts manual flight. T / View starts the guided flight. C / Y changes camera.
P / Escape / Menu pauses. R resets. F2 toggles the HUD, F4 switches graphics presets.
S/W pitch, A/D bank, Q/E rudder, Shift/Ctrl power.

Map data copyright OpenStreetMap contributors, available under the Open Database License.
Ground and roof imagery derived from USGS / USDA NAIP. See GEOGRAPHIC-DATA.md and the included records.
Blender-built architecture, canopy and stationary vessel placements depict an inferred Key West scene.
'@ | Set-Content -LiteralPath (Join-Path $windows 'README.txt') -Encoding utf8
    if ($shortTour) {
        @'
AERONAUT | MALLORY SQUARE, KEY WEST

Keep this entire Windows folder together. Open PlayKeyWest.cmd to start the repeating
30-second cockpit approach. ComparePrevious.cmd flies the same route through the earlier
scenery. PlayKeyWestPerformance.cmd uses the lighter graphics setting.

T or Xbox View leaves the tour. Press Enter or A at the briefing to fly manually.
Use C or Y for cameras, P or Menu to pause, F2 to hide the HUD, and F4 for graphics.
Fly with S/W for pitch, A/D for bank, Q/E for rudder and Shift/Ctrl for power.

The waterfront uses OpenStreetMap data, USGS/USDA aerial imagery, and a local
clip of NOAA's 2016 topobathymetric survey. Source and licence records accompany
this package in the data folders and GEOGRAPHIC-DATA.md. Architecture, foliage
and vessels are modeled interpretations. Ordinary play requires no network service.
'@ | Set-Content -LiteralPath (Join-Path $windows 'README.txt') -Encoding utf8
        if (Test-Path -LiteralPath (Join-Path $art 'KeyWestWaterfront/Data')) {
            $sourceData = Join-Path $windows 'KeyWestWaterfront-data'
            New-Item -ItemType Directory -Path $sourceData -Force | Out-Null
            Get-ChildItem -LiteralPath (Join-Path $art 'KeyWestWaterfront/Data') | Copy-Item -Destination $sourceData -Recurse -Force
        }
        @('@echo off',('"%~dp0Aeronaut.exe" /Game/'+$edition+'/'+$referenceWorld+' -AeronautAutoTour -dx11 -windowed -ResX=1280 -ResY=720 -AeronautPreset=Quality')) |
            Set-Content -LiteralPath (Join-Path $windows 'ComparePrevious.cmd') -Encoding ascii
        if ($OldTown) {
            foreach ($start in @(@('LandAtKeyWest.cmd','AirportApproach'),@('ParkAtKeyWest.cmd','AirportParking'))) {
                @('@echo off',('"%~dp0Aeronaut.exe" '+$map+' -'+$start[1]+' -dx11 -windowed -ResX=1280 -ResY=720 -AeronautPreset=Quality %*')) |
                    Set-Content -LiteralPath (Join-Path $windows $start[0]) -Encoding ascii
            }
            $newData = New-Item -ItemType Directory -Path (Join-Path $windows 'KeyWestOldTown-data') -Force
            Get-ChildItem -LiteralPath (Join-Path $art 'KeyWestOldTown/Data') | Copy-Item -Destination $newData.FullName -Recurse -Force
            $credits = New-Item -ItemType Directory -Path (Join-Path $windows 'Credits') -Force
            Copy-Item -LiteralPath (Join-Path $art 'KeyWestAirport/README.md') -Destination (Join-Path $credits.FullName 'KeyWestAirport.md') -Force
            Copy-Item -LiteralPath (Join-Path $art 'KeyWestPeople/README.md') -Destination (Join-Path $credits.FullName 'Pedestrians.md') -Force
            Copy-Item -LiteralPath (Join-Path $art 'StreetLife/retail_rooms.json') -Destination $credits.FullName -Force
            Copy-Item -LiteralPath (Join-Path $root 'docs/OLD_TOWN_PLAY.txt') -Destination (Join-Path $windows 'README.txt') -Force
            @('@echo off',('"%~dp0Aeronaut.exe" '+$map+' -AeronautManualFlight -OldTownScenery -dx11 -windowed -ResX=1280 -ResY=720 -AeronautPreset=Quality')) |
                Set-Content -LiteralPath (Join-Path $windows 'VisitKeyWest.cmd') -Encoding ascii
            @('@echo off',('"%~dp0Aeronaut.exe" '+$map+' -AeronautManualFlight -OldTownPlace="Fleming Street" -dx11 -windowed -ResX=1280 -ResY=720 -AeronautPreset=Quality')) |
                Set-Content -LiteralPath (Join-Path $windows 'VisitNeighborhoods.cmd') -Encoding ascii
            @('@echo off',('"%~dp0Aeronaut.exe" '+$map+' -AeronautManualFlight -OldTownPlace="Greene Street | Sidewalk" -dx11 -windowed -ResX=1280 -ResY=720 -AeronautPreset=Quality %*')) |
                Set-Content -LiteralPath (Join-Path $windows 'VisitStreetLife.cmd') -Encoding ascii
        }
    }
    return
}

if (-not (Test-Path -LiteralPath $game)) { throw 'Run Harbour Package before launching.' }
$arguments = @($map,'-dx11','-windowed','-ResX=1280','-ResY=720','-nosplash',"-AeronautPreset=$Preset")
if ($Action -eq 'Play') {
    if ($Airport) { $arguments += "-Airport$Airport" }
    if ($playMode) { $arguments += $playMode }
    Start-Process -FilePath $game -ArgumentList $arguments -WorkingDirectory $windows
    return
}
New-Item -ItemType Directory -Force -Path $evidence | Out-Null
$stem = "$Preset-$Action"
if ($Reference) { $stem = "Reference-$stem" }
$log = Join-Path $evidence "$stem.log"
if ($Action -eq 'Frames') {
    if (-not $shortTour) { throw 'Frame comparison requires a short tour.' }
    $arguments += @('-WaterfrontFrames','-AeronautAutoTour','-usefixedtimestep','-fps=15',
        '-RenderOffScreen','-ForceRes','-unattended',('-abslog="'+$log+'"'))
    if ($OldTown) { $arguments += '-RecordCameraPose' }
    $played = Start-Process -FilePath $game -ArgumentList $arguments -WorkingDirectory $windows -WindowStyle Hidden -PassThru -Wait
    if ($played.ExitCode -ne 0 -or -not (Select-String -LiteralPath $log -SimpleMatch 'WATERFRONT_FILM_COMPLETE' -Quiet)) {
        throw "Flypast frames failed. See $log."
    }
    return
}
$arguments += @('-AeronautBenchmark','-AeronautAutoTour','-AeronautShots','-AeronautSelfTest',
    '-RenderOffScreen','-ForceRes','-unattended',('-abslog="'+$log+'"'))
$done = 'AERONAUT_BENCHMARK_COMPLETE'
if ($Action -eq 'Capture') {
    $arguments += '-AeronautCaptureOnly'
    $done = 'AERONAUT_CAPTURE_COMPLETE'
}
$probe = $null
try {
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if ($smi) {
        $probe = Start-Process -FilePath $smi.Source -ArgumentList '--query-gpu=timestamp,name,memory.used,utilization.gpu,temperature.gpu --format=csv -l 1' -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $evidence "$stem-gpu.csv") -RedirectStandardError (Join-Path $evidence "$stem-gpu-errors.log")
    }
    $played = Start-Process -FilePath $game -ArgumentList $arguments -WorkingDirectory $windows -WindowStyle Hidden -PassThru -Wait
    if ($played.ExitCode -ne 0) { throw "$Action exited with code $($played.ExitCode)." }
    foreach ($marker in $done,'AERONAUT_SELFTEST_PASS','AERONAUT_RENDER_RESOLUTION internal=') {
        if (-not (Select-String -LiteralPath $log -SimpleMatch $marker -Quiet)) { throw "Missing $marker in $log" }
    }
    if (Select-String -LiteralPath $log -Pattern 'Failed to compile Material|Default Material will be used in game|AERONAUT_SELFTEST_FAILED|AERONAUT_BENCHMARK_INVALID' -Quiet) {
        throw "Harbour runtime verification failed. See $log."
    }
} finally {
    if ($probe -and -not $probe.HasExited) { $probe.Kill() }
}
