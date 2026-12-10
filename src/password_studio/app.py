# =============================================================================
# Project     : Password Studio
# File        : app.py
# Description : Start the Password Studio desktop application.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Start the Password Studio desktop application."""

import ctypes
import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from password_studio.clipboard import PasswordClipboard
from password_studio.main_window import MainWindow
from password_studio.recent import CopySession
from password_studio.theme import apply_theme, theme_name

_APP_USER_MODEL_ID = "MohamedNabel.PasswordStudio"
_ICON_PATH = Path(__file__).resolve().with_name("app_icon") / "B-keyhole-shield.ico"


def _set_windows_app_id() -> None:
    if sys.platform != "win32":
        return
    # Load the system copy by full path so the search cannot pick up a
    # same-named DLL from the application or the current directory.
    shell32_path = Path(
        os.environ.get("SystemRoot", "C:\\Windows"), "System32", "shell32.dll"
    )
    try:
        set_app_id = ctypes.OleDLL(
            str(shell32_path)
        ).SetCurrentProcessExplicitAppUserModelID
        set_app_id.argtypes = (ctypes.c_wchar_p,)
        set_app_id.restype = ctypes.c_long
        hresult = set_app_id(_APP_USER_MODEL_ID)
        if hresult != 0:
            # Taskbar grouping is optional for startup.
            return
    except (OSError, AttributeError):
        # Taskbar grouping is optional for startup.
        return


def main() -> int:
    """Run the desktop application's event loop."""
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName("Password Studio")
    icon = QIcon(str(_ICON_PATH))
    app.setWindowIcon(icon)
    app.setStyle("Fusion")

    def update_theme(scheme: Qt.ColorScheme) -> None:
        apply_theme(app, theme_name(scheme))

    style_hints = app.styleHints()
    update_theme(style_hints.colorScheme())

    window = MainWindow()
    window.setWindowIcon(icon)
    clipboard = PasswordClipboard(app.clipboard(), window)
    CopySession(app, window, clipboard)
    window.show()
    theme_connection = style_hints.colorSchemeChanged.connect(update_theme)
    try:
        return app.exec()
    finally:
        QObject.disconnect(theme_connection)
