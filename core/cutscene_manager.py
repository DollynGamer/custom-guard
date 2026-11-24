import shutil
import tempfile
import zipfile
import hashlib

from pathlib import Path
from PIL import Image

from core.backup_manager import (
    get_registered_backups,
    register_backup,
)
from core.localization_manager import translate


CUTSCENES = {
    "conversation.png": {
        "label": "Conversation",
        "width": 800,
        "height": 232,
        "background": "ConversationBase.png",
    },
    "endphoto.png": {
        "label": "End Photo",
        "width": 280,
        "height": 360,
        "background": None,
    },
    "files.png": {
        "label": "Files",
        "width": 480,
        "height": 232,
        "background": "FilesBase.png",
    },
    "gameover.png": {
        "label": "Game Over",
        "width": 240,
        "height": 232,
        "background": "GameOverBase.png",
    },
    "heldfiles.png": {
        "label": "Held Files",
        "width": 585,
        "height": 232,
        "background": None,
    },
    "springtrap.png": {
        "label": "Springtrap",
        "width": 480,
        "height": 232,
        "background": "SpringtrapBase.png",
    },
}

EXTRA_CUTSCENE_TYPES = {
    "extramichael": {
        "label": "Extra Michael",
        "width": 640,
        "height": 256,
    },
    "extravanny": {
        "label": "Extra Vanny",
        "width": 640,
        "height": 256,
    },
}


def _get_cutscenes_folder(project_path):
    return Path(project_path) / "SPOILERS" / "cutscenes"


def _get_backup_path(project_path, filename):
    return Path(project_path) / f"cutscene_{filename}.bak"


def _get_registered_backup(project_path, filename):
    backup_path = _get_backup_path(project_path, filename)

    for backup in get_registered_backups(project_path):
        if backup["filename"] == backup_path.name:
            return backup["path"]

    return None


def _validate_image(source_path, expected_width, expected_height):
    source_path = Path(source_path).expanduser()

    if not source_path.is_file():
        raise FileNotFoundError(translate("common.the_selected_image_does_not_exist"))

    try:
        with Image.open(source_path) as image:
            if image.format != "PNG":
                raise ValueError(translate("common.only_png_images_are_supported"))

            width, height = image.size
            image.verify()

    except (OSError, SyntaxError) as exc:
        raise ValueError(translate("common.the_selected_image_is_invalid")) from exc

    if width != expected_width or height != expected_height:
        raise ValueError(
            translate("cutscene_manager.invalid_image_resolution_expected_expected_width", expected_width=expected_width, expected_height=expected_height, width=width, height=height)
        )

    return True


def validate_cutscene(source_path, filename):
    if filename not in CUTSCENES:
        raise ValueError(translate("cutscene_manager.unknown_cutscene_image"))

    info = CUTSCENES[filename]

    return _validate_image(
        source_path,
        info["width"],
        info["height"],
    )


def validate_extra_cutscene(source_path, extra_type):
    if extra_type not in EXTRA_CUTSCENE_TYPES:
        raise ValueError(translate("cutscene_manager.unknown_extra_image_type"))

    info = EXTRA_CUTSCENE_TYPES[extra_type]

    return _validate_image(
        source_path,
        info["width"],
        info["height"],
    )


def get_cutscene_assets(project_path):
    project_path = Path(project_path)
    folder = _get_cutscenes_folder(project_path)

    results = []

    for filename, info in CUTSCENES.items():
        path = folder / filename

        results.append({
            "filename": filename,
            "label": info["label"],
            "width": info["width"],
            "height": info["height"],
            "background": info["background"],
            "background_path": (
                project_path / "SPOILERS"
                / "Image Bases (NOT USED INGAME)"
                / info["background"]
                if info["background"]
                else None
            ),
            "path": path,
            "exists": path.is_file(),
        })

    return results


def get_cutscene_backup(project_path, filename):
    if filename not in CUTSCENES:
        return None

    return _get_registered_backup(project_path, filename)


