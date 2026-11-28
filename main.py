import sys
from pathlib import Path
from collections import deque
import psutil
import winreg
import ctypes
import datetime
import math
import qtawesome as qta
from PyQt6.QtCore import Qt, QTimer, QRect, QRectF, QPropertyAnimation, QVariantAnimation, QEasingCurve, QPoint, QParallelAnimationGroup, QPointF, pyqtProperty
from PyQt6.QtGui import (QCursor, QPainter, QColor, QFont, QBrush, QPaintEvent, 
                         QLinearGradient, QRadialGradient, QConicalGradient, QPen, QPainterPath, QRegion, QPixmap, QTransform)
import json
import os
import webbrowser
import subprocess

from app_icon import get_app_icon
from preferences import PREFERENCES, read_json, save_preferences, set_autostart_enabled
from app_launcher import AppLauncher
from elided_label import ElidedLabel
from media_icon import MediaIcon
from media_seek import MediaSeekBar
from visibility_hotkey import VisibilityHotkey
from themes import THEMES, lyric_text_color, resolve_theme_name, theme_tokens
from theme_fx import paint_theme_signature
from workspace import Workspace
from app_styles import get_stylesheet
from perf_monitor import PerfMonitor
from media_monitor import MediaMonitor
from event_monitor import KeyLockMonitor
from notification_monitor import NotificationMonitor
from weather_monitor import WeatherMonitor
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QMenu, QPushButton, QGraphicsOpacityEffect, 
                             QGridLayout, QFrame, QProgressBar, QInputDialog,
                             QLineEdit, QListWidget, QListWidgetItem,
                             QComboBox, QColorDialog, QMessageBox,
                             QSystemTrayIcon)

               
DWMWA_SYSTEMBACKDROP_TYPE = 38
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMSBT_DISABLE = 1
DWMWCP_ROUND = 2

DEFAULT_TASKS = [
    {"name": "Project Sync", "category": "Work", "color": "#00A0FF", "time": "2:00 PM"},
    {"name": "Gym Session", "category": "Health", "color": "#00FF80", "time": "5:30 PM"},
    {"name": "Dinner with Family", "category": "Personal", "color": "#FF5050", "time": "8:00 PM"}
]

def run_quick_action(command):
    if command.startswith(("https://", "http://")):
        webbrowser.open(command)
    else:
        subprocess.Popen(command, shell=True)


class EqualizerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(22, 18)
        self._playing = False
        self._phase = 0.0
        self._accent = QColor("#8bb6ff")
        self._levels = [0.24, 0.24, 0.24, 0.24]

    def set_state(self, playing: bool, accent: QColor):
        self._playing = playing
        if accent.isValid() and accent != QColor(0, 0, 0):
            self._accent = accent
        self.update()

    def advance(self, phase: float):
        targets = []
        for i in range(4):
            if self._playing:
                val = 0.28 + 0.72 * abs(math.sin(phase * 2 * math.pi * (2.6 + i * 0.35) + i * 1.15))
            else:
                val = 0.22
            targets.append(val)
        changed = False
        for i, tgt in enumerate(targets):
            nxt = self._levels[i] + (tgt - self._levels[i]) * 0.28
            if abs(nxt - self._levels[i]) > 0.004:
                self._levels[i] = nxt
                changed = True
        if changed:
            self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        bar_w = 3.0
        gap = 2.4
        total_w = 4 * bar_w + 3 * gap
        start_x = (self.width() - total_w) / 2.0
        for i, lvl in enumerate(self._levels):
            h = max(3.5, (self.height() - 4) * lvl)
            x = start_x + i * (bar_w + gap)
            y = (self.height() - h) / 2.0
            color = self._accent.lighter(120) if i % 2 == 0 else self._accent
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(x, y, bar_w, h), 1.5, 1.5)


class ControlBall(QPushButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ControlBall")
        self.setFixedSize(40, 40)
        self._ball_scale = 1.0
        self.action_cmd = None
        self.clicked.connect(self.execute_action)
        self._opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity_effect)
        self._opacity_effect.setOpacity(0.0)
        
    @pyqtProperty(float)
    def ball_scale(self): return self._ball_scale
    @ball_scale.setter
    def ball_scale(self, val):
        self._ball_scale = val
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self._ball_scale != 1.0:
            painter.translate(self.width()/2, self.height()/2)
            painter.scale(self._ball_scale, self._ball_scale)
            painter.translate(-self.width()/2, -self.height()/2)
        super().paintEvent(event)
        
    def execute_action(self):
        if self.action_cmd:
            try:
                run_quick_action(self.action_cmd)
            except OSError:
                pass

    def animate_to(self, pos, opacity, scale=1.0, duration=600, delay=0):
        if hasattr(self, "_current_anim"):
            self._current_anim.stop()
        
        self._current_anim = QParallelAnimationGroup(self)
        
                            
        p_anim = QPropertyAnimation(self, b"pos")
        p_anim.setDuration(duration)
        p_anim.setEasingCurve(QEasingCurve.Type.OutBack if opacity > 0 else QEasingCurve.Type.OutExpo)
        p_anim.setEndValue(pos)
        
                           
        o_anim = QPropertyAnimation(self._opacity_effect, b"opacity")
        o_anim.setDuration(duration)
        o_anim.setEndValue(opacity)

                         
        s_anim = QPropertyAnimation(self, b"ball_scale")
        s_anim.setDuration(duration)
        s_anim.setEasingCurve(QEasingCurve.Type.OutBack)
        s_anim.setEndValue(scale)
        
        self._current_anim.addAnimation(p_anim)
        self._current_anim.addAnimation(o_anim)
        self._current_anim.addAnimation(s_anim)
        
        if delay > 0:
            QTimer.singleShot(delay, self._current_anim.start)
        else:
            self._current_anim.start()

# TaskEditorDialog class removed since we are integrating it directly into the island.

