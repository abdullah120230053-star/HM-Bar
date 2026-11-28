import sys
from pathlib import Path

from PIL import Image
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    candidate = base / relative
    if candidate.exists():
        return candidate
    return Path(__file__).resolve().parent / relative


def _qimage_to_pil(qimg: QImage) -> Image.Image:
    converted = qimg.convertToFormat(QImage.Format.Format_RGBA8888)
    ptr = converted.bits()
    ptr.setsize(converted.sizeInBytes())
    return Image.frombytes("RGBA", (converted.width(), converted.height()), bytes(ptr), "raw", "RGBA")


def _infinity_wave_path(s: float, cy: float) -> QPainterPath:
    """Build a balanced, bold cubic-Bezier infinity wave path centered at (s/2, cy)."""
    cx = s * 0.50
    rx = s * 0.285
    ry = s * 0.165
    k = 0.56

    left_outer = QPointF(cx - rx, cy)
    right_outer = QPointF(cx + rx, cy)
    mid = QPointF(cx, cy)

    path = QPainterPath()
    path.moveTo(left_outer)
    # Left outer -> upper-left apex -> center falling crossing -> lower-right trough -> right outer
    path.cubicTo(
        QPointF(cx - rx, cy - ry * 1.15),
        QPointF(cx - rx * (1.0 - k), cy - ry),
        mid,
    )
    path.cubicTo(
        QPointF(cx + rx * (1.0 - k), cy + ry),
        QPointF(cx + rx, cy + ry * 1.15),
        right_outer,
    )
    # Right outer -> upper-right apex -> center falling crossing -> lower-left trough -> left outer
    path.cubicTo(
        QPointF(cx + rx, cy - ry * 1.15),
        QPointF(cx + rx * (1.0 - k), cy - ry),
        mid,
    )
    path.cubicTo(
        QPointF(cx - rx * (1.0 - k), cy + ry),
        QPointF(cx - rx, cy + ry * 1.15),
        left_outer,
    )
    return path


def _eval_cubic(p0: QPointF, p1: QPointF, p2: QPointF, p3: QPointF, t: float) -> QPointF:
    u = 1.0 - t
    x = u**3 * p0.x() + 3 * u**2 * t * p1.x() + 3 * u * t**2 * p2.x() + t**3 * p3.x()
    y = u**3 * p0.y() + 3 * u**2 * t * p1.y() + 3 * u * t**2 * p2.y() + t**3 * p3.y()
    return QPointF(x, y)


def _over_crossing_segment(s: float, cy: float, t_start: float, t_end: float, steps: int = 36) -> QPainterPath:
    """Exact sub-curve across the center infinity crossover so the 3D weave has zero seam caps."""
    cx = s * 0.50
    rx = s * 0.285
    ry = s * 0.165
    k = 0.56

    left_outer = QPointF(cx - rx, cy)
    right_outer = QPointF(cx + rx, cy)
    mid = QPointF(cx, cy)

    # First half: left apex -> mid [u in 0..1], Second half: mid -> right trough [u in 0..1]
    def sample(g: float) -> QPointF:
        if g <= 0.5:
            return _eval_cubic(
                left_outer,
                QPointF(cx - rx, cy - ry * 1.15),
                QPointF(cx - rx * (1.0 - k), cy - ry),
                mid,
                g * 2.0,
            )
        return _eval_cubic(
            mid,
            QPointF(cx + rx * (1.0 - k), cy + ry),
            QPointF(cx + rx, cy + ry * 1.15),
            right_outer,
            (g - 0.5) * 2.0,
        )

    seg = QPainterPath()
    seg.moveTo(sample(t_start))
    for i in range(1, steps + 1):
        g = t_start + (t_end - t_start) * (i / steps)
        seg.lineTo(sample(g))
    return seg


