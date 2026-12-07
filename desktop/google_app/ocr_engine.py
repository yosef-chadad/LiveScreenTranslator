"""Fast local OCR engine with bounding-box extraction and background color sampling."""

import asyncio
from dataclasses import dataclass
import re
import numpy as np
from PIL import Image
from winrt.windows.globalization import Language
from winrt.windows.graphics.imaging import (
    BitmapAlphaMode,
    BitmapPixelFormat,
    SoftwareBitmap,
)
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.storage.streams import DataWriter

_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_VOWEL_RE = re.compile(r"[aeiouyAEIOUY]")
_DIGIT_RE = re.compile(r"[0-9]")
_HEBREW_RE = re.compile(r"[\u0590-\u05FF]")
_CLEAN_WORD_RE = re.compile(r"^[A-Za-z]{2,}(?:['’-][A-Za-z]+)*$")
_NOISY_MIX_RE = re.compile(r"(?:[A-Za-z]\d+[A-Za-z]|\d+[A-WYZa-wyz]\d|\d{3,}[A-Za-z]{2,})")
_WEIRD_CASE_RE = re.compile(r"^(?:[a-z]{2,4}[A-Z][a-zA-Z]*|[A-Z]{3,}[a-rt-z][a-zA-Z]*)$")


def _is_translatable_english(text: str) -> bool:
    latin_chars = len(_LATIN_CHAR_RE.findall(text))
    hebrew_chars = len(_HEBREW_RE.findall(text))
    digit_chars = len(_DIGIT_RE.findall(text))
    if latin_chars < 2 or hebrew_chars >= latin_chars:
        return False
    if digit_chars > latin_chars * 3 and len(text) <= 24:
        return False
    # Skip emails and long multi-segment code/file paths
    if "@" in text and " " not in text:
        return False
    if "/" in text and " " not in text and len(text) > 10:
        return False

    tokens = re.split(r"[\s/]+", text)
    clean_words = 0
    vowel_words = 0
    no_vowel_words = 0
    weird_tokens = 0
    for tok in tokens:
        cleaned = tok.strip(".,!?:;'\"()[]{}•+-/\\")
        if not cleaned:
            continue
        if _NOISY_MIX_RE.search(cleaned) or _WEIRD_CASE_RE.match(cleaned):
            weird_tokens += 1
            continue
        if _CLEAN_WORD_RE.match(cleaned):
            clean_words += 1
            if _VOWEL_RE.search(cleaned) or cleaned.isupper():
                vowel_words += 1
            elif len(cleaned) >= 3:
                no_vowel_words += 1

    if vowel_words == 0:
        return False
    total_alpha = clean_words + weird_tokens
    if (weird_tokens + no_vowel_words) * 3 >= total_alpha and total_alpha > 0:
        return False
    return True


@dataclass(slots=True)
class OcrTextBlock:
    """Represents a single detected line of text with its screen bounds, colors, weight, and ink height."""

    text: str
    x: int
    y: int
    width: int
    height: int
    bg_rgb: tuple[int, int, int]
    fg_rgb: tuple[int, int, int]
    is_bold: bool = False
    ink_height: int = 0


def _sample_colors_and_weight(
    img_arr: np.ndarray, x: int, y: int, w: int, h: int
) -> tuple[tuple[int, int, int], tuple[int, int, int], bool, int]:
    """Samples background color, exact foreground ink color, bold weight, and actual letter ink height."""
    img_h, img_w = img_arr.shape[:2]
    pad = 3
    x0 = max(0, x - pad)
    y0 = max(0, y - pad)
    x1 = min(img_w, x + w + pad)
    y1 = min(img_h, y + h + pad)

    samples = []
    if y0 < y:
        samples.append(img_arr[y0:y, x0:x1].reshape(-1, 3))
    if y + h < y1:
        samples.append(img_arr[y + h : y1, x0:x1].reshape(-1, 3))
    if x0 < x:
        samples.append(img_arr[y:y + h, x0:x].reshape(-1, 3))
    if x + w < x1:
        samples.append(img_arr[y:y + h, x + w : x1].reshape(-1, 3))

    if samples:
        border_pixels = np.vstack(samples)
        med = np.median(border_pixels, axis=0)
        bg = (int(med[0]), int(med[1]), int(med[2]))
    else:
        bg = (248, 250, 252)

    # Extract exact foreground ink color and vertical ink span from the bounding box
    patch = img_arr[max(0, y) : min(img_h, y + h), max(0, x) : min(img_w, x + w)]
    is_bold = False
    fg: tuple[int, int, int] | None = None
    ink_height = h

    if patch.size >= 12:
        bg_vec = np.array(bg, dtype=np.float32)
        dist = np.linalg.norm(patch.astype(np.float32) - bg_vec, axis=2)
        max_dist = float(np.max(dist))
        if max_dist >= 20.0:
            ink_thresh = max(18.0, float(np.percentile(dist, 90)))
            ink_pixels = patch[dist >= ink_thresh]
            if len(ink_pixels) >= 2:
                fg_med = np.median(ink_pixels, axis=0)
                fg = (int(fg_med[0]), int(fg_med[1]), int(fg_med[2]))
            ink_mask = dist >= max(20.0, max_dist * 0.40)
            stroke_ratio = float(np.mean(ink_mask))
            is_bold = stroke_ratio >= 0.30
            ink_rows = np.where(np.any(ink_mask, axis=1))[0]
            if len(ink_rows) >= 2:
                ink_height = max(8, int(ink_rows[-1] - ink_rows[0] + 1))

    if fg is None:
        luminance = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
        fg = (15, 23, 42) if luminance >= 140 else (248, 250, 252)

    return bg, fg, is_bold, ink_height


