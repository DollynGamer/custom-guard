import shutil
import zipfile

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
                "Available"
                if file_path.is_file()
                else "Missing"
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

    raise ValueError(f"Unknown image asset: {filename}")


def validate_image(source_path, definition):
    # validate image format and dimensions

    source_path = Path(source_path).expanduser()

    if not source_path.is_file():
        raise FileNotFoundError("The selected image does not exist.")

    try:
        with Image.open(source_path) as image:
            if image.format != "PNG":
                raise ValueError("Only PNG images are supported.")

            width, height = image.size
            image.verify()

    except (OSError, SyntaxError) as exc:
        raise ValueError("The selected image is invalid.") from exc

    if definition.width is not None and width != definition.width:
        raise ValueError(
            f"Invalid width. Expected {definition.width}px, got {width}px."
        )

    if definition.height is not None and height != definition.height:
        raise ValueError(
            f"Invalid height. Expected {definition.height}px, got {height}px."
        )

    return True


def import_image(project_path, filename, source_path):
    # import a validated image into an existing guard project

    definition = get_asset_definition(filename)

    project_path = Path(project_path).resolve()
    source_path = Path(source_path).expanduser().resolve()

    if not project_path.is_dir():
        raise ValueError("The project directory does not exist.")

    validate_image(source_path, definition)

    destination = project_path / filename

    if source_path == destination:
        return destination

    # preserve the previous image before replacing it
    backup = project_path / f"{filename}.bak"

    if destination.is_file():
        shutil.copy2(destination, backup)

    shutil.copy2(source_path, destination)

    return destination


def restore_default(project_path, filename, template_path):
    # restore an image from the original guard template

    definition = get_asset_definition(filename)

    project_path = Path(project_path).resolve()
    template_path = Path(template_path).resolve()

    if not project_path.is_dir():
        raise ValueError("The project directory does not exist.")

    if not template_path.is_file():
        raise FileNotFoundError("The default template was not found.")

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
                f"Could not uniquely locate {filename} in the template."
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
