# =============================================================================
# Project     : Password Studio
# File        : test_copy_session.py
# Description : Tests password copying and session history with a fake clipboard.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Test password copying and session history with a fake clipboard."""

from unittest.mock import Mock

import pytest
from PySide6.QtCore import QEvent, QMimeData, QObject, Qt
from PySide6.QtGui import QClipboard, QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel

from password_studio import app as app_module
from password_studio import main_window
from password_studio.clipboard import COPY_TOKEN_FORMAT, PasswordClipboard
from password_studio.main_window import (
    MASK_CHARACTER,
    WORD_JOINER,
    WRAP_POINT,
    MainWindow,
)
from password_studio.recent import CopySession, RecentPasswords


class FakeClipboard:
    def __init__(self):
        self.data = None
        self.is_owner = False
        self.accept_writes = True
        self.writes = 0
        self.clears = 0

    def setMimeData(self, data):
        self.writes += 1
        if self.accept_writes:
            self.data = data
            self.is_owner = True

    def ownsClipboard(self):
        return self.is_owner

    def mimeData(self):
        return self.data

    def clear(self):
        self.clears += 1
        self.data = None
        self.is_owner = False

    def external_copy(self, text):
        self.data = QMimeData()
        self.data.setText(text)
        self.is_owner = False


@pytest.fixture(scope="module")
def qt_app():
    return QApplication.instance() or QApplication(
        ["password-studio", "-platform", "offscreen"]
    )


@pytest.fixture
def session(qt_app, monkeypatch):
    monkeypatch.setattr(
        "password_studio.main_window.generate_password",
        lambda size, **_options: ("Demo-Only-" + str(size)).ljust(size, "x"),
    )
    fake = FakeClipboard()
    window = MainWindow()
    clipboard = PasswordClipboard(fake, window)
    controller = CopySession(qt_app, window, clipboard)
    yield window, clipboard, controller, fake
    window.close()
    window.deleteLater()
    qt_app.processEvents()


def test_recent_is_bounded_and_does_not_reorder_or_update_duplicates():
    recent = RecentPasswords()
    for i in range(7):
        assert recent.record(f"fixture-{i}", float(i))
    before = recent.entries
    assert [entry.copied_at for entry in before] == [6, 5, 4, 3, 2]
    assert not recent.record("fixture-4", 100)
    assert recent.entries == before
    recent.clear()
    assert recent.entries == ()


def test_no_implicit_copy_including_keyboard_shortcut(session):
    window, _, _, fake = session
    assert window.recent_rows.count() == 0
    window.show()
    window.show_button.click()
    QTest.keyClick(
        window.password_label, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier
    )
    window.refresh_button.click()
    window.length_slider.setValue(24)
    window.shell_safe_row.switch.click()
    assert fake.writes == 0
    assert window.recent_rows.count() == 0


def test_copy_uses_original_value_for_new_length_and_windows_formats(session):
    window, clipboard, _, fake = session
    window.show_button.click()
    window.length_slider.setValue(29)
    window.copy_button.click()
    copied_value = fake.data.text()
    assert fake.writes == 1
    assert WRAP_POINT not in copied_value
    assert len(copied_value) == 29
    assert copied_value == window.current_password()
    assert clipboard._timer.interval() == 30_000
    assert clipboard._timer.isActive()
    assert not window.copy_notice.isHidden()
    assert window.recent_rows.count() == 1
    for name in (
        "ExcludeClipboardContentFromMonitorProcessing",
        "CanIncludeInClipboardHistory",
        "CanUploadToCloudClipboard",
    ):
        native = f'application/x-qt-windows-mime;value="{name}"'
        assert fake.data.hasFormat(native)
        assert bytes(fake.data.data(native)) == bytes(4)


def test_recopy_has_fresh_token_and_timer_without_duplicate(session):
    window, clipboard, controller, fake = session
    window.copy_button.click()
    original = controller._recent.entries
    token = bytes(fake.data.data(COPY_TOKEN_FORMAT))
    clipboard._timer.start(100)
    window.copy_button.click()
    assert token and bytes(fake.data.data(COPY_TOKEN_FORMAT)) != token
    assert clipboard._timer.interval() == 30_000
    assert clipboard._timer.isActive()
    assert controller._recent.entries == original
    assert window.recent_rows.count() == 1
    assert fake.writes == 2


