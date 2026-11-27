# app_styles.py
from themes import rgba


def get_stylesheet(accent_color: str = "#8bb6ff") -> str:
    """Stylesheet for the floating Dynamic Island overlay widgets."""
    accent_hover = rgba(accent_color, 0.24)
    return f"""
    QWidget#IslandWidget {{
        background-color: transparent;
        border: none;
    }}

    QLabel {{
        color: #f5f7ff;
        font-family: 'Segoe UI Variable Display', 'Segoe UI', sans-serif;
    }}

    QLabel#TitleLabel {{
        font-size: 13px;
        font-weight: 600;
        color: #f7f9ff;
    }}

    QLabel#SubtitleLabel {{
        font-size: 11px;
        color: #9aa7c2;
    }}

    QLabel#IconLabel {{
        background-color: transparent;
        font-size: 16px;
    }}

    QPushButton#MediaButton {{
        background-color: transparent;
        color: #f5f7ff;
        border-radius: 15px;
        border: 1px solid transparent;
        width: 30px;
        height: 30px;
        padding: 2px;
    }}

    QPushButton#MediaButton:hover {{
        background-color: rgba(255, 255, 255, 28);
        border: 1px solid rgba(255, 255, 255, 24);
    }}

    QPushButton#MediaButton:pressed {{
        background-color: rgba(255, 255, 255, 48);
    }}

    QLabel#PerfLabel {{
        font-size: 11px;
        color: #d6deef;
        font-weight: 600;
    }}

    QPushButton#ActionButton {{
        background-color: rgba(255, 255, 255, 18);
        color: #f5f7ff;
        border-radius: 16px;
        border: 1px solid rgba(255, 255, 255, 24);
        font-family: 'Segoe UI Variable Text', 'Segoe UI', sans-serif;
        font-size: 12px;
        font-weight: 600;
        padding: 4px 12px;
    }}

    QPushButton#ActionButton:hover {{
        background-color: {accent_hover};
        border: 1px solid {rgba(accent_color, 0.55)};
    }}

    QPushButton#ActionButton:pressed {{
        background-color: rgba(255, 255, 255, 48);
    }}

    QPushButton#ControlBall {{
        background-color: #151822;
        color: white;
        border-radius: 20px;
        border: 1.2px solid rgba(255, 255, 255, 48);
        width: 40px;
        height: 40px;
        font-size: 20px;
    }}

    QPushButton#ControlBall:hover {{
        background-color: #242b3d;
        border: 1.5px solid {rgba(accent_color, 0.85)};
    }}

    QPushButton#NavButton {{
        background-color: rgba(255, 255, 255, 12);
        color: #cbd4e6;
        border: 1px solid rgba(255, 255, 255, 18);
        border-radius: 14px;
        font-size: 14px;
        font-weight: 700;
        min-width: 28px;
        min-height: 28px;
        padding: 0px 6px;
    }}

    QPushButton#NavButton:hover {{
        color: #ffffff;
        background-color: rgba(255, 255, 255, 28);
        border-color: rgba(255, 255, 255, 40);
    }}
    """
