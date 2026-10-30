import hashlib
import json
import os
from pathlib import Path

METADATA_FOLDER = ".ultraCG"
BACKUP_MANIFEST = "backups.json"


def _manifest_path(project_path):
    # return the project backup registry path
    return (
        Path(project_path)
        / METADATA_FOLDER
        / BACKUP_MANIFEST
    )


def _file_hash(path):
    # calculate a file's SHA-256 hash

    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def _load_manifest(project_path):
    # load registered backups without modifying project files

    manifest_path = _manifest_path(project_path)

    if not manifest_path.is_file():
        return []

    with open(manifest_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Invalid backup registry.")

    if data.get("version") != 1:
        raise ValueError("Unsupported backup registry version.")

    backups = data.get("backups")

    if not isinstance(backups, list):
        raise ValueError("Invalid backup registry entries.")

    return backups


def _save_manifest(project_path, backups):
    # save the backup registry using an atomic replacement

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
    # accept only direct-child .bak files inside the project

    project_path = Path(project_path).resolve()

    if not isinstance(filename, str):
        raise ValueError("Invalid backup filename.")

    if (
        not filename
        or Path(filename).name != filename
        or "/" in filename
        or "\\" in filename
        or filename in (".", "..")
        or not filename.lower().endswith(".bak")
    ):
        raise ValueError("Unsafe backup filename.")

    backup_path = project_path / filename

    if backup_path.is_symlink():
        raise ValueError("Symbolic-link backups are not supported.")

    if backup_path.resolve().parent != project_path:
        raise ValueError("Backup is outside the project folder.")

    return backup_path


def register_backup(project_path, backup_path):
    # register a backup created by the application, call this only after the backup has been successfully created

    project_path = Path(project_path).resolve()
    backup_path = Path(backup_path).absolute()

    path = _safe_backup_path(
        project_path,
        backup_path.name,
    )

    if backup_path != path:
        raise ValueError("Backup path does not match the project.")

    if not path.is_file():
        raise FileNotFoundError(path)

    backups = _load_manifest(project_path)

    entry = {
        "filename": path.name,
        "sha256": _file_hash(path),
    }

    # a new backup replaces the previous registry entry for the same filename
    backups = [
        item
        for item in backups
        if item.get("filename") != path.name
    ]

    backups.append(entry)

    _save_manifest(project_path, backups)


def get_registered_backups(project_path):
    # return verified backups currently managed by the appliaction, missing or modified files are not considered safe for cleanup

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
            path = _safe_backup_path(project_path, filename)

            if not path.is_file():
                continue

            if _file_hash(path) != expected_hash:
                continue

            verified.append({
                "filename": filename,
                "path": path,
                "size": path.stat().st_size,
            })

        except (OSError, ValueError):
            continue

    return verified


def get_backup_summary(project_path):
    # return the number and total size of verified backups

    backups = get_registered_backups(project_path)

    return {
        "count": len(backups),
        "total_bytes": sum(
            item["size"]
            for item in backups
        ),
    }


def clean_backups(project_path):
    # delete only verified application backups, every file is checked again immediately before deletion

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

        # preserve records that could not be safely cleaned.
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
