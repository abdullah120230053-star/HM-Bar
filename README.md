<div align="center">

# HM-Bar

**Music, live widgets, desktop tools, notifications, and phone transfers — floating cleanly at the top of Windows.**

[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011%20x64-0078D6?style=for-the-badge&logo=windows11&logoColor=white)](https://github.com/abdullah120230053-star/HM-Bar/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.11%20%2B%20PyQt6-4B8BBE?style=for-the-badge&logo=python&logoColor=white)](#build-from-source)
[![Installer](https://img.shields.io/badge/Setup-HM--Bar--Setup.exe-65e6b7?style=for-the-badge)](#get-started)

[Get Started](#get-started) • [Showcase](#showcase) • [Gestures](#gestures--shortcuts) • [Features](#what-you-can-do-with-hm-bar) • [AirPad & Sabri](#integrations) • [Build](#build-from-source)

<br/>

![HM-Bar hero animated tour showcasing the floating pill, on-scroll widgets, music controls, shortcuts, and Notch Nook style](docs/assets/hm-bar-hero-tour.gif)

</div>

---

## Showcase

<table>
  <tr>
    <td width="50%" align="center">
      <b>Live Media, Seek Bar & App Grid</b><br/><br/>
      <img src="docs/assets/hm-bar-in-action.gif" alt="Animated HM-Bar tour showing song controls, seek bar, and app grid" />
    </td>
    <td width="50%" align="center">
      <b>Themes, Liquid Glass & Notch Nook</b><br/><br/>
      <img src="docs/assets/hm-bar-settings.gif" alt="Animated appearance tour cycling through Obsidian, Aurora Notch Nook, and Orchid Liquid Glass" />
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <b>Instant Alerts, Panels & Orbiting Controls</b><br/><br/>
      <img src="docs/assets/hm-bar-features-reel.gif" alt="Animated feature reel showing instant notifications, Caps/Num lock, weather, calendar, and orbiting controls" />
    </td>
    <td width="50%" align="center">
      <b>Modern Sidebar Workspace, Settings & Setup</b><br/><br/>
      <img src="docs/assets/hm-bar-modern-suite.gif" alt="Animated tour of the searchable 4x4 App Launcher, Sidebar Workspace, Settings, and Setup Wizard" />
    </td>
  </tr>
</table>

<details>
<summary><b>Browse Individual Showcase Slides (from <code>src/</code>)</b></summary>
<br/>

| Floating Island & Styles | On-Scroll Widgets & Controls |
| :---: | :---: |
| ![Dynamic Island for Windows](src/Dynamic%20Island1.jpg) | ![On-Scroll Widgets](src/Dynamic%20Island3.jpg) |
| ![Music Controls and Lyrics](src/Dynamic%20Island4.jpg) | ![Basic Controls](src/Dynamic%20Island5.jpg) |
| ![Notch Nook Style](src/Notch_Nook.jpg) | ![Feature Highlights](src/Dynamic%20Island%203.jpg) |

</details>

---

## Get Started

### Option 1: Windows Setup Installer (recommended)

1. Download **HM-Bar-Setup.exe** from the [latest Windows x64 release](https://github.com/abdullah120230053-star/HM-Bar/releases/latest).
2. Run **HM-Bar-Setup.exe** to install **HM-Bar** and **HM-Bar Settings**, create Start Menu / Desktop shortcuts, optionally enable Windows startup, and register the native Windows uninstaller.

### Option 2: Portable Executables

1. Download **HM-Bar.exe** and **HM-Bar-Settings.exe** from the [latest Windows x64 release](https://github.com/abdullah120230053-star/HM-Bar/releases/latest).
2. Keep both executables in the same folder and launch **HM-Bar.exe**.
3. Double-click the island (or right-click the **system tray icon**) and open **Settings** to customize everything live.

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
| **Music & Synced Lyrics** | Shows current track, artwork, play/pause/skip, and an interactive seek bar. Prioritizes **Spotify** when selected, animates cover art (`1–8s` intro), and syncs `.lrc` lyrics inside the island. |
| **Appearance & Motion** | Choose **Obsidian**, **Aurora**, **Midnight**, **Ember**, or **Orchid** (or any custom accent), switch between **Default**, **Liquid Glass**, and **Notch Nook**, and pick **Fluid Blobs**, **Glow Sweep**, **Neon Border**, or **Off** media effects. |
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

To build `HM-Bar.exe`, `HM-Bar-Settings.exe`, `HM-Bar-Uninstall.exe`, and `HM-Bar-Setup.exe` into `dist/`:

```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

Local settings, notes, stashed images, and preferences live under `%LOCALAPPDATA%\DynamicIslandPro`. See [PRO.md](PRO.md) for the complete user guide.

---

## Credits

HM-Bar is based on [rajsriv/dynamic-island-for-windows](https://github.com/rajsriv/dynamic-island-for-windows) (commit `b4bce08`). Feature research included [NotchIsland](https://github.com/Brozovec/NotchIsland-Windows) and [Peak](https://github.com/AinzDerErste/Peak).
