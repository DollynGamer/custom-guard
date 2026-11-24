import hashlib
import json
import os
import tempfile
import stat
import time

from pathlib import Path
from core.localization_manager import translate

METADATA_FOLDER = ".ultraCG"
BACKUP_MANIFEST = "backups.json"


def _manifest_path(project_path):
    return (
        Path(project_path)
        / METADATA_FOLDER
        / BACKUP_MANIFEST
    )


def _file_hash(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def _load_manifest(project_path):
    manifest_path = _manifest_path(project_path)

    if not manifest_path.is_file():
        return []

    with open(manifest_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(translate("backup_manager.invalid_backup_registry"))

    if data.get("version") != 1:
        raise ValueError(translate("backup_manager.unsupported_backup_registry_version"))

    backups = data.get("backups")

    if not isinstance(backups, list):
        raise ValueError(translate("backup_manager.invalid_backup_registry_entries"))

    return backups


def _save_manifest(project_path, backups):
    manifest_path = _manifest_path(project_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = manifest_path.with_suffix(".tmp")

    data = {
        "version": 1,
        "backups": backups,
    }

    try:
        with open(
            temporary_path,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(data, file, indent=4)
            file.flush()
            os.fsync(file.fileno())

        temporary_path.replace(manifest_path)

    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _safe_backup_path(project_path, filename):
    project_path = Path(project_path).resolve()

    if not isinstance(filename, str):
        raise ValueError(translate("backup_manager.invalid_backup_filename"))

    if (
        not filename
        or Path(filename).name != filename
        or "/" in filename
        or "\\" in filename
        or filename in (".", "..")
        or not filename.lower().endswith(".bak")
    ):
        raise ValueError(translate("backup_manager.unsafe_backup_filename"))

    backup_path = project_path / filename

    if backup_path.is_symlink():
        raise ValueError(translate("backup_manager.symbolic_link_backups_are_not_supported"))

    if backup_path.resolve().parent != project_path:
        raise ValueError(translate("backup_manager.backup_is_outside_the_project_folder"))

    return backup_path


def _safe_source_path(project_path, source_path):
    project_path = Path(project_path).resolve()
    source_path = Path(source_path).absolute()

    if source_path.is_symlink():
        raise ValueError(
            translate("backup_manager.symbolic_link_source_files_are_not")
        )

    try:
        source = source_path.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise ValueError(
            translate("backup_manager.source_file_could_not_be_resolved")
        ) from error

    if not source.is_file():
        raise ValueError(translate("backup_manager.source_file_does_not_exist"))

    try:
        source.relative_to(project_path)
    except ValueError:
        raise ValueError(
            translate("backup_manager.source_file_must_be_inside_the")
        )

    return source


def register_backup(project_path, backup_path, source_path=None):
    # register a backup after it has been successfully created
    # source_path is optional to preserve compatibility with existing callers

    project_path = Path(project_path).resolve()
    backup_path = Path(backup_path)

    path = _safe_backup_path(
        project_path,
        backup_path.name,
    )

    try:
        supplied_path = backup_path.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise ValueError(
            translate("backup_manager.backup_path_could_not_be_resolved")
        ) from error

    if supplied_path != path:
        raise ValueError(
            translate("backup_manager.backup_path_does_not_match_the")
        )

    if not path.is_file():
        raise FileNotFoundError(path)

    entry = {
        "filename": path.name,
        "sha256": _file_hash(path),
    }

    if source_path is not None:
        source = _safe_source_path(
            project_path,
            source_path,
        )

        entry["source"] = source.relative_to(
            project_path
        ).as_posix()

    backups = _load_manifest(project_path)

    backups = [
        item
        for item in backups
        if not (
            isinstance(item, dict)
            and item.get("filename") == path.name
        )
    ]

    backups.append(entry)

    _save_manifest(project_path, backups)


def get_registered_backups(project_path):
    # return verified backups, missing or modified files are excluded

    project_path = Path(project_path).resolve()
    backups = _load_manifest(project_path)

    verified = []

    for entry in backups:
        if not isinstance(entry, dict):
            continue

        filename = entry.get("filename")
        expected_hash = entry.get("sha256")

        if not isinstance(expected_hash, str):
            continue

        try:
            path = _safe_backup_path(
                project_path,
                filename,
            )

            if not path.is_file():
                continue

            actual_hash = _file_hash(path)

            if actual_hash != expected_hash:
                continue

            verified.append({
                "filename": filename,
                "path": path,
                "size": path.stat().st_size,
                "source": entry.get("source"),
                "sha256": actual_hash,
            })

        except (OSError, ValueError):
            continue

    return verified


def get_registered_backups_for_source(project_path, source_path):
    # return verified backups associated with one specific source file

    project_path = Path(project_path).resolve()
    source = _safe_source_path(project_path, source_path)

    relative_source = source.relative_to(
        project_path
    ).as_posix()

    return [
        backup
        for backup in get_registered_backups(project_path)
        if backup.get("source") == relative_source
    ]


def get_registered_backup_for_source(project_path, source_path):
    # return the most recently registered verified backup for a source file

    backups = get_registered_backups_for_source(
        project_path,
        source_path,
    )

    return backups[-1] if backups else None


def restore_registered_backup(project_path, source_path, expected_current_sha256=None):
    # restore the most recently registered verified backup for a source file
    # the replacement is atomic and the backup itself is preserved

    project_path = Path(project_path).resolve()
    source = _safe_source_path(project_path, source_path)

    if expected_current_sha256 is not None:
        current_hash = _file_hash(source)

        if current_hash != expected_current_sha256:
            raise RuntimeError(
                translate("backup_manager.the_source_file_was_modified_externally")
            )

    backup = get_registered_backup_for_source(
        project_path,
        source,
    )

    if backup is None:
        raise FileNotFoundError(
            translate("backup_manager.no_verified_backup_exists_for_this")
        )

    backup_path = backup["path"]

    # read and verify the backup again immediately before restoration
    backup_bytes = backup_path.read_bytes()

    if hashlib.sha256(backup_bytes).hexdigest() != backup["sha256"]:
        raise ValueError(
            translate("backup_manager.backup_verification_failed_restoration_cancelled")
        )

    if source.is_symlink():
        raise ValueError(
            translate("backup_manager.symbolic_link_source_files_are_not")
        )

    temporary_path = None

    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".ucg_restore_",
            suffix=".tmp",
            dir=source.parent,
        )

        temporary_path = Path(temporary_name)

        with os.fdopen(descriptor, "wb") as file:
            file.write(backup_bytes)
            file.flush()
            os.fsync(file.fileno())

        # preserve the original file permissions
        original_mode = stat.S_IMODE(source.stat().st_mode)
        os.chmod(temporary_path, original_mode)

        if temporary_path.read_bytes() != backup_bytes:
            raise RuntimeError(
                translate("backup_manager.temporary_restoration_file_verification_failed")
            )

        # check the source again immediately before replacement
        if expected_current_sha256 is not None:
            if _file_hash(source) != expected_current_sha256:
                raise RuntimeError(
                    translate("backup_manager.the_source_file_changed_during_restoration")
                )

        if source.is_symlink():
            raise RuntimeError(
                translate("common.source_became_a_symbolic_link")
            )

        _replace_with_retry(temporary_path, source)
        temporary_path = None

        if source.read_bytes() != backup_bytes:
            raise RuntimeError(
                translate("backup_manager.restored_file_verification_failed")
            )

        return source

    finally:
        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()


def get_backup_summary(project_path):
    backups = get_registered_backups(project_path)

    return {
        "count": len(backups),
        "total_bytes": sum(
            item["size"]
            for item in backups
        ),
    }


def clean_backups(project_path):
    # delete only verified application backups

    project_path = Path(project_path).resolve()
    backups = _load_manifest(project_path)

    removed = 0
    remaining = []

    for entry in backups:
        if not isinstance(entry, dict):
            remaining.append(entry)
            continue

        try:
            path = _safe_backup_path(
                project_path,
                entry.get("filename"),
            )

            if (
                path.is_file()
                and isinstance(entry.get("sha256"), str)
                and _file_hash(path) == entry["sha256"]
            ):
                path.unlink()
                removed += 1
                continue

        except (OSError, ValueError):
            pass

        remaining.append(entry)

    _save_manifest(project_path, remaining)

    return removed


def get_asset_backup(project_path, filename):
    # return a verified backup for a specific image asset

    backup_filename = f"{filename}.bak"

    for backup in get_registered_backups(project_path):
        if backup["filename"] == backup_filename:
            return backup["path"]

    return None

def _replace_with_retry(source, destination, attempts=8):
    last_error = None

    for attempt in range(attempts):
        try:
            os.replace(source, destination)
            return

        except PermissionError as error:
            last_error = error

            # Windows: access denied or file temporarily locked.
            if getattr(error, "winerror", None) not in (5, 32, 33):
                raise

            if attempt < attempts - 1:
                time.sleep(min(0.15 * (attempt + 1), 0.6))

    raise last_error