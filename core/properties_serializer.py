
import hashlib
import json
import os
import tempfile

from pathlib import Path

from core.properties_parser import PropertiesDocument
from core.backup_manager import register_backup


class PropertiesSerializeError(Exception):
    """raised when properties cannot be serialized"""


class PropertiesConflictError(PropertiesSerializeError):
    """raised when the source file changes externally"""


def serialize_properties(
    document: PropertiesDocument,
    disabled_properties: set[str] | None = None,
    disabled_fld_parameters: set[str] | None = None,
    indent: int = 4,
) -> str:
    disabled_properties = disabled_properties or set()
    disabled_fld_parameters = disabled_fld_parameters or set()

    if not isinstance(document, PropertiesDocument):
        raise TypeError(
            "document must be a PropertiesDocument instance"
        )

    if not isinstance(document.data, dict):
        raise PropertiesSerializeError(
            "Properties data must be a dictionary"
        )

    output = {}

    for name, value in document.data.items():
        if name in disabled_properties:
            continue

        if name == "fld_parameters" and isinstance(value, dict):
            output[name] = {
                parameter: parameter_value
                for parameter, parameter_value in value.items()
                if parameter not in disabled_fld_parameters
            }

        else:
            output[name] = value

    try:
        return json.dumps(
            output,
            indent=indent,
            ensure_ascii=False,
            allow_nan=False,
        )

    except (TypeError, ValueError) as exc:
        raise PropertiesSerializeError(
            f"Could not serialize properties: {exc}"
        ) from exc


def _hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _create_properties_backup(
    project_path: Path,
    source_path: Path,
    source_bytes: bytes,
) -> Path:
    relative_source = source_path.relative_to(
        project_path
    ).as_posix()

    source_hash = hashlib.sha256(
        relative_source.encode("utf-8")
    ).hexdigest()[:16]

    backup_path = (
        project_path
        / f"ucg_properties_{source_hash}.bak"
    )

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".ucg_properties_backup_",
        suffix=".tmp",
        dir=project_path,
    )

    temporary_path = Path(temporary_name)

    try:
        with os.fdopen(descriptor, "wb") as file:
            file.write(source_bytes)
            file.flush()
            os.fsync(file.fileno())

        if temporary_path.read_bytes() != source_bytes:
            raise PropertiesSerializeError(
                "Properties backup verification failed."
            )

        os.replace(temporary_path, backup_path)
        temporary_path = None

        register_backup(
            project_path,
            backup_path,
            source_path=source_path,
        )

    finally:
        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()

    return backup_path


def save_properties_file(
    document: PropertiesDocument,
    file_path: str | Path,
    disabled_properties: set[str] | None = None,
    disabled_fld_parameters: set[str] | None = None,
    indent: int = 4,
    expected_current_sha256: str | None = None,
    project_path: str | Path | None = None,
) -> None:
    path = Path(file_path).resolve()

    project_path = (
        Path(project_path).resolve()
        if project_path is not None
        else path.parent
    )

    if path.is_symlink():
        raise PropertiesSerializeError(
            "Symbolic-link properties files are not supported."
        )

    if not path.is_file():
        raise PropertiesSerializeError(
            "Properties file does not exist."
        )

    content = serialize_properties(
        document=document,
        disabled_properties=disabled_properties,
        disabled_fld_parameters=disabled_fld_parameters,
        indent=indent,
    )

    output_bytes = (content + "\n").encode("utf-8")

    try:
        source_bytes = path.read_bytes()

        current_hash = _hash_bytes(source_bytes)

        if (
            expected_current_sha256 is not None
            and current_hash != expected_current_sha256
        ):
            raise PropertiesConflictError(
                "The properties file was modified externally. "
                "Reload it before saving."
            )

        # no changes to the actual file: no backup is necessary
        if source_bytes == output_bytes:
            return

        temporary_path = None

        try:
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=".ucg_properties_",
                suffix=".tmp",
                dir=path.parent,
            )

            temporary_path = Path(temporary_name)

            with os.fdopen(descriptor, "wb") as file:
                file.write(output_bytes)
                file.flush()
                os.fsync(file.fileno())

            if temporary_path.read_bytes() != output_bytes:
                raise PropertiesSerializeError(
                    "Temporary properties file verification failed."
                )

            # preserve the current version before replacing it
            _create_properties_backup(
                project_path,
                path,
                source_bytes,
            )

            # check again before replacing the source
            if path.read_bytes() != source_bytes:
                raise PropertiesConflictError(
                    "The properties file changed while saving. "
                    "The backup has been preserved."
                )

            if path.is_symlink():
                raise PropertiesConflictError(
                    "Properties file became a symbolic link."
                )

            os.replace(temporary_path, path)
            temporary_path = None

            if path.read_bytes() != output_bytes:
                raise PropertiesSerializeError(
                    "Saved properties verification failed."
                )

        finally:
            if (
                temporary_path is not None
                and temporary_path.exists()
            ):
                temporary_path.unlink()

    except PropertiesSerializeError:
        raise

    except (OSError, ValueError) as exc:
        raise PropertiesSerializeError(
            f"Could not save properties file: {exc}"
        ) from exc