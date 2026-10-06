# Experiment kiosk launcher.
# Order: run start-admin first (servers + admin auto-login), then open Edge kiosk.
# Run: .\start-experiment.ps1  or double-click start-experiment.bat
# Do not duplicate server startup here — that lives in start-admin.ps1.

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$AdminScript = Join-Path $Root 'start-admin.ps1'

if (-not (Test-Path -LiteralPath $AdminScript)) {
  throw "Missing start-admin.ps1 at: $AdminScript"
}

Write-Host '=== Step 1/2: start-admin (servers + admin) ===' -ForegroundColor Magenta
& $AdminScript
if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) {
  throw "start-admin.ps1 failed with exit code $LASTEXITCODE"
}

$EdgeCandidates = @(
  'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
  'C:\Program Files\Microsoft\Edge\Application\msedge.exe'
)
$Edge = $EdgeCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Edge) {
  throw 'Microsoft Edge not found. Please install Edge or edit the path in this script.'
}

Write-Host ''
Write-Host '=== Step 2/2: Opening Edge kiosk (experiment) ===' -ForegroundColor Magenta
Start-Process -FilePath $Edge -ArgumentList @(
  '--kiosk',
  'http://localhost:3000/experiment',
  '--edge-kiosk-type=fullscreen'
)

Write-Host ''
Write-Host 'Done. Close the server PowerShell windows to stop backend/frontend. Press Alt+F4 to exit Edge kiosk.' -ForegroundColor Green
