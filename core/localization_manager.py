import json

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
LOCALES_DIR = ROOT_DIR / "locales"

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "pt_br")

_current_language = DEFAULT_LANGUAGE
_translations = {}


def load_language(language):
    global _current_language, _translations

    if language not in SUPPORTED_LANGUAGES:
        language = DEFAULT_LANGUAGE

    path = LOCALES_DIR / f"{language}.json"

    try:
        with path.open("r", encoding="utf-8") as file:
            translations = json.load(file)

        if not isinstance(translations, dict):
            raise ValueError("Invalid language file.")

    except (OSError, json.JSONDecodeError, ValueError):
        if language != DEFAULT_LANGUAGE:
            return load_language(DEFAULT_LANGUAGE)

        raise

    _current_language = language
    _translations = translations

    return language


def get_language():
    return _current_language


def get_available_languages():
    return list(SUPPORTED_LANGUAGES)


def translate(key, **kwargs):
    # retrieves a translated string using dot notation
    # example:
    #     translate("home.title")

    value = _translations

    for part in key.split("."):
        if not isinstance(value, dict) or part not in value:
            value = None
            break

        value = value[part]

    if not isinstance(value, str):
        value = key

    if kwargs:
        try:
            value = value.format(**kwargs)
        except (KeyError, ValueError):
            pass

    return value