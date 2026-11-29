from PyQt6.QtGui import QColor

THEME_PROFILES = {
    "Obsidian": {
        "surface": "#0e1016",
        "accent": None,
        "secondary": "#94a3b8",
        "icon": "mdi.circle-slice-8",
        "tagline": "Stealth glass specular sweep",
    },
    "Formula 1": {
        "surface": "#11090c",
        "accent": "#e10600",
        "secondary": "#ffd166",
        "icon": "mdi.flag-checkered",
        "tagline": "Apex kerbs, gantry lights & DRS telemetry",
    },
    "Cyberpunk": {
        "surface": "#0d0a1a",
        "accent": "#00f5d4",
        "secondary": "#ff2a85",
        "icon": "mdi.flash",
        "tagline": "Dual cyan-magenta laser scan",
    },
    "Aurora": {
        "surface": "#0a1818",
        "accent": "#2dd4bf",
        "secondary": "#38bdf8",
        "icon": "mdi.waves",
        "tagline": "Flowing polar northern lights",
    },
    "Solar Flare": {
        "surface": "#180f0b",
        "accent": "#ff7b00",
        "secondary": "#ff2e63",
        "icon": "mdi.fire",
        "tagline": "Rising embers & warm corona",
    },
    "Midnight": {
        "surface": "#0c1324",
        "accent": "#60a5fa",
        "secondary": "#a78bfa",
        "icon": "mdi.weather-night",
        "tagline": "Drifting starlight & cobalt nebula",
    },
    "Matrix": {
        "surface": "#07130b",
        "accent": "#00e676",
        "secondary": "#a7f3d0",
        "icon": "mdi.code-braces",
        "tagline": "Cascading digital rain streams",
    },
    "Ocean Wave": {
        "surface": "#071522",
        "accent": "#0ea5e9",
        "secondary": "#22d3ee",
        "icon": "mdi.sine-wave",
        "tagline": "Rolling tidal crests & shimmer",
    },
    "Synthwave": {
        "surface": "#170b24",
        "accent": "#ff4ecd",
        "secondary": "#ffb703",
        "icon": "mdi.weather-sunset",
        "tagline": "Retro sunset glow & horizon grid",
    },
    "Sakura": {
        "surface": "#1b0f17",
        "accent": "#f472b6",
        "secondary": "#fbcfe8",
        "icon": "mdi.flower-tulip-outline",
        "tagline": "Floating cherry blossom petals",
    },
    "Thunder": {
        "surface": "#0d111a",
        "accent": "#facc15",
        "secondary": "#60a5fa",
        "icon": "mdi.weather-lightning",
        "tagline": "Storm clouds & electric arcs",
    },
    "Galaxy": {
        "surface": "#120c22",
        "accent": "#c084fc",
        "secondary": "#f472b6",
        "icon": "mdi.creation",
        "tagline": "Orbital rings & cosmic stardust",
    },
    "Anime": {
        "surface": "#0c0b1d",
        "accent": "#ff4d6d",
        "secondary": "#38bdf8",
        "icon": "mdi.star-four-points",
        "tagline": "Twilight comet arc, speed lines & kira-kira stars",
    },
    "Batman": {
        "surface": "#11151b", "accent": "#e7bf55", "secondary": "#9badc5",
        "icon": "mdi.weather-night", "tagline": "Moonlit rooftops and a golden searchlight",
    },
    "Joker": {
        "surface": "#170e21", "accent": "#ce85ff", "secondary": "#8dec4c",
        "icon": "mdi.cards-playing-outline", "tagline": "Purple flashes and spinning green cards",
    },
    "Iron Man": {
        "surface": "#1a0c0d", "accent": "#ff5b51", "secondary": "#ffcc71",
        "icon": "mdi.hexagon-outline", "tagline": "Reactor rings and gold sparks",
    },
    "Spider-Man": {
        "surface": "#110c1b", "accent": "#ff4e62", "secondary": "#539dff",
        "icon": "mdi.spider-web", "tagline": "Web lines and a swinging mask",
    },
    "Robin": {
        "surface": "#101810", "accent": "#86d77c", "secondary": "#ffcb72",
        "icon": "mdi.feather", "tagline": "A staff vault over a rain-lit rooftop",
    },
    "Doctor Strange": {
        "surface": "#190e14", "accent": "#f7aa4d", "secondary": "#40dfc5",
        "icon": "mdi.creation", "tagline": "A sorcerer opens a spinning amber portal",
    },
    "None": {
        "surface": "#0b0b0b",
        "accent": "#d0d0d0",
        "secondary": "#999999",
        "icon": "mdi.circle-off-outline",
        "tagline": "Clean dark pill with no theme animation",
    },
}

