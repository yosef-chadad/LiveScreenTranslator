"""Background worker with 30 FPS mss capture, 1px scroll gliding, and non-blocking hybrid OCR + translation."""

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import queue
import threading
import time
import mss
import numpy as np
from PIL import Image
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QGuiApplication, QImage

from config import (
    CAPTURE_ACTIVE_INTERVAL_SEC,
    CAPTURE_IDLE_INTERVAL_SEC,
    SCREEN_DIFF_THRESHOLD,
    SCROLL_MAX_INTERVAL_SEC,
    SCROLL_OCR_SETTLE_SEC,
)
from ocr_engine import WindowsOcrEngine
from translator_client import TranslatorClient


@dataclass(slots=True)
class TranslatedBlock:
    """In-place Hebrew translation block mapped to logical Qt screen coordinates."""

    x: float
    y: float
    width: float
    height: float
    hebrew_text: str
    bg_rgb: tuple[int, int, int]
    fg_rgb: tuple[int, int, int]
    is_bold: bool = False
    ink_height: float = 0.0


@dataclass(slots=True)
class _TrackedItem:
    """Live screen text block whose logical coordinates glide smoothly with scroll."""

    orig_text: str
    x: float
    y: float
    width: float
    height: float
    bg_rgb: tuple[int, int, int]
    fg_rgb: tuple[int, int, int]
    is_bold: bool
    ink_height: float
    band: str  # "left" or "main"


def _frame_to_luma_1x12(frame) -> np.ndarray:
    """Extracts a 1px-vertical, 12px-horizontal grayscale strip for ultra-fast 1px-accurate scroll tracking."""
    if isinstance(frame, QImage):
        w, h = frame.width(), frame.height()
        bpl = frame.bytesPerLine()
        ptr = frame.constBits()
        ptr.setsize(frame.sizeInBytes())
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((h, bpl))
        cols = w * 4
        return arr[:, 1:cols:48].astype(np.float32)

    if isinstance(frame, np.ndarray):
        # Raw BGRA buffer (h, w, 4) from mss
        return frame[:, ::12, 1].astype(np.float32)

    arr = np.asarray(frame.convert("L"))
    return arr[:, ::12].astype(np.float32)


def _frame_to_pil_rgba(frame) -> Image.Image:
    if isinstance(frame, Image.Image):
        return frame if frame.mode == "RGBA" else frame.convert("RGBA")
    if isinstance(frame, np.ndarray):
        # mss BGRA -> PIL RGBA
        h, w = frame.shape[:2]
        return Image.frombytes("RGBA", (w, h), frame.tobytes(), "raw", "BGRA")
    rgba = frame.convertToFormat(QImage.Format.Format_RGBA8888)
    ptr = rgba.constBits()
    ptr.setsize(rgba.sizeInBytes())
    return Image.frombytes("RGBA", (rgba.width(), rgba.height()), bytes(ptr))


def _frame_size(frame) -> tuple[int, int]:
    if isinstance(frame, QImage):
        return frame.width(), frame.height()
    if isinstance(frame, np.ndarray):
        return frame.shape[1], frame.shape[0]
    return frame.width, frame.height


