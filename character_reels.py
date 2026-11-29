"""Short character performances projected in perspective inside a themed scene."""

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient, QTransform


CHARACTER_THEMES = ("Spider-Man", "Joker", "Batman", "Robin", "Doctor Strange", "Iron Man")
ACTION_REELS = ("Spider-Man", "Batman", "Robin", "Iron Man", "Doctor Strange")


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


def ease(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def project_quad(center, size, yaw, roll, aspect=1.0):
    angle, tilt = math.radians(yaw), math.radians(roll)
    quad = []
    for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)):
        x *= aspect
        z = x * math.sin(angle)
        depth = 2.6 / (2.6 - z)
        u, v = x * math.cos(angle), y
        quad.append(center + QPointF(
            (u * math.cos(tilt) - v * math.sin(tilt)) * size * depth,
            (u * math.sin(tilt) + v * math.cos(tilt)) * size * depth,
        ))
    return QPolygonF(quad)



def fit_character_quad(rect, center, size, yaw, roll, aspect):
    # Fit the projected silhouette after rolling it, including room at rounded corners.
    inset_x, inset_y = min(rect.height() * .39, rect.width() * .13), rect.height() * .08
    safe = rect.adjusted(inset_x, inset_y, -inset_x, -inset_y)
    quad = project_quad(center, size, yaw, roll, aspect)
    bounds = quad.boundingRect()
    scale = min(1.0, safe.width() / bounds.width(), safe.height() / bounds.height())
    if scale < 1:
        quad = QPolygonF([center + (point - center) * scale for point in quad])
        bounds = quad.boundingRect()
    dx = max(safe.left() - bounds.left(), min(0.0, safe.right() - bounds.right()))
    dy = max(safe.top() - bounds.top(), min(0.0, safe.bottom() - bounds.bottom()))
    return quad.translated(dx, dy)

def aura(painter, at, width, color, alpha):
    light = QColor(color)
    light.setAlpha(alpha)
    fill = QRadialGradient(at, width)
    fill.setColorAt(0, light)
    fill.setColorAt(1, Qt.GlobalColor.transparent)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill)
    painter.drawEllipse(at, width, width)


@lru_cache(maxsize=7)
def portrait_texture(stem):
    path = Path(__file__).resolve().parent / "assets" / "portraits" / f"{stem}.png"
    return QPixmap(str(path))


def draw_card(painter, center, size, yaw, pitch, roll, index):
    """Project a thin card box from three axes and shade the visible face."""
    yaw, pitch, roll = map(math.radians, (yaw, pitch, roll))
    sy, cy = math.sin(yaw), math.cos(yaw)
    sx, cx = math.sin(pitch), math.cos(pitch)
    sr, cr = math.sin(roll), math.cos(roll)

    def project(x, y, z):
        x, z = x * cy + z * sy, z * cy - x * sy
        y, z = y * cx - z * sx, y * sx + z * cx
        perspective = 2.4 / (2.4 - z)
        return center + QPointF((x * cr - y * sr) * size * perspective,
                                (x * sr + y * cr) * size * perspective)

    corners = [(-.35, -.5), (.35, -.5), (.35, .5), (-.35, .5)]
    front = [project(x, y, .018) for x, y in corners]
    back = [project(x, y, -.018) for x, y in corners]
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
    light.setColorAt(.42, QColor("#fff8e9" if face is front else "#8154a2").lighter(round(100 + flash * 23)))
    light.setColorAt(1, QColor("#b39a88" if face is front else "#2c153e"))
    painter.setBrush(light)
    painter.setPen(QPen(QColor("#d9c9bf"), max(.6, size * .014)))
    painter.drawPolygon(QPolygonF(face))
    z = .022 if face is front else -.022
    ink = QColor(("#8c2443" if index % 2 else "#301e34") if face is front else "#d2a9e9")
    painter.setPen(QPen(ink, max(.5, size * .011)))
    if face is front:
        painter.setBrush(ink)
        for x, y, radius in ((0, 0, .19), (-.21, -.34, .076), (.21, .34, .076)):
            points = [project(x, y - radius, z), project(x + radius * .67, y, z),
                      project(x, y + radius, z), project(x - radius * .67, y, z)]
            painter.drawPolygon(QPolygonF(points))
    else:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolygon(QPolygonF([project(x * .74, y * .77, z) for x, y in corners]))
        for y in (-.24, 0, .24):
            painter.drawPolygon(QPolygonF([project(0, y-.086, z), project(.10, y, z),
                                           project(0, y+.086, z), project(-.10, y, z)]))


