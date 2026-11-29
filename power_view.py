"""Battery indicator and power-event effects shared by the island and Settings."""

import math

from PyQt6.QtCore import QRectF, Qt, QVariantAnimation
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget


def power_color(percent, plugged):
    if plugged:
        return QColor("#62efd1")
    return QColor("#ffbf73" if percent <= 20 else "#c0cee0")


class BatteryMeter(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.percent = 0
        self.plugged = False
        self.show_number = True
        self.neutral = False
        self.phase = 1.0
        self.setFixedSize(82, 28)
        self.setAccessibleName("Battery level")

    def set_neutral(self, neutral):
        self.neutral = neutral
        self.update()

    def set_level(self, percent, plugged, show_number=True):
        self.percent = max(0, min(100, round(percent)))
        self.plugged = plugged
        self.show_number = show_number
        self.setAccessibleDescription(f"{self.percent}% · {'Power connected' if plugged else 'On battery'}")
        self.update()

    def set_phase(self, phase):
        self.phase = phase
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor("#d0d0d0") if self.neutral else power_color(self.percent, self.plugged)
        body = QRectF(3, 7, 30, 14)
        painter.setPen(QPen(color, 1.15))
        painter.setBrush(QColor("#242424" if self.neutral else "#14212d"))
        painter.drawRoundedRect(body, 4, 4)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(QRectF(35, 11, 2, 6), 1, 1)

        track = body.adjusted(3, 3, -3, -3)
        eased = 1 - (1 - min(1.0, max(0.0, self.phase) / .48)) ** 3
        scale = .35 + .65 * eased if self.plugged else 1.0
        track.setWidth(track.width() * self.percent / 100 * scale)
        if track.width() > 0:
            tint = QLinearGradient(track.topLeft(), track.bottomRight())
            tint.setColorAt(0, color.lighter(133))
            tint.setColorAt(1, color.darker(128))
            painter.setBrush(color if self.neutral else tint)
            painter.drawRoundedRect(track, 2, 2)

        if self.show_number:
            font = painter.font()
            font.setBold(True)
            font.setPixelSize(14)
            painter.setFont(font)
            painter.setPen(QColor("#f4f4f4" if self.neutral else "#f3f8ff"))
            painter.drawText(QRectF(42, 0, self.width() - 42, self.height()),
                             Qt.AlignmentFlag.AlignVCenter, f"{self.percent}%")
        painter.end()


def paint_power_rim(painter, rect, phase, plugged, radius):
    if not 0 < phase < 1:
        return
    envelope = min(1.0, phase * 10) * (1 - phase) ** 1.4
    color = QColor("#64fadd" if plugged else "#ffb45d")
    painter.save()
    clip = QPainterPath()
    clip.addRoundedRect(rect, radius, radius)
    painter.setClipPath(clip)
    # Charging gathers light toward the center. Unplugging releases one amber wave.
    for side in (-1, 1):
        travel = (1 - phase) ** 2 if plugged else 1 - (1 - phase) ** 2
        head = rect.center().x() + side * rect.width() * .52 * travel
        trail = max(18, rect.width() * .27)
        start, stop = sorted((head, head + side * trail * (1 if plugged else -1)))
        beam = QLinearGradient(start, 0, stop, 0)
        transparent = QColor(color)
        transparent.setAlpha(0)
        bright = QColor(color)
        bright.setAlpha(round(123 * envelope))
        beam.setColorAt(0, transparent if (head > start) else bright)
        beam.setColorAt(1, bright if (head > start) else transparent)
        painter.fillRect(QRectF(start, rect.top(), stop - start, 3), beam)
        painter.fillRect(QRectF(start, rect.bottom() - 4, stop - start, 4), beam)
    edge = QColor(color)
    edge.setAlpha(round(74 * envelope * (1 + .14 * math.sin(phase * math.tau * 2))))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(edge, 1.1))
    painter.drawPath(clip)
    painter.restore()


class PowerSample(QWidget):
    """Preview the same meter and rim at a chosen battery level."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(61)
        self.setAccessibleName("Charging animation preview")
        self.meter = BatteryMeter(self)
        self.phase = 1.0
        self.plugged = True
        self.percent = 78
        self.show_percent = True
        self.animation = QVariantAnimation(self)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setDuration(1600)
        self.animation.valueChanged.connect(self.set_phase)
        self.configure(78, True)

    def set_neutral(self, neutral):
        self.meter.set_neutral(neutral)
        if neutral:
            self.animation.stop()
            self.set_phase(1.0)
        self.update()

    def configure(self, percent, show_percent):
        self.percent, self.show_percent = percent, show_percent
        self.meter.set_level(percent, self.plugged)
        self.meter.setVisible(show_percent)
        self.update()

    def play(self, plugged, animate):
        self.animation.stop()
        self.plugged = plugged
        self.configure(self.percent, self.show_percent)
        self.set_phase(1.0)
        if animate:
            self.animation.start()

    def set_phase(self, phase):
        self.phase = phase
        self.meter.set_phase(phase)
        self.update()

    def resizeEvent(self, event):
        self.meter.move(self.width() - self.meter.width() - 14, (self.height() - self.meter.height()) // 2)
        super().resizeEvent(event)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        rim = QColor("#d0d0d0") if self.meter.neutral else power_color(self.percent, self.plugged)
        painter.setPen(QPen(rim.darker(360), 1))
        painter.setBrush(QColor("#0b0b0b" if self.meter.neutral else "#101722"))
        painter.drawRoundedRect(rect, 14, 14)
        paint_power_rim(painter, rect, self.phase, self.plugged, 14)
        painter.setPen(rim)
        font = painter.font()
        font.setBold(True)
        painter.setFont(font)
        label = "Fully charged" if self.plugged and self.percent == 100 else "Power connected" if self.plugged else "On battery"
        painter.drawText(rect.adjusted(15, 0, -90 if self.show_percent else -15, 0),
                         Qt.AlignmentFlag.AlignVCenter, label)
        painter.end()
