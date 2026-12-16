# =============================================================================
# Project     : Password Studio
# File        : test_main_window.py
# Description : Checks the Indigo window states, generator wiring and keyboard order.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Check the Indigo window states, generator wiring and keyboard order."""

import json
import os
from pathlib import Path
from string import punctuation
from time import perf_counter

import pytest
from PySide6.QtCore import QEvent, Qt, qInstallMessageHandler
from PySide6.QtGui import QIcon, QKeyEvent
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QLabel

from password_studio import main_window
from password_studio.generator import SHELL_SAFE_SYMBOLS, strength_bits
from password_studio.main_window import (
    MASK_CHARACTER,
    WORD_JOINER,
    WRAP_POINT,
    MainWindow,
)
from password_studio.theme import apply_theme

TOKENS = Path(__file__).resolve().parents[1] / "design/indigo/indigo.tokens.json"

# The offscreen platform ships no fonts; without real ones text metrics are
# placeholders and width checks mean nothing. Set before any QApplication exists.
WINDOWS_FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
if WINDOWS_FONTS.is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", str(WINDOWS_FONTS))
HAS_REAL_FONTS = Path(os.environ.get("QT_QPA_FONTDIR", "")).is_dir()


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


def shown_text(window: MainWindow) -> str:
    return window.password_label.text().replace(WRAP_POINT, "")


def character_count_texts(window: MainWindow) -> list[str]:
    """Return every visible label text that reports a character count."""
    return [
        label.text()
        for label in window.findChildren(QLabel)
        if "characters" in label.text() and label.text()[0].isdigit()
    ]


def test_opens_with_the_approved_defaults(window):
    assert window.length_slider.value() == 16
    assert len(window.current_password()) == 16
    assert window.options() == {
        "symbols": True,
        "shell_safe": True,
        "avoid_ambiguous": False,
    }
    assert window.strength_label.text() == "Strength estimate ≈ 96 bits"
    assert window.length_value.text() == "16 characters"
    assert character_count_texts(window) == ["16 characters"]
    assert window.warning.isHidden()
    assert window.options_body.isHidden()
    assert window.recent_body.isHidden()
    assert not window.options_summary.isHidden()
    assert window.recent_count.isHidden()
    assert not window.clear_button.isEnabled()
    assert not window.recent_empty.isHidden()
    assert window.copy_notice.isHidden()
    assert window.width() == 400
    assert window.minimumWidth() == 380


def test_password_field_is_display_only_and_hidden(window):
    label = window.password_label
    assert label.textInteractionFlags() == Qt.TextInteractionFlag.NoTextInteraction
    assert label.contextMenuPolicy() == Qt.ContextMenuPolicy.NoContextMenu
    assert label.focusPolicy() == Qt.FocusPolicy.NoFocus
    assert label.textFormat() == Qt.TextFormat.PlainText
    assert shown_text(window) == MASK_CHARACTER * 16
    assert window.current_password() not in label.accessibleDescription()


def test_show_button_reveals_and_hides_the_value(window):
    window.show_button.setChecked(True)
    assert shown_text(window) == window.current_password()
    assert window.show_button.accessibleName() == "Hide password"
    window.hide_password()
    assert shown_text(window) == MASK_CHARACTER * 16
    assert window.show_button.accessibleName() == "Show password"


def test_strength_row_shows_bits_without_the_character_count(window):
    assert window.strength_label.text() == "Strength estimate ≈ 96 bits"
    assert "characters" not in window.strength_label.text()
    window.length_slider.setValue(20)
    assert "characters" not in window.strength_label.text()
    assert window.strength_label.text().endswith("bits")
    assert character_count_texts(window) == ["20 characters"]


@pytest.mark.parametrize(("length", "warned"), [(8, True), (11, True), (12, False)])
def test_short_length_warning(window, length, warned):
    window.length_slider.setValue(length)
    assert window.warning.isHidden() is not warned


@pytest.mark.parametrize("length", [8, 12, 16, 40, 64])
@pytest.mark.parametrize(
    ("symbols", "shell_safe", "avoid_ambiguous"),
    [(True, True, False), (True, False, False), (False, True, True)],
)
def test_strength_text_matches_generator(
    window, length, symbols, shell_safe, avoid_ambiguous
):
    window.symbols_row.switch.setChecked(symbols)
    window.shell_safe_row.switch.setChecked(shell_safe)
    window.look_alikes_row.switch.setChecked(avoid_ambiguous)
    window.length_slider.setValue(length)
    bits = strength_bits(
        length,
        symbols=symbols,
        shell_safe=shell_safe,
        avoid_ambiguous=avoid_ambiguous,
    )
    assert window.strength_label.text() == f"Strength estimate ≈ {round(bits)} bits"
    assert len(window.current_password()) == length


