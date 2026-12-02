
import os
import shutil
import tempfile
import zipfile

from pathlib import Path
from core.backup_manager import get_registered_backups
from core.localization_manager import translate


INTERNAL_FOLDER = ".ultraCG"
CUSTOM_README_PATH = Path(INTERNAL_FOLDER) / "custom_readme.txt"

DEFAULT_CUSTOM_README = """WHERE TO PUT THIS FOLDER:

Look for "users/(your name)/AppData/Local/Frickbears3/addons".
If there's not already a folder titled "addons" in the Frickbears3 folder,
create one and put this character's folder inside it. The title of the custom character's
folder is what's used for their name ingame, so, do not change the original name of this folder!
"""


def _prepare_export(project_path, destination, allow_existing_empty_file=False):
    project_path = Path(project_path).expanduser().resolve()
    destination = Path(destination).expanduser().resolve()

    if not project_path.is_dir():
        raise ValueError(translate("common.the_project_directory_does_not_exist"))

    if destination == project_path:
        raise ValueError(
            translate("export_manager.the_export_destination_cannot_be_the")
        )

    if project_path in destination.parents:
        raise ValueError(
            translate("export_manager.the_export_destination_cannot_be_inside")
        )

    if destination in project_path.parents:
        raise ValueError(
            translate("export_manager.the_export_destination_cannot_contain_the")
        )

    if destination.exists():
        if (
            not allow_existing_empty_file
            or not destination.is_file()
            or destination.stat().st_size != 0
        ):
            raise FileExistsError(
                translate("export_manager.the_export_destination_already_exists_name", name=destination.name)
            )

    if not destination.parent.is_dir():
        raise FileNotFoundError(
            translate("export_manager.the_destination_s_parent_directory_does")
        )

    return project_path, destination


def get_custom_readme(project_path):
    path = Path(project_path) / CUSTOM_README_PATH

    if path.is_file():
        return path.read_text(encoding="utf-8")

    return DEFAULT_CUSTOM_README


def save_custom_readme(project_path, content):
    path = Path(project_path) / CUSTOM_README_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _get_excluded_backups(project_path):
    return {
        backup["filename"]
        for backup in get_registered_backups(project_path)
    }


def _is_clean_excluded(relative_path):
    parts = relative_path.parts

    if relative_path == Path("README.txt"):
        return True

    if relative_path == Path("README_ForParameters.txt"):
        return True

    if relative_path == Path("SPOILERS") / "SPOILER_README.txt":
        return True

    if (
        len(parts) >= 2
        and parts[0] == "SPOILERS"
        and parts[1] == "Image Bases (NOT USED INGAME)"
    ):
        return True

    return False


def _collect_export_files(
    project_path,
    clean=False,
    remove_extra_sprites=False,
    include_custom_readme=False,
    remove_voicelines=False,
    remove_songs=False,
):
    excluded_backups = _get_excluded_backups(project_path)
    files = []

    for root, directories, filenames in os.walk(
        project_path,
        followlinks=False,
    ):
        root = Path(root)

        directories[:] = [
            directory
            for directory in directories
            if directory != INTERNAL_FOLDER
        ]

        if root == project_path:
            excluded_directories = set()

            if remove_voicelines:
                excluded_directories.add("voicelines")

            if remove_songs:
                excluded_directories.add("songs")

            directories[:] = [
                directory
                for directory in directories
                if directory not in excluded_directories
            ]

        if clean:
            directories[:] = [
                directory
                for directory in directories
                if not (
                    root.relative_to(project_path) == Path("SPOILERS")
                    and directory == "Image Bases (NOT USED INGAME)"
                )
            ]

        for directory in directories:
            if (root / directory).is_symlink():
                raise ValueError(
                    translate("export_manager.symbolic_link_directories_cannot_be_exported")
                )

        for filename in filenames:
            source = root / filename

            if source.is_symlink():
                raise ValueError(
                    translate("export_manager.symbolic_link_files_cannot_be_exported")
                )

            relative_path = source.relative_to(project_path)

            if (
                root == project_path
                and filename in excluded_backups
            ):
                continue

            if clean and _is_clean_excluded(relative_path):
                continue

            if remove_extra_sprites:
                lowered_name = filename.lower()

                if lowered_name.startswith(
                    ("extramichael_", "extravanny_")
                ):
                    continue

            if not source.is_file():
                raise ValueError(
                    translate("export_manager.unsupported_project_entry_relative_path", relative_path=relative_path)
                )

            # the custom README replaces the project original README
            if (
                include_custom_readme
                and relative_path == Path("README.txt")
            ):
                continue

            files.append((source, relative_path))

    return files


def _write_custom_readme_folder(project_path, destination):
    readme = get_custom_readme(project_path)

    (destination / "README.txt").write_text(
        readme,
        encoding="utf-8",
    )


def export_as_folder(
    project_path,
    destination,
    clean=False,
    remove_extra_sprites=False,
    include_custom_readme=False,
    remove_voicelines=False,
    remove_songs=False,
):
    project_path, destination = _prepare_export(
        project_path,
        destination,
    )

    files = _collect_export_files(
        project_path,
        clean=clean,
        remove_extra_sprites=remove_extra_sprites,
        include_custom_readme=include_custom_readme,
        remove_voicelines=remove_voicelines,
        remove_songs=remove_songs,
    )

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

        if include_custom_readme:
            _write_custom_readme_folder(
                project_path,
                staged_folder,
            )

        if destination.exists():
            raise FileExistsError(
                translate("export_manager.the_export_destination_already_exists")
            )

        staged_folder.rename(destination)

    return destination


def export_as_zip(
    project_path,
    destination,
    clean=False,
    remove_extra_sprites=False,
    include_custom_readme=False,
    remove_voicelines=False,
    remove_songs=False,
):
    project_path, destination = _prepare_export(
        project_path,
        destination,
        allow_existing_empty_file=True,
    )

    if destination.suffix.lower() != ".zip":
        raise ValueError(
            translate("export_manager.the_zip_export_destination_must_end")
        )

    files = _collect_export_files(
        project_path,
        clean=clean,
        remove_extra_sprites=remove_extra_sprites,
        include_custom_readme=include_custom_readme,
        remove_voicelines=remove_voicelines,
        remove_songs=remove_songs,
    )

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

            if include_custom_readme:
                archive.writestr(
                    "README.txt",
                    get_custom_readme(project_path),
                )

        # filePicker may create an empty placeholder file
        # only that empty file is allowed as an existing destination
        created = False
        placeholder = destination.exists()

        try:
            if placeholder:
                with open(destination, "r+b") as output:
                    if output.seek(0, 2) != 0:
                        raise FileExistsError(
                            translate("export_manager.the_zip_destination_is_not_empty")
                        )

                    output.seek(0)
                    output.truncate()

                    with open(staged_zip, "rb") as staged:
                        shutil.copyfileobj(staged, output)

            else:
                with open(destination, "xb") as output:
                    created = True

                    with open(staged_zip, "rb") as staged:
                        shutil.copyfileobj(staged, output)

        except Exception:
            if created or placeholder:
                destination.unlink(missing_ok=True)
            raise