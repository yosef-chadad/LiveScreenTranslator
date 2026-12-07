"""Configuration constants for LiveScreenTranslator (Google Translate primary + local offline fallback)."""

from pathlib import Path

APP_NAME = "LiveScreenTranslator"
APP_VERSION = "1.2.0"
BASE_DIR = Path(__file__).resolve().parent

# Local NLLB-200 EN->HE neural model source (downloaded automatically on first run if missing)
NLLB_MODEL_REPO_BASE = "https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/main"
NLLB_MODEL_DIR_NAME = "nllb-200-600m-int8"

# Adaptive screen capture & scroll tracking settings (low CPU when idle, 60 FPS during scroll)
CAPTURE_INTERVAL_SEC = 0.045         # Fallback QScreen timer interval
CAPTURE_IDLE_INTERVAL_SEC = 0.085    # ~12 FPS when screen is static (low CPU/DWM load)
CAPTURE_ACTIVE_INTERVAL_SEC = 0.016  # ~60 FPS while actively scrolling (buttery-smooth gliding)
SCREEN_DIFF_THRESHOLD = 0.95         # Sensitive to small scrolls while ignoring cursor blink
SCROLL_OCR_SETTLE_SEC = 0.05         # Ultra-fast OCR trigger after scroll settles (50ms)
SCROLL_MAX_INTERVAL_SEC = 0.25       # Quick refresh during continuous scroll (250ms)
MIN_OCR_TEXT_LENGTH = 2

# Visual styling
BORDER_THICKNESS_PX = 4
BORDER_ANIMATION_FPS = 30
BORDER_ROTATION_DEG_PER_SEC = 155.0
