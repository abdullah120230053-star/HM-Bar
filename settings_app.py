import math
import subprocess
import sys
from pathlib import Path

import qtawesome as qta
from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QTimer, QVariantAnimation, Qt, pyqtProperty
from PyQt6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PyQt6.QtNetwork import QLocalSocket
from PyQt6.QtWidgets import (
    QAbstractButton, QApplication, QButtonGroup, QColorDialog, QComboBox,
    QFrame, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QScrollArea, QSpinBox, QStackedWidget,
    QVBoxLayout, QWidget,
)

from app_icon import get_app_icon
from power_view import PowerSample
from preferences import PROFILE, PREFERENCES, is_autostart_enabled, read_json, save_preferences, set_autostart_enabled
from theme_fx import build_notch_path, intro_duration, paint_music_effect, paint_theme_intro, paint_theme_signature
from themes import THEME_PROFILES, THEMES, lyric_text_color, resolve_theme_name


class ToggleSwitch(QAbstractButton):
    """Smooth animated pill toggle switch."""

    def __init__(self, checked: bool = False):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(42, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pos = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"thumb_pos")
        self._anim.setDuration(170)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    @pyqtProperty(float)
    def thumb_pos(self):
        return self._pos

    @thumb_pos.setter
    def thumb_pos(self, val):
        self._pos = val
        self.update()

    def _animate(self, checked: bool):
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QRectF(1, 1, self.width() - 2, self.height() - 2)
        if self.isChecked():
            bg = QColor("#3b82f6")
            border = QColor("#60a5fa")
        else:
            bg = QColor("#1b2130")
            border = QColor(255, 255, 255, 38)
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1))
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)

        thumb_d = 16.0
        left_x = 4.0
        right_x = self.width() - thumb_d - 4.0
        cx = left_x + (right_x - left_x) * self._pos
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(cx, (self.height() - thumb_d) / 2, thumb_d, thumb_d))