def import_cutscene(project_path, filename, source_path):
    if filename not in CUTSCENES:
        raise ValueError(translate("cutscene_manager.unknown_cutscene_image"))

    project_path = Path(project_path).resolve()
    source_path = Path(source_path).expanduser().resolve()

    if not project_path.is_dir():
        raise ValueError(translate("common.the_project_directory_does_not_exist"))

    validate_cutscene(source_path, filename)

    destination = _get_cutscenes_folder(project_path) / filename
    destination.parent.mkdir(parents=True, exist_ok=True)

    if source_path == destination:
        return destination

    backup = _get_backup_path(project_path, filename)

    if (
        backup.exists()
        and get_cutscene_backup(project_path, filename) is None
    ):
        raise ValueError(
            translate("common.an_unmanaged_backup_already_exists_name", name=backup.name)
        )

    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        staged_image = temp_path / filename
        shutil.copy2(source_path, staged_image)

        if destination.is_file():
            staged_backup = temp_path / backup.name
            shutil.copy2(destination, staged_backup)
            shutil.copy2(staged_backup, backup)
            register_backup(project_path, backup)

        shutil.copy2(staged_image, destination)

    return destination


def restore_previous_cutscene(project_path, filename):
    if filename not in CUTSCENES:
        raise ValueError(translate("cutscene_manager.unknown_cutscene_image"))

    project_path = Path(project_path).resolve()

    destination = _get_cutscenes_folder(project_path) / filename
    backup = get_cutscene_backup(project_path, filename)

    if backup is None:
        raise ValueError(
            translate("common.no_valid_previous_version_is_available")
        )

    if not destination.is_file():
        raise FileNotFoundError(translate("common.the_current_image_does_not_exist"))

    validate_cutscene(destination, filename)
    validate_cutscene(backup, filename)

    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        current_copy = temp_path / "current.png"
        previous_copy = temp_path / "previous.png"

        shutil.copy2(destination, current_copy)
        shutil.copy2(backup, previous_copy)

        try:
            shutil.copy2(current_copy, backup)
            register_backup(project_path, backup)
            shutil.copy2(previous_copy, destination)

        except Exception:
            shutil.copy2(current_copy, destination)
            shutil.copy2(previous_copy, backup)
            register_backup(project_path, backup)
            raise

    return destination


def restore_default_cutscene(project_path, filename, template_path):
    if filename not in CUTSCENES:
        raise ValueError(translate("cutscene_manager.unknown_cutscene_image"))

    project_path = Path(project_path).resolve()
    template_path = Path(template_path).resolve()

    if not project_path.is_dir():
        raise ValueError(translate("common.the_project_directory_does_not_exist"))

    if not template_path.is_file():
        raise FileNotFoundError(translate("common.the_default_template_was_not_found"))

    archive_path = f"SPOILERS/cutscenes/{filename}"

    with zipfile.ZipFile(template_path) as archive:
        matches = [
            member
            for member in archive.namelist()
            if (
                not member.endswith("/")
                and member.replace("\\", "/").endswith(archive_path)
            )
        ]

        if len(matches) != 1:
            raise ValueError(
                translate("common.could_not_uniquely_locate_filename_in", filename=filename)
            )

        image_data = archive.read(matches[0])

    with tempfile.TemporaryDirectory() as temp:
        temporary_image = Path(temp) / filename
        temporary_image.write_bytes(image_data)

        return import_cutscene(
            project_path,
            filename,
            temporary_image,
        )


def get_extra_cutscene_assets(project_path):
    folder = _get_cutscenes_folder(project_path)

    results = []

    for extra_type, info in EXTRA_CUTSCENE_TYPES.items():
        for path in sorted(folder.glob(f"{extra_type}_*.png")):
            if not path.is_file():
                continue

            results.append({
                "filename": path.name,
                "label": info["label"],
                "type": extra_type,
                "width": info["width"],
                "height": info["height"],
                "path": path,
                "exists": True,
            })

    return results


def _get_next_extra_filename(project_path, extra_type):
    if extra_type not in EXTRA_CUTSCENE_TYPES:
        raise ValueError(translate("cutscene_manager.unknown_extra_image_type"))

    folder = _get_cutscenes_folder(project_path)
    folder.mkdir(parents=True, exist_ok=True)

    index = 1

    while True:
        filename = f"{extra_type}_{index:02d}.png"

        if not (folder / filename).exists():
            return filename

        index += 1


