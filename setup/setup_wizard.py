import os
import shutil
import subprocess
import sys
import winreg
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if not getattr(sys, "frozen", False) and str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QProgressBar, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from app_icon import get_app_icon, resource_path
from preferences import UNINSTALL_KEY, set_autostart_enabled, stop_hm_bar_processes

APP_NAME = "HM-Bar"
APP_VERSION = "1.1.0"
PUBLISHER = "HM-Bar Contributors"


def default_install_dir() -> Path:
    local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return local / "Programs" / "HM-Bar"


def create_shortcut(link_path: Path, target_path: Path, icon_path: Path, working_dir: Path, description: str):
    link_path.parent.mkdir(parents=True, exist_ok=True)
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$sc = $ws.CreateShortcut('{str(link_path).replace(chr(39), chr(39)*2)}'); "
        f"$sc.TargetPath = '{str(target_path).replace(chr(39), chr(39)*2)}'; "
        f"$sc.WorkingDirectory = '{str(working_dir).replace(chr(39), chr(39)*2)}'; "
        f"$sc.IconLocation = '{str(icon_path).replace(chr(39), chr(39)*2)}'; "
        f"$sc.Description = '{description.replace(chr(39), chr(39)*2)}'; "
        "$sc.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


class InstallWorker(QThread):
    progress = pyqtSignal(int, str)
    finished_ok = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, install_dir: Path, start_menu: bool, desktop: bool, autostart: bool):
        super().__init__()
        self.install_dir = install_dir
        self.start_menu = start_menu
        self.desktop = desktop
        self.autostart = autostart

    def run(self):
        try:
            self.progress.emit(10, "Closing any running HM-Bar instances…")
            stop_hm_bar_processes()

            self.install_dir.mkdir(parents=True, exist_ok=True)
            payload_dir = resource_path("payload")
            if not payload_dir.is_dir():
                payload_dir = Path(__file__).resolve().parent.parent / "dist"

            zip_payload = payload_dir / "payload.zip"
            if zip_payload.is_file():
                self.progress.emit(35, "Extracting HM-Bar application suite…")
                with zipfile.ZipFile(zip_payload, "r") as zf:
                    for idx, name in enumerate(("HM-Bar.exe", "HM-Bar-Settings.exe", "HM-Bar-Uninstall.exe"), start=1):
                        if name not in zf.namelist():
                            raise FileNotFoundError(f"Missing installer payload file: {name}")
                        self.progress.emit(25 + idx * 16, f"Extracting {name}…")
                        zf.extract(name, self.install_dir)
            else:
                files = [
                    (payload_dir / "HM-Bar.exe", self.install_dir / "HM-Bar.exe", 35, "Installing HM-Bar.exe…"),
                    (payload_dir / "HM-Bar-Settings.exe", self.install_dir / "HM-Bar-Settings.exe", 60, "Installing HM-Bar-Settings.exe…"),
                    (payload_dir / "HM-Bar-Uninstall.exe", self.install_dir / "HM-Bar-Uninstall.exe", 72, "Installing uninstaller…"),
                ]
                for src, dst, pct, msg in files:
                    if not src.is_file():
                        raise FileNotFoundError(f"Missing installer payload file: {src.name}")
                    self.progress.emit(pct, msg)
                    shutil.copy2(src, dst)

            ico_src = resource_path("assets/hm-bar.ico")
            ico_dst = self.install_dir / "hm-bar.ico"
            if ico_src.is_file():
                shutil.copy2(ico_src, ico_dst)

            icon_target = ico_dst if ico_dst.is_file() else (self.install_dir / "HM-Bar.exe")
            app_exe = self.install_dir / "HM-Bar.exe"
            settings_exe = self.install_dir / "HM-Bar-Settings.exe"
            uninstall_exe = self.install_dir / "HM-Bar-Uninstall.exe"

            self.progress.emit(82, "Creating Windows shortcuts…")
            if self.start_menu:
                sm_dir = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "HM-Bar"
                create_shortcut(sm_dir / "HM-Bar.lnk", app_exe, icon_target, self.install_dir, "Launch HM-Bar")
                create_shortcut(sm_dir / "HM-Bar Settings.lnk", settings_exe, icon_target, self.install_dir, "Customize HM-Bar")
                create_shortcut(sm_dir / "Uninstall HM-Bar.lnk", uninstall_exe, icon_target, self.install_dir, "Uninstall HM-Bar")

            if self.desktop:
                desktop_dir = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
                create_shortcut(desktop_dir / "HM-Bar.lnk", app_exe, icon_target, self.install_dir, "Launch HM-Bar")

            self.progress.emit(92, "Registering application with Windows…")
            total_kb = sum(
                (self.install_dir / name).stat().st_size
                for name in ("HM-Bar.exe", "HM-Bar-Settings.exe", "HM-Bar-Uninstall.exe")
                if (self.install_dir / name).is_file()
            ) // 1024
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
                winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
                winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
                winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, PUBLISHER)
                winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, str(icon_target))
                winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(self.install_dir))
                winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{uninstall_exe}"')
                winreg.SetValueEx(key, "QuietUninstallString", 0, winreg.REG_SZ, f'"{uninstall_exe}" --quiet')
                winreg.SetValueEx(key, "EstimatedSize", 0, winreg.REG_DWORD, int(total_kb))
                winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
                winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)

            set_autostart_enabled(self.autostart, f'"{app_exe}"')

            self.progress.emit(100, "Installation complete.")
            self.finished_ok.emit()
        except Exception as error:
            self.failed.emit(str(error))


