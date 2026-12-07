"""Main entry point for LiveScreenTranslator."""

import ctypes
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

_APP_DIR = str(Path(__file__).resolve().parent)
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QAction, QColor, QGuiApplication, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from auto_updater import check_and_apply_update
from config import APP_NAME, CAPTURE_INTERVAL_SEC
from hotkey_listener import HotkeyListener
from overlay_ui import BorderOverlayWindow, ExitTabWindow, InPlaceOverlayWindow
from screen_worker import ScreenTranslationWorker
from translator_client import TranslatorClient


def _get_pid_file() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home())
    app_dir = Path(local_app_data) / "LiveScreenTranslator"
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir / "app.pid"


def _create_tray_icon() -> QIcon:
    """Loads the YosTranslate! icon if bundled, or draws a matte dark-gray tray icon."""
    app_root = Path(__file__).resolve().parent.parent
    ico_path = app_root / "assets" / "icon.ico"
    if ico_path.exists():
        icon = QIcon(str(ico_path))
        if not icon.isNull():
            return icon
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setBrush(QColor(22, 25, 30))
    painter.setPen(QColor(42, 168, 158))
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setPen(QColor(224, 229, 236))
    font = painter.font()
    font.setPointSize(20)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "Y!")
    painter.end()
    return QIcon(pixmap)


