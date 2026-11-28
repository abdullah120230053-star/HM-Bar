import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush, QColor, QConicalGradient, QLinearGradient, QPainter,
    QPainterPath, QPen, QRadialGradient, QTransform,
)

from themes import resolve_theme_name


def build_notch_path(rect: QRectF, radius: float, scoop_cap: float = 25.0) -> QPainterPath:
    """Build the edge-attached Notch Nook silhouette path for any rectangle."""
    scoop = min(radius * 1.4, scoop_cap, max(0.0, rect.height() - radius))
    path = QPainterPath()
    path.moveTo(rect.left() - scoop, rect.top())
    path.cubicTo(
        rect.left() - scoop * 0.05, rect.top(),
        rect.left(), rect.top() + scoop * 0.05,
        rect.left(), rect.top() + scoop,
    )
    path.lineTo(rect.left(), rect.bottom() - radius)
    path.quadTo(rect.left(), rect.bottom(), rect.left() + radius, rect.bottom())
    path.lineTo(rect.right() - radius, rect.bottom())
    path.quadTo(rect.right(), rect.bottom(), rect.right(), rect.bottom() - radius)
    path.lineTo(rect.right(), rect.top() + scoop)
    path.cubicTo(
        rect.right(), rect.top() + scoop * 0.05,
        rect.right() + scoop * 0.05, rect.top(),
        rect.right() + scoop, rect.top(),
    )
    path.lineTo(rect.left() - scoop, rect.top())
    path.closeSubpath()
    return path


