"""Cinematic 3D perspective character, Anime sakuga, and Formula 1 reels for HM-Bar."""

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
    QTransform,
)


CHARACTER_THEMES = ("Spider-Man", "Joker", "Batman", "Robin", "Doctor Strange", "Iron Man")
ACTION_REELS = ("Spider-Man", "Batman", "Robin", "Iron Man", "Doctor Strange", "Anime", "Formula 1")


@lru_cache(maxsize=6)
def character_texture(name):
    path = Path(__file__).resolve().parent / "assets" / "character-reels.png"
    atlas = QPixmap(str(path))
    if atlas.isNull():
        return QPixmap()
    index = CHARACTER_THEMES.index(name)
    w, h = atlas.width() // 3, atlas.height() // 2
    left, top = index % 3 * w, index // 3 * h
    with Image.open(path) as image:
        alpha = image.crop((left, top, left + w, top + h)).getchannel("A")
        bounds = alpha.point(lambda value: 255 if value >= 24 else 0).getbbox()
    if bounds is None:
        return QPixmap()
    x0, y0, x1, y1 = bounds
    return atlas.copy(left + x0, top + y0, x1 - x0, y1 - y0)


@lru_cache(maxsize=1)
def batman_texture():
    path = Path(__file__).resolve().parent / "assets" / "portraits" / "character-action-sheet.png"
    atlas = QPixmap(str(path))
    return character_texture("Batman") if atlas.isNull() else atlas.copy(1010, 106, 526, 374)


@lru_cache(maxsize=7)
def portrait_texture(stem):
    path = Path(__file__).resolve().parent / "assets" / "portraits" / f"{stem}.png"
    return QPixmap(str(path))


def ease(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def ease_out_expo(value):
    value = max(0.0, min(1.0, value))
    return 1.0 if value >= 1.0 else 1.0 - (2.0 ** (-10.0 * value))


def project_3d(x, y, z, center, size, yaw, pitch, roll, focal=2.5):
    """Project a 3D point (x, y, z) through yaw/pitch/roll into 2D perspective space."""
    ry, rp, rr = math.radians(yaw), math.radians(pitch), math.radians(roll)
    sy, cy = math.sin(ry), math.cos(ry)
    sp, cp = math.sin(rp), math.cos(rp)
    sr, cr = math.sin(rr), math.cos(rr)
    x1, z1 = x * cy + z * sy, z * cy - x * sy
    y2, z2 = y * cp - z1 * sp, y * sp + z1 * cp
    denom = max(0.35, focal - z2)
    persp = focal / denom
    return center + QPointF(
        (x1 * cr - y2 * sr) * size * persp,
        (x1 * sr + y2 * cr) * size * persp,
    ), persp


def project_quad(center, size, yaw, roll, aspect=1.0, pitch=0.0):
    quad = []
    for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
        pt, _ = project_3d(x * aspect, y, 0.0, center, size, yaw, pitch, roll, focal=2.6)
        quad.append(pt)
    return QPolygonF(quad)


def fit_character_quad(rect, center, size, yaw, roll, aspect, pitch=0.0):
    inset_x, inset_y = min(rect.height() * 0.34, rect.width() * 0.11), rect.height() * 0.06
    safe = rect.adjusted(inset_x, inset_y, -inset_x, -inset_y)
    quad = project_quad(center, size, yaw, roll, aspect, pitch=pitch)
    bounds = quad.boundingRect()
    if bounds.width() <= 0 or bounds.height() <= 0:
        return quad
    scale = min(1.0, safe.width() / bounds.width(), safe.height() / bounds.height())
    if scale < 1:
        quad = QPolygonF([center + (point - center) * scale for point in quad])
        bounds = quad.boundingRect()
    dx = max(safe.left() - bounds.left(), min(0.0, safe.right() - bounds.right()))
    dy = max(safe.top() - bounds.top(), min(0.0, safe.bottom() - bounds.bottom()))
    return quad.translated(dx, dy)


def aura(painter, at, width, color, alpha):
    if width <= 0 or alpha <= 0:
        return
    light = QColor(color)
    light.setAlpha(max(0, min(255, round(alpha))))
    fill = QRadialGradient(at, width)
    fill.setColorAt(0, light)
    fill.setColorAt(1, Qt.GlobalColor.transparent)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill)
    painter.drawEllipse(at, width, width)


def draw_3d_ring(painter, center, radius, yaw, pitch, roll, color, width=1.6, segments=32, arc_frac=1.0, spin=0.0):
    """Draw a true 3D-tilted glowing ring or arc in perspective space."""
    pts = []
    count = max(8, int(segments * arc_frac))
    for i in range(count + 1):
        ang = spin + (i / segments) * math.tau
        pt, _ = project_3d(math.cos(ang), math.sin(ang), 0.0, center, radius, yaw, pitch, roll, focal=2.8)
        pts.append(pt)
    if len(pts) < 2:
        return
    path = QPainterPath(pts[0])
    for pt in pts[1:]:
        path.lineTo(pt)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawPath(path)


def draw_3d_petal(painter, center, size, yaw, pitch, roll, color):
    """Draw a true 3D-projected tumbling sakura/energy petal polygon."""
    shape = (
        (0.0, -0.58, 0.0),
        (0.36, -0.18, 0.08),
        (0.24, 0.42, 0.0),
        (0.0, 0.56, -0.06),
        (-0.24, 0.42, 0.0),
        (-0.36, -0.18, 0.08),
    )
    poly = QPolygonF([project_3d(x, y, z, center, size, yaw, pitch, roll, focal=2.4)[0] for x, y, z in shape])
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    painter.drawPolygon(poly)