def test_symbols_off_disables_shell_safe_but_keeps_its_choice(window):
    window.symbols_row.switch.setChecked(False)
    assert not window.shell_safe_row.isEnabled()
    assert window.shell_safe_row.switch.isChecked()
    assert window.shell_safe_row.hint.text() == "turn on Symbols to use"
    assert window.options_summary.isHidden()
    assert not set(window.current_password()) & set(punctuation)

    window.symbols_row.switch.setChecked(True)
    assert window.shell_safe_row.isEnabled()
    assert set(window.current_password()) & set(punctuation) <= set(SHELL_SAFE_SYMBOLS)


def test_option_change_generates_at_once(window, monkeypatch):
    calls = []
    real = main_window.generate_password
    monkeypatch.setattr(
        main_window,
        "generate_password",
        lambda *args, **kwargs: calls.append(kwargs) or real(*args, **kwargs),
    )
    window.look_alikes_row.switch.setChecked(True)
    assert len(calls) == 1
    assert calls[0]["avoid_ambiguous"] is True


def test_length_changes_wait_then_generate_once(window, monkeypatch):
    calls = []
    real = main_window.generate_password
    monkeypatch.setattr(
        main_window,
        "generate_password",
        lambda *args, **kwargs: calls.append(args) or real(*args, **kwargs),
    )
    for length in (17, 18, 19, 20):
        window.length_slider.setValue(length)
    assert calls == []
    assert character_count_texts(window) == ["20 characters"]
    assert window.length_value.text() == "20 characters"
    bits = strength_bits(20, symbols=True, shell_safe=True, avoid_ambiguous=False)
    assert window.strength_label.text() == f"Strength estimate ≈ {round(bits)} bits"

    assert len(window.current_password()) == 20
    assert len(calls) == 1
    window.flush_pending()
    assert len(calls) == 1


def test_slider_waits_before_regenerating_on_timer(window):
    fired_at = []
    signal = window._regenerate_timer.timeout
    signal.connect(lambda: fired_at.append(perf_counter()))
    timeout = QSignalSpy(signal)
    before = window._password
    started = perf_counter()
    window.length_slider.setValue(20)
    assert window._password == before
    assert not fired_at

    QTest.qWait(125)
    if perf_counter() - started < 0.245:
        assert not fired_at
        assert window._password == before
    assert fired_at or timeout.wait(3_000)
    assert len(fired_at) == 1
    assert fired_at[0] - started >= 0.245
    assert len(window._password) == 20


def test_message_icons_render_at_widget_scale(window):
    for widget, size in (
        (window.warning.icon, 16),
        (window.copy_notice.icon, 16),
        (window.copy_failure.icon, 16),
        (window.recent_note_icon, 14),
    ):
        assert (widget.width(), widget.height()) == (size, size)
        assert isinstance(widget._icon, QIcon)
        pixmap = widget.grab()
        assert not pixmap.isNull()
        assert pixmap.devicePixelRatio() == widget.devicePixelRatioF()
        assert abs(pixmap.width() - size * widget.devicePixelRatioF()) <= 1
        image = pixmap.toImage()
        assert any(
            image.pixel(x, y) != image.pixel(0, 0)
            for y in range(image.height())
            for x in range(image.width())
        )


def test_copy_flushes_pending_length_before_signalling(window):
    seen = []
    window.copy_requested.connect(lambda: seen.append(window._password))
    window.length_slider.setValue(30)
    window.copy_button.click()
    assert [len(value) for value in seen] == [30]


def test_clear_and_recent_count_hooks(window):
    cleared = []
    window.clear_requested.connect(lambda: cleared.append(True))
    window.set_recent_count(2)
    assert not window.recent_count.isHidden()
    assert window.recent_count.text() == "2"
    assert window.clear_button.isEnabled()
    assert window.recent_empty.isHidden()
    window.clear_button.click()
    assert cleared == [True]
    window.set_recent_count(0)
    assert not window.clear_button.isEnabled()


def test_sections_open_and_close(window):
    window.options_toggle.setChecked(True)
    assert not window.options_body.isHidden()
    assert window.options_summary.isHidden()
    window.recent_toggle.setChecked(True)
    assert not window.recent_body.isHidden()
    window.options_toggle.setChecked(False)
    assert window.options_body.isHidden()


