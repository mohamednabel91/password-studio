# =============================================================================
# Project     : Password Studio
# File        : app.py
# Description : Start the Password Studio desktop application.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Start the Password Studio desktop application."""

import sys

from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import QApplication

from password_studio.clipboard import PasswordClipboard
from password_studio.main_window import MainWindow
from password_studio.recent import CopySession
from password_studio.theme import apply_theme, theme_name


def main() -> int:
    """Run the desktop application's event loop."""
    app = QApplication(sys.argv)
    app.setApplicationName("Password Studio")
    app.setStyle("Fusion")

    def update_theme(scheme: Qt.ColorScheme) -> None:
        apply_theme(app, theme_name(scheme))

    style_hints = app.styleHints()
    update_theme(style_hints.colorScheme())

    window = MainWindow()
    clipboard = PasswordClipboard(app.clipboard(), window)
    CopySession(app, window, clipboard)
    window.show()
    theme_connection = style_hints.colorSchemeChanged.connect(update_theme)
    try:
        return app.exec()
    finally:
        QObject.disconnect(theme_connection)
