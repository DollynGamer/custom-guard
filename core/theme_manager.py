import json
import re

from pathlib import Path

import theme


ROOT_DIR = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT_DIR / "themes"
CUSTOM_THEMES_DIR = THEMES_DIR / "custom"

THEME_FILES = {
    "Dark": THEMES_DIR / "dark.json",
    "White": THEMES_DIR / "white.json",
}

COLOR_NAMES = tuple(theme.DEFAULT_COLORS.keys())


def ensure_theme_folders():
    CUSTOM_THEMES_DIR.mkdir(parents=True, exist_ok=True)


def validate_theme_name(name):
    if not isinstance(name, str):
        raise ValueError("Invalid theme name.")

    name = name.strip()

    if not name:
        raise ValueError("Theme name cannot be empty.")

    if name.lower() in {"dark", "white"}:
        raise ValueError("Built-in theme names are reserved.")

    if not re.fullmatch(r"[A-Za-z0-9 _-]+", name):
        raise ValueError("Theme name contains invalid characters.")

    return name


def validate_colors(colors):
    if not isinstance(colors, dict):
        raise ValueError("Invalid theme configuration.")

    validated = {}

    for name, value in colors.items():
        if name not in COLOR_NAMES:
            continue

        if not isinstance(value, str):
            raise ValueError(f"Invalid color value: {name}")

        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            raise ValueError(f"Invalid color format: {name}")

        validated[name] = value.upper()

    if not validated:
        raise ValueError("The theme contains no valid colors.")

    return validated


def get_theme_path(name):
    for custom in list_custom_themes():
        if custom["name"].lower() == name.lower():
            return custom["path"]

    return None


def load_theme_file(path):
    path = Path(path)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Invalid theme file.")

    colors = validate_colors(data.get("colors", {}))

    return {
        "name": str(data.get("name", path.stem)),
        "colors": {
            **theme.DEFAULT_COLORS,
            **colors,
        },
    }


def apply_theme_file(path):
    data = load_theme_file(path)
    theme.apply_theme(data["colors"])
    return data


def save_custom_theme(name, colors):
    ensure_theme_folders()

    name = validate_theme_name(name)
    validated = validate_colors(colors)

    filename = re.sub(r"\s+", "_", name.lower())
    path = CUSTOM_THEMES_DIR / f"{filename}.json"

    if path.exists():
        raise FileExistsError(
            "A theme with this filename already exists."
        )

    data = {
        "name": name,
        "colors": {
            **theme.DEFAULT_COLORS,
            **validated,
        },
    }

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    return path


def update_custom_theme(path, name, colors):
    path = Path(path).resolve()

    ensure_theme_folders()

    if path.parent != CUSTOM_THEMES_DIR.resolve():
        raise ValueError("Only custom themes can be edited.")

    if not path.is_file() or path.suffix.lower() != ".json":
        raise FileNotFoundError("Custom theme not found.")

    name = validate_theme_name(name)
    validated = validate_colors(colors)

    filename = re.sub(r"\s+", "_", name.lower())
    new_path = CUSTOM_THEMES_DIR / f"{filename}.json"

    if new_path.resolve() != path and new_path.exists():
        raise FileExistsError("A theme with this name already exists.")

    data = {
        "name": name,
        "colors": {
            **theme.DEFAULT_COLORS,
            **validated,
        },
    }

    with new_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    if new_path != path:
        path.unlink()

    return new_path


def delete_custom_theme(path):
    path = Path(path).resolve()

    if path.parent != CUSTOM_THEMES_DIR.resolve():
        raise ValueError("Only custom themes can be deleted.")

    if not path.is_file() or path.suffix.lower() != ".json":
        raise FileNotFoundError("Custom theme not found.")

    path.unlink()


def list_custom_themes():
    ensure_theme_folders()

    themes = []

    for path in sorted(CUSTOM_THEMES_DIR.glob("*.json")):
        try:
            data = load_theme_file(path)

            themes.append({
                "name": data["name"],
                "path": path,
                "colors": data["colors"],
            })

        except (OSError, ValueError, json.JSONDecodeError):
            continue

    return themes


def export_theme(path, destination):
    data = load_theme_file(path)

    destination = Path(destination)

    with destination.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    return destination


def import_theme(source, name=None):
    data = load_theme_file(source)

    import_name = name or data["name"]

    return save_custom_theme(
        import_name,
        data["colors"],
    )