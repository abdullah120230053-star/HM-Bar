from PyQt6.QtGui import QColor

THEMES = {
    "Obsidian": ("#101116", None),
    "Aurora": ("#102622", "#65e6b7"),
    "Midnight": ("#111d38", "#89b3ff"),
    "Ember": ("#331918", "#ff9a76"),
    "Orchid": ("#281836", "#dfadff"),
}


def rgba(hex_color: str, alpha: float) -> str:
    """Convert a hex color to an rgba(...) CSS string with alpha in [0, 1]."""
    color = QColor(hex_color)
    if not color.isValid():
        color = QColor("#8bb6ff")
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {max(0, min(255, round(alpha * 255)))})"


def mix_hex(base_hex: str, overlay_hex: str, weight: float) -> str:
    """Linearly blend two hex colors; weight=0 returns base, weight=1 returns overlay."""
    base = QColor(base_hex)
    over = QColor(overlay_hex)
    if not base.isValid():
        base = QColor("#101116")
    if not over.isValid():
        over = QColor("#ffffff")
    t = max(0.0, min(1.0, weight))
    r = round(base.red() * (1 - t) + over.red() * t)
    g = round(base.green() * (1 - t) + over.green() * t)
    b = round(base.blue() * (1 - t) + over.blue() * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def theme_tokens(surface_hex: str, accent_hex: str) -> dict:
    """Derive cohesive dark-surface tokens from a theme surface and accent color."""
    surface = QColor(surface_hex)
    accent = QColor(accent_hex)
    s_hex = surface.name() if surface.isValid() else "#101116"
    a_hex = accent.name() if accent.isValid() else "#8bb6ff"
    return {
        "bg": s_hex,
        "bg_elevated": mix_hex(s_hex, "#ffffff", 0.055),
        "bg_card": mix_hex(s_hex, "#ffffff", 0.085),
        "bg_input": mix_hex(s_hex, "#ffffff", 0.065),
        "bg_hover": mix_hex(s_hex, "#ffffff", 0.13),
        "bg_selected": mix_hex(s_hex, a_hex, 0.22),
        "border": "rgba(255, 255, 255, 22)",
        "border_strong": "rgba(255, 255, 255, 42)",
        "accent": a_hex,
        "accent_soft": rgba(a_hex, 0.18),
        "accent_hover": mix_hex(a_hex, "#ffffff", 0.20),
        "accent_text": "#0d1320" if QColor(a_hex).lightness() > 135 else "#ffffff",
        "text": "#f4f6fc",
        "text_secondary": "#aab6cf",
        "text_muted": "#7d89a3",
    }
