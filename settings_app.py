import subprocess
import sys
from pathlib import Path

import qtawesome as qta
from PyQt6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, pyqtProperty
from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QColorDialog, QComboBox, QFormLayout, QFrame,
    QGraphicsOpacityEffect, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QSpinBox, QTabWidget, QVBoxLayout, QWidget,
)

from app_icon import get_app_icon
from preferences import PROFILE, PREFERENCES, is_autostart_enabled, read_json, save_preferences, set_autostart_enabled
from themes import THEMES


class IslandPreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(196)
        self.surface = QColor("#101116")
        self.accent = QColor("#8bb6ff")
        self.shape = "Default"
        self._progress = 1.0
        self.motion = QPropertyAnimation(self, b"progress")
        self.motion.setDuration(410)
        self.motion.setEasingCurve(QEasingCurve.Type.OutCubic)

    @pyqtProperty(float)
    def progress(self):
        return self._progress

    @progress.setter
    def progress(self, value):
        self._progress = value
        self.update()

    def apply(self, surface, accent, shape, animate=True):
        self.surface, self.accent = QColor(surface), QColor(accent)
        self.shape = shape
        self.motion.stop()
        self.progress = 1.0
        if animate:
            self.motion.setStartValue(0.0)
            self.motion.setEndValue(1.0)
            self.motion.start()
        else:
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        backdrop = QLinearGradient(bounds.topLeft(), bounds.bottomRight())
        backdrop.setColorAt(0, QColor("#2a3c61"))
        backdrop.setColorAt(0.55, QColor("#182238"))
        backdrop.setColorAt(1, QColor("#111624"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(backdrop)
        painter.drawRoundedRect(bounds, 16, 16)

        width = min(bounds.width() - 34, 152 + self.progress * 66)
        notch = self.shape == "Notch Nook"
        glass = self.shape == "Liquid Glass"
        body = QRectF((self.width() - width) / 2, 1 if notch else 34, width, 44)

        if glass:
            fill = QColor(self.surface)
            fill.setAlpha(205)
            grad = QLinearGradient(body.topLeft(), body.bottomLeft())
            grad.setColorAt(0.0, fill.lighter(135))
            grad.setColorAt(0.5, fill)
            grad.setColorAt(1.0, fill.darker(115))
            painter.setBrush(grad)
            rim = QLinearGradient(body.topLeft(), body.bottomLeft())
            rim.setColorAt(0.0, QColor(255, 255, 255, 115))
            rim.setColorAt(1.0, QColor(255, 255, 255, 25))
            painter.setPen(QPen(QBrush(rim), 1.3))
        else:
            painter.setBrush(self.surface)
            painter.setPen(QPen(self.accent.darker(155), 1.1))

        if notch:
            path = QPainterPath()
            path.moveTo(body.left() - 11, body.top())
            path.quadTo(body.left(), body.top(), body.left(), body.top() + 11)
            path.lineTo(body.left(), body.bottom() - 12)
            path.quadTo(body.left(), body.bottom(), body.left() + 12, body.bottom())
            path.lineTo(body.right() - 12, body.bottom())
            path.quadTo(body.right(), body.bottom(), body.right(), body.bottom() - 12)
            path.lineTo(body.right(), body.top() + 11)
            path.quadTo(body.right(), body.top(), body.right() + 11, body.top())
            path.closeSubpath()
            painter.drawPath(path)
        else:
            painter.drawRoundedRect(body, 22, 22)
            if glass:
                sheen = QLinearGradient(body.topLeft(), body.bottomLeft())
                sheen.setColorAt(0.0, QColor(255, 255, 255, 45))
                sheen.setColorAt(0.45, QColor(255, 255, 255, 0))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(sheen)
                painter.drawRoundedRect(body.adjusted(1, 1, -1, -1), 21, 21)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.accent)
        painter.drawEllipse(QPointF(body.left() + 22, body.center().y()), 4.5, 4.5)
        painter.setPen(QColor("#f7f8ff"))
        painter.drawText(body.adjusted(35, 0, -12, 0), Qt.AlignmentFlag.AlignVCenter, "Now playing · HM-Bar")

        painter.setPen(QColor("#9cb0d4"))
        painter.drawText(bounds.adjusted(14, 0, -14, -12), Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft,
                         f"{self.shape} preview")


STYLE = """
QWidget { background: #101420; color: #eef2ff; font: 13px 'Segoe UI Variable Text', 'Segoe UI', sans-serif; }
QLabel { background: transparent; }
QLabel#Hero { font-family: 'Segoe UI Variable Display', 'Segoe UI', sans-serif; font-size: 26px; font-weight: 700; }
QLabel#Muted, QLabel#Status { color: #9facca; }
QFrame#PreviewCard { background: #171e30; border: 1px solid rgba(255, 255, 255, 24); border-radius: 18px; }
QTabWidget::pane { border: 1px solid rgba(255, 255, 255, 22); border-radius: 14px; top: -1px; background: #171e30; }
QWidget#Page { background: #171e30; border-radius: 14px; }
QTabBar::tab {
  border: 1px solid rgba(255, 255, 255, 18); padding: 8px 15px; border-radius: 9px;
  background: #151c2c; color: #b5c1dc; margin-right: 6px; font-weight: 600;
}
QTabBar::tab:selected { background: #2d4269; color: #ffffff; border-color: #8bb6ff; }
QComboBox, QSpinBox, QPushButton {
  background: #212b42; color: #edf2ff; border: 1px solid rgba(255, 255, 255, 28);
  border-radius: 9px; padding: 6px 11px; min-height: 22px; font-weight: 600;
}
QComboBox::drop-down { width: 24px; border: 0; }
QComboBox::down-arrow { width: 7px; height: 7px; border-right: 1.5px solid #bfcaff; border-bottom: 1.5px solid #bfcaff; }
QComboBox QAbstractItemView { background: #1e273c; border: 1px solid rgba(255, 255, 255, 30); selection-background-color: #355080; }
QPushButton:hover, QPushButton:focus, QComboBox:focus, QSpinBox:focus { border-color: #9bc0ff; background: #293654; }
QPushButton#Save { background: #8bb6ff; color: #0e1729; border: none; font-weight: 700; padding: 8px 20px; }
QPushButton#Save:hover { background: #adcaff; }
QCheckBox { background: transparent; spacing: 10px; padding: 4px 0; }
QCheckBox::indicator { width: 17px; height: 17px; border-radius: 5px; border: 1px solid #657694; background: #121827; }
QCheckBox::indicator:checked { background: #8bb6ff; border: 2px solid #2d4269; }
"""


class Settings(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HM-Bar Settings")
        self.setWindowIcon(get_app_icon())
        self.resize(840, 565)
        self.setMinimumSize(720, 500)
        self.setStyleSheet(STYLE)
        self.active = {**read_json(PROFILE / "settings.json"), **read_json(PREFERENCES)}
        self.inputs = {}
        self.swatch_buttons = {}
        self.accent = self.active.get("custom_accent", "")

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(14)

        top = QHBoxLayout()
        top.setSpacing(12)
        badge = QLabel()
        badge.setPixmap(get_app_icon().pixmap(38, 38))
        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title_col.addWidget(QLabel("HM-Bar Settings", objectName="Hero"))
        title_col.addWidget(QLabel("Customize appearance, media sync, launcher behavior, and Windows startup.", objectName="Muted"))
        top.addWidget(badge)
        top.addLayout(title_col, 1)
        root.addLayout(top)

        body = QHBoxLayout()
        body.setSpacing(16)
        root.addLayout(body, 1)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        body.addWidget(self.tabs, 3)

        look, look_form = self.page("Appearance")
        self.combo(look_form, "theme", "Theme", list(THEMES), "Obsidian")
        self.combo(look_form, "island_style", "Shape", ["Default", "Liquid Glass", "Notch Nook"], "Default")
        accent_row = QHBoxLayout()
        accent_row.setSpacing(8)
        self.accent_button = QPushButton("Choose accent")
        self.accent_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.accent_button.clicked.connect(self.pick_accent)
        reset = QPushButton("Use theme accent")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(lambda: self.set_accent(""))
        accent_row.addWidget(self.accent_button, 1)
        accent_row.addWidget(reset)
        look_form.addRow("Custom accent", accent_row)
        self.combo(look_form, "panel_motion", "Panel transitions", ["Smooth", "Fast", "Reduced"], "Smooth")
        look.addStretch()

        media, media_form = self.page("Now playing")
        self.combo(media_form, "media_priority", "Media source", ["Auto", "Spotify first"], "Auto")
        self.combo(media_form, "animation_style", "Media effects", ["Fluid Blobs", "Glow Sweep", "Neon Border", "Off"], "Fluid Blobs")
        intro = QSpinBox()
        intro.setRange(1, 8)
        intro.setSuffix(" sec")
        intro.setValue(self.active.get("cover_intro_seconds", 3))
        media_form.addRow("Cover intro", intro)
        self.inputs["cover_intro_seconds"] = intro
        for key, text in (
            ("show_now_playing", "Show now playing on the collapsed island"),
            ("auto_open_media", "Switch to media when a new session appears"),
            ("lyrics_enabled", "Show synced lyrics"),
            ("animate_artwork", "Animate cover artwork"),
        ):
            self.check(media, key, text)
        media.addStretch()

        launcher, launcher_form = self.page("Launcher & Startup")
        self.combo(launcher_form, "default_panel", "Default panel",
                   ["Media", "Performance", "Weather", "Calendar", "Month", "Basics"], "Performance")
        self.check(launcher, "launcher_animations", "Animate the app launcher")
        self.autostart_check = QCheckBox("Start HM-Bar when Windows signs in")
        self.autostart_check.setChecked(is_autostart_enabled(self.active.get("start_with_windows", False)))
        launcher.addWidget(self.autostart_check)
        shortcuts = QLabel("Double-click the island to open apps.\nMiddle-click for Clipboard history.\nCtrl+H hides or restores the island.", objectName="Muted")
        launcher.addWidget(shortcuts)
        launcher.addStretch()

        card = QFrame(objectName="PreviewCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 15, 16, 16)
        card_layout.setSpacing(12)
        card_layout.addWidget(QLabel("Live preview"))
        self.preview = IslandPreview()
        card_layout.addWidget(self.preview)
        card_layout.addWidget(QLabel("Quick theme presets", objectName="Muted"))
        self.swatches = QHBoxLayout()
        self.swatches.setSpacing(8)
        for name in THEMES:
            swatch = QPushButton()
            swatch.setFixedSize(34, 34)
            swatch.setToolTip(name)
            swatch.setAccessibleName(name)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch.clicked.connect(lambda _, theme=name: self.inputs["theme"].setCurrentText(theme))
            self.swatches.addWidget(swatch)
            self.swatch_buttons[name] = swatch
        self.swatches.addStretch()
        card_layout.addLayout(self.swatches)
        card_layout.addStretch()
        body.addWidget(card, 2)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.status = QLabel("Changes apply to the running island when you save.", objectName="Status")
        footer.addWidget(self.status, 1)
        reset_btn = QPushButton("Reset defaults", icon=qta.icon("mdi.restore", color="#dce5fb"))
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self.reset_defaults)
        footer.addWidget(reset_btn)
        launch_btn = QPushButton("Open HM-Bar", icon=qta.icon("mdi.open-in-new", color="#dce5fb"))
        launch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        launch_btn.clicked.connect(self.launch_island)
        footer.addWidget(launch_btn)
        save = QPushButton("Save changes", icon=qta.icon("mdi.content-save-outline", color="#0e1729"), objectName="Save")
        save.setCursor(Qt.CursorShape.PointingHandCursor)
        save.clicked.connect(self.save)
        footer.addWidget(save)
        root.addLayout(footer)

        for key in ("theme", "island_style", "panel_motion"):
            self.inputs[key].currentTextChanged.connect(self.update_preview)
        self.tab_animation = None
        self.tabs.currentChanged.connect(self.animate_tab)
        self.set_accent(self.accent)

    def _autostart_command(self) -> str:
        if getattr(sys, "frozen", False):
            return subprocess.list2cmdline([str(Path(sys.executable).with_name("HM-Bar.exe"))])
        return subprocess.list2cmdline([
            str(Path(sys.executable).with_name("pythonw.exe")),
            str(Path(__file__).with_name("main.py")),
        ])

    def launch_island(self):
        if getattr(sys, "frozen", False):
            cmd = [str(Path(sys.executable).with_name("HM-Bar.exe"))]
        else:
            cmd = [sys.executable, str(Path(__file__).with_name("main.py"))]
        try:
            subprocess.Popen(cmd)
        except OSError as error:
            QMessageBox.warning(self, "Open HM-Bar", str(error))

    def reset_defaults(self):
        if QMessageBox.question(self, "Reset settings", "Restore default appearance and media preferences?") != QMessageBox.StandardButton.Yes:
            return
        defaults = {
            "theme": "Obsidian",
            "island_style": "Default",
            "panel_motion": "Smooth",
            "media_priority": "Auto",
            "animation_style": "Fluid Blobs",
            "cover_intro_seconds": 3,
            "show_now_playing": True,
            "auto_open_media": True,
            "lyrics_enabled": True,
            "animate_artwork": True,
            "default_panel": "Performance",
            "launcher_animations": True,
        }
        for key, value in defaults.items():
            ctrl = self.inputs[key]
            if isinstance(ctrl, QCheckBox):
                ctrl.setChecked(value)
            elif isinstance(ctrl, QSpinBox):
                ctrl.setValue(value)
            else:
                ctrl.setCurrentText(value)
        self.set_accent("")
        self.status.setText("Defaults restored. Click Save changes to apply.")

    def page(self, label):
        page = QWidget(objectName="Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        form = QFormLayout()
        form.setVerticalSpacing(11)
        form.setHorizontalSpacing(14)
        layout.addLayout(form)
        self.tabs.addTab(page, label)
        return layout, form

    def combo(self, form, key, label, values, default):
        value = QComboBox()
        value.addItems(values)
        value.setCurrentText(self.active.get(key, default))
        form.addRow(label, value)
        self.inputs[key] = value

    def check(self, layout, key, label):
        check = QCheckBox(label)
        check.setChecked(self.active.get(key, True))
        layout.addWidget(check)
        self.inputs[key] = check

    def animate_tab(self, index):
        if self.tab_animation:
            self.tab_animation.stop()
            self.tab_animation.targetObject().setOpacity(1)
        if self.inputs["panel_motion"].currentText() == "Reduced":
            return
        page = self.tabs.widget(index)
        effect = page.graphicsEffect()
        if effect is None:
            effect = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(effect)
        self.tab_animation = QPropertyAnimation(effect, b"opacity")
        self.tab_animation.setDuration(195)
        self.tab_animation.setStartValue(0.4)
        self.tab_animation.setEndValue(1)
        self.tab_animation.start()

    def update_preview(self):
        selected_theme = self.inputs["theme"].currentText()
        surface, accent = THEMES[selected_theme]
        for name, btn in self.swatch_buttons.items():
            s, a = THEMES[name]
            border = "#ffffff" if name == selected_theme else (a or "#8bb6ff")
            width = 3 if name == selected_theme else 1.5
            btn.setStyleSheet(f"background:{s};border:{width}px solid {border};border-radius:10px;padding:0;")
        self.preview.apply(surface, self.accent or accent or "#8bb6ff",
                           self.inputs["island_style"].currentText(),
                           self.inputs["panel_motion"].currentText() != "Reduced")

    def pick_accent(self):
        color = QColorDialog.getColor(QColor(self.accent or "#8bb6ff"), self, "Pick custom accent")
        if color.isValid():
            self.set_accent(color.name())

    def set_accent(self, value):
        self.accent = value
        self.accent_button.setText(value or "Choose accent")
        self.update_preview()

    def save(self):
        values = {}
        for key, control in self.inputs.items():
            if isinstance(control, QCheckBox):
                values[key] = control.isChecked()
            elif isinstance(control, QSpinBox):
                values[key] = control.value()
            else:
                values[key] = control.currentText()
        try:
            set_autostart_enabled(self.autostart_check.isChecked(), self._autostart_command())
            save_preferences({**values, "custom_accent": self.accent})
        except OSError as error:
            QMessageBox.warning(self, "Could not save changes", str(error))
            return
        self.status.setStyleSheet("color: #65e6b7; font-weight: 600;")
        self.status.setText("Saved · The running island will update within a second.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("HM-Bar Settings")
    app.setWindowIcon(get_app_icon())
    window = Settings()
    window.show()
    sys.exit(app.exec())
