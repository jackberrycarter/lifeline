# Lifeline - Windows 11 Easy Installer & Updater
# Run directly in PowerShell:
#   irm https://raw.githubusercontent.com/jackberrycarter/lifeline/main/install-windows.ps1 | iex
# Or double-click Install-Lifeline.bat from the downloaded ZIP.
# Re-running on an existing install automatically updates Lifeline hands-free
# without touching your health database, photos, or settings.

$ErrorActionPreference = "Stop"

$RepoZip     = "https://github.com/jackberrycarter/lifeline/archive/refs/heads/main.zip"
$RepoRaw     = "https://raw.githubusercontent.com/jackberrycarter/lifeline/main"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Lifeline"
$AppDir      = Join-Path $InstallRoot "app"
$StaticDir   = Join-Path $AppDir "static"
$DataDir     = Join-Path $InstallRoot "data"
$StartVbs    = Join-Path $InstallRoot "Start-Lifeline.vbs"
$Port        = 8420

function Write-Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "    [OK] $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "    [!]  $msg" -ForegroundColor Yellow }

$IsUpdate = (Test-Path $StartVbs) -or (Test-Path (Join-Path $AppDir "server.py"))

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
if ($IsUpdate) {
    Write-Host "        Lifeline - Easy Windows Updater       " -ForegroundColor Cyan
} else {
    Write-Host "        Lifeline - Easy Windows Installer     " -ForegroundColor Cyan
}
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "Private self-hosted nutrition, fitness & health tracker."
Write-Host "No subscriptions, no Docker needed - everything stays on your PC."
Write-Host ""

function Find-Python {
    $candidates = @()
    foreach ($cmd in @("python", "python3")) {
        $found = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($found -and $found.Source -notlike "*WindowsApps*") {
            $candidates += $found.Source
        }
    }
    $pyLauncher = Get-Command "py" -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        try {
            $p = & py -3 -c "import sys; print(sys.executable)" 2>$null
            if ($p -and (Test-Path $p.Trim())) { $candidates += $p.Trim() }
        } catch {}
    }
    $localPy = Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA "Programs\Python") -Filter "python.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
    if ($localPy) { $candidates += $localPy }

    foreach ($exe in ($candidates | Select-Object -Unique)) {
        try {
            $ver = & $exe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
            if ($ver -match "^3\.(\d+)" -and [int]$Matches[1] -ge 8) {
                $pythonw = Join-Path (Split-Path $exe -Parent) "pythonw.exe"
                return @{
                    Python  = $exe
                    PythonW = $(if (Test-Path $pythonw) { $pythonw } else { $exe })
                    Version = $ver.Trim()
                }
            }
        } catch {}
    }
    return $null
}

Write-Step "Checking for Python 3..."
$Py = Find-Python
if (-not $Py) {
    Write-Warn "Python 3 isn't installed yet (Lifeline needs it to run locally)."
    $winget = Get-Command "winget" -ErrorAction SilentlyContinue
    if ($winget) {
        $ans = Read-Host "Install Python 3.12 automatically using Windows Package Manager? [Y/n]"
        if ($ans -eq "" -or $ans -match "^[Yy]") {
            Write-Host "    Installing Python 3.12 (this takes about a minute)..."
            & winget install --id Python.Python.3.12 -e --source winget --accept-package-agreements --accept-source-agreements
            $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
            $Py = Find-Python
        }
    }
    if (-not $Py) {
        Write-Host ""
        Write-Host "Please install Python 3 from https://www.python.org/downloads/ (check 'Add Python to PATH'), then run this installer again." -ForegroundColor Red
        exit 1
    }
}
Write-Ok "Using Python $($Py.Version) ($($Py.Python))"

