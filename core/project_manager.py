
import json
import re
import shutil
import tempfile
import zipfile

from datetime import datetime
from pathlib import Path
from core.localization_manager import translate


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
TEMPLATE_PATH = BASE_DIR / "assets" / "templates" / "grike_template.zip"
RECENTS_PATH = DATA_DIR / "recent_projects.json"

# core files required to identify a custom night guard
REQUIRED_FILES = (
    "extras_info.txt",
    "opening_dialogue.txt",
    "icon.png",
    "portrait.png",
    "outside.png",
    "silhouette.png",
    "reflection.png",
    "minigame.png",
    "selection.png",
)

# optional resources supported by the game
OPTIONAL_FILES = (
    "mask.png",
)

PROJECT_DIRECTORIES = (
    "dialogue",
    "songs",
    "voicelines",
)


def prepare_environment():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not RECENTS_PATH.exists():
        RECENTS_PATH.write_text(
            "[]",
            encoding="utf-8"
        )


def validate_project(path):
    path = Path(path)

    if not path.is_dir():
        return False

    return all(
        (path / filename).is_file()
        for filename in REQUIRED_FILES
    )


def get_recent_projects():
    prepare_environment()

    try:
        projects = json.loads(
            RECENTS_PATH.read_text(encoding="utf-8")
        )
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(projects, list):
        return []

    valid_projects = []

    for project in projects:
        if not isinstance(project, dict):
            continue

        path = Path(project.get("path", ""))

        if validate_project(path):
            valid_projects.append(project)

    return valid_projects


def save_recent_project(path):
    path = Path(path).resolve()

    projects = get_recent_projects()

    # avoid duplicating the same project in the history
    projects = [
        p for p in projects
        if p["path"] != str(path)
    ]

    projects.insert(0, {
        "name": path.name,
        "path": str(path),
        "last_opened": datetime.now().isoformat()
    })

    RECENTS_PATH.write_text(
        json.dumps(
            projects[:30],
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


def create_project(name, destination):
    name = name.strip()

    if not name:
        raise ValueError(translate("project_manager.enter_the_night_guard_s_name"))

    if name in (".", "..") or re.search(r'[<>:"/\\|?*\x00-\x1f]', name):
        raise ValueError(translate("project_manager.the_name_contains_invalid_characters"))

    if name.endswith((".", " ")):
        raise ValueError(translate("project_manager.the_name_cannot_end_with_a"))

    if not TEMPLATE_PATH.is_file():
        raise FileNotFoundError(
            translate("project_manager.the_official_template_was_not_found")
        )

    destination = Path(destination).expanduser().resolve()

    if not destination.is_dir():
        raise ValueError(translate("project_manager.the_destination_folder_does_not_exist"))

    project_path = destination / name

    if project_path.exists():
        raise FileExistsError(
            translate("project_manager.a_folder_with_this_name_already")
        )

    # extract to a temporary folder before creating the project
    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        with zipfile.ZipFile(TEMPLATE_PATH) as archive:
            for member in archive.infolist():
                member_path = Path(member.filename)

                # Reject unsafe archive paths.
                if (
                    member_path.is_absolute()
                    or ".." in member_path.parts
                    or "\\" in member.filename
                    or member.filename.startswith("/")
                    or ":" in member.filename
                ):
                    raise ValueError(
                        translate("project_manager.the_template_contains_an_unsafe_file")
                    )

                # Reject symbolic links and special files.
                file_type = (member.external_attr >> 16) & 0o170000

                if file_type not in (0, 0o040000, 0o100000):
                    raise ValueError(
                        translate("project_manager.the_template_contains_an_unsupported_file")
                    )

            archive.extractall(temp_path)

        # Locate the actual template root.
        candidates = [
            temp_path,
            *[
                folder
                for folder in temp_path.iterdir()
                if folder.is_dir()
            ],
        ]

        source = next(
            (
                folder
                for folder in candidates
                if validate_project(folder)
            ),
            None,
        )

        if source is None:
            raise ValueError(
                translate("project_manager.a_valid_custom_night_guard_template")
            )

        shutil.copytree(source, project_path)

    save_recent_project(project_path)

    return project_path


def import_project(path):
    path = Path(path).expanduser().resolve()

    if not validate_project(path):
        raise ValueError(
            translate("project_manager.this_folder_does_not_appear_to")
        )

    # importing does not copy or modify the original files
    save_recent_project(path)

    return path
