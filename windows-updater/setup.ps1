# Click613 Grocery Windows Updater - Interactive One-Time Setup
$ErrorActionPreference = "Stop"

$AppDir    = Join-Path $env:LOCALAPPDATA "Click613Grocery\app"
$DataDir   = Join-Path $env:LOCALAPPDATA "Click613Grocery"
$TokenFile = Join-Path $DataDir "token.txt"
$CaBundle  = Join-Path $DataDir "windows-roots.pem"
$TaskName  = "Click613GroceryUpdater"
$SrcDir    = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host ""
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "  Click613 Grocery Prices - Windows Daily Updater"     -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check / install Node.js LTS
function Find-Node {
    $cmd = Get-Command node -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $std = "C:\Program Files\nodejs\node.exe"
    if (Test-Path $std) { return $std }
    return $null
}

$NodeExe = Find-Node
if (-not $NodeExe) {
    Write-Host "[1/5] Node.js not found. Installing Node.js LTS via winget..." -ForegroundColor Yellow
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        & winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
        $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
        $NodeExe = Find-Node
    }
    if (-not $NodeExe) {
        Write-Host ""
        Write-Host "Please install Node.js LTS from https://nodejs.org/ and then run setup again." -ForegroundColor Red
        Start-Process "https://nodejs.org/"
        exit 1
    }
}
$NodeDir = Split-Path -Parent $NodeExe
$env:Path = "$NodeDir;$env:Path"
Write-Host "[1/5] Node.js ready: $(& $NodeExe -v)" -ForegroundColor Green

# Export Windows trusted root CAs so Node/npm trust kosher filters & Windows root certificates cleanly
New-Item -ItemType Directory -Force -Path $AppDir | Out-Null
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
try {
    $pemBuilder = New-Object System.Text.StringBuilder
    $seen = New-Object System.Collections.Generic.HashSet[string]
    foreach ($storePath in @("Cert:\LocalMachine\Root", "Cert:\CurrentUser\Root")) {
        if (Test-Path $storePath) {
            foreach ($cert in Get-ChildItem $storePath) {
                if ($seen.Add($cert.Thumbprint)) {
                    $b64 = [Convert]::ToBase64String($cert.RawData, [Base64FormattingOptions]::InsertLineBreaks)
                    [void]$pemBuilder.AppendLine("-----BEGIN CERTIFICATE-----")
                    [void]$pemBuilder.AppendLine($b64)
                    [void]$pemBuilder.AppendLine("-----END CERTIFICATE-----")
                }
            }
        }
    }
    [System.IO.File]::WriteAllText($CaBundle, $pemBuilder.ToString(), [System.Text.Encoding]::ASCII)
    $env:NODE_EXTRA_CA_CERTS = $CaBundle
    Write-Host "      Synced Windows root certificates for Node/npm ($($seen.Count) CAs)." -ForegroundColor DarkGray
} catch {
    Write-Host "      Note: could not export Windows root CAs ($($_.Exception.Message)); continuing..." -ForegroundColor Yellow
}

# 2. Copy updater files to %LOCALAPPDATA%\Click613Grocery\app and install playwright-core
Write-Host "[2/5] Installing updater files into $AppDir ..." -ForegroundColor Cyan
foreach ($f in @("package.json", "sync.mjs", "run-hidden.vbs", "Run-Now.bat", "Uninstall.bat", "README.md")) {
    $src = Join-Path $SrcDir $f
    if (Test-Path $src) { Copy-Item -Force $src (Join-Path $AppDir $f) }
}
Push-Location $AppDir
try {
    & npm install --omit=dev --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw "npm install failed" }
} finally {
    Pop-Location
}
Write-Host "[2/5] Dependencies installed." -ForegroundColor Green

# 3. GitHub token setup & verification
$TokenOk = $false
if (Test-Path $TokenFile) {
    Write-Host "[3/5] Found existing saved GitHub token - verifying..." -ForegroundColor Cyan
    & $NodeExe (Join-Path $AppDir "sync.mjs") --verify-token
    if ($LASTEXITCODE -eq 0) { $TokenOk = $true }
}

while (-not $TokenOk) {
    Write-Host ""
    Write-Host "[3/5] One-time GitHub token setup (takes ~30 seconds):" -ForegroundColor Yellow
    Write-Host "  1. Sign in to GitHub as 'click613' (opening token page in your browser...)"
    Write-Host "  2. Token name: Click613 Windows Grocery Updater  |  Expiration: No expiration (or 1 year)"
    Write-Host "  3. Repository access: 'Only select repositories' -> select 'click613/click613-grocery'"
    Write-Host "  4. Repository permissions:"
    Write-Host "       - Contents: Read and write"
    Write-Host "       - Actions:  Read and write"
    Write-Host "  5. Click 'Generate token' and copy the token (starts with github_pat_...)."
    Write-Host ""
    $open = Read-Host "Press Enter to open GitHub's token page now (or type S to skip opening)"
    if ($open -ne "S" -and $open -ne "s") {
        Start-Process "https://github.com/settings/personal-access-tokens/new"
    }
    $tok = (Read-Host "Paste your GitHub token here and press Enter").Trim()
    if (-not $tok) { continue }
    Set-Content -Path $TokenFile -Value $tok -NoNewline -Encoding ASCII
    # Restrict token file to current user only
    & icacls $TokenFile /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
    & $NodeExe (Join-Path $AppDir "sync.mjs") --verify-token
    if ($LASTEXITCODE -eq 0) {
        $TokenOk = $true
        Write-Host "[3/5] GitHub token verified and saved locally!" -ForegroundColor Green
    } else {
        Write-Host "That token could not push to click613/click613-grocery. Please double-check 'Contents: Read and write' and try again." -ForegroundColor Red
        Remove-Item -Force $TokenFile -ErrorAction SilentlyContinue
    }
}

# 4. Register Windows Scheduled Task (Sun-Fri at 2:45 AM, StartWhenAvailable = true, no Shabbos!)
Write-Host "[4/5] Scheduling automatic Sun-Fri 2:45 AM task (runs on morning wake if PC was asleep)..." -ForegroundColor Cyan
$VbsPath = Join-Path $AppDir "run-hidden.vbs"
$Action  = New-ScheduledTaskAction -Execute "wscript.exe" -Argument "`"$VbsPath`"" -WorkingDirectory $AppDir
$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday,Monday,Tuesday,Wednesday,Thursday,Friday -At 2:45am
$Settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 2) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings `
    -Description "Refreshes the 22 Self Point kosher grocery stores and pushes to click613/click613-grocery (Sun-Fri, never Shabbos)." `
    -Force | Out-Null
Write-Host "[4/5] Scheduled Task '$TaskName' installed!" -ForegroundColor Green

# 5. Optional quick 1-store smoke test
Write-Host ""
Write-Host "[5/5] Setup complete!" -ForegroundColor Green
Write-Host "  - Installed in: $AppDir"
Write-Host "  - Log file:     $(Join-Path $DataDir 'sync.log')"
Write-Host "  - Run anytime:  double-click Run-Now.bat"
Write-Host ""
$test = Read-Host "Run a quick 1-store test right now (Cedar Market, ~2 min)? [Y/n]"
if ($test -eq "" -or $test -match "^[Yy]") {
    & $NodeExe (Join-Path $AppDir "sync.mjs") --stores cedar --force --no-push
}
Write-Host ""
Write-Host "All done! You can close this window." -ForegroundColor Cyan
