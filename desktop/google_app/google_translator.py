"""Google Translate web-endpoint client (no API key) with Windows SSL, fast IPv4, and batch alignment."""

from concurrent.futures import ThreadPoolExecutor
import logging
import re
import socket
import ssl
import threading
import time
import requests
from requests.adapters import HTTPAdapter
import urllib3.util.connection as urllib3_cn

logger = logging.getLogger("LiveScreenTranslator.Google")
_HEBREW_RE = re.compile(r"[\u0590-\u05FF]")
_IPV4_CHECK_LOCK = threading.Lock()
_IPV4_CONFIGURED = False

_GTX_URL = "https://translate.googleapis.com/translate_a/single"


def _ensure_fast_ipv4_if_needed() -> None:
    """Avoids 24s dead-IPv6 timeouts on filtered/local networks that drop IPv6."""
    global _IPV4_CONFIGURED
    if _IPV4_CONFIGURED:
        return
    with _IPV4_CHECK_LOCK:
        if _IPV4_CONFIGURED:
            return
        try:
            infos = socket.getaddrinfo("translate.googleapis.com", 443, socket.AF_INET6, socket.SOCK_STREAM)
            if infos:
                sock = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
                sock.settimeout(0.6)
                try:
                    sock.connect(infos[0][4])
                except Exception:
                    urllib3_cn.allowed_gai_family = lambda: socket.AF_INET
                finally:
                    sock.close()
        except Exception:
            urllib3_cn.allowed_gai_family = lambda: socket.AF_INET
        _IPV4_CONFIGURED = True


class _WindowsSSLAdapter(HTTPAdapter):
    """HTTPAdapter using Windows OS root store so filtered networks validate HTTPS cleanly."""

    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = ssl.create_default_context()
        return super().init_poolmanager(*args, **kwargs)


class GoogleTranslator:
    """Fast batch English->Hebrew translator using Google Translate with resilient newline alignment."""

    def __init__(self):
        self._session_local = threading.local()
        self._cooldown_lock = threading.Lock()
        self._cooldown_until = 0.0
        _ensure_fast_ipv4_if_needed()

    def _get_session(self) -> requests.Session:
        sess = getattr(self._session_local, "session", None)
        if sess is None:
            sess = requests.Session()
            sess.mount("https://", _WindowsSSLAdapter(pool_connections=6, pool_maxsize=6))
            sess.headers.update({
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                ),
            })
            self._session_local.session = sess
        return sess

    def _reset_session(self) -> None:
        sess = getattr(self._session_local, "session", None)
        if sess is not None:
            try:
                sess.close()
            except Exception:
                pass
            self._session_local.session = None

    @property
    def is_cooling_down(self) -> bool:
        with self._cooldown_lock:
            return time.monotonic() < self._cooldown_until

    def _trigger_cooldown(self, seconds: float = 20.0) -> None:
        with self._cooldown_lock:
            self._cooldown_until = max(self._cooldown_until, time.monotonic() + seconds)

    def warmup(self) -> None:
        """Pre-opens the persistent HTTPS keep-alive socket on startup."""
        try:
            _ensure_fast_ipv4_if_needed()
            self._get_session().get(
                _GTX_URL,
                params={"client": "gtx", "sl": "en", "tl": "he", "dt": "t", "q": "ok"},
                timeout=(3.0, 4.0),
            )
        except Exception:
            self._reset_session()

    def _request_raw(self, text: str, timeout: float = 5.0) -> tuple[str | None, bool]:
        """Returns (translated_text, network_ok). network_ok=False triggers local offline fallback."""
        if self.is_cooling_down:
            return None, False

        for attempt in range(2):
            try:
                r = self._get_session().post(
                    _GTX_URL,
                    params={"client": "gtx", "sl": "en", "tl": "he", "dt": "t"},
                    data={"q": text},
                    timeout=(3.0, timeout),
                )
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, list) and data and isinstance(data[0], list):
                        joined = "".join(seg[0] for seg in data[0] if seg and seg[0])
                        return joined, True
                    return None, True
                if r.status_code == 429:
                    logger.warning("Google Translate rate-limited (429); cooling down for 20s.")
                    self._trigger_cooldown(20.0)
                    return None, False
                logger.warning("Google Translate HTTP %d", r.status_code)
                return None, False
            except requests.exceptions.ConnectionError as exc:
                self._reset_session()
                if attempt == 0:
                    continue
                logger.warning("Google Translate connection failed: %s", exc)
                return None, False
            except Exception as exc:
                logger.warning("Google Translate request failed: %s", exc)
                return None, False
        return None, False

    def translate_batch_with_status(
        self, texts: list[str], timeout: float = 5.0
    ) -> tuple[dict[str, str], bool]:
        """
        Translates a list of English lines in one batch request.
        If Google alters line count on multi-line input, splits cleanly so zero lines drop.
        Returns (translations_map_by_original_string, online_ok).
        """
        items: list[tuple[str, str]] = []
        for orig in texts:
            cleaned = orig.strip().replace("\n", " ")
            if cleaned:
                items.append((orig, cleaned))
        if not items:
            return {}, True

        if len(items) == 1:
            orig, single = items[0]
            heb, ok = self._request_raw(single, timeout=timeout)
            if not ok:
                return {}, False
            if heb and _HEBREW_RE.search(heb):
                return {orig: heb.strip()}, True
            return {}, True

        joined_payload = "\n".join(c for _, c in items)
        raw_out, ok = self._request_raw(joined_payload, timeout=timeout)
        if not ok:
            return {}, False
        if not raw_out:
            return {}, True

        parts = [p.strip() for p in raw_out.split("\n")]
        if len(parts) == len(items):
            out: dict[str, str] = {}
            for (orig, _), heb in zip(items, parts):
                if heb and _HEBREW_RE.search(heb):
                    out[orig] = heb
            return out, True

        # Google altered newline count — split in half so alignment stays exact
        mid = len(items) // 2
        left_origs = [o for o, _ in items[:mid]]
        right_origs = [o for o, _ in items[mid:]]
        with ThreadPoolExecutor(max_workers=2) as ex:
            f_left = ex.submit(self.translate_batch_with_status, left_origs, timeout)
            f_right = ex.submit(self.translate_batch_with_status, right_origs, timeout)
            res_l, ok_l = f_left.result()
            res_r, ok_r = f_right.result()
        merged = {**res_l, **res_r}
        return merged, (ok_l and ok_r)
