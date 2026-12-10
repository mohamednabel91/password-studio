# =============================================================================
# Project     : Password Studio
# File        : build_icons.py
# Description : Regenerate the selected Keyhole Shield app icon exports.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

r"""Regenerate Keyhole Shield PNG and ICO files from the approved SVGs.

From the repo root, use the project Python environment:

    .venv\Scripts\python.exe -B design/build_icons.py

Pass --out DIR to select an export directory. Add --check to compare its
exports with the rendered bytes without writing files.
"""

import argparse
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ASSETS = Path(__file__).resolve().parents[1] / "src/password_studio/app_icon"
NAME = "B-keyhole-shield"
SIZES = (16, 24, 32, 48, 64, 128, 256)


def render(svg_text: str, size: int) -> QImage:
    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
    if not renderer.isValid():
        raise ValueError("Invalid icon SVG")
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    # Match the approved exports' 96 DPI metadata independently of the host.
    image.setDotsPerMeterX(3780)
    image.setDotsPerMeterY(3780)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return image


def png_bytes(image: QImage) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):
        raise OSError("Could not encode icon PNG")
    return bytes(data)


def dib_bytes(image: QImage) -> bytes:
    """32-bit BGRA DIB with an empty AND mask, as classic ICO frames use."""
    size = image.width()
    header = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    rows = []
    for y in range(size - 1, -1, -1):
        row = bytearray()
        for x in range(size):
            c = image.pixelColor(x, y)
            row += bytes((c.blue(), c.green(), c.red(), c.alpha()))
        rows.append(bytes(row))
    mask_row = b"\x00" * (((size + 31) // 32) * 4)
    return header + b"".join(rows) + mask_row * size


def ico_bytes(images: dict[int, QImage]) -> bytes:
    frames = []
    for size in SIZES:
        # PNG for 256 px (Vista+ standard), DIB for the smaller frames.
        data = png_bytes(images[size]) if size == 256 else dib_bytes(images[size])
        frames.append((size, data))
    offset = 6 + 16 * len(frames)
    head = struct.pack("<HHH", 0, 1, len(frames))
    entries, blobs = b"", b""
    for size, data in frames:
        dim = 0 if size == 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        blobs += data
        offset += len(data)
    return head + entries + blobs


def main() -> int:
    """Write or verify exports in the selected directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ASSETS, help="Export directory")
    parser.add_argument("--check", action="store_true", help="Verify without writing")
    args = parser.parse_args()

    master = (ASSETS / f"{NAME}.svg").read_text(encoding="utf-8")
    images = {}
    for size in SIZES:
        svg = master
        if size in (16, 24):
            svg = (ASSETS / f"{NAME}-{size}.svg").read_text(encoding="utf-8")
        images[size] = render(svg, size)

    exports = {
        args.out / "png" / f"{NAME}-{size}.png": png_bytes(image)
        for size, image in images.items()
    }
    exports[args.out / f"{NAME}.ico"] = ico_bytes(images)
    if not args.check:
        (args.out / "png").mkdir(parents=True, exist_ok=True)
        for path, data in exports.items():
            path.write_bytes(data)
        return 0

    failures = 0
    for path, data in exports.items():
        try:
            same = path.read_bytes() == data
        except FileNotFoundError:
            print(f"Missing icon export: {path}", file=sys.stderr)
            failures += 1
        else:
            if not same:
                print(f"Different icon export: {path}", file=sys.stderr)
                failures += 1
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
