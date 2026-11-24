import hashlib
import json
import os
import tempfile
import uuid

from dataclasses import dataclass
from pathlib import Path
from core.backup_manager import register_backup, restore_registered_backup, get_registered_backup_for_source
from core.dialogue_manager import load_dialogue, remove_trailing_commas
from core.dialogue_serializer import serialize_document
from core.dialogue_validator import validate_document_data
from core.project_info import get_guard_name
from core.localization_manager import translate


class DialogueSaveError(Exception):
    pass


class DialogueConflictError(DialogueSaveError):
    pass


class DialogueValidationError(DialogueSaveError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__(translate("dialogue_save_manager.dialogue_validation_failed"))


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
            translate("dialogue_save_manager.dialogue_file_must_be_inside_the")
        )

    if source.is_symlink():
        raise DialogueSaveError(
            translate("dialogue_save_manager.symbolic_link_dialogue_files_are_not")
        )

    relative = source.relative_to(root)
    current = root

    for part in relative.parts[:-1]:
        current = current / part

        if current.is_symlink():
            raise DialogueSaveError(
                translate("dialogue_save_manager.symbolic_link_parent_folders_are_not")
            )

    if not source.resolve().is_relative_to(root.resolve()):
        raise DialogueSaveError(
            translate("dialogue_save_manager.dialogue_file_resolves_outside_the_project")
        )

    if not source.is_file():
        raise DialogueSaveError(
            translate("dialogue_save_manager.dialogue_source_file_does_not_exist")
        )

    return source


def _create_registered_backup(project_path, source_bytes, source_path):
    root = Path(project_path).resolve()
    source_path = Path(source_path).resolve()

    # generate a stable backup name for this dialogue
    relative_source = source_path.relative_to(root).as_posix()

    source_hash = hashlib.sha256(
        relative_source.encode("utf-8")
    ).hexdigest()[:16]

    backup_name = f"ucg_dialogue_{source_hash}.bak"
    backup_path = root / backup_name

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".ucg_backup_",
        suffix=".tmp",
        dir=root,
    )

    temporary_path = Path(temporary_name)

    try:
        with os.fdopen(descriptor, "wb") as file:
            file.write(source_bytes)
            file.flush()
            os.fsync(file.fileno())

        if temporary_path.read_bytes() != source_bytes:
            raise DialogueSaveError(
                translate("dialogue_save_manager.backup_verification_failed")
            )

        # replace the previous backup for this dialogue
        os.replace(temporary_path, backup_path)
        temporary_path = None

        register_backup(
            root,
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


def _json_scalar(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
    )


def _is_simple_list(value):
    return (
        isinstance(value, list)
        and all(
            not isinstance(item, (list, dict))
            for item in value
        )
    )


def _format_list(value, level):
    indent = "\t" * level
    child_indent = "\t" * (level + 1)

    if _is_simple_list(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
        )

    lines = [f"{indent}["]

    for index, item in enumerate(value):
        formatted = _format_value(item, level + 1)

        comma = "," if index < len(value) - 1 else ""

        lines.append(
            f"{child_indent}{formatted}{comma}"
        )

        # separate complex function blocks from the next entry
        if (
            isinstance(item, list)
            and len(item) >= 2
            and item[0] == "_func"
            and isinstance(item[1], list)
            and len(item[1]) > 1
            and index < len(value) - 1
        ):
            lines.append("")

    lines.append(f"{indent}]")

    return "\n".join(lines)


def _format_split(value, level):
    indent = "\t" * level
    child_indent = "\t" * (level + 1)

    # the first value is the command identifier
    # the next three values form the split header
    header = ", ".join(
        _format_value(item, level)
        for item in value[1:4]
    )

    lines = [
        f'[\"_split\", {header},',
    ]

    # format both branches recursively
    for index, branch in enumerate(value[4:6]):
        formatted_branch = _format_list(
            branch,
            level + 1,
        )

        comma = "," if index == 0 else ""

        lines.append(
            f"{child_indent}{formatted_branch}{comma}"
        )

    # preserve any additional parameters
    for item in value[6:]:
        lines.append(
            f"{child_indent}{_format_value(item, level + 1)},"
        )

    lines.append(f"{indent}]")

    return "\n".join(lines)


def _format_function(value, level):
    indent = "\t" * level
    child_indent = "\t" * (level + 1)
    function_indent = "\t" * (level + 2)
    functions = value[1]

    if isinstance(functions, list) and len(functions) == 1:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
        )

    lines = [
        '["_func",',
        f"{child_indent}[",
    ]

    for index, function in enumerate(functions):
        # Format individual inner functions on a single line cleanly
        if isinstance(function, list):
            formatted = json.dumps(
                function,
                ensure_ascii=False,
                allow_nan=False,
            )
        else:
            formatted = _format_value(function, level + 2)

        comma = "," if index < len(functions) - 1 else ""
        lines.append(f"{function_indent}{formatted}{comma}")

    lines.append(f"{child_indent}]")
    lines.append(f"{indent}]")
    return "\n".join(lines)


