# =============================================================================
# Project     : Password Studio
# File        : clipboard.py
# Description : Copy passwords with expiring clipboard ownership.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Copy passwords with expiring clipboard ownership."""

from typing import Protocol
from uuid import uuid4

from PySide6.QtCore import QMimeData, QObject, Qt, QTimer, Signal

COPY_TIMEOUT_MS = 30_000
COPY_TOKEN_FORMAT = "application/x-password-studio-copy-token"
_WINDOWS_EXCLUSION_FORMATS = (
    "ExcludeClipboardContentFromMonitorProcessing",
    "CanIncludeInClipboardHistory",
    "CanUploadToCloudClipboard",
)
# Windows BOOL options are serialized as four little-endian bytes.
_DWORD_ZERO = (0).to_bytes(4, "little")


class ClipboardPort(Protocol):
    """Provide the QClipboard operations needed by password copying."""

    def setMimeData(self, data: QMimeData) -> None: ...
    def ownsClipboard(self) -> bool: ...
    def mimeData(self) -> QMimeData | None: ...
    def clear(self) -> None: ...


def _password_mime_data(password: str, token: bytes) -> QMimeData:
    data = QMimeData()
    data.setText(password)
    data.setData(COPY_TOKEN_FORMAT, token)
    # Qt registers the value inside the quotes as a native Windows format.
    for name in _WINDOWS_EXCLUSION_FORMATS:
        data.setData(f'application/x-qt-windows-mime;value="{name}"', _DWORD_ZERO)
    return data


class PasswordClipboard(QObject):
    """Manage a single explicit copy and its expiration."""

    expired = Signal()

    def __init__(self, clipboard: ClipboardPort, parent: QObject) -> None:
        super().__init__(parent)
        self._clipboard = clipboard
        self._token: bytes | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(COPY_TIMEOUT_MS)
        self._timer.timeout.connect(self._expire)

    def copy(self, password: str) -> bool:
        """Publish the password and start a new timer if we own the copy."""
        token = uuid4().bytes
        self._clipboard.setMimeData(_password_mime_data(password, token))
        if not self._owns(token):
            return False
        self._token = token
        self._timer.start(COPY_TIMEOUT_MS)
        return True

    def clear_if_owned(self) -> bool:
        """Clear only our current clipboard item and retire its timer."""
        self._timer.stop()
        token, self._token = self._token, None
        if token is not None and self._owns(token):
            self._clipboard.clear()
            return True
        return False

    def _owns(self, token: bytes) -> bool:
        if not self._clipboard.ownsClipboard():
            return False
        data = self._clipboard.mimeData()
        return data is not None and bytes(data.data(COPY_TOKEN_FORMAT)) == token

    def _expire(self) -> None:
        self.clear_if_owned()
        self.expired.emit()
