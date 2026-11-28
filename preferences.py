import json
import os
import subprocess
import time
import winreg
from pathlib import Path
from tempfile import NamedTemporaryFile

PROFILE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DynamicIslandPro"
PREFERENCES = PROFILE / "preferences.json"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTOSTART_NAME = "DynamicIslandPro"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\HM-Bar"


def read_json(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def save_preferences(changes):
    PROFILE.mkdir(parents=True, exist_ok=True)
    data = {**read_json(PREFERENCES), **changes}
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=PROFILE, delete=False) as file:
        temporary = Path(file.name)
        json.dump(data, file, indent=2)
    try:
        temporary.replace(PREFERENCES)
    finally:
        temporary.unlink(missing_ok=True)


def is_autostart_enabled(fallback: bool = False) -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, AUTOSTART_NAME)
            return True
    except OSError:
        return bool(fallback)


def set_autostart_enabled(enabled: bool, command: str = ""):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            winreg.SetValueEx(key, AUTOSTART_NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, AUTOSTART_NAME)
            except FileNotFoundError:
                pass


def stop_hm_bar_processes():
    """Terminate running HM-Bar executables cleanly before install or uninstall."""
    for exe in ("HM-Bar.exe", "HM-Bar-Settings.exe"):
        subprocess.run(
            ["taskkill", "/F", "/IM", exe],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    time.sleep(0.35)
