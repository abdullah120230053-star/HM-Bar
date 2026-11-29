<div align="center">

<h1><img src="docs/assets/hm-bar-logo.png" alt="HM-Bar logo" width="38" height="38" align="absmiddle" />&nbsp; HM-Bar</h1>

**Music, live widgets, desktop tools, notifications, and phone transfers — floating cleanly at the top of Windows.**

[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011%20x64-0078D6?style=for-the-badge&logo=windows11&logoColor=white)](https://github.com/abdullah120230053-star/HM-Bar/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.11%20%2B%20PyQt6-4B8BBE?style=for-the-badge&logo=python&logoColor=white)](#build-from-source)
[![Installer](https://img.shields.io/badge/Setup-HM--Bar--Setup.exe-65e6b7?style=for-the-badge)](#get-started)

[Get Started](#get-started) • [Showcase](#showcase) • [Gestures](#gestures--shortcuts) • [Features](#what-you-can-do-with-hm-bar) • [AirPad & Sabri](#integrations) • [Build](#build-from-source)

<br/>

![HM-Bar hero animated tour showcasing the 8 cinematic character & artwork themes with the Arctic Cyan studio header](docs/assets/hm-bar-hero-tour.gif)

</div>

---

## Showcase

<table>
  <tr>
    <td width="50%" align="center">
      <b>Battery %, Plug/Unplug Surge &amp; LRCLIB Synced Lyrics</b><br/><br/>
      <img src="docs/assets/hm-bar-in-action.gif" alt="Animated HM-Bar preview showing live BatteryMeter % wave, teal charge surge, amber unplug pulse, and LRCLIB timestamped synced lyrics" />
    </td>
    <td width="50%" align="center">
      <b>20 Themes, Arctic Cyan Settings &amp; Power Preview</b><br/><br/>
      <img src="docs/assets/hm-bar-settings.gif" alt="Animated appearance tour cycling through Spider-Man, Doctor Strange, Iron Man, Batman, Formula 1, Anime, None, and Startup power preview" />
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <b>Scrollable Panels, 4×4 Launcher & Workspace</b><br/><br/>
      <img src="docs/assets/hm-bar-features-reel.gif" alt="Animated feature reel showing performance, weather, calendar, month progress, searchable 4x4 launcher, and sidebar workspace" />
    </td>
    <td width="50%" align="center">
      <b>Arctic Cyan UI, Abstract Horizon Notch Icon & Setup</b><br/><br/>
      <img src="docs/assets/hm-bar-arctic-studio.png" alt="Arctic Cyan Settings studio, Abstract Horizon Notch icon sizes, and native Windows Setup Wizard" />
    </td>
  </tr>
</table>

---

## Get Started

### Option 1: Windows Setup Installer (recommended)

1. Download **HM-Bar-Setup.exe** from the [latest Windows x64 release](https://github.com/abdullah120230053-star/HM-Bar/releases/latest) (optionally verify it with `SHA256SUMS.txt`).
2. Launch **HM-Bar-Setup.exe** and follow the 4-step Arctic Cyan wizard:
   - **1. Welcome**: Review the included features and click **Continue**.
   - **2. Options**: Pick your install folder (defaults to `%LOCALAPPDATA%\Programs\HM-Bar`) and choose **Start Menu shortcuts**, **Desktop shortcut**, and **Start HM-Bar with Windows**.
   - **3. Install**: Extracts **HM-Bar.exe**, **HM-Bar-Settings.exe**, and registers the native Windows uninstaller (`HM-Bar-Uninstall.exe`).
   - **4. Ready**: Launch **HM-Bar** immediately or open **HM-Bar Settings** to pick your theme.

### Option 2: Portable Executables

1. Download **HM-Bar.exe** and **HM-Bar-Settings.exe** from the [latest Windows x64 release](https://github.com/abdullah120230053-star/HM-Bar/releases/latest).
2. Keep both executables in the same folder and run **HM-Bar.exe**.
3. Double-click the island (or right-click the **Abstract Horizon Notch** tray icon) to open **Launcher**, **Workspace**, or **Settings** live.

---

## Gestures & Shortcuts

| Gesture / Key | Action |
| --- | --- |
| **Hover** | Expand the active island panel. |
| **Scroll** | Cycle smoothly through Performance, Music, Weather, Calendar, Month, and Quick Basics. |
| **Double-click** | Open the searchable 4×4 **App Launcher**. |
| **Middle-click** | Jump straight to **Clipboard History** in the Workspace. |
| **Right-click / Tray** | Open Launcher, Workspace, Settings, Notifications, Theme switcher, or Quit. |
| **Drag & Drop** | Drop files, screenshots, or web links directly onto the island to stash them in **File Shelf**. |
| **Ctrl + H** | Globally hide or restore the island from anywhere in Windows. |

---

## What You Can Do With HM-Bar

| Area | Highlights |
| --- | --- |
| **Music & Synced Lyrics** | Shows current track, artwork, play/pause/skip, and an interactive seek bar. Prioritizes **Spotify** when selected, animates cover art (`1–8s` intro), and syncs timestamped `.lrc` lyrics via **LRCLIB** locked to your Windows playback position — even when paused or scrubbed. |
| **20 Themes & Motion** | Built with an **Arctic Cyan** studio UI (`#0B0F17` carbon slate, `#00E5FF → #3B82F6` accents) and crisp **Abstract Horizon Notch** tray icon. **None** is the clean neutral default; choose any of **20 themes** including **8 cinematic camera-motion reels** (`Formula 1`, `Anime`, `Spider-Man`, `Doctor Strange`, `Iron Man`, `Batman`, `Joker`, `Robin`) plus `Obsidian`, `Cyberpunk`, `Aurora`, `Solar Flare`, `Midnight`, `Matrix`, `Ocean Wave`, `Synthwave`, `Sakura`, `Thunder`, `Galaxy`, or any custom accent. |
| **Charging & Power Surge** | Toggle **Show Charging %** for a live `BatteryMeter` in the island with directional **teal charge-in** and **amber unplug** rim waves. In **Settings → Startup**, pick any sample battery percentage and click **Plug in** or **Unplug** to preview the surge live. |
| **Sidebar Workspace** | Clean left-rail desktop companion housing **Focus Timer** (synced to the collapsed island), auto-saving **Notes**, drag-and-drop **File Shelf**, **AirPad**, **Desktop Tools**, **Clipboard**, **Notifications**, and **Sabri**. |
| **Desktop Tools** | Screen **Color Picker**, local **Windows OCR** text snip, unscaled window **Snap Left / Right**, **Meeting Timer**, battery & camera/mic privacy indicators, **Git status**, **npm build**, and **Docker** container status. |
| **Windows Notifications** | Displays live Windows toast alerts (including Gmail & WhatsApp Web detection) with optional message preview masking and an in-memory 20-item history. |
| **Weather & Telemetry** | Live forecast for any chosen city plus real-time CPU, RAM, disk, and network throughput. |

---

## Integrations

### AirPad (Phone Companion)
1. Open **AirPad for Windows** and **HM-Bar** on the same PC.
2. Pair your phone with AirPad's existing QR code (no second QR needed).
3. Double-click HM-Bar and choose **AirPad** to browse received files, add them to **File Shelf**, or offer shelf files and clipboard text/images to your phone.

### Sabri
Enable *"Show timer and next prayer in HM-Bar"* in Sabri Settings, then open the **Sabri** tab in the HM-Bar Launcher or Workspace to mirror the active focus/break countdown and next prayer time.

---

## Build From Source

Requires **Windows x64**, **Python 3.11**, and [uv](https://docs.astral.sh/uv/):

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

To build `HM-Bar.exe`, `HM-Bar-Settings.exe`, `HM-Bar-Uninstall.exe`, `HM-Bar-Setup.exe`, and `SHA256SUMS.txt` (with pruned binaries and Windows PE metadata into `setup\` and `dist\`):

```powershell
powershell -ExecutionPolicy Bypass -File .\setup\build_exe.ps1
```

To verify downloaded binaries against `SHA256SUMS.txt`: `Get-FileHash -Algorithm SHA256 HM-Bar-Setup.exe`. For Authenticode CI signing in GitHub Releases, configure repository secrets `WINDOWS_PFX_BASE64` and `WINDOWS_PFX_PASSWORD` (or pass `-SelfSign` / `-PfxPath` locally).

Local settings, notes, stashed images, and preferences live under `%LOCALAPPDATA%\DynamicIslandPro`.

---
