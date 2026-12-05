"""Interface language selection and message formatting."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from translations import MESSAGES
from translations_ja import MESSAGES_JA

LANGUAGES = {"ru": "Русский", "en": "English", "zh-CN": "简体中文", "ja": "日本語"}
_TRANSLATION_INDEX = {"en": 0, "zh-CN": 1}
_language = "ru"


def _settings_path():
    appdata = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    return appdata / "FlintProxyManager" / "language.txt"


def load_language():
    """Set the language for this process from the saved preference."""
    global _language
    try:
        saved = _settings_path().read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        saved = ""
    _language = saved if saved in LANGUAGES else "ru"
    return _language


def save_language(language):
    """Save the selection for the next launch without affecting the current UI."""
    if language not in LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")
    path = _settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_text(language + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def tr(message, *args):
    if _language == "ja":
        translations = MESSAGES.get(message)
        message = MESSAGES_JA.get(message, translations[0] if translations else message)
    elif _language in _TRANSLATION_INDEX:
        translations = MESSAGES.get(message)
        if translations is not None:
            message = translations[_TRANSLATION_INDEX[_language]]
    return message.format(*args) if args else message
