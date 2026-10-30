import os
import shutil
import tempfile
import zipfile

from pathlib import Path
from core.backup_manager import get_registered_backups


INTERNAL_FOLDER = ".ultraCG"


def _prepare_export(project_path, destination):
    # validate the project and export destination

    project_path = Path(project_path).expanduser().resolve()
    destination = Path(destination).expanduser().resolve()

    if not project_path.is_dir():
        raise ValueError("The project directory does not exist.")

    if destination == project_path:
        raise ValueError(
            "The export destination cannot be the project itself."
        )

    if project_path in destination.parents:
        raise ValueError(
            "The export destination cannot be inside the project."
        )

    if destination in project_path.parents:
        raise ValueError(
            "The export destination cannot contain the source project."
        )

    if destination.exists():
        raise FileExistsError(
            f"The export destination already exists: {destination.name}"
        )

    if not destination.parent.is_dir():
        raise FileNotFoundError(
            "The destination's parent directory does not exist."
        )

    return project_path, destination


def _get_excluded_backups(project_path):
    # identify verified backups managed by the application

    return {
        backup["filename"]
        for backup in get_registered_backups(project_path)
    }


def _collect_export_files(project_path):
    # collect project files without following symbolic links
    # only internal editor metadata and verified managed backups are excluded

    excluded_backups = _get_excluded_backups(project_path)
    files = []

    for root, directories, filenames in os.walk(
        project_path,
        followlinks=False,
    ):
        root = Path(root)

        # skip the editor internal metadata folder
        directories[:] = [
            directory
            for directory in directories
            if directory != INTERNAL_FOLDER
        ]

        # do not follow or export symbolic links
        for directory in directories:
            if (root / directory).is_symlink():
                raise ValueError(
                    "Symbolic-link directories cannot be exported."
                )

        for filename in filenames:
            source = root / filename

            if source.is_symlink():
                raise ValueError(
                    "Symbolic-link files cannot be exported."
                )

            relative_path = source.relative_to(project_path)

            # managed image backups are stored at project root
            if (
                root == project_path
                and filename in excluded_backups
            ):
                continue

            if not source.is_file():
                raise ValueError(
                    f"Unsupported project entry: {relative_path}"
                )

            files.append((source, relative_path))

    return files


def export_as_folder(project_path, destination):
    # create a clean project copy in a new folder

    project_path, destination = _prepare_export(
        project_path,
        destination,
    )

    files = _collect_export_files(project_path)

    # stage the export before publishing its final directory
    with tempfile.TemporaryDirectory(
        dir=destination.parent,
        prefix=".ultraCG-export-",
    ) as temporary:
        staged_folder = Path(temporary) / destination.name
        staged_folder.mkdir()

        for source, relative_path in files:
            target = staged_folder / relative_path

            target.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            shutil.copy2(source, target)

        # avoid overwriting an existing destination
        if destination.exists():
            raise FileExistsError(
                "The export destination already exists."
            )

        staged_folder.rename(destination)

    return destination


def export_as_zip(project_path, destination):
    # create a clean ZIP archive of the project

    project_path, destination = _prepare_export(
        project_path,
        destination,
    )

    if destination.suffix.lower() != ".zip":
        raise ValueError(
            "The ZIP export destination must end with .zip."
        )

    files = _collect_export_files(project_path)

    # build the archive in a temporary location first
    with tempfile.TemporaryDirectory(
        dir=destination.parent,
        prefix=".ultraCG-export-",
    ) as temporary:
        staged_zip = Path(temporary) / destination.name

        with zipfile.ZipFile(
            staged_zip,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=6,
        ) as archive:
            for source, relative_path in files:
                archive.write(
                    source,
                    arcname=relative_path.as_posix(),
                )

        if destination.exists():
            raise FileExistsError(
                "The export destination already exists."
            )

        # exclusive creation prevents overwriting an existing ZIP
        created = False

        try:
            with open(destination, "xb") as output:
                created = True

                with open(staged_zip, "rb") as staged:
                    shutil.copyfileobj(staged, output)

        except Exception:
            if created:
                destination.unlink(missing_ok=True)
            raise

    return destination