class DynamicIsland(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HM-Bar")
        self.setWindowIcon(get_app_icon())
        self.setAcceptDrops(True)
        
                                                                        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                            Qt.WindowType.WindowStaysOnTopHint | 
                            Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        
        self.compatibility_mode = False
        
        self.accent_color = self.get_windows_accent_color()
        self.album_accent_color = QColor(0, 0, 0)
        self.gradient_phase = 0.0
        self.animation_style = "Theme Signature"
        self.island_style = "Default" 
        
        self.setObjectName("IslandWidget")
        self.setStyleSheet(get_stylesheet(self.accent_color))
        
        self.last_power_plugged = psutil.sensors_battery().power_plugged if psutil.sensors_battery() else False
        
                                                         
        self._island_w = 180
        self._island_h = 40
        self.island_w_anim = QPropertyAnimation(self, b"island_w")
        self.island_h_anim = QPropertyAnimation(self, b"island_h")
        for anim in [self.island_w_anim, self.island_h_anim]:
            anim.setDuration(520)
            anim.setEasingCurve(QEasingCurve.Type.OutBack)
            
        self.shine_phase = -1.0
        self.shine_anim = QPropertyAnimation(self, b"shine_phase")
        self.shine_anim.setDuration(1800)
        self.shine_anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        
        self.charging_phase = 0.0
        self.power_event_kind = "plug"
        self.charging_anim = QPropertyAnimation(self, b"charging_phase")
        self.charging_anim.setDuration(2600)
        self.charging_anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self.charging_cleanup_timer = QTimer(self, singleShot=True)
        self.charging_cleanup_timer.timeout.connect(self.cleanup_charging_anim)
        
        self.is_dialog_open = False
        self.is_editing_tasks = False
        
        self._weather_bg_opacity = 0.0
        self.weather_bg_anim = QPropertyAnimation(self, b"weather_bg_opacity")
        self.weather_bg_anim.setDuration(1200)
        self.weather_bg_anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        
        self.weather_bg_phase = 0.0
        
        self._perf_bg_opacity = 0.0
        self.perf_bg_anim = QPropertyAnimation(self, b"perf_bg_opacity")
        self.perf_bg_anim.setDuration(1200)
        self.perf_bg_anim.setEasingCurve(QEasingCurve.Type.InOutSine)

        self._calendar_bg_opacity = 0.0
        self.calendar_bg_anim = QPropertyAnimation(self, b"calendar_bg_opacity")
        self.calendar_bg_anim.setDuration(1200)
        self.calendar_bg_anim.setEasingCurve(QEasingCurve.Type.InOutSine)

        self._month_bg_opacity = 0.0
        self.month_bg_anim = QPropertyAnimation(self, b"month_bg_opacity")
        self.month_bg_anim.setDuration(1200)
        self.month_bg_anim.setEasingCurve(QEasingCurve.Type.InOutSine)

        self.power_timer = QTimer(self)
        self.power_timer.timeout.connect(self.check_power_status)
        self.power_timer.start(2000)
        
                              
        self.IDLE_W, self.IDLE_H = 180, 40
        self.EXP_W, self.EXP_H = 340, 100
        self.PERF_W, self.PERF_H = 360, 180
        self.MUSIC_W, self.MUSIC_H = 420, 76
        self.NOTIFY_W, self.NOTIFY_H = 380, 40
        self.WEATHER_W, self.WEATHER_H = 360, 160
        self.CALENDAR_W, self.CALENDAR_H = 420, 165
        self.MONTH_W, self.MONTH_H = 360, 140
        self.EDIT_W, self.EDIT_H = 540, 520
        self.WIDE_W = 1200                                             
        
        self.is_charging = False
        
        self.current_state = "Idle"
        self.media_state = "Idle"
        self.media_title, self.media_artist = "", ""
        self.features = ["perf", "media", "weather", "calendar", "month", "basics"]
        self.current_feature_index = 0
        self.showing_lyrics = False
        self.media_lyric_text = ""
        self.pending_lyric = ""
        self.cover = QPixmap()
        self.cover_intro = QTimer(self, singleShot=True)
        self.cover_intro.timeout.connect(self.finish_cover_intro)
        self.cover_entrance = False
        self.COMPACT_LYRIC_W = 360
        self.EXPANDED_LYRIC_W = 435
        
                            
        self.basic_controls_index = 0
        self.basic_controls_items = [
            {"name": "Shutdown", "icon": "mdi.power", "cmd": "shutdown /s /t 0"},
            {"name": "Restart", "icon": "mdi.refresh", "cmd": "shutdown /r /t 0"},
            {"name": "Sleep", "icon": "mdi.sleep", "cmd": "rundll32.exe powrprof.dll,SetSuspendState 0,1,0"},
            {"name": "File Explorer", "icon": "mdi.folder-outline", "cmd": "explorer ."},
            {"name": "Settings", "icon": "mdi.cog-outline", "cmd": "start ms-settings:"},
            {"name": "Task Manager", "icon": "mdi.chart-bubble", "cmd": "taskmgr"},
            {"name": "Chrome", "icon": "mdi.google-chrome", "cmd": "start chrome"},
            {"name": "YouTube", "icon": "mdi.youtube", "cmd": "https://www.youtube.com"},
            {"name": "CMD", "icon": "mdi.console", "cmd": "start cmd"}
        ]
        self.control_balls = []
        
                                  
        self.event_title, self.event_text = "", ""
        self.desktop_alerts = deque(maxlen=8)
        self.active_desktop_alert = None
        self.revert_timer = QTimer(self, singleShot=True)
        self.revert_timer.timeout.connect(self.finish_transient)
        
        self.load_settings()
        self.setup_monitors()
        self.init_ui()
        self.workspace = Workspace(self)
        self.apply_theme()
        
        self.master_timer = QTimer(self); self.master_timer.timeout.connect(self.update_content); self.master_timer.start(1000)
        self.anim_timer = QTimer(self); self.anim_timer.timeout.connect(self.update_animation); self.anim_timer.start(16)
        self.hit_timer = QTimer(self); self.hit_timer.timeout.connect(self.check_mouse_position); self.hit_timer.start(25)
        
                                                                            
        self.setFixedSize(1200, 700); self.recenter_window()
        
        self.anim_group = QParallelAnimationGroup()
        self.opacity_anim = QPropertyAnimation(self.content_opacity, b"opacity"); self.opacity_anim.setDuration(850); self.opacity_anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        
        self.anim_group.addAnimation(self.island_w_anim); self.anim_group.addAnimation(self.island_h_anim)
        self.anim_group.addAnimation(self.opacity_anim)
        self.transition_refresh = QTimer(self, singleShot=True)
        self.transition_refresh.timeout.connect(self.update_feature_view)
        self.preferences = None
        self.refresh_preferences()
        self.preferences_timer = QTimer(self, interval=1000)
        self.preferences_timer.timeout.connect(self.refresh_preferences)
        self.preferences_timer.start()
        self.launcher = self.create_launcher()
        self.apply_theme()
        self.launcher_panel_hold = QTimer(self, singleShot=True)
        self.visibility_hotkey = VisibilityHotkey(QApplication.instance(), int(self.winId()), self.toggle_visibility)
        self.setup_tray()


    def refresh_preferences(self):
        preferences = read_json(PREFERENCES)
        if preferences == self.preferences:
            return
        old = self.preferences or {}
        self.preferences = preferences
        for key in ("theme", "custom_accent", "island_style", "animation_style"):
            if key in preferences:
                self.settings[key] = preferences[key]
        self.island_style = self.settings.get("island_style", "Default")
        self.animation_style = self.settings.get("animation_style", "Theme Signature")
        self.media_monitor.priority = preferences.get("media_priority", "Auto")
        self.media_monitor.lyrics_enabled = preferences.get("lyrics_enabled", True)
        if not self.media_monitor.lyrics_enabled:
            self.pending_lyric = ""
            self.showing_lyrics = False
            self.media_lyric_text = ""
        panel = preferences.get("default_panel")
        if panel != old.get("default_panel"):
            feature = "perf" if panel == "Performance" else str(panel).lower()
            if feature in self.features:
                self.current_feature_index = self.features.index(feature)
        self.apply_theme()
        self.recenter_window()
        self.update_island_geometry(self.get_island_rect(), self.get_current_radius())
        self.execute_liquid_transition()

    def open_settings(self):
        if getattr(sys, "frozen", False):
            command = [str(Path(sys.executable).with_name("HM-Bar-Settings.exe"))]
        else:
            command = [sys.executable, str(Path(__file__).with_name("settings_app.py"))]
        try:
            subprocess.Popen(command)
        except OSError as error:
            QMessageBox.warning(self, "Open settings", str(error))

    def show_compact_media(self):
        preferences = getattr(self, "preferences", None) or {}
        return preferences.get("show_now_playing", True) and self.media_state in ("Playing", "Paused")

    def update_media_source(self, source):
        self.cover = QPixmap()
        self.cover_entrance = False
        if source:
            label = "Spotify" if "spotify" in source.lower() else source
            self.status_text.setToolTip(f"Media source: {label}")
            if (self.preferences or {}).get("auto_open_media", True):
                self.current_feature_index = self.features.index("media")
                if self.current_state == "Hover":
                    self.execute_liquid_transition()
        else:
            self.status_text.setToolTip("")


    @pyqtProperty(float)
    def weather_bg_opacity(self): return self._weather_bg_opacity
    @weather_bg_opacity.setter
    def weather_bg_opacity(self, val): self._weather_bg_opacity = val; self.update()

    @pyqtProperty(float)
    def perf_bg_opacity(self): return self._perf_bg_opacity
    @perf_bg_opacity.setter
    def perf_bg_opacity(self, val): self._perf_bg_opacity = val; self.update()

    @pyqtProperty(float)
    def calendar_bg_opacity(self): return self._calendar_bg_opacity
    @calendar_bg_opacity.setter
    def calendar_bg_opacity(self, val): self._calendar_bg_opacity = val; self.update()

    @pyqtProperty(float)
    def month_bg_opacity(self): return self._month_bg_opacity
    @month_bg_opacity.setter
    def month_bg_opacity(self, val): self._month_bg_opacity = val; self.update()

    def load_settings(self):
        if getattr(sys, 'frozen', False):
            base_path = os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.abspath(__file__))
            
        profile = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DynamicIslandPro"
        profile.mkdir(parents=True, exist_ok=True)
        self.config_path = profile / "settings.json"
        source = self.config_path if self.config_path.exists() else Path(base_path) / "config.json"
        if not source.exists():
            source = Path(__file__).with_name("config.json")

        if source.exists():
            try:
                with source.open(encoding="utf-8") as f:
                    self.settings = json.load(f)
            except:
                self.settings = {"location": "Varanasi, India", "lat": 25.3333, "lon": 83.0, "compatibility_mode": False, "tasks": DEFAULT_TASKS}
        else:
            self.settings = {"location": "Varanasi, India", "lat": 25.3333, "lon": 83.0, "compatibility_mode": False, "tasks": DEFAULT_TASKS}
        
        if "tasks" not in self.settings:
            self.settings["tasks"] = DEFAULT_TASKS
        
        self.compatibility_mode = self.settings.get("compatibility_mode", False)
        self.island_style = self.settings.get("island_style", "Default")
        self.animation_style = self.settings.get("animation_style", "Theme Signature")
        
        if hasattr(self, 'weather_monitor'):
            self.weather_monitor.city = self.settings.get("location", "Varanasi, India")
            self.weather_monitor.lat = self.settings.get("lat", 25.3333)
            self.weather_monitor.lon = self.settings.get("lon", 83.0)
            self.weather_monitor.refresh()

    def save_settings(self):
        self.settings["location"] = self.weather_monitor.city
        self.settings["lat"] = self.weather_monitor.lat
        self.settings["lon"] = self.weather_monitor.lon
        self.settings["compatibility_mode"] = self.compatibility_mode
        self.settings["island_style"] = self.island_style
        self.settings["animation_style"] = self.animation_style
        # self.settings["tasks"] is updated directly by the task editor or elsewhere
        temporary = self.config_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.settings, indent=4), encoding="utf-8")
        temporary.replace(self.config_path)

    def _menu_stylesheet(self):
        t = theme_tokens(self.surface_color.name(), self.accent_color)
        return f"""
            QMenu {{
                background-color: {t['bg_elevated']};
                color: {t['text']};
                border: 1px solid {t['border_strong']};
                padding: 6px;
                border-radius: 10px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 12px;
            }}
            QMenu::item {{
                padding: 6px 14px;
                border-radius: 6px;
            }}
            QMenu::item:selected {{
                background-color: {t['accent_soft']};
                color: {t['text']};
            }}
            QMenu::separator {{
                height: 1px;
                background: {t['border']};
                margin: 4px 8px;
            }}
        """

    def _apply_lyric_alpha(self, alpha: float):
        if not hasattr(self, "lyric_strip"):
            return
        tint = lyric_text_color(self.accent_color)
        a = max(60, min(255, int(255 * float(alpha))))
        bg_a = max(40, min(156, int(156 * float(alpha))))
        bdr_a = max(8, min(28, int(28 * float(alpha))))
        self.lyric_strip.setStyleSheet(
            f"color: rgba({tint.red()}, {tint.green()}, {tint.blue()}, {a});"
            f" background-color: rgba(8, 10, 16, {bg_a});"
            f" border: 1px solid rgba(255, 255, 255, {bdr_a});"
            " border-radius: 9px; margin-left: 22px; margin-right: 22px;"
            " padding: 2px 12px; font-size: 12px; font-weight: 600;"
        )

    def apply_theme(self):
        theme_key = resolve_theme_name(self.settings.get("theme"))
        surface, accent = THEMES[theme_key]
        custom = QColor(self.settings.get("custom_accent", ""))
        self.accent_color = custom.name() if custom.isValid() else accent or self.get_windows_accent_color()
        self.surface_color = QColor(surface)
        self.setStyleSheet(get_stylesheet(self.accent_color))
        if hasattr(self, "lyric_strip"):
            self._apply_lyric_alpha(1.0)
        self.workspace.apply_theme(surface, self.accent_color)
        if hasattr(self, "launcher"):
            self.launcher.apply_theme(surface, self.accent_color)
        if hasattr(self, "tray_menu"):
            self.tray_menu.setStyleSheet(self._menu_stylesheet())
        if hasattr(self, "perf_bars"):
            bar_css = (
                "QProgressBar { background-color: rgba(255, 255, 255, 22); border-radius: 3px; border: none; }"
                f" QProgressBar::chunk {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {self.accent_color}, stop:1 #65e6b7); border-radius: 3px; }}"
            )
            for bar in self.perf_bars:
                bar.setStyleSheet(bar_css)
        if hasattr(self, "month_dots"):
            self.month_perc_label.setStyleSheet(f"color: {self.accent_color}; font-weight: bold; font-size: 14px;")
            for idx, dot in enumerate(self.month_dots):
                color = self.accent_color if (idx + 1) <= self.month_days_now else "rgba(255, 255, 255, 34)"
                dot.setStyleSheet(f"background-color: {color}; border-radius: 6px;")
        if hasattr(self, "task_save_btn"):
            self.edit_list.setStyleSheet(
                f"QListWidget {{ background: transparent; border: none; }}"
                f" QListWidget::item {{ background: rgba(255,255,255,12); border-radius: 10px; padding: 10px; margin-bottom: 5px; }}"
                f" QListWidget::item:selected {{ border: 1px solid {self.accent_color}; }}"
            )
            input_style = (
                f"QLineEdit, QComboBox {{ background-color: rgba(255, 255, 255, 14); border: 1px solid rgba(255, 255, 255, 22); border-radius: 8px; color: white; padding: 10px; font-size: 13px; }}"
                f" QLineEdit:focus {{ border: 1px solid {self.accent_color}; }}"
            )
            for field in (self.edit_name, self.edit_time, self.edit_cat):
                field.setStyleSheet(input_style)
            self.task_save_btn.setStyleSheet(f"background-color: {self.accent_color}; color: #0e1729; border-radius: 10px; padding: 12px; font-weight: bold;")
        self.media_seek.set_accent(self.accent_color)
        self.update_content()

    def choose_theme(self, name):
        self.settings["theme"] = name
        save_preferences({"theme": name})
        self.apply_theme()
        self.save_settings()

    def choose_accent(self):
        self.is_dialog_open = True
        try:
            color = QColorDialog.getColor(QColor(self.accent_color), self, "Custom accent")
        finally:
            self.is_dialog_open = False
        if color.isValid():
            self.settings["custom_accent"] = color.name()
            save_preferences({"custom_accent": color.name()})
            self.apply_theme()
            self.save_settings()

    def reset_accent(self):
        self.settings.pop("custom_accent", None)
        save_preferences({"custom_accent": ""})
        self.apply_theme()
        self.save_settings()

    def create_launcher(self):
        entries = [
            ("Timer", "mdi.timer-outline", "#b7a6ff", lambda: self.open_workspace_page(0)),
            ("Spotify", "mdi.spotify", "#70eb9b", self.open_spotify),
            ("Weather", "mdi.weather-partly-cloudy", "#83c6ff", lambda: self.open_island_panel("weather")),
            ("Music", "mdi.music", "#f3aaff", lambda: self.open_island_panel("media")),
            ("Calendar", "mdi.calendar", "#ffa9a3", lambda: self.open_island_panel("calendar")),
            ("Month", "mdi.calendar-month", "#ffc58b", lambda: self.open_island_panel("month")),
            ("Notes", "mdi.note-text-outline", "#f6d38d", lambda: self.open_workspace_page(1)),
            ("File Shelf", "mdi.folder-outline", "#abadff", lambda: self.open_workspace_page(2)),
            ("Performance", "mdi.speedometer", "#8de9d9", lambda: self.open_island_panel("perf")),
            ("Quick Apps", "mdi.apps", "#94c9ff", lambda: self.open_island_panel("basics")),
            ("AirPad", "mdi.cellphone", "#81dfef", lambda: self.open_workspace_page(3)),
            ("Desktop Tools", "mdi.laptop", "#9dbfff", lambda: self.open_workspace_page(4)),
            ("Clipboard", "mdi.clipboard-outline", "#9cdaa9", lambda: self.open_workspace_page(5)),
            ("Notifications", "mdi.bell-outline", "#a4c9ff", self.open_notifications),
            ("Sabri", "mdi.book-open-variant", "#b7a6ff", self.open_sabri),
            ("Themes & Settings", "mdi.cog-outline", "#ded2ff", self.open_settings),
        ]
        return AppLauncher(self, entries)

    def open_sabri(self):
        self.workspace.tabs.setCurrentWidget(self.workspace.sabri)
        self.workspace.sabri.refresh()
        self.show_workspace()

    def open_notifications(self):
        self.workspace.tabs.setCurrentWidget(self.workspace.notifications.list.parentWidget())
        self.show_workspace()

    def open_workspace_page(self, page):
        self.workspace.tabs.setCurrentIndex(page)
        self.show_workspace()

    def open_spotify(self):
        try:
            os.startfile("spotify:")
        except OSError:
            webbrowser.open("https://open.spotify.com/")

    def open_island_panel(self, feature):
        self.current_feature_index = self.features.index(feature)
        self.revert_timer.stop()
        self.current_state = "Hover"
        self.execute_liquid_transition()
        self.launcher_panel_hold.start(6000)

    def mousePressEvent(self, event):
        if self.get_island_rect().contains(event.position()):
            if event.button() == Qt.MouseButton.MiddleButton:
                self.open_workspace_page(5)
                event.accept()
                return
            if event.button() == Qt.MouseButton.LeftButton and self.current_state == "Notify" and self.active_desktop_alert:
                self.revert_timer.stop()
                self.active_desktop_alert = None
                self.desktop_alerts.clear()
                self.change_state("Idle")
                self.open_notifications()
                event.accept()
                return
        super().mousePressEvent(event)

    def dragEnterEvent(self, event):
        if self.workspace.accepts_stash(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()

    def dropEvent(self, event):
        try:
            self.workspace.stash(event.mimeData())
        except OSError as error:
            QMessageBox.warning(self, "File Shelf", str(error))
            return
        self.show_workspace()
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.get_island_rect().contains(event.position()):
            self.revert_timer.stop()
            rect = self.get_island_rect().toAlignedRect()
            rect.moveTopLeft(self.mapToGlobal(rect.topLeft()))
            self.launcher.open_below(
                rect, self.screen().availableGeometry(),
                animated=(self.preferences or {}).get("launcher_animations", True),
            )
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(get_app_icon(), self)
        self.tray_icon.setToolTip("HM-Bar · Double-click island for launcher · Ctrl+H to hide/show")
        self.tray_menu = QMenu()
        self.tray_menu.setStyleSheet(self._menu_stylesheet())
        self.tray_toggle_action = self.tray_menu.addAction("Hide Island (Ctrl+H)", self.toggle_visibility)
        self.tray_menu.addAction("Open Launcher", self.open_launcher_from_tray)
        self.tray_menu.addAction("Open Workspace", self.show_workspace)
        self.tray_menu.addAction("Settings…", self.open_settings)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Quit HM-Bar", self.close)
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.toggle_visibility()

    def open_launcher_from_tray(self):
        if not self.isVisible():
            self.toggle_visibility()
        self.revert_timer.stop()
        rect = self.get_island_rect().toAlignedRect()
        rect.moveTopLeft(self.mapToGlobal(rect.topLeft()))
        self.launcher.open_below(
            rect, self.screen().availableGeometry(),
            animated=(self.preferences or {}).get("launcher_animations", True),
        )

    def toggle_visibility(self):
        if self.isVisible():
            self.launcher.close()
            self.desktop_alerts.clear()
            self.active_desktop_alert = None
            self.revert_timer.stop()
            self.launcher_panel_hold.stop()
            self.hide()
            if hasattr(self, "tray_toggle_action"):
                self.tray_toggle_action.setText("Show Island (Ctrl+H)")
        else:
            self.current_state = "Idle"
            self.recenter_window()
            self.update_feature_view()
            self.execute_liquid_transition()
            self.show()
            self.raise_()
            if hasattr(self, "tray_toggle_action"):
                self.tray_toggle_action.setText("Hide Island (Ctrl+H)")

    def show_workspace(self):
        self.workspace.show()
        self.workspace.raise_()
        self.workspace.activateWindow()

    def change_location_dialog(self):
        city, ok = QInputDialog.getText(self, "Change Location", "Enter City Name:", text=self.weather_monitor.city)
        if ok and city:
            success, msg = self.weather_monitor.set_location(city)
            if success:
                self.save_settings()
                self.show_notification("Weather", "Location Updated", f"Now showing weather for {msg}")
            else:
                self.show_notification("Weather", "Error", f"Could not find location: {city}")

    def get_current_radius(self):
        if self.island_style == "Notch Nook":
            return min(self._island_h / 2.0, 18.0)
        return min(self._island_h / 2.0, 30.0)

    @pyqtProperty(int)
    def island_w(self): return self._island_w
    @island_w.setter
    def island_w(self, val): 
        self._island_w = val
        self.update_island_geometry(self.get_island_rect(), self.get_current_radius())
        self.update()

    @pyqtProperty(int)
    def island_h(self): return self._island_h
    @island_h.setter
    def island_h(self, val): 
        self._island_h = val
        self.update_island_geometry(self.get_island_rect(), self.get_current_radius())
        self.update()

    def build_notch_path(self, rect):
        radius = self.get_current_radius()
        scoop = min(radius * 1.4, 25.0, max(0.0, rect.height() - radius))
        path = QPainterPath()
        path.moveTo(rect.left() - scoop, rect.top())
        path.cubicTo(
            rect.left() - scoop * 0.05, rect.top(),
            rect.left(), rect.top() + scoop * 0.05,
            rect.left(), rect.top() + scoop
        )
        path.lineTo(rect.left(), rect.bottom() - radius)
        path.quadTo(rect.left(), rect.bottom(), rect.left() + radius, rect.bottom())
        path.lineTo(rect.right() - radius, rect.bottom())
        path.quadTo(rect.right(), rect.bottom(), rect.right(), rect.bottom() - radius)
        path.lineTo(rect.right(), rect.top() + scoop)
        path.cubicTo(
            rect.right(), rect.top() + scoop * 0.05,
            rect.right() + scoop * 0.05, rect.top(),
            rect.right() + scoop, rect.top()
        )
        path.lineTo(rect.left() - scoop, rect.top())
        path.closeSubpath()
        return path

    def _draw_shape(self, painter, rect, radius):
        if self.island_style == "Notch Nook":
            painter.drawPath(self.build_notch_path(rect))
        else:
            painter.drawRoundedRect(rect, radius, radius)

    def paintEvent(self, a0: QPaintEvent):
        painter = QPainter(self); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.get_island_rect()
        p_rect = rect.adjusted(1, 1, -1, -1)
        radius = self.get_current_radius()
        is_notch = self.island_style == "Notch Nook"
        is_glass = self.island_style == "Liquid Glass"

        if self.charging_phase > 0.0:
            self.paint_charging_ears(painter, rect, radius)
        
        painter.setPen(Qt.PenStyle.NoPen)

        if is_notch:
            notch_path = self.build_notch_path(rect)
            for i in range(5):
                painter.setBrush(QColor(0, 0, 0, 15 - i*3))
                shadow_rect = rect.adjusted(i, 0, -i, -i)
                painter.drawPath(self.build_notch_path(shadow_rect))
            painter.setBrush(self.surface_color)
            painter.drawPath(notch_path)
        else:
            for i in range(5): 
                painter.setBrush(QColor(0, 0, 0, 15 - i*3))
                painter.drawRoundedRect(rect.adjusted(i, i, -i, -i), radius, radius)
            if is_glass:
                glass_base = QColor(self.surface_color)
                glass_base.setAlpha(212)
                glass_grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                glass_grad.setColorAt(0.0, glass_base.lighter(135))
                glass_grad.setColorAt(0.45, glass_base)
                glass_grad.setColorAt(1.0, glass_base.darker(115))
                painter.setBrush(glass_grad)
            else:
                painter.setBrush(self.surface_color)
            painter.drawRoundedRect(rect, radius, radius)

        if self._weather_bg_opacity > 0.0:
            self._paint_panel_bg(painter, rect, radius, self._weather_bg_opacity, QColor(20, 40, 100), QColor(10, 20, 60),
                                 ((QColor(60, 130, 250, 120), 1.0, 0.0, 0.7, 0.0, 0.3, 0.2, 0.6),
                                  (QColor(40, 80, 220, 100), 1.0, 1.0, 0.7, 2.0, 0.3, 0.2, 0.6)))
        if self._perf_bg_opacity > 0.0:
            self._paint_panel_bg(painter, rect, radius, self._perf_bg_opacity, QColor(0, 40, 20), QColor(0, 20, 10),
                                 ((QColor(50, 255, 50, 80), 0.8, 0.0, 0.5, 0.0, 0.35, 0.25, 0.5),
                                  (QColor(200, 255, 0, 60), 0.8, 1.5, 0.5, 1.0, 0.35, 0.25, 0.5)))
        if self._calendar_bg_opacity > 0.0:
            self._paint_panel_bg(painter, rect, radius, self._calendar_bg_opacity, QColor(60, 40, 0), QColor(30, 20, 0),
                                 ((QColor(255, 180, 0, 90), 0.9, 0.0, 0.6, 0.0, 0.3, 0.2, 0.55),
                                  (QColor(255, 255, 0, 60), 0.9, 2.0, 0.6, 1.0, 0.3, 0.2, 0.55)))
        if self._month_bg_opacity > 0.0:
            self._paint_panel_bg(painter, rect, radius, self._month_bg_opacity, QColor(30, 0, 50), QColor(15, 0, 30),
                                 ((QColor(180, 0, 255, 80), 1.1, 0.0, 0.8, 0.0, 0.3, 0.2, 0.5),
                                  (QColor(255, 0, 180, 60), 1.1, 1.0, 0.8, 1.2, 0.3, 0.2, 0.5)))
            
        clip_path = QPainterPath()
        if is_notch:
            clip_path = self.build_notch_path(rect)
        else:
            clip_path.addRoundedRect(QRectF(rect), radius, radius)
        painter.setClipPath(clip_path)

        can_anim = (self.current_state in ("Hover", "Notify") and self.features[self.current_feature_index] == "media") or\
                   (self.current_state == "Idle" and self.features[self.current_feature_index] == "media" and self.media_state in ("Playing", "Paused"))
        
        if self.animation_style != "Off":
            paint_theme_signature(
                painter,
                QRectF(rect),
                clip_path,
                self.settings.get("theme"),
                self.gradient_phase,
                QColor(self.accent_color),
            )
        if can_anim:
            if self.animation_style == "Glow Sweep": self.paint_glow_sweep(painter, rect, radius)
            elif self.animation_style == "Fluid Blobs": self.paint_fluid_blobs(painter, rect, radius)
            elif self.animation_style == "Neon Border": self.paint_neon_border(painter, rect, radius)
        # Soft dark readability scrim behind text & compact lyrics on bright animated themes
        if can_anim or self.current_state == "Notify":
            scrim = QLinearGradient(rect.left(), rect.center().y(), rect.right(), rect.center().y())
            scrim.setColorAt(0.0, QColor(8, 10, 16, 20))
            scrim.setColorAt(0.18, QColor(8, 10, 16, 86))
            scrim.setColorAt(0.82, QColor(8, 10, 16, 86))
            scrim.setColorAt(1.0, QColor(8, 10, 16, 20))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(scrim)
            painter.drawRoundedRect(p_rect, radius, radius)
        elif is_glass:
            sheen = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            sheen.setColorAt(0.0, QColor(255, 255, 255, 42))
            sheen.setColorAt(0.38, QColor(255, 255, 255, 8))
            sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
            painter.setBrush(sheen)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(p_rect, radius, radius)
            rim = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            rim.setColorAt(0.0, QColor(255, 255, 255, 95))
            rim.setColorAt(0.5, QColor(255, 255, 255, 36))
            rim.setColorAt(1.0, QColor(255, 255, 255, 18))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QBrush(rim), 1.3))
            painter.drawRoundedRect(p_rect, radius, radius)
        else:
            if not is_notch:
                painter.setBrush(Qt.BrushStyle.NoBrush); painter.setPen(QPen(QColor(255, 255, 255, 30), 1.2))
                painter.drawRoundedRect(p_rect, radius, radius)
            else:
                painter.setBrush(Qt.BrushStyle.NoBrush); painter.setPen(QPen(QColor(255, 255, 255, 26), 1.0))
                painter.drawPath(self.build_notch_path(p_rect))

        if self.shine_phase > 0.0 and self.shine_phase < 1.0:
            self.paint_shine_sweep(painter, rect, radius)
        
        painter.setClipping(False)                   
                                     

    def paint_shine_sweep(self, painter, rect, radius):
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        
                                                               
        p = self.shine_phase
        if p <= 0 or p >= 1.0: return
        
                                                    
        opacity = math.sin(p * math.pi)
        
        start_x = 35
        max_reach = rect.width() * 1.5
        current_expansion = max_reach * p
        base_alpha = int(220 * math.sin(p * math.pi))
        for i in range(2):
            jitter_x = 0; jitter_y = 0
            W = current_expansion * (0.6 + i * 0.1)
            h = rect.height()
            target_x = start_x + (current_expansion * 0.4) + jitter_x
            target_y = (h / 2) + jitter_y
            painter.save()
            painter.translate(target_x, target_y)
            painter.scale(2.5, 0.8) 
            grad = QRadialGradient(QPointF(0, 0), W / 2)
            alpha = int(base_alpha * (1.0 - i * 0.3))
            grad.setColorAt(0.0, QColor(255, 255, 255, alpha))
            grad.setColorAt(0.3, QColor(0, 160, 255, int(alpha * 0.6)))
            grad.setColorAt(0.6, QColor(90, 0, 255, int(alpha * 0.15)))
            grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            painter.setBrush(grad); painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(0, 0), W / 2, W / 2)
            painter.restore()
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    def paint_glow_sweep(self, painter, rect, radius):
        glow = QColor(self.album_accent_color); glow.setAlpha(78)
        gradient = QLinearGradient(0, 0, rect.width(), 0); gradient.setSpread(QLinearGradient.Spread.RepeatSpread)
        gradient.setColorAt(0.0, Qt.GlobalColor.transparent); gradient.setColorAt(0.5, glow); gradient.setColorAt(1.0, Qt.GlobalColor.transparent)
        brush = QBrush(gradient); transform = QTransform(); transform.translate(self.gradient_phase * rect.width() * 2, 0); brush.setTransform(transform)
        painter.setBrush(brush); self._draw_shape(painter, rect, radius)

    def paint_fluid_blobs(self, painter, rect, radius):
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        glow_color = QColor(self.album_accent_color); glow_color.setAlpha(72); p = self.gradient_phase * 2 * math.pi
        x1, y1 = rect.width() * (0.2 + 0.15 * math.sin(p)), rect.height() * (0.5 + 0.25 * math.cos(p))
        g1 = QRadialGradient(x1, y1, rect.width() * 0.45); g1.setColorAt(0, glow_color); g1.setColorAt(1, Qt.GlobalColor.transparent)
        painter.setBrush(g1); self._draw_shape(painter, rect, radius)
        x2, y2 = rect.width() * (0.8 + 0.15 * math.cos(p * 0.7)), rect.height() * (0.5 + 0.25 * math.sin(p * 1.2))
        g2 = QRadialGradient(x2, y2, rect.width() * 0.35); g2.setColorAt(0, QColor(glow_color).lighter(125)); g2.setColorAt(1, Qt.GlobalColor.transparent)
        painter.setBrush(g2); self._draw_shape(painter, rect, radius)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    def paint_neon_border(self, painter, rect, radius):
        conical = QConicalGradient(QPointF(rect.center()), self.gradient_phase * 360)
        for i, c in enumerate(["#F00", "#FF0", "#0F0", "#0FF", "#00F", "#F0F", "#F00"]):
            conical.setColorAt(i / 6.0, QColor(c))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(conical), 2.2))
        pr = rect.adjusted(1, 1, -1, -1)
        if self.island_style == "Notch Nook":
            painter.drawPath(self.build_notch_path(pr))
        else:
            painter.drawRoundedRect(pr, radius, radius)

    def update_animation(self):
        self.gradient_phase = (self.gradient_phase + 0.0055) % 1.0
        self.weather_bg_phase = (self.weather_bg_phase + 0.003) % 1.0
        if hasattr(self, "equalizer") and self.equalizer.isVisible():
            eq_accent = self.album_accent_color if (self.album_accent_color != QColor(0, 0, 0) and self.album_accent_color.lightness() >= 115) else lyric_text_color(self.accent_color)
            self.equalizer.set_state(self.media_state == "Playing", eq_accent)
            self.equalizer.advance(self.gradient_phase)
        active_theme = resolve_theme_name(self.settings.get("theme"))
        if self.current_state in ("Hover", "Notify") or self.media_state in ("Playing", "Paused") or\
           (self.animation_style != "Off" and active_theme != "Obsidian") or\
           self._weather_bg_opacity > 0.0 or self._perf_bg_opacity > 0.0 or\
           self._calendar_bg_opacity > 0.0 or self._month_bg_opacity > 0.0: 
            self.update()

    def get_windows_accent_color(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM")
            v, _ = winreg.QueryValueEx(key, "ColorizationColor"); winreg.CloseKey(key); return f"#{(v & 0xFFFFFF):06x}"
        except: return "#0078D7"

    def get_shine_phase(self): return self._shine_phase
    def set_shine_phase(self, value): self._shine_phase = value; self.update()
    shine_phase = pyqtProperty(float, get_shine_phase, set_shine_phase)

    def get_charging_phase(self): return self._charging_phase
    def set_charging_phase(self, value): self._charging_phase = value; self.update()
    charging_phase = pyqtProperty(float, get_charging_phase, set_charging_phase)

    def set_autostart(self, enabled):
        executable = Path(sys.executable)
        command = (
            subprocess.list2cmdline([str(executable)])
            if getattr(sys, "frozen", False)
            else subprocess.list2cmdline([str(executable.with_name("pythonw.exe")), str(Path(__file__).resolve())])
        )
        try:
            set_autostart_enabled(enabled, command)
        except OSError as error:
            QMessageBox.warning(self, "Startup setting", str(error))
            return
        self.settings["start_with_windows"] = enabled
        self.save_settings()

    def init_ui(self):
        self.main_layout = QVBoxLayout(self); self.main_layout.setContentsMargins(0, 0, 0, 0); self.main_layout.setSpacing(0)
        self.island_root = QWidget(self)
        self.island_root.setObjectName("IslandRoot")
        # Reduced horizontal margins from 15 to 5 to prevent clipping of wide content
        self.island_root_layout = QVBoxLayout(self.island_root); self.island_root_layout.setContentsMargins(5, 0, 5, 0); self.island_root_layout.setSpacing(0)
        self.content_container = QWidget(); self.content_layout = QVBoxLayout(self.content_container); self.content_layout.setContentsMargins(0, 0, 0, 0); self.content_layout.setSpacing(0)
        self.content_opacity = QGraphicsOpacityEffect(self.content_container); self.content_container.setGraphicsEffect(self.content_opacity)
        self.header_widget = QWidget(); self.header_layout = QHBoxLayout(self.header_widget); self.header_layout.setContentsMargins(25, 0, 25, 0); self.header_layout.setSpacing(10)
        self.status_icon = MediaIcon(); self.status_icon.setObjectName("IconLabel")
        self.status_icon.setPixmap(qta.icon('mdi.circle', color=self.accent_color).pixmap(20, 20))
        self.status_text = ElidedLabel(); self.status_text.setObjectName("TitleLabel")
        self.header_layout.addWidget(self.status_icon); self.header_layout.addWidget(self.status_text, 1)
        self.media_controls = QWidget(); self.media_controls_layout = QHBoxLayout(self.media_controls); self.media_controls_layout.setContentsMargins(0, 0, 0, 0); self.media_controls_layout.setSpacing(2)
        self.btn_prev = QPushButton(icon=qta.icon('mdi.skip-previous', color='white')); self.btn_play = QPushButton(icon=qta.icon('mdi.play', color='white')); self.btn_next = QPushButton(icon=qta.icon('mdi.skip-next', color='white'))
        for b in [self.btn_prev, self.btn_play, self.btn_next]: b.setObjectName("MediaButton")
        self.btn_prev.clicked.connect(self.media_monitor.prev_track); self.btn_play.clicked.connect(self.media_monitor.toggle_play_pause); self.btn_next.clicked.connect(self.media_monitor.next_track)
        for b in [self.btn_prev, self.btn_play, self.btn_next]: self.media_controls_layout.addWidget(b)
        self.perf_widget = QWidget(); self.perf_layout = QHBoxLayout(self.perf_widget); self.perf_layout.setContentsMargins(0, 0, 0, 0); self.perf_layout.setSpacing(8)
        self.cpu_label = QLabel("CPU: 0%"); self.cpu_label.setObjectName("PerfLabel")
        self.ram_label = QLabel("RAM: 0%"); self.ram_label.setObjectName("PerfLabel")
        self.perf_layout.addWidget(self.cpu_label); self.perf_layout.addWidget(self.ram_label)
        self.equalizer = EqualizerWidget()
        self.equalizer.hide()
        self.battery_badge = QLabel()
        self.battery_badge.setObjectName("BatteryBadge")
        self.battery_badge.hide()
        self.header_layout.addWidget(self.battery_badge)
        self.header_layout.addWidget(self.equalizer)
        self.header_layout.addWidget(self.media_controls); self.header_layout.addWidget(self.perf_widget); self.media_controls.hide(); self.perf_widget.hide()
        
                            
        self.perf_panel = self.create_perf_panel()
        self.weather_panel = self.create_weather_panel()
        self.calendar_panel = self.create_calendar_panel()
        self.month_panel = self.create_month_panel()
        self.basics_panel = self.create_basics_panel()
        
        for p in [self.perf_panel, self.weather_panel, self.calendar_panel, self.month_panel, self.basics_panel]: p.hide()
        
                                                         
        for _ in range(4):
            ball = ControlBall(self)
            ball.hide()
                                                                     
            ball.move(-100, -100)
            self.control_balls.append(ball)
        
        self.content_layout.addWidget(self.header_widget)
        self.lyric_strip = ElidedLabel()
        self.lyric_strip.setFixedHeight(26)
        self.lyric_strip.setContentsMargins(0, 0, 0, 0)
        self._apply_lyric_alpha(1.0)
        self.lyric_fade = QVariantAnimation(self)
        self.lyric_fade.setDuration(240)
        self.lyric_fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.lyric_fade.valueChanged.connect(self._apply_lyric_alpha)
        self.lyric_strip.hide()
        self.content_layout.addWidget(self.lyric_strip)
        self.notification_detail = ElidedLabel()
        self.notification_detail.setFixedHeight(29)
        self.notification_detail.setContentsMargins(27, 0, 27, 7)
        self.notification_detail.setStyleSheet("color: #c5d2ee; font-size: 12px;")
        self.notification_detail.hide()
        self.content_layout.addWidget(self.notification_detail)
        self.media_seek = MediaSeekBar()
        self.media_seek.hide()
        self.media_seek.seek_requested.connect(self.media_monitor.seek)
        self.media_monitor.timeline_updated.connect(self.media_seek.update_timeline)
        self.media_monitor.seek_completed.connect(self.media_seek.seek_finished)
        self.content_layout.addWidget(self.media_seek)
        self.content_layout.addWidget(self.perf_panel)
        self.content_layout.addWidget(self.weather_panel)
        self.content_layout.addWidget(self.calendar_panel)
        self.content_layout.addWidget(self.month_panel)
        self.content_layout.addWidget(self.basics_panel)
        
        self.island_root_layout.addWidget(self.content_container); self.update_content()
        # Removed hardcoded move(15, 0) which was causing right-side clipping
        self.update_island_geometry(self.get_island_rect(), self.get_current_radius())

    def setup_monitors(self):
        self.perf_monitor = PerfMonitor(parent=self); self.perf_monitor.metrics_updated.connect(self.update_perf); self.perf_monitor.start()
        self.media_monitor = MediaMonitor(self); self.media_monitor.media_updated.connect(self.update_media); self.media_monitor.source_updated.connect(self.update_media_source); self.media_monitor.artwork_updated.connect(self.update_artwork); self.media_monitor.start()
        self.media_monitor.lyrics_updated.connect(self.update_lyrics)
        self.key_monitor = KeyLockMonitor(self); self.key_monitor.lock_changed.connect(self.show_key_event); self.key_monitor.start()
        self.notif_monitor = NotificationMonitor(self); self.notif_monitor.notification_received.connect(self.receive_desktop_notification); self.notif_monitor.start()
        
                                              
        loc = self.settings.get("location", "Varanasi, India")
        lat = self.settings.get("lat", 25.3333)
        lon = self.settings.get("lon", 83.0)
        self.weather_monitor = WeatherMonitor(city=loc, lat=lat, lon=lon)
        self.weather_monitor.weather_updated.connect(self.update_weather)
        self.weather_monitor.start()

    def update_island_geometry(self, rect, radius):
        if not hasattr(self, 'island_root'): return
        self.island_root.setGeometry(int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height()))
        path = QPainterPath()
        if self.island_style == "Notch Nook":
            path.moveTo(0, 0)
            path.lineTo(rect.width(), 0)
            path.lineTo(rect.width(), rect.height() - radius)
            path.quadTo(rect.width(), rect.height(), rect.width() - radius, rect.height())
            path.lineTo(radius, rect.height())
            path.quadTo(0, rect.height(), 0, rect.height() - radius)
            path.closeSubpath()
        else:
            path.addRoundedRect(QRectF(0, 0, rect.width(), rect.height()), radius, radius)
        self.island_root.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def paint_charging_ears(self, painter, rect, radius):
        p = self.charging_phase
        if p <= 0:
            return

        is_unplug = self.power_event_kind == "unplug"
        opacity = math.sin(p * math.pi)
        centerY = rect.top() + rect.height() / 2
        left_edge = rect.left()
        right_edge = rect.right()

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)

        if not is_unplug:
            # Plug-In Animation: Emerald-cyan energy surge & outward plasma beams
            glow_path = QPainterPath()
            glow_path.addRoundedRect(
                rect.adjusted(-18 * opacity, -9 * opacity, 18 * opacity, 9 * opacity),
                radius + 9, radius + 9,
            )
            for i in range(4):
                alpha = int(78 * opacity / (i + 1))
                color = QColor(16, 185, 129, alpha) if i % 2 == 0 else QColor(56, 189, 248, alpha)
                painter.setPen(QPen(color, 10 + i * 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                painter.drawPath(glow_path)

            beam_len = 340 * opacity
            for edge, direction in ((right_edge, 1.0), (left_edge, -1.0)):
                for i in range(3):
                    beam_w = 4 - i
                    alpha = int(190 * opacity / (i + 1))
                    grad = QLinearGradient(edge, centerY, edge + direction * beam_len, centerY)
                    grad.setColorAt(0.0, QColor(255, 255, 255, alpha))
                    grad.setColorAt(0.14, QColor(52, 211, 153, alpha))
                    grad.setColorAt(0.52, QColor(56, 189, 248, alpha // 2))
                    grad.setColorAt(1.0, QColor(0, 0, 0, 0))
                    painter.setPen(QPen(QBrush(grad), beam_w + 1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawLine(QPointF(edge, centerY), QPointF(edge + direction * beam_len, centerY))

            painter.setBrush(QColor(236, 253, 245, int(245 * opacity)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(right_edge, centerY), 4.0, 3.2)
            painter.drawEllipse(QPointF(left_edge, centerY), 4.0, 3.2)
        else:
            # Unplug Animation: Warm amber-coral contractive shockwave & dissipating sparks
            collapse = 1.0 - min(1.0, p)
            ripple_pad = 30.0 * collapse
            ring_path = QPainterPath()
            ring_path.addRoundedRect(
                rect.adjusted(-ripple_pad, -ripple_pad * 0.38, ripple_pad, ripple_pad * 0.38),
                radius + ripple_pad * 0.35, radius + ripple_pad * 0.35,
            )
            for i in range(3):
                alpha = int(88 * opacity / (i + 1))
                col = QColor(245, 158, 11, alpha) if i % 2 == 0 else QColor(251, 113, 133, alpha)
                painter.setPen(QPen(col, 6 + i * 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawPath(ring_path)

            retract_start = 150.0 * (1.0 - p * 0.85)
            for edge, direction in ((right_edge, 1.0), (left_edge, -1.0)):
                spark_x = edge + direction * retract_start
                sgrad = QLinearGradient(spark_x, centerY, edge, centerY)
                sgrad.setColorAt(0.0, QColor(0, 0, 0, 0))
                sgrad.setColorAt(0.65, QColor(251, 191, 36, int(195 * opacity)))
                sgrad.setColorAt(1.0, QColor(251, 113, 133, int(220 * opacity)))
                painter.setPen(QPen(QBrush(sgrad), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawLine(QPointF(spark_x, centerY), QPointF(edge, centerY))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(253, 230, 138, int(235 * opacity)))
                painter.drawEllipse(QPointF(spark_x, centerY), 2.8, 2.8)

        painter.restore()

    def _battery_info(self):
        try:
            battery = psutil.sensors_battery()
            if battery is not None:
                return int(round(battery.percent)), bool(battery.power_plugged)
        except Exception:
            pass
        return None

    def _update_battery_badge(self):
        if not hasattr(self, "battery_badge"):
            return
        show_pct = (getattr(self, "preferences", None) or {}).get("show_charging_percent", True)
        info = self._battery_info() if show_pct else None
        if info is None or self.current_state != "Idle" or self.is_charging or self.show_compact_media():
            self.battery_badge.hide()
            return
        pct, plugged = info
        if plugged:
            fg, bg, bdr, prefix = "#6ee7b7", "rgba(16, 185, 129, 36)", "rgba(52, 211, 153, 95)", "⚡"
        elif pct <= 20:
            fg, bg, bdr, prefix = "#fcd34d", "rgba(245, 158, 11, 38)", "rgba(251, 191, 36, 95)", ""
        else:
            fg, bg, bdr, prefix = "#e2e8f0", "rgba(255, 255, 255, 20)", "rgba(255, 255, 255, 36)", ""
        self.battery_badge.setFixedHeight(22)
        self.battery_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.battery_badge.setText(f"{prefix}{pct}%")
        self.battery_badge.setStyleSheet(
            f"color: {fg}; background: {bg}; border: 1px solid {bdr};"
            " border-radius: 10px; padding: 0px 8px; font-size: 11px; font-weight: 700;"
        )
        self.battery_badge.show()

    def check_power_status(self):
        info = self._battery_info()
        if info is None:
            return
        _, is_plugged = info
        if is_plugged != self.last_power_plugged:
            self.trigger_power_anim("plug" if is_plugged else "unplug")
        self.last_power_plugged = is_plugged
        if self.current_state == "Idle" and not self.is_charging:
            self._update_battery_badge()

    def trigger_charging_anim(self):
        self.trigger_power_anim("plug")

    def trigger_power_anim(self, kind: str = "plug"):
        self.power_event_kind = "unplug" if kind == "unplug" else "plug"
        self.is_charging = True
        self.charging_cleanup_timer.stop()
        self.update_feature_view()
        self.execute_liquid_transition()
        self.charging_anim.stop()
        self.charging_anim.setStartValue(0.0)
        self.charging_anim.setEndValue(1.0)
        self.charging_anim.start()
        self.charging_cleanup_timer.start(2700)

    def cleanup_charging_anim(self):
        self.is_charging = False
        self.charging_phase = 0.0
        self.update_feature_view()
        self.execute_liquid_transition()

    def show_key_event(self, name, is_on):
        if self.active_desktop_alert:
            return
        self.event_title = name; self.event_text = ("ENABLED" if is_on else "DISABLED")
        if self.current_state == "Notify": self.update_feature_view(); self.execute_liquid_transition()
        else: self.change_state("Notify")
        self.revert_timer.start(2500)

    def show_notification(self, app, title, text):
        if self.active_desktop_alert:
            return
        self.event_title = app; self.event_text = (f"{title}: {text}" if title else text)
        if self.current_state == "Notify": self.update_feature_view(); self.execute_liquid_transition()
        else: self.change_state("Notify")
        self.revert_timer.start(3500)

    def receive_desktop_notification(self, source, title, body):
        panel = self.workspace.notifications
        if not panel.enabled.isChecked():
            return
        if not panel.previews.isChecked():
            title, body = "", ""
        panel.add(source, title, body)
        if not self.isVisible():
            return
        self.desktop_alerts.append((source, title, body))
        if self.current_state != "Notify":
            self.show_next_desktop_notification()

    def show_next_desktop_notification(self):
        self.active_desktop_alert = self.desktop_alerts.popleft()
        self.current_state = "Notify"
        self.execute_liquid_transition()
        self.revert_timer.start(4300)

    def finish_transient(self):
        self.active_desktop_alert = None
        if self.isVisible() and self.desktop_alerts:
            self.show_next_desktop_notification()
        else:
            self.change_state("Idle")

    def clear_desktop_notifications(self):
        self.desktop_alerts.clear()
        if self.active_desktop_alert:
            self.revert_timer.stop()
            self.finish_transient()

    def _paint_panel_bg(self, painter, rect, radius, opacity, top_color, bottom_color, blooms):
        painter.save()
        painter.setOpacity(opacity)
        p = self.weather_bg_phase * 2 * math.pi
        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0, top_color)
        grad.setColorAt(1, bottom_color)
        painter.setBrush(grad)
        self._draw_shape(painter, rect, radius)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        for color, sx, ox, sy, oy, wx, hy, rad_scale in blooms:
            x = rect.center().x() + math.sin(p * sx + ox) * (rect.width() * wx)
            y = rect.center().y() + math.cos(p * sy + oy) * (rect.height() * hy)
            bloom = QRadialGradient(QPointF(x, y), rect.width() * rad_scale)
            bloom.setColorAt(0, color)
            bloom.setColorAt(1, Qt.GlobalColor.transparent)
            painter.setBrush(bloom)
            self._draw_shape(painter, rect, radius)
        painter.restore()

    def create_action_button(self, app_type):
        btn = QPushButton(icon=qta.icon('mdi.open-in-new', color='white'))
        btn.setObjectName("ActionButton")
        btn.setFixedSize(32, 32)
        btn.clicked.connect(lambda: self.open_app(app_type))
        return btn

    def open_app(self, app_type):
        if app_type == "perf":
            try:
                subprocess.Popen("taskmgr", shell=True)
            except OSError:
                pass
            return
        schemes = {"weather": "bingweather:", "month": "ms-settings:dateandtime"}
        if app_type in schemes: webbrowser.open(schemes[app_type])

    def create_weather_panel(self):
        w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(25, 10, 25, 15); l.setSpacing(12)
        h1 = QHBoxLayout(); self.weather_temp_label = QLabel("--°"); self.weather_temp_label.setStyleSheet("font-size: 38px; font-weight: bold;")
        info = QVBoxLayout(); 
        loc_name = self.settings.get("location", "Varanasi, India")
        self.weather_city_label = QLabel(loc_name); self.weather_city_label.setStyleSheet("font-size: 14px; font-weight: 600;")
        self.weather_cond_label = QLabel("Loading..."); self.weather_cond_label.setStyleSheet("font-size: 11px; color: #AAA;")
        info.addWidget(self.weather_city_label); info.addWidget(self.weather_cond_label); h1.addLayout(info); h1.addStretch(); h1.addWidget(self.weather_temp_label)
        l.addLayout(h1)
        self.hourly_layout = QHBoxLayout(); self.hourly_layout.setSpacing(5)
                           
        self.hourly_slots = []
        for _ in range(5):
            slot_card = QFrame()
            slot_card.setStyleSheet("QFrame { background: rgba(255, 255, 255, 14); border: 1px solid rgba(255, 255, 255, 18); border-radius: 10px; }")
            slot = QVBoxLayout(slot_card)
            slot.setContentsMargins(4, 6, 4, 6)
            slot.setSpacing(3)
            st = QLabel("--"); st.setStyleSheet("font-size: 9px; color: #b6c2dc; border: none; background: transparent;"); st.setAlignment(Qt.AlignmentFlag.AlignCenter)
            si = QLabel(); si.setStyleSheet("border: none; background: transparent;"); si.setPixmap(qta.icon("mdi.weather-cloudy", color='white').pixmap(18, 18)); si.setAlignment(Qt.AlignmentFlag.AlignCenter)
            stp = QLabel("--°"); stp.setStyleSheet("font-size: 11px; font-weight: 700; border: none; background: transparent;"); stp.setAlignment(Qt.AlignmentFlag.AlignCenter)
            slot.addWidget(st); slot.addWidget(si); slot.addWidget(stp); self.hourly_layout.addWidget(slot_card)
            self.hourly_slots.append((st, si, stp))
        l.addLayout(self.hourly_layout); return w

    def update_weather(self, data):
        self.weather_temp_label.setText(data["temp"])
        self.weather_city_label.setText(data["city"])
        self.weather_cond_label.setText(data["desc"])
        for i, slot in enumerate(data["hourly"]):
            if i < len(self.hourly_slots):
                st, si, stp = self.hourly_slots[i]
                st.setText(slot["time"])
                si.setPixmap(qta.icon(slot["icon"], color='white').pixmap(18, 18))
                stp.setText(slot["temp"])

        
    def create_calendar_panel(self):
        self.calendar_panel_widget = QWidget()
        # Initial size for View Mode
        self.calendar_panel_widget.setFixedSize(self.CALENDAR_W, self.CALENDAR_H)
        cal_layout = QVBoxLayout(self.calendar_panel_widget)
        cal_layout.setContentsMargins(0, 0, 0, 0); cal_layout.setSpacing(0)
        
        # View Mode Container
        self.task_view_widget = QWidget()
        view_layout = QVBoxLayout(self.task_view_widget)
        # Increased horizontal padding for a centered, narrower content look
        view_layout.setContentsMargins(25, 12, 25, 18); view_layout.setSpacing(12)
        
        h = QHBoxLayout(); t = QLabel("Next Up"); t.setStyleSheet("font-weight: bold; font-size: 15px;")
        self.ev_count_label = QLabel("0 tasks"); self.ev_count_label.setStyleSheet("color: #888; font-size: 11px;")
        eb = self.create_action_button("calendar"); eb.setIcon(qta.icon("mdi.pencil", color="white")); eb.clicked.connect(self.open_task_editor)
        # Move pencil to the left to avoid overflow
        h.addWidget(eb); h.addSpacing(5); h.addWidget(t); h.addWidget(self.ev_count_label); h.addStretch()
        view_layout.addLayout(h)
        
        self.tasks_container_widget = QWidget()
        self.tasks_container_layout = QVBoxLayout(self.tasks_container_widget)
        self.tasks_container_layout.setContentsMargins(0, 0, 0, 0); self.tasks_container_layout.setSpacing(10)
        view_layout.addWidget(self.tasks_container_widget); view_layout.addStretch()
        
        # Edit Mode Container
        self.task_edit_widget = QWidget(); self.task_edit_widget.hide()
        edit_layout = QVBoxLayout(self.task_edit_widget)
        # Increased horizontal padding to 25px to make content narrower and centered
        edit_layout.setContentsMargins(25, 20, 25, 20); edit_layout.setSpacing(15)
        
        self.edit_list = QListWidget()
        input_grid = QGridLayout(); input_grid.setSpacing(10)
        self.edit_name = QLineEdit(); self.edit_name.setPlaceholderText("Task Name")
        self.edit_time = QLineEdit(); self.edit_time.setPlaceholderText("Time (e.g. 3:00 PM)")
        self.edit_cat = QComboBox(); self.edit_cat.addItems(["Work", "Health", "Personal", "Study", "Other"])
        input_grid.addWidget(self.edit_name, 0, 0, 1, 2)
        input_grid.addWidget(self.edit_time, 1, 0)
        input_grid.addWidget(self.edit_cat, 1, 1)

        btn_style = "QPushButton { background-color: rgba(255, 255, 255, 12); color: white; border: 1px solid rgba(255, 255, 255, 18); border-radius: 10px; padding: 10px; font-weight: 600; } QPushButton:hover { background-color: rgba(255, 255, 255, 24); }"
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add"); add_btn.clicked.connect(self.add_task_integrated); add_btn.setStyleSheet(btn_style)
        del_btn = QPushButton("Delete Selected"); del_btn.clicked.connect(self.delete_task_integrated); del_btn.setStyleSheet(btn_style)
        self.task_save_btn = QPushButton("Save and Close")
        self.task_save_btn.clicked.connect(self.save_and_close_editor)
        btn_layout.addWidget(add_btn); btn_layout.addWidget(del_btn)

        edit_layout.addWidget(QLabel("Manage Tasks", styleSheet="font-weight: bold; font-size: 16px;"))
        edit_layout.addWidget(self.edit_list)
        edit_layout.addLayout(input_grid)
        edit_layout.addLayout(btn_layout)
        edit_layout.addWidget(self.task_save_btn)
        
        cal_layout.addWidget(self.task_view_widget)
        cal_layout.addWidget(self.task_edit_widget)
        
        self.refresh_calendar_panel()
        return self.calendar_panel_widget

    def add_task_integrated(self):
        name = self.edit_name.text()
        if name:
            tasks = self.settings.get("tasks", [])
            tasks.append({"name": name, "category": self.edit_cat.currentText(), "time": self.edit_time.text() or "N/A", "color": "#00A0FF"})
            self.settings["tasks"] = tasks
            self.refresh_calendar_panel(); self.edit_name.clear(); self.edit_time.clear()

    def delete_task_integrated(self):
        idx = self.edit_list.currentRow()
        if idx >= 0:
            tasks = self.settings.get("tasks", [])
            tasks.pop(idx); self.settings["tasks"] = tasks
            self.refresh_calendar_panel()

    def save_and_close_editor(self):
        self.save_settings()
        self.open_task_editor() # Toggle back

    def open_task_editor(self):
        self.is_editing_tasks = not self.is_editing_tasks
        self.task_view_widget.setVisible(not self.is_editing_tasks)
        self.task_edit_widget.setVisible(self.is_editing_tasks)
        
        # Adjust internal widget size based on mode
        if self.is_editing_tasks:
            self.calendar_panel_widget.setFixedSize(self.EDIT_W, self.EDIT_H)
        else:
            self.calendar_panel_widget.setFixedSize(self.CALENDAR_W, self.CALENDAR_H)
            
        # Toggle compatibility mode for stability
        if self.is_editing_tasks:
            self._prev_comp = self.compatibility_mode
            self.compatibility_mode = True
        else:
            self.compatibility_mode = getattr(self, "_prev_comp", self.compatibility_mode)
            
        self.recenter_window()
        self.execute_liquid_transition()

    def refresh_calendar_panel(self):
        # Deep clean existing tasks to prevent overlapping ghost widgets
        for child in self.tasks_container_widget.findChildren(QWidget):
            child.hide()
            child.setParent(None)
            child.deleteLater()
            
        while self.tasks_container_layout.count():
            item = self.tasks_container_layout.takeAt(0)
            if item.layout():
                # Manually clear sub-layouts if any remain
                while item.layout().count():
                    si = item.layout().takeAt(0)
                    if si.widget(): si.widget().deleteLater()
            
        tasks = self.settings.get("tasks", DEFAULT_TASKS)
        self.ev_count_label.setText(f"{len(tasks)} tasks")
        
        # Update integrated edit list
        self.edit_list.clear()
        for t in tasks:
            item = QListWidgetItem(f"{t['name']} • {t['time']}\n{t.get('category', 'Task').upper()}")
            self.edit_list.addItem(item)
        
        # Rebuild view list
        shown_count = 0
        for t in tasks[:3]: # Show only first 3 in view mode
            shown_count += 1
            row = QHBoxLayout()
            bar = QFrame(); bar.setFixedWidth(3); bar.setStyleSheet(f"background-color: {t.get('color', '#00A0FF')}; border-radius: 1px;")
            det = QVBoxLayout(); det.setContentsMargins(0, 0, 0, 0); det.setSpacing(1)
            n = QLabel(t['name']); n.setStyleSheet("font-size: 13px; font-weight: 600; padding: 0px;")
            c = QLabel(t.get('category', 'Task')); c.setStyleSheet("font-size: 10px; color: #888; padding: 0px;")
            det.addWidget(n); det.addWidget(c)
            tm = QLabel(t.get('time', '')); tm.setStyleSheet("font-size: 11px; font-weight: 500;")
            row.addWidget(bar); row.addLayout(det); row.addStretch(); row.addWidget(tm)
            self.tasks_container_layout.addLayout(row)
            
        # Calculate dynamic height for View Mode
        # Base height (Header + Margins) approx 80px, each task approx 35px for better breathing room
        self.CALENDAR_H = 80 + (shown_count * 35)
        if shown_count == 0: self.CALENDAR_H = 105
        
        if not self.is_editing_tasks:
            self.calendar_panel_widget.setFixedSize(self.CALENDAR_W, self.CALENDAR_H)
            # If we are in Hover state and looking at calendar, trigger a smooth transition to new size
            if self.current_state == "Hover" and self.features[self.current_feature_index] == "calendar":
                self.execute_liquid_transition()

    def create_perf_panel(self):
        w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(25, 12, 25, 18); l.setSpacing(12)
        header = QHBoxLayout(); title = QLabel("System Status"); title.setStyleSheet("font-weight: bold; font-size: 15px;")
        header.addWidget(title); header.addStretch(); header.addWidget(self.create_action_button("perf"))
        l.addLayout(header)

                         
        def add_item(layout, icon, label):
            v = QVBoxLayout(); v.setSpacing(4)
            h = QHBoxLayout(); ico = QLabel(); ico.setPixmap(qta.icon(icon, color="white").pixmap(14, 14))
            txt = QLabel(label); txt.setStyleSheet("font-size: 11px; color: #888; font-weight: 600;")
            h.addWidget(ico); h.addWidget(txt); h.addStretch()
            val = QLabel("0%"); val.setStyleSheet("font-size: 13px; font-weight: 600;")
            bar = QProgressBar(); bar.setFixedHeight(4); bar.setTextVisible(False); bar.setMaximum(100)
            bar.setStyleSheet("QProgressBar { background-color: #222; border-radius: 2px; border: none; } QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00FF80, stop:1 #80FF00); border-radius: 2px; }")
            v.addLayout(h); v.addWidget(val); v.addWidget(bar)
            layout.addLayout(v); return bar, val

        r1 = QHBoxLayout(); r1.setSpacing(30)
        self.cpu_bar_L = add_item(r1, "mdi.cpu-64-bit", "CPU")
        self.ram_bar_L = add_item(r1, "mdi.memory", "RAM")
        l.addLayout(r1)

        r2 = QHBoxLayout(); r2.setSpacing(30)
        self.disk_bar_L = add_item(r2, "mdi.harddisk", "STORAGE")
        self.perf_bars = [self.cpu_bar_L[0], self.ram_bar_L[0], self.disk_bar_L[0]]
        
        nv = QVBoxLayout(); nv.setSpacing(4)
        nh = QHBoxLayout(); nico = QLabel(); nico.setPixmap(qta.icon("mdi.web", color="white").pixmap(14, 14))
        ntxt = QLabel("NETWORK"); ntxt.setStyleSheet("font-size: 11px; color: #888; font-weight: 600;")
        nh.addWidget(nico); nh.addWidget(ntxt); nh.addStretch(); nv.addLayout(nh)
        self.net_down_L = QLabel("↓ 0 KB/s"); self.net_up_L = QLabel("↑ 0 KB/s")
        for lb in [self.net_down_L, self.net_up_L]: lb.setStyleSheet("font-size: 12px; font-weight: 600;")
        nv.addWidget(self.net_down_L); nv.addWidget(self.net_up_L); r2.addLayout(nv)
        l.addLayout(r2); return w

    def create_month_panel(self):
        w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(25, 8, 25, 18); l.setSpacing(8)
        now = datetime.datetime.now(); days = (datetime.date(now.year, now.month + 1, 1) - datetime.date(now.year, now.month, 1)).days if now.month < 12 else 31
        header = QHBoxLayout(); title = QLabel(now.strftime("%B Progress")); title.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.month_perc_label = QLabel(f"{int(now.day/days*100)}%"); self.month_perc_label.setStyleSheet(f"color: {self.accent_color}; font-weight: bold; font-size: 14px;")
        header.addWidget(title); header.addStretch(); header.addWidget(self.month_perc_label); header.addWidget(self.create_action_button("month"))
        l.addLayout(header); grid = QGridLayout(); grid.setSpacing(8); grid.setContentsMargins(0, 5, 0, 0)
        self.month_days_now = now.day
        self.month_dots = []
        for i in range(days):
            dot = QFrame(); dot.setFixedSize(12, 12); dot.setToolTip(f"Day {i + 1}")
            color = self.accent_color if (i + 1) <= now.day else "rgba(255, 255, 255, 34)"
            dot.setStyleSheet(f"background-color: {color}; border-radius: 6px;"); grid.addWidget(dot, i // 10, i % 10)
            self.month_dots.append(dot)
        l.addLayout(grid); return w

    def create_basics_panel(self):
        w = QWidget(); l = QHBoxLayout(w); l.setContentsMargins(25, 0, 25, 0); l.setSpacing(10); l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_l = QPushButton("<", objectName="NavButton"); btn_r = QPushButton(">", objectName="NavButton")
        btn_l.clicked.connect(lambda: self.scroll_controls(-1)); btn_r.clicked.connect(lambda: self.scroll_controls(1))
        lbl = QLabel("Basics"); lbl.setStyleSheet("font-size: 15px; font-weight: 700; color: #BBB; letter-spacing: 1.2px;")
        self.quick_action_button = QPushButton(objectName="ActionButton")
        self.quick_action_button.setMinimumSize(126, 36)
        self.quick_action_button.clicked.connect(self.run_selected_quick_action)
        l.addWidget(btn_l)
        l.addWidget(lbl)
        l.addWidget(self.quick_action_button)
        l.addWidget(btn_r)
        self.basics_label = lbl
        self.update_quick_action()
        return w

    def update_quick_action(self):
        inside = self.island_style == "Notch Nook"
        self.quick_action_button.setVisible(inside)
        self.basics_label.setVisible(not inside)
        item = self.basic_controls_items[self.basic_controls_index]
        self.quick_action_button.setText(item["name"])
        self.quick_action_button.setIcon(qta.icon(item["icon"], color="white"))

    def run_selected_quick_action(self):
        item = self.basic_controls_items[self.basic_controls_index]
        try:
            run_quick_action(item["cmd"])
        except OSError as error:
            QMessageBox.warning(self, item["name"], str(error))



    def _power_status_text(self) -> tuple[str, str, str]:
        """Return (label, icon_name, icon_color) for plug/unplug events."""
        show_pct = (getattr(self, "preferences", None) or {}).get("show_charging_percent", True)
        info = self._battery_info()
        pct_suffix = f" · {info[0]}%" if (show_pct and info is not None) else ""
        if self.power_event_kind == "unplug":
            base = "On Battery" if pct_suffix else "Unplugged"
            return f"{base}{pct_suffix}", "mdi.power-plug-off", "#fbbf24"
        base = "Charging" if pct_suffix else "Power Connected"
        return f"{base}{pct_suffix}", "mdi.lightning-bolt", "#34d399"

    def update_content(self):
        if hasattr(self, "battery_badge"):
            self._update_battery_badge()
        if self.is_charging:
            label, icon_name, icon_col = self._power_status_text()
            self.equalizer.hide()
            self.status_text.setText(label)
            self.status_icon.setPixmap(qta.icon(icon_name, color=icon_col).pixmap(18, 18))
            self.update()
            return
        if self.current_state == "Idle":
            feature = self.features[self.current_feature_index]
            focus = self.workspace.timer_status() if hasattr(self, "workspace") else ""
            if focus:
                self.status_text.setText(focus)
                self.status_icon.setPixmap(qta.icon("mdi.circle", color=self.accent_color).pixmap(18, 18))
            elif hasattr(self, "workspace") and self.workspace.desktop_tools.meeting_status():
                self.status_text.setText(self.workspace.desktop_tools.meeting_status())
                self.status_icon.setPixmap(qta.icon("mdi.timer-outline", color=self.accent_color).pixmap(18, 18))
            elif self.show_compact_media():
                self.equalizer.setVisible(True)
                if self.showing_lyrics and self.media_lyric_text:
                    self.status_text.setText(f"♪ {self.media_lyric_text}")
                else:
                    self.status_text.setText(self.media_title)
                self.show_media_icon()
            else:
                self.equalizer.hide()
                now = datetime.datetime.now(); ts = now.strftime("%I:%M %p").lstrip("0"); self.status_text.setText(f"{now.strftime('%a')}, {ts}")
                self.status_icon.setPixmap(qta.icon('mdi.circle', color=self.accent_color).pixmap(18, 18))
        self.update()

    def update_perf(self, data):
        cpu, ram, disk = data["cpu"], data["ram"], data["disk"]
        down, up = data["down"], data["up"]
        
                                              
        self.cpu_label.setText(f"CPU: {int(cpu)}%"); self.ram_label.setText(f"RAM: {int(ram)}%")
        
                                      
        self.cpu_bar_L[0].setValue(int(cpu)); self.cpu_bar_L[1].setText(f"{int(cpu)}%")
        self.ram_bar_L[0].setValue(int(ram)); self.ram_bar_L[1].setText(f"{int(ram)}%")
        self.disk_bar_L[0].setValue(int(disk)); self.disk_bar_L[1].setText(f"{int(disk)}%")
        
                                     
        def fmt(b):
            if b < 1024: return f"{int(b)} B/s"
            if b < 1024*1024: return f"{int(b/1024)} KB/s"
            return f"{b/(1024*1024):.1f} MB/s"
            
        self.net_down_L.setText(f"↓ {fmt(down)}"); self.net_up_L.setText(f"↑ {fmt(up)}")

    def update_media(self, state, title, artist, accent_hex):
        was_compact = self.show_compact_media()
        changed = (title, artist) != (self.media_title, self.media_artist)
        if changed:
            self.cover = QPixmap()
            self.cover_entrance = False
            self.pending_lyric = ""
            self.media_lyric_text = ""
            self.showing_lyrics = False
            self.cover_intro.stop()
            if state != "Idle":
                self.cover_intro.start(self.cover_intro_ms())
        self.media_state, self.media_title, self.media_artist = state, title, artist; self.album_accent_color = QColor(accent_hex)
        if state == "Idle":
            self.showing_lyrics = False
            self.media_lyric_text = ""
        self.btn_play.setIcon(qta.icon('mdi.pause' if state == "Playing" else 'mdi.play', color='white')); self.update_content()
        if self.current_state == "Hover": self.update_feature_view()
        elif self.current_state == "Idle" and (changed or was_compact != self.show_compact_media()):
            self.execute_liquid_transition()

    def cover_intro_ms(self):
        seconds = (self.preferences or {}).get("cover_intro_seconds", 3)
        return 1000 * max(1, min(8, seconds if isinstance(seconds, int) else 3))

    def update_artwork(self, data):
        pixmap = QPixmap()
        if pixmap.loadFromData(data):
            self.cover = pixmap
            self.cover_entrance = (self.preferences or {}).get("animate_artwork", True)
            self.cover_intro.start(self.cover_intro_ms())
            if self.current_state == "Hover":
                self.update_feature_view()
            else:
                self.update_content()

    def show_media_icon(self):
        if self.cover.isNull():
            self.status_icon.setPixmap(qta.icon("mdi.music", color="white").pixmap(18, 18))
        else:
            self.status_icon.setPixmap(self.cover, animate=self.cover_entrance)
            self.cover_entrance = False

    def finish_cover_intro(self):
        self.update_lyrics(self.pending_lyric)

    def update_lyrics(self, text):
        if not (self.preferences or {}).get("lyrics_enabled", True):
            text = ""
        self.pending_lyric = text
        # In Hover mode show lyrics immediately; in Idle mode wait briefly for artwork intro
        hover_media = self.current_state == "Hover" and self.features[self.current_feature_index] == "media"
        if self.cover_intro.isActive() and text and not hover_media:
            return
        was_showing = self.showing_lyrics
        line_changed = text != self.media_lyric_text
        self.media_lyric_text = text
        self.showing_lyrics = bool(text)
        media_visible = (self.current_state == "Idle" and self.show_compact_media()) or hover_media
        if media_visible and was_showing != self.showing_lyrics:
            self.execute_liquid_transition()
        elif hover_media:
            self.update_feature_view()
        else:
            self.update_content()
        if line_changed and text and hover_media and hasattr(self, "lyric_fade"):
            self.lyric_fade.stop()
            self.lyric_fade.setStartValue(0.25)
            self.lyric_fade.setEndValue(1.0)
            self.lyric_fade.start()

    def toggle_lyrics(self, enabled):
        try:
            save_preferences({"lyrics_enabled": enabled})
        except OSError as error:
            QMessageBox.warning(self, "Lyrics setting", str(error))
            return
        self.refresh_preferences()

    def toggle_charging_percent(self, enabled):
        try:
            save_preferences({"show_charging_percent": enabled})
        except OSError as error:
            QMessageBox.warning(self, "Battery setting", str(error))
            return
        self.refresh_preferences()

    def update_feature_view(self):
        if hasattr(self, "battery_badge"):
            self._update_battery_badge()
        self.notification_detail.setVisible(self.current_state == "Notify" and bool(self.active_desktop_alert) and not self.is_charging)
        feature = self.features[self.current_feature_index]
        hover_media = self.current_state == "Hover" and feature == "media" and not self.is_charging
        if hover_media and not self.showing_lyrics and self.pending_lyric:
            self.media_lyric_text = self.pending_lyric
            self.showing_lyrics = True
        show_hover_lyric = hover_media and self.showing_lyrics and bool(self.media_lyric_text)
        self.lyric_strip.setVisible(show_hover_lyric)
        self.media_seek.setVisible(hover_media)
        if self.is_charging or self.current_state == "Idle":
            self.perf_panel.hide(); self.perf_widget.hide(); self.media_controls.hide(); self.weather_panel.hide(); self.calendar_panel.hide(); self.month_panel.hide(); self.basics_panel.hide()
            self.header_widget.show(); self.update_content(); return
        if self.current_state == "Notify":
            self.equalizer.hide()
            self.perf_panel.hide(); self.perf_widget.hide(); self.media_controls.hide(); self.weather_panel.hide(); self.calendar_panel.hide(); self.month_panel.hide(); self.basics_panel.hide(); self.header_widget.show()
            if self.active_desktop_alert:
                source, title, body = self.active_desktop_alert
                icon = "mdi.whatsapp" if "whatsapp" in source.lower() else "mdi.email" if "gmail" in source.lower() else "mdi.bell-outline"
                self.status_icon.setPixmap(qta.icon(icon, color=self.accent_color).pixmap(19, 19))
                self.status_text.setText(f"{source} | {title}" if title else source)
                self.notification_detail.setText(body or "New notification")
                return
            self.status_icon.setPixmap(qta.icon('mdi.lightning-bolt' if "Lock" in self.event_title else 'mdi.email', color='white').pixmap(18, 18))
            dt = f"{self.event_title} - {self.event_text}"; self.status_text.setText(dt[:45] + "..." if len(dt) > 48 else dt)
            return
        self.header_widget.show() if feature == "media" else self.header_widget.hide()
        self.perf_panel.setVisible(feature == "perf")
        self.media_controls.setVisible(feature == "media")
        self.weather_panel.setVisible(feature == "weather"); self.calendar_panel.setVisible(feature == "calendar"); self.month_panel.setVisible(feature == "month")
        self.basics_panel.setVisible(feature == "basics")
        if feature == "basics":
            self.update_quick_action()
        if feature == "perf": self.status_text.setText("Performance Status"); self.status_icon.setPixmap(qta.icon('mdi.speedometer', color='white').pixmap(18, 18))
        elif feature == "media":
            self.equalizer.setVisible(self.media_state in ("Playing", "Paused"))
            if self.media_state in ("Playing", "Paused"):
                self.status_text.setText(" · ".join(filter(None, (self.media_title, self.media_artist))))
                if self.showing_lyrics and self.media_lyric_text:
                    self.lyric_strip.setText(f"♪  {self.media_lyric_text}")
            else:
                self.status_text.setText("Music Player")
            self.show_media_icon()
        else:
            self.equalizer.hide()

    def wheelEvent(self, event):
        if self.current_state == "Hover" and not self.is_editing_tasks:
            delta = event.angleDelta().y()
            self.current_feature_index = (self.current_feature_index + (1 if delta < 0 else -1)) % len(self.features)
            self.execute_liquid_transition()
        super().wheelEvent(event)

    def keyPressEvent(self, event):
                                                                                    
        super().keyPressEvent(event)

    def scroll_controls(self, delta):
        n = len(self.basic_controls_items)
        self.basic_controls_index = (self.basic_controls_index + delta) % n
        
                                    
        if self.island_style == "Notch Nook":
            self.update_quick_action()
        else:
            self.animate_control_balls(True)
        


    def animate_control_balls(self, show):
                                                                    
                                                                                        
        pill_x = (self.width() - self.IDLE_W) // 2
        rect = QRect(pill_x, 20, self.IDLE_W, self.IDLE_H)
        cx = rect.right() - 22                   
        cy = rect.center().y()
        
                                                  
        targets = [
            QPoint(int(cx + 35), int(cy - 60)),                          
            QPoint(int(cx + 42), int(cy - 24)),           
            QPoint(int(cx + 25), int(cy + 22)),                  
            QPoint(int(cx - 18), int(cy + 44)),                                 
            QPoint(int(cx - 58), int(cy + 44))                                  
        ]
        
        n_items = len(self.basic_controls_items)
        
                                                           
                                                                                                         
        indices = [
            (self.basic_controls_index - 2) % n_items,
            (self.basic_controls_index - 1) % n_items,
            self.basic_controls_index,
            (self.basic_controls_index + 1) % n_items,
            (self.basic_controls_index + 2) % n_items
        ]

                                                              
                                                                      
        for i, ball in enumerate(self.control_balls):
            if not show:
                                      
                group = QParallelAnimationGroup(self)
                pos_anim = QPropertyAnimation(ball, b"pos"); pos_anim.setDuration(400); pos_anim.setEasingCurve(QEasingCurve.Type.InQuad)
                                                                          
                pos_anim.setEndValue(QPoint(int(rect.right() - 20), int(rect.bottom() - 20)))
                opa_anim = QPropertyAnimation(ball.graphicsEffect(), b"opacity"); opa_anim.setDuration(400)
                opa_anim.setEndValue(0.0)
                                        
                s_anim = QPropertyAnimation(ball, b"ball_scale"); s_anim.setDuration(400); s_anim.setEndValue(0.7)
                group.addAnimation(pos_anim); group.addAnimation(opa_anim); group.addAnimation(s_anim)
                group.finished.connect(ball.hide); group.start()
                continue

                        
            if show:
                if ball.isHidden() or ball.graphicsEffect().opacity() < 0.1:
                                                                                               
                    ball.move(QPoint(int(rect.right() - 20), int(rect.bottom() - 20)))
                ball.show()
                
            item_idx = (self.basic_controls_index + (i - 1)) % n_items
            item = self.basic_controls_items[item_idx]
            
            ball.setIcon(qta.icon(item["icon"], color='white'))
            ball.setToolTip(item["name"])
            ball.action_cmd = item["cmd"]
            
            target = targets[i+1]                                        
            opacity = 1.0 if (i >= 0 and i <= 2) else 0.0
            
                                                     
                                                                      
            scale = 1.15 if i == 1 else 1.0
            
                                                                   
            delay = i * 45 
            ball.animate_to(target, opacity, scale=scale, delay=delay)

    def get_centered_x(self, width):
        sr = self.screen().availableGeometry(); return sr.x() + (sr.width() // 2) - (width // 2)

    def execute_liquid_transition(self):
        if self.is_charging: w, h = 420, 44
        elif self.current_state == "Idle": 
            if self.show_compact_media() and self.showing_lyrics:
                w, h = self.COMPACT_LYRIC_W, self.IDLE_H
            elif self.show_compact_media():
                w, h = 290, self.IDLE_H
            elif (getattr(self, "preferences", None) or {}).get("show_charging_percent", True) and self._battery_info() is not None:
                w, h = 258, self.IDLE_H
            else:
                w, h = self.IDLE_W, self.IDLE_H
        elif self.current_state == "Notify":
            w, h = (420, 73) if self.active_desktop_alert else (self.NOTIFY_W, self.NOTIFY_H)
        else:
            feature = self.features[self.current_feature_index]
            if feature == "media":
                if not self.showing_lyrics and self.pending_lyric:
                    self.media_lyric_text = self.pending_lyric
                    self.showing_lyrics = True
                w, h = (self.EXPANDED_LYRIC_W, 108) if (self.showing_lyrics and self.media_lyric_text) else (self.MUSIC_W, self.MUSIC_H)
            elif feature == "perf": w, h = self.PERF_W, self.PERF_H
            elif feature == "weather": w, h = self.WEATHER_W, self.WEATHER_H
            elif feature == "calendar": 
                w, h = (self.EDIT_W, self.EDIT_H) if self.is_editing_tasks else (self.CALENDAR_W, self.CALENDAR_H)
            elif feature == "month": w, h = self.MONTH_W, self.MONTH_H
            elif feature == "basics": w, h = (300, 70) if self.island_style == "Notch Nook" else (self.IDLE_W, self.IDLE_H)
            else: w, h = self.EXP_W, self.EXP_H
        lyrics_visible = self.showing_lyrics and not self.is_charging and (
            (self.current_state == "Idle" and self.show_compact_media())
            or (self.current_state == "Hover" and self.features[self.current_feature_index] == "media")
        )
        if self.island_style == "Notch Nook" and lyrics_visible:
            h = max(h, 48)
        motion = (self.preferences or {}).get("panel_motion", "Smooth")
        if not self.is_charging and motion != "Reduced":
             self.shine_anim.stop(); self.shine_anim.setStartValue(0.0); self.shine_anim.setEndValue(1.0); self.shine_anim.start()
        
                                      
        def set_bg_target(anim, current_val, target_val):
            anim.stop()
            if motion == "Reduced":
                anim.targetObject().setProperty(bytes(anim.propertyName()).decode(), target_val)
            else:
                anim.setStartValue(current_val)
                anim.setEndValue(target_val)
                anim.start()

        is_hover = (self.current_state != "Idle" and self.current_state != "Notify")
        feat = self.features[self.current_feature_index] if is_hover else None

                                        
        self.animate_control_balls(feat == "basics" and self.island_style != "Notch Nook")
        
        set_bg_target(self.weather_bg_anim, self._weather_bg_opacity, 1.0 if feat == "weather" else 0.0)
        set_bg_target(self.perf_bg_anim, self._perf_bg_opacity, 1.0 if feat == "perf" else 0.0)
        set_bg_target(self.calendar_bg_anim, self._calendar_bg_opacity, 1.0 if feat == "calendar" else 0.0)
        set_bg_target(self.month_bg_anim, self._month_bg_opacity, 1.0 if feat == "month" else 0.0)

        self.anim_group.stop()
        self.transition_refresh.stop()
        duration = {"Smooth": 490, "Fast": 250, "Reduced": 0}.get(motion, 490)
        if not duration:
            self.island_w, self.island_h = w, h
            self.content_opacity.setOpacity(1.0)
            self.update_feature_view()
            return
        curve = QEasingCurve.Type.OutExpo if self.current_state == "Idle" else QEasingCurve.Type.OutBack
        self.island_w_anim.setEasingCurve(curve)
        self.island_h_anim.setEasingCurve(curve)
        for animation in (self.island_w_anim, self.island_h_anim, self.opacity_anim):
            animation.setDuration(duration)
        self.opacity_anim.setStartValue(self.content_opacity.opacity())
        self.opacity_anim.setKeyValueAt(0.23, 0.18)
        self.opacity_anim.setEndValue(1.0)
        self.island_w_anim.setStartValue(self._island_w)
        self.island_w_anim.setEndValue(w)
        self.island_h_anim.setStartValue(self._island_h)
        self.island_h_anim.setEndValue(h)
        self.transition_refresh.start(int(duration * 0.23))
        self.anim_group.start()

    def change_state(self, new):
        if self.current_state == new: return
        self.current_state = new; self.execute_liquid_transition()

    def set_island_style(self, style):
        self.island_style = style
        save_preferences({"island_style": style})
        self.save_settings()
        self.recenter_window()
        self.execute_liquid_transition()
        self.update_island_geometry(self.get_island_rect(), self.get_current_radius())
        self.update()

    def set_animation_style(self, style):
        self.animation_style = style
        save_preferences({"animation_style": style})
        self.save_settings()
        self.update()

    def get_island_rect(self):
        W = min(self._island_w, max(1, self.width() - 52))
        H = self._island_h
        centerX = self.width() / 2
        if self.island_style == "Notch Nook":
            return QRectF(centerX - W/2, 0, W, H)
        return QRectF(centerX - W/2, 10, W, H)

    def recenter_window(self):
        if self.compatibility_mode:
            # Unlock size restrictions to allow full-screen expansion
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            sr = self.screen().availableGeometry()
            self.setGeometry(sr)
        else:
            sr = self.screen().availableGeometry()
            self.setFixedSize(min(1200, sr.width()), min(700, sr.height()))
            self.move(self.get_centered_x(self.width()), sr.top())

    def toggle_compatibility_mode(self):
        self.compatibility_mode = not self.compatibility_mode
        self.save_settings()
        self.recenter_window()
        self.update_island_geometry(self.get_island_rect(), self.get_current_radius())
        self.update()

    def check_mouse_position(self):
        if (not self.isVisible() or self.current_state == "Notify" or self.is_dialog_open
                or self.launcher.isVisible() or self.launcher_panel_hold.isActive()
                or self.media_seek.slider.isSliderDown()):
            return
        cursor_pos = QCursor.pos()
        rect = self.get_island_rect()
        
                                                                                  
        global_top_left = self.mapToGlobal(QPoint(int(rect.x()), int(rect.y())))
        global_bottom_right = self.mapToGlobal(QPoint(int(rect.right()), int(rect.bottom())))
        global_rect = QRect(global_top_left, global_bottom_right)
        
                                                                            
                                                                              
        hit_rect = global_rect.adjusted(-15, -10, 80, 50)  
        hwnd = int(self.winId())
        ex = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        WS_EX_TRANSPARENT = 0x20
        
        if hit_rect.contains(cursor_pos):
            if ex & WS_EX_TRANSPARENT: 
                ctypes.windll.user32.SetWindowLongW(hwnd, -20, ex & ~WS_EX_TRANSPARENT)
            if self.current_state != "Hover": 
                self.change_state("Hover")
            self.revert_timer.stop()
        else:
            if not (ex & WS_EX_TRANSPARENT): 
                ctypes.windll.user32.SetWindowLongW(hwnd, -20, ex | WS_EX_TRANSPARENT)
            if self.current_state == "Hover":
                if not self.revert_timer.isActive():
                    self.revert_timer.start(1200)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet(self._menu_stylesheet())
        menu.addAction("Open Launcher", self.open_launcher_from_tray)
        menu.addAction("Open Workspace", self.show_workspace)
        menu.addAction("Settings…", self.open_settings)
        menu.addAction("Notifications", self.open_notifications)
        if self.visibility_hotkey.registered:
            menu.addAction("Hide island (Ctrl+H)", self.toggle_visibility)
        else:
            menu.addAction("Ctrl+H unavailable").setEnabled(False)
        lyrics = menu.addAction("Show synced lyrics")
        lyrics.setCheckable(True)
        lyrics.setChecked((self.preferences or {}).get("lyrics_enabled", True))
        lyrics.triggered.connect(self.toggle_lyrics)
        charge_pct = menu.addAction("Show charging %")
        charge_pct.setCheckable(True)
        charge_pct.setChecked((self.preferences or {}).get("show_charging_percent", True))
        charge_pct.triggered.connect(self.toggle_charging_percent)
        themes = menu.addMenu("Theme")
        for name in THEMES:
            action = themes.addAction(name)
            action.setCheckable(True)
            action.setChecked(self.settings.get("theme", "Obsidian") == name)
            action.triggered.connect(lambda _, selected=name: self.choose_theme(selected))
        themes.addSeparator()
        themes.addAction("Custom accent…", self.choose_accent)
        themes.addAction("Reset accent", self.reset_accent)
        startup = menu.addAction("Start with Windows")
        startup.setCheckable(True)
        startup.setChecked(self.settings.get("start_with_windows", False))
        startup.triggered.connect(self.set_autostart)

        am = menu.addMenu("Animation Style")
        for s in ["Theme Signature", "Glow Sweep", "Fluid Blobs", "Neon Border", "Off"]:
            a = am.addAction(s); a.setCheckable(True); a.setChecked(self.animation_style == s); a.triggered.connect(lambda _, st=s: self.set_animation_style(st))
        sm = menu.addMenu("Island Style")
        for s in ["Default", "Liquid Glass", "Notch Nook"]:
            a = sm.addAction(s); a.setCheckable(True); a.setChecked(self.island_style == s); a.triggered.connect(lambda _, st=s: self.set_island_style(st))
        
        menu.addSeparator()
        comp_action = menu.addAction("Fix Big Box (Compatibility Mode)")
        comp_action.setCheckable(True)
        comp_action.setChecked(self.compatibility_mode)
        comp_action.triggered.connect(self.toggle_compatibility_mode)
        
        loc_action = menu.addAction("Change Location")
        loc_action.triggered.connect(self.change_location_dialog)
        
        menu.addSeparator(); qa = menu.addAction("Quit"); qa.triggered.connect(self.close); menu.exec(self.mapToGlobal(event.pos()))

    def closeEvent(self, event):
        if hasattr(self, "tray_icon"):
            self.tray_icon.hide()
        self.visibility_hotkey.close()
        if self.workspace.note_timer.isActive():
            self.workspace.save_notes()
        self.workspace.stop_tools()
        self.workspace.close()
                                   
        self.perf_monitor.stop()
        self.media_monitor.stop()
        self.key_monitor.stop()
        self.notif_monitor.stop()
        self.weather_monitor.stop()
        super().closeEvent(event)
        QApplication.instance().quit()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("HM-Bar")
    app.setFont(QFont("Segoe UI", 10))
    app.setWindowIcon(get_app_icon())
    island = DynamicIsland()
    island.show()
    QTimer.singleShot(100, lambda: (island.update_island_geometry(island.get_island_rect(), island.get_current_radius()), island.content_container.move(0, 0), island.update()))
    sys.exit(app.exec())
