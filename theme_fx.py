import math
from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush, QColor, QConicalGradient, QLinearGradient, QPainter,
    QPainterPath, QPen, QPixmap, QRadialGradient, QTransform,
)

from themes import THEME_PROFILES, resolve_theme_name
from character_reels import ACTION_REELS, CHARACTER_THEMES, paint_action_reel, paint_joker_deal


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

    if name in COMIC_THEMES:
        painter.setOpacity(painter.opacity() * .31)
        painter.translate(rect.center())
        scale = min(1.6, rect.height() / 42)
        painter.scale(scale, scale)
        paint_comic_motif(painter, name, phase, accent)
    elif name == "Formula 1":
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



def material(top, bottom, y0, y1):
    gradient = QLinearGradient(0, y0, 0, y1)
    gradient.setColorAt(0, QColor(top))
    gradient.setColorAt(1, QColor(bottom))
    return QBrush(gradient)


def glow_at(painter, point, radius, color):
    halo = QRadialGradient(point, radius)
    halo.setColorAt(0, QColor(color))
    halo.setColorAt(1, Qt.GlobalColor.transparent)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(halo)
    painter.drawEllipse(point, radius, radius)


CINEMATIC_THEMES = (
    "Formula 1", "Anime", "Doctor Strange", "Robin",
    "Spider-Man", "Iron Man", "Joker", "Batman",
)
SHOT_CENTERS = (.62, .45, .52, .42, .52, .48, .44, .36)


def intro_duration(name):
    if name in CHARACTER_THEMES:
        return 1750
    if name in ACTION_REELS:
        return 1720
    return 1450 if name in CINEMATIC_THEMES else 620


@lru_cache(maxsize=8)
def cinematic_shot(name):
    atlas = QPixmap(str(Path(__file__).resolve().parent / "assets" / "cinematic-themes.png"))
    if atlas.isNull():
        return None
    index = CINEMATIC_THEMES.index(name)
    x, y = index % 4, index // 4
    left, right = atlas.width() * x // 4, atlas.width() * (x + 1) // 4
    top, bottom = atlas.height() * y // 2, atlas.height() * (y + 1) // 2
    photo = atlas.copy(left, top, right - left, bottom - top)
    hero = QPixmap(photo.size())
    hero.fill(Qt.GlobalColor.transparent)
    painter = QPainter(hero)
    painter.drawPixmap(0, 0, photo)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
    fade = QLinearGradient(0, 0, photo.width(), 0)
    for at, alpha in ((0, 0), (.18, 255), (.82, 255), (1, 0)):
        fade.setColorAt(at, QColor(255, 255, 255, alpha))
    painter.fillRect(hero.rect(), fade)
    painter.end()
    return photo, hero


def paint_race_start(painter, rect, progress):
    """Starting lights black out together, followed by wet-track speed streaks."""
    h = rect.height()
    if progress < .36:
        spacing = min(15, h * .19)
        y = rect.top() + h * .17
        gantry = QRectF(rect.center().x() - spacing * 2.7, y - 6, spacing * 5.4, 12)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(13, 17, 24, 224))
        painter.drawRoundedRect(gantry, 5, 5)
        for index in range(5):
            pos = QPointF(rect.center().x() + (index - 2) * spacing, y)
            lit = (.035 + .044 * index) < progress < .31
            if lit:
                glow_at(painter, pos, spacing * .66, QColor(255, 42, 33, 180))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#fff4e5" if lit else "#46212a"))
            painter.drawEllipse(pos, 2.3, 2.3)
        return
    launch = (progress - .36) / .64
    for index in range(14):
        side = -1 if index % 2 else 1
        streak = (index * .137 + launch * (1.2 + index % 3 * .25)) % 1
        far = rect.center() + QPointF(side * rect.width() * (.09 + streak * .51),
                                      h * (.04 + streak * (.14 + .17 * (index % 3))))
        trail = QPointF(side * (7 + 24 * streak), 2 + 8 * streak)
        tint = QColor("#ff7868" if index % 5 == 0 else "#d0e6f7")
        tint.setAlpha(round(96 * math.sin(streak * math.pi) * min(1, launch * 8)))
        painter.setPen(QPen(tint, .7 + streak * 1.2))
        painter.drawLine(far, far + trail)


