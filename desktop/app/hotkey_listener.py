"""Sleep-resilient configurable global hotkey listener."""

import ctypes
import time
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from pynput import keyboard

VK_RCONTROL = 0xA3
VK_LCONTROL = 0xA2
VK_CONTROL = 0x11
VK_SHIFT = 0x10
VK_MENU = 0x12
VK_LEFT = 0x25
VK_T = 0x54
VK_F9 = 0x78

HOTKEY_LABELS: dict[str, str] = {
    "rctrl+left": "Right Ctrl + ◄",
    "alt+t": "Alt + T",
    "ctrl+shift+t": "Ctrl + Shift + T",
    "f9": "F9",
}


def _is_vk_down(vk: int) -> bool:
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


class HotkeyListener(QObject):
    """
    Listens globally for the configured hotkey and emits toggle_requested.
    Uses a sleep-proof Win32 GetAsyncKeyState timer plus pynput wakeup responsiveness.
    """

    toggle_requested = pyqtSignal()

    def __init__(self, hotkey_id: str = "rctrl+left", debounce_seconds: float = 0.4, parent=None):
        super().__init__(parent)
        self._hotkey_id = hotkey_id if hotkey_id in HOTKEY_LABELS else "rctrl+left"
        self._debounce_seconds = debounce_seconds
        self._last_trigger_time = 0.0
        self._combo_active = False
        self._listener: keyboard.Listener | None = None
        self._running = False
        self._last_poll_time = time.monotonic()

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(30)
        self._poll_timer.timeout.connect(self._poll_win32_keys)

    def set_hotkey(self, hotkey_id: str) -> None:
        if hotkey_id in HOTKEY_LABELS:
            self._hotkey_id = hotkey_id
            self._combo_active = False

    def start(self) -> None:
        self._running = True
        self._combo_active = False
        self._last_poll_time = time.monotonic()
        self._start_pynput()
        if not self._poll_timer.isActive():
            self._poll_timer.start()

    def stop(self) -> None:
        self._running = False
        self._poll_timer.stop()
        self._stop_pynput()

    def restart_hook(self) -> None:
        if not self._running:
            return
        self._combo_active = False
        self._stop_pynput()
        self._start_pynput()

    def _start_pynput(self) -> None:
        if self._listener is not None:
            return
        try:
            self._listener = keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release,
            )
            self._listener.daemon = True
            self._listener.start()
        except Exception:
            self._listener = None

    def _stop_pynput(self) -> None:
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None

    def _is_combo_pressed(self) -> bool:
        hid = self._hotkey_id
        if hid == "rctrl+left":
            return _is_vk_down(VK_RCONTROL) and _is_vk_down(VK_LEFT) and not _is_vk_down(VK_LCONTROL)
        if hid == "alt+t":
            return _is_vk_down(VK_MENU) and _is_vk_down(VK_T) and not _is_vk_down(VK_CONTROL)
        if hid == "ctrl+shift+t":
            return _is_vk_down(VK_CONTROL) and _is_vk_down(VK_SHIFT) and _is_vk_down(VK_T)
        if hid == "f9":
            return _is_vk_down(VK_F9)
        return False

    def _try_trigger(self) -> None:
        now = time.monotonic()
        if now - self._last_trigger_time >= self._debounce_seconds:
            self._last_trigger_time = now
            self._combo_active = True
            self.toggle_requested.emit()

    def _poll_win32_keys(self) -> None:
        if not self._running:
            return

        now = time.monotonic()
        if now - self._last_poll_time > 2.5:
            self._last_poll_time = now
            self.restart_hook()
            return
        self._last_poll_time = now

        if self._listener is None or not self._listener.is_alive():
            self.restart_hook()

        if self._is_combo_pressed():
            if not self._combo_active:
                self._try_trigger()
        else:
            self._combo_active = False

    def _on_press(self, key) -> None:
        if self._is_combo_pressed() and not self._combo_active:
            self._try_trigger()

    def _on_release(self, key) -> None:
        if not self._is_combo_pressed():
            self._combo_active = False
