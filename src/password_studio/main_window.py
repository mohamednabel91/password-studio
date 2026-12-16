# =============================================================================
# Project     : Password Studio
# File        : main_window.py
# Description : Builds the Indigo password window and links it to the generator.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Build the Indigo password window and link it to the generator."""

from PySide6.QtCore import QSignalBlocker, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QFont,
    QGuiApplication,
    QIcon,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from password_studio.about import AboutDialog
from password_studio.generator import (
    DEFAULT_WORDS,
    MAX_LENGTH,
    MAX_WORDS,
    MIN_LENGTH,
    MIN_WORDS,
    generate_password,
    passphrase_bits,
    passphrase_parts,
    strength_bits,
)
from password_studio.theme import load_icon, theme_name

PASSWORD_MODE = "password"
PASSPHRASE_MODE = "passphrase"
DEFAULT_LENGTH = 16
WARN_BELOW_LENGTH = 12
REGENERATE_DELAY_MS = 250
DEFAULT_WIDTH = 400
MIN_WIDTH = 380

MASK_CHARACTER = "•"
# Lets long values wrap inside the field. Display only, never part of the value.
WRAP_POINT = "​"
# Keeps a word that contains "-", such as "t-shirt", on one line.
WORD_JOINER = "\u2060"

SHELL_SAFE_HINT = "- _ . + : =  ·  safe to paste in terminals"
SHELL_SAFE_OFF_HINT = "turn on Symbols to use"
LOOK_ALIKES_HINT = "0 O l 1 I |"
OPTIONS_SUMMARY = "·  Shell-safe symbols"
RECENT_EMPTY_TEXT = "Copied passwords appear here for this session."
RECENT_NOTE_TEXT = "This session only. Cleared after 5 min idle and on close."
WARNING_TEXT = "Under 12 characters. Use 16 or more for important accounts."
COPY_FAILED_TEXT = "Copy failed, try again"
COPIED_TEXT = "Copied · clears in 30s"
SEPARATOR_HINT = "Goes between the words"
CAPITALIZE_HINT = "First letter of every word in capitals"
ADD_NUMBER_HINT = "Adds a number from 0 to 99 at the end"
# Value, button text and accessible name of each separator choice.
SEPARATOR_CHOICES = (
    ("-", "-", "Hyphen"),
    (".", ".", "Period"),
    ("_", "_", "Underscore"),
    (" ", "Space", "Space"),
)


def _with_role(widget, role: str):
    widget.setProperty("role", role)
    return widget


def _label(text: str = "", role: str | None = None) -> QLabel:
    label = QLabel(text)
    if role:
        _with_role(label, role)
    return label


def _caption(text: str) -> QLabel:
    # QSS has no text-transform or letter-spacing, so captions are styled here.
    label = _label(text.upper(), "caption")
    font = label.font()
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.6)
    label.setFont(font)
    return label


def _divider() -> QFrame:
    return _with_role(QFrame(), "divider")


def _segment(text: str, name: str) -> QToolButton:
    """One checkable segment of a switch, styled like the icon buttons."""
    button = _with_role(QToolButton(), "icon")
    button.setText(text)
    button.setCheckable(True)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setAccessibleName(name)
    button.setToolTip(name)
    return button