def _format_value(value, level=0):
    indent = "\t" * level

    if isinstance(value, dict):
        lines = ["{"]

        items = list(value.items())

        for index, (key, item) in enumerate(items):
            comma = "," if index < len(items) - 1 else ""

            if isinstance(item, list) and not _is_simple_list(item):
                formatted = _format_value(item, level + 1)
                lines.append(
                    f"{indent}\t{_json_scalar(key)}:\n{formatted}{comma}"
                )
            else:
                formatted = _format_value(item, level + 1)
                lines.append(
                    f"{indent}\t{_json_scalar(key)}: {formatted}{comma}"
                )

        lines.append(f"{indent}}}")

        return "\n".join(lines)

    if isinstance(value, list):
        if not value:
            return "[]"

        # keep option commands on a single line
        if (
            len(value) == 2
            and value[0] == "_option"
            and isinstance(value[1], list)
        ):
            return json.dumps(
                value,
                ensure_ascii=False,
                allow_nan=False,
            )

        # special handling for split commands
        if (
            len(value) >= 6
            and value[0] == "_split"
            and isinstance(value[4], list)
            and isinstance(value[5], list)
        ):
            return _format_split(value, level)

        # special handling for function commands
        if (
            len(value) >= 2
            and value[0] == "_func"
            and isinstance(value[1], list)
        ):
            return _format_function(value, level)

        return _format_list(value, level)

    return _json_scalar(value)


