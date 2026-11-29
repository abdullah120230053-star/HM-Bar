param(
    [string]$PfxPath = $env:HM_BAR_CERT_PFX,
    [string]$PfxPassword = $env:HM_BAR_CERT_PASSWORD,
    [switch]$SelfSign
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
# Prevent PyInstaller from resolving app DLLs against unrelated desktop runtimes.
$env:Path = (($env:Path -split ';') | Where-Object { $_ -notmatch '[\\/]codex-runtimes[\\/]' }) -join ';'
$python = Join-Path $root ".venv\Scripts\python.exe"
$ico = Join-Path $root "assets\hm-bar.ico"
$cfg = Join-Path $root "config.json"

& $python app_icon.py
if ($LASTEXITCODE -ne 0) { throw "Icon generation failed ($LASTEXITCODE)." }

# Optional Authenticode certificate loading (from PfxPath or CI WINDOWS_PFX_BASE64)
$tempPfx = $null
$signCert = $null
if (-not $PfxPath -and $env:WINDOWS_PFX_BASE64) {
    $tempPfx = Join-Path $root "build\ci_signing_cert.pfx"
    New-Item -ItemType Directory -Force (Split-Path $tempPfx) | Out-Null
    [IO.File]::WriteAllBytes($tempPfx, [Convert]::FromBase64String($env:WINDOWS_PFX_BASE64))
    $PfxPath = $tempPfx
    if (-not $PfxPassword) { $PfxPassword = $env:WINDOWS_PFX_PASSWORD }
}
if ($PfxPath -and (Test-Path $PfxPath)) {
    $signCert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2(
        $PfxPath, $PfxPassword,
        [System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]::Exportable
    )
} elseif ($SelfSign) {
    $existing = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | Where-Object { $_.Subject -eq "CN=HM-Bar Contributors" } | Select-Object -First 1
    if ($existing) { $signCert = $existing }
    else {
        $signCert = New-SelfSignedCertificate -Type CodeSigningCert -Subject "CN=HM-Bar Contributors" -FriendlyName "HM-Bar Dev Signing" -CertStoreLocation "Cert:\CurrentUser\My" -HashAlgorithm SHA256
    }
}

function Sign-Binary([string]$FilePath) {
    if (-not $signCert) { return }
    $sig = Set-AuthenticodeSignature -FilePath $FilePath -Certificate $signCert -HashAlgorithm SHA256 -TimestampServer "http://timestamp.digicert.com" -ErrorAction SilentlyContinue
    if (-not $sig -or $sig.Status -eq "UnknownError") {
        $sig = Set-AuthenticodeSignature -FilePath $FilePath -Certificate $signCert -HashAlgorithm SHA256
    }
    Write-Host "Signed $(Split-Path -Leaf $FilePath): $($sig.Status)"
}

function New-VersionFile([string]$Name, [string]$Desc, [string]$FileName) {
    $vf = Join-Path $root "build\ver_$Name.txt"
    & $python "$root\setup\build_meta.py" "$vf" "$Desc" "$Name" "$FileName"
    if ($LASTEXITCODE -ne 0) { throw "Version file generation failed for $Name." }
    return $vf
}

$vMain = New-VersionFile "HM-Bar" "HM-Bar Desktop Companion" "HM-Bar.exe"
$vSettings = New-VersionFile "HM-Bar-Settings" "HM-Bar Settings Launcher" "HM-Bar-Settings.exe"
$vUninst = New-VersionFile "HM-Bar-Uninstall" "HM-Bar Uninstaller" "HM-Bar-Uninstall.exe"
$vSetup = New-VersionFile "HM-Bar-Setup" "HM-Bar Setup Installer" "HM-Bar-Setup.exe"

# 1. Build HM-Bar.exe cleanly with unused Qt/PIL/GL binaries pruned
& $python -m PyInstaller.utils.cliutils.makespec --noconsole --onefile `
    --specpath "build" --name HM-Bar --icon "$ico" --version-file "$vMain" `
    --collect-all winsdk --collect-all qtawesome `
    --exclude-module PyQt6.QtOpenGL --exclude-module PyQt6.QtOpenGLWidgets `
    --hidden-import winsdk.windows.ui.notifications.management `
    --hidden-import settings_app --hidden-import island_panels --hidden-import PyQt6.QtNetwork `
    --add-data "$root\assets\cinematic-themes.png;assets" `
    --add-data "$root\assets\character-reels.png;assets" `
    --add-data "$root\assets\portraits;assets/portraits" `
    --add-data "$cfg;." `
    --add-data "$ico;assets" "$root\main.py"
if ($LASTEXITCODE -ne 0) { throw "Island spec failed ($LASTEXITCODE)." }
& $python "$root\setup\trim_spec.py" "$root\build\HM-Bar.spec"
& $python -m PyInstaller --clean --noconfirm "$root\build\HM-Bar.spec"
if ($LASTEXITCODE -ne 0) { throw "Island build failed ($LASTEXITCODE)." }
Sign-Binary "$root\dist\HM-Bar.exe"

# 2. Build slim HM-Bar-Settings.exe shim (~7 MB)
& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --specpath "build" --name HM-Bar-Settings --icon "$ico" --version-file "$vSettings" `
    --exclude-module PyQt6 --exclude-module winsdk --exclude-module PIL `
    --exclude-module psutil --exclude-module qtawesome --exclude-module requests `
    "$root\setup\settings_shim.py"
if ($LASTEXITCODE -ne 0) { throw "Settings shim build failed ($LASTEXITCODE)." }
Sign-Binary "$root\dist\HM-Bar-Settings.exe"

# 3. Build slim HM-Bar-Uninstall.exe
& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --specpath "build" --paths "$root" --name HM-Bar-Uninstall --icon "$ico" --version-file "$vUninst" `
    --exclude-module PyQt6 --exclude-module winsdk --exclude-module PIL `
    --exclude-module psutil --exclude-module qtawesome --exclude-module requests `
    "$root\setup\uninstaller.py"
if ($LASTEXITCODE -ne 0) { throw "Uninstaller build failed ($LASTEXITCODE)." }
Sign-Binary "$root\dist\HM-Bar-Uninstall.exe"

# 4. Pack payload.zip (LZMA) and build pruned HM-Bar-Setup.exe
$payloadZip = Join-Path $root "build\payload.zip"
& $python -c "import zipfile; z = zipfile.ZipFile(r'$payloadZip', 'w', compression=zipfile.ZIP_LZMA, compresslevel=9); [z.write(f'dist/{n}', n) for n in ('HM-Bar.exe','HM-Bar-Settings.exe','HM-Bar-Uninstall.exe')]; z.close()"
if ($LASTEXITCODE -ne 0) { throw "Payload archive failed ($LASTEXITCODE)." }

& $python -m PyInstaller.utils.cliutils.makespec --noconsole --onefile `
    --specpath "build" --paths "$root" --name HM-Bar-Setup --icon "$ico" --version-file "$vSetup" `
    --exclude-module winsdk --exclude-module PIL --exclude-module psutil `
    --exclude-module qtawesome --exclude-module requests --exclude-module PyQt6.QtNetwork `
    --exclude-module PyQt6.QtOpenGL --exclude-module PyQt6.QtOpenGLWidgets `
    --add-data "$ico;assets" `
    --add-data "$payloadZip;payload" `
    "$root\setup\setup_wizard.py"
if ($LASTEXITCODE -ne 0) { throw "Setup spec failed ($LASTEXITCODE)." }
& $python "$root\setup\trim_spec.py" "$root\build\HM-Bar-Setup.spec" --setup
& $python -m PyInstaller --clean --noconfirm --distpath "$root\setup" "$root\build\HM-Bar-Setup.spec"
if ($LASTEXITCODE -ne 0) { throw "Setup wizard build failed ($LASTEXITCODE)." }
Sign-Binary "$root\setup\HM-Bar-Setup.exe"

Copy-Item -Force "$root\setup\HM-Bar-Setup.exe" "$root\dist\HM-Bar-Setup.exe"
if ($tempPfx -and (Test-Path $tempPfx)) { Remove-Item -Force $tempPfx }

# Generate SHA256SUMS.txt manifest for verified downloads
$sumLines = @("HM-Bar.exe", "HM-Bar-Settings.exe", "HM-Bar-Uninstall.exe", "HM-Bar-Setup.exe") | ForEach-Object {
    $h = (Get-FileHash -Algorithm SHA256 "$root\dist\$_").Hash.ToLower()
    "$h  $_"
}
Set-Content -Path "$root\dist\SHA256SUMS.txt" -Value $sumLines -Encoding utf8

Write-Host "Built pruned EXEs + PE VersionInfo + SHA256SUMS.txt in dist\ and HM-Bar-Setup.exe in setup\."
