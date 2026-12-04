# Run with the local Vite frontend at localhost:5174 pointing at 127.0.0.1:8001.
param([string]$PythonPath = "$PSScriptRoot/../backend/.venv_old/Scripts/python.exe", [switch]$ApiJourneys)
$ErrorActionPreference = 'Stop'
$python = (Resolve-Path $PythonPath).Path
$root = (Resolve-Path "$PSScriptRoot/..").Path
$runDir = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ("foodrush-qa-" + [guid]::NewGuid()))
$scratch = New-Item -ItemType Directory -Path (Join-Path $runDir.FullName 'backend')
# A separate source copy lets the existing seed command enforce its exact database path.
Copy-Item -Path "$root/backend/apps","$root/backend/config","$root/backend/manage.py" -Destination $scratch.FullName -Recurse
$env:FOODRUSH_DEMO_PASSWORD = [guid]::NewGuid().ToString('N')
$env:FOODRUSH_QA_DB = Join-Path $scratch.FullName 'foodrush-demo.sqlite3'
$env:DJANGO_SETTINGS_MODULE = 'config.demo_settings'
Push-Location $scratch.FullName
try {
    & $python manage.py migrate --noinput --verbosity 0
    if ($LASTEXITCODE) { throw 'Local migrations failed' }
    & $python manage.py seed_demo --confirm-disposable
    if ($LASTEXITCODE) { throw 'Local catalog seed failed' }
    $server = Start-Process $python -ArgumentList 'manage.py','runserver','127.0.0.1:8001','--noreload' -WorkingDirectory $scratch.FullName -WindowStyle Hidden -PassThru
    for ($i=0; $i -lt 30; $i++) {
        if ($server.HasExited) { throw 'Local test API exited. Check port 8001.' }
        try { $ready = Invoke-RestMethod 'http://127.0.0.1:8001/healthz/' -TimeoutSec 2; if ($ready.status -eq 'ok') { break } } catch {}
        Start-Sleep -Seconds 1
    }
    if ($server.HasExited -or $ready.status -ne 'ok') { throw 'Local test API is unavailable' }
    Set-Location "$root/frontend"
    & npx.cmd --no-install playwright test
    $result = $LASTEXITCODE
    if ($ApiJourneys) {
        # Both suites log in from loopback. Respect the configured 10/minute auth window.
        Start-Sleep -Seconds 61
        $scripts = New-Item -ItemType Directory -Path (Join-Path $runDir.FullName 'scripts')
        Copy-Item "$root/scripts/qa-demo-journeys.cjs" -Destination $scripts.FullName
        & node (Join-Path $scripts.FullName 'qa-demo-journeys.cjs')
        if ($LASTEXITCODE) { $result = 1 }
    }
} finally {
    if ($server -and !$server.HasExited) { Stop-Process -Id $server.Id }
    Pop-Location
}
exit $result