def add_extra_cutscene(project_path, extra_type, source_path):
    project_path = Path(project_path).resolve()
    source_path = Path(source_path).expanduser().resolve()

    if not project_path.is_dir():
        raise ValueError(translate("common.the_project_directory_does_not_exist"))

    validate_extra_cutscene(source_path, extra_type)

    filename = _get_next_extra_filename(project_path, extra_type)
    destination = _get_cutscenes_folder(project_path) / filename

    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as temp:
        staged_image = Path(temp) / filename
        shutil.copy2(source_path, staged_image)
        shutil.copy2(staged_image, destination)

    return destination


def import_extra_cutscene(project_path, filename, source_path):
    def get_hash(path):
        return hashlib.sha256(
            Path(path).read_bytes()
        ).hexdigest()

    project_path = Path(project_path).resolve()
    source_path = Path(source_path).expanduser().resolve()

    extra_type = next(
        (
            item_type
            for item_type in EXTRA_CUTSCENE_TYPES
            if filename.startswith(f"{item_type}_")
            and filename.endswith(".png")
        ),
        None,
    )

    if extra_type is None:
        raise ValueError(translate("cutscene_manager.unknown_extra_image"))

    folder = _get_cutscenes_folder(project_path)
    destination = folder / filename

    if not destination.is_file():
        raise FileNotFoundError(translate("cutscene_manager.the_extra_image_does_not_exist"))

    validate_extra_cutscene(source_path, extra_type)

    if source_path == destination:
        return destination

    backup = _get_backup_path(project_path, filename)

    if (
        backup.exists()
        and _get_registered_backup(project_path, filename) is None
    ):
        raise ValueError(
            translate("common.an_unmanaged_backup_already_exists_name", name=backup.name)
        )

    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        staged_image = temp_path / filename
        shutil.copy2(source_path, staged_image)

        staged_backup = temp_path / backup.name
        shutil.copy2(destination, staged_backup)
        shutil.copy2(staged_backup, backup)

        register_backup(project_path, backup)
        shutil.copy2(staged_image, destination)

    return destination


def get_extra_cutscene_backup(project_path, filename):
    extra_type = next(
        (
            item_type
            for item_type in EXTRA_CUTSCENE_TYPES
            if filename.startswith(f"{item_type}_")
            and filename.endswith(".png")
        ),
        None,
    )

    if extra_type is None:
        return None

    return _get_registered_backup(project_path, filename)


def restore_previous_extra_cutscene(project_path, filename):
    project_path = Path(project_path).resolve()

    backup = get_extra_cutscene_backup(project_path, filename)

    if backup is None:
        raise ValueError(
            translate("common.no_valid_previous_version_is_available")
        )

    destination = _get_cutscenes_folder(project_path) / filename

    if not destination.is_file():
        raise FileNotFoundError(translate("cutscene_manager.the_extra_image_does_not_exist"))

    extra_type = next(
        item_type
        for item_type in EXTRA_CUTSCENE_TYPES
        if filename.startswith(f"{item_type}_")
    )

    validate_extra_cutscene(destination, extra_type)
    validate_extra_cutscene(backup, extra_type)

    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        current_copy = temp_path / "current.png"
        previous_copy = temp_path / "previous.png"

        shutil.copy2(destination, current_copy)
        shutil.copy2(backup, previous_copy)

        try:
            shutil.copy2(current_copy, backup)
            register_backup(project_path, backup)
            shutil.copy2(previous_copy, destination)

        except Exception:
            shutil.copy2(current_copy, destination)
            shutil.copy2(previous_copy, backup)
            register_backup(project_path, backup)
            raise

    return destination


def remove_extra_cutscene(project_path, filename):
    project_path = Path(project_path).resolve()

    extra_type = next(
        (
            item_type
            for item_type in EXTRA_CUTSCENE_TYPES
            if filename.startswith(f"{item_type}_")
            and filename.endswith(".png")
        ),
        None,
    )

    if extra_type is None:
        raise ValueError(translate("cutscene_manager.unknown_extra_image"))

    destination = _get_cutscenes_folder(project_path) / filename

    if not destination.is_file():
        raise FileNotFoundError(translate("cutscene_manager.the_extra_image_does_not_exist"))

    destination.unlink()

    backup = _get_backup_path(project_path, filename)

    if backup.is_file():
        backup.unlink()

    return destination