def test_tab_order_follows_the_spec(window, qt_app):
    window.options_toggle.setChecked(True)
    window.recent_toggle.setChecked(True)
    window.set_recent_count(1)
    window.show()
    window.show_button.setFocus()
    qt_app.processEvents()
    names = []
    for _ in range(10):
        names.append(qt_app.focusWidget().accessibleName())
        window.focusNextChild()
        qt_app.processEvents()
    assert names == [
        "Show password",
        "Generate new password",
        "Password length",
        "Copy password",
        "Options",
        "Symbols",
        "Shell-safe symbols",
        "Avoid look-alikes",
        "Recent, 1 items",
        "Clear recent passwords",
    ]


def test_icon_buttons_have_names_and_tooltips(window):
    for button in (window.show_button, window.refresh_button, window.copy_button):
        assert button.accessibleName()
        assert button.toolTip()


def test_enter_activates_the_focused_button(window, qt_app):
    window.show()
    window.show_button.setFocus()
    qt_app.processEvents()
    event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier(0))
    window.keyPressEvent(event)
    # animateClick fires after a short delay; wait for it.
    for _ in range(50):
        if window.show_button.isChecked():
            break
        qt_app.thread().msleep(10)
        qt_app.processEvents()
    assert window.show_button.isChecked()


def test_icons_follow_the_system_theme(window, monkeypatch):
    requested = []
    real = main_window.load_icon
    monkeypatch.setattr(
        main_window,
        "load_icon",
        lambda name, theme: requested.append((name, theme)) or real(name, theme),
    )
    window._on_color_scheme_changed(Qt.ColorScheme.Dark)
    assert window.theme == "dark"
    assert {theme for _name, theme in requested} == {"dark"}
    assert {"eye", "refresh", "copy", "clock", "alert", "check"} <= {
        name for name, _theme in requested
    }
    requested.clear()
    window._on_color_scheme_changed(Qt.ColorScheme.Light)
    assert {theme for _name, theme in requested} == {"light"}


def strongest_color(icon) -> str:
    """Return the hex color of the most opaque pixel in an icon."""
    image = icon.pixmap(48, 48).toImage()
    pixels = (
        image.pixelColor(x, y)
        for x in range(image.width())
        for y in range(image.height())
    )
    return max(pixels, key=lambda color: color.alpha()).name().upper()


@pytest.mark.parametrize("scheme", [Qt.ColorScheme.Light, Qt.ColorScheme.Dark])
def test_shown_eye_uses_primary_and_follows_theme(window, scheme):
    colors = json.loads(TOKENS.read_text(encoding="utf-8"))["color"]
    window.show_button.setChecked(True)
    window._on_color_scheme_changed(scheme)
    theme = window.theme
    assert strongest_color(window.show_button.icon()) == colors[theme]["primary"]
    window.hide_password()
    assert strongest_color(window.show_button.icon()) == colors[theme]["text-muted"]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_window_scrollbar_uses_the_theme(qt_app, theme):
    apply_theme(qt_app, theme)
    window = MainWindow()
    try:
        tokens = json.loads(TOKENS.read_text(encoding="utf-8"))
        bar = window._scroll.verticalScrollBar()
        assert bar.sizeHint().width() == tokens["size"]["scrollbar-width"]
    finally:
        window.deleteLater()


def test_window_listens_to_system_theme_changes(qt_app):
    hints = QApplication.styleHints()
    window = MainWindow()
    try:
        hints.colorSchemeChanged.emit(Qt.ColorScheme.Dark)
        assert window.theme == "dark"
        hints.colorSchemeChanged.emit(Qt.ColorScheme.Light)
        assert window.theme == "light"
    finally:
        window.deleteLater()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_renders_in_both_themes_quietly(qt_app, theme, capsys):
    messages = []
    previous_handler = qInstallMessageHandler(
        lambda _kind, _context, message: messages.append(message)
    )
    try:
        apply_theme(qt_app, theme)
        window = MainWindow()
        window.options_toggle.setChecked(True)
        window.recent_toggle.setChecked(True)
        window.length_slider.setValue(10)
        window.show_copy_notice()
        window.show()
        qt_app.processEvents()
        assert not window.grab().isNull()
        window.close()
        window.deleteLater()
    finally:
        qInstallMessageHandler(previous_handler)
    assert not any("stylesheet" in message.lower() for message in messages)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


