"""Generate `icon.ico` for PyInstaller's --icon flag.

Reuses the same gradient + '猪' draw recipe as ui.make_app_icon(), but exports
a multi-size Windows .ico file (Pillow not required — pure-Python ICO packing
of PNG-encoded entries, supported by Vista+).
"""
import os
import struct
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import Qt, QBuffer
from PySide6.QtGui import QPixmap, QPainter, QColor, QLinearGradient, QFont
from PySide6.QtWidgets import QApplication

ACCENT = '#00a1d6'
PINK = '#fb7299'

# Standard Windows icon sizes. 256 must be present so Explorer's "extra large"
# view shows a crisp icon (Win7+).
SIZES = (16, 24, 32, 48, 64, 128, 256)


def _cjk_bold_font(pixel_size: int) -> QFont:
    """A bold sans-serif font with explicit CJK-capable fallback chain.

    On Windows the first family found is used; if a glyph is missing the next
    family in the list is consulted. This avoids the icon rendering as a
    placeholder box on systems where the default font lacks CJK glyphs.
    """
    f = QFont()
    if hasattr(f, 'setFamilies'):
        f.setFamilies([
            'Microsoft YaHei UI',
            'Microsoft YaHei',
            '微软雅黑',
            'SimHei',
            'PingFang SC',
            'Noto Sans CJK SC',
            'WenQuanYi Micro Hei',
            'sans-serif',
        ])
    else:
        f.setFamily('Microsoft YaHei')
    f.setPixelSize(pixel_size)
    f.setBold(True)
    f.setStyleHint(QFont.SansSerif, QFont.PreferAntialias)
    return f


def render_png(size: int) -> bytes:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)

    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0, QColor(ACCENT))
    grad.setColorAt(1, QColor(PINK))
    p.setBrush(grad)
    p.setPen(Qt.NoPen)
    margin = max(1, size // 16)
    radius = max(2, size // 5)
    p.drawRoundedRect(margin, margin, size - 2 * margin, size - 2 * margin,
                      radius, radius)

    p.setPen(QColor('white'))
    p.setFont(_cjk_bold_font(int(size * 0.62)))
    p.drawText(pm.rect(), Qt.AlignCenter, '猪')
    p.end()

    buf = QBuffer()
    buf.open(QBuffer.WriteOnly)
    pm.save(buf, 'PNG')
    return bytes(buf.data())


def write_ico(path: str, sizes=SIZES):
    images = [(s, render_png(s)) for s in sizes]

    with open(path, 'wb') as f:
        # ICONDIR: reserved=0, type=1 (icon), count
        f.write(struct.pack('<HHH', 0, 1, len(images)))

        # ICONDIRENTRY x N
        offset = 6 + 16 * len(images)
        for size, png in images:
            w = h = (0 if size >= 256 else size)  # 0 means 256
            f.write(struct.pack(
                '<BBBBHHII',
                w, h,            # width, height
                0,               # color palette (0 = no palette)
                0,               # reserved
                1,               # color planes
                32,              # bits per pixel
                len(png),        # data size
                offset,          # offset to data
            ))
            offset += len(png)

        # Image data
        for _, png in images:
            f.write(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'icon.ico'
    QApplication.instance() or QApplication([])
    write_ico(out)
    print(f'wrote {out} ({os.path.getsize(out)} bytes, {len(SIZES)} sizes)')


if __name__ == '__main__':
    main()
