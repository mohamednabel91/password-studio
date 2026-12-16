# =============================================================================
# Project     : Password Studio
# File        : recent.py
# Description : Keep and display recent copies during the application session.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Keep and display recent copies during the application session."""

from dataclasses import dataclass, field
from time import monotonic

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QToolButton,
    QWidget,
)

from password_studio.clipboard import PasswordClipboard
from password_studio.main_window import MASK_CHARACTER, WRAP_POINT, MainWindow
from password_studio.theme import load_icon, theme_name

COPY_RETRY_MS = 100
RECENT_LIMIT = 5
RECENT_IDLE_MS = 300_000
_INPUT_EVENTS = frozenset(
    {
        QEvent.Type.KeyPress,
        QEvent.Type.MouseButtonPress,
        QEvent.Type.MouseButtonDblClick,
        QEvent.Type.MouseMove,
        QEvent.Type.HoverMove,
        QEvent.Type.Wheel,
        QEvent.Type.TouchBegin,
        QEvent.Type.TouchUpdate,
    }
)


@dataclass(frozen=True)
class RecentEntry:
    """A successful clipboard copy kept only in memory."""

    password: str = field(repr=False)
    copied_at: float
    # The revealed text with its wrap points, so passphrases wrap between words.
    shown: str = field(default="", repr=False, compare=False)


class RecentPasswords:
    """Keep up to five distinct copies in newest-first order."""

    def __init__(self) -> None:
        self._entries: list[RecentEntry] = []

    @property
    def entries(self) -> tuple[RecentEntry, ...]:
        """Return the visible history in display order."""
        return tuple(self._entries)

    def record(self, password: str, copied_at: float, shown: str = "") -> bool:
        """Add a distinct copy without moving or updating existing entries."""
        if any(entry.password == password for entry in self._entries):
            return False
        self._entries.insert(0, RecentEntry(password, copied_at, shown))
        del self._entries[RECENT_LIMIT:]
        return True

    def clear(self) -> None:
        """Drop all history entries."""
        self._entries.clear()


