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
    """Draw a crisp, minimalist modern HM-Bar logo with balanced spacing at all sizes."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # Rich vertical slate-to-indigo gradient squircle
    grad = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    c1 = (14, 20, 36)     # #0e1424
    c2 = (26, 28, 62)     # #1a1c3e
    for y in range(s):
        t = y / max(1, s - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        gdraw.line([(0, y), (s, y)], fill=(r, g, b, 255))

    # Subtle ambient cyan-blue aura behind the pill
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gl_draw = ImageDraw.Draw(glow)
    cx, cy = s // 2, int(s * 0.34)
    for step in range(16, 0, -1):
        rad = int(s * 0.38 * (step / 16))
        alpha = int(8 * (1 - step / 18))
        gl_draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(59, 130, 246, alpha))
    grad = Image.alpha_composite(grad, glow)

    pad = int(s * 0.06)
    rad = int(s * 0.23)
    mask = Image.new("L", (s, s), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([pad, pad, s - pad, s - pad], radius=rad, fill=255)
    img.paste(grad, (0, 0), mask)

    draw = ImageDraw.Draw(img, "RGBA")
    # Crisp outer rim
    draw.rounded_rectangle(
        [pad, pad, s - pad, s - pad],
        radius=rad,
        outline=(148, 163, 184, 72),
        width=max(2, int(s * 0.011)),
    )

    # Top floating Dynamic Island pill (clean breathing room above HM)
    pill_w = int(s * 0.44)
    pill_h = int(s * 0.108)
    px = (s - pill_w) // 2
    py = int(s * 0.21)
    draw.rounded_rectangle(
        [px, py, px + pill_w, py + pill_h],
        radius=pill_h // 2,
        fill=(248, 250, 252, 255),
    )
    dot_r = max(2, int(pill_h * 0.26))
    dx = px + int(pill_h * 0.54)
    dy = py + pill_h // 2
    draw.ellipse([dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r], fill=(59, 130, 246, 255))

    # Crisp, well-proportioned geometric "HM" monogram below the pill
    stroke = max(3, int(s * 0.056))
    cap_r = stroke // 2
    top_y = int(s * 0.48)
    bot_y = int(s * 0.75)
    mid_y = (top_y + bot_y) // 2

    hx1, hx2 = int(s * 0.22), int(s * 0.40)
    mx1, mx2 = int(s * 0.54), int(s * 0.78)
    mx_mid = (mx1 + mx2) // 2
    v_dip = int(s * 0.63)

    # Sky-blue bridges drawn underneath white pillars
    draw.line([(hx1, mid_y), (hx2, mid_y)], fill=(96, 165, 250, 255), width=stroke)
    draw.line([(mx1, top_y), (mx_mid, v_dip)], fill=(96, 165, 250, 255), width=stroke)
    draw.line([(mx_mid, v_dip), (mx2, top_y)], fill=(96, 165, 250, 255), width=stroke)
    draw.ellipse([mx_mid - cap_r, v_dip - cap_r, mx_mid + cap_r, v_dip + cap_r], fill=(96, 165, 250, 255))

    # Clean white vertical pillars on top
    for vx in (hx1, hx2, mx1, mx2):
        draw.line([(vx, top_y), (vx, bot_y)], fill=(248, 250, 252, 255), width=stroke)
        draw.ellipse([vx - cap_r, top_y - cap_r, vx + cap_r, top_y + cap_r], fill=(248, 250, 252, 255))
        draw.ellipse([vx - cap_r, bot_y - cap_r, vx + cap_r, bot_y + cap_r], fill=(248, 250, 252, 255))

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
    grad = QLinearGradient(0, 0, 0, 64)
    grad.setColorAt(0, QColor("#0e1424"))
    grad.setColorAt(1, QColor("#1a1c3e"))
    painter.setBrush(grad)
    painter.setPen(QPen(QColor(148, 163, 184, 90), 1.5))
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#f8fafc"))
    painter.drawRoundedRect(18, 14, 28, 7, 3.5, 3.5)
    painter.setBrush(QColor("#3b82f6"))
    painter.drawEllipse(21, 15.5, 4, 4)
    painter.end()
    return QIcon(pixmap)


if __name__ == "__main__":
    path = ensure_ico()
    print(f"Generated {path}")