@pytest.mark.skipif(not HAS_REAL_FONTS, reason="needs real fonts for text metrics")
@pytest.mark.parametrize("width", [380, 400, 640])
def test_resizing_keeps_content_inside_the_window(window, qt_app, width):
    window.options_toggle.setChecked(True)
    window.show()
    window.resize(width, window.height())
    qt_app.processEvents()
    window._fit_height()
    assert window.width() == width
    content = window._scroll.widget()
    assert content.width() <= window.width()
    assert window.minimumSizeHint().width() <= 380


# ----- passphrase mode ---------------------------------------------------


def test_mode_switch_defaults_to_password(window):
    assert window.mode == "password"
    assert window.mode_switch.accessibleName() == "Mode"
    assert window.mode_buttons["password"].isChecked()
    assert not window.mode_buttons["passphrase"].isChecked()
    assert [button.text() for button in window.mode_buttons.values()] == [
        "Password",
        "Passphrase",
    ]
    assert window.result_caption.text() == "PASSWORD"


def test_mode_switch_changes_caption_slider_and_options(window):
    window.options_toggle.setChecked(True)
    window.mode_buttons["passphrase"].click()
    assert window.mode == "passphrase"
    assert window.result_caption.text() == "PASSPHRASE"
    assert window.password_label.accessibleName() == "Passphrase"
    assert window.length_caption.text() == "WORDS"
    slider = window.length_slider
    assert (slider.minimum(), slider.maximum(), slider.value()) == (4, 10, 5)
    assert slider.accessibleName() == "Number of words"
    assert window.length_value.text() == "5 words"
    assert (window.length_min_label.text(), window.length_max_label.text()) == (
        "4",
        "10",
    )
    assert window.strength_label.text() == "Strength estimate ≈ 65 bits"
    assert window.password_options_body.isHidden()
    assert not window.passphrase_options_body.isHidden()
    assert window.warning.isHidden()
    assert window.options_summary.isHidden()
    assert [button.text() for button in window.separator_buttons.values()] == [
        "-",
        ".",
        "_",
        "Space",
    ]
    assert window.separator_switch.accessibleName() == "Separator"
    assert window.capitalize_row.title.text() == "Capitalize words"
    assert window.add_number_row.title.text() == "Add a number"
    assert window.copy_button.text() == "Copy"

    window.mode_buttons["password"].click()
    assert window.result_caption.text() == "PASSWORD"
    assert window.length_caption.text() == "LENGTH"
    assert (slider.minimum(), slider.maximum(), slider.value()) == (8, 64, 16)
    assert slider.accessibleName() == "Password length"
    assert window.length_value.text() == "16 characters"
    assert not window.password_options_body.isHidden()
    assert window.passphrase_options_body.isHidden()
    assert window.strength_label.text() == "Strength estimate ≈ 96 bits"


def test_switching_modes_generates_at_once(window, monkeypatch):
    calls = []
    real = main_window.passphrase_parts
    monkeypatch.setattr(
        main_window,
        "passphrase_parts",
        lambda *args: calls.append(args) or real(*args),
    )
    before = window.current_password()
    window.set_mode("passphrase")
    assert calls == [(5, False, False)]
    assert window._password != before
    assert len(window._password.split("-")) >= 5
    window.set_mode("password")
    assert len(window._password) == 16


def test_each_mode_keeps_its_slider_and_options(window):
    window.length_slider.setValue(20)
    window.look_alikes_row.switch.setChecked(True)
    window.set_mode("passphrase")
    window.length_slider.setValue(7)
    window.capitalize_row.switch.setChecked(True)
    window.separator_buttons["."].click()
    window.set_mode("password")
    assert window.length_slider.value() == 20
    assert window.options()["avoid_ambiguous"] is True
    assert len(window.current_password()) == 20
    window.set_mode("passphrase")
    assert window.length_slider.value() == 7
    assert window.passphrase_options() == {
        "separator": ".",
        "capitalize": True,
        "add_number": False,
    }
    words = window.current_password().split(".")
    assert len(words) == 7
    assert all(word[0].isupper() for word in words)


def test_unknown_mode_raises(window):
    with pytest.raises(ValueError, match="Unknown mode"):
        window.set_mode("pin")


@pytest.mark.parametrize(("value", "separator"), [("Space", " "), ("_", "_")])
def test_separator_choice_generates_at_once(window, value, separator):
    window.set_mode("passphrase")
    next(
        button for button in window.separator_buttons.values() if button.text() == value
    ).click()
    assert window.passphrase_options()["separator"] == separator
    assert len(window._password.split(separator)) == 5


