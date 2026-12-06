"""Verifies all required imports inside the isolated embedded Python runtime."""

import os
from pathlib import Path
import sys

app_dir = Path(os.environ["LST_APP_DIR"])
sys.path.insert(0, str(app_dir))

import PyQt6.QtCore  # noqa: F401
import PyQt6.QtGui  # noqa: F401
import PyQt6.QtWidgets  # noqa: F401
import ctranslate2  # noqa: F401
import sentencepiece  # noqa: F401
import mss  # noqa: F401
import numpy  # noqa: F401
import PIL.Image  # noqa: F401
import pynput.keyboard  # noqa: F401
import requests  # noqa: F401
import winrt.windows.media.ocr  # noqa: F401
import winrt.windows.globalization  # noqa: F401
import winrt.windows.graphics.imaging  # noqa: F401
import winrt.windows.storage.streams  # noqa: F401

from config import APP_NAME  # noqa: E402
from local_translator import LocalEnHeTranslator  # noqa: E402
from ocr_engine import _is_translatable_english  # noqa: E402

t = LocalEnHeTranslator()
assert t.lookup_glossary("Settings") == "הגדרות"
assert _is_translatable_english("Display Settings") is True
print(f"Runtime self-test OK for {APP_NAME}")
