import json

from pathlib import Path
from core.localization_manager import translate


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SETTINGS_FILE = DATA_DIR / "app_settings.json"

DEFAULT_SETTINGS = {
    "language": "en",
    "theme": "Dark",
    "fullscreen": False,
    "spoiler_warning_accepted": False,
}


def ensure_settings_file():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not SETTINGS_FILE.exists():
        save_app_settings(DEFAULT_SETTINGS)


def load_app_settings():
    ensure_settings_file()

    try:
        with SETTINGS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError(translate("app_settings_manager.invalid_settings_file"))

    except (OSError, json.JSONDecodeError, ValueError):
        data = {}

    settings = DEFAULT_SETTINGS.copy()

    if data.get("language") in ("en", "pt_br"):
        settings["language"] = data["language"]

    if isinstance(data.get("theme"), str) and data["theme"].strip():
        settings["theme"] = data["theme"]

    if isinstance(data.get("fullscreen"), bool):
        settings["fullscreen"] = data["fullscreen"]

    if isinstance(data.get("spoiler_warning_accepted"), bool):
        settings["spoiler_warning_accepted"] = data["spoiler_warning_accepted"]

    return settings


def save_app_settings(settings):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    data = DEFAULT_SETTINGS.copy()
    data.update(settings)

    with SETTINGS_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    return data


def update_app_setting(name, value):
    if name not in DEFAULT_SETTINGS:
        raise ValueError(translate("app_settings_manager.unknown_application_setting_name", name=name))

    settings = load_app_settings()
    settings[name] = value

    return save_app_settings(settings)