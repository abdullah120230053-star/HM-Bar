import asyncio
from collections import deque
from threading import Event

from PyQt6.QtCore import QThread, pyqtSignal
from winsdk.windows.ui.notifications import KnownNotificationBindings, NotificationKinds
from winsdk.windows.ui.notifications.management import UserNotificationListener, UserNotificationListenerAccessStatus


class NotificationMonitor(QThread):
    notification_received = pyqtSignal(str, str, str)
    status_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stopped = Event()
        self.enabled = True
        self.status = "Starting Windows notifications..."

    def report(self, status):
        if status != self.status:
            self.status = status
            self.status_changed.emit(status)

    def run(self):
        try:
            asyncio.run(self.watch())
        except Exception:
            self.report("Windows notifications are unavailable on this PC.")

    async def watch(self):
        listener = UserNotificationListener.current
        seen = set()
        order = deque()
        initial = True
        while not self.stopped.is_set():
            if not self.enabled:
                self.report("Windows notifications are paused in HM-Bar.")
                seen.clear()
                order.clear()
                initial = True
            else:
                try:
                    if listener.get_access_status() != UserNotificationListenerAccessStatus.ALLOWED:
                        self.report("Windows notification access is off.")
                        seen.clear()
                        order.clear()
                        initial = True
                    else:
                        toasts = await asyncio.wait_for(listener.get_notifications_async(NotificationKinds.TOAST), 2.0)
                        self.report("Listening for new Windows notifications.")
                        for toast in sorted(toasts, key=lambda item: item.creation_time):
                            key = toast.id, toast.creation_time
                            if key in seen:
                                continue
                            seen.add(key)
                            order.append(key)
                            if len(order) > 2048:
                                seen.discard(order.popleft())
                            if not initial and self.enabled and not self.stopped.is_set():
                                alert = self.read_toast(toast)
                                if alert:
                                    self.notification_received.emit(*alert)
                        initial = False
                except Exception:
                    self.report("Windows notifications are temporarily unavailable. Retrying...")
            await asyncio.sleep(0.8)

    @staticmethod
    def read_toast(toast):
        try:
            source = " ".join(toast.app_info.display_info.display_name.split())[:80]
            binding = toast.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
            if binding is None:
                return None
            lines = [" ".join(item.text.split())[:300] for item in binding.get_text_elements() if item.text.strip()]
            if not lines:
                return None
            # Chrome and Edge use their own app identity for web toasts.
            for line in lines:
                site = line.strip().lower().rstrip("/")
                if site in ("mail.google.com", "https://mail.google.com"):
                    source = "Gmail"
                elif site in ("web.whatsapp.com", "https://web.whatsapp.com"):
                    source = "WhatsApp"
            return source or "Windows", lines[0], " ".join(lines[1:])[:360]
        except (AttributeError, OSError, RuntimeError, ValueError):
            return None

    def stop(self):
        self.stopped.set()
        self.wait()
