"""Local offline EN->HE neural translator powered by NLLB-200-distilled-600M (CTranslate2 int8) + UI glossary."""

import os
from pathlib import Path
import re
import threading
import requests

from config import NLLB_MODEL_DIR_NAME, NLLB_MODEL_REPO_BASE

_HEBREW_RE = re.compile(r"[\u0590-\u05FF]")
_EDGE_PREFIX_RE = re.compile(r"^([+•@O]\s+)")
_EDGE_SUFFIX_RE = re.compile(r"(\s+[>v⌄])$")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_MODEL_FILES = ("config.json", "shared_vocabulary.txt", "sentencepiece.bpe.model", "model.bin")

_UI_GLOSSARY: dict[str, str] = {
    "file": "קובץ",
    "edit": "עריכה",
    "view": "תצוגה",
    "window": "חלון",
    "help": "עזרה",
    "settings": "הגדרות",
    "general": "כללי",
    "application": "יישום",
    "appearance": "מראה",
    "shortcuts": "קיצורי דרך",
    "keyboard shortcuts": "קיצורי מקלדת",
    "notifications": "התראות",
    "models": "מודלים",
    "browser": "דפדפן",
    "projects": "פרויקטים",
    "conversations": "שיחות",
    "new conversation": "שיחה חדשה",
    "automations": "אוטומציות",
    "customizations": "התאמה אישית",
    "show all": "הצג הכול",
    "not in project": "לא בפרויקט",
    "give feedback": "שליחת משוב",
    "this computer": "מחשב זה",
    "remote": "מרוחק",
    "advanced": "מתקדם",
    "execution": "ביצוע",
    "queued messages": "הודעות ממתינות",
    "queue": "תור",
    "send immediately": "שלח מיד",
    "voice mode": "מצב קולי",
    "voice": "קול",
    "microphone": "מיקרופון",
    "volume": "עוצמת קול",
    "system default": "ברירת מחדל של המערכת",
    "default": "ברירת מחדל",
    "change": "שנה",
    "save": "שמור",
    "cancel": "ביטול",
    "close": "סגור",
    "delete": "מחק",
    "remove": "הסר",
    "search": "חיפוש",
    "copy": "העתק",
    "paste": "הדבק",
    "cut": "גזור",
    "undo": "בטל",
    "redo": "בצע שוב",
    "back": "חזור",
    "next": "הבא",
    "continue": "המשך",
    "submit": "שלח",
    "send": "שלח",
    "reply": "השב",
    "share": "שתף",
    "done": "בוצע",
    "apply": "החל",
    "reset": "אפס",
    "refresh": "רענן",
    "reload": "טען מחדש",
    "home": "בית",
    "menu": "תפריט",
    "profile": "פרופיל",
    "account": "חשבון",
    "privacy": "פרטיות",
    "security": "אבטחה",
    "permissions": "הרשאות",
    "downloads": "הורדות",
    "history": "היסטוריה",
    "bookmarks": "סימניות",
    "extensions": "תוספים",
    "new tab": "לשונית חדשה",
    "sign in": "התחבר",
    "log in": "התחבר",
    "sign out": "התנתק",
    "log out": "התנתק",
    "sign up": "הרשמה",
    "learn more": "למד עוד",
    "review": "סקירה",
    "turbo": "טורבו",
    "on": "פעיל",
    "off": "כבוי",
    "yes": "כן",
    "no": "לא",
    "ok": "אישור",
    "loading": "טוען",
    "error": "שגיאה",
    "warning": "אזהרה",
    "success": "הצלחה",
    "model credits": "קרדיטים למודלים",
    "weekly limit remaining": "יתרת מגבלה שבועית",
    "five hour limit remaining": "יתרת מגבלה ל-5 שעות",
    "workspace": "סביבת עבודה",
    "images": "תמונות",
    "videos": "סרטונים",
    "news": "חדשות",
    "all": "הכול",
    "more": "עוד",
    "tools": "כלים",
    "download": "הורדה",
    "upload": "העלאה",
    "install": "התקנה",
    "update": "עדכון",
    "open": "פתח",
    "new": "חדש",
    "create": "צור",
    "details": "פרטים",
    "read more": "קרא עוד",
    "see more": "הצג עוד",
    "show more": "הצג עוד",
    "show less": "הצג פחות",
    "previous": "הקודם",
    "skip": "דלג",
    "accept": "קבל",
    "reject": "דחה",
    "allow": "אפשר",
    "deny": "חסום",
    "enable": "הפעל",
    "disable": "כבה",
    "enabled": "מופעל",
    "disabled": "כבוי",
    "active": "פעיל",
    "inactive": "לא פעיל",
    "online": "מחובר",
    "offline": "לא מקוון",
    "connected": "מחובר",
    "disconnected": "מנותק",
    "free": "חינם",
    "upgrade": "שדרג",
    "subscribe": "הירשם",
    "unsubscribe": "בטל מנוי",
    "comments": "תגובות",
    "views": "צפיות",
    "likes": "לייקים",
    "today": "היום",
    "yesterday": "אתמול",
    "try again": "נסה שוב",
    "retry": "נסה שוב",
    "confirm": "אשר",
    "got it": "הבנתי",
    "forgot password": "שכחתי סיסמה",
    "create account": "צור חשבון",
}


