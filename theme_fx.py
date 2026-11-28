import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient

from themes import resolve_theme_name


def paint_theme_signature(
    painter: QPainter,
    rect: QRectF,
    clip_path: QPainterPath,
    theme_name: str,
    phase: float,
    accent: QColor,
):
    """Render each theme's bespoke animated signature effect inside clip_path."""
    name = resolve_theme_name(theme_name)
    painter.save()
    painter.setClipPath(clip_path)
    p = phase * 2.0 * math.pi

    if name == "Formula 1":
        # Subtle crimson racing glow + high-velocity DRS streaks + pit telemetry pulse
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        glow_x = rect.left() + ((phase * 1.4) % 1.0) * rect.width()
        track_glow = QRadialGradient(QPointF(glow_x, rect.center().y()), rect.width() * 0.45)
        track_glow.setColorAt(0.0, QColor(225, 6, 0, 75))
        track_glow.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_glow)
        painter.drawRect(rect)

        # 3 staggered horizontal speed streaks
        streaks = (
            (0.24, 0.34, 1.8, 0.00, QColor(255, 45, 45, 190)),
            (0.52, 0.44, 2.5, 0.37, QColor(255, 255, 255, 145)),
            (0.76, 0.28, 1.5, 0.68, QColor(255, 209, 102, 140)),
        )
        for y_frac, w_frac, speed, offset, col in streaks:
            t = (phase * speed + offset) % 1.3 - 0.3
            sw = rect.width() * w_frac
            sx = rect.left() + t * rect.width()
            sy = rect.top() + rect.height() * y_frac
            grad = QLinearGradient(sx, sy, sx + sw, sy)
            grad.setColorAt(0.0, Qt.GlobalColor.transparent)
            grad.setColorAt(0.72, col)
            grad.setColorAt(1.0, QColor(255, 255, 255, 210))
            painter.setPen(QPen(QBrush(grad), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(sx, sy), QPointF(sx + sw, sy))

        # Bottom pit-lane telemetry indicator pulse
        pulse_x = rect.left() + ((phase * 1.2) % 1.0) * rect.width()
        tele = QLinearGradient(pulse_x - 45, rect.bottom(), pulse_x + 45, rect.bottom())
        tele.setColorAt(0.0, Qt.GlobalColor.transparent)
        tele.setColorAt(0.5, QColor(225, 6, 0, 210))
        tele.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(QPen(QBrush(tele), 2.4))
        painter.drawLine(QPointF(rect.left(), rect.bottom() - 1.5), QPointF(rect.right(), rect.bottom() - 1.5))

    elif name == "Cyberpunk":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        # Dual opposing neon blooms (electric cyan & neon magenta)
        cx1 = rect.left() + rect.width() * (0.5 + 0.38 * math.sin(p))
        cx2 = rect.left() + rect.width() * (0.5 - 0.38 * math.sin(p))
        for cx, col in ((cx1, QColor(0, 245, 212, 85)), (cx2, QColor(255, 42, 133, 85))):
            bloom = QRadialGradient(QPointF(cx, rect.center().y()), rect.width() * 0.42)
            bloom.setColorAt(0.0, col)
            bloom.setColorAt(1.0, Qt.GlobalColor.transparent)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bloom)
            painter.drawRect(rect)

        # Crisp vertical laser scan line sweeping horizontally
        scan_x = rect.left() + ((phase * 1.15) % 1.0) * rect.width()
        beam = QLinearGradient(scan_x - 24, rect.top(), scan_x + 4, rect.top())
        beam.setColorAt(0.0, Qt.GlobalColor.transparent)
        beam.setColorAt(0.85, QColor(0, 245, 212, 150))
        beam.setColorAt(1.0, QColor(255, 42, 133, 180))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(beam)
        painter.drawRect(QRectF(scan_x - 24, rect.top(), 28, rect.height()))

    elif name == "Aurora":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        ribbons = (
            (0.28, 0.22, 1.0, 0.0, QColor(45, 212, 191, 95)),
            (0.55, 0.26, 0.8, 1.8, QColor(56, 189, 248, 82)),
            (0.78, 0.20, 1.2, 3.4, QColor(129, 140, 248, 70)),
        )
        for base_x, amp_x, spd, off, col in ribbons:
            x = rect.left() + rect.width() * (base_x + amp_x * math.sin(p * spd + off))
            y = rect.top() + rect.height() * (0.38 + 0.18 * math.cos(p * 0.7 + off))
            curtain = QRadialGradient(QPointF(x, y), rect.width() * 0.46)
            curtain.setColorAt(0.0, col)
            curtain.setColorAt(1.0, Qt.GlobalColor.transparent)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(curtain)
            painter.drawRect(rect)

    elif name == "Solar Flare":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        corona_x = rect.left() + rect.width() * (0.5 + 0.28 * math.sin(p * 0.9))
        corona = QRadialGradient(QPointF(corona_x, rect.bottom()), rect.width() * 0.55)
        corona.setColorAt(0.0, QColor(255, 123, 0, 105))
        corona.setColorAt(0.5, QColor(255, 46, 99, 48))
        corona.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(corona)
        painter.drawRect(rect)

        # Rising ember sparks
        for i in range(7):
            life = (phase * 1.6 + i * 0.143) % 1.0
            ex = rect.left() + rect.width() * (0.12 + 0.76 * ((i * 0.37 + 0.15) % 1.0)) + 8 * math.sin(p * 2 + i)
            ey = rect.bottom() - life * rect.height()
            alpha = int(210 * math.sin(life * math.pi))
            r = 1.6 + (i % 2) * 0.8
            painter.setBrush(QColor(255, 196, 86, alpha))
            painter.drawEllipse(QPointF(ex, ey), r, r)

    elif name == "Midnight":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        nebula = QRadialGradient(
            QPointF(rect.left() + rect.width() * (0.5 + 0.25 * math.cos(p * 0.6)), rect.center().y()),
            rect.width() * 0.52,
        )
        nebula.setColorAt(0.0, QColor(96, 165, 250, 72))
        nebula.setColorAt(0.55, QColor(167, 139, 250, 38))
        nebula.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(nebula)
        painter.drawRect(rect)

        # Twinkling drifting stars
        for i in range(10):
            sx = rect.left() + ((rect.width() * (0.08 + 0.092 * i) + phase * 36) % rect.width())
            sy = rect.top() + rect.height() * (0.2 + ((i * 0.29) % 0.62))
            twinkle = 0.25 + 0.75 * abs(math.sin(p * 1.4 + i * 1.1))
            alpha = int(210 * twinkle)
            rad = 1.1 + (i % 2) * 0.6
            painter.setBrush(QColor(219, 234, 254, alpha))
            painter.drawEllipse(QPointF(sx, sy), rad, rad)

    else:  # Obsidian stealth glass specular sweep
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        sweep_x = rect.left() + ((phase * 0.85) % 1.4 - 0.2) * rect.width()
        band_w = rect.width() * 0.28
        beam = QLinearGradient(sweep_x, rect.top(), sweep_x + band_w, rect.bottom())
        beam.setColorAt(0.0, Qt.GlobalColor.transparent)
        beam.setColorAt(0.5, QColor(255, 255, 255, 34))
        beam.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(beam)
        painter.drawRect(rect)

    painter.restore()
