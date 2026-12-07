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

from PyQt6.QtCore import QObject, QRect, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QAction, QColor, QGuiApplication, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from app_settings import apply_windows_startup, load_settings, save_settings
from auto_updater import check_and_apply_update
from config import APP_NAME, CAPTURE_INTERVAL_SEC
from hotkey_listener import HOTKEY_LABELS, HotkeyListener
from overlay_ui import BorderOverlayWindow, ExitTabWindow, InPlaceOverlayWindow, RegionSelectorWindow
from screen_worker import ScreenTranslationWorker
from settings_dialog import SettingsDialog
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

        self._settings = load_settings()
        self._active_region: QRect | None = None
        self._region_selector: RegionSelectorWindow | None = None
        self._settings_dialog: SettingsDialog | None = None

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
        self._exit_tab.region_toggled.connect(self._on_region_button_clicked)
        self._exit_tab.settings_requested.connect(self._open_settings)

        self._hotkey = HotkeyListener(hotkey_id=self._settings.get("hotkey", "rctrl+left"))
        self._hotkey.toggle_requested.connect(self.toggle)
        self._hotkey.start()

        self._apply_visual_and_engine_settings()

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
        hk_lbl = HOTKEY_LABELS.get(self._settings.get("hotkey", "rctrl+left"), "Right Ctrl + ◄")
        self._tray.setToolTip(f"YosTranslate — לחץ {hk_lbl} להפעלה/כיבוי")

        menu = QMenu()
        menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self._toggle_action = QAction(f"הפעל תרגום חי ({hk_lbl})", menu)
        self._toggle_action.triggered.connect(self.toggle)
        menu.addAction(self._toggle_action)

        settings_action = QAction("הגדרות...", menu)
        settings_action.triggered.connect(self._open_settings)
        menu.addAction(settings_action)

        guide_action = QAction("איך משתמשים? (מדריך מהיר)", menu)
        guide_action.triggered.connect(self._open_guide)
        menu.addAction(guide_action)

        menu.addSeparator()

        quit_action = QAction("יציאה מהתוכנה", menu)
        quit_action.triggered.connect(self.shutdown)
        menu.addAction(quit_action)

        self._tray.setContextMenu(menu)
        self._tray.show()

    def _apply_visual_and_engine_settings(self) -> None:
        self._border_overlay.set_border_style(
            self._settings.get("border_mode", "rainbow"),
            self._settings.get("border_color", "#00F5D4"),
        )
        self._inplace_overlay.set_match_bold(bool(self._settings.get("match_bold", True)))
        self._translator.set_engine_mode(self._settings.get("engine_mode", "auto"))
        self._hotkey.set_hotkey(self._settings.get("hotkey", "rctrl+left"))
        if self._worker is not None:
            self._worker.set_high_fps(bool(self._settings.get("high_fps_scroll", True)))
        if hasattr(self, "_toggle_action"):
            hk_lbl = HOTKEY_LABELS.get(self._settings.get("hotkey", "rctrl+left"), "Right Ctrl + ◄")
            self._toggle_action.setText(
                f"כבה תרגום חי ({hk_lbl})" if self._active else f"הפעל תרגום חי ({hk_lbl})"
            )
            self._tray.setToolTip(f"YosTranslate — לחץ {hk_lbl} להפעלה/כיבוי")

    @pyqtSlot()
    def _open_settings(self) -> None:
        if self._settings_dialog is None:
            self._settings_dialog = SettingsDialog(self._settings, has_google=self._translator.has_google)
            self._settings_dialog.settings_changed.connect(self._on_settings_changed)
            self._settings_dialog.clear_cache_requested.connect(self._on_clear_cache)
        else:
            self._settings_dialog.sync_settings(self._settings)
        self._settings_dialog.show()
        self._settings_dialog.raise_()
        self._settings_dialog.activateWindow()

    @pyqtSlot(dict)
    def _on_settings_changed(self, new_settings: dict) -> None:
        old_startup = bool(self._settings.get("auto_startup", True))
        old_region_mode = bool(self._settings.get("region_mode", False))
        self._settings = dict(new_settings)
        save_settings(self._settings)
        self._apply_visual_and_engine_settings()
        if bool(self._settings.get("auto_startup", True)) != old_startup:
            apply_windows_startup(bool(self._settings.get("auto_startup", True)))
        if old_region_mode and not bool(self._settings.get("region_mode", False)) and self._active:
            self._apply_active_region(None)

    @pyqtSlot()
    def _on_clear_cache(self) -> None:
        self._translator.clear_cache()

    @pyqtSlot()
    def _on_region_button_clicked(self) -> None:
        if bool(self._settings.get("region_mode", False)) and self._active_region is not None:
            # Turn OFF custom region mode -> expand back to full screen immediately and persist
            self._settings["region_mode"] = False
            save_settings(self._settings)
            if self._settings_dialog is not None:
                self._settings_dialog.sync_settings(self._settings)
            self._apply_active_region(None)
        else:
            # Open interactive region cropper
            self._launch_region_selector(activating=False)

    def _get_saved_qrect(self) -> QRect | None:
        raw = self._settings.get("last_region")
        if isinstance(raw, list) and len(raw) == 4:
            return QRect(int(raw[0]), int(raw[1]), int(raw[2]), int(raw[3]))
        return None

    def _apply_active_region(self, rect: QRect | None) -> None:
        self._active_region = QRect(rect) if rect is not None else None
        self._border_overlay.set_target_rect(self._active_region)
        self._inplace_overlay.set_clip_rect(self._active_region)
        self._exit_tab.set_anchor_rect(self._active_region)
        self._exit_tab.set_region_active(self._active_region is not None)
        if self._worker is not None:
            if self._active_region is not None:
                screen = QGuiApplication.primaryScreen()
                sg = screen.geometry() if screen else QRect(0, 0, 1920, 1080)
                r = self._active_region
                self._worker.set_region_logical((
                    float(r.x() - sg.x()),
                    float(r.y() - sg.y()),
                    float(r.width()),
                    float(r.height()),
                ))
            else:
                self._worker.set_region_logical(None)

    def _launch_region_selector(self, activating: bool) -> None:
        if self._region_selector is not None:
            self._region_selector.close()
            self._region_selector.deleteLater()
            self._region_selector = None

        # Pause overlays temporarily so selector shows clean live desktop
        if self._active:
            self._inplace_overlay.hide()
            self._border_overlay.hide()
            self._exit_tab.hide()

        sel = RegionSelectorWindow(initial_rect=self._get_saved_qrect())
        self._region_selector = sel

        def _on_ok(rect: QRect) -> None:
            self._settings["region_mode"] = True
            self._settings["last_region"] = [rect.x(), rect.y(), rect.width(), rect.height()]
            save_settings(self._settings)
            if self._settings_dialog is not None:
                self._settings_dialog.sync_settings(self._settings)
            if activating or not self._active:
                self._start_active_session(rect)
            else:
                self._inplace_overlay.show()
                self._border_overlay.show()
                self._exit_tab.show()
                self._apply_active_region(rect)

        def _on_cancel() -> None:
            if not activating and self._active:
                self._inplace_overlay.show()
                self._border_overlay.show()
                self._exit_tab.show()

        sel.region_confirmed.connect(_on_ok)
        sel.region_cancelled.connect(_on_cancel)
        sel.show()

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
        if self._region_selector is not None and self._region_selector.isVisible():
            self._region_selector.hide()
            if not self._active:
                return
        if self._active:
            self.deactivate()
        else:
            self.activate()

    @pyqtSlot()
    def activate(self) -> None:
        if self._active:
            return
        if bool(self._settings.get("region_mode", False)):
            self._launch_region_selector(activating=True)
            return
        self._start_active_session(region=None)

    def _start_active_session(self, region: QRect | None) -> None:
        if self._active:
            return
        self._active = True
        hk_lbl = HOTKEY_LABELS.get(self._settings.get("hotkey", "rctrl+left"), "Right Ctrl + ◄")
        self._toggle_action.setText(f"כבה תרגום חי ({hk_lbl})")

        self._inplace_overlay.clear_blocks()
        self._worker = ScreenTranslationWorker(translator=self._translator, parent=self)
        self._worker.set_high_fps(bool(self._settings.get("high_fps_scroll", True)))
        self._apply_active_region(region)

        self._inplace_overlay.show()
        self._border_overlay.show()
        self._exit_tab.show()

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
        hk_lbl = HOTKEY_LABELS.get(self._settings.get("hotkey", "rctrl+left"), "Right Ctrl + ◄")
        self._toggle_action.setText(f"הפעל תרגום חי ({hk_lbl})")

        if self._worker is not None:
            self._worker.stop()
            self._worker.wait(1500)
            self._worker.deleteLater()
            self._worker = None

        self._inplace_overlay.clear_blocks()
        self._inplace_overlay.hide()
        self._border_overlay.hide()
        self._exit_tab.hide()
        if self._region_selector is not None and self._region_selector.isVisible():
            self._region_selector.hide()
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
