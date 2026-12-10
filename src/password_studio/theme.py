# =============================================================================
# Project     : Password Studio
# File        : theme.py
# Description : Load the installed Indigo stylesheets and icons.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Load the installed Indigo stylesheets and icons."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

_ASSETS = Path(__file__).resolve().parent / "assets"
_ASSET_MARKER = "__INDIGO_ASSETS__"


def theme_name(scheme: Qt.ColorScheme) -> str:
    """Choose the Indigo theme for a Qt color scheme."""
    return "dark" if scheme == Qt.ColorScheme.Dark else "light"


def load_stylesheet(theme: str) -> str:
    """Read a theme and resolve its icon paths against the installed package."""
    qss = (_ASSETS / f"{theme}.qss").read_text(encoding="utf-8")
    return qss.replace(_ASSET_MARKER, _ASSETS.as_posix())


def load_icon(name: str, theme: str) -> QIcon:
    """Load a named SVG for the selected theme."""
    path = _ASSETS / "icons" / theme / f"{name}.svg"
    if not path.is_file():
        raise FileNotFoundError(f"Unknown Indigo icon {name!r} for theme {theme!r}")
    return QIcon(str(path))


def apply_theme(app: QApplication, theme: str) -> None:
    """Apply the selected Indigo stylesheet to the application."""
    app.setStyleSheet(load_stylesheet(theme))
