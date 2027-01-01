# One-line Windows installer for Click613 Grocery Self Point Updater:
#   irm https://raw.githubusercontent.com/click613/click613-grocery/main/windows-updater/bootstrap.ps1 | iex
$ErrorActionPreference = "Stop"
$BaseUrl = "https://raw.githubusercontent.com/click613/click613-grocery/main/windows-updater"
$StageDir = Join-Path $env:LOCALAPPDATA "Click613Grocery\staging"
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null

$Files = @("package.json", "sync.mjs", "setup.ps1", "run-hidden.vbs", "Install.bat", "Run-Now.bat", "Uninstall.bat", "README.md")
Write-Host "Downloading Click613 Grocery Windows Updater..." -ForegroundColor Cyan
foreach ($f in $Files) {
    Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl/$f" -OutFile (Join-Path $StageDir $f)
}
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $StageDir "setup.ps1")