def get_model_dir() -> Path:
    env_dir = os.environ.get("LIVESCREENTRANSLATOR_MODEL_DIR")
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p
    bundled_dir = Path(__file__).resolve().parent.parent / "models" / NLLB_MODEL_DIR_NAME
    if (
        (bundled_dir / "model.bin").exists()
        and (bundled_dir / "model.bin").stat().st_size > 100_000_000
        and (bundled_dir / "sentencepiece.bpe.model").exists()
    ):
        return bundled_dir
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home())
    model_dir = Path(local_app_data) / "LiveScreenTranslator" / "models" / NLLB_MODEL_DIR_NAME
    model_dir.mkdir(parents=True, exist_ok=True)
    return model_dir


def find_model_dir() -> Path | None:
    candidates = [
        Path(__file__).resolve().parent.parent / "models" / NLLB_MODEL_DIR_NAME,
        get_model_dir(),
    ]
    for model_dir in candidates:
        if (
            (model_dir / "model.bin").exists()
            and (model_dir / "model.bin").stat().st_size > 100_000_000
            and (model_dir / "sentencepiece.bpe.model").exists()
        ):
            return model_dir
    return None


def ensure_model_installed(verbose: bool = True) -> Path:
    """Downloads NLLB-200-distilled-600M (CTranslate2 int8) once if not already present."""
    existing = find_model_dir()
    if existing is not None:
        return existing

    model_dir = get_model_dir()
    if verbose:
        print("Downloading local NLLB-200 EN->HE translation model (~600MB)...")

    for fname in _MODEL_FILES:
        target = model_dir / fname
        tmp = model_dir / f"{fname}.part"
        if verbose:
            print(f"  Downloading {fname}...")
        with requests.get(f"{NLLB_MODEL_REPO_BASE}/{fname}", stream=True, timeout=180) as r:
            r.raise_for_status()
            with tmp.open("wb") as fh:
                for chunk in r.iter_content(chunk_size=1024 * 512):
                    if chunk:
                        fh.write(chunk)
        tmp.replace(target)

    if verbose:
        print(f"Local NLLB-200 EN->HE model ready at: {model_dir}")
    return model_dir