def paint_cinematic_intro(painter, rect, clip, name, progress, accent):
    shot = cinematic_shot(name)
    if shot is None or rect.isEmpty():
        return False
    photo, hero = shot
    focus_y = SHOT_CENTERS[CINEMATIC_THEMES.index(name)]
    fade = min(1.0, progress * 9, (1 - progress) * 4.2)
    opacity = fade * fade * (3 - 2 * fade)
    camera = 1 - (1 - progress) ** 2
    drift_x, drift_y = .08 - .11 * camera, 0.0
    if name == "Formula 1":
        release = max(0.0, (progress - .31) / .69)
        camera = min(1.9, release ** 1.28 * 1.8)
        drift_x = -.12 * release + .024 * math.sin(release * math.tau * 1.8)
        drift_y = -.12 * release
    elif name == "Anime":
        drift_x, drift_y = -.18 + camera * .28, .13 - camera * .24
    elif name == "Spider-Man":
        drift_x = .14 * math.sin((progress - .5) * math.pi)
        drift_y = -.10 * math.sin(progress * math.pi)
    elif name in ("Batman", "Robin"):
        drift_y = .15 - camera * .17
    painter.save()
    painter.setClipPath(clip)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.setOpacity(opacity)
    painter.fillPath(clip, QColor("#0a0b11"))
    if name == "Joker":
        paint_joker_deal(painter, rect, progress)
        painter.restore()
        return True

    ratio = rect.width() / rect.height()
    source_w = photo.width() * (.94 - .13 * camera)
    source_h = min(photo.height() * .86, source_w / ratio)
    source_w = source_h * ratio
    source = QRectF(0, 0, source_w, source_h)
    source.moveCenter(QPointF(photo.width() * (.49 + .02 * camera), photo.height() * focus_y))
    painter.drawPixmap(rect, photo, source)
    painter.fillPath(clip, QColor(5, 7, 14, 34 if name == "Formula 1" else 112))

    wide = max(0.0, min(1.0, (ratio - 2.3) / 1.5))
    hero_h = rect.height() * (1.11 + .07 * wide + (.18 + .31 * wide) * camera)
    hero_w = hero_h * hero.width() / hero.height()
    center = rect.center() + QPointF(rect.width() * drift_x, rect.height() * drift_y)
    target = QRectF(center.x() - hero_w / 2, center.y() - hero_h * focus_y, hero_w, hero_h)
    if name in ACTION_REELS:
        painter.fillPath(clip, QColor(4, 7, 15, 70))
        paint_action_reel(painter, rect, name, progress)
        painter.restore()
        return True
    if name != "Formula 1":
        painter.drawPixmap(target, hero, QRectF(hero.rect()))

    if name == "Formula 1":
        paint_race_start(painter, rect, progress)

    # A moving streak gives the reveal a light cue without covering the shot.
    x = rect.left() + rect.width() * progress
    glare = QLinearGradient(x - 38, 0, x + 38, 0)
    light = QColor(accent)
    light.setAlpha(78 if name == "Iron Man" else 50)
    glare.setColorAt(0, Qt.GlobalColor.transparent)
    glare.setColorAt(.5, light)
    glare.setColorAt(1, Qt.GlobalColor.transparent)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
    painter.fillRect(rect, glare)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    painter.restore()
    return True


