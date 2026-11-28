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
    """Draw a crisp, tightly fitted modern HM-Bar logo across all Windows and UI sizes."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # Rich vertical obsidian-to-indigo gradient squircle
    grad = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    c1 = (11, 17, 32)     # #0b1120
    c2 = (23, 33, 68)     # #172144
    for y in range(s):
        t = y / max(1, s - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        gdraw.line([(0, y), (s, y)], fill=(r, g, b, 255))

    # Subtle ambient cobalt-cyan glow centered behind the Dynamic Island pill
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gl_draw = ImageDraw.Draw(glow)
    cx, cy = s // 2, int(s * 0.30)
    for step in range(18, 0, -1):
        rad = int(s * 0.42 * (step / 18))
        alpha = int(10 * (1 - step / 20))
        gl_draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(56, 189, 248, alpha))
    grad = Image.alpha_composite(grad, glow)

    pad = int(s * 0.03)
    rad = int(s * 0.24)
    mask = Image.new("L", (s, s), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([pad, pad, s - pad, s - pad], radius=rad, fill=255)
    img.paste(grad, (0, 0), mask)

    draw = ImageDraw.Draw(img, "RGBA")
    # Crisp luminous rim so the badge frames cleanly on dark and light surfaces
    rim_w = max(2, int(s * 0.014))
    draw.rounded_rectangle(
        [pad, pad, s - pad, s - pad],
        radius=rad,
        outline=(96, 165, 250, 96),
        width=rim_w,
    )

    # Top floating Dynamic Island pill with active orb & mini waveform
    pill_w = int(s * 0.56)
    pill_h = int(s * 0.132)
    px = (s - pill_w) // 2
    py = int(s * 0.19)
    draw.rounded_rectangle(
        [px, py, px + pill_w, py + pill_h],
        radius=pill_h // 2,
        fill=(248, 250, 252, 255),
    )
    dot_r = max(2, int(pill_h * 0.27))
    dx = px + int(pill_h * 0.54)
    dy = py + pill_h // 2
    draw.ellipse([dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r], fill=(37, 99, 235, 255))

    # Three tiny equalizer bars inside the right half of the pill
    bar_w = max(2, int(s * 0.022))
    bar_gap = max(2, int(s * 0.018))
    bar_x0 = px + pill_w - int(pill_h * 0.45) - (3 * bar_w + 2 * bar_gap)
    for idx, frac in enumerate((0.40, 0.64, 0.46)):
        bx = bar_x0 + idx * (bar_w + bar_gap)
        bh = max(bar_w, int(pill_h * frac))
        by0 = dy - bh // 2
        draw.rounded_rectangle(
            [bx, by0, bx + bar_w, by0 + bh],
            radius=bar_w // 2,
            fill=(59, 130, 246, 235),
        )

    # Bold, balanced geometric "HM" monogram neatly fitted beneath the pill
    stroke = max(4, int(s * 0.064))
    diag_stroke = max(3, int(stroke * 0.84))
    cap_r = stroke // 2
    top_y = int(s * 0.455)
    bot_y = int(s * 0.785)
    mid_y = (top_y + bot_y) // 2

    hx1, hx2 = int(s * 0.215), int(s * 0.395)
    mx1, mx2 = int(s * 0.525), int(s * 0.785)
    mx_mid = (mx1 + mx2) // 2
    v_dip = int(s * 0.635)
    diag_top = top_y + max(2, int(cap_r * 0.35))

    # Sky-blue bridges drawn cleanly inside vertical pillars
    draw.line([(hx1, mid_y), (hx2, mid_y)], fill=(56, 189, 248, 255), width=diag_stroke)
    draw.line([(mx1, diag_top), (mx_mid, v_dip)], fill=(56, 189, 248, 255), width=diag_stroke)
    draw.line([(mx_mid, v_dip), (mx2, diag_top)], fill=(56, 189, 248, 255), width=diag_stroke)
    d_cap = diag_stroke // 2
    draw.ellipse([mx_mid - d_cap, v_dip - d_cap, mx_mid + d_cap, v_dip + d_cap], fill=(56, 189, 248, 255))

    # Clean snow-white vertical pillars with crisp round caps covering ends seamlessly
    for vx in (hx1, hx2, mx1, mx2):
        draw.line([(vx, top_y), (vx, bot_y)], fill=(248, 250, 252, 255), width=stroke)
        draw.ellipse([vx - cap_r, top_y - cap_r, vx + cap_r, top_y + cap_r], fill=(248, 250, 252, 255))
        draw.ellipse([vx - cap_r, bot_y - cap_r, vx + cap_r, bot_y + cap_r], fill=(248, 250, 252, 255))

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