class LocalEnHeTranslator:
    """Runs offline NLLB-200 EN->HE translation on CPU via CTranslate2 + SentencePiece."""

    def __init__(self):
        self._lock = threading.Lock()
        self._loaded = False
        self._translator = None
        self._sp = None

    def warmup(self) -> None:
        """Preloads the NLLB-200 model in a background thread so first toggle has zero startup lag."""
        threading.Thread(target=self._ensure_loaded, daemon=True).start()

    @staticmethod
    def _split_edges(orig: str) -> tuple[str, str, str]:
        """Strips leading/trailing UI bullet/arrow markers while preserving + and >."""
        s = orig.strip()
        prefix = ""
        suffix = ""
        m_pre = _EDGE_PREFIX_RE.match(s)
        if m_pre:
            prefix = m_pre.group(1) if m_pre.group(1).startswith("+") else ""
            s = s[m_pre.end() :].strip()
        m_suf = _EDGE_SUFFIX_RE.search(s)
        if m_suf:
            suffix = m_suf.group(1) if ">" in m_suf.group(1) else ""
            s = s[: m_suf.start()].strip()
        return s, prefix, suffix

    def lookup_glossary(self, text: str) -> str | None:
        """Returns instant UI glossary translation without loading the neural model."""
        s, prefix, suffix = self._split_edges(text)
        key = s.lower().rstrip(".:")
        if key in _UI_GLOSSARY:
            return f"{prefix}{_UI_GLOSSARY[key]}{suffix}".strip()
        return None

    def _ensure_loaded(self) -> bool:
        if self._loaded:
            return True
        with self._lock:
            if self._loaded:
                return True
            try:
                import ctranslate2
                import sentencepiece as spm

                model_dir = ensure_model_installed(verbose=False)
                threads = min(8, max(2, os.cpu_count() or 4))
                self._translator = ctranslate2.Translator(
                    str(model_dir),
                    device="cpu",
                    compute_type="int8",
                    intra_threads=threads,
                )
                sp = spm.SentencePieceProcessor()
                sp.load(str(model_dir / "sentencepiece.bpe.model"))
                self._sp = sp
                self._loaded = True
                return True
            except Exception:
                return False

    def translate_batch(self, texts: list[str]) -> dict[str, str]:
        """Translates English UI labels and full sentences locally into natural Hebrew."""
        if not texts:
            return {}

        out: dict[str, str] = {}
        to_model: list[tuple[str, str, str, str]] = []

        for orig in texts:
            s, prefix, suffix = self._split_edges(orig)
            key = s.lower().rstrip(".:")
            if key in _UI_GLOSSARY:
                out[orig] = f"{prefix}{_UI_GLOSSARY[key]}{suffix}".strip()
            elif s:
                to_model.append((orig, s, prefix, suffix))

        if not to_model or not self._ensure_loaded():
            return out

        # Split multi-sentence lines into individual sentences so NLLB-200 never drops trailing clauses
        sent_tasks: list[tuple[int, int, str]] = []  # (orig_idx, sub_idx, sentence)
        orig_meta: list[tuple[str, str, str, int]] = []  # (orig, prefix, suffix, count)
        for orig_idx, (orig, core, prefix, suffix) in enumerate(to_model):
            parts = [p.strip() for p in _SENTENCE_SPLIT_RE.split(core) if p.strip()]
            if not parts:
                parts = [core]
            orig_meta.append((orig, prefix, suffix, len(parts)))
            for sub_idx, part in enumerate(parts):
                sent_tasks.append((orig_idx, sub_idx, part))

        encoded = [
            (orig_idx, sub_idx, ["eng_Latn"] + self._sp.encode(part, out_type=str) + ["</s>"])
            for orig_idx, sub_idx, part in sent_tasks
        ]
        encoded.sort(key=lambda item: len(item[2]))

        tokens = [item[2] for item in encoded]
        target_prefixes = [["heb_Hebr"]] * len(encoded)

        with self._lock:
            results = self._translator.translate_batch(
                tokens,
                target_prefix=target_prefixes,
                beam_size=1,
                repetition_penalty=1.0,
                max_decoding_length=160,
                max_batch_size=16,
            )

        decoded_parts: dict[tuple[int, int], str] = {}
        for (orig_idx, sub_idx, _), res in zip(encoded, results):
            if not res.hypotheses:
                continue
            hyp_tokens = [
                t for t in res.hypotheses[0] if t not in ("heb_Hebr", "</s>", "<s>", "<unk>")
            ]
            heb = self._sp.decode(hyp_tokens).strip()
            if heb and _HEBREW_RE.search(heb):
                decoded_parts[(orig_idx, sub_idx)] = heb

        for orig_idx, (orig, prefix, suffix, count) in enumerate(orig_meta):
            joined = " ".join(
                decoded_parts[(orig_idx, sub_idx)]
                for sub_idx in range(count)
                if (orig_idx, sub_idx) in decoded_parts
            ).strip()
            if joined:
                out[orig] = f"{prefix}{joined}{suffix}".strip()
        return out


if __name__ == "__main__":
    ensure_model_installed(verbose=True)