def draw_3d_star_sparkle(painter, center, r, color, alpha=235):
    col = QColor(color)
    col.setAlpha(max(0, min(255, round(alpha))))
    if r > 4.5:
        aura(painter, center, r * 1.6, col, alpha * 0.35)
    star = QPainterPath()
    star.moveTo(center.x(), center.y() - r)
    star.quadTo(center.x(), center.y(), center.x() + r, center.y())
    star.quadTo(center.x(), center.y(), center.x(), center.y() + r)
    star.quadTo(center.x(), center.y(), center.x() - r, center.y())
    star.quadTo(center.x(), center.y(), center.x(), center.y() - r)
    star.closeSubpath()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(col)
    painter.drawPath(star)


def draw_card(painter, center, size, yaw, pitch, roll, index):
    """Project a thin 3D playing card from three axes and shade the visible face."""
    yaw_r, pitch_r, roll_r = map(math.radians, (yaw, pitch, roll))
    sy, cy = math.sin(yaw_r), math.cos(yaw_r)
    sx, cx = math.sin(pitch_r), math.cos(pitch_r)
    sr, cr = math.sin(roll_r), math.cos(roll_r)

    def project(x, y, z):
        x, z = x * cy + z * sy, z * cy - x * sy
        y, z = y * cx - z * sx, y * sx + z * cx
        perspective = 2.4 / max(0.4, 2.4 - z)
        return center + QPointF(
            (x * cr - y * sr) * size * perspective,
            (x * sr + y * cr) * size * perspective,
        )

    corners = [(-0.35, -0.5), (0.35, -0.5), (0.35, 0.5), (-0.35, 0.5)]
    front = [project(x, y, 0.018) for x, y in corners]
    back = [project(x, y, -0.018) for x, y in corners]
    face = front if cy * cx > 0 else back
    under = back if face is front else front
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#8a725d"))
    for i in range(4):
        j = (i + 1) % 4
        painter.drawPolygon(QPolygonF([face[i], face[j], under[j], under[i]]))

    flash = abs(cy * cx)
    light = QLinearGradient(face[0], face[2])
    light.setColorAt(0, QColor("#f5e8d8" if face is front else "#482462"))
    light.setColorAt(0.42, QColor("#fff8e9" if face is front else "#8154a2").lighter(round(100 + flash * 26)))
    light.setColorAt(1, QColor("#b39a88" if face is front else "#2c153e"))
    painter.setBrush(light)
    painter.setPen(QPen(QColor("#e5d5c5"), max(0.6, size * 0.014)))
    painter.drawPolygon(QPolygonF(face))
    z = 0.022 if face is front else -0.022
    ink = QColor(("#8c2443" if index % 2 else "#301e34") if face is front else "#d2a9e9")
    painter.setPen(QPen(ink, max(0.5, size * 0.011)))
    if face is front:
        painter.setBrush(ink)
        for x, y, radius in ((0, 0, 0.19), (-0.21, -0.34, 0.076), (0.21, 0.34, 0.076)):
            points = [
                project(x, y - radius, z),
                project(x + radius * 0.67, y, z),
                project(x, y + radius, z),
                project(x - radius * 0.67, y, z),
            ]
            painter.drawPolygon(QPolygonF(points))
    else:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolygon(QPolygonF([project(x * 0.74, y * 0.77, z) for x, y in corners]))
        for y in (-0.24, 0, 0.24):
            painter.drawPolygon(
                QPolygonF(
                    [
                        project(0, y - 0.086, z),
                        project(0.10, y, z),
                        project(0, y + 0.086, z),
                        project(-0.10, y, z),
                    ]
                )
            )


def draw_3d_birdarang(painter, center, size, yaw, pitch, roll, color_main, color_edge):
    """Draw a sleek 3D-spinning metallic Robin birdarang blade."""
    wing = (
        (0.0, -0.22, 0.0),
        (0.58, -0.44, 0.04),
        (0.42, 0.05, 0.0),
        (0.16, 0.28, -0.03),
        (0.0, 0.14, 0.0),
        (-0.16, 0.28, -0.03),
        (-0.42, 0.05, 0.0),
        (-0.58, -0.44, 0.04),
    )
    poly = QPolygonF([project_3d(x, y, z, center, size, yaw, pitch, roll, focal=2.4)[0] for x, y, z in wing])
    painter.setBrush(color_main)
    painter.setPen(QPen(color_edge, max(0.8, size * 0.035)))
    painter.drawPolygon(poly)


def draw_subject(painter, rect, texture, x, y, scale, yaw, roll, pitch=0.0, ghost_tint=None, ghost_offset=QPointF(0, 0)):
    """Place a real character cutout in 3D perspective and optionally cast a chromatic motion echo."""
    if texture.isNull():
        return QTransform()
    center = QPointF(rect.left() + x * rect.width(), rect.top() + y * rect.height())
    quad = fit_character_quad(rect, center, rect.height() * scale, yaw, roll, texture.width() / texture.height(), pitch=pitch)
    source = QPolygonF(list(QPolygonF(QRectF(texture.rect())))[:4])
    transform = QTransform()
    if QTransform.quadToQuad(source, quad, transform):
        if ghost_tint is not None and not ghost_offset.isNull():
            painter.save()
            painter.setOpacity(painter.opacity() * 0.32)
            painter.translate(ghost_offset)
            painter.setWorldTransform(transform, True)
            painter.drawPixmap(0, 0, texture)
            painter.restore()
        painter.save()
        painter.setWorldTransform(transform, True)
        painter.drawPixmap(0, 0, texture)
        painter.restore()
    return transform