class SegmentedSelector(QWidget):
    """Simple pill-segmented option selector."""

    def __init__(self, options: list[str], initial: str):
        super().__init__()
        self._value = initial if initial in options else options[0]
        self._callbacks = []
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        frame = QFrame(objectName="SegTrack")
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(frame)

        row = QHBoxLayout(frame)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(3)
        self._buttons = {}
        for opt in options:
            btn = QPushButton(opt, objectName="SegBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setChecked(opt == self._value)
            btn.clicked.connect(lambda _, v=opt: self._on_pick(v))
            self._group.addButton(btn)
            row.addWidget(btn)
            self._buttons[opt] = btn

    def _on_pick(self, value: str):
        self._value = value
        for cb in self._callbacks:
            cb(value)

    def currentText(self) -> str:
        return self._value

    def setCurrentText(self, value: str):
        if value in self._buttons:
            self._value = value
            self._buttons[value].setChecked(True)
            for cb in self._callbacks:
                cb(value)

    def connect_changed(self, callback):
        self._callbacks.append(callback)


class IslandPreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(140)
        self.theme_name = "None"
        self.surface, self.accent = map(QColor, THEMES["None"])
        self.shape = "Default"
        self.effect = "Theme Signature"
        self.animated = False
        self._progress = 1.0
        self._phase = 0.0
        self.motion = QPropertyAnimation(self, b"progress")
        self.motion.setDuration(420)
        self.motion.setEasingCurve(QEasingCurve.Type.OutBack)
        self.fx_timer = QTimer(self, interval=24)
        self.fx_timer.timeout.connect(self._step_fx)
        self.fx_timer.start()
        self._intro_progress = 0.0
        self.intro_anim = QVariantAnimation(self)
        self.intro_anim.setStartValue(0.0)
        self.intro_anim.setEndValue(1.0)
        self.intro_anim.valueChanged.connect(self._set_intro_progress)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Click to replay 3D theme intro")

    def _set_intro_progress(self, value):
        self._intro_progress = float(value)
        self.update()

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        if self.animated and self.theme_name != "None" and self.effect != "Off":
            self.intro_anim.stop()
            self.intro_anim.setDuration(intro_duration(self.theme_name))
            self.intro_anim.start()

    @pyqtProperty(float)
    def progress(self):
        return self._progress

    @progress.setter
    def progress(self, value):
        self._progress = value
        self.update()

    def _step_fx(self):
        if self.animated:
            self._phase = (self._phase + 0.008) % 1.0
            self.update()

    def apply(self, theme_name, surface, accent, shape, effect="Theme Signature", animate=True):
        self.theme_name = resolve_theme_name(theme_name)
        self.surface, self.accent = QColor(surface), QColor(accent)
        plain = self.theme_name == "None"
        self.shape = "Default" if plain else shape
        self.effect = "Off" if plain else effect
        animate = animate and self.theme_name != "None"
        self.animated = animate
        self.motion.stop()
        self.intro_anim.stop()
        self._intro_progress = 0.0
        self.progress = 1.0
        if animate:
            self.motion.setStartValue(0.45)
            self.motion.setEndValue(1.0)
            self.motion.start()
            if self.effect != "Off":
                self.intro_anim.setDuration(intro_duration(self.theme_name))
                self.intro_anim.start()
        else:
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = QRectF(self.rect()).adjusted(1, 1, -1, -1)

        backdrop = QLinearGradient(bounds.topLeft(), bounds.bottomRight())
        backdrop.setColorAt(0.0, QColor("#13161f"))
        backdrop.setColorAt(1.0, QColor("#0a0c11"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(backdrop)
        painter.drawRoundedRect(bounds, 12, 12)

        plain = self.theme_name == "None"
        if not plain:
            orb = QRadialGradient(bounds.center().x(), bounds.top() + 36, bounds.width() * 0.44)
            orb.setColorAt(0.0, QColor(self.accent.red(), self.accent.green(), self.accent.blue(), 42))
            orb.setColorAt(1.0, Qt.GlobalColor.transparent)
            painter.setBrush(orb)
            painter.drawRoundedRect(bounds, 12, 12)

        width = min(bounds.width() - 40, 310 + self.progress * 70)
        height = 68
        notch = self.shape == "Notch Nook"
        glass = self.shape == "Liquid Glass"
        body = QRectF((self.width() - width) / 2, 1 if notch else 21, width, height)
        radius = 18.0 if notch else 28.0

        clip = build_notch_path(body, radius, scoop_cap=16.0) if notch else QPainterPath()
        if not notch:
            clip.addRoundedRect(body, radius, radius)

        if not notch and not plain:
            for i in range(4):
                painter.setBrush(QColor(0, 0, 0, 22 - i * 4))
                painter.drawRoundedRect(body.adjusted(-i, 2, i, 3 + i), radius + i, radius + i)

        if glass:
            fill = QColor(self.surface)
            fill.setAlpha(208)
            grad = QLinearGradient(body.topLeft(), body.bottomLeft())
            grad.setColorAt(0.0, fill.lighter(135))
            grad.setColorAt(0.5, fill)
            grad.setColorAt(1.0, fill.darker(115))
            painter.setBrush(grad)
        else:
            painter.setBrush(self.surface)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPath(clip)

        # Render the selected theme's bespoke signature animation + live 3D intro!
        if self.effect != "Off":
            paint_theme_signature(painter, body, clip, self.theme_name, self._phase, self.accent)
            if 0.0 < self._intro_progress < 1.0:
                paint_theme_intro(painter, body, clip, self.theme_name, self._intro_progress, self.accent)
        paint_music_effect(painter, body, clip, self.effect, self._phase, self.accent)

        if glass and self.effect != "Neon Border":
            rim = QLinearGradient(body.topLeft(), body.bottomLeft())
            rim.setColorAt(0.0, QColor(255, 255, 255, 110))
            rim.setColorAt(1.0, QColor(255, 255, 255, 24))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QBrush(rim), 1.3))
            painter.drawPath(clip)
        elif not plain and self.effect != "Neon Border":
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(self.accent.red(), self.accent.green(), self.accent.blue(), 110), 1.15))
            painter.drawPath(clip)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.accent)
        painter.drawRoundedRect(QRectF(body.left() + 18, body.top() + 15, 24, 24), 6, 6)

        title_text = {
            "Formula 1": "F1 Live · Lights Out & Away",
            "Matrix": "System Online · Follow the Rabbit",
            "Synthwave": "Nightcall · Kavinsky",
            "Sakura": "Spring Breeze · Tokyo",
            "Thunder": "Stormfront · High Voltage",
            "Ocean Wave": "Deep Tide · Horizon",
            "Galaxy": "Supermassive · Cosmic",
            "Anime": "Suzume · RADWIMPS",
        }.get(self.theme_name, "Midnight City · M83")
        sub_text = {
            "Formula 1": "♪  Lights out · Sector 1 DRS",
            "Matrix": "♪  Wake up, Neo…",
            "Synthwave": "♪  There's something inside you…",
            "Sakura": "♪  Petals drifting in the wind",
            "Thunder": "♪  Thunderstruck · Live",
            "Ocean Wave": "♪  Bioluminescent waves",
            "Galaxy": "♪  Starlight across the nebula",
            "Anime": "♪  Beyond the twilight sky…",
        }.get(self.theme_name, "♪  Waiting in a car…")

        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(body.adjusted(52, 8, -50, -32), Qt.AlignmentFlag.AlignVCenter, title_text)

        lyric_box = body.adjusted(48, 34, -46, -10)
        painter.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
        painter.setBrush(QColor(8, 10, 16, 132))
        painter.drawRoundedRect(lyric_box, 8, 8)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        painter.setPen(lyric_text_color(self.accent.name()))
        painter.drawText(lyric_box.adjusted(8, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter, sub_text)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.accent)
        eq_x = body.right() - 42
        for i in range(4):
            amp = 0.32 + 0.68 * abs(math.sin(self._phase * 2 * math.pi * 1.9 + i * 0.9))
            bh = 4 + 14 * amp
            painter.drawRoundedRect(QRectF(eq_x + i * 5.5, body.top() + 27 - bh / 2, 3.2, bh), 1.6, 1.6)

        tagline = THEME_PROFILES[self.theme_name]["tagline"]
        painter.setFont(QFont("Segoe UI", 9))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(
            bounds.adjusted(16, 0, -16, -9),
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
            f"{self.theme_name}  ·  {tagline}  ·  {self.shape}",
        )


