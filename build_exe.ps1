$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
# Prevent PyInstaller from resolving app DLLs against unrelated desktop runtimes.
$env:Path = (($env:Path -split ';') | Where-Object { $_ -notmatch '[\\/]codex-runtimes[\\/]' }) -join ';'
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

& $python app_icon.py
if ($LASTEXITCODE -ne 0) { throw "Icon generation failed ($LASTEXITCODE)." }

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --name HM-Bar --icon "assets\hm-bar.ico" `
    --collect-all winsdk --collect-all qtawesome `
    --hidden-import winsdk.windows.ui.notifications.management `
    --add-data "config.json;." `
    --add-data "assets\hm-bar.ico;assets" main.py
if ($LASTEXITCODE -ne 0) { throw "Island build failed ($LASTEXITCODE)." }

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --name HM-Bar-Settings --icon "assets\hm-bar.ico" `
    --collect-all qtawesome `
    --add-data "assets\hm-bar.ico;assets" settings_app.py
if ($LASTEXITCODE -ne 0) { throw "Settings build failed ($LASTEXITCODE)." }

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --name HM-Bar-Uninstall --icon "assets\hm-bar.ico" `
    --exclude-module PyQt6 --exclude-module winsdk --exclude-module PIL `
    --exclude-module psutil --exclude-module qtawesome --exclude-module requests `
    uninstaller.py
if ($LASTEXITCODE -ne 0) { throw "Uninstaller build failed ($LASTEXITCODE)." }

& $python -m PyInstaller --clean --noconfirm --noconsole --onefile `
    --name HM-Bar-Setup --icon "assets\hm-bar.ico" `
    --exclude-module winsdk --exclude-module PIL --exclude-module psutil `
    --exclude-module qtawesome --exclude-module requests `
    --add-data "assets\hm-bar.ico;assets" `
    --add-data "dist\HM-Bar.exe;payload" `
    --add-data "dist\HM-Bar-Settings.exe;payload" `
    --add-data "dist\HM-Bar-Uninstall.exe;payload" `
    setup_wizard.py
if ($LASTEXITCODE -ne 0) { throw "Setup wizard build failed ($LASTEXITCODE)." }

Write-Host "Built HM-Bar.exe, HM-Bar-Settings.exe, HM-Bar-Uninstall.exe, and HM-Bar-Setup.exe in dist."