def paint_closeup(painter, rect, key, focus_x, focus_y, size, anchor, opacity=1.0, width_ratio=2.8):
    photo = portrait_texture(key)
    if photo.isNull() or opacity <= 0:
        return None
    width = min(rect.width() * 0.77, rect.height() * width_ratio)
    shot = QRectF(rect.left() + anchor * rect.width() - width / 2, rect.top(), width, rect.height())
    scale = min(photo.width() / max(1.0, width), photo.height() / max(1.0, rect.height())) * size
    crop = QRectF(0, 0, width * scale, rect.height() * scale)
    crop.moveCenter(QPointF(photo.width() * focus_x, photo.height() * focus_y))
    crop.moveLeft(max(0.0, min(photo.width() - crop.width(), crop.left())))
    crop.moveTop(max(0.0, min(photo.height() - crop.height(), crop.top())))
    layer = QPixmap(max(1, round(width)), max(1, round(rect.height())))
    layer.fill(Qt.GlobalColor.transparent)
    blend = QPainter(layer)
    blend.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    blend.drawPixmap(QRectF(layer.rect()), photo, crop)
    blend.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
    edge = QLinearGradient(0, 0, layer.width(), 0)
    for offset, alpha in ((0, 0), (0.13, 95), (0.29, 255), (0.73, 255), (0.88, 95), (1, 0)):
        edge.setColorAt(offset, QColor(255, 255, 255, alpha))
    blend.fillRect(layer.rect(), edge)
    blend.end()
    painter.save()
    painter.setOpacity(painter.opacity() * opacity)
    painter.drawPixmap(shot, layer, QRectF(layer.rect()))
    painter.restore()
    mapping = QTransform()
    mapping.translate(shot.left(), shot.top())
    mapping.scale(shot.width() / max(1.0, crop.width()), shot.height() / max(1.0, crop.height()))
    mapping.translate(-crop.left(), -crop.top())
    mapping.scale(photo.width(), photo.height())
    return mapping


def paint_joker_throw(painter, rect, unit, phase):
    origin = rect.center() + QPointF(-unit * 0.36, unit * 0.10)
    cards = []
    for index in range(6):
        t = (phase - 0.12 - 0.062 * index) / 0.64
        if 0 < t < 1:
            cards.append((t, index))
    for t, index in sorted(cards):
        angle = (index - 2.5) * 0.11
        travel = t * (1.42 + 0.30 * t)
        sweep = min(unit * 1.48, rect.width() * 0.34)
        point = origin + QPointF(
            -sweep * travel / 1.48,
            unit * (-0.28 * math.sin(t * math.pi) + angle * travel),
        )
        # Dramatic 1/z camera-rush scaling as cards slice toward the viewer
        size = unit * (0.14 + 0.50 * (t ** 1.75))
        opacity = min(1.0, t * 14, (1 - t) * 4.8)
        yaw, pitch, roll = 35 + 540 * t + 21 * index, -24 + 115 * t, -18 + 150 * t + 23 * index
        painter.save()
        painter.setOpacity(painter.opacity() * opacity)
        painter.save()
        painter.setOpacity(painter.opacity() * 0.22)
        draw_card(painter, point + QPointF(unit * 0.07, unit * 0.015), size * 0.92, yaw - 18, pitch, roll - 9, index)
        painter.restore()
        draw_card(painter, point, size, yaw, pitch, roll, index)
        painter.restore()


def paint_joker_deal(painter, rect, phase):
    unit = min(rect.height(), rect.width() * 0.44)
    center = rect.center()
    # Swirling toxic-green & royal-purple volumetric smoke clouds
    swirl = math.sin(phase * math.tau)
    aura(painter, center + QPointF(-unit * (0.68 + 0.12 * swirl), 0), unit * 1.25, "#9333ea", 132)
    aura(painter, center + QPointF(unit * (0.78 - 0.10 * swirl), unit * 0.10), unit * 1.15, "#22c55e", 112)

    reveal = ease((phase - 0.26) / 0.22)
    if reveal > 0.05:
        painter.save()
        painter.setOpacity(painter.opacity() * reveal)
        joker_tex = character_texture("Joker")
        draw_subject(
            painter,
            rect,
            joker_tex,
            0.54 - 0.04 * ease(phase),
            0.52,
            0.94 + 0.18 * ease(phase),
            -22 + 28 * ease(phase),
            -6 + 8 * math.sin(phase * math.pi),
            pitch=8 - 10 * ease(phase),
            ghost_tint="#22c55e",
            ghost_offset=QPointF(5 * (1 - reveal), -2),
        )
        painter.restore()

    if phase < 0.56:
        for index in (0, 4, 1, 3, 2):
            t = ease((phase - 0.04 - abs(index - 2) * 0.022) / 0.29)
            spread = index - 2
            point = center + QPointF(
                unit * (spread * (0.12 + 0.40 * t) - 0.24 * t),
                unit * (-0.14 + spread * spread * 0.045 * t),
            )
            opacity = ease((phase - 0.03) / 0.08) * (1 - ease((phase - 0.34) / 0.22))
            painter.save()
            painter.setOpacity(painter.opacity() * opacity)
            draw_card(
                painter,
                point,
                unit * (0.42 + 0.36 * t),
                155 - 175 * t + spread * 12,
                32 - 24 * t,
                spread * (7 + 8 * t),
                index,
            )
            painter.restore()
    if phase > 0.28:
        paint_joker_throw(painter, rect, unit, phase - 0.12)


