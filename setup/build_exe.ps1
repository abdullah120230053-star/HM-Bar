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

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --specpath "build" --name HM-Bar --icon "$ico" `
    --collect-all winsdk --collect-all qtawesome `
    --hidden-import winsdk.windows.ui.notifications.management `
    --hidden-import settings_app --hidden-import island_panels --hidden-import PyQt6.QtNetwork `
    --add-data "$cfg;." `
    --add-data "$ico;assets" "$root\main.py"
if ($LASTEXITCODE -ne 0) { throw "Island build failed ($LASTEXITCODE)." }

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --specpath "build" --name HM-Bar-Settings --icon "$ico" `
    --exclude-module PyQt6 --exclude-module winsdk --exclude-module PIL `
    --exclude-module psutil --exclude-module qtawesome --exclude-module requests `
    "$root\setup\settings_shim.py"
if ($LASTEXITCODE -ne 0) { throw "Settings shim build failed ($LASTEXITCODE)." }

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --specpath "build" --paths "$root" --name HM-Bar-Uninstall --icon "$ico" `
    --exclude-module PyQt6 --exclude-module winsdk --exclude-module PIL `
    --exclude-module psutil --exclude-module qtawesome --exclude-module requests `
    "$root\setup\uninstaller.py"
if ($LASTEXITCODE -ne 0) { throw "Uninstaller build failed ($LASTEXITCODE)." }

$payloadZip = Join-Path $root "build\payload.zip"
& $python -c "import zipfile; z = zipfile.ZipFile(r'$payloadZip', 'w', compression=zipfile.ZIP_LZMA, compresslevel=9); [z.write(f'dist/{n}', n) for n in ('HM-Bar.exe','HM-Bar-Settings.exe','HM-Bar-Uninstall.exe')]; z.close()"
if ($LASTEXITCODE -ne 0) { throw "Payload archive failed ($LASTEXITCODE)." }

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --specpath "build" --paths "$root" --distpath "$root\setup" --name HM-Bar-Setup --icon "$ico" `
    --exclude-module winsdk --exclude-module PIL --exclude-module psutil `
    --exclude-module qtawesome --exclude-module requests --exclude-module PyQt6.QtNetwork `
    --add-data "$ico;assets" `
    --add-data "$payloadZip;payload" `
    "$root\setup\setup_wizard.py"
if ($LASTEXITCODE -ne 0) { throw "Setup wizard build failed ($LASTEXITCODE)." }

Copy-Item -Force (Join-Path $root "setup\HM-Bar-Setup.exe") (Join-Path $root "dist\HM-Bar-Setup.exe")
Write-Host "Built HM-Bar.exe, HM-Bar-Settings.exe, HM-Bar-Uninstall.exe in dist\ and HM-Bar-Setup.exe in setup\ & dist\."