SETUP_STYLE = """
QWidget {
    background: #0B0F17;
    color: #F0F6FC;
    font-family: 'Segoe UI', sans-serif;
    font-size: 13px;
}
QLabel { background: transparent; }
QLabel#Hero {
    font-family: 'Segoe UI', sans-serif;
    font-size: 24px;
    font-weight: 700;
    color: #F0F6FC;
    letter-spacing: -0.3px;
}
QLabel#Sub { color: #8B9BB4; font-size: 13px; }
QLabel#StepPill {
    background: #131A26;
    color: #8B9BB4;
    border: 1px solid #1E293B;
    border-radius: 10px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#StepPillActive {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0, 229, 255, 36), stop:1 rgba(59, 130, 246, 44));
    color: #F0F6FC;
    border: 1px solid #00E5FF;
    border-radius: 10px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 700;
}
QFrame#Card {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #172030, stop:0.18 #131A26, stop:1 #0F1520);
    border: 1px solid #1E293B;
    border-top-color: rgba(0, 229, 255, 42);
    border-radius: 16px;
}
QLineEdit {
    background: #090D14;
    color: #F0F6FC;
    border: 1px solid #1E293B;
    border-radius: 10px;
    padding: 9px 12px;
}
QLineEdit:focus { border-color: #00E5FF; }
QPushButton {
    background: #131A26;
    color: #F0F6FC;
    border: 1px solid #1E293B;
    border-top-color: rgba(240, 246, 252, 24);
    border-radius: 10px;
    padding: 8px 16px;
    font-weight: 600;
    outline: none;
}
QPushButton:hover { border-color: #00E5FF; background: #182233; }
QPushButton#Primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00E5FF, stop:1 #3B82F6);
    color: #06101B;
    border: none;
    font-weight: 700;
}
QPushButton#Primary:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4CEEFF, stop:1 #60A5FA);
}
QPushButton:disabled { opacity: 0.45; }
QCheckBox { spacing: 10px; padding: 4px 0; color: #F0F6FC; }
QCheckBox::indicator {
    width: 18px; height: 18px; border-radius: 6px;
    border: 1px solid #1E293B; background: #090D14;
}
QCheckBox::indicator:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00E5FF, stop:1 #3B82F6);
    border: 1px solid #00E5FF;
}
QProgressBar {
    background: #090D14;
    border: 1px solid #1E293B;
    border-radius: 7px;
    height: 13px;
    text-align: center;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00E5FF, stop:1 #3B82F6);
    border-radius: 6px;
}
"""


