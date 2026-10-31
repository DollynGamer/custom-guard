
import hashlib
import json
import os
import tempfile
import uuid

from dataclasses import dataclass
from pathlib import Path
from core.backup_manager import register_backup
from core.dialogue_manager import load_dialogue, remove_trailing_commas
from core.dialogue_serializer import serialize_document
from core.dialogue_validator import validate_document_data


class DialogueSaveError(Exception):
    pass


class DialogueConflictError(DialogueSaveError):
    pass


class DialogueValidationError(DialogueSaveError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__("Dialogue validation failed.")


@dataclass
class DialogueSaveResult:
    status: str
    path: Path
    backup_path: Path | None = None
    document: object = None


def _hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _safe_source_path(project_path, file_path):
    root = Path(project_path).absolute()
    source = Path(file_path).absolute()

    if not source.is_relative_to(root):
        raise DialogueSaveError(
            "Dialogue file must be inside the project."
        )

    if source.is_symlink():
        raise DialogueSaveError(
            "Symbolic-link dialogue files are not supported."
        )

    relative = source.relative_to(root)
    current = root

    for part in relative.parts[:-1]:
        current = current / part

        if current.is_symlink():
            raise DialogueSaveError(
                "Symbolic-link parent folders are not supported."
            )

    if not source.resolve().is_relative_to(root.resolve()):
        raise DialogueSaveError(
            "Dialogue file resolves outside the project."
        )

    if not source.is_file():
        raise DialogueSaveError(
            "Dialogue source file does not exist."
        )

    return source


def _create_registered_backup(project_path, source_bytes):
    root = Path(project_path).resolve()

    # a unique root-level name is required by backup manager
    backup_name = f"ucg_dialogue_{uuid.uuid4().hex}.bak"
    backup_path = root / backup_name

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL

    descriptor = os.open(
        backup_path,
        flags,
        0o600,
    )

    try:
        with os.fdopen(descriptor, "wb") as file:
            file.write(source_bytes)
            file.flush()
            os.fsync(file.fileno())

        # registration must succeed before touching the source
        register_backup(root, backup_path)

    except Exception:
        # keep the backup if registration failed after writing the registry
        # never risk deleting a registered copy
        raise

    return backup_path


def _encode_document(data):
    return (
        json.dumps(
            data,
            ensure_ascii=False,
            indent=4,
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def save_dialogue(project_path, original_document, editor_model):
    # save an edited dialogue safely
    # original_document must be the document loaded when the editor session started
    # returns a new loaded document after successful saving

    root = Path(project_path).resolve()

    source = _safe_source_path(
        root,
        original_document.path,
    )

    if editor_model.path.resolve() != source.resolve():
        raise DialogueSaveError(
            "Editor model does not match the source file."
        )

    if editor_model.category != original_document.category:
        raise DialogueSaveError(
            "Editor category does not match the source."
        )

    # read and compare the actual source content
    # load_dialogue() uses utf-8-sig, so it's the same here
    source_bytes = source.read_bytes()

    
    # Require a byte-exact snapshot from Dialogue Manager.
    expected_hash = original_document.source_sha256

    if (
        not isinstance(expected_hash, str)
        or len(expected_hash) != 64
        or any(char not in "0123456789abcdef" for char in expected_hash)
    ):
        raise DialogueSaveError(
            "Missing or invalid source snapshot. "
            "Reload the dialogue before saving."
        )

    source_bytes = source.read_bytes()
    current_hash = _hash_bytes(source_bytes)

    if current_hash != expected_hash:
        raise DialogueConflictError(
            "The source file was modified externally. "
            "Reload it before saving."
        )

    try:
        reconstructed = serialize_document(editor_model)
    except (ValueError, TypeError, AttributeError) as error:
        raise DialogueSaveError(
            f"Serialization failed: {error}"
        ) from error

    # no structural change, preserve original formatting
    if reconstructed == original_document.data:
        return DialogueSaveResult(
            status="unchanged",
            path=source,
            document=original_document,
        )

    validation = validate_document_data(
        reconstructed,
        editor_model.category,
        source.name,
    )

    if not validation.valid:
        raise DialogueValidationError(validation.errors)

    try:
        output_bytes = _encode_document(reconstructed)
    except (TypeError, ValueError) as error:
        raise DialogueSaveError(
            f"JSON encoding failed: {error}"
        ) from error

    # verify generated JSON before creating any backup
    try:
        decoded = json.loads(
            remove_trailing_commas(
                output_bytes.decode("utf-8")
            )
        )
    except (ValueError, UnicodeError) as error:
        raise DialogueSaveError(
            f"Generated JSON verification failed: {error}"
        ) from error

    if decoded != reconstructed:
        raise DialogueSaveError(
            "Generated JSON differs from editor data."
        )

    # check again before preparing the replacement
    if source.read_bytes() != source_bytes:
        raise DialogueConflictError(
            "Source changed while preparing the save."
        )

    temporary_path = None
    backup_path = None

    try:
        # write the temporary file in the source directory
        # so os.replace() stays on the same filesystem
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".ucg_dialogue_",
            suffix=".tmp",
            dir=source.parent,
        )

        temporary_path = Path(temporary_name)

        with os.fdopen(descriptor, "wb") as file:
            file.write(output_bytes)
            file.flush()
            os.fsync(file.fileno())

        if temporary_path.read_bytes() != output_bytes:
            raise DialogueSaveError(
                "Temporary file verification failed."
            )

        # the original must be backed up and registered before it can be replaced
        backup_path = _create_registered_backup(
            root,
            source_bytes,
        )

        if source.read_bytes() != source_bytes:
            raise DialogueConflictError(
                "Source changed before replacement. "
                "The backup has been preserved."
            )

        if source.is_symlink():
            raise DialogueConflictError(
                "Source became a symbolic link."
            )

        os.replace(temporary_path, source)
        temporary_path = None

        # verify the saved bytes and reload through the existing dialogue manager
        if source.read_bytes() != output_bytes:
            raise DialogueSaveError(
                "Saved file verification failed. "
                "The registered backup is available."
            )

        saved_document = load_dialogue(root, source)

        if (
            not saved_document.valid
            or saved_document.data != reconstructed
        ):
            raise DialogueSaveError(
                "Saved dialogue failed reload verification. "
                "The registered backup is available."
            )

        return DialogueSaveResult(
            status="saved",
            path=source,
            backup_path=backup_path,
            document=saved_document,
        )

    finally:
        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()