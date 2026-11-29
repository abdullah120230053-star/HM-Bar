from PyQt6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QRectF, QSize, QVariantAnimation, Qt
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
import qtawesome as qta

from themes import theme_tokens
from PyQt6.QtGui import QColor, QPainter, QPainterPath
from theme_fx import build_notch_path, intro_duration, paint_theme_intro


class ThemeReel(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.island_shape = None
        self.motion = QVariantAnimation(self)
        self.motion.setStartValue(0.0)
        self.motion.setEndValue(1.0)
        self.motion.valueChanged.connect(lambda _: self.update())
        self.motion.finished.connect(self.hide)
        self.hide()

    def play(self, name, accent):
        self.name, self.accent = name, QColor(accent)
        self.motion.stop()
        self.motion.setDuration(intro_duration(name))
        if self.island_shape is None:
            self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.motion.start()

    def fit_island(self, rect, radius, notch):
        # Notch shoulders sit outside the content rectangle.
        pad = 26 if notch else 0
        bounds = rect.adjusted(-pad, 0, pad, 0).toAlignedRect()
        self.setGeometry(bounds)
        self.island_shape = (rect.translated(-bounds.x(), -bounds.y()), radius, notch)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        phase = self.motion.currentValue()
        if self.island_shape:
            rect, radius, notch = self.island_shape
            if notch:
                clip = build_notch_path(rect, radius)
            else:
                clip.addRoundedRect(rect, radius, radius)
            fade = min(1.0, phase * 12, (1 - phase) * 6)
            painter.fillPath(clip, QColor(8, 10, 17, round(255 * fade)))
        else:
            rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)
            clip.addRoundedRect(rect, 20, 20)
        paint_theme_intro(painter, rect, clip, self.name, phase, self.accent)


class AppLauncher(QWidget):
    def __init__(self, parent, entries):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._entries = list(entries)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.surface = QWidget(objectName="LauncherSurface")
        outer.addWidget(self.surface)

        layout = QVBoxLayout(self.surface)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel("App Launcher", objectName="LauncherTitle")
        hint = QLabel("Ctrl+H hide · Esc close", objectName="LauncherHint")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(hint)
        layout.addLayout(header)

        self.search = QLineEdit(objectName="LauncherSearch")
        self.search.setPlaceholderText("Filter panels and tools…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter_tiles)
        self.search.returnPressed.connect(self._launch_first_visible)
        layout.addWidget(self.search)

        self.grid = QGridLayout()
        self.grid.setSpacing(9)
        layout.addLayout(self.grid)

        self.tiles = []
        self.tile_icons = []
        self._columns = 4 if len(entries) >= 12 else 3
        for index, (name, icon, color, action) in enumerate(entries):
            display_name = name.replace("&", "&&")
            tile = QPushButton(display_name, icon=qta.icon(icon, color=color), objectName="AppTile")
            tile.setIconSize(QSize(20, 20))
            tile.setMinimumSize(178, 50)
            tile.setCursor(Qt.CursorShape.PointingHandCursor)
            tile.setProperty("launcher_name", name.lower())
            tile.clicked.connect(lambda _, callback=action: self.run(callback))
            self.grid.addWidget(tile, index // self._columns, index % self._columns)
            self.tiles.append((tile, action))
            self.tile_icons.append((icon, color))

        self.empty_label = QLabel("No matching apps or panels.", objectName="LauncherEmpty")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.hide()
        layout.addWidget(self.empty_label)

        self.intro = ThemeReel(self.surface)
        self.apply_theme("#0b0b0b", "#d0d0d0")

        self.fade = QPropertyAnimation(self, b"windowOpacity")
        self.fade.setDuration(210)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.slide = QPropertyAnimation(self, b"pos")
        self.slide.setDuration(280)
        self.slide.setEasingCurve(QEasingCurve.Type.OutBack)

    def apply_theme(self, surface_hex: str, accent_hex: str, theme="None"):
        self.theme, self.accent = theme, accent_hex
        for (tile, _), (icon, color) in zip(self.tiles, self.tile_icons):
            tile.setIcon(qta.icon(icon, color=accent_hex if theme == "None" else color))
        t = theme_tokens(surface_hex, accent_hex)
        self.setStyleSheet(f"""
            #LauncherSurface {{
                background: {t['bg_elevated']};
                border: 1px solid {t['border_strong']};
                border-radius: 22px;
            }}
            #LauncherTitle {{
                color: {t['text']};
                font: 700 16px 'Segoe UI', sans-serif;
            }}
            #LauncherHint {{
                color: {t['text_muted']};
                background: {t['bg_card']};
                border: 1px solid {t['border']};
                border-radius: 9px;
                padding: 4px 10px;
                font: 600 11px 'Segoe UI', sans-serif;
            }}
            #LauncherSearch {{
                background: {t['bg_input']};
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 11px;
                padding: 8px 12px;
                font: 13px 'Segoe UI', sans-serif;
                selection-background-color: {t['accent_soft']};
            }}
            #LauncherSearch:focus {{
                border-color: {t['accent']};
                background: {t['bg_card']};
            }}
            #LauncherEmpty {{
                color: {t['text_muted']};
                padding: 16px;
                font: 13px 'Segoe UI', sans-serif;
            }}
            #AppTile {{
                text-align: left;
                padding: 0 12px;
                border: 1px solid {t['border']};
                border-top-color: {t['border_strong']};
                border-radius: 13px;
                color: {t['text']};
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t['bg_card']}, stop:1 {t['bg_elevated']});
                font: 600 12px 'Segoe UI', sans-serif;
                outline: none;
            }}
            #AppTile:hover, #AppTile:focus {{
                border-color: {t['accent']};
                background: {t['bg_hover']};
            }}
            #AppTile:pressed {{
                background: {t['bg_selected']};
            }}
        """)

    def _filter_tiles(self, query: str):
        needle = query.strip().lower()
        visible = []
        for tile, _ in self.tiles:
            self.grid.removeWidget(tile)
            matches = not needle or needle in tile.property("launcher_name")
            tile.setVisible(matches)
            if matches:
                visible.append(tile)
        for index, tile in enumerate(visible):
            self.grid.addWidget(tile, index // self._columns, index % self._columns)
        self.empty_label.setVisible(not visible)
        self.adjustSize()

    def _launch_first_visible(self):
        for tile, action in self.tiles:
            if tile.isVisible():
                self.run(action)
                return

    def run(self, action):
        self.close()
        action()

    def open_below(self, anchor, screen, animated=True):
        self.search.clear()
        self.intro.motion.stop()
        self.intro.hide()
        animated = animated and self.theme != "None"
        self.adjustSize()
        x = min(max(anchor.center().x() - self.width() // 2, screen.left() + 8),
                max(screen.left() + 8, screen.right() - self.width() - 7))
        y = anchor.bottom() + 10
        if y + self.height() > screen.bottom():
            y = max(screen.top() + 8, anchor.top() - self.height() - 10)
        end = QPoint(x, y)
        self.slide.stop()
        self.fade.stop()
        self.setWindowOpacity(0.0 if animated else 1.0)
        self.move(end + QPoint(0, -14) if animated else end)
        self.show()
        self.search.setFocus()
        if animated:
            self.intro.play(self.theme, self.accent)
            self.slide.setStartValue(self.pos())
            self.slide.setEndValue(end)
            self.slide.start()
            self.fade.setStartValue(0.0)
            self.fade.setEndValue(1.0)
            self.fade.start()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.search.text():
                self.search.clear()
            else:
                self.close()
        else:
            super().keyPressEvent(event)