class _RecentRow(QFrame):
    def __init__(self, entry: RecentEntry, theme: str, number: int) -> None:
        super().__init__()
        self.entry = entry
        self._number = number
        self._theme = theme
        self.setProperty("role", "row")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)
        self.value = QLabel()
        self.value.setAccessibleName(f"Recent password {number}")
        self.value.setProperty("role", "mono")
        self.value.setTextFormat(Qt.TextFormat.PlainText)
        self.value.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.value.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.value.setWordWrap(True)
        self.age = QLabel()
        self.age.setProperty("role", "hint")
        self.reveal_button = self._button("Show recent password")
        self.reveal_button.setCheckable(True)
        self.copy_button = self._button("Copy recent password")
        self.copy_button.setAccessibleName(f"Copy recent password {number}")
        layout.addWidget(self.value, 1)
        layout.addWidget(self.age)
        layout.addWidget(self.reveal_button)
        layout.addWidget(self.copy_button)
        self.update_age()
        self.render_password()
        self.apply_theme(theme)

    def _button(self, name: str) -> QToolButton:
        button = QToolButton(self)
        button.setProperty("role", "icon")
        button.setProperty("size", "sm")
        button.setIconSize(QSize(12, 12))
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        button.setAccessibleName(name)
        button.setToolTip(name)
        return button

    def update_age(self) -> None:
        minutes = int((monotonic() - self.entry.copied_at) // 60)
        self.age.setText(f"{minutes} min" if minutes else "just now")

    def render_password(self) -> None:
        shown = self.reveal_button.isChecked()
        password = self.entry.password
        length = len(password)
        if shown:
            self.value.setText(self.entry.shown or WRAP_POINT.join(password))
        else:
            self.value.setText(WRAP_POINT.join(MASK_CHARACTER * length))
        state = "shown" if shown else "hidden"
        self.value.setAccessibleDescription(f"{length} characters, {state}")
        name = "Hide recent password" if shown else "Show recent password"
        self.reveal_button.setAccessibleName(f"{name} {self._number}")
        self.reveal_button.setToolTip(name)
        self.reveal_button.setIcon(
            load_icon("eye-off" if shown else "eye", self._theme)
        )

    def apply_theme(self, theme: str) -> None:
        self._theme = theme
        self.render_password()
        self.copy_button.setIcon(load_icon("copy-muted", theme))


class CopySession(QObject):
    """Connect password copying and in-memory history to the window."""

    def __init__(
        self, app: QApplication, window: MainWindow, clipboard: PasswordClipboard
    ) -> None:
        super().__init__(window)
        self._window = window
        self._clipboard = clipboard
        self._recent = RecentPasswords()
        self._rows: list[_RecentRow] = []
        self._closed = False
        self._pending_copy: str | None = None
        self._pending_shown = ""

        self._retry_timer = QTimer(self)
        self._retry_timer.setSingleShot(True)
        self._retry_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._retry_timer.setInterval(COPY_RETRY_MS)
        self._retry_timer.timeout.connect(self._retry_copy)

        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._idle_timer.setInterval(RECENT_IDLE_MS)
        self._idle_timer.timeout.connect(self._empty_recent)
        self._age_timer = QTimer(self)
        self._age_timer.setInterval(60_000)
        self._age_timer.timeout.connect(self._update_ages)

        window.copy_requested.connect(self._copy_current)
        window.clear_requested.connect(self.clear_recent)
        window.recent_toggle.toggled.connect(self._recent_toggled)
        window.show_button.toggled.connect(self._main_visibility_changed)
        clipboard.expired.connect(window.hide_copy_notice)
        app.styleHints().colorSchemeChanged.connect(self._color_scheme_changed)
        app.aboutToQuit.connect(self.close)
        app.installEventFilter(self)

    def _copy_current(self) -> None:
        password = self._window.current_password()
        self._copy(password, self._window.shown_text())

    def _copy(self, password: str, shown: str = "") -> None:
        if self._closed or not password:
            return
        self._retry_timer.stop()
        self._pending_copy = None
        self._window.hide_copy_failure()
        if not self._try_copy(password, shown):
            self._window.hide_copy_notice()
            self._pending_copy = password
            self._pending_shown = shown
            self._retry_timer.start()

    def _retry_copy(self) -> None:
        password, self._pending_copy = self._pending_copy, None
        shown, self._pending_shown = self._pending_shown, ""
        if (
            password is not None
            and not self._closed
            and not self._try_copy(password, shown)
        ):
            self._window.show_copy_failure()

    def _try_copy(self, password: str, shown: str = "") -> bool:
        if not self._clipboard.copy(password):
            return False
        self._window.show_copy_notice()
        if self._recent.record(password, monotonic(), shown):
            self._rebuild_rows()
        self._idle_timer.start()
        if not self._age_timer.isActive():
            self._age_timer.start()
        return True

    def _remove_rows(self) -> None:
        for row in self._rows:
            self._window.recent_rows.removeWidget(row)
            row.value.clear()
            row.hide()
            row.deleteLater()
        self._rows.clear()

    def _rebuild_rows(self) -> None:
        self._remove_rows()
        previous = self._window.clear_button
        for number, entry in enumerate(self._recent.entries, start=1):
            row = _RecentRow(entry, self._window.theme, number)
            row.reveal_button.toggled.connect(
                lambda shown, row=row: self._reveal(row, shown)
            )
            row.copy_button.clicked.connect(
                lambda _checked=False, row=row: self._copy(
                    row.entry.password, row.entry.shown
                )
            )
            self._window.recent_rows.addWidget(row)
            self._rows.append(row)
            QWidget.setTabOrder(previous, row.reveal_button)
            QWidget.setTabOrder(row.reveal_button, row.copy_button)
            previous = row.copy_button
        self._window.set_recent_count(len(self._rows))

    def _reveal(self, row: _RecentRow, shown: bool) -> None:
        if shown:
            self._window.hide_password()
            for other in self._rows:
                if other is not row:
                    other.reveal_button.setChecked(False)
        row.render_password()

    def _hide_rows(self) -> None:
        for row in self._rows:
            row.reveal_button.setChecked(False)

    def _recent_toggled(self, opened: bool) -> None:
        if opened:
            self._update_ages()
        else:
            self._hide_rows()

    def _main_visibility_changed(self, shown: bool) -> None:
        if shown:
            self._hide_rows()

    def _color_scheme_changed(self, scheme: Qt.ColorScheme) -> None:
        for row in self._rows:
            row.apply_theme(theme_name(scheme))

    def _update_ages(self) -> None:
        for row in self._rows:
            row.update_age()

    def clear_recent(self) -> None:
        """Cancel the pending copy and empty Recent without touching the clipboard."""
        self._retry_timer.stop()
        self._pending_copy = None
        self._pending_shown = ""
        self._window.hide_copy_failure()
        self._empty_recent()

    def _empty_recent(self) -> None:
        self._idle_timer.stop()
        self._age_timer.stop()
        self._recent.clear()
        self._remove_rows()
        self._window.set_recent_count(0)
        self._window.hide_password()

    def close(self) -> None:
        """Drop session data and clear the clipboard if it still holds our copy."""
        if self._closed:
            return
        self._closed = True
        self.clear_recent()
        self._window.discard_password()
        self._clipboard.clear_if_owned()
        self._window.hide_copy_notice()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._window and event.type() == QEvent.Type.Close:
            self.close()
        elif (
            self._idle_timer.isActive()
            and event.type() in _INPUT_EVENTS
            and isinstance(watched, QWidget)
            and watched.window() is self._window
        ):
            self._idle_timer.start()
        return False