def paint_spider_reel(painter, rect, t):
    h = rect.height()
    if t < 0.30:
        push = ease_out_expo(t / 0.30)
        paint_closeup(painter, rect, "spider-man", 0.515, 0.25, 0.68 - 0.16 * push, 0.44 + 0.10 * push)
        # Spider-Sense electric tingling arcs radiating around mask
        sense_alpha = round(210 * math.sin((t / 0.30) * math.pi))
        painter.setPen(QPen(QColor(255, 72, 92, sense_alpha), 1.6))
        for side in (-1, 1):
            for ring in range(3):
                ox = rect.center().x() + side * (rect.width() * 0.14 + ring * 11)
                oy = rect.top() + h * (0.28 + ring * 0.16)
                zig = QPainterPath(QPointF(ox, oy))
                zig.lineTo(ox + side * 9, oy - 5)
                zig.lineTo(ox + side * 4, oy + 4)
                zig.lineTo(ox + side * 14, oy - 2)
                painter.drawPath(zig)
        return

    swing = (t - 0.30) / 0.70
    travel = ease(swing)
    # 3D perspective city speed lines rushing behind the swing
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
    for i in range(14):
        streak_t = (swing * 1.7 + i * 0.137) % 1.0
        sy = rect.top() + h * (0.10 + (i * 0.23) % 0.80)
        sx = rect.left() + (1.0 - streak_t) * rect.width()
        sw = 18 + 42 * (1.0 - abs(0.5 - streak_t))
        col = QColor(56, 189, 248, round(95 * math.sin(streak_t * math.pi))) if i % 2 else QColor(244, 63, 94, round(105 * math.sin(streak_t * math.pi)))
        painter.setPen(QPen(col, 1.3))
        painter.drawLine(QPointF(sx, sy), QPointF(sx + sw, sy - 4))
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    texture = character_texture("Spider-Man")
    vel = math.sin(math.pi * swing)
    motion = (
        0.82 - 0.64 * travel,
        0.26 + 0.34 * vel,
        0.90 + 0.42 * vel,
        -36 + 56 * travel,
        32 - 64 * travel,
    )
    # Spider-Verse chromatic echo offset at peak swing velocity
    transform = draw_subject(
        painter,
        rect,
        texture,
        *motion,
        pitch=-12 + 22 * travel,
        ghost_tint="#38bdf8",
        ghost_offset=QPointF(9 * vel, -3 * vel),
    )
    hand = transform.map(QPointF(texture.width() * 0.67, texture.height() * 0.05))
    anchor = QPointF(rect.left() + rect.width() * (0.90 - 0.12 * travel), rect.top() - 2)
    line = QPainterPath(anchor)
    line.quadTo((anchor + hand) * 0.5 + QPointF(0, -h * 0.14 * (1 - travel)), hand)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for width, alpha in ((4.2, 65), (1.3, 245)):
        painter.setPen(QPen(QColor(224, 242, 254, alpha), width))
        painter.drawPath(line)
    for index in range(7):
        phase = (swing * 1.3 + index / 7) % 1
        point = line.pointAtPercent(phase)
        aura(painter, point, 3.2, "#bae6fd", round(140 * math.sin(phase * math.pi)))