class WindowsOcrEngine:
    """Wraps Windows.Media.Ocr.OcrEngine for fast local screen text & bounding-box extraction."""

    def __init__(self, preferred_lang: str = "en-US"):
        self._preferred_lang = preferred_lang
        self._engine: OcrEngine | None = None

    def _ensure_engine(self) -> OcrEngine:
        if self._engine is not None:
            return self._engine

        engine = OcrEngine.try_create_from_language(Language(self._preferred_lang))
        if engine is None:
            engine = OcrEngine.try_create_from_user_profile_languages()
        if engine is None:
            langs = list(OcrEngine.available_recognizer_languages)
            if langs:
                engine = OcrEngine.try_create_from_language(langs[0])
        if engine is None:
            raise RuntimeError(
                "Windows OCR engine is unavailable. Please ensure a language pack (e.g. en-US) is installed."
            )
        self._engine = engine
        return self._engine

    async def recognize_blocks_async(
        self, image: Image.Image, max_blocks: int = 240
    ) -> list[OcrTextBlock]:
        """Extracts readable non-Hebrew lines along with bounding boxes and local colors."""
        engine = self._ensure_engine()
        rgba = image if image.mode == "RGBA" else image.convert("RGBA")
        rgb_arr = np.asarray(rgba)[:, :, :3]

        writer = DataWriter()
        writer.write_bytes(rgba.tobytes())
        buffer = writer.detach_buffer()

        software_bitmap = SoftwareBitmap.create_copy_from_buffer(
            buffer,
            BitmapPixelFormat.RGBA8,
            rgba.width,
            rgba.height,
            BitmapAlphaMode.PREMULTIPLIED,
        )

        try:
            result = await engine.recognize_async(software_bitmap)
        except Exception:
            # Reinitialize WinRT OCR engine if COM session disconnected after sleep/display change
            self._engine = None
            engine = self._ensure_engine()
            result = await engine.recognize_async(software_bitmap)
        blocks: list[OcrTextBlock] = []

        for line in result.lines:
            text = line.text.strip()
            if not text or not _is_translatable_english(text):
                continue

            words = list(line.words)
            if not words:
                continue

            min_x = int(min(w.bounding_rect.x for w in words))
            min_y = int(min(w.bounding_rect.y for w in words))
            max_x = int(max(w.bounding_rect.x + w.bounding_rect.width for w in words))
            max_y = int(max(w.bounding_rect.y + w.bounding_rect.height for w in words))

            w_px = max_x - min_x
            h_px = max_y - min_y
            if w_px < 8 or h_px < 6:
                continue

            bg_rgb, fg_rgb, is_bold, ink_h = _sample_colors_and_weight(
                rgb_arr, min_x, min_y, w_px, h_px
            )
            blocks.append(
                OcrTextBlock(
                    text=text,
                    x=min_x,
                    y=min_y,
                    width=w_px,
                    height=h_px,
                    bg_rgb=bg_rgb,
                    fg_rgb=fg_rgb,
                    is_bold=is_bold,
                    ink_height=ink_h,
                )
            )
            if len(blocks) >= max_blocks:
                break

        return blocks

    def recognize_blocks(
        self, image: Image.Image, max_blocks: int = 240
    ) -> list[OcrTextBlock]:
        """Synchronous helper for worker threads."""
        return asyncio.run(self.recognize_blocks_async(image, max_blocks=max_blocks))