def test_failed_copy_retries_original_value_and_records_it_on_success(session):
    window, clipboard, controller, fake = session
    original = window.current_password()
    fake.accept_writes = False
    window.copy_button.click()
    assert controller._retry_timer.interval() == 100
    assert controller._retry_timer.isActive()
    assert fake.writes == 1
    assert window.recent_rows.count() == 0
    assert window.copy_notice.isHidden()
    assert window.copy_failure.isHidden()
    assert not clipboard._timer.isActive()

    window.length_slider.setValue(24)
    assert window.current_password() != original
    fake.accept_writes = True
    QTest.qWait(160)

    assert fake.writes == 2
    assert fake.data.text() == original
    assert window.recent_rows.count() == 1
    assert controller._recent.entries[0].password == original
    assert not window.copy_notice.isHidden()
    assert window.copy_failure.isHidden()
    assert clipboard._timer.isActive()


def test_exhausted_retry_shows_failure_without_changing_recent_or_old_timer(session):
    window, clipboard, controller, fake = session
    window.copy_button.click()
    before = controller._recent.entries
    token = bytes(fake.data.data(COPY_TOKEN_FORMAT))
    assert not window.copy_notice.isHidden()
    clipboard._timer.start(1_000)
    window.length_slider.setValue(24)
    fake.accept_writes = False
    window.copy_button.click()
    assert fake.writes == 2
    assert window.copy_failure.isHidden()
    QTest.qWait(220)

    assert fake.writes == 3
    assert controller._recent.entries == before
    assert window.recent_rows.count() == 1
    assert window.copy_notice.isHidden()
    assert not window.copy_failure.isHidden()
    assert window.copy_failure.text.text() == "Copy failed, try again"
    assert bytes(fake.data.data(COPY_TOKEN_FORMAT)) == token
    assert clipboard._timer.interval() == 1_000
    clipboard._timer.timeout.emit()
    assert fake.clears == 1
    assert not window.copy_failure.isHidden()

    fake.accept_writes = True
    window.copy_button.click()
    assert window.copy_failure.isHidden()
    assert not window.copy_notice.isHidden()


def test_newer_copy_cancels_pending_retry(session):
    window, _, controller, fake = session
    fake.accept_writes = False
    window.copy_button.click()
    window.length_slider.setValue(24)
    expected = window.current_password()
    fake.accept_writes = True
    window.copy_button.click()
    QTest.qWait(160)

    assert fake.writes == 2
    assert fake.data.text() == expected
    assert window.recent_rows.count() == 1
    assert controller._recent.entries[0].password == expected
    assert window.copy_failure.isHidden()


def test_timeout_clears_our_item_and_hides_notice(session):
    window, clipboard, _, fake = session
    window.copy_button.click()
    clipboard._timer.start(1)
    QTest.qWait(20)
    assert fake.clears == 1
    assert window.copy_notice.isHidden()


@pytest.mark.parametrize("still_owner", [False, True])
def test_foreign_same_text_is_not_cleared_and_notice_hides(session, still_owner):
    window, clipboard, _, fake = session
    window.copy_button.click()
    value = fake.data.text()
    if still_owner:
        # An unrelated copy made by this process has no Password Studio token.
        replacement = QMimeData()
        replacement.setText(value)
        fake.setMimeData(replacement)
    else:
        fake.external_copy(value)
    clipboard._timer.timeout.emit()
    assert fake.clears == 0
    assert fake.data.text() == value
    assert window.copy_notice.isHidden()


def test_recent_reveal_tab_order_and_copy_leave_order_unchanged(session):
    window, _, controller, fake = session
    window.show()
    window.recent_toggle.setChecked(True)
    window.copy_button.click()
    window.length_slider.setValue(19)
    window.copy_button.click()
    newest, oldest = controller._rows
    entries = controller._recent.entries
    assert window.clear_button.nextInFocusChain() is newest.reveal_button
    assert newest.reveal_button.nextInFocusChain() is newest.copy_button
    assert newest.copy_button.nextInFocusChain() is oldest.reveal_button
    assert (
        newest.value.textInteractionFlags() == Qt.TextInteractionFlag.NoTextInteraction
    )
    window.show_button.click()
    newest.reveal_button.click()
    assert not window.show_button.isChecked()
    oldest.reveal_button.click()
    assert not newest.reveal_button.isChecked()
    assert oldest.reveal_button.isChecked()
    window.show_button.click()
    assert not oldest.reveal_button.isChecked()
    oldest.copy_button.click()
    assert fake.data.text() == entries[1].password
    assert controller._recent.entries == entries
    window.recent_toggle.setChecked(False)
    assert not any(row.reveal_button.isChecked() for row in controller._rows)