def _draw_lightning_arc(painter, start: QPointF, end: QPointF, seed: int, phase: float, alpha: int, width: float = 1.6):
    """Draw a jagged electric-cyan lightning bolt between two points."""
    path = QPainterPath(start)
    steps = 6
    dx, dy = end.x() - start.x(), end.y() - start.y()
    nx, ny = -dy, dx
    norm = max(1.0, math.hypot(nx, ny))
    nx, ny = nx / norm, ny / norm
    for i in range(1, steps):
        u = i / steps
        jitter = math.sin(phase * 28.0 + seed * 3.7 + i * 2.1) * (norm * 0.14) * math.sin(u * math.pi)
        path.lineTo(start.x() + dx * u + nx * jitter, start.y() + dy * u + ny * jitter)
    path.lineTo(end)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QColor(0, 229, 255, round(alpha * 0.45)), width * 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawPath(path)
    painter.setPen(QPen(QColor(224, 248, 255, alpha), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawPath(path)


def paint_batman_reel(painter, rect, t):
    """3D Electric-Cyan Bat Emblem reveal with converging lightning, 3D emblem push-in & wingtip arcs."""
    w, h = rect.width(), rect.height()
    center = rect.center()

    # Deep starry midnight nebula + pulsing cyan eclipse glow
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
    pulse = 0.72 + 0.28 * math.sin(t * math.tau * 2.0)
    aura(painter, center, h * (0.95 + 0.35 * ease(t)), "#00c8ff", round(135 * pulse))
    aura(painter, center, h * 0.46, "#e0f7ff", round(165 * min(1.0, t * 3.5)))
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    if t < 0.24:
        charge = ease(t / 0.24)
        # Converging electric-cyan lightning bolts striking the center eclipse
        for i in range(6):
            ang = (i / 6.0) * math.tau + t * 2.2
            outer = center + QPointF(math.cos(ang) * w * 0.46, math.sin(ang) * h * 0.62)
            mid = center + (outer - center) * (1.0 - 0.75 * charge)
            _draw_lightning_arc(painter, outer, mid, i + 1, t, round(235 * charge), width=1.4)
        if t > 0.18:
            flash = math.sin(((t - 0.18) / 0.06) * math.pi)
            painter.fillRect(rect, QColor(180, 240, 255, round(105 * flash)))
        return

    # 3D perspective zoom-in & subtle 3D yaw/pitch settle of the user's backlit electric Bat Emblem
    reveal = ease_out_expo((t - 0.24) / 0.68)
    emblem = portrait_texture("batman")
    if not emblem.isNull():
        ew, eh = emblem.width(), emblem.height()
        raw = emblem.copy(int(ew * 0.04), int(eh * 0.12), int(ew * 0.92), int(eh * 0.76))
        # Feather all 4 borders softly so the starry Bat emblem blends seamlessly with zero rectangular edge
        feathered = QPixmap(raw.size())
        feathered.fill(Qt.GlobalColor.transparent)
        fb = QPainter(feathered)
        fb.drawPixmap(0, 0, raw)
        fb.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        rad_mask = QRadialGradient(QPointF(raw.width() * 0.5, raw.height() * 0.5), max(raw.width(), raw.height()) * 0.52)
        rad_mask.setColorAt(0.0, QColor(255, 255, 255, 255))
        rad_mask.setColorAt(0.68, QColor(255, 255, 255, 245))
        rad_mask.setColorAt(1.0, QColor(255, 255, 255, 0))
        fb.fillRect(feathered.rect(), rad_mask)
        fb.end()
        draw_subject(
            painter,
            rect,
            feathered,
            0.50,
            0.51,
            0.84 + 0.36 * reveal,
            -26 + 26 * reveal,
            -5 + 5 * reveal,
            pitch=16 - 16 * reveal,
            ghost_tint="#00e5ff",
            ghost_offset=QPointF(6 * (1 - reveal), 0),
        )

    # Live crackling electric-cyan lightning arcs snapping off the Bat wingtips & core
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
    arc_alpha = round(220 * (0.45 + 0.55 * abs(math.sin(t * math.tau * 3.0))))
    for side in (-1, 1):
        tip = center + QPointF(side * w * 0.30 * (0.85 + 0.15 * reveal), -h * 0.14)
        core_pt = center + QPointF(side * w * 0.07, -h * 0.05)
        _draw_lightning_arc(painter, core_pt, tip, 10 + side, t, arc_alpha, width=1.25)
        lower_tip = center + QPointF(side * w * 0.16, h * 0.28)
        _draw_lightning_arc(painter, center + QPointF(0, h * 0.24), lower_tip, 20 + side, t, round(arc_alpha * 0.8), width=1.0)
    # Floating starry cyan dust particles
    for i in range(18):
        drift = (t * 0.7 + i * 0.137) % 1.0
        sx = rect.left() + ((i * 0.293 + drift * 0.08) % 1.0) * w
        sy = rect.top() + ((i * 0.419) % 1.0) * h
        twinkle = abs(math.sin(t * math.tau * 2.0 + i))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(186, 240, 255, round(170 * twinkle)))
        painter.drawEllipse(QPointF(sx, sy), 1.3, 1.3)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)


def paint_robin_reel(painter, rect, t):
    h = rect.height()
    background = QLinearGradient(rect.topLeft(), rect.bottomRight())
    background.setColorAt(0, QColor("#0d0b22"))
    background.setColorAt(0.55, QColor("#391038"))
    background.setColorAt(1, QColor("#121a28"))
    painter.fillRect(rect, background)

    if t < 0.28:
        push = ease(t / 0.28)
        paint_closeup(painter, rect, "robin", 0.64, 0.34, 0.58 - 0.12 * push, 0.44 + 0.08 * push)
    else:
        vault = ease_out_expo((t - 0.28) / 0.58)
        draw_subject(
            painter,
            rect,
            character_texture("Robin"),
            0.74 - 0.24 * vault,
            0.54 - 0.08 * math.sin(vault * math.pi),
            0.78 + 0.34 * vault,
            -38 + 42 * vault,
            18 - 22 * vault,
            pitch=-10 + 12 * vault,
            ghost_tint="#22c55e",
            ghost_offset=QPointF(7 * (1 - vault), 2),
        )
        # 3D spinning metallic Birdarangs flying past camera with emerald/gold trails
        for b in range(3):
            bt = (t - 0.28 - b * 0.11) / 0.55
            if 0 < bt < 1:
                bx = rect.left() + rect.width() * (0.18 + 0.72 * bt)
                by = rect.top() + h * (0.76 - 0.52 * bt + 0.12 * math.sin(bt * math.pi + b))
                bs = h * (0.16 + 0.34 * (bt ** 1.4))
                trail = QLinearGradient(bx - 42, by + 18, bx, by)
                trail.setColorAt(0, Qt.GlobalColor.transparent)
                trail.setColorAt(1, QColor(52, 211, 153, round(190 * math.sin(bt * math.pi))))
                painter.setPen(QPen(QBrush(trail), 2.2))
                painter.drawLine(QPointF(bx - 42, by + 18), QPointF(bx, by))
                draw_3d_birdarang(
                    painter,
                    QPointF(bx, by),
                    bs,
                    yaw=bt * 620 + b * 45,
                    pitch=24 * math.sin(bt * math.pi),
                    roll=bt * 420,
                    color_main=QColor("#10b981"),
                    color_edge=QColor("#fde047"),
                )
        for index in range(14):
            drift = (index * 0.187 + t * 0.58) % 1
            at = rect.topLeft() + QPointF(drift * rect.width(), h * (0.89 - 0.39 * drift))
            if abs(drift - 0.5) > 0.22:
                aura(painter, at, h * (0.025 + 0.012 * (index % 3)), "#fbbf24" if index % 2 else "#34d399", 150)


