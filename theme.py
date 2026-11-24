from pathlib import Path
import json
from core.localization_manager import translate


# Default palette
DEFAULT_COLORS = {
    # Backgrounds
    "BACKGROUND": "#292B36",
    "PANEL": "#393C49",
    "BUTTON": "#484C5C",
    "TEXTFIELD_BACKGROUND": "#353845",

    # Text
    "TEXT": "#E8EAF0",
    "MUTED": "#BFC2CF",

    # Accents
    "ACCENT": "#8A9FCB",
    "AVAILABLE": "#81C995",

    # Notifications
    "ERROR": "#914747",
    "ERROR_TEXT": "#FFFFFF",
    "SUCCESS": "#393C49",
    "SUCCESS_TEXT": "#FFFFFF",
    "WARNING": "#D9A441",
    "WARNING_TEXT": "#292B36",
    "DANGER": "#914747",
    "DANGER_TEXT": "#FFFFFF",
    "MISSING": "#F28B82",

    # Buttons
    "DISABLED_BUTTON": "#30323D",
    "DISABLED_TEXT": "#777B8D",

    # Borders
    "BORDER": "#484C5C",

    # Dialogs
    "DIALOG_NAME": "#FFFFFF",
    "DIALOG_TEXT": "#000000",

    # Markdown
    "CODEBLOCK_BACKGROUND": "#263653",
    "CODEBLOCK_TEXT": "#A8B9DC",
    "BLOCKQUOTE_BORDER": "#8A9FCB",
}


COLORS = DEFAULT_COLORS.copy()


def apply_theme(colors: dict):
    #update the active color palette

    global COLORS

    updated = DEFAULT_COLORS.copy()

    for name, value in colors.items():
        if name in DEFAULT_COLORS:
            updated[name] = value

    COLORS = updated


def load_theme(path):
    # load a theme profile from a JSON file

    path = Path(path)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    colors = data.get("colors", {})

    if not isinstance(colors, dict):
        raise ValueError(translate("theme.invalid_theme_color_configuration"))

    apply_theme(colors)


def __getattr__(name):
    # allow dynamic access to active theme colors

    if name in COLORS:
        return COLORS[name]

    raise AttributeError(
        translate("theme.module_theme_has_no_attribute_name", name=name)
    )