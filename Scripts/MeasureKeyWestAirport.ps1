[CmdletBinding()]
param([ValidateSet('Quality','Performance')][string]$Preset='Quality')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$windows=Join-Path $root 'Builds/KeyWestOldTown/Windows'
$exe=Join-Path $windows 'Aeronaut/Binaries/Win64/Aeronaut.exe'
$out=Join-Path $root "artifacts/airport-loop/GA-stand-$Preset"
$null=New-Item -ItemType Directory -Force $out
$log=Join-Path $out 'profile.log'
$metrics=Join-Path $out 'results.json'
$profiles=Join-Path $windows 'Aeronaut/Saved/Profiling/CSV'
$arguments=@('/Game/KeyWestOldTown/KeyWestOldTown','-AirportParking','-AeronautStreaming','-dx11','-windowed',
    '-ForceRes','-ResX=1280','-ResY=720','-RenderOffScreen','-unattended','-nosplash','-nosound',
    "-AeronautPreset=$Preset","-abslog=`"$log`"",'-csvCaptureFrames=2800','-csvCompression=0','-ExitAfterCsvProfiling')
$start=[DateTime]::UtcNow
$process=Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $windows -WindowStyle Hidden -PassThru
$smi=Get-Command nvidia-smi -ErrorAction SilentlyContinue
$memory=@()
while (!$process.WaitForExit(3500)) {
    if ($smi) {
        $used=& $smi.Source --query-gpu=memory.used --format=csv,noheader,nounits
        if ($LASTEXITCODE -eq 0 -and "$used" -match '^\s*(\d+)\s*$') { $memory+=[int]$Matches[1] }
    }
    if (([DateTime]::UtcNow-$start).TotalSeconds -gt 300) { $process.Kill(); throw 'Airport performance run timed out.' }
}
$process.WaitForExit()
$finished=Select-String -LiteralPath $log -Pattern 'Capture Ended\. Writing CSV to file\s*:\s*(.+\.csv)\s*$' | Select-Object -Last 1
if (!$finished -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $start) { throw "Missing new Unreal frame capture. See $log" }
$csv=Get-Item -LiteralPath (Join-Path $profiles ([IO.Path]::GetFileName($finished.Matches[0].Groups[1].Value)))
# Use the last 1,800 steady-state frames, giving at least 30 seconds of warmup at the game's 30 FPS cap.
$reader=[Microsoft.VisualBasic.FileIO.TextFieldParser]::new($csv.FullName)
$reader.SetDelimiters(',')
$parsed=[Collections.Generic.List[double]]::new()
try {
    $column=[Array]::IndexOf($reader.ReadFields(),'FrameTime')
    if ($column -lt 0) { throw 'Unreal CSV is missing its FrameTime column.' }
    while (!$reader.EndOfData) {
        $row=$reader.ReadFields()
        $time=0.
        if ($row.Length -gt $column -and [double]::TryParse($row[$column],[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture,[ref]$time) -and $time -gt 0) { $parsed.Add($time) }
    }
} finally { $reader.Close() }
$frames=@($parsed | Select-Object -Last 1800)
if ($frames.Count -ne 1800) { throw 'The Unreal profiler did not record 1,800 steady-state frame times.' }
$sorted=@($frames | Sort-Object)
$sum=($frames | Measure-Object -Sum).Sum
$result=[ordered]@{
    location='Key West GA parking stand, chase camera'
    preset=$Preset
    output='1280x720'
    frames=$frames.Count
    elapsedSeconds=[Math]::Round($sum/1000,2)
    averageFPS=[Math]::Round(1000*$frames.Count/$sum,2)
    p99FrameMs=[Math]::Round($sorted[[int][Math]::Ceiling(.99*$frames.Count)-1],2)
    framesOver50ms=@($frames | Where-Object { $_ -gt 50 }).Count
    peakDeviceMemoryMiB=($memory | Measure-Object -Maximum).Maximum
    texturePoolWarnings=@(Select-String -LiteralPath $log -Pattern 'texture streaming pool over|texture pool over budget').Count
}
$result | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath $metrics
Get-Content -LiteralPath $metrics