def paint_joker_throw(painter, rect, unit, phase):
    origin = rect.center() + QPointF(-unit * .42, unit * .13)
    cards = []
    for index in range(4):
        t = (phase - .16 - .074 * index) / .62
        if 0 < t < 1:
            cards.append((t, index))
    for t, index in sorted(cards):
        angle = (index - 1.5) * .12
        travel = t * (1.36 + .22 * t)
        sweep = min(unit * 1.33, rect.width() * .27)
        point = origin + QPointF(-sweep * travel / 1.58,
                                 unit * (-.25 * math.sin(t * math.pi) + angle * travel))
        size = unit * (.12 + .36 * t ** 1.6)
        opacity = min(1, t * 14, (1 - t) * 5)
        yaw, pitch, roll = 35 + 495 * t + 19 * index, -21 + 103 * t, -18 + 133 * t + 23 * index
        painter.save()
        painter.setOpacity(painter.opacity() * opacity)
        painter.save()
        painter.setOpacity(painter.opacity() * .16)
        draw_card(painter, point + QPointF(unit * .06, unit * .012), size * .93, yaw - 14, pitch, roll - 7, index)
        painter.restore()
        draw_card(painter, point, size, yaw, pitch, roll, index)
        painter.restore()



def paint_joker_deal(painter, rect, phase):
    unit = min(rect.height(), rect.width() * .42)
    center = rect.center()
    aura(painter, center + QPointF(-unit * .64, 0), unit * 1.12, "#732899", 116)
    aura(painter, center + QPointF(unit * .8, unit * .12), unit, "#2f753e", 85)
    paint_closeup(painter, rect, "joker", .49, .51, .98 - .11 * ease(phase), .50,
                  ease((phase - .36) / .16), width_ratio=1.58)
    if phase < .55:
        for index in (0, 4, 1, 3, 2):
            t = ease((phase - .052 - abs(index - 2) * .022) / .29)
            spread = index - 2
            point = center + QPointF(unit * (spread * (.10 + .36 * t) - .28 * t),
                                     unit * (-.15 + spread * spread * .042 * t))
            opacity = ease((phase - .04) / .085) * (1 - ease((phase - .34) / .20))
            painter.save()
            painter.setOpacity(painter.opacity() * opacity)
            draw_card(painter, point, unit * (.41 + .32 * t),
                      153 - 172 * t + spread * 11, 30 - 22 * t, spread * (6 + 7 * t), index)
            painter.restore()
    if phase > .31:
        paint_joker_throw(painter, rect, unit, phase - .14)


def draw_subject(painter, rect, texture, x, y, scale, yaw, roll):
    """Place a cutout in island coordinates and return its stage transform."""
    if texture.isNull():
        return QTransform()
    center = QPointF(rect.left() + x * rect.width(), rect.top() + y * rect.height())
    quad = fit_character_quad(rect, center, rect.height() * scale, yaw, roll,
                             texture.width() / texture.height())
    source = QPolygonF(list(QPolygonF(QRectF(texture.rect())))[:4])
    transform = QTransform()
    if QTransform.quadToQuad(source, quad, transform):
        painter.save()
        painter.setWorldTransform(transform, True)
        painter.drawPixmap(0, 0, texture)
        painter.restore()
    return transform


def paint_closeup(painter, rect, key, focus_x, focus_y, size, anchor, opacity=1.0, width_ratio=2.8):
    photo = portrait_texture(key)
    if photo.isNull() or opacity <= 0:
        return
    width = min(rect.width() * .77, rect.height() * width_ratio)
    shot = QRectF(rect.left() + anchor * rect.width() - width / 2, rect.top(), width, rect.height())
    scale = min(photo.width() / width, photo.height() / rect.height()) * size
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
    for offset, alpha in ((0, 0), (.13, 95), (.29, 255), (.73, 255), (.88, 95), (1, 0)):
        edge.setColorAt(offset, QColor(255, 255, 255, alpha))
    blend.fillRect(layer.rect(), edge)
    blend.end()
    painter.save()
    painter.setOpacity(painter.opacity() * opacity)
    painter.drawPixmap(shot, layer, QRectF(layer.rect()))
    painter.restore()
    mapping = QTransform()
    mapping.translate(shot.left(), shot.top())
    mapping.scale(shot.width() / crop.width(), shot.height() / crop.height())
    mapping.translate(-crop.left(), -crop.top())
    mapping.scale(photo.width(), photo.height())
    return mapping


