import ctypes
import os
import shutil
import subprocess
import sys
import time
import winreg
from pathlib import Path

MB_YESNO = 0x04
MB_ICONQUESTION = 0x20
MB_ICONINFORMATION = 0x40
IDYES = 6

UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\HM-Bar"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def stop_running_apps():
    for exe in ("HM-Bar.exe", "HM-Bar-Settings.exe"):
        subprocess.run(
            ["taskkill", "/F", "/IM", exe],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    time.sleep(0.35)


def remove_shortcuts():
    start_menu = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "HM-Bar"
    if start_menu.exists():
        shutil.rmtree(start_menu, ignore_errors=True)
    desktop = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
    for name in ("HM-Bar.lnk", "HM-Bar Settings.lnk"):
        link = desktop / name
        if link.exists():
            try:
                link.unlink()
            except OSError:
                pass


def remove_registry_entries():
    for root_path, value_name in ((RUN_KEY, "DynamicIslandPro"),):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, root_path, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, value_name)
        except OSError:
            pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except OSError:
        pass


def schedule_self_cleanup(install_dir: Path):
    cmd = f'ping 127.0.0.1 -n 3 > nul & rmdir /s /q "{install_dir}"'
    subprocess.Popen(
        ["cmd.exe", "/c", cmd],
        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
        close_fds=True,
    )


def main():
    quiet = "--quiet" in sys.argv or "/S" in sys.argv
    user32 = ctypes.windll.user32
    if not quiet:
        choice = user32.MessageBoxW(
            None,
            "Are you sure you want to uninstall HM-Bar and remove its shortcuts?",
            "Uninstall HM-Bar",
            MB_YESNO | MB_ICONQUESTION,
        )
        if choice != IDYES:
            return

    install_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    stop_running_apps()
    remove_shortcuts()
    remove_registry_entries()

    for filename in ("HM-Bar.exe", "HM-Bar-Settings.exe", "hm-bar.ico"):
        target = install_dir / filename
        if target.exists():
            try:
                target.unlink()
            except OSError:
                pass

    if getattr(sys, "frozen", False):
        schedule_self_cleanup(install_dir)

    if not quiet:
        user32.MessageBoxW(
            None,
            "HM-Bar has been uninstalled from your computer.",
            "Uninstall HM-Bar",
            MB_ICONINFORMATION,
        )


if __name__ == "__main__":
    main()
