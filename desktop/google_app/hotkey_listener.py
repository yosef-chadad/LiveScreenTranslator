"""Sleep-resilient global hotkey listener for Right Ctrl + Left Arrow."""

import ctypes
import time
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from pynput import keyboard

VK_RCONTROL = 0xA3
VK_LCONTROL = 0xA2
VK_LEFT = 0x25


def _is_vk_down(vk: int) -> bool:
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


class HotkeyListener(QObject):
    """
    Listens globally for Right Ctrl + Left Arrow and emits toggle_requested.
    Combines pynput (for instant key-tap capture) with a sleep-proof Win32
    GetAsyncKeyState watchdog that survives laptop lid close / sleep / wake.
    """

    toggle_requested = pyqtSignal()

    def __init__(self, debounce_seconds: float = 0.4, parent=None):
        super().__init__(parent)
        self._debounce_seconds = debounce_seconds
        self._last_trigger_time = 0.0
        self._combo_active = False
        self._listener: keyboard.Listener | None = None
        self._running = False
        self._last_poll_time = time.monotonic()

        # Win32 poll timer runs on the Qt event loop; never gets unhooked by Windows sleep/standby
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(35)
        self._poll_timer.timeout.connect(self._poll_win32_keys)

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
        """Rebuilds the low-level keyboard hook (e.g. after laptop sleep/wake)."""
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
        # Detect system sleep / lid-close resume (monotonic jump > 2.5s) and refresh hook
        if now - self._last_poll_time > 2.5:
            self._last_poll_time = now
            self.restart_hook()
            return
        self._last_poll_time = now

        if self._listener is None or not self._listener.is_alive():
            self.restart_hook()

        rctrl_down = _is_vk_down(VK_RCONTROL)
        left_down = _is_vk_down(VK_LEFT)
        lctrl_down = _is_vk_down(VK_LCONTROL)

        if rctrl_down and left_down and not lctrl_down:
            if not self._combo_active:
                self._try_trigger()
        else:
            self._combo_active = False

    def _on_press(self, key) -> None:
        if key not in (keyboard.Key.ctrl_r, keyboard.Key.left):
            return

        rctrl_down = _is_vk_down(VK_RCONTROL) or key == keyboard.Key.ctrl_r
        left_down = _is_vk_down(VK_LEFT) or key == keyboard.Key.left
        lctrl_down = _is_vk_down(VK_LCONTROL)

        if rctrl_down and left_down and not lctrl_down and not self._combo_active:
            self._try_trigger()

    def _on_release(self, key) -> None:
        if key in (keyboard.Key.ctrl_r, keyboard.Key.left):
            if not (_is_vk_down(VK_RCONTROL) and _is_vk_down(VK_LEFT)):
                self._combo_active = False