def test_recent_accessible_names_follow_row_order_without_passwords(session):
    window, _, controller, _ = session
    window.recent_toggle.setChecked(True)
    for length in range(16, 22):
        window.length_slider.setValue(length)
        window.copy_button.click()
        assert len(controller._rows) == min(length - 15, 5)
        for number, row in enumerate(controller._rows, start=1):
            assert row.value.accessibleName() == f"Recent password {number}"
            assert row.copy_button.accessibleName() == f"Copy recent password {number}"
            assert (
                row.reveal_button.accessibleName() == f"Show recent password {number}"
            )
            row.reveal_button.click()
            assert (
                row.reveal_button.accessibleName() == f"Hide recent password {number}"
            )
            for widget in (row.value, row.copy_button, row.reveal_button):
                assert row.entry.password not in widget.accessibleName()
            row.reveal_button.click()


def test_real_qclipboard_copy_and_clear_offscreen(qt_app):
    if qt_app.platformName() != "offscreen":
        pytest.skip("An isolated Qt offscreen clipboard is required")
    clipboard = qt_app.clipboard()
    if not isinstance(clipboard, QClipboard):
        pytest.skip("Qt offscreen did not provide a QClipboard")
    parent = QObject()
    managed = PasswordClipboard(clipboard, parent)
    sample = "password-studio-clipboard-test-fixture"
    try:
        if not managed.copy(sample):
            if not clipboard.ownsClipboard():
                pytest.skip("Qt offscreen reports no QClipboard ownership on this host")
            pytest.fail("Qt owns the clipboard but PasswordClipboard could not copy")

        assert clipboard.ownsClipboard()
        data = clipboard.mimeData()
        assert data is not None
        assert data.text() == sample
        assert len(bytes(data.data(COPY_TOKEN_FORMAT))) == 16

        assert managed.clear_if_owned()
        cleared = clipboard.mimeData()
        assert cleared is None or not cleared.hasText()
        assert not managed.clear_if_owned()
    finally:
        # The offscreen plugin's clipboard is process-local.
        clipboard.clear()


def test_clear_masks_current_keeps_clipboard_and_its_timer(session):
    window, clipboard, controller, fake = session
    window.show_button.click()
    window.copy_button.click()
    current = window.current_password()
    window.clear_button.click()
    assert not window.show_button.isChecked()
    assert not window.clear_button.isEnabled()
    assert window.recent_rows.count() == 0
    assert controller._recent.entries == ()
    assert window.current_password() == current
    assert clipboard._timer.isActive()
    assert fake.clears == 0


def test_clear_button_cancels_pending_copy_and_preserves_previous_copy(session):
    window, clipboard, controller, fake = session
    window.recent_toggle.setChecked(True)
    window.copy_button.click()
    previous = fake.data
    clipboard._timer.start(10_000)
    assert window.clear_button.isEnabled()

    window.length_slider.setValue(24)
    fake.accept_writes = False
    window.copy_button.click()
    assert fake.writes == 2
    assert controller._retry_timer.isActive()

    fake.accept_writes = True
    window.clear_button.click()
    QTest.qWait(160)

    assert fake.writes == 2
    assert window.recent_rows.count() == 0
    assert controller._recent.entries == ()
    assert not controller._retry_timer.isActive()
    assert controller._pending_copy is None
    assert fake.clears == 0
    assert fake.ownsClipboard()
    assert fake.data is previous
    assert clipboard._timer.interval() == 10_000
    assert clipboard._timer.isActive()


@pytest.mark.parametrize("clear_clicked", [True, False], ids=["clear", "idle"])
def test_clear_button_dismisses_copy_failure_but_idle_keeps_it(session, clear_clicked):
    window, _, controller, fake = session
    window.recent_toggle.setChecked(True)
    window.copy_button.click()
    fake.accept_writes = False
    window.copy_button.click()
    QTest.qWait(160)
    assert fake.writes == 3
    assert not window.copy_failure.isHidden()
    assert window.clear_button.isEnabled()

    if clear_clicked:
        window.clear_button.click()
    else:
        controller._idle_timer.start(1)
        QTest.qWait(20)

    assert window.recent_rows.count() == 0
    assert window.copy_failure.isHidden() is clear_clicked


def test_only_activity_inside_window_restarts_recent_idle_timer(session, qt_app):
    window, _, controller, _ = session
    window.copy_button.click()
    assert controller._idle_timer.interval() == 300_000
    timer = Mock(wraps=controller._idle_timer)
    controller._idle_timer = timer
    other = QLabel()
    for widget in (other, window.copy_button):
        event = QKeyEvent(
            QEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier
        )
        qt_app.sendEvent(widget, event)
        assert timer.start.called is (widget is window.copy_button)


