"""Lightweight silent auto-updater from GitHub raw (Windows SSL + fast IPv4 + py_compile safety)."""

import json
import os
from pathlib import Path
import py_compile
import shutil
import socket
import ssl
import threading
import requests
from requests.adapters import HTTPAdapter
import urllib3.util.connection as urllib3_cn

from config import APP_VERSION

VERSION_URL = "https://raw.githubusercontent.com/yosef-chadad/YosTranslate/main/desktop/version.json"
_IPV4_CHECK_LOCK = threading.Lock()
_IPV4_CONFIGURED = False


def _ensure_fast_ipv4() -> None:
    """Avoids 24s dead-IPv6 stalls on filtered networks when connecting to GitHub raw."""
    global _IPV4_CONFIGURED
    if _IPV4_CONFIGURED:
        return
    with _IPV4_CHECK_LOCK:
        if _IPV4_CONFIGURED:
            return
        try:
            infos = socket.getaddrinfo("raw.githubusercontent.com", 443, socket.AF_INET6, socket.SOCK_STREAM)
            if infos:
                s = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
                s.settimeout(0.6)
                try:
                    s.connect(infos[0][4])
                except Exception:
                    urllib3_cn.allowed_gai_family = lambda: socket.AF_INET
                finally:
                    s.close()
        except Exception:
            urllib3_cn.allowed_gai_family = lambda: socket.AF_INET
        _IPV4_CONFIGURED = True


class _WindowsSSLAdapter(HTTPAdapter):
    """Validates HTTPS against Windows OS root certificate store (supports Netspark/local filters)."""

    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = ssl.create_default_context()
        return super().init_poolmanager(*args, **kwargs)


def _detect_channel(app_dir: Path) -> str:
    if (app_dir / "google_translator.py").exists():
        return "google"
    return "standard"


def check_and_apply_update(app_dir: Path | None = None) -> bool:
    """
    Checks GitHub version.json for the active edition. If a newer version exists,
    downloads all Python files to a staging folder, verifies py_compile on every file,
    and atomically swaps them into app_dir. Returns True if an update was applied.
    """
    try:
        target_dir = app_dir or Path(__file__).resolve().parent
        _ensure_fast_ipv4()

        session = requests.Session()
        session.mount("https://", _WindowsSSLAdapter())
        resp = session.get(VERSION_URL, timeout=(3.0, 5.0))
        if resp.status_code != 200:
            return False

        manifest = resp.json()
        channel = _detect_channel(target_dir)
        entry = manifest.get(channel)
        if not isinstance(entry, dict):
            return False

        remote_ver = str(entry.get("version", "")).strip()
        base_url = str(entry.get("base_url", "")).strip().rstrip("/")
        files = entry.get("files") or []
        if not remote_ver or not base_url or not files:
            return False

        state_file = target_dir / ".app_version.json"
        local_ver = APP_VERSION
        if state_file.exists():
            try:
                saved = json.loads(state_file.read_text(encoding="utf-8"))
                local_ver = str(saved.get("version") or local_ver)
            except Exception:
                pass

        if remote_ver == local_ver:
            return False

        staging = target_dir / "_update_staging"
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True, exist_ok=True)

        downloaded: list[tuple[Path, Path]] = []
        for fname in files:
            fname = str(fname).strip()
            if not fname or "/" in fname or "\\" in fname or ".." in fname:
                continue
            r_file = session.get(f"{base_url}/{fname}", timeout=(3.0, 8.0))
            if r_file.status_code != 200 or not r_file.content:
                shutil.rmtree(staging, ignore_errors=True)
                return False
            # Guard against HTML captive portals returning 200 OK
            if fname.endswith(".py") and r_file.content.lstrip()[:1] == b"<":
                shutil.rmtree(staging, ignore_errors=True)
                return False

            tmp_path = staging / fname
            tmp_path.write_bytes(r_file.content)
            if fname.endswith(".py"):
                py_compile.compile(str(tmp_path), doraise=True)
            downloaded.append((tmp_path, target_dir / fname))

        if not downloaded:
            shutil.rmtree(staging, ignore_errors=True)
            return False

        for src_p, dst_p in downloaded:
            os.replace(str(src_p), str(dst_p))

        state_file.write_text(json.dumps({"version": remote_ver}, indent=2), encoding="utf-8")
        shutil.rmtree(staging, ignore_errors=True)
        return True
    except Exception:
        try:
            staging = (app_dir or Path(__file__).resolve().parent) / "_update_staging"
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
        except Exception:
            pass
        return False
