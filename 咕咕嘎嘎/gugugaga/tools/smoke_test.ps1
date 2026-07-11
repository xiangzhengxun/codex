$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root 'Bongo Cat Mver.exe'
$process = Start-Process -FilePath $exe -WorkingDirectory $root -WindowStyle Hidden -PassThru

try {
    Start-Sleep -Seconds 5
    $process.Refresh()
    Write-Output ('HasExited=' + $process.HasExited)
    Write-Output ('MainWindowTitle=' + $process.MainWindowTitle)
    Write-Output ('Responding=' + $process.Responding)

    if ($process.HasExited) {
        throw 'Bongo Cat exited during the five-second startup check.'
    }
    if ($process.MainWindowTitle -like '*设置错*') {
        throw ('Bongo Cat displayed a configuration error: ' + $process.MainWindowTitle)
    }
}
finally {
    if (-not $process.HasExited) {
        Stop-Process -Id $process.Id -Force
        Write-Output 'StoppedAfterVerification=True'
    }
}
