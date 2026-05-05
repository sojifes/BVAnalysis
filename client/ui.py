"""Settings / collection-list / help dialogs + shared QSS theme."""
import sys

from PySide6.QtCore import Qt, QObject, QRunnable, QThreadPool, Signal, Slot, QTimer
from PySide6.QtGui import QPixmap, QPainter, QColor, QLinearGradient, QFont, QIcon
from PySide6.QtWidgets import (
    QApplication, QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QCheckBox, QPushButton, QFileDialog, QFrame, QScrollArea,
    QMessageBox, QSizePolicy,
)

from config import Config, set_autostart


# ---------------------------------------------------------------- Theme

ACCENT = '#00a1d6'
PINK = '#fb7299'

STYLE = """
* {
    color: #ecedf5;
    font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 13px;
}
QWidget#root {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #0a0d18, stop:0.5 #0e1422, stop:1 #15182a);
}
QFrame#card {
    background-color: rgba(20, 24, 38, 178);
    border: 1px solid rgba(255, 255, 255, 18);
    border-radius: 14px;
}
QLabel#title { font-size: 19px; font-weight: 700; }
QLabel#h2    { font-size: 14px; font-weight: 600; padding-top: 4px; }
QLabel#subtitle { color: #8a90a6; font-size: 12px; }
QLabel#hint     { color: #5d6379; font-size: 11px; }

QLineEdit {
    background-color: rgba(255, 255, 255, 12);
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 8px;
    padding: 8px 12px;
    color: #ecedf5;
    selection-background-color: #00a1d6;
}
QLineEdit:focus {
    border-color: #00a1d6;
    background-color: rgba(255, 255, 255, 18);
}
QLineEdit:disabled { color: #5d6379; }

QCheckBox {
    spacing: 10px;
    padding: 4px 0;
    color: #ecedf5;
}
QCheckBox:disabled { color: #5d6379; }
QCheckBox::indicator {
    width: 18px; height: 18px;
    border: 1px solid rgba(255, 255, 255, 50);
    border-radius: 5px;
    background-color: rgba(255, 255, 255, 12);
}
QCheckBox::indicator:hover { border-color: #38c0ee; }
QCheckBox::indicator:checked {
    background-color: #00a1d6;
    border-color: #00a1d6;
}
QCheckBox::indicator:disabled {
    background-color: rgba(255, 255, 255, 5);
    border-color: rgba(255, 255, 255, 20);
}

QPushButton {
    background-color: rgba(255, 255, 255, 12);
    border: 1px solid rgba(255, 255, 255, 36);
    border-radius: 8px;
    padding: 7px 16px;
    color: #ecedf5;
    font-weight: 500;
}
QPushButton:hover {
    background-color: rgba(255, 255, 255, 22);
    border-color: #00a1d6;
}
QPushButton:pressed { background-color: rgba(0, 161, 214, 60); }
QPushButton:disabled { color: #5d6379; border-color: rgba(255,255,255,18); }

QPushButton#primary {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #00a1d6, stop:1 #007cb8);
    border: none;
    color: white;
    font-weight: 600;
    padding: 8px 20px;
}
QPushButton#primary:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #38c0ee, stop:1 #00a1d6);
}

QPushButton[role="copy"] { min-width: 96px; }
QPushButton[role="copy"][state="just"] {
    background-color: rgba(106, 209, 124, 35);
    border-color: rgba(106, 209, 124, 110);
    color: #6ad17c;
}
QPushButton[role="copy"][state="prev"] {
    background-color: rgba(212, 177, 105, 30);
    border-color: rgba(212, 177, 105, 90);
    color: #d4b169;
}
QPushButton[role="copy"][state="error"] {
    background-color: rgba(240, 107, 107, 30);
    border-color: rgba(240, 107, 107, 110);
    color: #f06b6b;
}

QFrame[role="row"] {
    background-color: rgba(255, 255, 255, 8);
    border: 1px solid transparent;
    border-radius: 9px;
}
QFrame[role="row"]:hover {
    background-color: rgba(255, 255, 255, 18);
    border-color: rgba(255, 255, 255, 24);
}
QFrame[role="row"][state="just"] {
    background-color: rgba(106, 209, 124, 28);
    border-color: rgba(106, 209, 124, 80);
}
QFrame[role="row"][state="just"]:hover {
    background-color: rgba(106, 209, 124, 42);
    border-color: rgba(106, 209, 124, 110);
}
QFrame[role="row"][state="prev"] {
    background-color: rgba(212, 177, 105, 22);
    border-color: rgba(212, 177, 105, 65);
}
QFrame[role="row"][state="prev"]:hover {
    background-color: rgba(212, 177, 105, 36);
    border-color: rgba(212, 177, 105, 95);
}
QLabel[role="num"] {
    color: #5d6379; font-weight: 600;
    min-width: 36px; max-width: 36px;
}
QLabel[role="rowTitle"] { color: #ecedf5; }

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical {
    background: transparent; width: 8px; margin: 0;
    border: none;
}
QScrollBar::handle:vertical {
    background: rgba(255, 255, 255, 40);
    border-radius: 4px; min-height: 24px;
}
QScrollBar::handle:vertical:hover { background: rgba(255, 255, 255, 70); }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""


def _cjk_icon_font(pixel_size: int) -> QFont:
    """Bold sans-serif with explicit CJK-capable fallback chain. Same as the
    one in make_icon.py — kept inline here to avoid an extra import."""
    f = QFont()
    if hasattr(f, 'setFamilies'):
        f.setFamilies([
            'Microsoft YaHei UI', 'Microsoft YaHei', '微软雅黑',
            'SimHei', 'PingFang SC', 'Noto Sans CJK SC',
            'WenQuanYi Micro Hei', 'sans-serif',
        ])
    else:
        f.setFamily('Microsoft YaHei')
    f.setPixelSize(pixel_size)
    f.setBold(True)
    f.setStyleHint(QFont.SansSerif, QFont.PreferAntialias)
    return f


def make_app_icon() -> QIcon:
    """Generate a 64x64 gradient icon with '猪' character — no asset file needed."""
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    grad = QLinearGradient(0, 0, 64, 64)
    grad.setColorAt(0, QColor(ACCENT))
    grad.setColorAt(1, QColor(PINK))
    p.setBrush(grad)
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(4, 4, 56, 56, 14, 14)
    p.setPen(QColor('white'))
    p.setFont(_cjk_icon_font(40))  # 64 * 0.62 ≈ 40
    p.drawText(pm.rect(), Qt.AlignCenter, '猪')
    p.end()
    return QIcon(pm)


def repolish(w: QWidget):
    w.style().unpolish(w)
    w.style().polish(w)


# ---------------------------------------------------------------- Toast popup

class Toast(QWidget):
    """Custom bottom-right notification popup.

    We use this instead of `QSystemTrayIcon.showMessage()` because the latter
    routes through the Windows Action Center, which plays its OWN notification
    sound that the application cannot suppress — making the user's
    'play_sound = false' setting feel ignored.

    Only one toast is ever on screen; a new one replaces the previous.
    """

    _current: 'Toast | None' = None
    WIDTH = 360
    MARGIN = 16

    @classmethod
    def show_message(cls, message: str, kind: str = 'info', duration_ms: int = 3500):
        if cls._current is not None:
            try:
                cls._current.close()
            except Exception:
                pass
            cls._current = None
        t = cls(message, kind, duration_ms)
        cls._current = t
        t.show()
        return t

    def __init__(self, message: str, kind: str = 'info', duration_ms: int = 3500):
        super().__init__(
            None,
            Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
            | Qt.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_DeleteOnClose)

        accent = {'info': '#38c0ee', 'warn': '#f0b06b', 'error': '#f06b6b'}.get(kind, '#38c0ee')
        bullet = {'info': '✓', 'warn': '!', 'error': '⚠'}.get(kind, '·')

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setObjectName('toast')
        card.setStyleSheet(f"""
            QFrame#toast {{
                background-color: rgba(18, 22, 36, 245);
                border: 1px solid rgba(255, 255, 255, 28);
                border-left: 3px solid {accent};
                border-radius: 10px;
            }}
            QLabel#toastTitle {{
                color: {accent}; font-weight: 600; font-size: 12px;
                letter-spacing: 0.04em;
            }}
            QLabel#toastMsg {{
                color: #ecedf5; font-size: 13px;
            }}
            QLabel#toastIcon {{
                color: {accent}; font-size: 18px; font-weight: 700;
                min-width: 22px;
            }}
        """)
        cl = QHBoxLayout(card)
        cl.setContentsMargins(16, 12, 16, 12)
        cl.setSpacing(12)

        icon = QLabel(bullet)
        icon.setObjectName('toastIcon')
        icon.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        cl.addWidget(icon)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        title_lbl = QLabel('猪猪B站解析')
        title_lbl.setObjectName('toastTitle')
        text_box.addWidget(title_lbl)
        msg_lbl = QLabel(message)
        msg_lbl.setObjectName('toastMsg')
        msg_lbl.setWordWrap(True)
        text_box.addWidget(msg_lbl)
        cl.addLayout(text_box, 1)

        outer.addWidget(card)

        self.setFixedWidth(self.WIDTH)
        self.adjustSize()

        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.right() - self.width() - self.MARGIN
        y = screen.bottom() - self.height() - self.MARGIN
        self.move(x, y)

        QTimer.singleShot(max(800, int(duration_ms)), self.close)

    def mousePressEvent(self, ev):
        self.close()

    def closeEvent(self, ev):
        if Toast._current is self:
            Toast._current = None
        super().closeEvent(ev)


# ---------------------------------------------------------------- Async worker

class _WorkerSignals(QObject):
    done = Signal(object)
    error = Signal(str)


class _Worker(QRunnable):
    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = _WorkerSignals()

    @Slot()
    def run(self):
        try:
            self.signals.done.emit(self.fn(*self.args, **self.kwargs))
        except Exception as e:
            self.signals.error.emit(str(e))


def submit(fn, on_done, on_error=None, *args, **kwargs):
    """Run `fn(*args, **kwargs)` on the global thread pool, post result to GUI."""
    w = _Worker(fn, *args, **kwargs)
    w.signals.done.connect(on_done)
    if on_error:
        w.signals.error.connect(on_error)
    QThreadPool.globalInstance().start(w)


# ---------------------------------------------------------------- Copy button

class JustCopiedTracker:
    """Coordinates the 'just copied' (green) state across a set of CopyButtons.

    Tracks a *key* — not a single button. Multiple buttons sharing the same
    key (e.g. the "current video" row and the matching row in the list below)
    are all green simultaneously. When a button with a *different* key is
    clicked, every button with the previously-tracked key falls back to the
    'previously copied' (amber) state, and every button matching the new key
    is promoted to green.
    """
    def __init__(self):
        self._current_key: str | None = None
        self._buttons: list['CopyButton'] = []

    def register(self, btn: 'CopyButton'):
        if btn not in self._buttons:
            self._buttons.append(btn)

    @property
    def current_key(self) -> 'str | None':
        return self._current_key

    def set(self, key: str):
        if self._current_key == key:
            return
        old_key = self._current_key
        self._current_key = key
        if old_key is not None:
            for b in list(self._buttons):
                if b.key == old_key:
                    b.fall_to_previously_copied()
        for b in list(self._buttons):
            if b.key == key:
                b.promote_to_just_copied()


class CopyButton(QPushButton):
    """Three-state button. Calls `fetch_url()` on first click to resolve, then
    re-uses the cached URL on subsequent clicks. Persists `key` in
    `config.copied_keys` after a successful copy.

    The 'just copied' green state does NOT auto-revert on a timer — it
    persists until another CopyButton sharing the same `tracker` successfully
    copies, at which point this button drops to the 'previously copied' amber.
    Error state still auto-reverts after a short delay.
    """

    ERROR_MS = 2800

    # Emitted whenever the button's visual `state` property changes.
    # Values: 'idle' | 'just' | 'prev' | 'error'. The containing row listens
    # to mirror the same color treatment in its background.
    state_changed = Signal(str)

    def __init__(self, key: str, fetch_url, config: Config,
                 *, cached_url: str | None = None, just_copied: bool = False,
                 tracker: JustCopiedTracker | None = None):
        super().__init__()
        self.key = key
        self.fetch_url = fetch_url
        self.config = config
        self._cached_url: str | None = cached_url
        self._tracker = tracker
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._reset)
        self.setProperty('role', 'copy')
        self.setCursor(Qt.PointingHandCursor)
        if tracker is not None:
            tracker.register(self)
        if just_copied:
            # Caller already wrote this URL to the clipboard. Persist the
            # copied mark defensively so that when this button later gets
            # demoted by the tracker, it falls to the 'previously copied'
            # amber state (not back to the neutral 'idle' state).
            self.config.mark_copied(self.key)
            if tracker is not None:
                tracker.set(self.key)
            else:
                self._mark_just()
        elif tracker is not None and tracker.current_key == self.key:
            # An earlier-constructed sibling with this same key is already
            # the live 'just' button — match its state.
            self._mark_just()
        else:
            self._reset()
        self.clicked.connect(self._on_click)

    def _reset(self):
        prev = self.key in self.config.copied_keys
        s = 'prev' if prev else 'idle'
        self.setProperty('state', s)
        self.setText('↻ 再次复制' if prev else '解析并复制')
        self.setEnabled(True)
        repolish(self)
        self.state_changed.emit(s)

    def _mark_just(self):
        self.setProperty('state', 'just')
        self.setText('✓ 已复制')
        self.setEnabled(True)
        repolish(self)
        self.state_changed.emit('just')

    def fall_to_previously_copied(self):
        """Called by the tracker when this button's key is no longer current."""
        if self.property('state') == 'just':
            self._reset()

    def promote_to_just_copied(self):
        """Called by the tracker when this button's key becomes current."""
        if self.property('state') != 'just':
            self._mark_just()

    def _set_state(self, state: str, text: str, revert_ms: int = 0):
        self.setProperty('state', state)
        self.setText(text)
        repolish(self)
        self.state_changed.emit(state)
        if revert_ms:
            self._timer.start(revert_ms)

    def _on_click(self):
        if not self.isEnabled():
            return
        self.setEnabled(False)
        self._timer.stop()
        if self._cached_url:
            self._copy_and_mark(self._cached_url)
        else:
            self._set_state('idle', '解析中...')
            submit(self.fetch_url, self._on_fetched, self._on_error)

    def _on_fetched(self, url):
        if not url:
            self._on_error('未拿到直链')
            return
        self._cached_url = url
        self._copy_and_mark(url)

    def _copy_and_mark(self, url: str):
        QApplication.clipboard().setText(url)
        self.config.mark_copied(self.key)
        if self._tracker is not None:
            # tracker.set demotes any old-key buttons and promotes every
            # button matching this key (including self) to the 'just' state.
            self._tracker.set(self.key)
        else:
            self._mark_just()
        self.setEnabled(True)

    def _on_error(self, msg: str):
        # Errors still auto-revert (the click did not produce a successful copy)
        self._set_state('error', '⚠ ' + str(msg)[:18], revert_ms=self.ERROR_MS)
        self.setEnabled(True)


