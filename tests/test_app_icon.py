# =============================================================================
# Project     : Password Studio
# File        : test_app_icon.py
# Description : Verify that the packaged icon loads at application startup.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Verify that the packaged icon loads at application startup."""

import importlib.util
import os
import subprocess
import sys
import tomllib
from importlib.resources import files
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtWidgets import QApplication

from password_studio import app as app_module

NAME = "B-keyhole-shield"
SIZES = (16, 24, 32, 48, 64, 128, 256)
ROOT = Path(__file__).resolve().parents[1]
# Qt picks SIMD code paths by host CPU, and they round antialiased edges and
# alpha conversions slightly differently, so GitHub runners with another CPU
# produce pixels a few levels off. Real drift from an SVG edit is far larger.
PIXEL_TOLERANCE = 4


def _max_channel_diff(first: QImage, second: QImage) -> int:
    """Largest per-channel difference, compared in premultiplied ARGB."""
    fmt = QImage.Format.Format_ARGB32_Premultiplied
    first, second = first.convertToFormat(fmt), second.convertToFormat(fmt)
    assert first.size() == second.size()
    pairs = zip(bytes(first.constBits()), bytes(second.constBits()), strict=True)
    return max((abs(a - b) for a, b in pairs), default=0)


def _load_icon_builder():
    spec = importlib.util.spec_from_file_location(
        "build_icons", ROOT / "design/build_icons.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_icon_package_data_and_ico_frames():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = config["tool"]["setuptools"]["package-data"]["password_studio"]
    package = Path(str(files("password_studio")))
    declared = {
        path.relative_to(package).as_posix()
        for pattern in patterns
        if pattern.startswith("app_icon/")
        for path in package.glob(pattern)
    }
    assert declared == {
        f"app_icon/{NAME}.svg",
        f"app_icon/{NAME}-16.svg",
        f"app_icon/{NAME}-24.svg",
        f"app_icon/{NAME}.ico",
        *(f"app_icon/png/{NAME}-{size}.png" for size in SIZES),
    }

    reader = QImageReader(str(package / f"app_icon/{NAME}.ico"))
    assert reader.imageCount() == len(SIZES)
    for index, size in enumerate(SIZES):
        assert reader.jumpToImage(index)
        frame = reader.read()
        assert (frame.width(), frame.height()) == (size, size)
        png = QImage(str(package / f"app_icon/png/{NAME}-{size}.png"))
        assert _max_channel_diff(frame, png) <= PIXEL_TOLERANCE, size


def test_committed_icon_exports_match_svg_sources():
    builder = _load_icon_builder()
    assets = ROOT / "src/password_studio/app_icon"
    for size in SIZES:
        source = f"{NAME}-{size}.svg" if size in (16, 24) else f"{NAME}.svg"
        rendered = builder.render((assets / source).read_text(encoding="utf-8"), size)
        png = QImage(str(assets / f"png/{NAME}-{size}.png"))
        assert _max_channel_diff(rendered, png) <= PIXEL_TOLERANCE, size


def test_non_windows_main_sets_both_icons_before_show(monkeypatch):
    qt_app = QApplication.instance() or QApplication(
        ["password-studio", "-platform", "offscreen"]
    )
    window = app_module.MainWindow()
    steps = Mock()
    steps.create_app.return_value = qt_app
    monkeypatch.setattr(app_module, "sys", SimpleNamespace(platform="linux", argv=[]))
    monkeypatch.setattr(app_module, "ctypes", SimpleNamespace(OleDLL=steps.load_dll))
    monkeypatch.setattr(app_module, "QApplication", steps.create_app)
    monkeypatch.setattr(app_module, "MainWindow", lambda: window)
    monkeypatch.setattr(app_module, "CopySession", Mock())
    monkeypatch.setattr(app_module, "apply_theme", Mock())
    monkeypatch.setattr(qt_app, "clipboard", Mock())

    def check_icons():
        application_icon = qt_app.windowIcon()
        window_icon = window.windowIcon()
        expected_sizes = [(size, size) for size in SIZES]
        assert [
            (size.width(), size.height()) for size in window_icon.availableSizes()
        ] == expected_sizes
        assert window_icon.cacheKey() == application_icon.cacheKey()
        assert not window_icon.pixmap(16, 16).isNull()

    show = Mock(side_effect=check_icons)
    monkeypatch.setattr(window, "show", show)
    monkeypatch.setattr(qt_app, "exec", lambda: 0)
    previous_icon = qt_app.windowIcon()
    previous_name = qt_app.applicationName()
    previous_style = qt_app.style().objectName()
    try:
        assert app_module.main() == 0
        steps.create_app.assert_called_once_with([])
        steps.load_dll.assert_not_called()
        show.assert_called_once_with()
    finally:
        window.close()
        window.deleteLater()
        qt_app.setWindowIcon(previous_icon)
        qt_app.setApplicationName(previous_name)
        qt_app.setStyle(previous_style)


def test_icon_generator_check_reports_drift_without_writing(tmp_path):
    command = [sys.executable, "-B", str(ROOT / "design/build_icons.py")]

    def check(*args):
        return subprocess.run(
            [*command, "--check", *args], capture_output=True, text=True, timeout=15
        )

    # Byte-exact checks only hold on one host: compare against exports made
    # here, not the committed ones (test_committed_icon_exports_match_svg_sources).
    missing_dir = tmp_path / "absent"
    result = check("--out", str(missing_dir))
    assert result.returncode == 1
    assert "Missing icon export:" in result.stderr
    assert not missing_dir.exists()

    subprocess.run([*command, "--out", str(tmp_path)], check=True, timeout=15)
    assert check("--out", str(tmp_path)).returncode == 0
    different = tmp_path / f"{NAME}.ico"
    different.write_bytes(b"unexpected fixture bytes")
    missing_png = tmp_path / "png" / f"{NAME}-16.png"
    missing_png.unlink()
    before = {
        path.relative_to(tmp_path): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in tmp_path.rglob("*")
        if path.is_file()
    }
    result = check("--out", str(tmp_path))
    assert result.returncode == 1
    assert f"Different icon export: {different}" in result.stderr
    assert f"Missing icon export: {missing_png}" in result.stderr
    assert {
        path.relative_to(tmp_path): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in tmp_path.rglob("*")
        if path.is_file()
    } == before


def _patch_app_startup(monkeypatch, steps, shell32):
    steps.load_dll.return_value = shell32
    monkeypatch.setattr(app_module, "sys", SimpleNamespace(platform="win32", argv=[]))
    monkeypatch.setattr(
        app_module,
        "ctypes",
        SimpleNamespace(
            OleDLL=steps.load_dll,
            c_wchar_p=app_module.ctypes.c_wchar_p,
            c_long=app_module.ctypes.c_long,
        ),
    )

    qt_app = steps.create_app.return_value
    qt_app.exec.return_value = 7
    window = steps.create_window.return_value
    monkeypatch.setattr(app_module, "QApplication", steps.create_app)
    monkeypatch.setattr(app_module, "MainWindow", steps.create_window)
    monkeypatch.setattr(app_module, "PasswordClipboard", Mock())
    monkeypatch.setattr(app_module, "CopySession", Mock())
    monkeypatch.setattr(app_module, "apply_theme", Mock())
    monkeypatch.setattr(app_module, "QObject", Mock())
    monkeypatch.setattr(app_module, "QIcon", Mock())
    return qt_app, window


@pytest.mark.parametrize("error", [OSError, AttributeError, None])
def test_main_starts_when_windows_app_id_setup_fails(monkeypatch, error):
    steps = Mock()
    if error is OSError:
        steps.set_app_id.side_effect = OSError("AppUserModelID call failed")
        shell32 = SimpleNamespace(
            SetCurrentProcessExplicitAppUserModelID=steps.set_app_id
        )
    elif error is AttributeError:
        shell32 = SimpleNamespace()
    else:
        steps.set_app_id.return_value = -2147024891  # E_ACCESSDENIED
        shell32 = SimpleNamespace(
            SetCurrentProcessExplicitAppUserModelID=steps.set_app_id
        )
    qt_app, window = _patch_app_startup(monkeypatch, steps, shell32)

    assert app_module.main() == 7
    expected_shell32 = Path(
        os.environ.get("SystemRoot", "C:\\Windows"), "System32", "shell32.dll"
    )
    assert steps.mock_calls[0] == call.load_dll(str(expected_shell32))
    if error is not AttributeError:
        steps.set_app_id.assert_called_once_with("MohamedNabel.PasswordStudio")
    steps.create_app.assert_called_once_with([])
    steps.create_window.assert_called_once_with()
    window.show.assert_called_once_with()
    qt_app.exec.assert_called_once_with()