def paint_iron_man_reel(painter, rect, t):
    height = rect.height()
    charge = ease(t / 0.36)
    at = QPointF(rect.left() + rect.width() * 0.34, rect.center().y())

    if t < 0.36:
        aura(painter, at, height * (0.30 + 0.48 * charge), "#38bdf8", round(110 + 135 * charge))
        # True 3D multi-axis J.A.R.V.I.S. holographic gyroscopic HUD rings
        for idx, (yaw, pitch, rad_k, col) in enumerate((
            (42 + 180 * t, 28, 0.22, QColor(0, 229, 255, 220)),
            (-58 - 220 * t, -34, 0.31, QColor(125, 211, 252, 185)),
            (18 + 260 * t, 64, 0.40, QColor(251, 191, 36, 155)),
        )):
            draw_3d_ring(painter, at, height * rad_k * (0.72 + 0.35 * charge), yaw, pitch, t * 140, col, width=1.6, arc_frac=0.78)
        aura(painter, at, height * 0.16, "#e0f2fe", round(240 * charge))
    else:
        approach = ease_out_expo((t - 0.36) / 0.56)
        tex = character_texture("Iron Man")
        transform = draw_subject(
            painter,
            rect,
            tex,
            0.54 - 0.05 * approach,
            0.54 - 0.04 * approach,
            0.84 + 0.30 * approach,
            34 - 36 * approach,
            -8 + 8 * approach,
            pitch=14 - 16 * approach,
            ghost_tint="#38bdf8",
            ghost_offset=QPointF(-7 * (1 - approach), 2),
        )
        # Volumetric Arc Reactor + Palm Repulsor blast & 3D expanding shockwave rings
        palm = transform.map(QPointF(tex.width() * 0.22, tex.height() * 0.42)) if not tex.isNull() else at
        impulse = (1 - ease((t - 0.36) / 0.48)) ** 1.7
        aura(painter, palm, height * (0.20 + 0.54 * impulse), "#7dd3fc", round(195 * impulse + 55))
        for ring_i in range(2):
            ring_r = height * (0.14 + (0.68 + ring_i * 0.22) * ease((t - 0.36) / 0.38))
            draw_3d_ring(
                painter,
                palm,
                ring_r,
                yaw=-22,
                pitch=16,
                roll=ring_i * 45 + t * 120,
                color=QColor(186, 230, 253, round(185 * impulse)),
                width=1.8,
            )

    # 3D perspective J.A.R.V.I.S. telemetry HUD brackets framing both sides
    for direction in (-1, 1):
        x = rect.center().x() + rect.width() * direction * 0.36
        rail = QPainterPath(QPointF(x, rect.top() + height * 0.20))
        rail.lineTo(x + direction * height * 0.18, rect.top() + height * 0.36)
        rail.lineTo(x + direction * height * 0.18, rect.top() + height * 0.64)
        rail.lineTo(x, rect.top() + height * 0.80)
        painter.setPen(QPen(QColor(0, 229, 255, round(85 + 75 * charge)), 1.25))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(rail)


def paint_strange_reel(painter, rect, t):
    height = rect.height()
    opening = ease_out_expo(t / 0.44)
    reveal = ease((t - 0.24) / 0.28)
    at = QPointF(rect.left() + rect.width() * 0.36, rect.center().y())
    aperture = height * (0.12 + 0.42 * opening)

    if reveal > 0:
        drift = ease((t - 0.36) / 0.58)
        painter.save()
        painter.setOpacity(painter.opacity() * reveal)
        draw_subject(
            painter,
            rect,
            character_texture("Doctor Strange"),
            0.55 + 0.04 * drift,
            0.54,
            0.86 + 0.26 * drift,
            -28 + 26 * drift,
            4 - 4 * drift,
            pitch=10 - 10 * drift,
        )
        painter.restore()

    aura(painter, at, aperture * 1.75, "#f97316", round(145 * (1 - 0.45 * reveal)))
    # Multi-layer 3D tilted Eldritch Mandala & sacred-geometry square runes
    for idx, (yaw, pitch, r_scale, speed, col) in enumerate((
        (32, 16, 1.0, 260, QColor(255, 196, 88, round(235 * (1 - 0.25 * reveal)))),
        (32, 16, 0.84, -340, QColor(251, 146, 60, round(215 * (1 - 0.25 * reveal)))),
        (26, -12, 0.66, 420, QColor(254, 240, 138, round(195 * (1 - 0.25 * reveal)))),
    )):
        draw_3d_ring(painter, at, aperture * r_scale, yaw, pitch, speed * t, col, width=1.65, arc_frac=0.86, spin=idx * 1.1)

    # Rotating 3D sacred square sigil inside the portal
    for rot_off in (0.0, 45.0):
        sq = []
        for corner in range(4):
            ang = math.radians(rot_off + corner * 90 + t * 210)
            pt, _ = project_3d(math.cos(ang) * 0.72, math.sin(ang) * 0.72, 0.0, at, aperture, 32, 16, 0.0, focal=2.8)
            sq.append(pt)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 215, 112, round(165 * opening)), 1.15))
        painter.drawPolygon(QPolygonF(sq))

    # 38 fiery gravity-bent sling-ring sparks flying off the 3D rim
    for index in range(38):
        age = (t * (1.25 + 0.14 * (index % 3)) + index * 0.618) % 1
        angle = index * 2.399 + t * 2.2
        radius = aperture * (0.76 + age * 1.24)
        travel = QPointF(math.cos(angle) * radius * 1.20, math.sin(angle) * radius + age * age * height * 0.25)
        p = at + travel
        heat = 1 - age
        painter.setPen(QPen(QColor(255, 128 + round(112 * heat), 48, round(235 * heat * opening)), 0.7 + heat * 1.2))
        painter.drawLine(p, p - travel * (0.05 + 0.10 * heat))