def _estimate_scroll_dy(
    prev_band: np.ndarray, curr_band: np.ndarray
) -> tuple[int, float, float, float]:
    """
    Estimates 1px-accurate vertical scroll dy_px using 1D gradient FFT and compares shifted
    45th-percentile row MAD against the unshifted (dy=0) baseline so static screens never jitter.
    Returns (dy_px, error_ratio, shifted_p45_mad, zero_shift_p45_mad).
    """
    rows = len(prev_band)
    if rows < 40:
        return 0, 1.0, 999.0, 0.0

    zero_row_mad = np.mean(np.abs(prev_band - curr_band), axis=1)
    zero_p45 = float(np.percentile(zero_row_mad, 45))
    if zero_p45 < 1.2:
        # Most of the band did not move (e.g. cursor hover / caret blink) — lock at dy=0
        return 0, 1.0, zero_p45, zero_p45

    g1 = np.abs(np.diff(prev_band, axis=0)).mean(axis=1)
    g2 = np.abs(np.diff(curr_band, axis=0)).mean(axis=1)
    g1 -= g1.mean()
    g2 -= g2.mean()

    if float(np.std(g1)) < 0.15 or float(np.std(g2)) < 0.15:
        return 0, 1.0, 999.0, zero_p45

    fft_n = 1 << (2 * len(g1) - 1).bit_length()
    f1 = np.fft.rfft(g1, n=fft_n)
    f2 = np.fft.rfft(g2, n=fft_n)
    corr = np.fft.irfft(f2 * np.conj(f1), n=fft_n)

    max_s = min(rows // 2, 360)
    pos = corr[: max_s + 1]
    neg = corr[fft_n - max_s :]
    candidates = np.concatenate([neg, pos])
    idx = int(np.argmax(candidates))
    dy_px = idx - max_s

    if abs(dy_px) < 2:
        return 0, 1.0, zero_p45, zero_p45

    if dy_px > 0:
        a, b = prev_band[: rows - dy_px], curr_band[dy_px:]
    else:
        s = -dy_px
        a, b = prev_band[s:], curr_band[: rows - s]

    if len(a) < 30:
        return 0, 1.0, 999.0, zero_p45

    row_mad = np.mean(np.abs(a - b), axis=1)
    p45_mad = float(np.percentile(row_mad, 45))
    ratio = p45_mad / max(zero_p45, 1.0)
    return dy_px, ratio, p45_mad, zero_p45


class ScreenTranslationWorker(QThread):
    """Captures in background at ~30 FPS, glides translations with scroll, and runs OCR/translation async."""

    blocks_ready = pyqtSignal(list)
    capture_fallback_needed = pyqtSignal()
    error_occurred = pyqtSignal(str)

    LEFT_BAND_MAX_NORM_X = 0.29

    def __init__(self, translator: TranslatorClient | None = None, parent=None):
        super().__init__(parent)
        self._running = False
        self._ocr = WindowsOcrEngine()
        self._translator = translator if translator is not None else TranslatorClient()
        self._frame_queue: queue.Queue = queue.Queue(maxsize=1)
        self._use_mss = True

        self._prev_bands: dict[str, np.ndarray] | None = None
        self._state_lock = threading.Lock()
        self._tracked_items: list[_TrackedItem] = []
        self._cum_dy_logical: dict[str, float] = {"left": 0.0, "main": 0.0}
        self._in_flight_texts: set[str] = set()

        self._ocr_pool = ThreadPoolExecutor(max_workers=1)
        self._api_pool = ThreadPoolExecutor(max_workers=2)
        self._ocr_future: Future | None = None
        self._ocr_started_at: float = 0.0
        self._region_logical: tuple[float, float, float, float] | None = None
        self._high_fps: bool = True

    def set_region_logical(self, region: tuple[float, float, float, float] | None) -> None:
        with self._state_lock:
            self._region_logical = region
            self._tracked_items = []
            self._prev_bands = None
        if self._running:
            self.blocks_ready.emit([])

    def set_high_fps(self, enabled: bool) -> None:
        self._high_fps = bool(enabled)

    def submit_frame(self, frame) -> None:
        """Used when QScreen fallback capture pushes frames from the GUI thread."""
        if not self._running:
            return
        try:
            while not self._frame_queue.empty():
                self._frame_queue.get_nowait()
            self._frame_queue.put_nowait(frame)
        except queue.Full:
            pass

    def stop(self) -> None:
        self._running = False
        self.requestInterruption()
        self._ocr_pool.shutdown(wait=False, cancel_futures=True)
        self._api_pool.shutdown(wait=False, cancel_futures=True)

    @staticmethod
    def _split_bands(
        luma_1x12: np.ndarray,
        region_logical: tuple[float, float, float, float] | None = None,
        scale: float = 1.0,
    ) -> dict[str, np.ndarray]:
        h, w = luma_1x12.shape
        if region_logical is not None:
            rx, ry, rw, rh = region_logical
            y0 = max(0, min(h - 4, int(round(ry * scale))))
            y1 = max(y0 + 4, min(h, int(round((ry + rh) * scale))))
            x0 = max(0, min(w - 4, int(round((rx * scale) / 12.0))))
            x1 = max(x0 + 4, min(w, int(round(((rx + rw) * scale) / 12.0))))
            sub = luma_1x12[y0:y1, x0:x1]
            return {"left": sub[:0, :0], "main": sub}
        # Middle 64% vertically skips browser/window top tabs and bottom chat/taskbar bars
        y0, y1 = int(h * 0.15), int(h * 0.79)
        lx0, lx1 = int(w * 0.02), int(w * 0.27)
        mx0, mx1 = int(w * 0.31), int(w * 0.97)
        return {
            "left": luma_1x12[y0:y1, lx0:lx1],
            "main": luma_1x12[y0:y1, mx0:mx1],
        }

    @staticmethod
    def _get_scale_and_height(captured_width: int, captured_height: int) -> tuple[float, float]:
        screen = QGuiApplication.primaryScreen()
        if screen is not None and screen.geometry().width() > 0:
            geo = screen.geometry()
            return captured_width / float(geo.width()), float(geo.height())
        return 1.0, float(captured_height)

    def _build_ready_blocks_locked(self) -> tuple[list[TranslatedBlock], list[str]]:
        ready: list[TranslatedBlock] = []
        uncached: list[str] = []
        for item in self._tracked_items:
            heb = self._translator.get_cached(item.orig_text)
            if heb:
                ready.append(
                    TranslatedBlock(
                        x=item.x,
                        y=item.y,
                        width=item.width,
                        height=item.height,
                        hebrew_text=heb,
                        bg_rgb=item.bg_rgb,
                        fg_rgb=item.fg_rgb,
                        is_bold=item.is_bold,
                        ink_height=item.ink_height,
                    )
                )
            else:
                uncached.append(item.orig_text)
        return ready, uncached

    def _emit_live_blocks(self) -> None:
        if not self._running:
            return
        with self._state_lock:
            ready, _ = self._build_ready_blocks_locked()
        if self._running:
            self.blocks_ready.emit(ready)

    def _translate_texts(self, texts: list[str]) -> None:
        try:
            self._translator.translate_uncached(
                texts,
                chunk_size=12,
                on_chunk_done=self._emit_live_blocks,
                should_cancel=lambda: not self._running,
            )
            self._emit_live_blocks()
        except Exception as exc:
            if self._running:
                self.error_occurred.emit(str(exc))
        finally:
            with self._state_lock:
                self._in_flight_texts.difference_update(texts)

    def _run_ocr_job(
        self,
        frame,
        epoch_start: dict[str, float],
        scale: float,
        logical_h: float,
    ) -> None:
        try:
            if not self._running:
                return
            pil_img = _frame_to_pil_rgba(frame)
            with self._state_lock:
                reg = self._region_logical
            off_x = 0
            off_y = 0
            if reg is not None:
                rx, ry, rw, rh = reg
                px0 = max(0, min(pil_img.width - 10, int(round(rx * scale))))
                py0 = max(0, min(pil_img.height - 10, int(round(ry * scale))))
                px1 = max(px0 + 10, min(pil_img.width, int(round((rx + rw) * scale))))
                py1 = max(py0 + 10, min(pil_img.height, int(round((ry + rh) * scale))))
                sub_img = pil_img.crop((px0, py0, px1, py1))
                ocr_blocks = self._ocr.recognize_blocks(sub_img, max_blocks=240)
                off_x, off_y = px0, py0
            else:
                ocr_blocks = self._ocr.recognize_blocks(pil_img, max_blocks=240)
            if not self._running:
                return

            split_x = pil_img.width * self.LEFT_BAND_MAX_NORM_X
            new_items: list[_TrackedItem] = []

            with self._state_lock:
                extra_dy = {
                    band: self._cum_dy_logical[band] - epoch_start[band]
                    for band in ("left", "main")
                }
                for b in ocr_blocks:
                    bx = b.x + off_x
                    by = b.y + off_y
                    band = "main" if reg is not None else ("left" if (bx + b.width * 0.5) < split_x else "main")
                    lx = bx / scale
                    ly = (by / scale) + extra_dy[band]
                    lw = b.width / scale
                    lh = b.height / scale
                    if reg is not None:
                        rx, ry, rw, rh = reg
                        if (ly + lh) < ry or ly > (ry + rh):
                            continue
                    elif ly + lh < 0 or ly > logical_h:
                        continue
                    new_items.append(
                        _TrackedItem(
                            orig_text=b.text,
                            x=lx,
                            y=ly,
                            width=lw,
                            height=lh,
                            bg_rgb=b.bg_rgb,
                            fg_rgb=b.fg_rgb,
                            is_bold=b.is_bold,
                            ink_height=(b.ink_height / scale) if b.ink_height > 0 else lh,
                            band=band,
                        )
                    )

                self._tracked_items = new_items
                ready, uncached = self._build_ready_blocks_locked()
                to_fetch = [t for t in uncached if t not in self._in_flight_texts]
                self._in_flight_texts.update(to_fetch)

            if self._running:
                self.blocks_ready.emit(ready)

            if to_fetch and self._running:
                self._api_pool.submit(self._translate_texts, to_fetch)
        except Exception as exc:
            if self._running:
                self.error_occurred.emit(str(exc))

    def _apply_scroll_or_clear(
        self,
        bands: dict[str, np.ndarray],
        scale: float,
        logical_h: float,
    ) -> tuple[bool, bool]:
        """Detects per-band 1px scroll vs non-scroll page change."""
        if self._prev_bands is None:
            self._prev_bands = bands
            return False, True

        scroll_deltas: dict[str, float] = {}
        cleared_bands: set[str] = set()
        any_changed = False

        for name in ("left", "main"):
            prev_b = self._prev_bands[name]
            curr_b = bands[name]
            if prev_b.size == 0 and curr_b.size == 0:
                continue
            if prev_b.shape != curr_b.shape:
                cleared_bands.add(name)
                any_changed = True
                continue

            raw_mad = float(np.mean(np.abs(curr_b - prev_b)))
            if raw_mad < SCREEN_DIFF_THRESHOLD:
                continue

            any_changed = True
            dy_px, ratio, p45_mad, zero_p45 = _estimate_scroll_dy(prev_b, curr_b)
            if abs(dy_px) >= 2 and zero_p45 >= 1.2 and ratio <= 0.52 and p45_mad <= 4.8:
                scroll_deltas[name] = dy_px / scale
            elif raw_mad >= 3.5:
                cleared_bands.add(name)

        if not any_changed:
            return False, False

        self._prev_bands = bands

        if scroll_deltas or cleared_bands:
            with self._state_lock:
                kept: list[_TrackedItem] = []
                for item in self._tracked_items:
                    if item.band in cleared_bands:
                        continue
                    dy = scroll_deltas.get(item.band, 0.0)
                    if dy:
                        item.y += dy
                    if (item.y + item.height) >= 4.0 and item.y <= (logical_h - 4.0):
                        kept.append(item)
                for b_name, dy in scroll_deltas.items():
                    self._cum_dy_logical[b_name] += dy
                self._tracked_items = kept
                ready, _ = self._build_ready_blocks_locked()

            if self._running:
                self.blocks_ready.emit(ready)

        if cleared_bands:
            return False, True
        return True, False

    def run(self) -> None:
        self._running = True
        self._prev_bands = None
        with self._state_lock:
            self._tracked_items = []
            self._in_flight_texts.clear()
            self._cum_dy_logical = {"left": 0.0, "main": 0.0}

        pending_ocr_frame = None
        ocr_due_at: float | None = None
        last_ocr_launch = 0.0
        active_until = 0.0

        sct = None
        mon = None
        mss_failures = 0

        def _open_mss():
            nonlocal sct, mon
            if sct is not None:
                try:
                    sct.close()
                except Exception:
                    pass
            sct = mss.mss()
            mon = sct.monitors[1]

        if self._use_mss:
            try:
                _open_mss()
            except Exception:
                self._use_mss = False
                sct = None
                self.capture_fallback_needed.emit()

        try:
            while self._running and not self.isInterruptionRequested():
                loop_start = time.monotonic()
                frame = None
                from_mss = False

                # Zero-copy mss view during idle; copy buffer ONLY when OCR actually needs it
                if self._use_mss and sct is not None and self._frame_queue.empty():
                    try:
                        shot = sct.grab(mon)
                        frame = np.asarray(shot)[:, :, :4]
                        from_mss = True
                        mss_failures = 0
                    except Exception:
                        mss_failures += 1
                        if mss_failures <= 2:
                            try:
                                _open_mss()
                            except Exception:
                                pass
                        else:
                            self._use_mss = False
                            self.capture_fallback_needed.emit()

                if frame is None:
                    try:
                        frame = self._frame_queue.get(timeout=0.04)
                    except queue.Empty:
                        pass

                now = time.monotonic()

                if frame is not None:
                    w, h = _frame_size(frame)
                    scale, logical_h = self._get_scale_and_height(w, h)
                    luma = _frame_to_luma_1x12(frame)
                    if float(np.max(luma)) > 2.0:
                        with self._state_lock:
                            reg_now = self._region_logical
                        bands = self._split_bands(luma, reg_now, scale)
                        needs_later, needs_now = self._apply_scroll_or_clear(
                            bands, scale, logical_h
                        )

                        if needs_now:
                            active_until = now + 0.65
                            pending_ocr_frame = frame.copy() if from_mss else frame
                            ocr_due_at = now
                        elif needs_later:
                            active_until = now + 0.65
                            pending_ocr_frame = frame.copy() if from_mss else frame
                            ocr_due_at = now + SCROLL_OCR_SETTLE_SEC

                if pending_ocr_frame is not None and ocr_due_at is not None:
                    ocr_busy = (
                        self._ocr_future is not None
                        and not self._ocr_future.done()
                        and (now - self._ocr_started_at) < 6.0
                    )
                    due_now = now >= ocr_due_at
                    continuous_refresh = (now - last_ocr_launch) >= SCROLL_MAX_INTERVAL_SEC
                    if not ocr_busy and (due_now or continuous_refresh):
                        f_to_run = pending_ocr_frame
                        pending_ocr_frame = None
                        ocr_due_at = None
                        last_ocr_launch = now
                        self._ocr_started_at = now
                        fw, fh = _frame_size(f_to_run)
                        sc, lh = self._get_scale_and_height(fw, fh)
                        with self._state_lock:
                            epoch = dict(self._cum_dy_logical)
                        self._ocr_future = self._ocr_pool.submit(
                            self._run_ocr_job, f_to_run, epoch, sc, lh
                        )

                if self._use_mss:
                    active_iv = CAPTURE_ACTIVE_INTERVAL_SEC if self._high_fps else 0.045
                    target_interval = (
                        active_iv
                        if now < active_until
                        else CAPTURE_IDLE_INTERVAL_SEC
                    )
                    elapsed = time.monotonic() - loop_start
                    remain = target_interval - elapsed
                    if remain > 0.002:
                        time.sleep(remain)
        finally:
            if sct is not None:
                try:
                    sct.close()
                except Exception:
                    pass