def paint_music_effect(
    painter: QPainter,
    rect: QRectF,
    clip_path: QPainterPath,
    effect_name: str,
    phase: float,
    accent: QColor,
):
    """Render shared Glow Sweep, Fluid Blobs, or Neon Border music layers inside clip_path."""
    if effect_name not in ("Glow Sweep", "Fluid Blobs", "Neon Border"):
        return
    painter.save()
    painter.setClipPath(clip_path)
    if effect_name == "Glow Sweep":
        glow = QColor(accent)
        glow.setAlpha(76)
        gradient = QLinearGradient(0, 0, rect.width(), 0)
        gradient.setSpread(QLinearGradient.Spread.RepeatSpread)
        gradient.setColorAt(0.0, Qt.GlobalColor.transparent)
        gradient.setColorAt(0.5, glow)
        gradient.setColorAt(1.0, Qt.GlobalColor.transparent)
        brush = QBrush(gradient)
        transform = QTransform()
        transform.translate(phase * rect.width() * 2, 0)
        brush.setTransform(transform)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(brush)
        painter.drawPath(clip_path)
    elif effect_name == "Fluid Blobs":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        p = phase * 2.0 * math.pi
        glow_color = QColor(accent)
        glow_color.setAlpha(70)
        x1 = rect.left() + rect.width() * (0.22 + 0.16 * math.sin(p))
        y1 = rect.top() + rect.height() * (0.5 + 0.25 * math.cos(p))
        g1 = QRadialGradient(x1, y1, rect.width() * 0.44)
        g1.setColorAt(0, glow_color)
        g1.setColorAt(1, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(g1)
        painter.drawPath(clip_path)
        x2 = rect.left() + rect.width() * (0.78 + 0.15 * math.cos(p * 0.7))
        y2 = rect.top() + rect.height() * (0.5 + 0.25 * math.sin(p * 1.2))
        g2 = QRadialGradient(x2, y2, rect.width() * 0.35)
        g2.setColorAt(0, QColor(glow_color).lighter(125))
        g2.setColorAt(1, Qt.GlobalColor.transparent)
        painter.setBrush(g2)
        painter.drawPath(clip_path)
    elif effect_name == "Neon Border":
        conical = QConicalGradient(QPointF(rect.center()), phase * 360)
        for i, c in enumerate(("#F00", "#FF0", "#0F0", "#0FF", "#00F", "#F0F", "#F00")):
            conical.setColorAt(i / 6.0, QColor(c))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(conical), 2.2))
        painter.drawPath(clip_path)
    painter.restore()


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
    if name == "None":
        return
    painter.save()
    painter.setClipPath(clip_path)
    p = phase * 2.0 * math.pi

    if name == "Formula 1":
        # Subtle diagonal carbon-fiber micro-weave shimmer
        painter.setPen(QPen(QColor(255, 255, 255, 11), 1.0))
        step = 11.0
        shift = (phase * 32.0) % step
        x = rect.left() - rect.height() + shift
        while x < rect.right() + rect.height():
            painter.drawLine(QPointF(x, rect.bottom()), QPointF(x + rect.height() * 0.65, rect.top()))
            x += step

        # Racing crimson pit-wall halo tracking smoothly along outer flanks
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        glow_x = rect.left() + rect.width() * (0.5 + 0.36 * math.sin(p))
        track_glow = QRadialGradient(QPointF(glow_x, rect.center().y()), rect.width() * 0.46)
        track_glow.setColorAt(0.0, QColor(225, 6, 0, 74))
        track_glow.setColorAt(0.6, QColor(255, 209, 102, 20))
        track_glow.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_glow)
        painter.drawRect(rect)

        # Scrolling slanted F1 apex rumble kerbs (red & off-white) hugging bottom rail
        kerb_w = 18.0
        kerb_shift = (phase * 240.0) % (kerb_w * 2.0)
        kx = rect.left() - kerb_w * 2.0 + kerb_shift
        idx = 0
        kerb_y0 = rect.bottom() - 3.6
        kerb_y1 = rect.bottom()
        while kx < rect.right() + kerb_w * 2.0:
            col = QColor(225, 6, 0, 175) if idx % 2 == 0 else QColor(248, 250, 252, 130)
            poly = QPainterPath()
            poly.moveTo(kx + 4.0, kerb_y0)
            poly.lineTo(kx + kerb_w + 4.0, kerb_y0)
            poly.lineTo(kx + kerb_w, kerb_y1)
            poly.lineTo(kx, kerb_y1)
            poly.closeSubpath()
            painter.setBrush(col)
            painter.drawPath(poly)
            kx += kerb_w
            idx += 1

        # Compact 5-pod F1 Starting Gantry Lights along top-center-right rail
        pod_spacing = 9.0
        pod_x0 = rect.center().x() - 2.0 * pod_spacing
        pod_y = rect.top() + 6.5
        cycle = (phase * 1.35) % 1.0
        lit_count = int(cycle / 0.13) if cycle < 0.65 else (5 if cycle < 0.74 else 0)
        for pod in range(5):
            px = pod_x0 + pod * pod_spacing
            is_lit = pod < lit_count
            if is_lit:
                halo = QRadialGradient(QPointF(px, pod_y), 5.5)
                halo.setColorAt(0.0, QColor(255, 68, 58, 195))
                halo.setColorAt(1.0, Qt.GlobalColor.transparent)
                painter.setBrush(halo)
                painter.drawEllipse(QPointF(px, pod_y), 5.5, 5.5)
                painter.setBrush(QColor(255, 92, 82, 235))
            else:
                painter.setBrush(QColor(255, 255, 255, 26))
            painter.drawEllipse(QPointF(px, pod_y), 2.1, 2.1)

        # Curved aerodynamic DRS airflow ribbons framing top & lower flow channels
        aero_streams = (
            (0.16, 0.42, 2.2, 0.00, 3.0, QColor(255, 55, 45, 200)),
            (0.84, 0.36, 2.8, 0.48, -2.6, QColor(255, 209, 102, 175)),
        )
        for y_frac, w_frac, speed, offset, curve_amp, col in aero_streams:
            t = (phase * speed + offset) % 1.35 - 0.35
            sw = rect.width() * w_frac
            sx = rect.left() + t * rect.width()
            sy = rect.top() + rect.height() * y_frac
            ribbon = QPainterPath()
            ribbon.moveTo(sx, sy)
            ribbon.quadTo(sx + sw * 0.5, sy + curve_amp * math.sin(p + offset), sx + sw, sy)
            grad = QLinearGradient(sx, sy, sx + sw, sy)
            grad.setColorAt(0.0, Qt.GlobalColor.transparent)
            grad.setColorAt(0.75, col)
            grad.setColorAt(1.0, QColor(255, 255, 255, 235))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QBrush(grad), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawPath(ribbon)

    elif name == "Cyberpunk":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        cx1 = rect.left() + rect.width() * (0.5 + 0.38 * math.sin(p))
        cx2 = rect.left() + rect.width() * (0.5 - 0.38 * math.sin(p))
        for cx, col in ((cx1, QColor(0, 245, 212, 82)), (cx2, QColor(255, 42, 133, 82))):
            bloom = QRadialGradient(QPointF(cx, rect.center().y()), rect.width() * 0.44)
            bloom.setColorAt(0.0, col)
            bloom.setColorAt(1.0, Qt.GlobalColor.transparent)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bloom)
            painter.drawRect(rect)

        # Crisp twin counter-sweeping laser scanners + glowing circuit edge ticks
        scan1 = rect.left() + ((phase * 1.25) % 1.0) * rect.width()
        scan2 = rect.right() - ((phase * 0.9 + 0.3) % 1.0) * rect.width()
        for sx, c_mid, c_edge in (
            (scan1, QColor(0, 245, 212, 165), QColor(255, 42, 133, 190)),
            (scan2, QColor(255, 42, 133, 120), QColor(0, 245, 212, 145)),
        ):
            beam = QLinearGradient(sx - 22, rect.top(), sx + 4, rect.top())
            beam.setColorAt(0.0, Qt.GlobalColor.transparent)
            beam.setColorAt(0.82, c_mid)
            beam.setColorAt(1.0, c_edge)
            painter.setBrush(beam)
            painter.drawRect(QRectF(sx - 22, rect.top(), 26, rect.height()))

        tick_x = rect.left() + ((phase * 180.0) % 24.0)
        painter.setPen(QPen(QColor(0, 245, 212, 120), 1.4))
        while tick_x < rect.right():
            painter.drawLine(QPointF(tick_x, rect.bottom() - 2), QPointF(tick_x + 8, rect.bottom() - 2))
            tick_x += 24.0

    elif name == "Aurora":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        for base_x, amp_x, spd, off, col in (
            (0.28, 0.24, 1.0, 0.0, QColor(45, 212, 191, 90)),
            (0.55, 0.26, 0.8, 1.8, QColor(56, 189, 248, 82)),
            (0.76, 0.22, 1.2, 3.4, QColor(129, 140, 248, 72)),
        ):
            x = rect.left() + rect.width() * (base_x + amp_x * math.sin(p * spd + off))
            y = rect.top() + rect.height() * (0.34 + 0.16 * math.cos(p * 0.7 + off))
            curtain = QRadialGradient(QPointF(x, y), rect.width() * 0.46)
            curtain.setColorAt(0.0, col)
            curtain.setColorAt(1.0, Qt.GlobalColor.transparent)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(curtain)
            painter.drawRect(rect)

        # Flowing upper polar curtain ribbon
        ribbon = QPainterPath()
        steps = 28
        ribbon.moveTo(rect.left(), rect.top())
        for s_idx in range(steps + 1):
            t = s_idx / steps
            wx = rect.left() + t * rect.width()
            wy = rect.top() + rect.height() * (0.26 + 0.08 * math.sin(t * math.pi * 2.4 + p))
            ribbon.lineTo(wx, wy)
        ribbon.lineTo(rect.right(), rect.top())
        ribbon.closeSubpath()
        r_grad = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + rect.height() * 0.45))
        r_grad.setColorAt(0.0, QColor(45, 212, 191, 88))
        r_grad.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setBrush(r_grad)
        painter.drawPath(ribbon)

    elif name == "Solar Flare":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        corona_x = rect.left() + rect.width() * (0.5 + 0.30 * math.sin(p * 0.9))
        corona = QRadialGradient(QPointF(corona_x, rect.bottom()), rect.width() * 0.56)
        corona.setColorAt(0.0, QColor(255, 123, 0, 108))
        corona.setColorAt(0.55, QColor(255, 46, 99, 52))
        corona.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(corona)
        painter.drawRect(rect)

        for i in range(9):
            life = (phase * 1.5 + i * 0.111) % 1.0
            ex = rect.left() + rect.width() * (0.08 + 0.84 * ((i * 0.37 + 0.12) % 1.0)) + 8 * math.sin(p * 2 + i)
            ey = rect.bottom() - life * rect.height()
            alpha = int(215 * math.sin(life * math.pi))
            r = 1.4 + (i % 3) * 0.6
            painter.setBrush(QColor(255, 206, 108, alpha))
            painter.drawEllipse(QPointF(ex, ey), r, r)

    elif name == "Midnight":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        nebula = QRadialGradient(
            QPointF(rect.left() + rect.width() * (0.5 + 0.25 * math.cos(p * 0.6)), rect.center().y()),
            rect.width() * 0.52,
        )
        nebula.setColorAt(0.0, QColor(96, 165, 250, 74))
        nebula.setColorAt(0.55, QColor(167, 139, 250, 40))
        nebula.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(nebula)
        painter.drawRect(rect)

        for i in range(12):
            sx = rect.left() + ((rect.width() * (0.06 + 0.085 * i) + phase * 38) % rect.width())
            sy = rect.top() + rect.height() * (0.16 + ((i * 0.29) % 0.68))
            twinkle = 0.28 + 0.72 * abs(math.sin(p * 1.5 + i * 1.1))
            rad = 1.0 + (i % 2) * 0.65
            painter.setBrush(QColor(219, 234, 254, int(215 * twinkle)))
            painter.drawEllipse(QPointF(sx, sy), rad, rad)

        # Gentle shooting star along upper edge every cycle
        shoot = (phase * 1.2) % 1.0
        if shoot < 0.30:
            prog = shoot / 0.30
            mx = rect.left() + rect.width() * (0.18 + 0.58 * prog)
            my = rect.top() + 6.0 + 12.0 * prog
            fade = math.sin(prog * math.pi)
            mgrad = QLinearGradient(mx - 28, my - 7, mx, my)
            mgrad.setColorAt(0.0, Qt.GlobalColor.transparent)
            mgrad.setColorAt(1.0, QColor(219, 234, 254, int(210 * fade)))
            painter.setPen(QPen(QBrush(mgrad), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(mx - 28, my - 7), QPointF(mx, my))

    elif name == "Matrix":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        ambient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        ambient.setColorAt(0.0, QColor(0, 230, 118, 12))
        ambient.setColorAt(1.0, QColor(0, 230, 118, 42))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ambient)
        painter.drawRect(rect)

        cols = 16
        for i in range(cols):
            cx = rect.left() + rect.width() * ((i + 0.5) / cols)
            speed = 1.35 + (i % 3) * 0.52
            drop = ((phase * speed + i * 0.21) % 1.45) - 0.35
            head_y = rect.top() + drop * rect.height()
            tail_len = rect.height() * (0.46 + (i % 2) * 0.20)
            stream = QLinearGradient(cx, head_y - tail_len, cx, head_y)
            stream.setColorAt(0.0, Qt.GlobalColor.transparent)
            stream.setColorAt(0.76, QColor(0, 230, 118, 128))
            stream.setColorAt(1.0, QColor(185, 251, 192, 215))
            painter.setPen(QPen(QBrush(stream), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(cx, head_y - tail_len), QPointF(cx, head_y))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(220, 255, 230, 225))
            painter.drawEllipse(QPointF(cx, head_y), 1.6, 1.6)

    elif name == "Ocean Wave":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        crest_pts = []
        for idx, (amp, freq, spd, y_base, col) in enumerate((
            (7.5, 2.2, 1.2, 0.58, QColor(14, 165, 233, 86)),
            (5.5, 3.1, -1.5, 0.68, QColor(34, 211, 238, 72)),
            (4.0, 4.0, 2.0, 0.77, QColor(103, 232, 249, 54)),
        )):
            wave = QPainterPath()
            steps = 30
            wave.moveTo(rect.left(), rect.bottom())
            pts = []
            for s_idx in range(steps + 1):
                t = s_idx / steps
                wx = rect.left() + t * rect.width()
                wy = rect.top() + rect.height() * y_base + amp * math.sin(t * math.pi * freq + p * spd)
                wave.lineTo(wx, wy)
                pts.append(QPointF(wx, wy))
            if idx == 0:
                crest_pts = pts
            wave.lineTo(rect.right(), rect.bottom())
            wave.closeSubpath()
            grad = QLinearGradient(rect.left(), rect.top() + rect.height() * 0.45, rect.left(), rect.bottom())
            grad.setColorAt(0.0, col)
            grad.setColorAt(1.0, QColor(6, 78, 120, 32))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(grad)
            painter.drawPath(wave)

        if crest_pts:
            foam = QPainterPath()
            foam.moveTo(crest_pts[0])
            for pt in crest_pts[1:]:
                foam.lineTo(pt)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(186, 230, 253, 105), 1.2))
            painter.drawPath(foam)

    elif name == "Synthwave":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        sun_x = rect.center().x() + math.sin(p * 0.5) * rect.width() * 0.08
        sun_y = rect.bottom() - rect.height() * 0.22
        sun_r = rect.width() * 0.34
        sun = QRadialGradient(QPointF(sun_x, sun_y), sun_r)
        sun.setColorAt(0.0, QColor(255, 183, 3, 118))
        sun.setColorAt(0.5, QColor(255, 78, 205, 72))
        sun.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(sun)
        painter.drawRect(rect)

        # Scrolling horizontal retro perspective grid in lower band
        horizon_top = rect.top() + rect.height() * 0.62
        for i in range(4):
            prog = (phase * 1.45 + i * 0.25) % 1.0
            ly = horizon_top + (prog * prog) * (rect.bottom() - horizon_top)
            painter.setPen(QPen(QColor(255, 78, 205, int(135 * prog)), 1.05))
            painter.drawLine(QPointF(rect.left(), ly), QPointF(rect.right(), ly))

    elif name == "Sakura":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        blush = QRadialGradient(QPointF(rect.left() + rect.width() * 0.3, rect.center().y()), rect.width() * 0.52)
        blush.setColorAt(0.0, QColor(244, 114, 182, 54))
        blush.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(blush)
        painter.drawRect(rect)

        for i in range(11):
            life = (phase * 0.85 + i * 0.091) % 1.0
            px = rect.left() + ((rect.width() * (0.08 + i * 0.09) + life * rect.width() * 0.45) % rect.width())
            py = rect.top() + life * rect.height() + 4.5 * math.sin(p * 2 + i)
            alpha = int(210 * math.sin(life * math.pi))
            scale = 1.0 if i % 2 == 0 else 0.72
            painter.save()
            painter.translate(px, py)
            painter.rotate((phase * 360 + i * 42) % 360)
            painter.setBrush(QColor(249, 168, 212, alpha))
            painter.drawEllipse(QPointF(0, 0), 3.6 * scale, 2.0 * scale)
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

        # Crisp periodic electric lightning flash & branched arc along outer edge zones
        cycle = (phase * 2.0) % 1.0
        if cycle < 0.24:
            flash = math.sin((cycle / 0.24) * math.pi)
            bolt_x = rect.left() + rect.width() * (0.14 if int(phase * 2.0) % 2 == 0 else 0.84)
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

        for rx_k, ry_k, tilt, col in (
            (0.36, 0.28, -9.0 + 3.0 * math.sin(p), QColor(192, 132, 252, 56)),
            (0.28, 0.22, 11.0 - 3.0 * math.cos(p), QColor(244, 114, 182, 46)),
        ):
            painter.save()
            painter.translate(rect.center())
            painter.rotate(tilt)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(col, 1.0))
            painter.drawEllipse(QPointF(0, 0), rect.width() * rx_k, rect.height() * ry_k)
            painter.restore()

        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(12):
            angle = p * (1.2 if i % 2 == 0 else -0.9) + i * (2.0 * math.pi / 12)
            rx = rect.width() * (0.18 + (i % 3) * 0.11)
            ry = rect.height() * (0.24 + (i % 2) * 0.12)
            ox = rect.center().x() + rx * math.cos(angle)
            oy = rect.center().y() + ry * math.sin(angle)
            col = QColor(216, 180, 254, 200) if i % 2 == 0 else QColor(249, 168, 212, 190)
            painter.setBrush(col)
            painter.drawEllipse(QPointF(ox, oy), 1.6, 1.6)

    elif name == "Anime":
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        # Shinkai twilight cosmos gradient wash (crimson-rose + celestial cyan + horizon amber)
        sky_a = QRadialGradient(QPointF(rect.right() - rect.width() * 0.18, rect.top() + rect.height() * 0.18), rect.width() * 0.56)
        sky_a.setColorAt(0.0, QColor(255, 61, 127, 86))
        sky_a.setColorAt(1.0, Qt.GlobalColor.transparent)
        sky_b = QRadialGradient(QPointF(rect.left() + rect.width() * 0.22, rect.bottom()), rect.width() * 0.54)
        sky_b.setColorAt(0.0, QColor(56, 189, 248, 82))
        sky_b.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(sky_a)
        painter.drawRect(rect)
        painter.setBrush(sky_b)
        painter.drawRect(rect)

        # Iconic splitting twilight comet arc gliding across the upper sky
        ct = (phase * 1.1) % 1.25 - 0.12
        comet_x = rect.left() + ct * rect.width()
        comet_y = rect.top() + rect.height() * (0.20 + 0.08 * math.sin(ct * math.pi))
        tail_x = comet_x - rect.width() * 0.28
        tail_y = comet_y - rect.height() * 0.14
        for dy_split, col in ((-2.2, QColor(56, 189, 248, 210)), (2.4, QColor(255, 77, 109, 200))):
            comet_path = QPainterPath()
            comet_path.moveTo(tail_x, tail_y + dy_split)
            comet_path.quadTo((tail_x + comet_x) * 0.5, (tail_y + comet_y) * 0.5 + dy_split * 1.4, comet_x, comet_y)
            cgrad = QLinearGradient(tail_x, tail_y, comet_x, comet_y)
            cgrad.setColorAt(0.0, Qt.GlobalColor.transparent)
            cgrad.setColorAt(0.65, col)
            cgrad.setColorAt(1.0, QColor(255, 251, 235, 240))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QBrush(cgrad), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawPath(comet_path)

        comet_halo = QRadialGradient(QPointF(comet_x, comet_y), 11.0)
        comet_halo.setColorAt(0.0, QColor(255, 255, 255, 245))
        comet_halo.setColorAt(0.45, QColor(253, 224, 71, 150))
        comet_halo.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(comet_halo)
        painter.drawEllipse(QPointF(comet_x, comet_y), 11.0, 11.0)

        # Kinetic anime action streaks framing outer top/bottom rails
        for y_frac, w_frac, spd, off, col in (
            (0.11, 0.30, 2.7, 0.00, QColor(125, 211, 252, 195)),
            (0.18, 0.22, 3.4, 0.55, QColor(255, 255, 255, 145)),
            (0.84, 0.28, 3.0, 0.32, QColor(255, 143, 171, 185)),
            (0.91, 0.20, 2.3, 0.78, QColor(56, 189, 248, 165)),
        ):
            t = (phase * spd + off) % 1.35 - 0.35
            sw = rect.width() * w_frac
            sx = rect.left() + t * rect.width()
            sy = rect.top() + rect.height() * y_frac
            sgrad = QLinearGradient(sx, sy, sx + sw, sy)
            sgrad.setColorAt(0.0, Qt.GlobalColor.transparent)
            sgrad.setColorAt(0.76, col)
            sgrad.setColorAt(1.0, QColor(255, 255, 255, 230))
            painter.setPen(QPen(QBrush(sgrad), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(sx, sy), QPointF(sx + sw, sy))

        # Luminous four-point anime kira-kira sparkles with soft outer glow
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(9):
            life = (phase * 1.15 + i * 0.111) % 1.0
            sx = rect.left() + ((rect.width() * (0.07 + 0.105 * i) + phase * 44) % rect.width())
            sy = rect.top() + rect.height() * (0.14 + ((i * 0.31) % 0.72))
            r = 2.8 + 4.8 * abs(math.sin(p * 1.6 + i * 0.9))
            alpha = int(240 * (0.35 + 0.65 * abs(math.sin(life * math.pi))))
            col = QColor(255, 255, 255, alpha) if i % 3 == 0 else (QColor(125, 211, 252, alpha) if i % 3 == 1 else QColor(255, 158, 181, alpha))
            if r > 5.0:
                bloom = QRadialGradient(QPointF(sx, sy), r * 1.4)
                bloom.setColorAt(0.0, QColor(col.red(), col.green(), col.blue(), alpha // 3))
                bloom.setColorAt(1.0, Qt.GlobalColor.transparent)
                painter.setBrush(bloom)
                painter.drawEllipse(QPointF(sx, sy), r * 1.4, r * 1.4)
            star = QPainterPath()
            star.moveTo(sx, sy - r)
            star.quadTo(sx, sy, sx + r, sy)
            star.quadTo(sx, sy, sx, sy + r)
            star.quadTo(sx, sy, sx - r, sy)
            star.quadTo(sx, sy, sx, sy - r)
            star.closeSubpath()
            painter.setBrush(col)
            painter.drawPath(star)

    else:  # Obsidian stealth glass specular sweep
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        sweep_x = rect.left() + ((phase * 0.9) % 1.4 - 0.2) * rect.width()
        band_w = rect.width() * 0.30
        beam = QLinearGradient(sweep_x, rect.top(), sweep_x + band_w, rect.bottom())
        beam.setColorAt(0.0, Qt.GlobalColor.transparent)
        beam.setColorAt(0.5, QColor(255, 255, 255, 36))
        beam.setColorAt(1.0, Qt.GlobalColor.transparent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(beam)
        painter.drawRect(rect)

    painter.restore()