def test_idle_expiration_clears_recent_but_not_clipboard(session):
    window, clipboard, controller, fake = session
    window.copy_button.click()
    controller._idle_timer.start(1)
    QTest.qWait(20)
    assert window.recent_rows.count() == 0
    assert fake.clears == 0
    assert clipboard._timer.isActive()


@pytest.mark.parametrize("external", [False, True])
def test_normal_close_clears_session_and_only_owned_clipboard(
    session, external, capsys
):
    window, clipboard, controller, fake = session
    window.copy_button.click()
    value = fake.data.text()
    window.length_slider.setValue(24)
    if external:
        fake.external_copy(value)
    window.close()
    assert not clipboard._timer.isActive()
    assert not controller._idle_timer.isActive()
    assert window.current_password() == ""
    assert window.password_label.text() == ""
    assert window.recent_rows.count() == 0
    assert fake.clears == int(not external)
    if external:
        assert fake.data.text() == value
    assert capsys.readouterr() == ("", "")


def test_app_about_to_quit_clears_session_without_closing_window(qt_app, monkeypatch):
    monkeypatch.setattr(
        "password_studio.main_window.generate_password",
        lambda size, **_options: "fixture".ljust(size, "x"),
    )
    window = MainWindow()
    fake = FakeClipboard()
    monkeypatch.setattr(app_module, "QApplication", lambda _args: qt_app)
    monkeypatch.setattr(app_module, "MainWindow", lambda: window)
    monkeypatch.setattr(qt_app, "clipboard", lambda: fake)

    def emit_quit():
        window.copy_button.click()
        assert window.recent_rows.count() == 1
        assert fake.data.text() == window.current_password()

        window.length_slider.setValue(24)
        fake.accept_writes = False
        window.copy_button.click()
        assert fake.writes == 2

        qt_app.aboutToQuit.emit()
        assert window.isVisible()
        assert window.recent_rows.count() == 0
        assert window.current_password() == ""
        assert fake.clears == 1
        assert fake.data is None
        assert window.copy_notice.isHidden()

        fake.accept_writes = True
        QTest.qWait(160)
        assert fake.writes == 2
        assert window.copy_failure.isHidden()
        return 0

    monkeypatch.setattr(qt_app, "exec", emit_quit)
    previous_name = qt_app.applicationName()
    previous_style = qt_app.style().objectName()
    previous_stylesheet = qt_app.styleSheet()
    try:
        assert app_module.main() == 0
    finally:
        window.close()
        window.deleteLater()
        qt_app.setApplicationName(previous_name)
        qt_app.setStyle(previous_style)
        qt_app.setStyleSheet(previous_stylesheet)


def test_copy_and_recent_work_in_passphrase_mode(session):
    window, clipboard, controller, fake = session
    window.set_mode("passphrase")
    assert window.copy_button.text() == "Copy"
    window.copy_button.click()
    copied_value = fake.data.text()
    assert copied_value == window.current_password()
    assert WRAP_POINT not in copied_value
    assert len(copied_value.split("-")) >= 5
    assert clipboard._timer.isActive()
    assert not window.copy_notice.isHidden()
    assert window.recent_rows.count() == 1
    assert controller._recent.entries[0].password == copied_value


def test_recent_row_wraps_a_passphrase_between_words(session, monkeypatch):
    window, _, controller, fake = session
    monkeypatch.setattr(
        main_window, "passphrase_parts", lambda *_args: ["t-shirt", "river", "57"]
    )
    window.set_mode("passphrase")
    window.recent_toggle.setChecked(True)
    window.copy_button.click()
    assert fake.data.text() == "t-shirt-river-57"
    (row,) = controller._rows
    assert row.value.text() == WRAP_POINT.join(MASK_CHARACTER * 16)
    row.reveal_button.click()
    assert row.value.text() == (
        f"t{WORD_JOINER}-{WORD_JOINER}shirt-{WRAP_POINT}river-{WRAP_POINT}57"
    )
    window.set_mode("password")
    row.copy_button.click()
    assert fake.data.text() == "t-shirt-river-57"
    assert len(controller._rows) == 1


def test_recent_row_still_wraps_a_password_per_character(session):
    window, _, controller, _ = session
    window.recent_toggle.setChecked(True)
    window.copy_button.click()
    (row,) = controller._rows
    row.reveal_button.click()
    assert row.value.text() == WRAP_POINT.join(row.entry.password)
