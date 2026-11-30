[CmdletBinding()]
param(
    [ValidateSet('Airport','Xbox')][string]$Suite='Airport',
    [ValidateSet('Quality','Performance')][string]$Preset='Quality'
)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$exe=Join-Path $root 'Builds/KeyWestOldTown/Windows/Aeronaut/Binaries/Win64/Aeronaut.exe'
if (!(Test-Path -LiteralPath $exe)) { throw 'Package the Old Town edition before running this check.' }
$test=if ($Suite -eq 'Xbox') { 'Aeronaut.Input.XboxFlight' } else { 'Aeronaut.Airport' }
$out=Join-Path $root "artifacts/airport-loop/$Suite-$Preset"
$null=New-Item -ItemType Directory -Force -Path $out
$log=Join-Path $out 'play.log'
$report=Join-Path $out 'report'
$entrance=Join-Path $out 'pilots-lounge.png'
$arguments=@('/Game/KeyWestOldTown/KeyWestOldTown','-AeronautManualFlight','-AeronautStreaming',
    '-dx11','-windowed','-RenderOffScreen','-ForceRes','-ResX=1280','-ResY=720','-unattended','-nosplash','-nosound',
    "-AeronautPreset=$Preset","-abslog=`"$log`"","-ExecCmds=`"Automation RunTests $test`"",
    '-TestExit="Automation Test Queue Empty"',"-AirportEvidence=`"$out`"","-AirportWalkEvidence=`"$entrance`"","-ReportExportPath=`"$report`"")
$started=[DateTime]::UtcNow
$game=Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $root -WindowStyle Hidden -PassThru
if (!$game.WaitForExit(420000)) { $game.Kill(); throw "Timed out. See $log" }
$index=Get-Item -LiteralPath (Join-Path $report 'index.json')
if ($index.LastWriteTimeUtc -lt $started) { throw "No new automation report. See $log" }
$result=Get-Content -Raw -LiteralPath $index.FullName | ConvertFrom-Json
$count=if ($Suite -eq 'Airport') { 4 } else { 1 }
if ($game.ExitCode -ne 0 -or $result.failed -or $result.succeeded -ne $count -or
    (Select-String -LiteralPath $log -Pattern 'Default Material will be used in game|Fatal error:' -Quiet)) {
    throw "$Suite failed. See $log"
}
if ($Suite -eq 'Airport') {
    foreach ($photo in 'apron-aircraft.png','concourse.png','pilots-lounge.png','runway-27-final.png','key-west-departure.png') {
        $image=Get-Item -LiteralPath (Join-Path $out $photo)
        if ($image.LastWriteTimeUtc -lt $started -or !$image.Length) { throw "Missing new capture of $photo." }
    }
}
Write-Output "$($result.succeeded) packaged $Suite tests passed. $out"
