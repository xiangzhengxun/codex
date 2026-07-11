$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root 'Bongo Cat Mver.exe'
$ffmpeg = Join-Path $root 'tools\vendor\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe'
$preview = Join-Path $root 'assets\preview\live2d-runtime.png'
$process = Start-Process -FilePath $exe -WorkingDirectory $root -PassThru

try {
    Start-Sleep -Seconds 5
    $process.Refresh()
    if ($process.HasExited) {
        throw 'Bongo Cat exited before capture.'
    }
    & $ffmpeg -y -f gdigrab -framerate 1 -i 'title=Bongo Cat Mver v0.1.6' -frames:v 1 $preview
    if ($LASTEXITCODE -ne 0) {
        throw 'FFmpeg could not capture the Bongo Cat window.'
    }
    Write-Output ('Captured=' + $preview)
}
finally {
    if (-not $process.HasExited) {
        Stop-Process -Id $process.Id -Force
        Write-Output 'StoppedAfterCapture=True'
    }
}
