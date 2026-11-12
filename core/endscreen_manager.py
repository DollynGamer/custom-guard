
import shutil
import tempfile
import zipfile

from pathlib import Path
from PIL import Image

from core.backup_manager import (
    get_registered_backups,
    register_backup,
)


ENDSCREENS = {
    "evil.png": {
        "label": "Evil Ending",
        "background": "EndscreenBase_Evil.png",
    },
    "good.png": {
        "label": "Good Ending",
        "background": "EndscreenBase_Good.png",
    },
    "money.png": {
        "label": "Money Ending",
        "background": "EndscreenBase_Money.png",
    },
    "slacker.png": {
        "label": "Slacker Ending",
        "background": "EndscreenBase_Slacker.png",
    },
}


def get_endscreen_assets(project_path):
    project_path = Path(project_path)

    results = []

    for filename, info in ENDSCREENS.items():
        path = (
            project_path
            / "SPOILERS"
            / "endscreens"
            / filename
        )

        results.append({
            "filename": filename,
            "label": info["label"],
            "background": info["background"],
            "path": path,
            "exists": path.is_file(),
        })

    return results


def validate_endscreen(source_path):
    source_path = Path(source_path).expanduser()

    if not source_path.is_file():
        raise FileNotFoundError(
            "The selected image does not exist."
        )

    try:
        with Image.open(source_path) as image:
            if image.format != "PNG":
                raise ValueError(
                    "Only PNG images are supported."
                )

            width, height = image.size
            image.verify()

    except (OSError, SyntaxError) as exc:
        raise ValueError(
            "The selected image is invalid."
        ) from exc

    if width != 640 or height != 360:
        raise ValueError(
            "Invalid image resolution. "
            f"Expected 640 x 360px, got {width} x {height}px."
        )

    return True


def _get_backup_path(project_path, filename):
    return (
        Path(project_path)
        / f"endscreen_{filename}.bak"
    )


def get_endscreen_backup(project_path, filename):
    backup_path = _get_backup_path(
        project_path,
        filename,
    )

    for backup in get_registered_backups(project_path):
        if backup["filename"] == backup_path.name:
            return backup["path"]

    return None


def import_endscreen(project_path, filename, source_path):
    if filename not in ENDSCREENS:
        raise ValueError("Unknown End Screen.")

    project_path = Path(project_path).resolve()
    source_path = Path(source_path).expanduser().resolve()

    if not project_path.is_dir():
        raise ValueError("The project directory does not exist.")

    validate_endscreen(source_path)

    destination = (
        project_path
        / "SPOILERS"
        / "endscreens"
        / filename
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if source_path == destination:
        return destination

    backup = _get_backup_path(
        project_path,
        filename,
    )

    if (
        backup.exists()
        and get_endscreen_backup(project_path, filename) is None
    ):
        raise ValueError(
            f"An unmanaged backup already exists: {backup.name}."
        )

    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        staged_image = temp_path / filename
        shutil.copy2(source_path, staged_image)

        if destination.is_file():
            staged_backup = temp_path / backup.name
            shutil.copy2(destination, staged_backup)
            shutil.copy2(staged_backup, backup)

            register_backup(
                project_path,
                backup,
            )

        shutil.copy2(
            staged_image,
            destination,
        )

    return destination


def restore_previous_endscreen(project_path, filename):
    if filename not in ENDSCREENS:
        raise ValueError("Unknown End Screen.")

    project_path = Path(project_path).resolve()

    destination = (
        project_path
        / "SPOILERS"
        / "endscreens"
        / filename
    )

    backup = get_endscreen_backup(
        project_path,
        filename,
    )

    if backup is None:
        raise ValueError(
            "No valid previous version is available for this image."
        )

    if not destination.is_file():
        raise FileNotFoundError(
            "The current image does not exist."
        )

    validate_endscreen(destination)
    validate_endscreen(backup)

    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        current_copy = temp_path / "current.png"
        previous_copy = temp_path / "previous.png"

        shutil.copy2(destination, current_copy)
        shutil.copy2(backup, previous_copy)

        try:
            shutil.copy2(current_copy, backup)

            register_backup(
                project_path,
                backup,
            )

            shutil.copy2(previous_copy, destination)

        except Exception:
            shutil.copy2(current_copy, destination)
            shutil.copy2(previous_copy, backup)

            register_backup(
                project_path,
                backup,
            )

            raise

    return destination


def restore_default_endscreen(
    project_path,
    filename,
    template_path,
):
    if filename not in ENDSCREENS:
        raise ValueError("Unknown End Screen.")

    project_path = Path(project_path).resolve()
    template_path = Path(template_path).resolve()

    if not project_path.is_dir():
        raise ValueError("The project directory does not exist.")

    if not template_path.is_file():
        raise FileNotFoundError(
            "The default template was not found."
        )

    archive_path = (
        f"SPOILERS/endscreens/{filename}"
    )

    with zipfile.ZipFile(template_path) as archive:
        matches = [
            member
            for member in archive.namelist()
            if (
                not member.endswith("/")
                and member.replace("\\", "/").endswith(
                    archive_path
                )
            )
        ]

        if len(matches) != 1:
            raise ValueError(
                f"Could not uniquely locate {filename} in the template."
            )

        image_data = archive.read(matches[0])

    with tempfile.TemporaryDirectory() as temp:
        temporary_image = Path(temp) / filename
        temporary_image.write_bytes(image_data)

        return import_endscreen(
            project_path,
            filename,
            temporary_image,
        )