# =============================================================================
# Project     : Password Studio
# File        : test_theme.py
# Description : Checks Indigo asset generation and loading.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Check Indigo asset generation and loading."""

import re
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtCore import Qt, qInstallMessageHandler
from PySide6.QtWidgets import QApplication, QCheckBox

from password_studio.theme import apply_theme, load_icon, load_stylesheet, theme_name

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/password_studio/assets"


def test_packaged_assets_match_indigo_build(tmp_path):
    subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "design/indigo/build_theme.py"),
            "--out",
            str(tmp_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )

    # The word list lives in assets too but is not built from the Indigo tokens.
    bundled = {
        path.relative_to(ASSETS)
        for path in ASSETS.rglob("*")
        if path.is_file() and path.relative_to(ASSETS).parts[0] != "wordlist"
    }
    regenerated = {
        path.relative_to(tmp_path) for path in tmp_path.rglob("*") if path.is_file()
    }
    assert bundled == regenerated
    for relative in bundled:
        assert (ASSETS / relative).read_text(encoding="utf-8") == (
            tmp_path / relative
        ).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def qt_app():
    return QApplication.instance() or QApplication(
        ["password-studio", "-platform", "offscreen"]
    )


def test_unknown_icon_name_has_a_clear_error():
    with pytest.raises(FileNotFoundError, match="Unknown Indigo icon 'missing'"):
        load_icon("missing", "light")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_theme_applies_and_loads_icons(qt_app, theme):
    messages = []
    previous_handler = qInstallMessageHandler(
        lambda _kind, _context, message: messages.append(message)
    )
    try:
        apply_theme(qt_app, theme)
        switch = QCheckBox()
        switch.setProperty("role", "switch")
        switch.setChecked(True)
        assert not switch.grab().isNull()

        stylesheet = load_stylesheet(theme)
        references = re.findall(r'url\("([^"]+)"\)', stylesheet)
        assert len(references) == 8
        assert all(Path(reference).is_file() for reference in references)
        for icon in (ASSETS / "icons" / theme).glob("*.svg"):
            assert not load_icon(icon.stem, theme).pixmap(16, 16).isNull(), icon.name
    finally:
        qInstallMessageHandler(previous_handler)
    assert not any("stylesheet" in message.lower() for message in messages)


@pytest.mark.parametrize(
    ("scheme", "expected"),
    [
        (Qt.ColorScheme.Light, "light"),
        (Qt.ColorScheme.Dark, "dark"),
        (Qt.ColorScheme.Unknown, "light"),
    ],
)
def test_system_color_scheme_mapping(scheme, expected):
    assert theme_name(scheme) == expected
