import subprocess
import sys
from pathlib import Path


def main():
    if getattr(sys, "frozen", False):
        main_exe = Path(sys.executable).with_name("HM-Bar.exe")
        if main_exe.is_file():
            subprocess.Popen([str(main_exe), "--settings"])
            return
    root = Path(__file__).resolve().parent.parent
    subprocess.Popen([sys.executable, str(root / "settings_app.py")])


if __name__ == "__main__":
    main()
