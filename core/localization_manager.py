import json

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
LOCALES_DIR = ROOT_DIR / "locales"

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "pt_br")

_current_language = DEFAULT_LANGUAGE
_translations = {}
_fallback_translations = {}


def _read_language_file(language):
    path = LOCALES_DIR / f"{language}.json"

    with path.open("r", encoding="utf-8") as file:
        translations = json.load(file)

    if not isinstance(translations, dict):
        raise ValueError("Invalid language file.")

    return translations


def load_language(language):
    global _current_language, _translations, _fallback_translations

    if language not in SUPPORTED_LANGUAGES:
        language = DEFAULT_LANGUAGE

    try:
        translations = _read_language_file(language)

    except (OSError, json.JSONDecodeError, ValueError):
        if language != DEFAULT_LANGUAGE:
            return load_language(DEFAULT_LANGUAGE)

        raise

    # texts missing from the selected language fall back to English
    fallback = {}

    if language != DEFAULT_LANGUAGE:
        try:
            fallback = _read_language_file(DEFAULT_LANGUAGE)

        except (OSError, json.JSONDecodeError, ValueError):
            fallback = {}

    _current_language = language
    _translations = translations
    _fallback_translations = fallback

    return language


def get_language():
    return _current_language


def get_available_languages():
    return list(SUPPORTED_LANGUAGES)


def _lookup(translations, key):
    value = translations

    for part in key.split("."):
        if not isinstance(value, dict) or part not in value:
            return None

        value = value[part]

    return value if isinstance(value, str) else None


def translate(key, /, **kwargs):
    # retrieves a translated string using dot notation
    # example:
    #     translate("home.title")
    #
    # "key" is positional-only, so a text can use a {key} placeholder
    # missing texts fall back to English, then to the key itself

    value = _lookup(_translations, key)

    if value is None:
        value = _lookup(_fallback_translations, key)

    if value is None:
        value = key

    if kwargs:
        try:
            value = value.format(**kwargs)
        except (KeyError, ValueError):
            pass

    return value