def _encode_document(data):
    return (
        _format_value(data)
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
            translate("dialogue_save_manager.editor_model_does_not_match_the")
        )

    if editor_model.category != original_document.category:
        raise DialogueSaveError(
            translate("dialogue_save_manager.editor_category_does_not_match_the")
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
            translate("dialogue_save_manager.missing_or_invalid_source_snapshot_reload")
        )

    source_bytes = source.read_bytes()
    current_hash = _hash_bytes(source_bytes)

    if current_hash != expected_hash:
        raise DialogueConflictError(
            translate("dialogue_save_manager.the_source_file_was_modified_externally")
        )

    try:
        reconstructed = serialize_document(editor_model)

        _replace_self_speakers(
            reconstructed,
            get_guard_name(root),
        )
    except (ValueError, TypeError, AttributeError) as error:
        raise DialogueSaveError(
            translate("dialogue_save_manager.serialization_failed_error", error=error)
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
            translate("dialogue_save_manager.json_encoding_failed_error", error=error)
        ) from error

    # verify generated JSON before creating any backup
    try:
        decoded = json.loads(
            output_bytes.decode("utf-8")
        )
    except (ValueError, UnicodeError) as error:
        raise DialogueSaveError(
            translate("dialogue_save_manager.generated_json_verification_failed_error", error=error)
        ) from error

    if decoded != reconstructed:
        raise DialogueSaveError(
            translate("dialogue_save_manager.generated_json_differs_from_editor_data")
        )

    # check again before preparing the replacement
    if source.read_bytes() != source_bytes:
        raise DialogueConflictError(
            translate("dialogue_save_manager.source_changed_while_preparing_the_save")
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
                translate("dialogue_save_manager.temporary_file_verification_failed")
            )

        # the original must be backed up and registered before it can be replaced
        backup_path = _create_registered_backup(
            root,
            source_bytes,
            source,
        )

        if source.read_bytes() != source_bytes:
            raise DialogueConflictError(
                translate("dialogue_save_manager.source_changed_before_replacement_the_backup")
            )

        if source.is_symlink():
            raise DialogueConflictError(
                translate("common.source_became_a_symbolic_link")
            )

        os.replace(temporary_path, source)
        temporary_path = None

        # verify the saved bytes and reload through the existing dialogue manager
        if source.read_bytes() != output_bytes:
            raise DialogueSaveError(
                translate("dialogue_save_manager.saved_file_verification_failed_the_registered")
            )

        saved_document = load_dialogue(root, source)

        if (
            not saved_document.valid
            or saved_document.data != reconstructed
        ):
            raise DialogueSaveError(
                translate("dialogue_save_manager.saved_dialogue_failed_reload_verification_the")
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


def has_previous_dialogue(project_path, source_path):
    backup = get_registered_backup_for_source(
        project_path,
        source_path,
    )

    if backup is None:
        return False

    source = Path(source_path)

    if not source.is_file():
        return False

    current_hash = _hash_bytes(source.read_bytes())

    return backup["sha256"] != current_hash


def restore_previous_dialogue(project_path, original_document):
    root = Path(project_path).resolve()

    source = _safe_source_path(
        root,
        original_document.path,
    )

    expected_hash = original_document.source_sha256

    if (
        not isinstance(expected_hash, str)
        or len(expected_hash) != 64
    ):
        raise DialogueSaveError(
            translate("dialogue_save_manager.missing_or_invalid_source_snapshot_reload_the")
        )

    if _hash_bytes(source.read_bytes()) != expected_hash:
        raise DialogueConflictError(
            translate("dialogue_save_manager.the_source_file_was_modified_externally_reload")
        )

    backup = get_registered_backup_for_source(
        root,
        source,
    )

    if backup is None:
        raise DialogueSaveError(
            translate("common.no_previous_version_is_available")
        )

    try:
        # Read and validate the backup using the original category.
        backup_text = backup["path"].read_text(
            encoding="utf-8-sig"
        )

        backup_data = json.loads(
            remove_trailing_commas(backup_text)
        )

        validation = validate_document_data(
            backup_data,
            original_document.category,
            source.name,
        )

        if not validation.valid:
            raise DialogueValidationError(
                validation.errors
            )

        # Restore only after the backup has passed validation.
        restore_registered_backup(
            root,
            source,
            expected_current_sha256=expected_hash,
        )

        restored_document = load_dialogue(
            root,
            source,
        )

        if not restored_document.valid:
            raise DialogueSaveError(
                translate("dialogue_save_manager.restored_dialogue_failed_validation")
            )

        return DialogueSaveResult(
            status="restored",
            path=source,
            backup_path=backup["path"],
            document=restored_document,
        )

    except DialogueSaveError:
        raise

    except (
        OSError,
        ValueError,
        RuntimeError,
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as error:
        raise DialogueSaveError(
            translate("dialogue_save_manager.dialogue_restoration_failed_error", error=error)
        ) from error


def _replace_self_speakers(data, guard_name):
    if isinstance(data, list):
        if (
            len(data) >= 2
            and isinstance(data[0], str)
            and data[1] == "Self"
        ):
            data[1] = guard_name
            return

        for item in data:
            _replace_self_speakers(item, guard_name)

    elif isinstance(data, dict):
        for value in data.values():
            _replace_self_speakers(value, guard_name)