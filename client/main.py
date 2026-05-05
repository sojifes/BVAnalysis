"""猪猪B站剪贴板链接解析工具 — system-tray app that auto-resolves Bilibili share links.

Workflow:
    1. Qt's QClipboard.dataChanged fires whenever clipboard content changes.
    2. We trigger only on text matching `BV[a-zA-Z0-9]{10}` at a boundary,
       `bilibili.com/video/...`, or `b23.tv/...` — every other clipboard
       content is ignored without inspection.
    3. b23.tv short links are resolved via HEAD redirect to extract the BV.
    4. /api/parse classifies the input:
        - single video  -> /api/url -> write direct URL back to clipboard,
                           toast "已解析"
        - multi-P / collection -> if popup_collection_list is on, show
                                  ListWindow; otherwise toast a hint.
    5. To prevent feedback loops, we remember the last value we wrote and
       skip clipboard events whose text matches it.
"""
import sys
from pathlib import Path

# Allow `python main.py` to find sibling modules
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import Qt, QObject, QTimer, Signal, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMessageBox

import api
from api import (
    APIClient, extract_bv, extract_page, looks_like_bilibili,
    resolve_short, B23_RE,
)
from config import Config
from ui import (
    SettingsDialog, ListWindow, HelpDialog, Toast,
    make_app_icon, submit,
)


def play_sound(path: str):
    """Best-effort sound playback. Uses winsound on Windows, system bell elsewhere."""
    try:
        if sys.platform == 'win32':
            import winsound
            if path:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            else:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
        else:
            QApplication.beep()
    except Exception:
        pass


