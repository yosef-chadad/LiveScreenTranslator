"""Persistent user preferences for YosTranslate (shared across all editions)."""

import json
import os
from pathlib import Path
import threading

WEBSITE_URL = "https://yostranslate.vercel.app"

DEFAULT_SETTINGS: dict = {
    "border_mode": "rainbow",     # "rainbow" | "solid" | "none"
    "border_color": "#00F5D4",
    "engine_mode": "auto",        # "auto" | "online_only" | "offline_only"
    "hotkey": "rctrl+left",       # "rctrl+left" | "alt+t" | "ctrl+shift+t" | "f9"
    "region_mode": False,
    "last_region": None,          # [x, y, w, h] in logical Qt screen pixels
    "match_bold": True,
    "high_fps_scroll": True,
    "auto_startup": True,
}

_LOCK = threading.Lock()


def get_settings_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home())
    cfg_dir = Path(local_app_data) / "LiveScreenTranslator"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    return cfg_dir / "settings.json"


def load_settings() -> dict:
    with _LOCK:
        merged = dict(DEFAULT_SETTINGS)
        p = get_settings_path()
        try:
            if p.exists():
                raw = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for k, default_v in DEFAULT_SETTINGS.items():
                        if k in raw:
                            merged[k] = raw[k]
        except Exception:
            pass
        return merged


def save_settings(settings: dict) -> None:
    with _LOCK:
        p = get_settings_path()
        try:
            payload = {k: settings.get(k, DEFAULT_SETTINGS[k]) for k in DEFAULT_SETTINGS}
            p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass


def apply_windows_startup(enabled: bool) -> None:
    """Enables or disables automatic Windows startup via HKCU Run + Startup shortcut."""
    try:
        import winreg
        launcher = Path(__file__).resolve().parent.parent / "LiveScreenTranslator.exe"
        if launcher.exists():
            cmd_val = f'"{launcher}"'
        else:
            import sys
            pyw = Path(sys.executable).with_name("pythonw.exe")
            if not pyw.exists():
                pyw = Path(sys.executable)
            main_py = Path(__file__).resolve().parent / "main.py"
            cmd_val = f'"{pyw}" "{main_py}"'

        with winreg.CreateKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"
        ) as key:
            if enabled:
                winreg.SetValueEx(key, "LiveScreenTranslator", 0, winreg.REG_SZ, cmd_val)
            else:
                try:
                    winreg.DeleteValue(key, "LiveScreenTranslator")
                except FileNotFoundError:
                    pass
    except Exception:
        pass