def paint_theme_intro(painter, rect, clip, name, progress, accent):
    """A short, one-shot reveal shared by the island and the launcher."""
    if name == "None" or not 0 < progress < 1:
        return
    if name in CINEMATIC_THEMES and paint_cinematic_intro(painter, rect, clip, name, progress, accent):
        return
    painter.save()
    painter.setClipPath(clip)
    painter.fillPath(clip, QColor(9, 10, 18, round(190 * min(1, (1 - progress) * 4))))
    painter.setOpacity(min(1.0, progress * 8, (1 - progress) * 5))
    paint_theme_signature(painter, rect, clip, name, progress, accent)
    center = rect.center()
    unit = min(1.5, rect.height() / 44)
    painter.translate(center)
    painter.scale(unit, unit)
    width = rect.width() / unit
    if name == "Formula 1":
        # Stage on the starting grid, then race the silhouette through the frame.
        painter.setPen(Qt.PenStyle.NoPen)
        if progress < 0.42:
            for index in range(5):
                painter.setBrush(QColor("#ff382d") if progress > index * 0.062 else QColor("#4a191d"))
                painter.drawEllipse(QPointF((index - 2) * 15, -12), 4, 4)
        departure = max(0, (progress - .42) / .58)
        painter.translate(-width * .19 + departure ** 1.6 * width * .80, 5)
        painter.setPen(QPen(QColor("#ff7169"), 1.4))
        for y in (-10, 0, 10):
            painter.drawLine(QPointF(-26, y), QPointF(-32 - 48 * departure, y))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 145))
        painter.drawEllipse(QRectF(-31, 8, 68, 8))
        painter.rotate(-6)
        for x in (-20, 14):
            for y in (-8, 8):
                painter.setBrush(material("#5b6170", "#090a10", y - 4, y + 5))
                painter.drawRoundedRect(QRectF(x - 6, y - 4, 12, 9), 2, 2)
                painter.setBrush(QColor("#aaaeba"))
                painter.drawEllipse(QPointF(x, y), 2, 1.6)
        body = QPainterPath()
        body.moveTo(-28, -5)
        body.cubicTo(-17, -8, -15, -10, -2, -8)
        body.cubicTo(9, -7, 11, -2, 30, -2)
        body.lineTo(30, 2)
        body.cubicTo(10, 2, 8, 7, -3, 8)
        body.cubicTo(-18, 9, -22, 5, -28, 5)
        body.closeSubpath()
        painter.setBrush(material("#ff7f6a", "#700a16", -9, 9))
        painter.drawPath(body)
        painter.setBrush(material("#ff4936", "#8d142a", -11, 10))
        painter.drawRoundedRect(QRectF(-29, -10, 5, 20), 1.5, 1.5)
        painter.drawRoundedRect(QRectF(23, -10, 5, 20), 1.5, 1.5)
        painter.setBrush(QColor("#221924"))
        painter.drawEllipse(QPointF(-7, 0), 7, 4)
        painter.setBrush(material("#fff0bb", "#b4874c", -3, 3))
        painter.drawEllipse(QPointF(-7, 0), 3.2, 2.6)
        painter.setPen(QPen(QColor("#ffc9b2"), 1))
        painter.drawLine(QPointF(2, -3), QPointF(20, -1))
    elif name in COMIC_THEMES:
        paint_comic_motif(painter, name, progress, accent)
    elif name == "Anime":
        painter.rotate(-12)
        sweep = (progress - .5) * width * 1.3
        glow_at(painter, QPointF(sweep, 6), 22, "#91e9ff")
        for index in range(8):
            y = index * 3 - 4
            painter.setPen(QPen(QColor(114, 210, 255, 28 + index * 15), 1.2))
            painter.drawLine(QPointF(sweep - 100 + index * 8, y), QPointF(sweep - index * 5, 6))
        painter.setPen(QPen(QColor("#d9faff"), 1.6))
        painter.drawLine(QPointF(sweep - 66, 7), QPointF(sweep, 6))
        painter.setPen(Qt.PenStyle.NoPen)
        for x, y, size in ((sweep, 6, 13), (sweep - 28, -7, 6), (sweep + 25, -9, 8)):
            painter.setBrush(QColor("#ffe6f9"))
            star = QPainterPath()
            for i in range(8):
                angle = i * math.pi / 4
                r = size if i % 2 == 0 else size * .24
                pt = QPointF(x + math.cos(angle) * r, y + math.sin(angle) * r)
                (star.moveTo if i == 0 else star.lineTo)(pt)
            star.closeSubpath()
            painter.drawPath(star)
    else:
        # The theme's own visual signature leads the reveal; its icon identifies the theme.
        import qtawesome as qta
        icon = qta.icon(THEME_PROFILES[name]["icon"], color=accent.name()).pixmap(26, 26)
        painter.drawPixmap(QPointF(-13, -13 + (1 - progress) * 8), icon)
    painter.restore()



COMIC_THEMES = frozenset(("Doctor Strange", "Robin", "Spider-Man", "Iron Man", "Joker", "Batman"))