STYLE = """
QWidget {
    background: #0B0F17;
    color: #F0F6FC;
    font-family: 'Segoe UI';
    font-size: 13px;
}
QLabel { background: transparent; }
QLabel#Hero { font-size: 20px; font-weight: 700; color: #F0F6FC; letter-spacing: -0.2px; }
QLabel#RowTitle { font-size: 13px; font-weight: 600; color: #F0F6FC; }
QLabel#Muted { color: #8B9BB4; font-size: 12px; }
QLabel#Status { color: #8B9BB4; font-size: 12px; }

QFrame#HeroCard, QFrame#SettingRow {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #172030, stop:0.18 #131A26, stop:1 #0F1520);
    border: 1px solid #1E293B;
    border-top-color: rgba(0, 229, 255, 42);
    border-radius: 15px;
}
QFrame#Divider {
    background: #1E293B;
    max-height: 1px;
}
QFrame#SegTrack {
    background: #090D14;
    border: 1px solid #1E293B;
    border-radius: 10px;
}
QPushButton#SegBtn {
    background: transparent;
    color: #8B9BB4;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 600;
    outline: none;
}
QPushButton#SegBtn:hover {
    color: #F0F6FC;
    background: rgba(0, 229, 255, 16);
}
QPushButton#SegBtn:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0, 229, 255, 38), stop:1 rgba(59, 130, 246, 46));
    color: #F0F6FC;
    border: 1px solid #00E5FF;
}

QPushButton#NavPill {
    background: #131A26;
    color: #8B9BB4;
    border: 1px solid #1E293B;
    border-radius: 11px;
    padding: 7px 16px;
    font-weight: 600;
    outline: none;
}
QPushButton#NavPill:hover {
    color: #F0F6FC;
    border-color: rgba(0, 229, 255, 95);
    background: #172030;
}
QPushButton#NavPill:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0, 229, 255, 34), stop:1 rgba(59, 130, 246, 44));
    color: #F0F6FC;
    border: 1.5px solid #00E5FF;
}

QComboBox, QSpinBox, QPushButton {
    background: #131A26;
    color: #F0F6FC;
    border: 1px solid #1E293B;
    border-top-color: rgba(240, 246, 252, 24);
    border-radius: 10px;
    padding: 6px 12px;
    font-weight: 600;
    outline: none;
}
QComboBox QAbstractItemView {
    background: #131A26;
    color: #F0F6FC;
    border: 1px solid #1E293B;
    selection-background-color: #1E293B;
}
QPushButton:hover, QPushButton:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #00E5FF;
    background: #182233;
}
QPushButton#Save {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00E5FF, stop:1 #3B82F6);
    color: #06101B;
    border: none;
    font-weight: 700;
    padding: 8px 20px;
}
QPushButton#Save:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4CEEFF, stop:1 #60A5FA);
}
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 7px; margin: 2px 0; }
QScrollBar::handle:vertical { background: #1E293B; border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; height: 0px; }
"""


