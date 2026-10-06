# One-click admin: ensure backend + frontend, then open admin with auto login.
# Run: .\start-admin.ps1  or double-click start-admin.bat
# Secret is read at runtime from backend/.env (ADMIN_SECRET), not hardcoded here.
# Shared by start-experiment.ps1 (call this first, then open the experiment kiosk).

param(
  [switch]$SkipServers
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root 'backend'
$EnvFile = Join-Path $Backend '.env'

function Get-AdminSecret {
  param([string]$Path)
  if (-not (Test-Path $Path)) { return 'MWPSolver-KS' }
  foreach ($line in Get-Content -LiteralPath $Path -Encoding UTF8) {
    $t = $line.Trim()
    if ($t -match '^\s*#' -or $t -eq '') { continue }
    if ($t -match '^ADMIN_SECRET\s*=\s*(.*)$') {
      return $Matches[1].Trim().Trim('"').Trim("'")
    }
  }
  return 'MWPSolver-KS'
}

function Test-PortListening {
  param([int]$Port)
  $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
  return [bool]$conn
}

$EdgeCandidates = @(
  'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
  'C:\Program Files\Microsoft\Edge\Application\msedge.exe'
)
$Edge = $EdgeCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Edge) {
  throw 'Microsoft Edge not found. Please install Edge or edit the path in this script.'
}

$AdminSecret = Get-AdminSecret -Path $EnvFile
$AdminUrl = 'http://localhost:3000/admin/login?secret=' + [uri]::EscapeDataString($AdminSecret)

if (-not $SkipServers) {
  if (-not (Test-PortListening -Port 8000)) {
    Write-Host '[1/3] Starting backend uvicorn :8000 ...' -ForegroundColor Cyan
    Start-Process -FilePath 'powershell.exe' -WorkingDirectory $Backend -ArgumentList @(
      '-NoExit',
      '-Command',
      'uvicorn main:app --host 0.0.0.0 --port 8000 --reload'
    )
  } else {
    Write-Host '[1/3] Backend already running on :8000' -ForegroundColor Green
  }

  if (-not (Test-PortListening -Port 3000)) {
    Write-Host '[2/3] Starting frontend pnpm dev :3000 ...' -ForegroundColor Cyan
    Start-Process -FilePath 'powershell.exe' -WorkingDirectory $Root -ArgumentList @(
      '-NoExit',
      '-Command',
      'pnpm dev'
    )
  } else {
    Write-Host '[2/3] Frontend already running on :3000' -ForegroundColor Green
  }

  Write-Host 'Waiting for frontend on port 3000 ...' -ForegroundColor Yellow
  $ready = $false
  for ($i = 0; $i -lt 60; $i++) {
    if (Test-PortListening -Port 3000) {
      $ready = $true
      break
    }
    Start-Sleep -Seconds 1
  }
  if ($ready) {
    Write-Host 'Frontend is ready.' -ForegroundColor Green
  } else {
    Write-Warning 'Frontend may still be starting. Browser will open anyway.'
  }
}

Write-Host '[3/3] Opening admin console with auto login ...' -ForegroundColor Cyan
Start-Process -FilePath $Edge -ArgumentList @($AdminUrl)

Write-Host ''
Write-Host 'Done. Admin page should login automatically using ADMIN_SECRET from backend/.env' -ForegroundColor Green