class _SwitchRow(QWidget):
    """One option row with a title, a hint and a switch on the right."""

    def __init__(self, title: str, hint: str, indent: int = 0) -> None:
        super().__init__()
        self.switch = _with_role(QCheckBox(), "switch")
        self.switch.setAccessibleName(title)
        self.switch.setAccessibleDescription(hint)
        self.title = _label(title)
        self.hint = _label(hint, "hint")
        self.hint.setWordWrap(True)

        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(self.title)
        text.addWidget(self.hint)

        row = QHBoxLayout(self)
        row.setContentsMargins(indent, 0, 0, 0)
        row.setSpacing(12)
        row.addLayout(text, 1)
        row.addWidget(self.switch, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_hint(self, text: str) -> None:
        self.hint.setText(text)
        self.switch.setAccessibleDescription(text)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        # Clicking the text toggles too, like a label bound to its control.
        if event.button() == Qt.MouseButton.LeftButton and self.switch.isEnabled():
            self.switch.toggle()
            self.switch.setFocus(Qt.FocusReason.MouseFocusReason)
            event.accept()
            return
        super().mousePressEvent(event)


class _MessageIcon(QWidget):
    """Paint a theme icon at the widget's current device pixel ratio."""

    def __init__(self, size: int) -> None:
        super().__init__()
        self.setFixedSize(size, size)
        self._icon = QIcon()

    def set_icon(self, icon: QIcon) -> None:
        self._icon = icon
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            self._icon.paint(painter, self.rect())


class _Message(QFrame):
    """Warning or success strip with an icon and wrapped text."""

    def __init__(self, role: str, icon_name: str, text: str) -> None:
        super().__init__()
        _with_role(self, role)
        self.icon_name = icon_name
        self.icon = _MessageIcon(16)
        self.text = _label(text)
        self.text.setWordWrap(True)
        self.setAccessibleName(text)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(8)
        row.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(self.text, 1)

    def set_theme(self, theme: str) -> None:
        self.icon.set_icon(load_icon(self.icon_name, theme))


class MainWindow(QWidget):
    """Show the Password Generator screen in the Indigo design.

    Integration points for the clipboard and Recent phase:

    - ``copy_requested`` fires when the user asks to copy. It carries no
      value; read it with ``current_password()``, which first finishes any
      pending length change so the copy matches what the screen describes.
    - ``clear_requested`` fires from the Recent "Clear" button.
    - ``show_copy_notice()`` and ``hide_copy_notice()`` toggle the success strip.
    - ``recent_rows`` is the layout that holds Recent rows. Call
      ``set_recent_count()`` after changing it so the badge, Clear and the
      empty text follow.
    - ``hide_password()`` masks the current value again.
    """

    copy_requested = Signal()
    clear_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Password Studio")
        self.setMinimumWidth(MIN_WIDTH)

        self._password = ""
        self._parts: list[str] = []
        self._separator = ""
        self._mode = PASSWORD_MODE
        # Each mode keeps its own slider value while the app is open.
        self._slider_values = {
            PASSWORD_MODE: DEFAULT_LENGTH,
            PASSPHRASE_MODE: DEFAULT_WORDS,
        }
        self._theme = ""
        self._ready = False
        self._regenerate_timer = QTimer(self)
        self._regenerate_timer.setSingleShot(True)
        self._regenerate_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._regenerate_timer.setInterval(REGENERATE_DELAY_MS)
        self._regenerate_timer.timeout.connect(self._regenerate)

        content = QWidget()
        content.setObjectName("page")
        self._page = QVBoxLayout(content)
        self._page.setContentsMargins(20, 20, 20, 20)
        self._page.setSpacing(16)

        self._page.addWidget(_label("Password Generator", "title"))
        self._build_mode_switch()
        self._build_password_block()
        self._build_length_block()
        self._build_copy_block()
        self._page.addWidget(_divider())
        self._build_options()
        self._page.addWidget(_divider())
        self._build_recent()
        self._page.addStretch(1)
        # Built last so the password controls keep the first focus.
        self._build_about_button()

        self._scroll = QScrollArea()
        self._scroll.setWidget(content)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._scroll)

        self._set_tab_order()
        # The mode switch comes first in Tab order; the password controls keep
        # the first focus.
        self.show_button.setFocus()

        hints = QGuiApplication.styleHints()
        hints.colorSchemeChanged.connect(self._on_color_scheme_changed)
        self._on_color_scheme_changed(hints.colorScheme())

        self._ready = True
        self._update_summary()
        self._regenerate()
        self.resize(DEFAULT_WIDTH, 100)
        self._fit_height()

    # ----- building ----------------------------------------------------

    def _build_mode_switch(self) -> None:
        self.mode_switch = QWidget()
        self.mode_switch.setAccessibleName("Mode")
        row = QHBoxLayout(self.mode_switch)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        self.mode_group = QButtonGroup(self)
        self.mode_buttons = {
            PASSWORD_MODE: _segment("Password", "Password mode"),
            PASSPHRASE_MODE: _segment("Passphrase", "Passphrase mode"),
        }
        for mode, button in self.mode_buttons.items():
            button.setAccessibleDescription("Mode")
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.mode_group.addButton(button)
            row.addWidget(button, 1)
            button.toggled.connect(
                lambda checked, mode=mode: checked and self._apply_mode(mode)
            )
        self.mode_buttons[PASSWORD_MODE].setChecked(True)
        self._page.addWidget(self.mode_switch)

    def _build_password_block(self) -> None:
        block = QVBoxLayout()
        block.setSpacing(8)
        self.result_caption = _caption("Password")
        block.addWidget(self.result_caption)

        self.password_label = _label("", "password")
        self.password_label.setWordWrap(True)
        self.password_label.setMinimumHeight(42)
        self.password_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        # Display only: no selection, no context menu, no focus, no drag.
        self.password_label.setTextFormat(Qt.TextFormat.PlainText)
        self.password_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.NoTextInteraction
        )
        self.password_label.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.password_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.password_label.setAccessibleName("Password")

        self.show_button = self._icon_button("Show password", checkable=True)
        self.show_button.toggled.connect(self._on_show_toggled)
        self.refresh_button = self._icon_button("Generate new password")
        self.refresh_button.clicked.connect(self.regenerate_now)

        field = QHBoxLayout()
        field.setSpacing(8)
        field.addWidget(self.password_label, 1)
        field.addWidget(self.show_button, 0, Qt.AlignmentFlag.AlignVCenter)
        field.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignVCenter)
        block.addLayout(field)

        self.strength_label = _label("", "muted")
        meta = QHBoxLayout()
        meta.addWidget(self.strength_label)
        meta.addStretch(1)
        block.addLayout(meta)

        self.warning = _Message("warning", "alert", WARNING_TEXT)
        block.addWidget(self.warning)
        self._page.addLayout(block)

    def _build_length_block(self) -> None:
        block = QVBoxLayout()
        block.setSpacing(4)
        top = QHBoxLayout()
        self.length_caption = _caption("Length")
        top.addWidget(self.length_caption)
        top.addStretch(1)
        self.length_value = _label()
        top.addWidget(self.length_value)
        block.addLayout(top)

        self.length_slider = _with_role(QSlider(Qt.Orientation.Horizontal), "length")
        self.length_slider.setRange(MIN_LENGTH, MAX_LENGTH)
        self.length_slider.setSingleStep(1)
        self.length_slider.setPageStep(4)
        self.length_slider.setValue(DEFAULT_LENGTH)
        self.length_slider.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.length_slider.setAccessibleName("Password length")
        self.length_slider.valueChanged.connect(self._on_length_changed)
        self.length_slider.sliderReleased.connect(self.flush_pending)
        block.addWidget(self.length_slider)

        ends = QHBoxLayout()
        self.length_min_label = _label(str(MIN_LENGTH), "hint")
        self.length_max_label = _label(str(MAX_LENGTH), "hint")
        ends.addWidget(self.length_min_label)
        ends.addStretch(1)
        ends.addWidget(self.length_max_label)
        block.addLayout(ends)
        self._page.addLayout(block)

    def _build_copy_block(self) -> None:
        self.copy_button = _with_role(QPushButton("Copy"), "primary")
        self.copy_button.setIconSize(QSize(16, 16))
        self.copy_button.setAccessibleName("Copy password")
        self.copy_button.setToolTip("Copy password")
        self.copy_button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.copy_button.clicked.connect(self._on_copy_clicked)
        self._page.addWidget(self.copy_button)

        self.copy_notice = _Message("success", "check", COPIED_TEXT)
        self.copy_notice.hide()
        self._page.addWidget(self.copy_notice)

        self.copy_failure = _Message("warning", "alert", COPY_FAILED_TEXT)
        self.copy_failure.hide()
        self._page.addWidget(self.copy_failure)

    def _build_options(self) -> None:
        header = QHBoxLayout()
        header.setSpacing(8)
        self.options_toggle = _with_role(QCheckBox("Options"), "section")
        self.options_toggle.setAccessibleName("Options")
        self.options_toggle.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.options_summary = _label(OPTIONS_SUMMARY, "hint")
        header.addWidget(self.options_toggle)
        header.addWidget(self.options_summary)
        header.addStretch(1)
        self._page.addLayout(header)

        self.options_body = QWidget()
        options = QVBoxLayout(self.options_body)
        options.setContentsMargins(0, 0, 0, 0)
        options.setSpacing(0)

        self.password_options_body = QWidget()
        body = QVBoxLayout(self.password_options_body)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(12)
        self.symbols_row = _SwitchRow("Symbols", "Adds punctuation characters")
        self.shell_safe_row = _SwitchRow("Shell-safe symbols", SHELL_SAFE_HINT, 24)
        self.look_alikes_row = _SwitchRow("Avoid look-alikes", LOOK_ALIKES_HINT)
        for row in self._switch_rows():
            row.switch.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            body.addWidget(row)
        self.symbols_row.switch.setChecked(True)
        self.shell_safe_row.switch.setChecked(True)
        options.addWidget(self.password_options_body)
        self._build_passphrase_options()
        options.addWidget(self.passphrase_options_body)
        self._page.addWidget(self.options_body)

        for row in (*self._switch_rows(), *self._passphrase_switch_rows()):
            row.switch.toggled.connect(self._on_option_changed)
        self.options_toggle.toggled.connect(self._on_options_toggled)
        self.options_body.hide()

    def _build_passphrase_options(self) -> None:
        self.passphrase_options_body = QWidget()
        body = QVBoxLayout(self.passphrase_options_body)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(12)

        separator = QHBoxLayout()
        separator.setSpacing(12)
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(_label("Separator"))
        separator_hint = _label(SEPARATOR_HINT, "hint")
        separator_hint.setWordWrap(True)
        text.addWidget(separator_hint)
        separator.addLayout(text, 1)
        self.separator_switch = QWidget()
        self.separator_switch.setAccessibleName("Separator")
        choices = QHBoxLayout(self.separator_switch)
        choices.setContentsMargins(0, 0, 0, 0)
        choices.setSpacing(4)
        self.separator_group = QButtonGroup(self)
        self.separator_buttons: dict[str, QToolButton] = {}
        for value, label, name in SEPARATOR_CHOICES:
            button = _segment(label, name)
            button.setAccessibleDescription("Separator")
            self.separator_group.addButton(button)
            self.separator_buttons[value] = button
            choices.addWidget(button)
        self.separator_buttons["-"].setChecked(True)
        separator.addWidget(self.separator_switch, 0, Qt.AlignmentFlag.AlignVCenter)
        body.addLayout(separator)

        self.capitalize_row = _SwitchRow("Capitalize words", CAPITALIZE_HINT)
        self.add_number_row = _SwitchRow("Add a number", ADD_NUMBER_HINT)
        for row in self._passphrase_switch_rows():
            row.switch.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            body.addWidget(row)

        for button in self.separator_buttons.values():
            button.toggled.connect(
                lambda checked: checked and self._on_option_changed(checked)
            )
        self.passphrase_options_body.hide()

    def _build_recent(self) -> None:
        header = QHBoxLayout()
        header.setSpacing(8)
        self.recent_toggle = _with_role(QCheckBox("Recent"), "section")
        self.recent_toggle.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.recent_count = _label("0", "badge")
        self.clear_button = _with_role(QPushButton("Clear"), "danger")
        self.clear_button.setAccessibleName("Clear recent passwords")
        self.clear_button.setToolTip("Clear recent passwords")
        self.clear_button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.clear_button.clicked.connect(self.clear_requested)
        header.addWidget(self.recent_toggle)
        header.addWidget(self.recent_count)
        header.addStretch(1)
        header.addWidget(self.clear_button)
        self._page.addLayout(header)

        self.recent_body = QWidget()
        body = QVBoxLayout(self.recent_body)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(8)
        self.recent_rows = QVBoxLayout()
        self.recent_rows.setSpacing(8)
        body.addLayout(self.recent_rows)
        self.recent_empty = _label(RECENT_EMPTY_TEXT, "hint")
        self.recent_empty.setWordWrap(True)
        body.addWidget(self.recent_empty)

        note = QHBoxLayout()
        note.setSpacing(8)
        self.recent_note_icon = _MessageIcon(14)
        note_text = _label(RECENT_NOTE_TEXT, "hint")
        note_text.setWordWrap(True)
        note.addWidget(self.recent_note_icon, 0, Qt.AlignmentFlag.AlignTop)
        note.addWidget(note_text, 1)
        body.addLayout(note)
        self._page.addWidget(self.recent_body)

        self.recent_toggle.toggled.connect(self._on_recent_toggled)
        self.recent_body.hide()
        self.set_recent_count(0)

    def _build_about_button(self) -> None:
        title = self._page.itemAt(0).widget()
        self._page.removeWidget(title)
        row = QHBoxLayout()
        row.addWidget(title)
        row.addStretch(1)
        self.about_button = _with_role(QPushButton("About"), "link")
        self.about_button.setAccessibleName("About Password Studio")
        self.about_button.setToolTip("About Password Studio")
        self.about_button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.about_button.clicked.connect(self.show_about)
        row.addWidget(self.about_button)
        self._page.insertLayout(0, row)

    def _icon_button(self, name: str, checkable: bool = False) -> QToolButton:
        button = _with_role(QToolButton(), "icon")
        button.setCheckable(checkable)
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        button.setIconSize(QSize(16, 16))
        button.setAccessibleName(name)
        button.setToolTip(name)
        return button

    def _switch_rows(self) -> tuple[_SwitchRow, ...]:
        return (self.symbols_row, self.shell_safe_row, self.look_alikes_row)

    def _passphrase_switch_rows(self) -> tuple[_SwitchRow, ...]:
        return (self.capitalize_row, self.add_number_row)

    def _set_tab_order(self) -> None:
        # Hidden controls are skipped, so both option sets can be listed.
        order = [
            *self.mode_buttons.values(),
            self.show_button,
            self.refresh_button,
            self.length_slider,
            self.copy_button,
            self.options_toggle,
            *(row.switch for row in self._switch_rows()),
            *self.separator_buttons.values(),
            *(row.switch for row in self._passphrase_switch_rows()),
            self.recent_toggle,
            self.clear_button,
            self.about_button,
        ]
        for first, second in zip(order, order[1:], strict=False):
            QWidget.setTabOrder(first, second)

    # ----- public API for the clipboard and Recent phase ---------------

    def current_password(self) -> str:
        """Return the shown value, finishing a pending length change first."""
        self.flush_pending()
        return self._password

    @property
    def mode(self) -> str:
        """Return the mode in use, "password" or "passphrase"."""
        return self._mode

    def set_mode(self, mode: str) -> None:
        """Switch to Password or Passphrase mode and generate a new value."""
        if mode not in self.mode_buttons:
            raise ValueError(f"Unknown mode {mode!r}.")
        self.mode_buttons[mode].setChecked(True)

    def options(self) -> dict[str, bool]:
        """Return the password options selected on screen."""
        return {
            "symbols": self.symbols_row.switch.isChecked(),
            "shell_safe": self.shell_safe_row.switch.isChecked(),
            "avoid_ambiguous": self.look_alikes_row.switch.isChecked(),
        }

    def passphrase_options(self) -> dict[str, str | bool]:
        """Return the passphrase options selected on screen."""
        return {
            "separator": next(
                value
                for value, button in self.separator_buttons.items()
                if button.isChecked()
            ),
            "capitalize": self.capitalize_row.switch.isChecked(),
            "add_number": self.add_number_row.switch.isChecked(),
        }

    def flush_pending(self) -> None:
        """Generate now if a length change is still waiting."""
        if self._regenerate_timer.isActive():
            self._regenerate_timer.stop()
            self._regenerate()

    def regenerate_now(self) -> None:
        """Replace the current password right away."""
        self._regenerate_timer.stop()
        self._regenerate()

    def hide_password(self) -> None:
        """Mask the current value again."""
        self.show_button.setChecked(False)

    def discard_password(self) -> None:
        """Remove the current value and cancel pending generation on close."""
        self._regenerate_timer.stop()
        self._password = ""
        self._parts = []
        self.hide_password()
        self._update_password_view()

    def show_copy_notice(self) -> None:
        """Show the static "Copied" strip under the Copy button."""
        self.copy_notice.show()
        self._fit_height()

    def hide_copy_notice(self) -> None:
        """Hide the "Copied" strip."""
        self.copy_notice.hide()
        self._fit_height()

    def show_copy_failure(self) -> None:
        """Show that the requested copy could not be completed."""
        self.copy_failure.show()
        self._fit_height()

    def hide_copy_failure(self) -> None:
        """Dismiss the copy failure when a new copy starts or on shutdown."""
        if not self.copy_failure.isHidden():
            self.copy_failure.hide()
            self._fit_height()

    def set_recent_count(self, count: int) -> None:
        """Sync the badge, Clear button and empty text with the Recent rows."""
        self.recent_count.setText(str(count))
        self.recent_count.setVisible(count > 0)
        self.clear_button.setEnabled(count > 0)
        self.recent_empty.setVisible(count == 0)
        self.recent_toggle.setAccessibleName(f"Recent, {count} items")
        self._fit_height()

    @property
    def theme(self) -> str:
        """Return the icon theme in use, "light" or "dark"."""
        return self._theme

    # ----- behaviour ---------------------------------------------------

    def _is_passphrase(self) -> bool:
        return self._mode == PASSPHRASE_MODE

    def _regenerate(self) -> None:
        count = self.length_slider.value()
        if self._is_passphrase():
            options = self.passphrase_options()
            self._separator = options["separator"]
            self._parts = passphrase_parts(
                count, options["capitalize"], options["add_number"]
            )
            self._password = self._separator.join(self._parts)
        else:
            self._parts = []
            self._password = generate_password(count, **self.options())
        self._update_password_view()

    def shown_text(self) -> str:
        """Return the revealed value with the points where it may wrap.

        Display only: the wrap points are never part of the copied value.
        """
        if not self._parts:
            return WRAP_POINT.join(self._password)
        # Wrap only after a separator, never inside a word.
        words = (
            part.replace("-", f"{WORD_JOINER}-{WORD_JOINER}") for part in self._parts
        )
        return (self._separator + WRAP_POINT).join(words)

    def _update_password_view(self) -> None:
        shown = self.show_button.isChecked()
        size = len(self._password)
        if shown:
            self.password_label.setText(self.shown_text())
        else:
            self.password_label.setText(WRAP_POINT.join(MASK_CHARACTER * size))
        state = "shown" if shown else "hidden"
        self.password_label.setAccessibleDescription(f"{size} characters, {state}")

    def _update_summary(self) -> None:
        if not self._ready:
            return
        if self._is_passphrase():
            self._update_passphrase_summary()
            return
        length = self.length_slider.value()
        options = self.options()
        bits = strength_bits(length, **options)
        self.strength_label.setText(f"Strength estimate ≈ {round(bits)} bits")
        self.length_value.setText(f"{length} characters")
        self.length_slider.setAccessibleDescription(f"{length} characters")
        self.warning.setVisible(length < WARN_BELOW_LENGTH)

        # Shell-safe keeps its stored value while Symbols is off.
        symbols = options["symbols"]
        self.shell_safe_row.setEnabled(symbols)
        self.shell_safe_row.set_hint(
            SHELL_SAFE_HINT if symbols else SHELL_SAFE_OFF_HINT
        )
        self.options_summary.setVisible(
            not self.options_toggle.isChecked() and symbols and options["shell_safe"]
        )
        self._fit_height()

    def _update_passphrase_summary(self) -> None:
        count = self.length_slider.value()
        options = self.passphrase_options()
        bits = passphrase_bits(count, options["add_number"])
        self.strength_label.setText(f"Strength estimate ≈ {round(bits)} bits")
        self.length_value.setText(f"{count} words")
        self.length_slider.setAccessibleDescription(f"{count} words")
        self.warning.setVisible(False)
        self.options_summary.setVisible(False)
        self._fit_height()

    def _apply_mode(self, mode: str) -> None:
        if mode == self._mode:
            return
        self._regenerate_timer.stop()
        self._mode = mode
        passphrase = self._is_passphrase()
        noun = "Passphrase" if passphrase else "Password"
        self.result_caption.setText(noun.upper())
        self.password_label.setAccessibleName(noun)
        self.length_caption.setText("WORDS" if passphrase else "LENGTH")
        low, high = (MIN_WORDS, MAX_WORDS) if passphrase else (MIN_LENGTH, MAX_LENGTH)
        with QSignalBlocker(self.length_slider):
            self.length_slider.setRange(low, high)
            self.length_slider.setPageStep(2 if passphrase else 4)
            self.length_slider.setValue(self._slider_values[mode])
        self.length_slider.setAccessibleName(
            "Number of words" if passphrase else "Password length"
        )
        self.length_min_label.setText(str(low))
        self.length_max_label.setText(str(high))
        self.password_options_body.setVisible(not passphrase)
        self.passphrase_options_body.setVisible(passphrase)
        self._update_action_names()
        self._update_summary()
        self._regenerate()

    def _update_action_names(self) -> None:
        noun = "passphrase" if self._is_passphrase() else "password"
        verb = "Hide" if self.show_button.isChecked() else "Show"
        names = (
            (self.show_button, f"{verb} {noun}"),
            (self.refresh_button, f"Generate new {noun}"),
            (self.copy_button, f"Copy {noun}"),
        )
        for button, name in names:
            button.setAccessibleName(name)
            button.setToolTip(name)

    def _on_length_changed(self, value: int) -> None:
        # Labels follow the slider at once; the value follows once it settles.
        self._slider_values[self._mode] = value
        self._update_summary()
        self._regenerate_timer.start()

    def _on_option_changed(self, _checked: bool) -> None:
        self._update_summary()
        self.regenerate_now()

    def _on_show_toggled(self, shown: bool) -> None:
        self.flush_pending()
        self._update_action_names()
        self._update_icons()
        self._update_password_view()

    def _on_copy_clicked(self) -> None:
        self.flush_pending()
        self.copy_requested.emit()

    def _on_options_toggled(self, opened: bool) -> None:
        self.options_body.setVisible(opened)
        self._update_summary()

    def _on_recent_toggled(self, opened: bool) -> None:
        self.recent_body.setVisible(opened)
        self._fit_height()

    def _on_color_scheme_changed(self, scheme: Qt.ColorScheme) -> None:
        self._theme = theme_name(scheme)
        self._update_icons()

    def show_about(self) -> None:
        """Open the About window over this window."""
        AboutDialog(self).exec()

    def _update_icons(self) -> None:
        if not self._theme:
            return
        theme = self._theme
        shown = self.show_button.isChecked()
        self.show_button.setIcon(load_icon("eye-off" if shown else "eye", theme))
        self.refresh_button.setIcon(load_icon("refresh", theme))
        self.copy_button.setIcon(load_icon("copy", theme))
        self.recent_note_icon.set_icon(load_icon("clock", theme))
        self.warning.set_theme(theme)
        self.copy_notice.set_theme(theme)
        self.copy_failure.set_theme(theme)

    def _fit_height(self) -> None:
        """Grow or shrink to the content, then scroll past the screen height."""
        if not self._ready:
            return
        content = self._scroll.widget()
        layout = content.layout()
        layout.activate()
        wanted = layout.totalHeightForWidth(self.width())
        if wanted <= 0:
            wanted = content.sizeHint().height()
        screen = self.screen() or QGuiApplication.primaryScreen()
        if screen is not None:
            wanted = min(wanted, screen.availableGeometry().height() - 48)
        self.resize(self.width(), wanted)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # Width changes rewrap text, so the needed height can change too.
        if event.oldSize().width() != event.size().width():
            QTimer.singleShot(0, self._fit_height)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        # Enter activates the focused button, the same as Space.
        focused = self.focusWidget()
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and isinstance(
            focused, QAbstractButton
        ):
            focused.animateClick()
            return
        super().keyPressEvent(event)
