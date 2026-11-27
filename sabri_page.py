import json
import math
import os
import subprocess
import time
from pathlib import Path

import qtawesome as qta
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget


class SabriPage(QWidget):
    """Display the same local focus timer and next prayer as Sabri."""

    def __init__(self, parent=None, path=None):
        super().__init__(parent)
        profile = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        self.path = path or profile / "Sabri" / "hm-bar.json"
        self.setObjectName("sabriPage")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame(objectName="Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        self.heading = QLabel("Sabri · صبري")
        self.heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heading.setStyleSheet("font-size: 20px; font-weight: 700;")
        layout.addWidget(self.heading)

        self.clock = QLabel("--:--")
        self.clock.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.clock.setStyleSheet("font-size: 48px; font-weight: 700;")
        layout.addWidget(self.clock)

        self.status = QLabel(objectName="MutedLabel")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.prayer = QLabel()
        self.prayer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.prayer.setStyleSheet("font-size: 13px; font-weight: 600;")
        layout.addWidget(self.prayer)

        button = QPushButton("Open Sabri focus", icon=qta.icon("mdi.open-in-new", color="#0d1320"))
        button.setObjectName("PrimaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(self.open_sabri)
        layout.addWidget(button)

        outer.addWidget(card)
        outer.addStretch()

        self.refresh_timer = QTimer(self, interval=1000)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start()
        self.refresh()

    def snapshot(self):
        try:
            if self.path.stat().st_size > 4096:
                return None
            data = json.loads(self.path.read_text(encoding="utf-8"))
            published = float(data["updatedAt"]) / 1000
            if data.get("version") == 1 and abs(time.time() - published) < 45:
                return data
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        return None

    def refresh(self):
        data = self.snapshot()
        if data is None:
            self.clock.setText("--:--")
            self.status.setText("In Sabri Settings, enable “Show timer and next prayer in HM-Bar.”")
            self.prayer.clear()
            return
        timer = data.get("timer", {})
        if not isinstance(timer, dict):
            timer = {}
        state = timer.get("status")
        phase = {"focus": "Focus", "short": "Short break", "long": "Long break"}.get(timer.get("phase"), "Focus")
        try:
            milliseconds = float(timer.get("remainingMs", 0))
            if state == "running":
                milliseconds = float(timer["endsAt"]) - time.time() * 1000
            remaining = max(0, min(86400, math.ceil(milliseconds / 1000)))
        except (ValueError, TypeError, OverflowError, KeyError):
            remaining = 0
        minutes, seconds = divmod(remaining, 60)
        self.clock.setText(f"{minutes:02}:{seconds:02}")
        self.status.setText(f"{phase} · {str(state or 'idle').title()}")
        prayer = data.get("nextPrayer")
        if isinstance(prayer, dict):
            try:
                name = {"fajr": "Fajr", "dhuhr": "Dhuhr", "asr": "Asr", "maghrib": "Maghrib", "isha": "Isha"}.get(prayer["name"])
                if name and isinstance(prayer.get("display"), str):
                    self.prayer.setText(f"Next prayer · {name} {prayer['display']}")
                    return
            except (KeyError, ValueError, TypeError):
                pass
        self.prayer.clear()

    def open_sabri(self):
        try:
            os.startfile("sabri://focus")
            return
        except OSError:
            pass
        local = Path(__file__).resolve().parent.parent / "Sabri" / "release" / "win-unpacked" / "Sabri.exe"
        if local.is_file():
            try:
                subprocess.Popen([str(local), "sabri://focus"], creationflags=subprocess.CREATE_NO_WINDOW)
                return
            except OSError:
                pass
        self.status.setText("Install Sabri to open it from HM-Bar.")
