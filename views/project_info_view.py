
import json
import hashlib
import os
import tempfile
import flet as ft

from pathlib import Path

from components.common import action_button, get_image, title
from core.backup_manager import register_backup, get_registered_backup_for_source, restore_registered_backup
import theme


def _create_info_backup(project_path, source_path, source_bytes):
    relative_source = source_path.relative_to(
        project_path
    ).as_posix()

    source_hash = hashlib.sha256(
        relative_source.encode("utf-8")
    ).hexdigest()[:16]

    backup_path = (
        project_path
        / f"ucg_extra_info_{source_hash}.bak"
    )

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".ucg_extra_info_backup_",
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
            raise RuntimeError(
                "Project information backup verification failed."
            )

        os.replace(temporary_path, backup_path)
        temporary_path = None

        register_backup(
            project_path,
            backup_path,
            source_path=source_path,
        )

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return backup_path


def _save_info_file(
    project_path,
    file_path,
    data,
    expected_current_sha256=None,
):
    project_path = Path(project_path).resolve()
    file_path = Path(file_path).resolve()

    if file_path.is_symlink():
        raise RuntimeError(
            "Symbolic-link project information files are not supported."
        )

    if not file_path.parent.is_dir():
        raise RuntimeError(
            "Project directory does not exist."
        )

    output_bytes = (
        json.dumps(
            data,
            ensure_ascii=False,
            indent="\t",
            allow_nan=False,
        ) + "\n"
    ).encode("utf-8")

    exists = file_path.is_file()

    if exists:
        source_bytes = file_path.read_bytes()
        current_hash = hashlib.sha256(source_bytes).hexdigest()

        if (
            expected_current_sha256 is None
            or current_hash != expected_current_sha256
        ):
            raise RuntimeError(
                "The project information file was modified externally. "
                "Reload it before saving."
            )

        if source_bytes == output_bytes:
            return

    else:
        source_bytes = None

        if expected_current_sha256 is not None:
            raise RuntimeError(
                "The project information file was removed externally. "
                "Reload it before saving."
            )

    temporary_path = None

    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".ucg_extra_info_",
            suffix=".tmp",
            dir=file_path.parent,
        )

        temporary_path = Path(temporary_name)

        with os.fdopen(descriptor, "wb") as file:
            file.write(output_bytes)
            file.flush()
            os.fsync(file.fileno())

        if temporary_path.read_bytes() != output_bytes:
            raise RuntimeError(
                "Temporary project information verification failed."
            )

        # Preserve the previous version before replacing the source.
        if source_bytes is not None:
            _create_info_backup(
                project_path,
                file_path,
                source_bytes,
            )

            if file_path.read_bytes() != source_bytes:
                raise RuntimeError(
                    "The project information file changed while saving. "
                    "The backup has been preserved."
                )

        elif file_path.exists():
            raise RuntimeError(
                "The project information file was created externally."
            )

        if file_path.is_symlink():
            raise RuntimeError(
                "Project information file became a symbolic link."
            )

        os.replace(temporary_path, file_path)
        temporary_path = None

        if file_path.read_bytes() != output_bytes:
            raise RuntimeError(
                "Saved project information verification failed."
            )

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def show_project_info(page: ft.Page, project_path, open_project, notify, show_documentation=None):
    path = Path(project_path).resolve()
    info_path = path / "extras_info.txt"
    portrait_path = path / "portrait.png"

    page.clean()
    page.scroll = ft.ScrollMode.AUTO

    default_info = {
        "FULL_NAME": "",
        "DEV_NOTES": "",
        "DESCRIPTION": "",
        "VACredit": "",
    }

    try:
        if info_path.is_file():
            loaded_info = json.loads(
                info_path.read_text(encoding="utf-8")
            )

            if not isinstance(loaded_info, dict):
                raise ValueError(
                    "extras_info.txt must contain a JSON object."
                )

            original_info = loaded_info.copy()

        else:
            original_info = {}

        info_data = {
            **default_info,
            **original_info,
        }

        document_hash = (
            hashlib.sha256(info_path.read_bytes()).hexdigest()
            if info_path.is_file()
            else None
        )

    except Exception as exc:
        notify(
            f"Could not load extras_info.txt: {exc}",
            error=True,
        )
        open_project(path)
        return

    name_field = ft.TextField(
        label="Character Name",
        value=str(info_data.get("FULL_NAME") or ""),
        width=float("inf"),
        border_color=theme.BUTTON,
        focused_border_color=theme.ACCENT,
        color=theme.TEXT,
        text_size=16,
    )

    description_field = ft.TextField(
        label="Description",
        value=str(info_data.get("DESCRIPTION") or ""),
        width=float("inf"),
        multiline=True,
        min_lines=6,
        max_lines=12,
        border_color=theme.BUTTON,
        focused_border_color=theme.ACCENT,
        color=theme.TEXT,
        text_size=16,
    )

    dev_notes_field = ft.TextField(
        label="Developer Notes",
        value=str(info_data.get("DEV_NOTES") or ""),
        width=float("inf"),
        multiline=True,
        min_lines=6,
        max_lines=12,
        border_color=theme.BUTTON,
        focused_border_color=theme.ACCENT,
        color=theme.TEXT,
        text_size=16,
    )

    voice_credit_field = ft.TextField(
        label="Voice Acting Credits (optional)",
        value=str(info_data.get("VACredit") or ""),
        width=float("inf"),
        border_color=theme.BUTTON,
        focused_border_color=theme.ACCENT,
        color=theme.TEXT,
        text_size=16,
    )

    status_text = ft.Text(
        "All changes saved",
        color=theme.MUTED,
        size=12,
    )

    save_button = ft.Button(
        content="Save Changes",
        icon=ft.Icons.SAVE,
        bgcolor=theme.DISABLED_BUTTON,
        color=theme.DISABLED_TEXT,
        disabled=True,
    )

    discard_button = ft.Button(
        content="Discard Changes",
        icon=ft.Icons.UNDO,
        bgcolor=theme.DISABLED_BUTTON,
        color=theme.DISABLED_TEXT,
        disabled=True,
    )

    restore_button = ft.Button(
        content="Restore Previous",
        icon=ft.Icons.RESTORE,
        bgcolor=theme.DISABLED_BUTTON,
        color=theme.DISABLED_TEXT,
        disabled=True,
    )

    def get_current_values():
        return {
            "FULL_NAME": name_field.value or "",
            "DESCRIPTION": description_field.value or "",
            "DEV_NOTES": dev_notes_field.value or "",
            "VACredit": voice_credit_field.value or "",
        }

    def has_changes():
        original_values = {
            key: str(original_info.get(key) or "")
            for key in default_info
        }

        return get_current_values() != original_values

    def update_save_controls():
        dirty = has_changes()

        try:
            current_hash = (
                hashlib.sha256(info_path.read_bytes()).hexdigest()
                if info_path.is_file()
                else None
            )

            backup = (
                get_registered_backup_for_source(path, info_path)
                if info_path.is_file()
                else None
            )

            has_backup = bool(
                backup
                and backup.get("sha256") != current_hash
                and Path(path / backup["filename"]).is_file()
            )

        except (OSError, ValueError, KeyError, TypeError):
            has_backup = False

        save_button.disabled = not dirty
        discard_button.disabled = not dirty
        restore_button.disabled = not has_backup

        status_text.value = (
            "Unsaved changes"
            if dirty
            else "All changes saved"
        )

        status_text.color = theme.ACCENT if dirty else theme.MUTED

        for button in (
            save_button,
            discard_button,
            restore_button,
        ):
            button.bgcolor = (
                theme.DISABLED_BUTTON
                if button.disabled
                else theme.BUTTON
            )

            button.color = (
                theme.DISABLED_TEXT
                if button.disabled
                else theme.TEXT
            )

            button.update()

        status_text.update()

    def handle_field_change(e):
        update_save_controls()

    for field in (
        name_field,
        description_field,
        dev_notes_field,
        voice_credit_field,
    ):
        field.on_change = handle_field_change

    def reload_info_file():
        nonlocal original_info
        nonlocal document_hash

        if info_path.is_file():
            loaded_info = json.loads(
                info_path.read_text(encoding="utf-8")
            )

            if not isinstance(loaded_info, dict):
                raise ValueError(
                    "extras_info.txt must contain a JSON object."
                )

            original_info = loaded_info.copy()

            document_hash = hashlib.sha256(
                info_path.read_bytes()
            ).hexdigest()

        else:
            original_info = {}
            document_hash = None

        info_data = {
            **default_info,
            **original_info,
        }

        name_field.value = str(info_data.get("FULL_NAME") or "")
        description_field.value = str(info_data.get("DESCRIPTION") or "")
        dev_notes_field.value = str(info_data.get("DEV_NOTES") or "")
        voice_credit_field.value = str(info_data.get("VACredit") or "")

        for field in (
            name_field,
            description_field,
            dev_notes_field,
            voice_credit_field,
        ):
            field.update()

        update_save_controls()
        page.update()

    def save_changes(e=None):
        nonlocal original_info
        nonlocal document_hash

        if not has_changes():
            update_save_controls()
            return

        new_info = original_info.copy()
        current_values = get_current_values()

        new_info["FULL_NAME"] = current_values["FULL_NAME"]
        new_info["DESCRIPTION"] = current_values["DESCRIPTION"]
        new_info["DEV_NOTES"] = current_values["DEV_NOTES"]

        # VACredit is optional.
        if "VACredit" in original_info or current_values["VACredit"]:
            new_info["VACredit"] = current_values["VACredit"]

        try:
            _save_info_file(
                project_path=path,
                file_path=info_path,
                data=new_info,
                expected_current_sha256=document_hash,
            )

            reload_info_file()

            notify("Project information saved successfully.")

        except Exception as exc:
            update_save_controls()
            notify(
                f"Could not save project information: {exc}",
                error=True,
            )

    def discard_changes(e=None):
        if not has_changes():
            return

        reload_info_file()
        notify("Unsaved changes discarded.")

    def restore_previous(e=None):
        try:
            if not info_path.is_file():
                raise FileNotFoundError(
                    "Project information file does not exist."
                )

            current_hash = hashlib.sha256(
                info_path.read_bytes()
            ).hexdigest()

            if current_hash != document_hash:
                raise RuntimeError(
                    "The project information file was modified externally. "
                    "Reload it before restoring the backup."
                )

            restore_registered_backup(
                path,
                info_path,
                expected_current_sha256=document_hash,
            )

            reload_info_file()

            notify("Previous project information restored.")

        except Exception as exc:
            notify(str(exc), error=True)
            update_save_controls()

    save_button.on_click = save_changes
    discard_button.on_click = discard_changes
    restore_button.on_click = restore_previous

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            title("Project Informations", 30),

            ft.Row(
                spacing=10,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.MENU_BOOK,
                        tooltip="Documentation",
                        icon_color=theme.ACCENT,
                        on_click=lambda e: (
                            show_documentation()
                            if show_documentation else None
                        ),
                    ),

                    action_button(
                        "Back to Guard",
                        lambda e: open_project(path),
                    ),
                ],
            ),
        ],
    )

    information_column = ft.Column(
        spacing=14,
        expand=True,
        controls=[
            name_field,
            description_field,
            dev_notes_field,
            voice_credit_field,
        ],
    )

    portrait = ft.Container(
        expand=True,
        border_radius=12,
        alignment=ft.Alignment(0, 0),
        padding=12,
        content=get_image(
            portrait_path,
            700,
            750,
        ),
    )

    footer = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            status_text,
            ft.Row(
                spacing=8,
                controls=[
                    discard_button,
                    restore_button,
                    save_button,
                ],
            ),
        ],
    )

    page.add(
        ft.Column(
            expand=True,
            spacing=18,
            controls=[
                header,
                ft.Divider(color=theme.BUTTON),
                ft.Row(
                    expand=True,
                    spacing=24,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Container(
                            expand=3,
                            content=information_column,
                        ),
                        ft.Container(
                            expand=2,
                            content=portrait,
                        ),
                    ],
                ),
                footer,
            ],
        )
    )

    update_save_controls()
    page.update()