import json

from pathlib import Path
from core.localization_manager import translate
from core.paths import DATA_DIR, APP_SETTINGS_FILE

SETTINGS_FILE = APP_SETTINGS_FILE

DEFAULT_MUSIC_SHORTCUTS = {
    "previous_track": "F1",
    "toggle_play": "F2",
    "next_track": "F3",
}

DEFAULT_SETTINGS = {
    "language": "en",
    "theme": "Dark",
    "fullscreen": False,
    "spoiler_warning_accepted": False,
    "music_shortcuts": DEFAULT_MUSIC_SHORTCUTS.copy(),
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
    settings["music_shortcuts"] = DEFAULT_MUSIC_SHORTCUTS.copy()

    if data.get("language") in ("en", "pt_br"):
        settings["language"] = data["language"]

    if isinstance(data.get("theme"), str) and data["theme"].strip():
        settings["theme"] = data["theme"]

    if isinstance(data.get("fullscreen"), bool):
        settings["fullscreen"] = data["fullscreen"]

    if isinstance(data.get("spoiler_warning_accepted"), bool):
        settings["spoiler_warning_accepted"] = data["spoiler_warning_accepted"]

    # music shortcuts
    saved_shortcuts = data.get("music_shortcuts")

    if isinstance(saved_shortcuts, dict):
        for action in DEFAULT_MUSIC_SHORTCUTS:
            shortcut = saved_shortcuts.get(action)

            if shortcut is None and action in saved_shortcuts:
                settings["music_shortcuts"][action] = None

            elif isinstance(shortcut, str) and shortcut.strip():
                settings["music_shortcuts"][action] = shortcut.strip().upper()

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