$BindHost = "127.0.0.1"
$AskFirewall = $false
if ($IsUpdate) {
    if (Test-Path $StartVbs) {
        $vbsText = Get-Content -Path $StartVbs -Raw -ErrorAction SilentlyContinue
        if ($vbsText -match 'Env\("HOST"\)\s*=\s*"([^"]+)"') {
            $BindHost = $Matches[1]
        }
    }
    Write-Ok "Existing install detected - keeping your network setting ($BindHost) and health data untouched."
} else {
    Write-Step "Checking network access preference..."
    Write-Host "    By default, Lifeline runs on THIS PC only (zero firewall popups, no admin password needed)."
    $lanAns = Read-Host "    Also let phones or other devices on your home Wi-Fi connect? [y/N]"
    if ($lanAns -match "^[Yy]") {
        $BindHost = "0.0.0.0"
        $AskFirewall = $true
    }
}

# Resolve source files BEFORE stopping the running server so a network error
# never leaves Lifeline stopped or half-updated.
$LocalSource = $null
if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot "server.py")) -and (Test-Path (Join-Path $PSScriptRoot "static\index.html"))) {
    $LocalSource = $PSScriptRoot
}

$TempDir = $null
$SourceRoot = $LocalSource
if (-not $SourceRoot) {
    Write-Step "Downloading latest Lifeline package from GitHub..."
    $TempDir = Join-Path $env:TEMP ("lifeline-pkg-" + [guid]::NewGuid().ToString("N"))
    $TempZip = "$TempDir.zip"
    New-Item -ItemType Directory -Force -Path $TempDir | Out-Null
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    } catch {}
    Invoke-WebRequest -Uri $RepoZip -OutFile $TempZip -UseBasicParsing
    Expand-Archive -Path $TempZip -DestinationPath $TempDir -Force
    Remove-Item -Path $TempZip -Force -ErrorAction SilentlyContinue
    $extracted = Get-ChildItem -Path $TempDir -Directory | Select-Object -First 1
    if (-not $extracted -or -not (Test-Path (Join-Path $extracted.FullName "server.py")) -or -not (Test-Path (Join-Path $extracted.FullName "static\index.html"))) {
        Remove-Item -Path $TempDir -Recurse -Force -ErrorAction SilentlyContinue
        throw "Downloaded archive did not contain Lifeline files."
    }
    $SourceRoot = $extracted.FullName
    Write-Ok "Downloaded and verified latest Lifeline package."
}

Write-Step "Stopping any older Lifeline process..."
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -and $_.CommandLine -like "*Lifeline*server.py*"
} | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Milliseconds 400

Write-Step "Installing Lifeline into $InstallRoot..."
New-Item -ItemType Directory -Force -Path $AppDir | Out-Null
New-Item -ItemType Directory -Force -Path $StaticDir | Out-Null
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null

foreach ($topFile in @("server.py", "workout_guide.py", "version.json")) {
    $srcFile = Join-Path $SourceRoot $topFile
    if (Test-Path $srcFile) {
        Copy-Item -Path $srcFile -Destination (Join-Path $AppDir $topFile) -Force
    }
}
$srcStatic = Join-Path $SourceRoot "static"
if (Test-Path $srcStatic) {
    Copy-Item -Path (Join-Path $srcStatic "*") -Destination $StaticDir -Recurse -Force
}

if ($TempDir -and (Test-Path $TempDir)) {
    Remove-Item -Path $TempDir -Recurse -Force -ErrorAction SilentlyContinue
}

$InstalledVersion = ""
$verPath = Join-Path $AppDir "version.json"
if (Test-Path $verPath) {
    try {
        $verObj = Get-Content -Path $verPath -Raw | ConvertFrom-Json
        if ($verObj.version) { $InstalledVersion = " (v$($verObj.version))" }
    } catch {}
}
Write-Ok "App files installed$InstalledVersion - your database in $DataDir was left untouched."

# Silent background launcher
$PyW = $Py.PythonW
$ServerPy = Join-Path $AppDir "server.py"
$VbsContent = @"
Set WshShell = CreateObject("WScript.Shell")
Set Env = WshShell.Environment("PROCESS")
Env("DATA_DIR") = "$DataDir"
Env("STATIC_DIR") = "$StaticDir"
Env("HOST") = "$BindHost"
Env("PORT") = "$Port"
WshShell.CurrentDirectory = "$AppDir"
WshShell.Run """$PyW"" ""$ServerPy""", 0, False
"@
Set-Content -Path $StartVbs -Value $VbsContent -Encoding ASCII

