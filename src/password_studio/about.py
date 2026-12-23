# =============================================================================
# Project     : Password Studio
# File        : about.py
# Description : Show the compact About window with the developer card.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Show the compact About window with the developer card."""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import (
    QDesktopServices,
    QFont,
    QGuiApplication,
    QIcon,
    QPainter,
    QPaintEvent,
)
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from password_studio import __version__
from password_studio.theme import theme_name

_PACKAGE = Path(__file__).resolve().parent
APP_ICON = _PACKAGE / "app_icon" / "B-keyhole-shield.svg"
# The author's personal mark, copied unchanged from the brand kit.
DEVELOPER_LOGOS = {
    "light": _PACKAGE / "brand" / "mn-logo-light.svg",
    "dark": _PACKAGE / "brand" / "mn-logo-dark.svg",
}
DEVELOPER_LOGO_SIZE = QSize(40, 40)

AUTHOR = "Mohamed Nabel"
ROLE = "Procurement & Operations Professional | Python Automation"
COPYRIGHT = f"© 2026 {AUTHOR}"
FEATURES = (
    "Strong random passwords from 8 to 64 characters.",
    "Passphrases of 4 to 10 random words.",
    "Symbols, shell-safe symbols and look-alike filtering.",
    "Strength estimate in bits, with a warning under 12 characters.",
    "The clipboard clears 30 seconds after copying, only if "
    "Password Studio still owns the copied content.",
    "Recent is never saved to disk and clears after 5 minutes "
    "of inactivity or normal exit.",
)
UPDATES = (
    "Clarified clipboard and Recent cleanup",
    "Clarified the strength estimate",
)
LINKS = (
    ("GitHub", "https://github.com/mohamednabel91"),
    ("LinkedIn", "https://www.linkedin.com/in/mohamed-nabel-abdeldayem-b80174a5/"),
    ("Website", "https://mohamed-nabel.pages.dev/"),
)


def _label(text: str, role: str | None = None, wrap: bool = False) -> QLabel:
    label = QLabel(text)
    if role:
        label.setProperty("role", role)
    label.setWordWrap(wrap)
    return label


class _Picture(QWidget):
    """Paint an SVG at a fixed size and the screen's pixel ratio."""

    def __init__(self, size: QSize) -> None:
        super().__init__()
        self.setFixedSize(size)
        self._icon = QIcon()

    def set_file(self, path: Path) -> None:
        self._icon = QIcon(str(path))
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            self._icon.paint(painter, self.rect())


class AboutDialog(QDialog):
    """Version, key features, latest updates and the developer card."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About Password Studio")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(14)

        head = QHBoxLayout()
        head.setSpacing(12)
        icon = _Picture(QSize(40, 40))
        icon.set_file(APP_ICON)
        head.addWidget(icon)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(_label("Password Studio", "title"))
        version = QHBoxLayout()
        version.addWidget(_label(f"Version {__version__}", "badge"))
        version.addStretch(1)
        titles.addLayout(version)
        head.addLayout(titles, 1)
        layout.addLayout(head)

        layout.addLayout(self._list("Key features", FEATURES))
        layout.addLayout(self._list(f"Latest updates (v{__version__})", UPDATES))

        card = QFrame()
        card.setProperty("role", "row")
        developer = QHBoxLayout(card)
        developer.setContentsMargins(12, 10, 12, 8)
        developer.setSpacing(12)
        self.developer_logo = _Picture(DEVELOPER_LOGO_SIZE)
        self.developer_logo.setObjectName("aboutLogo")
        self.developer_logo.setAccessibleName(f"{AUTHOR} logo")
        developer.addWidget(self.developer_logo, 0, Qt.AlignmentFlag.AlignVCenter)
        text = QVBoxLayout()
        text.setSpacing(2)
        self.developer_name = _label(f"Developed by {AUTHOR}")
        font = self.developer_name.font()
        font.setBold(True)
        self.developer_name.setFont(font)
        text.addWidget(self.developer_name)
        text.addWidget(_label(ROLE, "muted", wrap=True))
        links = QHBoxLayout()
        links.setSpacing(2)
        self.link_buttons: dict[str, QPushButton] = {}
        for name, url in LINKS:
            link = QPushButton(name)
            link.setProperty("role", "link")
            link.setAccessibleName(f"Open {name}")
            link.setToolTip(url)
            link.setCursor(Qt.CursorShape.PointingHandCursor)
            link.clicked.connect(
                lambda _=False, target=url: QDesktopServices.openUrl(QUrl(target))
            )
            links.addWidget(link)
            self.link_buttons[name] = link
        links.addStretch(1)
        text.addLayout(links)
        developer.addLayout(text, 1)
        layout.addWidget(card)

        foot = QHBoxLayout()
        foot.addWidget(_label(COPYRIGHT, "hint"))
        foot.addStretch(1)
        close = QPushButton("Close")
        close.setProperty("role", "primary")
        close.setDefault(True)
        close.clicked.connect(self.accept)
        foot.addWidget(close)
        layout.addLayout(foot)

        hints = QGuiApplication.styleHints()
        hints.colorSchemeChanged.connect(self._on_color_scheme_changed)
        self._on_color_scheme_changed(hints.colorScheme())

    def _list(self, title: str, lines: tuple[str, ...]) -> QVBoxLayout:
        section = QVBoxLayout()
        section.setSpacing(4)
        # Same caption styling as the main window: QSS has no letter-spacing.
        heading = _label(title.upper(), "caption")
        font = heading.font()
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.6)
        heading.setFont(font)
        section.addWidget(heading)
        for line in lines:
            section.addWidget(_label(f"•  {line}", "muted", wrap=True))
        return section

    @property
    def logo_theme(self) -> str:
        """Return the logo theme in use, "light" or "dark"."""
        return self._logo_theme

    def _on_color_scheme_changed(self, scheme: Qt.ColorScheme) -> None:
        self._logo_theme = theme_name(scheme)
        self.developer_logo.set_file(DEVELOPER_LOGOS[self._logo_theme])