class SetupWizard(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"HM-Bar Setup · v{APP_VERSION}")
        self.setWindowIcon(get_app_icon())
        self.setFixedSize(640, 470)
        self.setStyleSheet(SETUP_STYLE)
        self.worker = None

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(14)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(get_app_icon().pixmap(48, 48))
        header.addWidget(icon_lbl)
        h_text = QVBoxLayout()
        h_text.setSpacing(2)
        h_text.addWidget(QLabel(f"{APP_NAME} Setup", objectName="Hero"))
        h_text.addWidget(QLabel(f"Version {APP_VERSION} · Windows x64 Desktop Companion", objectName="Sub"))
        header.addLayout(h_text, 1)
        root.addLayout(header)

        steps_row = QHBoxLayout()
        steps_row.setSpacing(6)
        self.step_pills = []
        for idx, name in enumerate(("1. Welcome", "2. Options", "3. Install", "4. Ready"), start=0):
            pill = QLabel(name)
            self.step_pills.append(pill)
            steps_row.addWidget(pill)
        steps_row.addStretch()
        root.addLayout(steps_row)

        self.pages = QStackedWidget()
        root.addWidget(self.pages, 1)

        # Page 0: Welcome
        p0 = QFrame(objectName="Card")
        l0 = QVBoxLayout(p0)
        l0.setContentsMargins(22, 20, 22, 20)
        l0.setSpacing(10)
        l0.addWidget(QLabel("<b>Welcome to HM-Bar</b>"))
        desc = QLabel(
            "This 4-step wizard installs HM-Bar and HM-Bar Settings for your Windows account.\n\n"
            "Included in this release:\n"
            "  • Arctic Cyan Studio UI & crisp Abstract Horizon Notch system tray icon\n"
            "  • 20 Themes (including 8 cinematic character reels & clean None default) + 3 shapes\n"
            "  • Now Playing controls, LRCLIB timestamped synced lyrics & BatteryMeter power surge\n"
            "  • Sidebar Workspace: Focus timer, Notes, File Shelf, AirPad, Desktop Tools & Sabri\n"
            "  • Windows toast notification feed, global Ctrl+H toggle & native uninstaller"
        )
        desc.setWordWrap(True)
        l0.addWidget(desc)
        l0.addStretch()
        self.pages.addWidget(p0)

        # Page 1: Options
        p1 = QFrame(objectName="Card")
        l1 = QVBoxLayout(p1)
        l1.setContentsMargins(22, 20, 22, 20)
        l1.setSpacing(12)
        l1.addWidget(QLabel("<b>Destination Folder</b>"))
        dir_row = QHBoxLayout()
        self.dir_input = QLineEdit(str(default_install_dir()))
        browse = QPushButton("Browse…")
        browse.clicked.connect(self.choose_dir)
        dir_row.addWidget(self.dir_input, 1)
        dir_row.addWidget(browse)
        l1.addLayout(dir_row)

        l1.addSpacing(4)
        l1.addWidget(QLabel("<b>Shortcuts & Startup</b>"))
        self.chk_start_menu = QCheckBox("Create Start Menu shortcuts")
        self.chk_start_menu.setChecked(True)
        self.chk_desktop = QCheckBox("Create Desktop shortcut")
        self.chk_desktop.setChecked(True)
        self.chk_autostart = QCheckBox("Start HM-Bar automatically with Windows")
        self.chk_autostart.setChecked(False)
        for chk in (self.chk_start_menu, self.chk_desktop, self.chk_autostart):
            l1.addWidget(chk)
        l1.addStretch()
        self.pages.addWidget(p1)

        # Page 2: Progress
        p2 = QFrame(objectName="Card")
        l2 = QVBoxLayout(p2)
        l2.setContentsMargins(22, 24, 22, 24)
        l2.setSpacing(14)
        l2.addWidget(QLabel("<b>Installing HM-Bar…</b>"))
        self.status_lbl = QLabel("Preparing installation…", objectName="Sub")
        l2.addWidget(self.status_lbl)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        l2.addWidget(self.progress)
        l2.addStretch()
        self.pages.addWidget(p2)

        # Page 3: Complete
        p3 = QFrame(objectName="Card")
        l3 = QVBoxLayout(p3)
        l3.setContentsMargins(22, 20, 22, 20)
        l3.setSpacing(12)
        l3.addWidget(QLabel("<b>HM-Bar is installed and ready</b>"))
        done_msg = QLabel("Press Ctrl+H at any time to hide or show the island, double-click it to open the App Launcher, or use the system tray icon.", objectName="Sub")
        done_msg.setWordWrap(True)
        l3.addWidget(done_msg)
        self.chk_launch = QCheckBox("Launch HM-Bar now")
        self.chk_launch.setChecked(True)
        self.chk_open_settings = QCheckBox("Open HM-Bar Settings to customize theme")
        self.chk_open_settings.setChecked(False)
        l3.addWidget(self.chk_launch)
        l3.addWidget(self.chk_open_settings)
        l3.addStretch()
        self.pages.addWidget(p3)

        footer = QHBoxLayout()
        self.btn_back = QPushButton("Back")
        self.btn_back.clicked.connect(self.go_back)
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.close)
        self.btn_next = QPushButton("Continue", objectName="Primary")
        self.btn_next.clicked.connect(self.go_next)
        footer.addWidget(self.btn_back)
        footer.addStretch()
        footer.addWidget(self.btn_cancel)
        footer.addWidget(self.btn_next)
        root.addLayout(footer)
        self._sync_buttons()

    def choose_dir(self):
        chosen = QFileDialog.getExistingDirectory(self, "Choose Installation Folder", self.dir_input.text())
        if chosen:
            path = Path(chosen)
            if path.name.lower() != "hm-bar":
                path = path / "HM-Bar"
            self.dir_input.setText(str(path))

    def _sync_buttons(self):
        idx = self.pages.currentIndex()
        for i, pill in enumerate(self.step_pills):
            pill.setObjectName("StepPillActive" if i == idx else "StepPill")
            pill.style().unpolish(pill)
            pill.style().polish(pill)
        self.btn_back.setVisible(idx == 1)
        self.btn_cancel.setVisible(idx < 3)
        self.btn_cancel.setEnabled(idx != 2)
        self.btn_next.setEnabled(idx != 2)
        self.btn_next.setText({0: "Continue", 1: "Install", 2: "Installing…", 3: "Finish"}[idx])

    def go_back(self):
        if self.pages.currentIndex() == 1:
            self.pages.setCurrentIndex(0)
            self._sync_buttons()

    def go_next(self):
        idx = self.pages.currentIndex()
        if idx == 0:
            self.pages.setCurrentIndex(1)
            self._sync_buttons()
        elif idx == 1:
            target = Path(self.dir_input.text().strip() or str(default_install_dir()))
            self.pages.setCurrentIndex(2)
            self._sync_buttons()
            self.worker = InstallWorker(
                target,
                self.chk_start_menu.isChecked(),
                self.chk_desktop.isChecked(),
                self.chk_autostart.isChecked(),
            )
            self.worker.progress.connect(self._on_progress)
            self.worker.finished_ok.connect(self._on_done)
            self.worker.failed.connect(self._on_failed)
            self.worker.start()
        elif idx == 3:
            target = Path(self.dir_input.text().strip() or str(default_install_dir()))
            if self.chk_launch.isChecked() and (target / "HM-Bar.exe").is_file():
                subprocess.Popen([str(target / "HM-Bar.exe")], cwd=str(target))
            if self.chk_open_settings.isChecked() and (target / "HM-Bar-Settings.exe").is_file():
                subprocess.Popen([str(target / "HM-Bar-Settings.exe")], cwd=str(target))
            self.close()

    def _on_progress(self, value: int, message: str):
        self.progress.setValue(value)
        self.status_lbl.setText(message)

    def _on_done(self):
        self.pages.setCurrentIndex(3)
        self._sync_buttons()

    def _on_failed(self, error: str):
        QMessageBox.critical(self, "Installation failed", error)
        self.pages.setCurrentIndex(1)
        self._sync_buttons()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("HM-Bar Setup")
    app.setFont(QFont("Segoe UI", 10))
    app.setWindowIcon(get_app_icon())
    wizard = SetupWizard()
    wizard.show()
    sys.exit(app.exec())
