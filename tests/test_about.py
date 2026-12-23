# =============================================================================
# Project     : Password Studio
# File        : test_about.py
# Description : Checks the About window, the developer logo and its packaging.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Check the About window, the developer logo and its packaging."""

import hashlib
import tomllib
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from password_studio import __version__, about
from password_studio.main_window import MainWindow
from password_studio.theme import apply_theme

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "src/password_studio/brand"
# SHA-256 of the brand kit v1.2 files these copies were taken from:
# mn-mark.svg (light) and mn-mark-inverse.svg (dark). Hashed with LF line
# endings, so a CRLF checkout gives the same result.
BRAND_KIT_SHA256 = {
    "mn-logo-dark.svg": "4cb33ae6998d29b85b7ee05f18c596185808abfd68b70e314262ed92d4ab7f13",
    "mn-logo-light.svg": "46cbc46687fa5dd32501abcb6425b13bfc9f35c7a1abbf86d2c2cc7410d85784",
}
# Line color of each logo file: paper on dark, ink on light.
LETTER_COLOR = {"dark": "#F6F1E7", "light": "#101B2D"}
NODE_COLOR = "#E8A33D"


@pytest.fixture(scope="module")
def qt_app():
    return QApplication.instance() or QApplication(
        ["password-studio", "-platform", "offscreen"]
    )


@pytest.fixture
def window(qt_app):
    apply_theme(qt_app, "light")
    created = MainWindow()
    yield created
    created.close()
    created.deleteLater()


@pytest.fixture
def dialog(window, qt_app):
    created = about.AboutDialog(window)
    created.show()
    qt_app.processEvents()
    yield created
    created.close()
    created.deleteLater()


def logo_colors(logo: QWidget) -> set[str]:
    """Return the opaque pixel colors the logo widget paints."""
    image = logo.grab().toImage()
    return {
        image.pixelColor(x, y).name().upper()
        for x in range(image.width())
        for y in range(image.height())
        if image.pixelColor(x, y).alpha() == 255
    }


@pytest.mark.parametrize("name", sorted(BRAND_KIT_SHA256))
def test_logo_files_match_brand_kit(name):
    data = (BRAND / name).read_bytes().replace(b"\r\n", b"\n")
    digest = hashlib.sha256(data).hexdigest()
    assert digest == BRAND_KIT_SHA256[name]


def test_logo_files_are_packaged():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = config["tool"]["setuptools"]["package-data"]["password_studio"]
    package = ROOT / "src/password_studio"
    declared = {
        path.name
        for pattern in patterns
        if pattern.startswith("brand/")
        for path in package.glob(pattern)
    }
    assert declared == set(BRAND_KIT_SHA256)
    script = (ROOT / "scripts/build_windows.ps1").read_text(encoding="utf-8")
    assert '"--include-data-dir=$package/brand=password_studio/brand"' in script
    assert "foreach ($directory in 'assets', 'app_icon', 'brand')" in script
    assert f"'--product-version={__version__}'" in script
    assert f"'--file-version={__version__}'" in script


def test_about_button_opens_the_about_window(window, monkeypatch):
    opened = []
    monkeypatch.setattr(about.AboutDialog, "exec", lambda self: opened.append(self))
    window.about_button.click()
    assert len(opened) == 1
    assert window.about_button.accessibleName() == "About Password Studio"
    assert window.about_button.toolTip()


def test_password_controls_keep_the_first_focus(window, qt_app):
    window.show()
    window.activateWindow()
    qt_app.processEvents()
    assert qt_app.focusWidget() is window.show_button


def test_about_comes_after_clear_in_tab_order(window, qt_app):
    window.recent_toggle.setChecked(True)
    window.set_recent_count(1)
    window.show()
    window.clear_button.setFocus()
    qt_app.processEvents()
    window.focusNextChild()
    qt_app.processEvents()
    assert qt_app.focusWidget() is window.about_button


def test_about_shows_version_features_updates_and_links(dialog, monkeypatch):
    texts = [label.text() for label in dialog.findChildren(QLabel)]
    assert f"Version {__version__}" in texts
    assert f"LATEST UPDATES (V{__version__})" in texts
    assert "•  Clarified clipboard and Recent cleanup" in texts
    assert "•  Clarified the strength estimate" in texts
    assert "•  Strength estimate in bits, with a warning under 12 characters." in texts
    assert (
        "•  The clipboard clears 30 seconds after copying, only if "
        "Password Studio still owns the copied content." in texts
    )
    assert (
        "•  Recent is never saved to disk and clears after 5 minutes "
        "of inactivity or normal exit." in texts
    )
    assert "•  Passphrases of 4 to 10 random words." in texts
    assert about.UPDATES == (
        "Clarified clipboard and Recent cleanup",
        "Clarified the strength estimate",
    )
    assert [name for name, _ in about.LINKS] == ["GitHub", "LinkedIn", "Website"]
    assert dict(about.LINKS) == {
        "GitHub": "https://github.com/mohamednabel91",
        "LinkedIn": "https://www.linkedin.com/in/mohamed-nabel-abdeldayem-b80174a5/",
        "Website": "https://mohamed-nabel.pages.dev/",
    }
    assert not any("wa.me" in url for _, url in about.LINKS)
    assert "Developed by Mohamed Nabel" in texts
    assert about.ROLE in texts
    assert "© 2026 Mohamed Nabel" in texts
    assert 4 <= len(about.FEATURES) <= 6
    opened = []
    monkeypatch.setattr(
        about.QDesktopServices, "openUrl", lambda url: opened.append(url.toString())
    )
    for name, url in about.LINKS:
        dialog.link_buttons[name].click()
        assert opened[-1] == url


def test_developer_logo_size_name_and_placement(dialog):
    logo = dialog.findChild(QWidget, "aboutLogo")
    assert logo is not None
    assert logo.isVisible()
    assert logo.accessibleName() == "Mohamed Nabel logo"
    assert logo.size() == about.DEVELOPER_LOGO_SIZE
    assert logo.width() == logo.height() == 40
    name = dialog.developer_name
    logo_box = logo.geometry().translated(
        logo.parentWidget().mapTo(dialog, logo.pos()) - logo.pos()
    )
    name_box = name.geometry().translated(
        name.parentWidget().mapTo(dialog, name.pos()) - name.pos()
    )
    assert logo_box.right() < name_box.left()


@pytest.mark.parametrize(
    ("scheme", "theme"),
    [(Qt.ColorScheme.Dark, "dark"), (Qt.ColorScheme.Light, "light")],
)
def test_developer_logo_follows_the_theme(dialog, scheme, theme):
    dialog._on_color_scheme_changed(scheme)
    assert dialog.logo_theme == theme
    colors = logo_colors(dialog.developer_logo)
    assert LETTER_COLOR[theme] in colors
    assert NODE_COLOR in colors
    assert "#E4572E" not in colors