class TrayApp(QObject):
    def __init__(self):
        super().__init__()
        self.app = QApplication.instance() or QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setApplicationName('PiggyBVClient')
        self.app.setApplicationDisplayName('猪猪B站剪贴板链接解析工具')

        self.config = Config.load()
        self.api = APIClient(self.config.server_url)
        self._busy = False
        self._last_written = ''
        self._current_list: ListWindow | None = None
        # Per-request scratch space (set when a clipboard event starts processing)
        self._pending_input_text: str = ''
        self._pending_data: dict | None = None
        self._pending_bvid: str = ''
        self._pending_page: int = 1
        self._pending_title: str = ''

        # ---- tray icon
        self.tray = QSystemTrayIcon(make_app_icon(), self)
        self.tray.setToolTip('猪猪B站解析 — 剪贴板监听中')
        self.menu = QMenu()
        self.act_monitor = QAction('监听剪贴板', self.menu)
        self.act_monitor.setCheckable(True)
        self.act_monitor.setChecked(self.config.monitor_clipboard)
        self.act_monitor.toggled.connect(self._on_toggle_monitor)
        self.menu.addAction(self.act_monitor)
        self.menu.addSeparator()
        self.menu.addAction('设置...', self._open_settings)
        self.menu.addAction('帮助', self._open_help)
        self.menu.addSeparator()
        self.menu.addAction('退出', self.app.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

        # ---- clipboard
        self.clipboard = self.app.clipboard()
        self.clipboard.dataChanged.connect(self._on_clipboard_changed)

        # ---- startup notification (deferred so the tray is fully realized
        # before the toast appears, otherwise on Windows the toast may render
        # before the tray icon is registered with the system tray manager)
        QTimer.singleShot(400, self._show_startup_notification)

    def _show_startup_notification(self):
        if self.config.monitor_clipboard:
            self._notify('猪猪B站解析已启动 · 正在监听剪贴板链接')
        else:
            self._notify('猪猪B站解析已启动 · 剪贴板监听已暂停（可在托盘菜单开启）')

    # ---------------------------------------------------- UI handlers

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self._open_settings()

    def _on_toggle_monitor(self, checked: bool):
        self.config.monitor_clipboard = checked
        self.config.save()
        state = '已开启' if checked else '已暂停'
        self.tray.setToolTip(f'猪猪B站解析 — 剪贴板{state}')
        self._notify(f'剪贴板监听{state}')

    def _open_settings(self):
        d = SettingsDialog(self.config)
        if d.exec():
            # config has been saved by the dialog
            self.api.base_url = self.config.server_url.rstrip('/')
            self.act_monitor.setChecked(self.config.monitor_clipboard)

    def _open_help(self):
        HelpDialog().exec()

    # ---------------------------------------------------- Clipboard core

    def _on_clipboard_changed(self):
        if not self.config.monitor_clipboard or self._busy:
            return
        text = self.clipboard.text() or ''
        if not text or text == self._last_written:
            return
        if not looks_like_bilibili(text):
            return  # IMPORTANT: privacy guard — non-Bilibili content is never inspected further
        self._busy = True
        self._pending_input_text = text
        self.tray.setToolTip('猪猪B站解析 — 解析中...')

        # Stage 1: maybe resolve b23.tv off-thread
        if extract_bv(text):
            self._do_parse(text)
        else:
            short = B23_RE.search(text)
            if short:
                submit(resolve_short, self._on_resolved, self._on_error, short.group(0))
            else:
                self._busy = False  # nothing actionable

    def _on_resolved(self, resolved_url):
        if not resolved_url or not extract_bv(resolved_url):
            self._busy = False
            self.tray.setToolTip('猪猪B站解析 — 监听中')
            self._notify('短链解析失败', warn=True)
            return
        # The resolved URL may carry the ?p=N we want to honor.
        self._pending_input_text = resolved_url
        self._do_parse(resolved_url)

    def _do_parse(self, input_text: str):
        submit(self.api.parse, self._on_parsed, self._on_error, input_text)

    def _on_parsed(self, data):
        """Always resolve the user-copied page first, write it back to the
        clipboard, then either open the list (if multi-P/collection and
        popup is enabled) or just notify."""
        if not data or 'bvid' not in data:
            self._on_error('元信息为空')
            return

        bvid = data['bvid']
        page = extract_page(self._pending_input_text)
        # Clamp p to a valid page on this video
        pages = data.get('pages') or []
        valid_pages = {p['page'] for p in pages}
        if valid_pages and page not in valid_pages:
            page = 1

        # Best-effort title for the just-copied item
        title = data.get('title') or bvid
        for p_info in pages:
            if p_info['page'] == page and p_info.get('title'):
                title = p_info['title']
                break

        self._pending_data = data
        self._pending_bvid = bvid
        self._pending_page = page
        self._pending_title = title

        submit(
            lambda: self.api.get_url(bvid, page),
            self._on_url_fetched,
            self._on_error,
        )

    def _on_url_fetched(self, url_data):
        try:
            url = (url_data or {}).get('url')
            if not url:
                self._on_error('直链解析失败')
                return

            # Write to clipboard + persist "copied" mark before any UI opens
            self._last_written = url
            self.clipboard.setText(url)
            key = f'{self._pending_bvid}:{self._pending_page}'
            self.config.mark_copied(key)

            data = self._pending_data or {}
            is_multi = bool(data.get('is_multi_part'))
            is_coll = bool(data.get('is_collection'))
            title = self._pending_title or url

            if (is_multi or is_coll) and self.config.popup_collection_list:
                self._notify(f"已复制：{title[:36]}（弹出列表）")
                self._open_list_window(
                    data,
                    current_bvid=self._pending_bvid,
                    current_page=self._pending_page,
                    current_title=title,
                    current_url=url,
                )
            elif is_multi or is_coll:
                tag = []
                if is_multi: tag.append(f"分 P × {len(data['pages'])}")
                if is_coll:  tag.append(f"合集 × {len(data['season']['episodes'])}")
                self._notify(f"已复制：{title[:30]} · 检测到 {' + '.join(tag)}（合集列表已禁用）")
            else:
                self._notify(f"已复制直链：{title[:36]}")
        finally:
            self._busy = False
            self._pending_data = None
            self.tray.setToolTip('猪猪B站解析 — 监听中')

    def _on_error(self, msg):
        self._busy = False
        self.tray.setToolTip('猪猪B站解析 — 监听中')
        self._notify(f'解析失败：{str(msg)[:50]}', warn=True)

    # ---------------------------------------------------- Helpers

    def _open_list_window(self, data, **kwargs):
        # Single-window enforcement: close any existing list before opening a new one.
        if self._current_list is not None:
            old = self._current_list
            self._current_list = None  # detach first so cleanup_list noop
            try:
                old.close()
                old.deleteLater()
            except Exception:
                pass
        win = ListWindow(data, self.api, self.config,
                         on_close=self._cleanup_list, **kwargs)
        self._current_list = win
        win.show()
        win.raise_()
        win.activateWindow()

    def _cleanup_list(self, win):
        if self._current_list is win:
            self._current_list = None

    def _notify(self, message: str, warn: bool = False):
        # Notification visibility and sound are independently controllable.
        # We use our own Toast widget instead of QSystemTrayIcon.showMessage
        # so that Windows' Action Center sound is NOT triggered behind our back.
        if self.config.show_notifications:
            Toast.show_message(message, kind='warn' if warn else 'info', duration_ms=3500)
        if self.config.show_notifications and self.config.play_sound:
            play_sound(self.config.sound_path)

    def run(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            QMessageBox.critical(None, '猪猪B站剪贴板链接解析工具', '当前系统不支持系统托盘')
            return 1
        return self.app.exec()


def main():
    return TrayApp().run()


if __name__ == '__main__':
    sys.exit(main())