def _paint_icon_to_qimage(size: int = 1024) -> QImage:
    """Paint the Arctic Cyan Abstract Horizon Notch emblem onto an antialiased QImage."""
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    s = float(size)
    pad = s * 0.045
    rect = QRectF(pad, pad, s - 2 * pad, s - 2 * pad)
    rad = s * 0.23

    clip = QPainterPath()
    clip.addRoundedRect(rect, rad, rad)
    p.save()
    p.setClipPath(clip)

    # Dark carbon slate backdrop (#0B0F17 -> #131A26)
    bg = QLinearGradient(0.0, pad, s, s - pad)
    bg.setColorAt(0.0, QColor("#0B0F17"))
    bg.setColorAt(0.52, QColor("#0E1420"))
    bg.setColorAt(1.0, QColor("#131A26"))
    p.fillRect(QRectF(0.0, 0.0, s, s), bg)

    # Subtle Arctic Cyan -> Cobalt depth glow behind the center horizon wave
    glow1 = QRadialGradient(QPointF(s * 0.36, s * 0.54), s * 0.46)
    glow1.setColorAt(0.0, QColor(0, 229, 255, 62))
    glow1.setColorAt(0.55, QColor(0, 229, 255, 14))
    glow1.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.fillRect(QRectF(0.0, 0.0, s, s), glow1)

    glow2 = QRadialGradient(QPointF(s * 0.66, s * 0.60), s * 0.48)
    glow2.setColorAt(0.0, QColor(59, 130, 246, 72))
    glow2.setColorAt(0.55, QColor(59, 130, 246, 16))
    glow2.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.fillRect(QRectF(0.0, 0.0, s, s), glow2)

    # Sleek black top notch cut-out anchored flush against the upper inner edge
    notch_w = s * 0.48
    notch_h = s * 0.165
    notch_x = (s - notch_w) * 0.5
    notch_r = s * 0.078
    notch_rect = QRectF(notch_x, pad - notch_r, notch_w, notch_h + notch_r)

    # Subtle cyan-cobalt rim beneath the notch silhouette
    notch_rim = QLinearGradient(notch_x, 0.0, notch_x + notch_w, 0.0)
    notch_rim.setColorAt(0.0, QColor(0, 229, 255, 95))
    notch_rim.setColorAt(0.5, QColor(59, 130, 246, 145))
    notch_rim.setColorAt(1.0, QColor(0, 229, 255, 95))
    p.setBrush(QColor("#04060A"))
    p.setPen(QPen(QBrush(notch_rim), s * 0.012))
    p.drawRoundedRect(notch_rect, notch_r, notch_r)

    p.restore()

    # Soft outer cyan-to-cobalt border halo + crisp rim stroke
    border_grad = QLinearGradient(pad, pad, s - pad, s - pad)
    border_grad.setColorAt(0.0, QColor("#00E5FF"))
    border_grad.setColorAt(0.55, QColor("#38BDF8"))
    border_grad.setColorAt(1.0, QColor("#3B82F6"))

    halo_grad = QLinearGradient(pad, pad, s - pad, s - pad)
    halo_grad.setColorAt(0.0, QColor(0, 229, 255, 78))
    halo_grad.setColorAt(1.0, QColor(59, 130, 246, 78))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QBrush(halo_grad), s * 0.044))
    rim_pad = s * 0.022
    p.drawRoundedRect(rect.adjusted(rim_pad * 0.5, rim_pad * 0.5, -rim_pad * 0.5, -rim_pad * 0.5), rad, rad)

    pen_w = s * 0.024
    p.setPen(QPen(QBrush(border_grad), pen_w))
    p.drawRoundedRect(
        rect.adjusted(pen_w * 0.5, pen_w * 0.5, -pen_w * 0.5, -pen_w * 0.5),
        rad - pen_w * 0.5,
        rad - pen_w * 0.5,
    )

    # Bold smooth infinity wave in Ice-White (#F0F6FC) & Electric Cyan (#00E5FF)
    wave_cy = s * 0.575
    wave = _infinity_wave_path(s, wave_cy)
    stroke_w = s * 0.094

    # Soft luminescent aura behind the wave strokes
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(
        QPen(
            QColor(0, 229, 255, 58),
            s * 0.148,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    p.drawPath(wave)

    # Full ribbon pass transitioning cleanly from Electric Cyan -> Ice-White -> Cobalt
    wave_grad = QLinearGradient(s * 0.21, wave_cy - s * 0.14, s * 0.79, wave_cy + s * 0.14)
    wave_grad.setColorAt(0.0, QColor("#00E5FF"))
    wave_grad.setColorAt(0.32, QColor("#F0F6FC"))
    wave_grad.setColorAt(0.68, QColor("#A5F3FC"))
    wave_grad.setColorAt(1.0, QColor("#3B82F6"))
    p.setPen(
        QPen(
            QBrush(wave_grad),
            stroke_w,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    p.drawPath(wave)

    # Clean seamless 3D weave overlap tightly centered around the crossing (identical gradient = zero color seam)
    gap_seg = _over_crossing_segment(s, wave_cy, 0.435, 0.565)
    p.setPen(
        QPen(
            QColor("#0B0F17"),
            stroke_w * 1.48,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.FlatCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    p.drawPath(gap_seg)

    over = _over_crossing_segment(s, wave_cy, 0.34, 0.66)
    p.setPen(
        QPen(
            QBrush(wave_grad),
            stroke_w,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.FlatCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    p.drawPath(over)

    p.end()
    return img


def render_icon_image(size: int = 256) -> Image.Image:
    """Render the HM-Bar Abstract Horizon Notch icon at the requested square pixel size."""
    img = _qimage_to_pil(_paint_icon_to_qimage(1024))
    if size == 1024:
        return img
    return img.resize((size, size), Image.Resampling.LANCZOS)


def ensure_ico(target: Path | None = None) -> Path:
    out = target or Path(__file__).resolve().parent / "assets" / "hm-bar.ico"
    out.parent.mkdir(parents=True, exist_ok=True)
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base = render_icon_image(256)
    base.save(out, format="ICO", sizes=ico_sizes)
    return out


def get_app_icon() -> QIcon:
    ico = resource_path("assets/hm-bar.ico")
    if ico.is_file():
        icon = QIcon(str(ico))
        if not icon.isNull():
            return icon
    return QIcon(QPixmap.fromImage(_paint_icon_to_qimage(128)))


if __name__ == "__main__":
    path = ensure_ico()
    print(f"Generated {path}")
