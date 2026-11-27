import os
from collections import deque

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton
from winsdk.windows.foundation import AsyncStatus
from winsdk.windows.ui.notifications.management import UserNotificationListener

from preferences import PREFERENCES, read_json, save_preferences


class NotificationsPage:
    def __init__(self, workspace, layout):
        self.workspace = workspace
        self.island = workspace.island
        self.history = deque(maxlen=20)
        self.permission_request = None
        prefs = read_json(PREFERENCES)
        self.enabled = QCheckBox("Show Windows notifications on HM-Bar")
        self.enabled.setChecked(prefs.get("windows_notifications", True))
        self.enabled.toggled.connect(self.set_enabled)
        layout.addWidget(self.enabled)
        self.previews = QCheckBox("Show sender and message previews")
        self.previews.setChecked(prefs.get("notification_previews", True))
        self.previews.toggled.connect(self.set_previews)
        layout.addWidget(self.previews)
        self.status = QLabel(self.island.notif_monitor.status)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.list = QListWidget()
        self.list.setWordWrap(True)
        self.list.setAccessibleName("Recent HM-Bar notifications")
        layout.addWidget(self.list, 1)
        row = QHBoxLayout()
        for name, action in (
            ("Enable access", self.request_permission), ("Windows settings", self.open_settings),
            ("Test alert", self.test), ("Clear", self.clear),
        ):
            button = QPushButton(name)
            button.clicked.connect(action)
            row.addWidget(button)
        layout.addLayout(row)
        self.permission_timer = QTimer(workspace, interval=250)
        self.permission_timer.timeout.connect(self.check_permission)
        self.island.notif_monitor.status_changed.connect(self.status.setText)
        self.island.notif_monitor.enabled = self.enabled.isChecked()

    def request_permission(self):
        if self.permission_request is not None:
            return
        try:
            self.permission_request = UserNotificationListener.current.request_access_async()
            self.permission_timer.start()
        except Exception:
            self.status.setText("Use Windows settings to grant notification access.")

    def check_permission(self):
        try:
            if self.permission_request.status == AsyncStatus.STARTED:
                return
            if self.permission_request.status == AsyncStatus.COMPLETED:
                result = self.permission_request.get_results()
                self.status.setText("Windows notification access granted." if result.name == "ALLOWED"
                                    else "Allow notification access in Windows settings.")
            else:
                self.status.setText("Windows did not grant notification access.")
        except Exception:
            self.status.setText("Check notification access in Windows settings.")
        self.permission_timer.stop()
        self.permission_request = None

    def open_settings(self):
        try:
            os.startfile("ms-settings:privacy-notifications")
        except OSError:
            self.status.setText("Open Windows Settings and search for notification access.")

    def set_enabled(self, enabled):
        self.save({"windows_notifications": enabled})
        self.island.notif_monitor.enabled = enabled
        if not enabled:
            self.island.clear_desktop_notifications()
            self.clear()

    def set_previews(self, enabled):
        self.save({"notification_previews": enabled})
        if not enabled:
            self.island.clear_desktop_notifications()
            self.history = deque(((source, "", "") for source, _, _ in self.history), maxlen=20)
        self.redraw()

    def save(self, preferences):
        try:
            save_preferences(preferences)
        except OSError:
            self.status.setText("Could not save notification preferences.")

    def add(self, source, title, body):
        self.history.appendleft((source, title, body))
        self.redraw()

    def redraw(self):
        self.list.clear()
        for source, title, body in self.history:
            lines = (source, title, body[:180]) if self.previews.isChecked() else (source, "New notification")
            self.list.addItem(QListWidgetItem("\n".join(line for line in lines if line)))

    def clear(self):
        self.history.clear()
        self.list.clear()

    def test(self):
        if self.enabled.isChecked():
            self.island.receive_desktop_notification("HM-Bar", "Test notification", "New Windows alerts will appear here.")
        else:
            self.status.setText("Turn notifications on before testing.")