def paint_spider_reel(painter, rect, t):
    if t < .34:
        push = 1 - (1 - t / .34) ** 3
        paint_closeup(painter, rect, "spider-man", .515, .25, .67 - .15 * push, .44 + .10 * push)
        return

    # Cut from the mask to a wide swing. The web follows the same perspective as the hand.
    swing = (t - .34) / .66
    travel = ease(swing)
    texture = character_texture("Spider-Man")
    motion = (.78 - .58 * travel, .28 + .32 * math.sin(math.pi * swing),
              .86 + .38 * math.sin(math.pi * swing), -30 + 46 * travel, 29 - 58 * travel)
    transform = draw_subject(painter, rect, texture, *motion)
    hand = transform.map(QPointF(texture.width() * .67, texture.height() * .05))
    anchor = QPointF(rect.left() + rect.width() * (.88 - .10 * travel), rect.top() - 2)
    line = QPainterPath(anchor)
    line.quadTo((anchor + hand) * .5 + QPointF(0, -rect.height() * .13 * (1 - travel)), hand)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for width, alpha in ((3.4, 55), (1.05, 235)):
        painter.setPen(QPen(QColor(211, 239, 255, alpha), width))
        painter.drawPath(line)
    # The web catches a reflection as the swing leaves the frame.
    for index in range(6):
        phase = (swing * 1.2 + index / 6) % 1
        point = line.pointAtPercent(phase)
        aura(painter, point, 2.6, "#b8e5ff", round(118 * math.sin(phase * math.pi)))


def paint_batman_reel(painter, rect, t):
    height = rect.height()
    if t < .23:
        scan = ease(t / .23)
        origin = rect.bottomLeft() + QPointF(rect.width() * .16, 2)
        beam_x = rect.left() + rect.width() * (.35 + .48 * scan)
        beam = QLinearGradient(0, rect.bottom(), 0, rect.top())
        beam.setColorAt(0, QColor(173, 208, 249, 108))
        beam.setColorAt(1, QColor(177, 202, 246, 14))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(beam)
        for side in (.34, .22, .11):
            painter.drawPolygon(QPolygonF([origin, QPointF(beam_x - height * side, rect.top()),
                                         QPointF(beam_x + height * side, rect.top())]))
        aura(painter, origin - QPointF(0, height * .05), height * .36, "#adcdf2", 190)
        return

    flight = ease((t - .23) / .54)
    x = .87 - .41 * flight
    aura(painter, QPointF(rect.left() + rect.width() * x, rect.top() + height * .37),
         height * .91, "#a2bde7", round(110 * (1 - .30 * flight)))
    draw_subject(painter, rect, batman_texture(), x, .48 - .06 * flight,
                 .37 + .77 * flight, -46 + 41 * flight, -24 + 22 * flight)
    for index in range(22):
        # Each layer has a different speed so the rain moves relative to the camera.
        layer = index % 3
        phase = (index * .618 + t * (.8 + layer * .28)) % 1
        x = rect.left() + ((index * .371 + phase * .12) % 1) * rect.width()
        y = rect.top() + phase * height
        painter.setPen(QPen(QColor(176, 204, 233, 22 + 12 * layer), .55 + .18 * layer))
        painter.drawLine(QPointF(x, y), QPointF(x - height * .032, y + height * (.07 + .035 * layer)))


def paint_robin_reel(painter, rect, t):
    # The original portrait has a purple sky and a diagonal string of lights.
    background = QLinearGradient(rect.topLeft(), rect.bottomRight())
    background.setColorAt(0, QColor("#100b23"))
    background.setColorAt(.56, QColor("#41133f"))
    background.setColorAt(1, QColor("#170c26"))
    painter.fillRect(rect, background)
    if t < .32:
        push = ease(t / .32)
        paint_closeup(painter, rect, "robin", .64, .34, .56 - .10 * push, .42 + .10 * push)
    else:
        settle = ease((t - .32) / .37)
        paint_closeup(painter, rect, "robin", .60, .34, .98 - .06 * settle, .58 - .08 * settle, width_ratio=1.85)
        for index in range(12):
            drift = (index * .187 + t * .54) % 1
            at = rect.topLeft() + QPointF(drift * rect.width(), rect.height() * (.89 - .39 * drift))
            if abs(drift - .5) > .23:
                aura(painter, at, rect.height() * (.023 + .011 * (index % 3)), "#ffcb8f", 140)