def test_add_number_changes_strength_and_value(window):
    window.set_mode("passphrase")
    window.add_number_row.switch.setChecked(True)
    assert window.strength_label.text() == "Strength estimate ≈ 71 bits"
    assert window._password.rsplit("-", 1)[1].isdigit()
    window.length_slider.setValue(10)
    assert window.strength_label.text() == "Strength estimate ≈ 136 bits"
    assert window.length_value.text() == "10 words"
    assert len(window.current_password().split("-")) >= 11


def test_passphrase_wraps_between_words_only(window, monkeypatch):
    monkeypatch.setattr(
        main_window, "passphrase_parts", lambda *_args: ["t-shirt", "river", "57"]
    )
    window.set_mode("passphrase")
    assert window.current_password() == "t-shirt-river-57"
    assert shown_text(window) == MASK_CHARACTER * 16
    window.show_button.setChecked(True)
    assert window.password_label.text() == (
        f"t{WORD_JOINER}-{WORD_JOINER}shirt-{WRAP_POINT}river-{WRAP_POINT}57"
    )
    assert shown_text(window).replace(WORD_JOINER, "") == "t-shirt-river-57"
    assert window.show_button.accessibleName() == "Hide passphrase"
    assert window.refresh_button.accessibleName() == "Generate new passphrase"
    assert window.copy_button.accessibleName() == "Copy passphrase"


def test_refresh_makes_a_new_passphrase(window):
    window.set_mode("passphrase")
    seen = {window.current_password()}
    for _ in range(3):
        window.refresh_button.click()
        seen.add(window.current_password())
    assert len(seen) > 1


def test_slider_change_in_passphrase_mode_waits_then_generates(window):
    window.set_mode("passphrase")
    window.length_slider.setValue(8)
    assert window.length_value.text() == "8 words"
    assert len(window.current_password().split("-")) >= 8


def test_tab_order_reaches_mode_switch_and_passphrase_controls(window, qt_app):
    # Each segmented switch is one Tab stop, on its selected segment.
    window.set_mode("passphrase")
    window.options_toggle.setChecked(True)
    window.recent_toggle.setChecked(True)
    window.set_recent_count(1)
    window.show()
    window.mode_buttons["passphrase"].setFocus()
    qt_app.processEvents()
    names = []
    for _ in range(12):
        names.append(qt_app.focusWidget().accessibleName())
        window.focusNextChild()
        qt_app.processEvents()
    assert names == [
        "Passphrase mode",
        "Show passphrase",
        "Generate new passphrase",
        "Number of words",
        "Copy passphrase",
        "Options",
        "Hyphen",
        "Capitalize words",
        "Add a number",
        "Recent, 1 items",
        "Clear recent passwords",
        "About Password Studio",
    ]


def test_arrow_keys_move_through_segments_and_select(window, qt_app):
    window.show()
    window.mode_buttons["password"].setFocus()
    qt_app.processEvents()
    QTest.keyClick(qt_app.focusWidget(), Qt.Key.Key_Right)
    assert window.mode == "passphrase"
    assert qt_app.focusWidget() is window.mode_buttons["passphrase"]

    window.options_toggle.setChecked(True)
    window.separator_buttons["-"].setFocus()
    qt_app.processEvents()
    seen = []
    for _ in range(3):
        QTest.keyClick(qt_app.focusWidget(), Qt.Key.Key_Right)
        seen.append(window.passphrase_options()["separator"])
    assert seen == [".", "_", " "]
    assert qt_app.focusWidget().accessibleName() == "Space"


def test_space_key_switches_mode(window, qt_app):
    window.show()
    button = window.mode_buttons["passphrase"]
    button.setFocus()
    qt_app.processEvents()
    QTest.keyClick(button, Qt.Key.Key_Space)
    assert window.mode == "passphrase"


@pytest.mark.skipif(not HAS_REAL_FONTS, reason="needs real fonts for text metrics")
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_longest_passphrase_fits_without_scrolling(qt_app, theme):
    apply_theme(qt_app, theme)
    window = MainWindow()
    try:
        window.show()
        window.set_mode("passphrase")
        window.options_toggle.setChecked(True)
        window.add_number_row.switch.setChecked(True)
        window.length_slider.setValue(10)
        window.show_button.setChecked(True)
        window.flush_pending()
        qt_app.processEvents()
        window._fit_height()
        qt_app.processEvents()
        content = window._scroll.widget()
        screen = window.screen().availableGeometry().height() - 48
        if content.sizeHint().height() <= screen:
            assert window._scroll.verticalScrollBar().maximum() == 0
        assert content.width() <= window.width()
    finally:
        window.close()
        window.deleteLater()
