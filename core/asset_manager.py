import shutil
import zipfile
import tempfile

from core.backup_manager import (get_asset_backup, register_backup)
from core.localization_manager import translate
from PIL import Image
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AssetDefinition:
    filename: str
    label: str
    required: bool
    width: int | None = None
    height: int | None = None


# asset specifications from the official guard documentation
IMAGE_ASSETS = (
    AssetDefinition("icon.png", "Guard Icon", True, 48, 48),
    AssetDefinition("portrait.png", "Guard Portrait", True),
    AssetDefinition("outside.png", "Outside Portrait", True, 640, 256),
    AssetDefinition("silhouette.png", "Silhouette", True, 96, 128),
    AssetDefinition("reflection.png", "Monitor Reflection", True, 1280, 360),
    AssetDefinition("minigame.png", "Minigame Sprites", True, 64, 16),
    AssetDefinition("selection.png", "Selection", True, 960, 360),
    AssetDefinition("mask.png", "Mask Interior", False, 1280, 480),
)


def get_image_assets(project_path):
    # return information about the project image assets

    project_path = Path(project_path)
    results = []

    for asset in IMAGE_ASSETS:
        file_path = project_path / asset.filename

        results.append({
            "definition": asset,
            "path": file_path,
            "exists": file_path.is_file(),
            "status": (
                translate("common.available")
                if file_path.is_file()
                else translate("common.missing")
            ),
        })

    return results


def get_missing_assets(project_path):
    # return missing required image assets

    return [
        asset
        for asset in get_image_assets(project_path)
        if (
            asset["definition"].required
            and not asset["exists"]
        )
    ]


def get_asset_definition(filename):
    # find an image asset by its filename

    for asset in IMAGE_ASSETS:
        if asset.filename == filename:
            return asset

    raise ValueError(translate("asset_manager.unknown_image_asset_filename", filename=filename))


def validate_image(source_path, definition):
    # validate image format and dimensions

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

    if definition.width is not None and width != definition.width:
        raise ValueError(
            translate("asset_manager.invalid_width_expected_width_px_got", width=definition.width, width_2=width)
        )

    if definition.height is not None and height != definition.height:
        raise ValueError(
            translate("asset_manager.invalid_height_expected_height_px_got", height=definition.height, height_2=height)
        )

    return True


def import_image(project_path, filename, source_path):
    # import a validated image and preserve the previous version

    definition = get_asset_definition(filename)

    project_path = Path(project_path).resolve()
    source_path = Path(source_path).expanduser().resolve()

    if not project_path.is_dir():
        raise ValueError(translate("common.the_project_directory_does_not_exist"))

    validate_image(source_path, definition)

    destination = project_path / filename

    if source_path == destination:
        return destination

    backup = project_path / f"{filename}.bak"

    # never overwrite an unknown or modified backup
    if backup.exists() and get_asset_backup(project_path, filename) is None:
        raise ValueError(
            translate("asset_manager.an_unmanaged_backup_already_exists_name", name=backup.name)
        )

    # stage the new image before modifying the project
    with tempfile.TemporaryDirectory() as temp:
        staged_image = Path(temp) / filename
        shutil.copy2(source_path, staged_image)

        if destination.is_file():
            staged_backup = Path(temp) / backup.name
            shutil.copy2(destination, staged_backup)

            shutil.copy2(staged_backup, backup)

            # record the backup before replacing the current image
            register_backup(project_path, backup)

        shutil.copy2(staged_image, destination)

    return destination


def restore_default(project_path, filename, template_path):
    # restore an image from the original guard template

    definition = get_asset_definition(filename)

    project_path = Path(project_path).resolve()
    template_path = Path(template_path).resolve()

    if not project_path.is_dir():
        raise ValueError(translate("common.the_project_directory_does_not_exist"))

    if not template_path.is_file():
        raise FileNotFoundError(translate("common.the_default_template_was_not_found"))

    with zipfile.ZipFile(template_path) as archive:
        matches = [
            member
            for member in archive.infolist()
            if (
                not member.is_dir()
                and Path(member.filename).name == filename
                and "__MACOSX" not in Path(member.filename).parts
            )
        ]

        if len(matches) != 1:
            raise ValueError(
                translate("common.could_not_uniquely_locate_filename_in", filename=filename)
            )

        # read the file without extracting the whole archive
        image_data = archive.read(matches[0])

    import tempfile

    with tempfile.TemporaryDirectory() as temp:
        temporary_image = Path(temp) / filename
        temporary_image.write_bytes(image_data)

        return import_image(
            project_path,
            definition.filename,
            temporary_image,
        )


def restore_previous(project_path, filename):
    # swap the current image with its previous registered version
    # the operation preserves the current image as the new backup
    # allowing the user to reverse the restoration

    definition = get_asset_definition(filename)

    project_path = Path(project_path).resolve()

    if not project_path.is_dir():
        raise ValueError(translate("common.the_project_directory_does_not_exist"))

    destination = project_path / definition.filename

    backup = get_asset_backup(
        project_path,
        definition.filename,
    )

    if backup is None:
        raise ValueError(
            translate("common.no_valid_previous_version_is_available")
        )

    if not destination.is_file():
        raise FileNotFoundError(
            translate("common.the_current_image_does_not_exist")
        )

    # validate both versions before attempting the swap
    validate_image(destination, definition)
    validate_image(backup, definition)

    with tempfile.TemporaryDirectory() as temp:
        temp_path = Path(temp)

        current_copy = temp_path / "current.png"
        previous_copy = temp_path / "previous.png"

        shutil.copy2(destination, current_copy)
        shutil.copy2(backup, previous_copy)

        # keep a recovery copy of the original backup in case the file operation fails
        try:
            shutil.copy2(current_copy, backup)
            register_backup(project_path, backup)

            shutil.copy2(previous_copy, destination)

        except Exception:
            # attempt to restore the original image and backup
            shutil.copy2(current_copy, destination)
            shutil.copy2(previous_copy, backup)
            register_backup(project_path, backup)
            raise

    return destination