import sys
from pathlib import Path

from PIL import Image, ImageDraw
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPen, QPixmap


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    candidate = base / relative
    if candidate.exists():
        return candidate
    return Path(__file__).resolve().parent / relative


def render_icon_image(size: int = 256) -> Image.Image:
    """Draw a high-resolution modern HM-Bar icon using supersampling."""
    scale = 4
    canvas_size = size * scale
    img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer squircle background with rich deep slate gradient feel
    pad = int(canvas_size * 0.06)
    box = [pad, pad, canvas_size - pad, canvas_size - pad]
    radius = int(canvas_size * 0.24)
    draw.rounded_rectangle(box, radius=radius, fill=(18, 23, 38, 255), outline=(92, 134, 224, 150), width=max(2, scale * 2))

    # Subtle inner top glow band
    inner_pad = pad + int(canvas_size * 0.05)
    draw.rounded_rectangle(
        [inner_pad, inner_pad, canvas_size - inner_pad, canvas_size - inner_pad],
        radius=int(radius * 0.85),
        fill=(24, 31, 50, 255),
        outline=(255, 255, 255, 28),
        width=max(1, scale),
    )

    # Central Dynamic Island pill
    pill_w = int(canvas_size * 0.68)
    pill_h = int(canvas_size * 0.26)
    px = (canvas_size - pill_w) // 2
    py = int(canvas_size * 0.30)
    draw.rounded_rectangle(
        [px, py, px + pill_w, py + pill_h],
        radius=pill_h // 2,
        fill=(8, 10, 16, 255),
        outline=(139, 182, 255, 210),
        width=max(2, scale * 2),
    )

    # Glowing cyan/blue indicator orb inside left side of pill
    orb_r = int(pill_h * 0.24)
    ox = px + int(pill_h * 0.48)
    oy = py + pill_h // 2
    draw.ellipse([ox - orb_r - scale * 3, oy - orb_r - scale * 3, ox + orb_r + scale * 3, oy + orb_r + scale * 3],
                 fill=(101, 230, 183, 65))
    draw.ellipse([ox - orb_r, oy - orb_r, ox + orb_r, oy + orb_r], fill=(101, 230, 183, 255))

    # Equalizer bars inside right side of pill
    bars = [0.28, 0.46, 0.34, 0.52, 0.26]
    bar_w = max(scale * 2, int(pill_w * 0.036))
    gap = max(scale * 2, int(pill_w * 0.032))
    start_x = px + pill_w - int(pill_h * 0.42) - len(bars) * bar_w - (len(bars) - 1) * gap
    for idx, frac in enumerate(bars):
        bh = int(pill_h * frac)
        bx = start_x + idx * (bar_w + gap)
        by = oy - bh // 2
        color = (139, 182, 255, 255) if idx % 2 == 0 else (184, 166, 255, 255)
        draw.rounded_rectangle([bx, by, bx + bar_w, by + bh], radius=bar_w // 2, fill=color)

    # Lower subtle dock bar accent (representing workspace / desktop bar)
    dock_w = int(canvas_size * 0.42)
    dock_h = int(canvas_size * 0.08)
    dx = (canvas_size - dock_w) // 2
    dy = int(canvas_size * 0.67)
    draw.rounded_rectangle(
        [dx, dy, dx + dock_w, dy + dock_h],
        radius=dock_h // 2,
        fill=(139, 182, 255, 190),
    )

    return img.resize((size, size), Image.Resampling.LANCZOS)


def ensure_ico(target: Path | None = None) -> Path:
    out = target or Path(__file__).resolve().parent / "assets" / "hm-bar.ico"
    out.parent.mkdir(parents=True, exist_ok=True)
    base = render_icon_image(256)
    base.save(
        out,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    return out


def get_app_icon() -> QIcon:
    ico = resource_path("assets/hm-bar.ico")
    if ico.is_file():
        icon = QIcon(str(ico))
        if not icon.isNull():
            return icon
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    grad = QLinearGradient(0, 0, 64, 64)
    grad.setColorAt(0, QColor("#182138"))
    grad.setColorAt(1, QColor("#0e1320"))
    painter.setBrush(grad)
    painter.setPen(QPen(QColor("#8bb6ff"), 2))
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setBrush(QColor("#0a0c12"))
    painter.drawRoundedRect(12, 20, 40, 16, 8, 8)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#65e6b7"))
    painter.drawEllipse(17, 25, 6, 6)
    painter.end()
    return QIcon(pixmap)


if __name__ == "__main__":
    path = ensure_ico()
    print(f"Generated {path}")