# One-click updater script (also added to the Start Menu)
$UpdatePs1 = Join-Path $InstallRoot "Update-Lifeline.ps1"
$UpdateContent = @'
$ErrorActionPreference = "Stop"
Write-Host ""
Write-Host "=== Updating Lifeline ===" -ForegroundColor Cyan
Write-Host "Downloading the latest version from GitHub (your health data is never touched)..."
$tmpInstaller = $null
try {
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}
    $tmpInstaller = Join-Path $env:TEMP ("lifeline-install-" + [guid]::NewGuid().ToString("N") + ".ps1")
    $cb = Get-Date -Format "yyyyMMddHHmmss"
    Invoke-WebRequest -Uri "https://raw.githubusercontent.com/jackberrycarter/lifeline/main/install-windows.ps1?t=$cb" -OutFile $tmpInstaller -UseBasicParsing
    & $tmpInstaller
} catch {
    Write-Host ""
    Write-Host "Update failed: $($_.Exception.Message)" -ForegroundColor Red
} finally {
    if ($tmpInstaller -and (Test-Path $tmpInstaller)) {
        Remove-Item -Path $tmpInstaller -Force -ErrorAction SilentlyContinue
    }
}
Write-Host ""
Read-Host "Press Enter to close"
'@
Set-Content -Path $UpdatePs1 -Value $UpdateContent -Encoding ASCII

$UninstallPs1 = Join-Path $InstallRoot "Uninstall-Lifeline.ps1"
$UninstallContent = @'
Write-Host ""
Write-Host "=== Uninstall Lifeline ===" -ForegroundColor Yellow
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -and $_.CommandLine -like "*Lifeline*server.py*"
} | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}
$StartupLink = Join-Path ([Environment]::GetFolderPath("Startup")) "Lifeline.lnk"
$StartMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "Lifeline"
Remove-Item -Path $StartupLink -Force -ErrorAction SilentlyContinue
Remove-Item -Path $StartMenuDir -Recurse -Force -ErrorAction SilentlyContinue

$InstallRoot = Join-Path $env:LOCALAPPDATA "Lifeline"
$AppDir = Join-Path $InstallRoot "app"
$DataDir = Join-Path $InstallRoot "data"
Remove-Item -Path $AppDir -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path (Join-Path $InstallRoot "Start-Lifeline.vbs") -Force -ErrorAction SilentlyContinue
Remove-Item -Path (Join-Path $InstallRoot "Update-Lifeline.ps1") -Force -ErrorAction SilentlyContinue

$delData = Read-Host "Also delete your saved health & food data in $DataDir? [y/N]"
if ($delData -match "^[Yy]") {
    Remove-Item -Path $DataDir -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "Health data deleted." -ForegroundColor Yellow
} else {
    Write-Host "Your health data was KEPT safely at: $DataDir" -ForegroundColor Green
}
Write-Host "Lifeline has been uninstalled." -ForegroundColor Green
Read-Host "Press Enter to close"
'@
Set-Content -Path $UninstallPs1 -Value $UninstallContent -Encoding ASCII

Write-Step "Creating auto-start and Start Menu shortcuts..."
$WshShell = New-Object -ComObject WScript.Shell