def paint_comic_motif(painter, name, phase, accent):
    secondary = QColor(THEME_PROFILES[name]["secondary"])
    wave = math.sin(phase * math.tau)
    painter.setPen(QPen(accent, 1.3))
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if name == "Doctor Strange":
        for index, x in enumerate((-55, -17, 21)):
            painter.save()
            painter.translate(x + wave * 9, 0)
            painter.shear(-.2, 0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#4b2031"))
            painter.drawRoundedRect(QRectF(2, -10, 34, 26), 2, 2)
            painter.setPen(QPen(QColor("#fff3e1"), 1.2))
            painter.setBrush(material("#ffe5a1" if index == 1 else "#ffadb7",
                                      "#b95a36" if index == 1 else "#a7193a", -13, 13))
            painter.drawRoundedRect(QRectF(0, -13, 33, 26), 2, 2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#411021"))
            for col in range(4):
                for row in range(3):
                    painter.drawEllipse(QPointF(5 + col * 7, -8 + row * 8), 1.6, 1.6)
            painter.restore()
    elif name in ("Robin", "Batman"):
        dark = QColor("#111a2a" if name == "Robin" else "#14161c")
        glow_at(painter, QPointF(-46, -10), 22, "#769aba" if name == "Robin" else "#9c7b40")
        for depth, spacing in ((0, 15), (1, 12)):
            for index, x in enumerate(range(-85, 87, spacing)):
                x += wave * (2 if depth else 8)
                height = 6 + (index * 7 % 17) + (3 if depth else 0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(material("#354d66" if depth else "#28384c", "#111825", 17-height, 17))
                painter.drawRect(QRectF(x, 17-height, spacing-2, height))
                painter.setBrush(QColor("#090e19"))
                painter.drawRect(QRectF(x+spacing-5, 17-height, 3, height))
                if depth:
                    painter.setBrush(secondary)
                    for y in range(round(21-height), 15, 5):
                        if (index+y) % 4:
                            painter.drawRect(QRectF(x+2, y, 2, 1.4))
        beam = QPainterPath()
        beam.moveTo(0, 13)
        beam.lineTo(wave * 45 - 17, -20)
        beam.lineTo(wave * 45 + 17, -20)
        beam.closeSubpath()
        glow = QColor(accent)
        glow.setAlpha(113)
        light = QLinearGradient(0, 13, wave * 45, -20)
        light.setColorAt(0, glow)
        glow.setAlpha(22)
        light.setColorAt(1, glow)
        painter.fillPath(beam, QBrush(light))
        painter.setBrush(secondary)
        if name == "Batman":
            painter.drawEllipse(QPointF(-46, -9), 8, 8)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(dark)
            painter.drawEllipse(QPointF(-42, -12), 7, 7)
        else:
            painter.drawRoundedRect(QRectF(wave * 45 - 12, -18, 24, 6), 3, 3)
    elif name == "Spider-Man":
        pivot = QPointF(-15, -28)
        target = QPointF(wave * 49, 7)
        painter.setPen(QPen(secondary, 1.2))
        for x in range(-64, 66, 16):
            painter.drawLine(pivot, QPointF(x, 18))
        for radius in (18, 31, 45):
            painter.drawArc(QRectF(pivot.x()-radius, pivot.y()-radius, radius*2, radius*2), 195*16, 145*16)
        painter.setPen(QPen(QColor("#f2f6ff"), 1.6))
        painter.drawLine(pivot, target)
        painter.setPen(Qt.PenStyle.NoPen)
        glow_at(painter, target, 18, QColor(90, 151, 255, 115))
        painter.setBrush(material("#ff9a98", "#7f101f", target.y()-10, target.y()+11))
        painter.drawEllipse(target, 9, 11)
        painter.setPen(QPen(QColor("#44121e"), 0.8))
        painter.drawArc(QRectF(target.x()-7,target.y()-8,14,15),20*16,130*16)
        painter.drawLine(target + QPointF(0,-10),target + QPointF(0,10))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#f1f5ff"))
        painter.drawEllipse(target + QPointF(-3.7, 0), 2, 3)
        painter.drawEllipse(target + QPointF(3.7, 0), 2, 3)
    elif name == "Iron Man":
        glow_at(painter, QPointF(0,0), 26, QColor("#64ceff"))
        painter.setBrush(material("#9c7d5a", "#25212d", -20, 20))
        painter.setPen(QPen(QColor("#40221f"), 1.4))
        painter.drawEllipse(QPointF(0,0), 19, 18)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for index, radius in enumerate((8, 13, 18)):
            painter.setPen(QPen(secondary if index % 2 else QColor("#baf5ff"), 2))
            painter.drawArc(QRectF(-radius,-radius,radius*2,radius*2), round(phase*5760)+index*1100, 4000)
        core = QPainterPath()
        core.moveTo(0,-6)
        core.lineTo(6,4)
        core.lineTo(-6,4)
        core.closeSubpath()
        painter.fillPath(core,QColor("#e1faff"))
        painter.setPen(QPen(accent, 1.7))
        for side in (-1,1):
            painter.drawLine(QPointF(side*23,0),QPointF(side*(40+wave*12),0))
    else:
        for index in range(3):
            painter.save()
            painter.translate((index-1)*31 + wave*9, wave*(index-1)*5)
            painter.rotate((index-1)*23 + wave*31)
            painter.setPen(QPen(accent, 1.5))
            painter.scale(max(.35, abs(math.cos(phase * math.pi + index * .28))), 1)
            painter.setBrush(QColor("#150f22"))
            painter.drawRoundedRect(QRectF(-8,-12,21,28),3,3)
            painter.setBrush(material("#f1d9ff", "#69329c", -14, 14))
            painter.drawRoundedRect(QRectF(-10,-14,20,28),3,3)
            painter.rotate(45)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(secondary)
            painter.drawRect(QRectF(-4,-4,8,8))
            painter.restore()
