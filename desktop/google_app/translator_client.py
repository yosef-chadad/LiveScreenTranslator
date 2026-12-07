"""Hybrid translation client: fast no-key Google Translate primary with local NLLB offline fallback."""

from concurrent.futures import ThreadPoolExecutor
import json
import logging
import os
from pathlib import Path
import re
import threading

from google_translator import GoogleTranslator
from local_translator import LocalEnHeTranslator

logger = logging.getLogger("LiveScreenTranslator.Client")
_HEBREW_RE = re.compile(r"[\u0590-\u05FF]")
_CACHE_VERSION = "google-gtx-v1"


def _get_cache_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home())
    cache_dir = Path(local_app_data) / "LiveScreenTranslator"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir / "translation_cache_google.json"


class TranslatorClient:
    """Translates screen text via Google Translate (0ms glossary + disk cache + local NLLB fallback)."""

    def __init__(self, max_cache_size: int = 8000, engine_mode: str = "auto"):
        self._lock = threading.Lock()
        self._max_cache_size = max_cache_size
        self._cache_path = _get_cache_path()
        self._cache: dict[str, str] = self._load_cache()
        self._local = LocalEnHeTranslator()
        self._google = GoogleTranslator()
        self._engine_mode = engine_mode if engine_mode in ("auto", "online_only", "offline_only") else "auto"

    @property
    def has_google(self) -> bool:
        return True

    def set_engine_mode(self, mode: str) -> None:
        if mode in ("auto", "online_only", "offline_only"):
            self._engine_mode = mode

    def clear_cache(self) -> None:
        with self._lock:
            self._cache.clear()
            self._save_cache()

    def warmup(self) -> None:
        """Pre-warms Google Translate keep-alive socket in background (zero local model RAM)."""
        threading.Thread(target=self._google.warmup, daemon=True).start()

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

    def _put_many(self, pairs: list[tuple[str, str]], persist: bool = True) -> None:
        if not pairs:
            return
        with self._lock:
            for raw, heb in pairs:
                norm = self._norm(raw)
                if len(self._cache) >= self._max_cache_size:
                    oldest = next(iter(self._cache))
                    del self._cache[oldest]
                self._cache[norm] = heb
            if persist:
                self._save_cache()

    def translate_uncached(
        self,
        missing_texts: list[str],
        chunk_size: int = 12,
        on_chunk_done=None,
        should_cancel=None,
    ) -> dict[str, str]:
        """Translates uncached lines via Google Translate in parallel batches, falling back locally offline."""
        if not missing_texts:
            return {}

        unique_texts = list(dict.fromkeys(missing_texts))
        combined: dict[str, str] = {}

        # Resolve known UI glossary items in 0ms without network requests
        need_online: list[str] = []
        glossary_pairs: list[tuple[str, str]] = []
        for t in unique_texts:
            gloss = self._local.lookup_glossary(t)
            if gloss:
                glossary_pairs.append((t, gloss))
                combined[self._norm(t)] = gloss
            else:
                need_online.append(t)

        if glossary_pairs:
            self._put_many(glossary_pairs, persist=True)
            if on_chunk_done is not None:
                on_chunk_done()

        if not need_online:
            return combined

        chunks = [need_online[i : i + chunk_size] for i in range(0, len(need_online), chunk_size)]

        def _process_chunk(batch: list[str]) -> dict[str, str]:
            if should_cancel is not None and should_cancel():
                return {}

            mode = self._engine_mode
            google_res: dict[str, str] = {}
            online_ok = False

            if mode != "offline_only":
                try:
                    google_res, online_ok = self._google.translate_batch_with_status(batch, timeout=5.0)
                except Exception as exc:
                    logger.warning("Google batch error: %s", exc)

                if google_res:
                    self._put_many(list(google_res.items()), persist=True)

            # Fallback to local NLLB when mode=="offline_only", or mode=="auto" when online failed
            local_res: dict[str, str] = {}
            need_local = (mode == "offline_only") or (mode == "auto" and not online_ok)
            if need_local and (should_cancel is None or not should_cancel()):
                remaining = [t for t in batch if t not in google_res]
                if remaining:
                    try:
                        local_res = self._local.translate_batch(remaining)
                        if local_res:
                            self._put_many(list(local_res.items()), persist=False)
                    except Exception as exc:
                        logger.warning("Local NLLB fallback error: %s", exc)

            merged = {**google_res, **local_res}
            if merged and on_chunk_done is not None:
                on_chunk_done()
            return merged

        max_workers = min(4, len(chunks)) if chunks else 1
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            chunk_results = list(executor.map(_process_chunk, chunks))

        for r in chunk_results:
            for orig, heb in r.items():
                combined[self._norm(orig)] = heb

        return combined