# ---------------------------------------------------------------- List window

def _row_widget(num: str, title: str, copy_btn: CopyButton) -> QFrame:
    f = QFrame()
    f.setProperty('role', 'row')

    def _sync_state(state: str):
        # The row mirrors the button's just / prev state. Transient states
        # (idle/error during fetch) collapse to neutral so the row doesn't
        # flash colors during loading or on errors.
        row_state = state if state in ('just', 'prev') else 'idle'
        f.setProperty('state', row_state)
        repolish(f)

    _sync_state(copy_btn.property('state') or 'idle')
    copy_btn.state_changed.connect(_sync_state)

    lay = QHBoxLayout(f)
    lay.setContentsMargins(14, 9, 12, 9)
    lay.setSpacing(12)

    n = QLabel(num)
    n.setProperty('role', 'num')
    repolish(n)
    lay.addWidget(n)

    t = QLabel(title)
    t.setProperty('role', 'rowTitle')
    repolish(t)
    t.setToolTip(title)
    t.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    metrics = t.fontMetrics()
    if metrics.horizontalAdvance(title) > 360:
        elided = metrics.elidedText(title, Qt.ElideRight, 360)
        t.setText(elided)
    lay.addWidget(t, 1)

    lay.addWidget(copy_btn)
    return f


class ListWindow(QWidget):
    """Pops up when the input is multi-P and/or part of a UGC season.

    The user-copied "current" item (BV + page) is always rendered as the first
    section ("当前视频") in the freshly-resolved state, and the matching row in
    the multi-P / collection sections is also highlighted as just-copied.
    """

    def __init__(self, data: dict, api, config: Config,
                 *,
                 current_bvid: str | None = None,
                 current_page: int = 1,
                 current_title: str | None = None,
                 current_url: str | None = None,
                 on_close=None):
        super().__init__()
        self.data = data
        self.api = api
        self.config = config
        self.current_bvid = current_bvid
        self.current_page = current_page
        self.current_title = current_title
        self.current_url = current_url
        self._on_close = on_close
        self.setObjectName('root')
        self.setWindowIcon(make_app_icon())
        title = data.get('title') or data.get('bvid') or '猪猪B站解析'
        self.setWindowTitle(f"{title[:40]} — 猪猪B站剪贴板链接解析工具")
        self.resize(640, 620)
        self.setStyleSheet(STYLE)
        self._build()

    def closeEvent(self, ev):
        if self._on_close:
            self._on_close(self)
        super().closeEvent(ev)

    def showEvent(self, ev):
        super().showEvent(ev)
        # Defer the scroll until after Qt has finished laying the body widget
        # out (otherwise positions are 0,0 and ensureWidgetVisible no-ops).
        if not getattr(self, '_did_initial_scroll', False):
            self._did_initial_scroll = True
            QTimer.singleShot(0, self._scroll_to_current)

    def _scroll_to_current(self):
        target = getattr(self, '_scroll_target', None)
        scroll = getattr(self, '_scroll', None)
        if target is None or scroll is None:
            return
        # Center the target in the viewport when there is room above and below;
        # otherwise just guarantee it's visible with a comfortable margin.
        viewport_h = scroll.viewport().height()
        target_top = target.mapTo(scroll.widget(), target.rect().topLeft()).y()
        target_h = target.height()
        desired = max(0, target_top - (viewport_h - target_h) // 2)
        scroll.verticalScrollBar().setValue(desired)

    def _key(self, bvid: str, p: int) -> str:
        return f'{bvid}:{p}'

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(14)

        # ----- header card
        header = QFrame()
        header.setObjectName('card')
        hl = QVBoxLayout(header)
        hl.setContentsMargins(20, 16, 20, 16)
        hl.setSpacing(6)

        title_lbl = QLabel(self.data.get('title') or self.data.get('bvid', ''))
        title_lbl.setObjectName('title')
        title_lbl.setWordWrap(True)
        hl.addWidget(title_lbl)

        bits = []
        if self.data.get('owner'):
            bits.append(f"UP · {self.data['owner']}")
        bits.append(self.data.get('bvid', ''))
        if self.data.get('is_multi_part'):
            bits.append(f"分 P × {len(self.data['pages'])}")
        if self.data.get('is_collection'):
            bits.append(f"合集 × {len(self.data['season']['episodes'])}")
        sub = QLabel(' · '.join(b for b in bits if b))
        sub.setObjectName('subtitle')
        hl.addWidget(sub)

        outer.addWidget(header)

        current_key = (self._key(self.current_bvid, self.current_page)
                       if self.current_bvid else None)

        # Per-window tracker: only one button stays in the 'just copied' state,
        # and it stays there until another button successfully copies.
        self._tracker = JustCopiedTracker()

        # ----- "Current video" sticky card (lives OUTSIDE the scroll area so
        # it stays pinned to the top while the user scrolls the long list)
        if self.current_bvid:
            current_card = QFrame()
            current_card.setObjectName('card')
            ccl = QVBoxLayout(current_card)
            ccl.setContentsMargins(16, 14, 16, 14)
            ccl.setSpacing(8)
            sec = QLabel('当前视频')
            sec.setObjectName('h2')
            ccl.addWidget(sec)
            cur_title = self.current_title or self.data.get('title') or self.current_bvid
            btn = CopyButton(
                current_key,
                self._make_fetcher(self.current_bvid, self.current_page),
                self.config,
                cached_url=self.current_url,
                just_copied=True,
                tracker=self._tracker,
            )
            ccl.addWidget(_row_widget('▶', cur_title, btn))
            outer.addWidget(current_card)

        # ----- Scrollable body card: only the lists live here
        body = QFrame()
        body.setObjectName('card')
        bl = QVBoxLayout(body)
        bl.setContentsMargins(16, 16, 16, 16)
        bl.setSpacing(8)

        # We remember the FIRST list-row that matches the current key, so the
        # window can auto-scroll to it on first show.
        self._scroll_target: 'QFrame | None' = None

        # Matching rows in the lists below get the amber "previously copied"
        # appearance automatically (the key is already in `copied_keys`), and
        # we still pre-cache their URL so re-clicks are instant.
        if self.data.get('is_multi_part'):
            sec = QLabel('分 P 列表')
            sec.setObjectName('h2')
            bl.addWidget(sec)
            for p in self.data['pages']:
                bvid = self.data['bvid']
                page = p['page']
                key = self._key(bvid, page)
                is_current = (key == current_key)
                btn = CopyButton(
                    key,
                    self._make_fetcher(bvid, page),
                    self.config,
                    cached_url=self.current_url if is_current else None,
                    tracker=self._tracker,
                )
                row = _row_widget(f"P{page}", p['title'], btn)
                bl.addWidget(row)
                if is_current and self._scroll_target is None:
                    self._scroll_target = row

        if self.data.get('is_collection'):
            if self.data.get('is_multi_part'):
                bl.addSpacing(6)
            sec = QLabel(f"合集：{self.data['season']['title']}")
            sec.setObjectName('h2')
            bl.addWidget(sec)
            for i, ep in enumerate(self.data['season']['episodes'], 1):
                bvid = ep.get('bvid')
                if not bvid:
                    continue
                key = self._key(bvid, 1)
                is_current = (key == current_key)
                btn = CopyButton(
                    key,
                    self._make_fetcher(bvid, 1),
                    self.config,
                    cached_url=self.current_url if is_current else None,
                    tracker=self._tracker,
                )
                row = _row_widget(f"{i:02d}", ep.get('title') or bvid, btn)
                bl.addWidget(row)
                if is_current and self._scroll_target is None:
                    self._scroll_target = row

        bl.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidget(body)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        self._scroll = scroll
        outer.addWidget(scroll, 1)

    def _make_fetcher(self, bvid: str, p: int):
        api = self.api
        def fetch():
            data = api.get_url(bvid, p)
            return (data or {}).get('url')
        return fetch


# ---------------------------------------------------------------- Settings

class SettingsDialog(QDialog):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.setObjectName('root')
        self.setWindowIcon(make_app_icon())
        self.setWindowTitle('猪猪B站剪贴板链接解析工具 · 设置')
        self.resize(540, 600)
        self.setStyleSheet(STYLE)
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(10)

        t = QLabel('设置')
        t.setObjectName('title')
        outer.addWidget(t)
        s = QLabel('保存后立即生效')
        s.setObjectName('subtitle')
        outer.addWidget(s)
        outer.addSpacing(6)

        card = QFrame()
        card.setObjectName('card')
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 18, 20, 18)
        cl.setSpacing(10)

        h_server = QLabel('服务器地址')
        h_server.setObjectName('h2')
        cl.addWidget(h_server)
        self.url_input = QLineEdit(self.config.server_url)
        self.url_input.setPlaceholderText('http://localhost:5000')
        cl.addWidget(self.url_input)
        cl.addWidget(self._hint('指向运行 BVAnalysis Flask 服务的地址'))

        cl.addWidget(self._sep())

        h_clip = QLabel('剪贴板')
        h_clip.setObjectName('h2')
        cl.addWidget(h_clip)
        self.cb_monitor = QCheckBox('监听剪贴板（核心功能）')
        self.cb_monitor.setChecked(self.config.monitor_clipboard)
        cl.addWidget(self.cb_monitor)
        self.cb_popup = QCheckBox('遇到分 P / 合集时弹出列表窗口')
        self.cb_popup.setChecked(self.config.popup_collection_list)
        cl.addWidget(self.cb_popup)

        cl.addWidget(self._sep())

        h_notify = QLabel('通知')
        h_notify.setObjectName('h2')
        cl.addWidget(h_notify)
        self.cb_notify = QCheckBox('显示右下角桌面通知')
        self.cb_notify.setChecked(self.config.show_notifications)
        cl.addWidget(self.cb_notify)
        self.cb_sound = QCheckBox('解析成功时播放提示音')
        self.cb_sound.setChecked(self.config.play_sound)
        cl.addWidget(self.cb_sound)

        sound_row = QHBoxLayout()
        self.sound_input = QLineEdit(self.config.sound_path)
        self.sound_input.setPlaceholderText('留空使用系统默认提示音')
        browse = QPushButton('选择 .wav...')
        browse.clicked.connect(self._browse_sound)
        clear = QPushButton('恢复默认')
        clear.clicked.connect(lambda: self.sound_input.setText(''))
        sound_row.addWidget(self.sound_input, 1)
        sound_row.addWidget(browse)
        sound_row.addWidget(clear)
        cl.addLayout(sound_row)
        cl.addWidget(self._hint('仅支持 .wav 格式（Windows 内置播放器限制）'))

        cl.addWidget(self._sep())

        h_sys = QLabel('系统')
        h_sys.setObjectName('h2')
        cl.addWidget(h_sys)
        self.cb_autostart = QCheckBox('开机自动启动（仅 Windows）')
        self.cb_autostart.setChecked(self.config.auto_start)
        if sys.platform != 'win32':
            self.cb_autostart.setEnabled(False)
            self.cb_autostart.setToolTip('当前系统非 Windows，自动启动不可用')
        cl.addWidget(self.cb_autostart)

        # Bind enable/disable cascades
        self.cb_notify.toggled.connect(self._update_enables)
        self.cb_sound.toggled.connect(self._update_enables)
        self._update_enables()

        outer.addWidget(card)
        outer.addStretch(1)

        bb = QHBoxLayout()
        bb.addStretch(1)
        cancel = QPushButton('取消')
        cancel.clicked.connect(self.reject)
        save = QPushButton('保存')
        save.setObjectName('primary')
        save.clicked.connect(self._save)
        bb.addWidget(cancel)
        bb.addWidget(save)
        outer.addLayout(bb)

    def _hint(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setObjectName('hint')
        return l

    def _sep(self) -> QFrame:
        f = QFrame()
        f.setFrameShape(QFrame.HLine)
        f.setStyleSheet('background: rgba(255,255,255,18); border: none; max-height: 1px;')
        return f

    def _update_enables(self):
        notify_on = self.cb_notify.isChecked()
        self.cb_sound.setEnabled(notify_on)
        sound_active = notify_on and self.cb_sound.isChecked()
        self.sound_input.setEnabled(sound_active)

    def _browse_sound(self):
        path, _ = QFileDialog.getOpenFileName(
            self, '选择提示音 (.wav)', '', 'WAV Audio (*.wav)',
        )
        if path:
            self.sound_input.setText(path)

    def _save(self):
        new_url = self.url_input.text().strip() or 'http://localhost:5000'
        new_auto = self.cb_autostart.isChecked()
        if new_auto != self.config.auto_start and sys.platform == 'win32':
            if not set_autostart(new_auto):
                QMessageBox.warning(self, '失败', '写入开机自启注册表失败，请检查权限')
                return

        self.config.server_url = new_url
        self.config.monitor_clipboard = self.cb_monitor.isChecked()
        self.config.popup_collection_list = self.cb_popup.isChecked()
        self.config.show_notifications = self.cb_notify.isChecked()
        self.config.play_sound = self.cb_sound.isChecked()
        self.config.sound_path = self.sound_input.text().strip()
        self.config.auto_start = new_auto
        self.config.save()
        self.accept()


# ---------------------------------------------------------------- Help

HELP_HTML = """
<div style='color:#ecedf5;'>
  <h2 style='font-size:19px; margin:0 0 4px;'>猪猪B站剪贴板链接解析工具</h2>
  <div style='color:#8a90a6; margin-bottom:14px;'>剪贴板自动解析 Bilibili 视频直链</div>

  <h3 style='font-size:14px; color:#38c0ee; margin:14px 0 6px;'>用途</h3>
  <ul style='margin:0 0 0 18px; padding:0;'>
    <li>在 B 站点击视频"分享"按钮后，本客户端会从剪贴板中识别 BV / b23.tv 链接</li>
    <li>调用你配置的 BVAnalysis 服务器解析视频直链</li>
    <li><b>单视频</b>：直链直接写回剪贴板，可立即在播放器中"打开网络流"</li>
    <li><b>分 P 或合集</b>：弹出列表窗口，每项独立"解析并复制"</li>
    <li>复制按钮三态：<span style='color:#ecedf5;'>未复制</span> ·
        <span style='color:#6ad17c;'>刚复制</span> ·
        <span style='color:#d4b169;'>之前复制过</span>（持久化到本地）</li>
  </ul>

  <h3 style='font-size:14px; color:#fb7299; margin:18px 0 6px;'>隐私声明</h3>
  <ul style='margin:0 0 0 18px; padding:0;'>
    <li><b>本软件不会收集、上传或存储</b>用户的剪贴板内容</li>
    <li>仅当剪贴板文本符合 <code>BV+10位字符</code> 形式，或包含 <code>bilibili.com/video/</code>、
        <code>b23.tv/</code> 时，才会被处理</li>
    <li>除上述模式外的所有剪贴板内容（密码、文件路径、聊天记录等）一律忽略，<b>不读取也不传输</b></li>
    <li>识别到的 BV 号会发送到你在"设置"中配置的服务器（默认 <code>http://localhost:5000</code>，由你自部署）</li>
    <li>本客户端不连接任何第三方分析、统计或遥测服务</li>
  </ul>

  <h3 style='font-size:14px; color:#38c0ee; margin:18px 0 6px;'>作者</h3>
  <div>qiandao &amp; Claude</div>

  <h3 style='font-size:14px; color:#38c0ee; margin:18px 0 6px;'>致谢</h3>
  <div>B 站 API 用法参考自
    <a style='color:#38c0ee;' href='https://github.com/SocialSisterYi/bilibili-API-collect'>
        SocialSisterYi/bilibili-API-collect</a>
  </div>
</div>
"""


class HelpDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setObjectName('root')
        self.setWindowIcon(make_app_icon())
        self.setWindowTitle('帮助 — 猪猪B站剪贴板链接解析工具')
        self.resize(580, 560)
        self.setStyleSheet(STYLE)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(12)

        card = QFrame()
        card.setObjectName('card')
        cl = QVBoxLayout(card)
        cl.setContentsMargins(22, 20, 22, 20)
        text = QLabel(HELP_HTML)
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        text.setOpenExternalLinks(True)
        text.setTextInteractionFlags(Qt.TextBrowserInteraction)
        cl.addWidget(text)

        scroll = QScrollArea()
        scroll.setWidget(card)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll, 1)

        bb = QHBoxLayout()
        bb.addStretch(1)
        ok = QPushButton('关闭')
        ok.setObjectName('primary')
        ok.clicked.connect(self.accept)
        bb.addWidget(ok)
        outer.addLayout(bb)
