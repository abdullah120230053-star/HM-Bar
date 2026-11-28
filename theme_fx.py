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
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        glow_x = rect.left() + ((phase * 1.4) % 1.0) * rect.width()
        track_glow = QRadialGradient(QPointF(glow_x, rect.center().y()), rect.width() * 0.45)
        track_glow.setColorAt(0.0, QColor(225, 6, 0, 75))
        track_glow.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_glow)
        painter.drawRect(rect)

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

        pulse_x = rect.left() + ((phase * 1.2) % 1.0) * rect.width()
        tele = QLinearGradient(pulse_x - 45, rect.bottom(), pulse_x + 45, rect.bottom())
        tele.setColorAt(0.0, Qt.GlobalColor.transparent)
        tele.setColorAt(0.5, QColor(225, 6, 0, 210))
        tele.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(QPen(QBrush(tele), 2.4))
        painter.drawLine(QPointF(rect.left(), rect.bottom() - 1.5), QPointF(rect.right(), rect.bottom() - 1.5))

    elif name == "Cyberpunk":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        cx1 = rect.left() + rect.width() * (0.5 + 0.38 * math.sin(p))
        cx2 = rect.left() + rect.width() * (0.5 - 0.38 * math.sin(p))
        for cx, col in ((cx1, QColor(0, 245, 212, 85)), (cx2, QColor(255, 42, 133, 85))):
            bloom = QRadialGradient(QPointF(cx, rect.center().y()), rect.width() * 0.42)
            bloom.setColorAt(0.0, col)
            bloom.setColorAt(1.0, Qt.GlobalColor.transparent)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bloom)
            painter.drawRect(rect)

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

        for i in range(10):
            sx = rect.left() + ((rect.width() * (0.08 + 0.092 * i) + phase * 36) % rect.width())
            sy = rect.top() + rect.height() * (0.2 + ((i * 0.29) % 0.62))
            twinkle = 0.25 + 0.75 * abs(math.sin(p * 1.4 + i * 1.1))
            alpha = int(210 * twinkle)
            rad = 1.1 + (i % 2) * 0.6
            painter.setBrush(QColor(219, 234, 254, alpha))
            painter.drawEllipse(QPointF(sx, sy), rad, rad)

    elif name == "Matrix":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        ambient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        ambient.setColorAt(0.0, QColor(0, 230, 118, 12))
        ambient.setColorAt(1.0, QColor(0, 230, 118, 46))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ambient)
        painter.drawRect(rect)

        cols = 14
        for i in range(cols):
            cx = rect.left() + rect.width() * ((i + 0.5) / cols)
            speed = 1.4 + (i % 3) * 0.55
            drop = ((phase * speed + i * 0.23) % 1.45) - 0.35
            head_y = rect.top() + drop * rect.height()
            tail_len = rect.height() * (0.45 + (i % 2) * 0.22)
            stream = QLinearGradient(cx, head_y - tail_len, cx, head_y)
            stream.setColorAt(0.0, Qt.GlobalColor.transparent)
            stream.setColorAt(0.75, QColor(0, 230, 118, 130))
            stream.setColorAt(1.0, QColor(185, 251, 192, 220))
            painter.setPen(QPen(QBrush(stream), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(cx, head_y - tail_len), QPointF(cx, head_y))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(220, 255, 230, 220))
            painter.drawEllipse(QPointF(cx, head_y), 1.6, 1.6)

    elif name == "Ocean Wave":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        for amp, freq, spd, y_base, col in (
            (7.5, 2.2, 1.2, 0.58, QColor(14, 165, 233, 88)),
            (5.5, 3.1, -1.6, 0.68, QColor(34, 211, 238, 74)),
        ):
            wave = QPainterPath()
            steps = 28
            wave.moveTo(rect.left(), rect.bottom())
            for s_idx in range(steps + 1):
                t = s_idx / steps
                wx = rect.left() + t * rect.width()
                wy = rect.top() + rect.height() * y_base + amp * math.sin(t * math.pi * freq + p * spd)
                wave.lineTo(wx, wy)
            wave.lineTo(rect.right(), rect.bottom())
            wave.closeSubpath()
            grad = QLinearGradient(rect.left(), rect.top() + rect.height() * 0.4, rect.left(), rect.bottom())
            grad.setColorAt(0.0, col)
            grad.setColorAt(1.0, QColor(6, 78, 120, 35))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(grad)
            painter.drawPath(wave)

    elif name == "Synthwave":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        sun_x = rect.center().x() + math.sin(p * 0.5) * rect.width() * 0.08
        sun = QRadialGradient(QPointF(sun_x, rect.bottom() - rect.height() * 0.2), rect.width() * 0.36)
        sun.setColorAt(0.0, QColor(255, 183, 3, 125))
        sun.setColorAt(0.5, QColor(255, 78, 205, 75))
        sun.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(sun)
        painter.drawRect(rect)

        # Scrolling horizontal retro horizon lines in the bottom half
        horizon_top = rect.top() + rect.height() * 0.52
        for i in range(4):
            prog = (phase * 1.4 + i * 0.25) % 1.0
            ly = horizon_top + (prog * prog) * (rect.bottom() - horizon_top)
            alpha = int(155 * prog)
            painter.setPen(QPen(QColor(255, 78, 205, alpha), 1.1))
            painter.drawLine(QPointF(rect.left(), ly), QPointF(rect.right(), ly))

    elif name == "Sakura":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        blush = QRadialGradient(QPointF(rect.left() + rect.width() * 0.3, rect.center().y()), rect.width() * 0.5)
        blush.setColorAt(0.0, QColor(244, 114, 182, 58))
        blush.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(blush)
        painter.drawRect(rect)

        for i in range(9):
            life = (phase * 0.9 + i * 0.111) % 1.0
            px = rect.left() + ((rect.width() * (0.1 + i * 0.1) + life * rect.width() * 0.45) % rect.width())
            py = rect.top() + life * rect.height() + 4 * math.sin(p * 2 + i)
            alpha = int(215 * math.sin(life * math.pi))
            painter.save()
            painter.translate(px, py)
            painter.rotate((phase * 360 + i * 42) % 360)
            painter.setBrush(QColor(249, 168, 212, alpha))
            painter.drawEllipse(QPointF(0, 0), 3.6, 2.0)
            painter.restore()

    elif name == "Thunder":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        cloud_x = rect.left() + rect.width() * (0.5 + 0.25 * math.sin(p * 0.7))
        storm = QRadialGradient(QPointF(cloud_x, rect.top()), rect.width() * 0.55)
        storm.setColorAt(0.0, QColor(96, 165, 250, 68))
        storm.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(storm)
        painter.drawRect(rect)

        # Crisp periodic electric lightning flash & dual-stroke arc
        cycle = (phase * 2.0) % 1.0
        if cycle < 0.24:
            flash = math.sin((cycle / 0.24) * math.pi)
            bolt_x = rect.left() + rect.width() * (0.18 if int(phase * 2.0) % 2 == 0 else 0.78)
            halo = QRadialGradient(QPointF(bolt_x, rect.center().y()), rect.width() * 0.34)
            halo.setColorAt(0.0, QColor(250, 204, 21, int(85 * flash)))
            halo.setColorAt(0.55, QColor(96, 165, 250, int(45 * flash)))
            halo.setColorAt(1.0, Qt.GlobalColor.transparent)
            painter.setBrush(halo)
            painter.drawRect(rect)
            pts = [
                QPointF(bolt_x, rect.top() + 3),
                QPointF(bolt_x - 6, rect.top() + rect.height() * 0.42),
                QPointF(bolt_x + 4, rect.top() + rect.height() * 0.50),
                QPointF(bolt_x - 5, rect.bottom() - 4),
            ]
            painter.setPen(QPen(QColor(250, 204, 21, int(90 * flash)), 4.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for k in range(len(pts) - 1):
                painter.drawLine(pts[k], pts[k + 1])
            painter.setPen(QPen(QColor(254, 240, 138, int(235 * flash)), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for k in range(len(pts) - 1):
                painter.drawLine(pts[k], pts[k + 1])

    elif name == "Galaxy":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        core = QRadialGradient(rect.center(), rect.width() * 0.45)
        core.setColorAt(0.0, QColor(192, 132, 252, 82))
        core.setColorAt(0.55, QColor(244, 114, 182, 42))
        core.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(core)
        painter.drawRect(rect)

        # Tilted cosmic orbital rings
        for ring_i, (rx_k, ry_k, tilt, col) in enumerate((
            (0.36, 0.28, -9.0 + 3.0 * math.sin(p), QColor(192, 132, 252, 58)),
            (0.28, 0.22, 11.0 - 3.0 * math.cos(p), QColor(244, 114, 182, 48)),
        )):
            painter.save()
            painter.translate(rect.center())
            painter.rotate(tilt)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(col, 1.0))
            painter.drawEllipse(QPointF(0, 0), rect.width() * rx_k, rect.height() * ry_k)
            painter.restore()

        # Orbiting cosmic dust particles around the island center
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(10):
            angle = p * (1.2 if i % 2 == 0 else -0.9) + i * (2.0 * math.pi / 10)
            rx = rect.width() * (0.20 + (i % 3) * 0.11)
            ry = rect.height() * (0.24 + (i % 2) * 0.12)
            ox = rect.center().x() + rx * math.cos(angle)
            oy = rect.center().y() + ry * math.sin(angle)
            col = QColor(216, 180, 254, 200) if i % 2 == 0 else QColor(249, 168, 212, 190)
            painter.setBrush(col)
            painter.drawEllipse(QPointF(ox, oy), 1.6, 1.6)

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
