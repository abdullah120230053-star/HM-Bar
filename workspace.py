import os
import time
from pathlib import Path
from uuid import uuid4

import qtawesome as qta
from PyQt6.QtCore import QMimeData, QSize, QTimer, Qt, QUrl
from PyQt6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPushButton, QSpinBox, QTabWidget,
    QTextEdit, QVBoxLayout, QWidget,
)

from airpad_panel import AirPadPage
from app_icon import get_app_icon
from desktop_tools import DesktopTools
from notifications_page import NotificationsPage
from preferences import PROFILE
from sabri_page import SabriPage
from themes import theme_tokens


class ShelfList(QListWidget):
    def mimeData(self, items):
        urls = []
        for item in items:
            url = QUrl(item.text())
            urls.append(url if url.scheme() in ("http", "https") else QUrl.fromLocalFile(item.text()))
        data = QMimeData()
        data.setUrls(urls)
        return data


class Workspace(QDialog):
    _NAV_META = {
        "Focus": ("mdi.timer-outline", "#b7a6ff", "Pomodoro countdown synced with the collapsed island."),
        "Notes": ("mdi.note-text-outline", "#f6d38d", "Quick plain-text scratchpad that saves automatically."),
        "File shelf": ("mdi.folder-outline", "#abadff", "Drop files, screenshots, or web links to keep within reach."),
        "AirPad": ("mdi.cellphone", "#81dfef", "Transfer shelf items or clipboard content with your paired phone."),
        "Desktop": ("mdi.laptop", "#9dbfff", "Color picker, Windows OCR, window snap, Git, npm, and Docker tools."),
        "Clipboard": ("mdi.clipboard-outline", "#9cdaa9", "Opt-in in-memory history of your last five copied items."),
        "Notifications": ("mdi.bell-outline", "#a4c9ff", "Recent Windows toast alerts delivered to HM-Bar."),
        "Sabri": ("mdi.book-open-variant", "#b7a6ff", "Mirrored focus timer and next prayer time from Sabri."),
    }

    def __init__(self, island):
        super().__init__(island, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.island = island
        self.deadline = None
        self.paused_seconds = 0
        self.finished = False
        self.setWindowTitle("HM-Bar · Workspace")
        self.setWindowIcon(get_app_icon())
        self.resize(840, 565)
        self.setMinimumSize(700, 480)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Left navigation rail
        self.sidebar = QFrame(objectName="Sidebar")
        self.sidebar.setFixedWidth(212)
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(14, 18, 14, 16)
        side_layout.setSpacing(10)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        brand_icon = QLabel()
        brand_icon.setPixmap(get_app_icon().pixmap(28, 28))
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        brand_title = QLabel("HM-Bar", objectName="BrandTitle")
        brand_sub = QLabel("Workspace", objectName="BrandSub")
        brand_text.addWidget(brand_title)
        brand_text.addWidget(brand_sub)
        brand_row.addWidget(brand_icon)
        brand_row.addLayout(brand_text)
        brand_row.addStretch()
        side_layout.addLayout(brand_row)

        self.nav = QListWidget(objectName="SidebarNav")
        self.nav.setIconSize(QSize(18, 18))
        self.nav.setSpacing(3)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        side_layout.addWidget(self.nav, 1)

        settings_btn = QPushButton("Themes & Settings", icon=qta.icon("mdi.cog-outline", color="#d8e2ff"))
        settings_btn.setObjectName("SidebarAction")
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.clicked.connect(island.open_settings)
        side_layout.addWidget(settings_btn)
        root.addWidget(self.sidebar)

        # Right content area
        content_wrap = QWidget(objectName="ContentArea")
        content_layout = QVBoxLayout(content_wrap)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(14)

        header = QVBoxLayout()
        header.setSpacing(2)
        self.page_title = QLabel("Focus", objectName="PageTitle")
        self.page_subtitle = QLabel(self._NAV_META["Focus"][2], objectName="PageSubtitle")
        self.page_subtitle.setWordWrap(True)
        header.addWidget(self.page_title)
        header.addWidget(self.page_subtitle)
        content_layout.addLayout(header)

        self.tabs = QTabWidget(objectName="WorkspacePages")
        self.tabs.tabBar().hide()
        self.tabs.setDocumentMode(True)
        content_layout.addWidget(self.tabs, 1)
        root.addWidget(content_wrap, 1)

        # Page 0: Focus
        focus = self.tab("Focus")
        focus_card = QFrame(objectName="Card")
        focus_card_layout = QVBoxLayout(focus_card)
        focus_card_layout.setContentsMargins(24, 26, 24, 24)
        focus_card_layout.setSpacing(18)
        self.clock = QLabel(objectName="FocusClock")
        self.clock.setAlignment(Qt.AlignmentFlag.AlignCenter)
        focus_card_layout.addWidget(self.clock, 1)

        self.minutes = QSpinBox()
        self.minutes.setRange(1, 180)
        self.minutes.setValue(25)
        self.minutes.setSuffix(" min")
        self.minutes.setAccessibleName("Focus duration")
        presets = QHBoxLayout()
        presets.setSpacing(8)
        for value in (5, 25, 50):
            button = QPushButton(f"{value} min")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _, n=value: self.minutes.setValue(n))
            presets.addWidget(button)
        presets.addWidget(self.minutes)
        focus_card_layout.addLayout(presets)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.toggle = QPushButton("Start", objectName="PrimaryButton")
        self.toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle.clicked.connect(self.toggle_timer)
        reset = QPushButton("Reset")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(self.reset_timer)
        row.addWidget(self.toggle, 2)
        row.addWidget(reset, 1)
        focus_card_layout.addLayout(row)
        focus.addWidget(focus_card)
        focus.addStretch()
        self.minutes.valueChanged.connect(self.tick)

        # Page 1: Notes
        notes = self.tab("Notes")
        self.notes = QTextEdit()
        self.notes.setAcceptRichText(False)
        self.notes.setPlaceholderText("Capture an idea or jot down your next step…")
        self.notes.setPlainText(island.settings.get("scratchpad", ""))
        notes.addWidget(self.notes)
        self.note_timer = QTimer(self, singleShot=True, interval=450)
        self.note_timer.timeout.connect(self.save_notes)
        self.notes.textChanged.connect(self.note_timer.start)

        # Page 2: File shelf
        shelf = self.tab("File shelf")
        shelf.addWidget(QLabel("Drop files, screenshots, or links anywhere on the island or here.", objectName="MutedLabel"))
        self.files = ShelfList()
        self.files.setDragEnabled(True)
        self.files.addItems(island.settings.get("file_shelf", []))
        self.files.itemDoubleClicked.connect(self.open_file)
        shelf.addWidget(self.files, 1)
        row = QHBoxLayout()
        row.setSpacing(8)
        for label, callback in [("Add files", self.choose_files), ("Remove", self.remove_file)]:
            button = QPushButton(label)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(callback)
            row.addWidget(button)
        shelf.addLayout(row)
        self.feedback = QLabel(objectName="MutedLabel")
        shelf.addWidget(self.feedback)
        self.setAcceptDrops(True)

        # Remaining pages (preserving exact object graph & tab indices)
        self.airpad = AirPadPage(self, self.tab("AirPad"))
        self.desktop_tools = DesktopTools(self)
        self.notifications = NotificationsPage(self, self.tab("Notifications"))
        self.sabri = SabriPage(self)
        self._add_page(self.sabri, "Sabri")

        self.nav.currentRowChanged.connect(self._on_nav_changed)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.nav.setCurrentRow(0)

        self.timer = QTimer(self, interval=250)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.tick()

    def _add_page(self, widget, label):
        index = self.tabs.addTab(widget, label)
        icon_name, color, _ = self._NAV_META.get(label, ("mdi.circle-outline", "#9fb8ff", ""))
        item = QListWidgetItem(qta.icon(icon_name, color=color), f"  {label}")
        item.setSizeHint(QSize(0, 38))
        self.nav.addItem(item)
        return index

    def tab(self, label):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self._add_page(page, label)
        return layout

    def _on_nav_changed(self, index):
        if 0 <= index < self.tabs.count() and self.tabs.currentIndex() != index:
            self.tabs.setCurrentIndex(index)

    def _on_tab_changed(self, index):
        if 0 <= index < self.nav.count() and self.nav.currentRow() != index:
            self.nav.setCurrentRow(index)
        label = self.tabs.tabText(index)
        self.page_title.setText(label)
        self.page_subtitle.setText(self._NAV_META.get(label, ("", "", ""))[2])

    def apply_theme(self, surface, accent):
        t = theme_tokens(surface, accent)
        self.setStyleSheet(f"""
            QDialog {{
                background: {t['bg']};
                color: {t['text']};
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }}
            #Sidebar {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t['bg_elevated']}, stop:1 {t['bg']});
                border-right: 1px solid {t['border']};
            }}
            #BrandTitle {{
                color: {t['text']};
                font-family: 'Segoe UI', sans-serif;
                font-size: 16px;
                font-weight: 700;
            }}
            #BrandSub {{
                color: {t['text_muted']};
                font-size: 11px;
                font-weight: 600;
            }}
            #SidebarNav {{
                background: transparent;
                border: none;
                outline: none;
                padding: 4px 0px;
            }}
            #SidebarNav::item {{
                color: {t['text_secondary']};
                border-radius: 10px;
                padding: 6px 10px;
                font-weight: 600;
            }}
            #SidebarNav::item:hover {{
                background: {t['bg_hover']};
                color: {t['text']};
            }}
            #SidebarNav::item:selected {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['bg_selected']}, stop:1 {t['bg_card']});
                color: #ffffff;
                border: 1px solid {t['accent']};
            }}
            #SidebarAction {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t['bg_card']}, stop:1 {t['bg_elevated']});
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 10px;
                padding: 9px 12px;
                font-weight: 600;
                text-align: left;
            }}
            #SidebarAction:hover {{
                border-color: {t['accent']};
                background: {t['bg_hover']};
            }}
            #PageTitle {{
                color: {t['text']};
                font-family: 'Segoe UI', sans-serif;
                font-size: 22px;
                font-weight: 700;
            }}
            #PageSubtitle, #MutedLabel {{
                color: {t['text_secondary']};
                font-size: 12px;
            }}
            QTabWidget#WorkspacePages::pane {{
                border: none;
                background: transparent;
            }}
            #Card {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t['bg_card']}, stop:1 {t['bg_elevated']});
                border: 1px solid {t['border']};
                border-radius: 16px;
            }}
            #FocusClock {{
                color: {t['text']};
                font-family: 'Segoe UI', sans-serif;
                font-size: 56px;
                font-weight: 700;
                padding: 8px 0px;
            }}
            QLabel {{
                color: {t['text']};
            }}
            QPushButton, QSpinBox, QComboBox {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t['bg_card']}, stop:1 {t['bg_elevated']});
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 9px;
                padding: 7px 12px;
                font-weight: 600;
            }}
            QPushButton:hover, QSpinBox:focus, QComboBox:focus {{
                border-color: {t['accent']};
                background: {t['bg_hover']};
            }}
            QPushButton:pressed {{
                background: {t['bg_selected']};
            }}
            QPushButton#PrimaryButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['accent']}, stop:1 {t['accent_hover']});
                color: {t['accent_text']};
                border: none;
                font-weight: 700;
            }}
            QPushButton#PrimaryButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['accent_hover']}, stop:1 #a5b4fc);
            }}
            QTextEdit, QListWidget {{
                background: {t['bg_elevated']};
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 12px;
                padding: 8px;
                selection-background-color: {t['accent_soft']};
            }}
            QListWidget::item {{
                padding: 6px 8px;
                border-radius: 7px;
            }}
            QListWidget::item:selected {{
                background: {t['bg_selected']};
                color: {t['text']};
            }}
            QCheckBox {{
                color: {t['text']};
                spacing: 9px;
                padding: 3px 0;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border-radius: 5px;
                border: 1px solid {t['border_strong']};
                background: {t['bg_input']};
            }}
            QCheckBox::indicator:checked {{
                background: {t['accent']};
                border-color: {t['accent']};
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
                margin: 4px 0;
            }}
            QScrollBar::handle:vertical {{
                background: {t['border_strong']};
                border-radius: 4px;
                min-height: 24px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

    def remaining(self):
        if self.deadline is not None:
            return max(0, int(self.deadline - time.monotonic() + 0.999))
        return self.paused_seconds or (0 if self.finished else self.minutes.value() * 60)

    def timer_status(self):
        if self.deadline is None and not self.paused_seconds:
            return ""
        minutes, seconds = divmod(self.remaining(), 60)
        return f"Focus {minutes:02}:{seconds:02}"

    def tick(self):
        seconds = self.remaining()
        minutes, seconds_part = divmod(seconds, 60)
        self.clock.setText(f"{minutes:02}:{seconds_part:02}")
        if self.deadline is not None and seconds == 0:
            self.deadline = None
            self.finished = True
            QApplication.beep()
            self.island.show_notification("Focus", "Session complete", "Time for a break")
        self.toggle.setText("Pause" if self.deadline is not None else "Resume" if self.paused_seconds else "Start")
        self.minutes.setEnabled(self.deadline is None and not self.paused_seconds)

    def toggle_timer(self):
        if self.deadline is not None:
            self.paused_seconds = self.remaining()
            self.deadline = None
        else:
            self.deadline = time.monotonic() + (self.paused_seconds or self.minutes.value() * 60)
            self.paused_seconds = 0
            self.finished = False
        self.tick()

    def reset_timer(self):
        self.deadline = None
        self.paused_seconds = 0
        self.finished = False
        self.tick()

    def save_notes(self):
        self.note_timer.stop()
        self.island.settings["scratchpad"] = self.notes.toPlainText()
        self.island.save_settings()

    def choose_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Add to file shelf")
        self.add_paths(paths)

    def add_paths(self, paths):
        current = [self.files.item(i).text() for i in range(self.files.count())]
        known = {os.path.normcase(path) for path in current}
        for path in paths:
            url = QUrl(path)
            is_web = url.isValid() and url.scheme() in ("http", "https") and bool(url.host())
            if (is_web or Path(path).is_file()) and os.path.normcase(path) not in known:
                self.files.addItem(path)
                known.add(os.path.normcase(path))
        self.save_shelf()

    def remove_file(self):
        row = self.files.currentRow()
        if row >= 0:
            self.files.takeItem(row)
            self.save_shelf()

    def save_shelf(self):
        self.island.settings["file_shelf"] = [
            self.files.item(i).text() for i in range(self.files.count())
        ]
        self.island.save_settings()

    def open_file(self, item):
        try:
            url = QUrl(item.text())
            if url.scheme() in ("http", "https"):
                import webbrowser
                webbrowser.open(item.text())
            else:
                os.startfile(item.text())
            self.feedback.clear()
        except OSError as error:
            self.feedback.setText(f"Could not open file: {error.strerror or error}")

    def accepts_stash(self, data):
        return data.hasImage() or any(url.isLocalFile() or url.scheme() in ("http", "https") for url in data.urls())

    def stash(self, data):
        paths = [url.toLocalFile() if url.isLocalFile() else url.toString() for url in data.urls()]
        if data.hasImage() and not paths:
            from PyQt6.QtGui import QImage, QPixmap
            image = data.imageData()
            if isinstance(image, QPixmap):
                image = image.toImage()
            if isinstance(image, QImage) and image.width() * image.height() <= 30_000_000:
                folder = PROFILE / "Stash"
                folder.mkdir(parents=True, exist_ok=True)
                image_path = folder / f"Image-{uuid4().hex[:10]}.png"
                if image.save(str(image_path)):
                    paths.append(str(image_path))
        self.add_paths(paths)
        self.tabs.setCurrentIndex(2)

    def dragEnterEvent(self, event):
        if self.accepts_stash(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()

    def dropEvent(self, event):
        try:
            self.stash(event.mimeData())
        except OSError as error:
            self.feedback.setText(str(error))
            return
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def stop_tools(self):
        self.airpad.monitor.stop()
        if self.desktop_tools.ocr:
            self.desktop_tools.ocr.wait()
        if self.desktop_tools.git.state().name != "NotRunning":
            self.desktop_tools.git.kill()
            self.desktop_tools.git.waitForFinished(300)