def paint_iron_man_reel(painter, rect, t):
    height = rect.height()
    charge = ease(t / .38)
    at = QPointF(rect.left() + rect.width() * .34, rect.center().y())
    if t < .38:
        aura(painter, at, height * (.26 + .42 * charge), "#76d9ff", round(90 + 115 * charge))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for index in range(3):
            radius = height * (.15 + index * .084) * (.7 + .3 * charge)
            dial = QRectF(at.x() - radius, at.y() - radius, radius * 2, radius * 2)
            painter.setPen(QPen(QColor(138, 220, 249, 100 + 40 * index), 1.05))
            painter.drawArc(dial, round((42 + 215 * t) * 16) * (-1 if index % 2 else 1), round((58 + 210 * charge) * 16))
        aura(painter, at, height * .15, "#dbf7ff", round(225 * charge))
    else:
        approach = ease((t - .38) / .51)
        mapped = paint_closeup(painter, rect, "iron-man", .47, .202,
                               .99 - .06 * approach, .55 - .04 * approach, width_ratio=2.15)
        if mapped is not None:
            at = mapped.map(QPointF(.186, .313))
            impulse = (1 - ease((t - .38) / .42)) ** 2
            aura(painter, at, height * (.16 + .40 * impulse), "#a9e8ff", round(135 * impulse))
            radius = height * (.13 + .74 * ease((t - .38) / .32))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(164, 232, 255, round(145 * impulse)), 1.1))
            painter.drawEllipse(at, radius, radius * .79)

    # HUD rails recede in perspective along the sides of the frame.
    for direction in (-1, 1):
        x = rect.center().x() + rect.width() * direction * .34
        rail = QPainterPath(QPointF(x, rect.top() + height * .23))
        rail.lineTo(x + direction * height * .17, rect.top() + height * .38)
        rail.lineTo(x + direction * height * .17, rect.top() + height * .62)
        rail.lineTo(x, rect.top() + height * .77)
        painter.setPen(QPen(QColor(131, 223, 248, round(68 + 56 * charge)), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(rail)


def paint_strange_reel(painter, rect, t):
    height = rect.height()
    opening = ease(t / .42)
    reveal = ease((t - .27) / .27)
    at = QPointF(rect.left() + rect.width() * .38, rect.center().y())
    aperture = height * (.10 + .37 * opening)
    if reveal > 0:
        drift = ease((t - .42) / .54)
        mapped = paint_closeup(painter, rect, "doctor-strange", .575, .405,
                               .97 - .07 * drift, .57 + .05 * drift, reveal, width_ratio=2.55)
        if mapped is not None:
            at += (mapped.map(QPointF(.512, .645)) - at) * reveal
    aura(painter, at, aperture * 1.55, "#f87422", round(122 * (1 - .6 * reveal)))
    painter.save()
    painter.translate(at)
    painter.rotate(-12)
    painter.scale(.67 + .26 * opening, 1)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for index in range(3):
        radius = aperture * (1 - .14 * index)
        orbit = QRectF(-radius, -radius, radius * 2, radius * 2)
        speed = 270 if index % 2 == 0 else -340
        painter.setPen(QPen(QColor(255, 188 + index * 14, 89, round((200 - index * 24) * (1 - .35 * reveal))), 1.4))
        painter.drawArc(orbit, round((speed * t + index * 64) * 16), (282 - index * 47) * 16)
    painter.restore()
    # Sparks travel away from the rim and bend downward as they cool.
    for index in range(28):
        age = (t * (1.2 + .13 * (index % 3)) + index * .618) % 1
        angle = index * 2.399 + t * 1.6
        radius = aperture * (.79 + age * 1.17)
        travel = QPointF(math.cos(angle) * radius * 1.17, math.sin(angle) * radius + age * age * height * .22)
        p = at + travel
        heat = 1 - age
        painter.setPen(QPen(QColor(255, 123 + round(101 * heat), 44, round(215 * heat * opening)), .55 + heat))
        painter.drawLine(p, p - travel * (.045 + .09 * heat))


def paint_action_reel(painter, rect, name, progress):
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    if name == "Doctor Strange":
        paint_strange_reel(painter, rect, progress)
        return
    scene, cut = {
        "Spider-Man": (paint_spider_reel, .34),
        "Batman": (paint_batman_reel, .23),
        "Robin": (paint_robin_reel, .32),
        "Iron Man": (paint_iron_man_reel, .38),
    }[name]
    scene(painter, rect, progress)
    exposure = max(0, 1 - abs(progress - cut) / .038) ** 2
    painter.fillRect(rect, QColor(190, 222, 255, round(77 * exposure)))