$StartupLink = Join-Path ([Environment]::GetFolderPath("Startup")) "Lifeline.lnk"
$sc = $WshShell.CreateShortcut($StartupLink)
$sc.TargetPath = "wscript.exe"
$sc.Arguments = "`"$StartVbs`""
$sc.WorkingDirectory = $InstallRoot
$sc.Description = "Start Lifeline health & nutrition tracker quietly on login"
$sc.Save()

$StartMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "Lifeline"
New-Item -ItemType Directory -Force -Path $StartMenuDir | Out-Null

$OpenLink = Join-Path $StartMenuDir "Lifeline.url"
Set-Content -Path $OpenLink -Value "[InternetShortcut]`r`nURL=http://localhost:$Port" -Encoding ASCII

$UpdateLink = Join-Path $StartMenuDir "Update Lifeline.lnk"
$scUp = $WshShell.CreateShortcut($UpdateLink)
$scUp.TargetPath = "powershell.exe"
$scUp.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$UpdatePs1`""
$scUp.WorkingDirectory = $InstallRoot
$scUp.Description = "Update Lifeline to the latest version from GitHub"
$scUp.Save()

$UninstLink = Join-Path $StartMenuDir "Uninstall Lifeline.lnk"
$sc2 = $WshShell.CreateShortcut($UninstLink)
$sc2.TargetPath = "powershell.exe"
$sc2.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$UninstallPs1`""
$sc2.WorkingDirectory = $InstallRoot
$sc2.Description = "Uninstall Lifeline"
$sc2.Save()
Write-Ok "Shortcuts ready (Lifeline, Update Lifeline, Uninstall Lifeline in Start Menu)."

if ($AskFirewall) {
    $fwAns = Read-Host "    Add a Windows Firewall rule so phones on your Wi-Fi can reach port $Port? (Triggers admin prompt) [Y/n]"
    if ($fwAns -eq "" -or $fwAns -match "^[Yy]") {
        try {
            Start-Process powershell -Verb RunAs -Wait -ArgumentList "-NoProfile -Command `"New-NetFirewallRule -DisplayName 'Lifeline Health Tracker (Port $Port)' -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -Profile Private -ErrorAction SilentlyContinue`""
            Write-Ok "Windows Firewall rule added for Private (home) networks."
        } catch {
            Write-Warn "Skipped firewall rule - allow Python if Windows Firewall prompts you."
        }
    }
}

Write-Step "Starting Lifeline..."
Start-Process -FilePath "wscript.exe" -ArgumentList "`"$StartVbs`""

$Ready = $false
for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Milliseconds 300
    try {
        $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/ping" -UseBasicParsing -TimeoutSec 2
        if ($resp.StatusCode -eq 200) { $Ready = $true; break }
    } catch {}
}

if (-not $Ready) {
    Write-Warn "Lifeline didn't respond yet. Running in foreground to show any error..."
    $env:DATA_DIR = $DataDir
    $env:STATIC_DIR = $StaticDir
    $env:HOST = $BindHost
    $env:PORT = "$Port"
    & $Py.Python $ServerPy
    exit 1
}

$LanIp = $null
if ($BindHost -eq "0.0.0.0") {
    try {
        $LanIp = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {
            $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" -and $_.InterfaceAlias -notlike "*vEthernet*"
        } | Select-Object -First 1 -ExpandProperty IPAddress)
    } catch {}
}

Write-Host ""
Write-Host "==============================================" -ForegroundColor Green
if ($IsUpdate) {
    Write-Host "      Lifeline updated and running!$InstalledVersion" -ForegroundColor Green
} else {
    Write-Host "         Lifeline is up and running!          " -ForegroundColor Green
}
Write-Host "==============================================" -ForegroundColor Green
Write-Host "  On this PC:      http://localhost:$Port" -ForegroundColor White
if ($LanIp) {
    Write-Host "  On home Wi-Fi:   http://${LanIp}:$Port" -ForegroundColor White
}
Write-Host "  Your data lives: $DataDir" -ForegroundColor Gray
Write-Host "  Future updates:  Click 'Updates' inside Lifeline, or 'Update Lifeline' in Start Menu" -ForegroundColor Gray
Write-Host ""
if ($IsUpdate) {
    Write-Host "Opening Lifeline in your browser (refresh if it was already open)..." -ForegroundColor Cyan
} else {
    Write-Host "Opening the Lifeline Setup Wizard in your browser now..." -ForegroundColor Cyan
}
Start-Process "http://localhost:$Port"
