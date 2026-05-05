"""Persistent settings + Windows autostart registry helper.

Config lives at:
    Windows: %APPDATA%/PiggyBVClient/config.json
    Linux:   ~/.config/PiggyBVClient/config.json
"""
import json
import os
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

APP_NAME = 'PiggyBVClient'


def config_dir() -> Path:
    if sys.platform == 'win32':
        base = Path(os.environ.get('APPDATA') or Path.home() / 'AppData/Roaming')
    else:
        base = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    p = base / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def config_file() -> Path:
    return config_dir() / 'config.json'


@dataclass
class Config:
    server_url: str = 'http://localhost:5000'
    monitor_clipboard: bool = True
    show_notifications: bool = True
    play_sound: bool = True
    sound_path: str = ''            # empty -> system default beep
    auto_start: bool = False
    popup_collection_list: bool = True
    copied_keys: list = field(default_factory=list)  # ["bvid:p", ...]

    @classmethod
    def load(cls) -> 'Config':
        try:
            with open(config_file(), encoding='utf-8') as f:
                raw = json.load(f)
        except Exception:
            return cls()
        cfg = cls()
        for k, v in raw.items():
            if hasattr(cfg, k):
                setattr(cfg, k, v)
        # de-dup the copied list while preserving order
        cfg.copied_keys = list(dict.fromkeys(cfg.copied_keys))
        return cfg

    def save(self):
        with open(config_file(), 'w', encoding='utf-8') as f:
            json.dump(asdict(self), f, ensure_ascii=False, indent=2)

    def mark_copied(self, key: str):
        if key not in self.copied_keys:
            self.copied_keys.append(key)
            # cap to a reasonable size
            if len(self.copied_keys) > 5000:
                self.copied_keys = self.copied_keys[-5000:]
            self.save()


def autostart_command() -> str:
    """Build the command line that will be registered for autostart."""
    if getattr(sys, 'frozen', False):
        # PyInstaller bundle: launch the .exe directly
        return f'"{sys.executable}"'
    # Running as a script: use pythonw to avoid spawning a console window
    py = sys.executable
    if sys.platform == 'win32' and py.lower().endswith('python.exe'):
        py_w = py[:-len('python.exe')] + 'pythonw.exe'
        if Path(py_w).exists():
            py = py_w
    main_py = Path(__file__).resolve().parent / 'main.py'
    return f'"{py}" "{main_py}"'


def set_autostart(enabled: bool) -> bool:
    """Register or unregister this app in HKCU\\...\\Run. Returns True on success."""
    if sys.platform != 'win32':
        return False
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r'Software\Microsoft\Windows\CurrentVersion\Run',
            0, winreg.KEY_SET_VALUE,
        )
        try:
            if enabled:
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        finally:
            winreg.CloseKey(key)
        return True
    except Exception:
        return False
