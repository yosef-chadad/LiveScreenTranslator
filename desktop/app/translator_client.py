"""Pure local offline translation client with persistent per-line disk caching (no external API)."""

import json
import os
from pathlib import Path
import re
import threading

from local_translator import LocalEnHeTranslator

_HEBREW_RE = re.compile(r"[\u0590-\u05FF]")
_CACHE_VERSION = "nllb-200-600m-int8-v2"


def _get_cache_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home())
    cache_dir = Path(local_app_data) / "LiveScreenTranslator"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir / "translation_cache.json"


class TranslatorClient:
    """Translates screen text 100% locally into Hebrew with persistent per-line caching."""

    def __init__(self, max_cache_size: int = 5000):
        self._lock = threading.Lock()
        self._max_cache_size = max_cache_size
        self._cache_path = _get_cache_path()
        self._cache: dict[str, str] = self._load_cache()
        self._local = LocalEnHeTranslator()
        self._engine_mode = "offline_only"

    @property
    def has_google(self) -> bool:
        return False

    def set_engine_mode(self, mode: str) -> None:
        self._engine_mode = "offline_only"

    def clear_cache(self) -> None:
        with self._lock:
            self._cache.clear()
            self._save_cache()

    def warmup(self) -> None:
        self._local.warmup()

    def _load_cache(self) -> dict[str, str]:
        try:
            if self._cache_path.exists():
                data = json.loads(self._cache_path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("__model_version__") == _CACHE_VERSION:
                    return {
                        str(k): str(v)
                        for k, v in data.items()
                        if k != "__model_version__" and _HEBREW_RE.search(str(v))
                    }
        except Exception:
            pass
        return {}

    def _save_cache(self) -> None:
        try:
            payload = {"__model_version__": _CACHE_VERSION, **self._cache}
            self._cache_path.write_text(
                json.dumps(payload, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    @staticmethod
    def _norm(text: str) -> str:
        return " ".join(text.split())

    def get_cached(self, text: str) -> str | None:
        norm = self._norm(text)
        with self._lock:
            hit = self._cache.get(norm)
        if hit:
            return hit
        return self._local.lookup_glossary(text)

    def _put_many(self, pairs: list[tuple[str, str]]) -> None:
        if not pairs:
            return
        with self._lock:
            for raw, heb in pairs:
                norm = self._norm(raw)
                if len(self._cache) >= self._max_cache_size:
                    oldest = next(iter(self._cache))
                    del self._cache[oldest]
                self._cache[norm] = heb
            self._save_cache()

    def translate_uncached(
        self,
        missing_texts: list[str],
        chunk_size: int = 12,
        on_chunk_done=None,
        should_cancel=None,
    ) -> dict[str, str]:
        """Translates uncached lines locally in batches and caches them to disk."""
        if not missing_texts:
            return {}

        unique_texts = list(dict.fromkeys(missing_texts))
        combined: dict[str, str] = {}

        for i in range(0, len(unique_texts), chunk_size):
            if should_cancel is not None and should_cancel():
                break
            batch = unique_texts[i : i + chunk_size]
            res = self._local.translate_batch(batch)
            if res:
                pairs = [(orig, heb) for orig, heb in res.items()]
                self._put_many(pairs)
                for orig, heb in res.items():
                    combined[self._norm(orig)] = heb
            if on_chunk_done is not None:
                on_chunk_done()

        return combined