def paint_anime_sakuga_reel(painter, rect, t):
    """Viral Anime Sakuga 3D reel: Shinkai twilight comet + impact frame + 3D katana spirit slash + 3D sakura petals."""
    w, h = rect.width(), rect.height()
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)

    # 1) Volumetric Shinkai twilight sky bloom (crimson-rose + celestial cyan + golden horizon)
    aura(painter, QPointF(rect.right() - w * 0.20, rect.top() + h * 0.20), w * 0.48, "#ff2e7a", 110)
    aura(painter, QPointF(rect.left() + w * 0.22, rect.bottom() - h * 0.15), w * 0.48, "#00e5ff", 105)

    # 2) Splitting Your-Name-style twin comet arcing dramatically across upper sky
    comet_t = min(1.0, t / 0.56)
    cx = rect.left() + w * (-0.05 + 1.12 * ease(comet_t))
    cy = rect.top() + h * (0.28 - 0.14 * math.sin(comet_t * math.pi) + 0.16 * comet_t)
    tx, ty = cx - w * 0.36, cy - h * 0.20
    for dy_s, col in ((-3.0, QColor(0, 229, 255, 235)), (3.2, QColor(255, 64, 129, 225))):
        arc = QPainterPath(QPointF(tx, ty + dy_s))
        arc.quadTo((tx + cx) * 0.5, (ty + cy) * 0.5 + dy_s * 1.8, cx, cy)
        g = QLinearGradient(tx, ty, cx, cy)
        g.setColorAt(0.0, Qt.GlobalColor.transparent)
        g.setColorAt(0.68, col)
        g.setColorAt(1.0, QColor(255, 251, 235, 250))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(g), 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(arc)
    aura(painter, QPointF(cx, cy), h * 0.28, "#fef08a", 210 * (1.0 - 0.4 * comet_t))
    draw_3d_star_sparkle(painter, QPointF(cx, cy), h * 0.17, "#ffffff", 245)

    # 3) Sakuga Impact Frame + Radial Manga Focus Speed Lines (Shuchu-sen) at t = 0.38..0.52
    if 0.36 <= t <= 0.54:
        imp = math.sin(((t - 0.36) / 0.18) * math.pi)
        focus = QPointF(rect.left() + w * 0.62, rect.center().y())
        painter.setPen(QPen(QColor(255, 255, 255, round(185 * imp)), 1.35))
        for ray in range(28):
            ang = (ray / 28) * math.tau + t * 0.6
            r0 = h * (0.22 + (ray % 3) * 0.08)
            r1 = w * 0.72
            painter.drawLine(
                focus + QPointF(math.cos(ang) * r0, math.sin(ang) * r0),
                focus + QPointF(math.cos(ang) * r1, math.sin(ang) * r1),
            )
        if 0.41 <= t <= 0.46:
            painter.fillRect(rect, QColor(240, 252, 255, round(135 * imp)))

    # 4) Sweeping 3D Breathing-Technique Spirit Katana Slash Ribbon (t = 0.40..1.0)
    if t >= 0.40:
        st = ease_out_expo((t - 0.40) / 0.58)
        fade = max(0.0, 1.0 - max(0.0, (t - 0.78) / 0.22))
        slash_x0 = rect.left() + w * (0.06 + 0.12 * st)
        slash_x1 = rect.left() + w * (0.18 + 0.78 * st)
        slash_y0 = rect.bottom() - h * 0.16
        slash_y1 = rect.top() + h * 0.18
        mid_ctrl = QPointF((slash_x0 + slash_x1) * 0.52, rect.center().y() - h * (0.38 * math.sin(st * math.pi)))

        # Outer crescent aura + razor ice-white inner blade edge
        for thickness, col in (
            (11.5 * fade, QColor(0, 229, 255, round(120 * fade))),
            (5.5 * fade, QColor(125, 211, 252, round(210 * fade))),
            (2.2 * fade, QColor(255, 255, 255, round(250 * fade))),
        ):
            if thickness > 0.4:
                blade = QPainterPath(QPointF(slash_x0, slash_y0))
                blade.quadTo(mid_ctrl, QPointF(slash_x1, slash_y1))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(col, thickness, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawPath(blade)
        draw_3d_star_sparkle(painter, QPointF(slash_x1, slash_y1), h * 0.18 * fade, "#ffffff", 245 * fade)

    # 5) True 3D tumbling sakura petals & kira-kira spirit sparks across depth
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    for idx in range(16):
        life = (t * 0.95 + idx * 0.083) % 1.0
        px = rect.left() + ((w * (0.06 + idx * 0.07) + life * w * 0.48) % w)
        py = rect.top() + life * h + 6.0 * math.sin(t * math.tau + idx)
        depth_scale = 0.65 + 0.85 * ((idx % 4) / 3.0)
        col = QColor(255, 168, 214, round(220 * math.sin(life * math.pi))) if idx % 3 else QColor(125, 211, 252, round(210 * math.sin(life * math.pi)))
        draw_3d_petal(
            painter,
            QPointF(px, py),
            h * 0.085 * depth_scale,
            yaw=t * 420 + idx * 38,
            pitch=t * 280 + idx * 52,
            roll=t * 190 + idx * 29,
            color=col,
        )
    for k in range(6):
        sx = rect.left() + w * (0.12 + 0.16 * k)
        sy = rect.top() + h * (0.20 + ((k * 0.31) % 0.62))
        pulse = abs(math.sin(t * math.tau * 1.5 + k))
        draw_3d_star_sparkle(painter, QPointF(sx, sy), h * (0.05 + 0.07 * pulse), "#fef08a" if k % 2 else "#7dd3fc", 220 * pulse)


def paint_f1_broadcast_reel(painter, rect, t):
    """Viral 3D Formula 1 Broadcast Launch: 5-pod gantry lights out + 3D perspective tarmac + titanium floor sparks + DRS vortex."""
    w, h = rect.width(), rect.height()
    cx = rect.center().x()
    horizon_y = rect.top() + h * 0.44

    # 3D perspective tarmac grid & glowing apex kerb rails rushing toward the viewer
    launch = max(0.0, (t - 0.34) / 0.66)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
    for i in range(-5, 6):
        vx_top = cx + i * w * 0.06
        vx_bot = cx + i * w * 0.24
        col = QColor(225, 6, 0, 125) if abs(i) == 4 else QColor(148, 163, 184, 52)
        painter.setPen(QPen(col, 1.8 if abs(i) == 4 else 0.9))
        painter.drawLine(QPointF(vx_top, horizon_y), QPointF(vx_bot, rect.bottom()))
    for r in range(6):
        prog = (launch * 3.8 + r / 6.0) % 1.0
        z = prog * prog
        ly = horizon_y + z * (rect.bottom() - horizon_y)
        painter.setPen(QPen(QColor(248, 250, 252, round(95 * z)), 0.8 + z * 1.2))
        painter.drawLine(QPointF(rect.left(), ly), QPointF(rect.right(), ly))
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    # 5-Pod FIA Starting Gantry Lights
    if t < 0.38:
        spacing = min(18.0, h * 0.22)
        y = rect.top() + h * 0.18
        gantry = QRectF(cx - spacing * 2.8, y - 7, spacing * 5.6, 14)
        painter.setPen(QPen(QColor(255, 255, 255, 45), 1.0))
        painter.setBrush(QColor(11, 15, 23, 235))
        painter.drawRoundedRect(gantry, 6, 6)
        for index in range(5):
            pos = QPointF(cx + (index - 2) * spacing, y)
            lit = (0.03 + 0.048 * index) < t < 0.33
            if lit:
                aura(painter, pos, spacing * 0.85, "#ff2a1f", 215)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#fff5eb" if lit else "#3a161c"))
            painter.drawEllipse(pos, 2.8, 2.8)
        return

    # Lights-out titanium skid-block sparks erupting radially in 3D perspective + DRS vortex ribbons
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
    for index in range(28):
        side = -1 if index % 2 else 1
        streak = (index * 0.137 + launch * (1.5 + (index % 3) * 0.35)) % 1.0
        z = streak ** 1.35
        far = QPointF(
            cx + side * w * (0.06 + z * 0.54),
            horizon_y + h * (0.12 + z * (0.36 + 0.14 * (index % 3))),
        )
        trail = QPointF(side * (9 + 34 * z), 2 + 12 * z)
        tint = QColor("#fde047" if index % 3 == 0 else ("#fb923c" if index % 3 == 1 else "#ff3b30"))
        tint.setAlpha(round(215 * math.sin(streak * math.pi) * min(1.0, launch * 6)))
        painter.setPen(QPen(tint, 0.9 + z * 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(far, far + trail)

    # Twin high-speed DRS crimson/gold aerodynamic ribbons
    for y_k, col in ((0.22, QColor(255, 42, 31, 220)), (0.78, QColor(251, 191, 36, 200))):
        sw = w * 0.52
        sx = rect.left() + ((launch * 2.4) % 1.45 - 0.45) * w
        sy = rect.top() + h * y_k
        grad = QLinearGradient(sx, sy, sx + sw, sy)
        grad.setColorAt(0.0, Qt.GlobalColor.transparent)
        grad.setColorAt(0.75, col)
        grad.setColorAt(1.0, QColor(255, 255, 255, 240))
        painter.setPen(QPen(QBrush(grad), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(sx, sy), QPointF(sx + sw, sy))
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)


def paint_action_reel(painter, rect, name, progress):
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    if name == "Doctor Strange":
        paint_strange_reel(painter, rect, progress)
        return
    if name == "Anime":
        paint_anime_sakuga_reel(painter, rect, progress)
        return
    if name == "Formula 1":
        paint_f1_broadcast_reel(painter, rect, progress)
        return
    scene, cut = {
        "Spider-Man": (paint_spider_reel, 0.30),
        "Batman": (paint_batman_reel, 0.24),
        "Robin": (paint_robin_reel, 0.28),
        "Iron Man": (paint_iron_man_reel, 0.36),
    }[name]
    scene(painter, rect, progress)
    exposure = max(0, 1 - abs(progress - cut) / 0.042) ** 2
    painter.fillRect(rect, QColor(210, 238, 255, round(92 * exposure)))