class Settings(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HM-Bar Settings")
        self.setWindowIcon(get_app_icon())
        self.resize(860, 845)
        self.setMinimumSize(780, 680)
        self.setStyleSheet(STYLE)
        self.active = {**read_json(PROFILE / "settings.json"), **read_json(PREFERENCES)}
        self.inputs = {}
        self.theme_pills = {}
        self.accent = self.active.get("custom_accent", "")
        self.selected_theme = resolve_theme_name(self.active.get("theme"))

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # Header
        top = QHBoxLayout()
        top.setSpacing(10)
        badge = QLabel()
        badge.setPixmap(get_app_icon().pixmap(32, 32))
        top.addWidget(badge)
        top.addWidget(QLabel("HM-Bar Settings", objectName="Hero"))
        top.addStretch()
        root.addLayout(top)

        # Top Live Preview + 6 Signature Animated Theme Cards
        hero = QFrame(objectName="HeroCard")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(12, 12, 12, 12)
        hero_layout.setSpacing(10)
        self.preview = IslandPreview()
        hero_layout.addWidget(self.preview)

        theme_grid = QGridLayout()
        theme_grid.setSpacing(8)
        total_themes = len(THEME_PROFILES)
        for idx, (name, info) in enumerate(THEME_PROFILES.items()):
            icon_color = info["accent"] or "#60a5fa"
            pill = QPushButton(name, icon=qta.icon(info["icon"], color=icon_color))
            pill.setToolTip(info["tagline"])
            pill.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            pill.setCursor(Qt.CursorShape.PointingHandCursor)
            pill.clicked.connect(lambda _, t=name: self.select_theme(t))
            if total_themes % 4 == 1 and idx == total_themes - 1:
                theme_grid.addWidget(pill, idx // 4, 1, 1, 2)
            elif total_themes % 4 == 2 and idx >= total_themes - 2:
                theme_grid.addWidget(pill, idx // 4, 1 + (idx % 4))
            else:
                theme_grid.addWidget(pill, idx // 4, idx % 4)
            self.theme_pills[name] = pill
        hero_layout.addLayout(theme_grid)
        root.addWidget(hero)

        # Horizontal Tab Pills
        nav_row = QHBoxLayout()
        nav_row.setSpacing(8)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = []
        for idx, (label, icon_name, color) in enumerate((
            ("Appearance", "mdi.palette-outline", "#93c5fd"),
            ("Now Playing", "mdi.music-note-outline", "#6ee7b7"),
            ("Startup", "mdi.rocket-launch-outline", "#a5b4fc"),
        )):
            btn = QPushButton(label, icon=qta.icon(icon_name, color=color), objectName="NavPill")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, i=idx: self._switch_page(i, animate=True))
            self.nav_group.addButton(btn)
            nav_row.addWidget(btn)
            self.nav_buttons.append(btn)
        nav_row.addStretch()
        root.addLayout(nav_row)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        # Page 0: Appearance
        look = self._new_page()
        self.inputs["island_style"] = self._row_segmented(
            look, "Island Shape", "Floating pill, frosted glass, or edge notch",
            ["Default", "Liquid Glass", "Notch Nook"], self.active.get("island_style", "Default"),
        )
        self.inputs["panel_motion"] = self._row_segmented(
            look, "Transitions", "Panel expand and switch speed",
            ["Smooth", "Fast", "Reduced"], self.active.get("panel_motion", "Smooth"),
        )
        self.inputs["intro_trigger"] = self._row_segmented(
            look, "3D Intro Reel", "Play only on launch/theme switch, or every hover",
            ["Theme Change", "Every Hover", "Off"], self.active.get("intro_trigger", "Theme Change"),
        )

        accent_row, accent_ctrl = self._setting_row("Custom Accent", "Override the theme accent color")
        self.accent_swatch = QFrame()
        self.accent_swatch.setFixedSize(20, 20)
        self.accent_button = QPushButton("Choose color…")
        self.accent_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.accent_button.clicked.connect(self.pick_accent)
        reset_acc = QPushButton("Reset")
        reset_acc.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_acc.clicked.connect(lambda: self.set_accent(""))
        accent_ctrl.addWidget(self.accent_swatch)
        accent_ctrl.addWidget(self.accent_button)
        accent_ctrl.addWidget(reset_acc)
        look.addWidget(accent_row)
        look.addStretch()

        # Page 1: Now Playing
        media = self._new_page()
        self.inputs["media_priority"] = self._row_segmented(
            media, "Media Source", "Prefer Spotify or use active Windows session",
            ["Auto", "Spotify first"], self.active.get("media_priority", "Auto"),
        )
        self.inputs["animation_style"] = self._row_segmented(
            media, "Media Effect", "Theme signature or extra music layer",
            ["Theme Signature", "Fluid Blobs", "Glow Sweep", "Neon Border", "Off"],
            self.active.get("animation_style", "Theme Signature"),
        )
        intro_row, intro_ctrl = self._setting_row("Cover Intro", "Artwork reveal duration before lyrics appear")
        intro = QSpinBox()
        intro.setRange(1, 8)
        intro.setSuffix(" sec")
        intro.setValue(self.active.get("cover_intro_seconds", 3))
        intro_ctrl.addWidget(intro)
        self.inputs["cover_intro_seconds"] = intro
        media.addWidget(intro_row)

        toggle_grid = QGridLayout()
        toggle_grid.setSpacing(8)
        for idx, (key, title, sub) in enumerate((
            ("show_now_playing", "Show Now Playing", "Display track in idle pill"),
            ("auto_open_media", "Auto-Switch to Music", "Focus Music on new session"),
            ("lyrics_enabled", "Show Synced Lyrics", "Live synced track lyrics"),
            ("animate_artwork", "Animate Artwork", "Reveal motion on cover art"),
        )):
            card, sw = self._make_toggle_card(title, sub, self.active.get(key, True))
            self.inputs[key] = sw
            toggle_grid.addWidget(card, idx // 2, idx % 2)
        media.addLayout(toggle_grid)
        media.addStretch()

        # Page 2: Startup & Launcher
        launcher = self._new_page()
        panel_row, panel_ctrl = self._setting_row("Default Panel", "Panel shown first when hovering the island")
        panel_combo = QComboBox()
        panel_combo.addItems(["Media", "Performance", "Weather", "Calendar", "Month", "Basics"])
        panel_combo.setCurrentText(self.active.get("default_panel", "Performance"))
        panel_ctrl.addWidget(panel_combo)
        self.inputs["default_panel"] = panel_combo
        launcher.addWidget(panel_row)

        self.inputs["launcher_animations"] = self._row_toggle(
            launcher, "Animate App Launcher", "Slide and fade the 4×4 launcher grid",
            self.active.get("launcher_animations", True),
        )
        self.inputs["show_charging_percent"] = self._row_toggle(
            launcher, "Show Charging %", "Display battery percentage on idle pill & power events",
            self.active.get("show_charging_percent", True),
        )
        power_row, power_controls = self._setting_row("Battery preview", "Set a sample level and preview each power event")
        self.power_level = QSpinBox()
        self.power_level.setRange(0, 100)
        self.power_level.setSuffix("%")
        self.power_level.setValue(78)
        self.power_level.setAccessibleName("Preview battery percentage")
        power_controls.addWidget(self.power_level)
        for name, plugged in (("Plug in", True), ("Unplug", False)):
            button = QPushButton(name)
            button.clicked.connect(lambda _, connected=plugged: self.preview_power(connected))
            power_controls.addWidget(button)
        launcher.addWidget(power_row)
        self.power_sample = PowerSample()
        self.power_sample.setFixedWidth(310)
        launcher.addWidget(self.power_sample, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.power_level.valueChanged.connect(self.update_power_preview)
        self.inputs["show_charging_percent"].toggled.connect(self.update_power_preview)
        self.update_power_preview()

        self.autostart_check = self._row_toggle(
            launcher, "Start with Windows", "Launch HM-Bar automatically when you sign in",
            is_autostart_enabled(self.active.get("start_with_windows", False)),
        )
        launcher.addStretch()

        divider = QFrame(objectName="Divider")
        divider.setFixedHeight(1)
        root.addWidget(divider)

        # Footer
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.status = QLabel("Saved changes apply live.", objectName="Status")
        footer.addWidget(self.status, 1)

        reset_btn = QPushButton("Reset")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self.reset_defaults)
        footer.addWidget(reset_btn)

        launch_btn = QPushButton("Open HM-Bar")
        launch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        launch_btn.clicked.connect(self.launch_island)
        footer.addWidget(launch_btn)

        save = QPushButton("Save changes", objectName="Save")
        save.setCursor(Qt.CursorShape.PointingHandCursor)
        save.clicked.connect(self.save)
        footer.addWidget(save)
        root.addLayout(footer)

        self.page_animation = None
        self.nav_buttons[0].setChecked(True)
        self._switch_page(0, animate=False)

        for key in ("island_style", "panel_motion", "animation_style"):
            self.inputs[key].connect_changed(lambda _: self.update_preview())
        self.set_accent(self.accent)

    def _new_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 2, 0)
        layout.setSpacing(8)
        scroll.setWidget(page)
        self.stack.addWidget(scroll)
        return layout

    def _setting_row(self, title: str, subtitle: str):
        card = QFrame(objectName="SettingRow")
        outer = QHBoxLayout(card)
        outer.setContentsMargins(16, 10, 16, 10)
        outer.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        text_col.addWidget(QLabel(title, objectName="RowTitle"))
        text_col.addWidget(QLabel(subtitle, objectName="Muted"))
        outer.addLayout(text_col, 1)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(8)
        outer.addLayout(ctrl_row)
        return card, ctrl_row

    def _row_segmented(self, parent_layout, title: str, subtitle: str, options: list[str], initial: str):
        card, ctrl_row = self._setting_row(title, subtitle)
        seg = SegmentedSelector(options, initial)
        ctrl_row.addWidget(seg)
        parent_layout.addWidget(card)
        return seg

    def _make_toggle_card(self, title: str, subtitle: str, initial: bool):
        card, ctrl_row = self._setting_row(title, subtitle)
        sw = ToggleSwitch(initial)
        ctrl_row.addWidget(sw)
        return card, sw

    def _row_toggle(self, parent_layout, title: str, subtitle: str, initial: bool):
        card, sw = self._make_toggle_card(title, subtitle, initial)
        parent_layout.addWidget(card)
        return sw

    def _switch_page(self, index: int, animate: bool = True):
        if not 0 <= index < self.stack.count():
            return
        self.stack.setCurrentIndex(index)
        motion = self.inputs.get("panel_motion")
        if not animate or self.selected_theme == "None" or (motion and motion.currentText() == "Reduced"):
            return
        page = self.stack.widget(index)
        effect = page.graphicsEffect()
        if effect is None:
            effect = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(effect)
        if self.page_animation:
            self.page_animation.stop()
        self.page_animation = QPropertyAnimation(effect, b"opacity")
        self.page_animation.setDuration(150)
        self.page_animation.setStartValue(0.65)
        self.page_animation.setEndValue(1.0)
        self.page_animation.start()

    def select_theme(self, name: str):
        resolved = resolve_theme_name(name)
        self.selected_theme = resolved
        self.accent = ""
        self.accent_button.setText("Choose color…")
        self.update_preview()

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
            "island_style": "Default",
            "panel_motion": "Smooth",
            "intro_trigger": "Theme Change",
            "media_priority": "Auto",
            "animation_style": "Theme Signature",
            "cover_intro_seconds": 3,
            "show_now_playing": True,
            "auto_open_media": True,
            "lyrics_enabled": True,
            "animate_artwork": True,
            "default_panel": "Performance",
            "launcher_animations": True,
            "show_charging_percent": True,
        }
        for key, value in defaults.items():
            ctrl = self.inputs[key]
            if isinstance(ctrl, QAbstractButton):
                ctrl.setChecked(value)
            elif isinstance(ctrl, QSpinBox):
                ctrl.setValue(value)
            else:
                ctrl.setCurrentText(value)
        self.selected_theme = "None"
        self.set_accent("")
        self.status.setStyleSheet("color: #f6d38d; font-weight: 600;")
        self.status.setText("Defaults restored · Click Save changes.")

    def update_power_preview(self):
        self.power_sample.configure(self.power_level.value(), self.inputs["show_charging_percent"].isChecked())

    def preview_power(self, plugged):
        animate = self.selected_theme != "None" and self.inputs["panel_motion"].currentText() != "Reduced"
        self.power_sample.play(plugged, animate)

    def update_preview(self):
        surface, accent = THEMES[self.selected_theme]
        effective_accent = accent if self.selected_theme == "None" else self.accent or accent or "#00E5FF"
        for name, pill in self.theme_pills.items():
            info = THEME_PROFILES[name]
            pill_accent = info["accent"] or "#00E5FF"
            if name == self.selected_theme:
                pill.setStyleSheet(
                    f"background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(0,229,255,34), stop:0.25 {info['surface']}, stop:1 #0B0F17); "
                    f"color: #F0F6FC; border: 1.5px solid {pill_accent}; border-radius: 10px; padding: 7px 12px; font-weight: 700;"
                )
            else:
                pill.setStyleSheet(
                    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #172030, stop:1 #111824); "
                    "color: #8B9BB4; border: 1px solid #1E293B; border-radius: 10px; padding: 7px 12px;"
                )
        if hasattr(self, "accent_swatch"):
            self.accent_swatch.setStyleSheet(f"background: {effective_accent}; border: 1px solid rgba(240,246,252,110); border-radius: 10px;")
        if hasattr(self, "power_sample"):
            self.power_sample.set_neutral(self.selected_theme == "None")
        self.preview.apply(
            self.selected_theme,
            surface,
            effective_accent,
            self.inputs["island_style"].currentText(),
            self.inputs["animation_style"].currentText(),
            self.inputs["panel_motion"].currentText() != "Reduced",
        )
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        surface, accent = THEMES.get(self.selected_theme, ("#131A26", "#00E5FF"))
        glow_col = QColor(self.accent or accent or "#00E5FF")
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        grad = QLinearGradient(0, 0, self.width(), 220)
        c1 = QColor("#00E5FF")
        c1.setAlpha(24)
        c2 = QColor(glow_col if glow_col.isValid() else "#3B82F6")
        c2.setAlpha(22)
        c3 = QColor("#3B82F6")
        c3.setAlpha(16)
        grad.setColorAt(0.0, c1)
        grad.setColorAt(0.45, c2)
        grad.setColorAt(0.8, c3)
        grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(0, 0, self.width(), 220, grad)
        painter.end()

    def pick_accent(self):
        color = QColorDialog.getColor(QColor(self.accent or "#60a5fa"), self, "Pick custom accent")
        if color.isValid():
            self.set_accent(color.name())

    def set_accent(self, value):
        self.accent = value
        self.accent_button.setText(value or "Choose color…")
        self.update_preview()

    def save(self):
        values = {"theme": self.selected_theme}
        for key, control in self.inputs.items():
            if isinstance(control, QAbstractButton):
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
        self._notify_running_island()
        self.status.setStyleSheet("color: #6ee7b7; font-weight: 600;")
        self.status.setText("Saved · Applied to HM-Bar.")

    def _notify_running_island(self):
        sock = QLocalSocket(self)
        sock.connectToServer("hm_bar_ipc_v1")
        if sock.waitForConnected(80):
            sock.write(b"reload\n")
            sock.flush()
            sock.waitForBytesWritten(80)
            sock.disconnectFromServer()


def run_settings() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("HM-Bar Settings")
    app.setFont(QFont("Segoe UI", 10))
    app.setWindowIcon(get_app_icon())
    window = Settings()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(run_settings())