class LiveTranslatorController(QObject):
    """Coordinates the hotkey listener, screen capture timer, overlays, and translation worker."""

    update_ready = pyqtSignal()

    def __init__(self, app: QApplication):
        super().__init__(app)
        self._app = app
        self._active = False
        self._pending_restart_update = False
        self._update_checking = False

        self._inplace_overlay = InPlaceOverlayWindow()
        self._border_overlay = BorderOverlayWindow()
        self._exit_tab = ExitTabWindow()
        self._translator = TranslatorClient()
        self._worker: ScreenTranslationWorker | None = None

        self._capture_timer = QTimer(self)
        self._capture_timer.setInterval(int(CAPTURE_INTERVAL_SEC * 1000))
        self._capture_timer.timeout.connect(self._capture_and_submit)

        self._last_watchdog_time = time.monotonic()
        self._wake_watchdog = QTimer(self)
        self._wake_watchdog.setInterval(2000)
        self._wake_watchdog.timeout.connect(self._check_system_wake)
        self._wake_watchdog.start()

        self._exit_tab.exit_requested.connect(self.deactivate)

        self._hotkey = HotkeyListener()
        self._hotkey.toggle_requested.connect(self.toggle)
        self._hotkey.start()

        # Preload NLLB-200 model silently after startup so first hotkey toggle is instant
        QTimer.singleShot(800, self._translator.warmup)

        # Silent auto-update check on startup (3.5s) and every 6 hours while online
        self.update_ready.connect(self._on_update_ready)
        QTimer.singleShot(3500, self._trigger_update_check)
        self._update_timer = QTimer(self)
        self._update_timer.setInterval(6 * 3600 * 1000)
        self._update_timer.timeout.connect(self._trigger_update_check)
        self._update_timer.start()

        self._setup_tray()

    def _trigger_update_check(self) -> None:
        if self._update_checking or self._pending_restart_update:
            return
        self._update_checking = True

        def _worker():
            try:
                if check_and_apply_update(Path(_APP_DIR)):
                    self.update_ready.emit()
            finally:
                self._update_checking = False

        threading.Thread(target=_worker, daemon=True).start()

    @pyqtSlot()
    def _on_update_ready(self) -> None:
        if self._active:
            self._pending_restart_update = True
        else:
            self._restart_with_new_version()

    def _restart_with_new_version(self) -> None:
        try:
            exe = sys.executable
            main_py = str(Path(__file__).resolve())
            create_no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            subprocess.Popen(
                ["cmd.exe", "/c", f'ping 127.0.0.1 -n 3 >nul & start "" "{exe}" "{main_py}"'],
                creationflags=create_no_window,
                close_fds=True,
            )
        except Exception:
            return
        self.shutdown()

    @pyqtSlot()
    def _check_system_wake(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_watchdog_time
        self._last_watchdog_time = now
        # If laptop slept / lid was closed (> 5s gap on 2s timer), refresh hooks & active worker
        if elapsed > 5.0:
            self._hotkey.restart_hook()
            if self._active:
                self.deactivate()
                QTimer.singleShot(250, self.activate)

    def _setup_tray(self) -> None:
        self._tray = QSystemTrayIcon(_create_tray_icon(), self)
        self._tray.setToolTip("YosTranslate — לחץ Right Ctrl + Left Arrow להפעלה/כיבוי")

        menu = QMenu()
        menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self._toggle_action = QAction("הפעל תרגום חי (Right Ctrl + ◄)", menu)
        self._toggle_action.triggered.connect(self.toggle)
        menu.addAction(self._toggle_action)

        guide_action = QAction("איך משתמשים? (מדריך מהיר)", menu)
        guide_action.triggered.connect(self._open_guide)
        menu.addAction(guide_action)

        menu.addSeparator()

        quit_action = QAction("יציאה מהתוכנה", menu)
        quit_action.triggered.connect(self.shutdown)
        menu.addAction(quit_action)

        self._tray.setContextMenu(menu)
        self._tray.show()

    @pyqtSlot()
    def _open_guide(self) -> None:
        import subprocess
        launcher = Path(__file__).resolve().parent.parent / "LiveScreenTranslator.exe"
        if launcher.exists():
            try:
                subprocess.Popen([str(launcher), "--guide"])
                return
            except Exception:
                pass
        self._tray.showMessage(
            "מדריך מהיר — YosTranslate",
            "להפעלה או הפסקה של התרגום לחצו על Right Ctrl + חץ שמאלה (◄).",
            QSystemTrayIcon.MessageIcon.Information,
            5000,
        )

    @pyqtSlot()
    def _capture_and_submit(self) -> None:
        if not self._active or self._worker is None:
            return
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        pixmap = screen.grabWindow(0)
        if pixmap.isNull():
            return
        # Pass lightweight implicitly-shared QImage directly to worker without blocking GUI thread
        self._worker.submit_frame(pixmap.toImage())

    @pyqtSlot()
    def toggle(self) -> None:
        if self._active:
            self.deactivate()
        else:
            self.activate()

    @pyqtSlot()
    def activate(self) -> None:
        if self._active:
            return
        self._active = True
        self._toggle_action.setText("כבה תרגום חי (Right Ctrl + ◄)")

        self._inplace_overlay.clear_blocks()
        self._inplace_overlay.show()
        self._border_overlay.show()
        self._exit_tab.show()

        self._worker = ScreenTranslationWorker(translator=self._translator, parent=self)
        self._worker.blocks_ready.connect(self._inplace_overlay.set_blocks)
        self._worker.capture_fallback_needed.connect(self._start_fallback_capture)
        self._worker.error_occurred.connect(self._log_worker_error)
        self._worker.start()

    @pyqtSlot(str)
    def _log_worker_error(self, message: str) -> None:
        try:
            log_path = _get_pid_file().parent / "app.log"
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}\n")
        except Exception:
            pass

    @pyqtSlot()
    def _start_fallback_capture(self) -> None:
        if self._active and not self._capture_timer.isActive():
            QTimer.singleShot(30, self._capture_and_submit)
            self._capture_timer.start()

    @pyqtSlot()
    def deactivate(self) -> None:
        if not self._active:
            return
        self._active = False
        self._capture_timer.stop()
        self._toggle_action.setText("הפעל תרגום חי (Right Ctrl + ◄)")

        if self._worker is not None:
            self._worker.stop()
            self._worker.wait(1500)
            self._worker.deleteLater()
            self._worker = None

        self._inplace_overlay.clear_blocks()
        self._inplace_overlay.hide()
        self._border_overlay.hide()
        self._exit_tab.hide()
        if self._pending_restart_update:
            self._pending_restart_update = False
            QTimer.singleShot(150, self._restart_with_new_version)

    @pyqtSlot()
    def shutdown(self) -> None:
        self.deactivate()
        self._hotkey.stop()
        self._tray.hide()
        self._app.quit()


def main() -> int:
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    pid_file = _get_pid_file()
    # Terminate any stale background instance to ensure latest code always runs
    if pid_file.exists():
        try:
            old_pid = int(pid_file.read_text(encoding="utf-8").strip())
            if old_pid != os.getpid():
                import subprocess
                subprocess.run(["taskkill", "/F", "/PID", str(old_pid)], capture_output=True)
                time.sleep(0.3)
        except Exception:
            pass

    # Ensure only one background listener instance runs at a time
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Global\\LiveScreenTranslatorMutex")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        return 0

    try:
        pid_file.write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)

    controller = LiveTranslatorController(app)
    print(f"{APP_NAME} is running in background. Press Right Ctrl + Left Arrow to toggle.")
    try:
        rc = app.exec()
    finally:
        try:
            if pid_file.exists():
                pid_file.unlink()
        except Exception:
            pass
        if mutex:
            ctypes.windll.kernel32.CloseHandle(mutex)
    return rc


if __name__ == "__main__":
    sys.exit(main())
