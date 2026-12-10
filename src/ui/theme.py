"""Dark and light Qt stylesheets."""

from enum import StrEnum


class Theme(StrEnum):
    DARK = "dark"
    LIGHT = "light"


PALETTES: dict[Theme, dict[str, str]] = {
    Theme.DARK: {
        "bg": "#1e1f22",
        "panel": "#2b2d31",
        "text": "#f2f3f5",
        "muted": "#a8abb2",
        "accent": "#5aa9ff",
        "record": "#ff5c5c",
        "border": "#3c3f45",
    },
    Theme.LIGHT: {
        "bg": "#f7f7f9",
        "panel": "#ffffff",
        "text": "#1b1c1f",
        "muted": "#5c6069",
        "accent": "#0a62c9",
        "record": "#c62828",
        "border": "#d4d6db",
    },
}


def stylesheet(theme: Theme) -> str:
    p = PALETTES[theme]
    return f"""
    QMainWindow, QWidget {{ background: {p["bg"]}; color: {p["text"]}; font-size: 11pt; }}
    QToolBar {{ background: {p["panel"]}; border-bottom: 1px solid {p["border"]}; spacing: 6px;
                padding: 4px; }}
    QToolButton {{ background: transparent; color: {p["text"]}; padding: 6px 10px;
                   border-radius: 4px; }}
    QToolButton:hover {{ background: {p["border"]}; }}
    QToolButton:checked {{ background: {p["record"]}; color: #ffffff; }}
    QToolButton:disabled {{ color: {p["muted"]}; }}
    QStatusBar {{ background: {p["panel"]}; color: {p["muted"]};
                  border-top: 1px solid {p["border"]}; }}
    QPlainTextEdit#resultView {{ background: {p["panel"]}; color: {p["text"]};
                                 border: 1px solid {p["border"]}; border-radius: 4px;
                                 font-family: Consolas, monospace; padding: 4px; }}
    QComboBox {{ background: {p["panel"]}; color: {p["text"]}; border: 1px solid {p["border"]};
                 border-radius: 4px; padding: 3px 8px; }}
    QComboBox QAbstractItemView, QMenu {{ background: {p["panel"]}; color: {p["text"]};
                 selection-background-color: {p["accent"]}; selection-color: #ffffff; }}
    QLabel#infoLabel {{ color: {p["muted"]}; padding: 8px; }}
    """


def waveform_colors(theme: Theme) -> tuple[str, str]:
    """(background, wave) colors for the waveform view."""
    p = PALETTES[theme]
    return p["panel"], p["accent"]
