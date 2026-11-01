from pathlib import Path
import re


def get_project_name(project_path):
    # return the project folder name

    return Path(project_path).resolve().name


def get_guard_name(project_path):
    # return the guard name without parenthetical suffixes

    project_name = get_project_name(project_path)

    return re.sub(
        r"\s*\([^)]*\)",
        "",
        project_name,
    ).strip()


def get_guard_icon_path(project_path):
    # return the project guard icon, if available

    icon_path = Path(project_path).resolve() / "icon.png"

    if icon_path.is_file():
        return icon_path

    return None