THEMES = {
    name: (info["surface"], info["accent"])
    for name, info in THEME_PROFILES.items()
}


def resolve_theme_name(name: str | None) -> str:
    if name in THEME_PROFILES:
        return name
    aliases = {"Ember": "Solar Flare", "Orchid": "Cyberpunk", "DC": "Robin",
               "Robben": "Robin", "Marvel": "Doctor Strange", "Dr. Strange": "Doctor Strange"}
    return aliases.get(name or "", "None")


def rgba(hex_color: str, alpha: float) -> str:
    """Convert a hex color to an rgba(...) CSS string with alpha in [0, 1]."""
    color = QColor(hex_color)
    if not color.isValid():
        color = QColor("#60a5fa")
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {max(0, min(255, round(alpha * 255)))})"


def mix_hex(base_hex: str, overlay_hex: str, weight: float) -> str:
    """Linearly blend two hex colors; weight=0 returns base, weight=1 returns overlay."""
    base = QColor(base_hex)
    over = QColor(overlay_hex)
    if not base.isValid():
        base = QColor("#0e1016")
    if not over.isValid():
        over = QColor("#ffffff")
    t = max(0.0, min(1.0, weight))
    r = round(base.red() * (1 - t) + over.red() * t)
    g = round(base.green() * (1 - t) + over.green() * t)
    b = round(base.blue() * (1 - t) + over.blue() * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def lyric_text_color(accent_hex: str) -> QColor:
    """Return a high-contrast luminous tint from accent_hex so lyrics stay readable on any dark theme."""
    c = QColor(accent_hex)
    if not c.isValid():
        return QColor("#dbeafe")
    # Blend toward crisp alabaster so even deep reds/blues keep high contrast (>7:1)
    bright = QColor(mix_hex(c.name(), "#f8fafc", 0.68))
    if bright.lightness() < 205:
        bright = QColor(mix_hex(bright.name(), "#ffffff", 0.45))
    return bright


def theme_tokens(surface_hex: str, accent_hex: str) -> dict:
    """Derive Arctic Cyan / dark carbon slate UI tokens from a surface and accent color."""
    surface = QColor(surface_hex)
    accent = QColor(accent_hex)
    s_hex = mix_hex(surface.name() if surface.isValid() else "#0B0F17", "#0B0F17", 0.45)
    a_hex = accent.name() if accent.isValid() else "#00E5FF"
    return {
        "bg": s_hex,
        "bg_elevated": mix_hex(s_hex, "#131A26", 0.45),
        "bg_card": mix_hex(s_hex, "#182233", 0.55),
        "bg_input": "#090D14",
        "bg_hover": mix_hex("#131A26", "#00E5FF", 0.12),
        "bg_selected": mix_hex("#131A26", a_hex, 0.24),
        "border": "#1E293B",
        "border_strong": "rgba(0, 229, 255, 95)",
        "accent": a_hex,
        "accent_soft": rgba(a_hex, 0.20),
        "accent_hover": mix_hex(a_hex, "#3B82F6", 0.35),
        "accent_text": "#06101B" if QColor(a_hex).lightness() > 125 else "#F0F6FC",
        "text": "#F0F6FC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#8B9BB4",
    }
