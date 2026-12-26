import flet as ft
import shutil
import re
import json
import copy
import hashlib
import math
import os
import tempfile
import atexit
import uuid
from pathlib import Path

from core.backup_manager import register_backup, get_registered_backup_for_source, restore_registered_backup
from core.localization_manager import translate
from components.common import action_button, title
from views.audio.audio_player import make_audio_player
import theme


AUDIO_EXTENSIONS = {
    ".ogg",
    ".mp3",
    ".wav",
    ".flac",
    ".m4a",
}


def render_audio(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
    project_path = Path(project_path).resolve()

    audio_cache_dir = Path(
        tempfile.mkdtemp(prefix="ucg_audio_cache_")
    )

    atexit.register(
        shutil.rmtree,
        audio_cache_dir,
        ignore_errors=True,
    )


    def make_audio_cache_copy(audio_file):
        cached_file = (
            audio_cache_dir
            / f"{uuid.uuid4().hex}{audio_file.suffix.lower()}"
        )

        shutil.copy2(audio_file, cached_file)

        return cached_file

    page.clean()
    page.scroll = None

    file_picker = ft.FilePicker()

    voiceline_types = {
        "Selection": "voc_selection_",
        "Death": "voc_die_",
        "Game Over": "voc_gameover_",
        "Victory": "voc_victory_",
    }

    voiceline_type_dropdown = ft.Dropdown(
        label=translate("audio.voiceline_type"),
        value="Death",
        options=[
            ft.dropdown.Option(name)
            for name in voiceline_types
        ],
        dense=True,
        width=200,
        border_color=theme.ACCENT,
        bgcolor=theme.BACKGROUND,
        focused_border_color=theme.ACCENT,
    )

    selected_category = "voicelines"
    selected_audio = None

    current_playback_position = 0.0

    audio_replace_button = ft.Button(
        content=translate("audio.replace_audio"),
        icon=ft.Icons.UPLOAD_FILE,
        bgcolor=theme.BUTTON,
        color=theme.TEXT,
        disabled=True,
    )

    audio_restore_button = ft.Button(
        content=translate("common.restore_previous"),
        icon=ft.Icons.HISTORY,
        bgcolor=theme.BUTTON,
        color=theme.TEXT,
        disabled=True,
    )

    def handle_player_position_change(position):
        nonlocal current_playback_position
        current_playback_position = max(0.0, float(position))

    content_column = ft.Column(
        spacing=14,
        expand=True,
    )

    audio_list = ft.Column(
        spacing=5,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    player_container = ft.Container(
        bgcolor=theme.PANEL,
        border_radius=10,
        padding=20,
        expand=True,
        content=make_audio_player(),
    )

    subtitle_entries = []
    subtitle_original_entries = []
    subtitle_file_path = None

    subtitle_column = ft.Column(
        spacing=12,
    )

    subtitle_status = ft.Text(
        translate("audio.select_a_voiceline_to_edit_its"),
        color=theme.MUTED,
        size=12,
    )

    def remove_trailing_commas(text):
        result = []
        inside_string = False
        escaped = False

        index = 0

        while index < len(text):
            char = text[index]

            if inside_string:
                result.append(char)

                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    inside_string = False

            else:
                if char == '"':
                    inside_string = True
                    result.append(char)

                elif char == ",":
                    next_index = index + 1

                    while (
                        next_index < len(text)
                        and text[next_index].isspace()
                    ):
                        next_index += 1

                    if (
                        next_index < len(text)
                        and text[next_index] in "}]"
                    ):
                        index += 1
                        continue

                    result.append(char)

                else:
                    result.append(char)

            index += 1

        return "".join(result)

    def load_subtitles(audio_file):
        nonlocal subtitle_entries
        nonlocal subtitle_original_entries, subtitle_file_path

        subtitle_entries = []
        subtitle_original_entries = []

        subtitle_file = audio_file.with_suffix(".txt")
        subtitle_file_path = subtitle_file

        if not subtitle_file.is_file():
            subtitle_status.value = translate("audio.subtitle_file_not_found")
            subtitle_original_entries = []
            subtitle_status.color = theme.MUTED
            return

        try:
            raw_data = subtitle_file.read_text(encoding="utf-8")

            data = json.loads(
                remove_trailing_commas(raw_data)
            )

            if not isinstance(data, list):
                raise ValueError(translate("audio.subtitle_data_must_be_a_json"))

            for entry in data:
                if (
                    not isinstance(entry, list)
                    or len(entry) != 2
                    or not isinstance(entry[0], str)
                    or isinstance(entry[1], bool)
                    or not isinstance(entry[1], (int, float))
                ):
                    raise ValueError(translate("audio.invalid_subtitle_entry"))

                subtitle_entries.append({
                    "text": entry[0],
                    "timestamp": str(entry[1]),
                })

            subtitle_status.value = translate("audio.subtitles_loaded")
            subtitle_status.color = theme.ACCENT
            subtitle_original_entries = copy.deepcopy(subtitle_entries)

        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            subtitle_entries = []
            subtitle_status.value = translate("audio.invalid_subtitles_exc", exc=exc)
            subtitle_status.color = ft.Colors.RED


    def render_subtitle_entries(refresh=False):
        subtitle_column.controls.clear()

        if not subtitle_entries:
            subtitle_column.controls.append(
                ft.Text(
                    translate("audio.no_subtitles_added_yet"),
                    color=theme.MUTED,
                    size=13,
                )
            )

        for index, entry in enumerate(subtitle_entries):
            text_field = ft.TextField(
                label=translate("audio.dialogue"),
                value=entry["text"],
                multiline=True,
                min_lines=1,
                max_lines=3,
                expand=True,
                on_change=lambda e, i=index: update_subtitle_text(
                    i,
                    e.control.value,
                ),
            )

            timestamp_field = ft.TextField(
                label=translate("audio.timestamp_seconds"),
                value=entry["timestamp"],
                width=150,
                disabled=(index == 0),
                keyboard_type=ft.KeyboardType.NUMBER,
                on_change=lambda e, i=index: update_subtitle_timestamp(
                    i,
                    e.control.value,
                ),
            )

            capture_button = ft.IconButton(
                icon=ft.Icons.MY_LOCATION,
                tooltip=translate("audio.capture_current_playback_position"),
                disabled=(index == 0),
                on_click=lambda e, i=index: capture_subtitle_timestamp(i),
            )

            remove_button = ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_color=theme.MUTED if index == 0 else ft.Colors.RED,
                tooltip=(
                    translate("audio.the_first_subtitle_cannot_be_removed")
                    if index == 0
                    else translate("audio.remove_subtitle")
                ),
                disabled=(index == 0),
                on_click=lambda e, i=index: remove_subtitle(i),
            )

            subtitle_column.controls.append(
                ft.Container(
                    bgcolor=theme.BUTTON,
                    border_radius=8,
                    padding=12,
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Text(
                                translate("audio.subtitle_value", value=index + 1),
                                color=theme.TEXT,
                                weight=ft.FontWeight.BOLD,
                                size=13,
                            ),
                            text_field,
                            ft.Row(
                                spacing=6,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    timestamp_field,
                                    capture_button,
                                    remove_button,
                                ],
                            ),
                        ],
                    ),
                )
            )

        if refresh and subtitle_editor.page is not None:
            subtitle_editor.update()
            update_subtitle_buttons()


    def update_subtitle_text(index, value):
        subtitle_entries[index]["text"] = value
        update_subtitle_buttons()

    def update_subtitle_timestamp(index, value):
        subtitle_entries[index]["timestamp"] = value
        update_subtitle_buttons()

    def capture_subtitle_timestamp(index):
        subtitle_entries[index]["timestamp"] = (
            f"{round(current_playback_position, 1):g}"
        )

        render_subtitle_entries(refresh=True)

    def remove_subtitle(index):
        if index == 0:
            return

        subtitle_entries.pop(index)
        render_subtitle_entries(refresh=True)


    
    def subtitles_have_changes():
        return subtitle_entries != subtitle_original_entries


    def has_unsaved_changes():
        return subtitles_have_changes()


    def update_subtitle_buttons():
        has_changes = subtitles_have_changes()
        has_backup = False

        if subtitle_file_path is not None and subtitle_file_path.is_file():
            try:
                backup = get_registered_backup_for_source(
                    project_path,
                    subtitle_file_path,
                )

                if backup is not None:
                    current_hash = hashlib.sha256(
                        subtitle_file_path.read_bytes()
                    ).hexdigest()

                    has_backup = (
                        backup["sha256"] != current_hash
                        and backup["path"].is_file()
                    )

            except (OSError, ValueError, KeyError, TypeError):
                has_backup = False

        states = [
            (subtitle_save_button, has_changes),
            (subtitle_discard_button, has_changes),
            (subtitle_restore_button, has_backup),
        ]

        for button, enabled in states:
            button.disabled = not enabled

            button.bgcolor = (
                theme.BUTTON if enabled else theme.DISABLED_BUTTON
            )

            button.color = (
                theme.TEXT if enabled else theme.DISABLED_TEXT
            )


    def validate_subtitles():
        if not subtitle_entries:
            return []

        result = []

        for index, entry in enumerate(subtitle_entries):
            text = entry["text"]
            timestamp_text = entry["timestamp"].strip()

            if not timestamp_text:
                raise ValueError(
                    translate("audio.subtitle_value_has_no_timestamp", value=index + 1)
                )

            try:
                timestamp = float(timestamp_text)
            except ValueError:
                raise ValueError(
                    translate("audio.subtitle_value_has_an_invalid_timestamp", value=index + 1)
                )

            if not math.isfinite(timestamp) or timestamp < 0:
                raise ValueError(
                    translate("audio.subtitle_value_has_an_invalid_timestamp", value=index + 1)
                )

            if index == 0 and timestamp != 0:
                raise ValueError(
                    translate("audio.the_first_subtitle_must_have_timestamp")
                )

            result.append([
                text,
                int(timestamp) if timestamp.is_integer() else timestamp,
            ])

        return result


    def save_subtitles(e=None):
        nonlocal subtitle_original_entries

        if subtitle_file_path is None:
            return

        try:
            data = validate_subtitles()

            serialized = json.dumps(
                data,
                ensure_ascii=False,
                indent=4,
            )

            new_content = serialized.encode("utf-8")

            # Back up the previous file before replacing it.
            if subtitle_file_path.is_file():
                old_content = subtitle_file_path.read_bytes()

                digest = hashlib.sha256(old_content).hexdigest()

                backup_path = (
                    project_path / f"ucg_subtitles_{digest}.bak"
                )

                if not backup_path.exists():
                    backup_path.write_bytes(old_content)

                register_backup(
                    project_path,
                    backup_path,
                    source_path=subtitle_file_path,
                )

            # Write atomically to avoid leaving a partially written file.
            temp_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    mode="wb",
                    dir=subtitle_file_path.parent,
                    prefix=".subtitle_",
                    suffix=".tmp",
                    delete=False,
                ) as temp_file:
                    temp_file.write(new_content)
                    temp_path = Path(temp_file.name)

                os.replace(temp_path, subtitle_file_path)

            finally:
                if temp_path is not None and temp_path.exists():
                    temp_path.unlink()

            subtitle_original_entries = copy.deepcopy(subtitle_entries)

            subtitle_status.value = translate("audio.subtitles_saved")
            subtitle_status.color = theme.ACCENT

            update_subtitle_buttons()
            page.update()

            notify(translate("audio.subtitles_saved"))

        except Exception as exc:
            subtitle_status.value = translate("audio.could_not_save_subtitles_exc", exc=exc)
            subtitle_status.color = ft.Colors.RED

            page.update()
            notify(str(exc), error=True)


    def discard_subtitle_changes(e=None):
        nonlocal subtitle_entries

        subtitle_entries = copy.deepcopy(subtitle_original_entries)

        render_subtitle_entries(refresh=True)

        subtitle_status.value = translate("audio.changes_discarded")
        subtitle_status.color = theme.MUTED

        update_subtitle_buttons()
        page.update()


    def restore_previous_subtitles(e=None):
        if subtitle_file_path is None:
            return

        try:
            backup = get_registered_backup_for_source(
                project_path,
                subtitle_file_path,
            )

            if backup is None:
                notify(translate("audio.no_previous_subtitle_backup_found"), error=True)
                return

            restore_registered_backup(
                project_path,
                subtitle_file_path,
            )

            load_subtitles(selected_audio)
            render_subtitle_entries(refresh=True)

            subtitle_status.value = translate("audio.previous_subtitles_restored")
            subtitle_status.color = theme.ACCENT

            update_subtitle_buttons()
            page.update()

            notify(translate("audio.previous_subtitles_restored"))

        except Exception as exc:
            notify(
                translate("audio.could_not_restore_subtitles_exc", exc=exc),
                error=True,
            )


    def add_subtitle(e=None):
        if not subtitle_entries:
            subtitle_entries.append({
                "text": "",
                "timestamp": "0",
            })
        else:
            subtitle_entries.append({
                "text": "",
                "timestamp": "",
            })

        render_subtitle_entries(refresh=True)

    
    subtitle_save_button = ft.Button(
        content=translate("common.save"),
        icon=ft.Icons.SAVE,
        bgcolor=theme.BUTTON,
        color=theme.TEXT,
        disabled=True,
        on_click=save_subtitles,
    )

    subtitle_discard_button = ft.Button(
        content=translate("common.discard"),
        icon=ft.Icons.UNDO,
        bgcolor=theme.BUTTON,
        color=theme.TEXT,
        disabled=True,
        on_click=discard_subtitle_changes,
    )

    subtitle_restore_button = ft.Button(
        content=translate("common.restore_previous"),
        icon=ft.Icons.HISTORY,
        bgcolor=theme.BUTTON,
        color=theme.TEXT,
        disabled=True,
        on_click=restore_previous_subtitles,
    )

    subtitle_editor = ft.Container(
        bgcolor=theme.PANEL,
        border_radius=10,
        padding=16,
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(
                            translate("audio.subtitle_editor"),
                            color=theme.TEXT,
                            size=16,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Button(
                            content=translate("audio.add_subtitle"),
                            icon=ft.Icons.ADD,
                            bgcolor=theme.BUTTON,
                            color=theme.TEXT,
                            on_click=add_subtitle,
                        ),
                    ],
                ),
                subtitle_status,

                ft.Row(
                    spacing=8,
                    wrap=True,
                    controls=[
                        subtitle_save_button,
                        subtitle_discard_button,
                        subtitle_restore_button,
                    ],
                ),

                ft.Divider(color=theme.BUTTON),
                subtitle_column,
            ],
        ),
    )

    def make_audio_content(audio_file, show_subtitles=True):
        cached_audio = (
            make_audio_cache_copy(audio_file)
            if audio_file else None
        )

        controls = [
            make_audio_player(
                audio_source=str(cached_audio) if cached_audio else None,
                filename=audio_file.name if audio_file else None,
                on_position_change=handle_player_position_change,
                loop=(selected_category == "misc"),
            )
        ]

        if show_subtitles and audio_file:
            load_subtitles(audio_file)
            render_subtitle_entries()
            controls.append(subtitle_editor)

        return ft.Column(
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            controls=controls,
        )


    def get_audio_files(category):
        if category == "misc":
            audio_file = project_path / "talksound.ogg"

            if audio_file.is_file():
                return [audio_file]

            return []

        audio_folder = project_path / category

        if not audio_folder.is_dir():
            return []

        return sorted(
            (
                path
                for path in audio_folder.rglob("*")
                if path.is_file()
                and path.suffix.lower() in AUDIO_EXTENSIONS
            ),
            key=lambda path: str(path).lower(),
        )


    async def add_voiceline(e):
        try:
            selected_type = voiceline_type_dropdown.value

            if selected_type not in voiceline_types:
                notify(translate("audio.please_select_a_voiceline_type"), error=True)
                return

            selected_files = await file_picker.pick_files(
                dialog_title=translate("audio.select_voiceline_audio"),
                allow_multiple=False,
                allowed_extensions=["ogg"],
            )

            if not selected_files:
                return

            source_file = Path(selected_files[0].path)

            if not source_file.is_file():
                notify(translate("audio.selected_audio_file_does_not_exist"), error=True)
                return

            if source_file.suffix.lower() != ".ogg":
                notify(translate("audio.only_ogg_files_are_supported"), error=True)
                return

            voicelines_folder = project_path / "voicelines"
            voicelines_folder.mkdir(parents=True, exist_ok=True)

            prefix = voiceline_types[selected_type]

            existing_numbers = []

            for path in voicelines_folder.rglob("*"):
                if not path.is_file():
                    continue

                match = re.fullmatch(
                    re.escape(prefix) + r"(\d+)\.ogg",
                    path.name,
                    re.IGNORECASE,
                )

                if match:
                    existing_numbers.append(int(match.group(1)))

            next_number = 1

            while next_number in existing_numbers:
                next_number += 1

            filename = f"{prefix}{next_number:02d}.ogg"

            destination = voicelines_folder / filename
            subtitle_file = destination.with_suffix(".txt")

            if destination.exists() or subtitle_file.exists():
                notify(
                    translate("audio.a_file_with_the_generated_name"),
                    error=True,
                )
                return

            shutil.copy2(source_file, destination)

            try:
                subtitle_file.write_text("[]", encoding="utf-8")
            except Exception:
                destination.unlink(missing_ok=True)
                raise

            render_category("voicelines")

            # select the newly created audio
            select_audio(destination)

            page.update()

            notify(translate("audio.voiceline_added_filename", filename=filename))

        except Exception as exc:
            notify(str(exc), error=True)
            

    def select_audio(audio_file):
        nonlocal selected_audio, current_playback_position

        selected_audio = audio_file
        current_playback_position = 0.0

        player_container.content = make_audio_content(
            audio_file,
            show_subtitles=(selected_category == "voicelines"),
        )

        render_audio_list()

        if player_container.page is not None:
            player_container.update()

        update_subtitle_buttons()
        update_audio_buttons()

    
    
    def update_audio_buttons():
        has_backup = False

        if selected_audio is not None and selected_audio.is_file():
            try:
                backup = get_registered_backup_for_source(
                    project_path,
                    selected_audio,
                )

                if backup is not None:
                    current_hash = hashlib.sha256(
                        selected_audio.read_bytes()
                    ).hexdigest()

                    has_backup = (
                        backup["sha256"] != current_hash
                        and backup["path"].is_file()
                    )

            except (OSError, ValueError, KeyError, TypeError):
                has_backup = False

        states = [
            (audio_replace_button, selected_audio is not None),
            (audio_restore_button, has_backup),
        ]

        for button, enabled in states:
            button.disabled = not enabled

            button.bgcolor = (
                theme.BUTTON if enabled else theme.DISABLED_BUTTON
            )

            button.color = (
                theme.TEXT if enabled else theme.DISABLED_TEXT
            )


    async def replace_selected_audio(e=None):
        if selected_audio is None:
            return

        destination = selected_audio

        try:
            allowed_extension = destination.suffix.lower().lstrip(".")

            selected_files = await file_picker.pick_files(
                dialog_title=translate("audio.select_replacement_audio"),
                allow_multiple=False,
                allowed_extensions=[allowed_extension],
            )

            if not selected_files:
                return

            source = Path(selected_files[0].path)

            if not source.is_file():
                notify(translate("audio.selected_audio_file_does_not_exist"), error=True)
                return

            if source.resolve() == destination.resolve():
                notify(translate("audio.the_selected_file_is_already_in"))
                return

            if source.suffix.lower() != destination.suffix.lower():
                notify(
                    translate("audio.the_replacement_file_must_have_the"),
                    error=True,
                )
                return

            old_content = destination.read_bytes()
            new_content = source.read_bytes()

            if not new_content:
                notify(translate("audio.the_selected_audio_file_is_empty"), error=True)
                return

            # create a backup associated with this exact audio file
            relative_path = destination.relative_to(project_path).as_posix()

            source_hash = hashlib.sha256(
                relative_path.encode("utf-8")
            ).hexdigest()[:16]

            content_hash = hashlib.sha256(old_content).hexdigest()

            backup_path = (
                project_path
                / f"ucg_audio_{source_hash}_{content_hash}.bak"
            )

            if backup_path.exists():
                if backup_path.read_bytes() != old_content:
                    raise RuntimeError(
                        translate("audio.an_existing_backup_has_unexpected_content")
                    )
            else:
                backup_path.write_bytes(old_content)

            register_backup(
                project_path,
                backup_path,
                source_path=destination,
            )

            temporary_path = None

            try:
                descriptor, temporary_name = tempfile.mkstemp(
                    prefix=".ucg_audio_",
                    suffix=".tmp",
                    dir=destination.parent,
                )

                temporary_path = Path(temporary_name)

                with os.fdopen(descriptor, "wb") as temp_file:
                    temp_file.write(new_content)
                    temp_file.flush()
                    os.fsync(temp_file.fileno())

                original_mode = destination.stat().st_mode
                os.chmod(temporary_path, original_mode)

                if temporary_path.read_bytes() != new_content:
                    raise RuntimeError(
                        translate("audio.replacement_file_verification_failed")
                    )

                os.replace(temporary_path, destination)
                temporary_path = None

            finally:
                if (
                    temporary_path is not None
                    and temporary_path.exists()
                ):
                    temporary_path.unlink()

            select_audio(destination)

            update_audio_buttons()
            page.update()

            notify(translate("audio.audio_replaced_name", name=destination.name))

        except Exception as exc:
            if selected_audio is not None and selected_audio.is_file():
                select_audio(selected_audio)
                page.update()

            notify(
                translate("audio.could_not_replace_audio_exc", exc=exc),
                error=True,
            )


    async def restore_previous_audio(e=None):
        if selected_audio is None:
            return

        audio_file = selected_audio

        try:
            backup = get_registered_backup_for_source(
                project_path,
                audio_file,
            )

            if backup is None:
                notify(translate("audio.no_previous_audio_backup_found"), error=True)
                return

            restore_registered_backup(
                project_path,
                audio_file,
            )

            select_audio(audio_file)

            update_audio_buttons()
            page.update()

            notify(translate("audio.previous_audio_restored_name", name=audio_file.name))

        except Exception as exc:
            if selected_audio is not None and selected_audio.is_file():
                select_audio(selected_audio)
                page.update()

            notify(
                translate("audio.could_not_restore_audio_exc", exc=exc),
                error=True,
            )

    audio_replace_button.on_click = replace_selected_audio
    audio_restore_button.on_click = restore_previous_audio


    def delete_selected_voiceline(e=None):
        nonlocal selected_audio

        if selected_audio is None:
            return

        audio_file = selected_audio
        subtitle_file = audio_file.with_suffix(".txt")

        try:
            # remove the audio from the player before deleting it
            player_container.content = make_audio_player()

            if player_container.page is not None:
                player_container.update()

            audio_file.unlink()

            if subtitle_file.is_file():
                subtitle_file.unlink()

            selected_audio = None

            render_category("voicelines")

            notify(translate("audio.voiceline_removed_name", name=audio_file.name))

        except Exception as exc:
            notify(
                translate("audio.could_not_remove_voiceline_exc", exc=exc),
                error=True,
            )


    def confirm_remove_voiceline(e=None):
        if selected_audio is None:
            return

        audio_name = selected_audio.name

        dialog = ft.AlertDialog(
            bgcolor=theme.BACKGROUND,
            modal=True,
            title=ft.Text(translate("audio.remove_voiceline")),
            content=ft.Text(
                translate("audio.are_you_sure_you_want_to", audio_name=audio_name)
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=lambda e: page.pop_dialog(),
                    style=ft.ButtonStyle(
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ),
                ft.TextButton(
                    translate("common.remove"),
                    style=ft.ButtonStyle(
                        bgcolor=theme.DANGER,
                        color=theme.DANGER_TEXT,
                    ),
                    on_click=lambda e: (
                        page.pop_dialog(),
                        delete_selected_voiceline(),
                    ),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        page.show_dialog(dialog)


    def render_audio_list():
        audio_list.controls.clear()

        files = get_audio_files(selected_category)

        if not files:
            audio_list.controls.append(
                ft.Container(
                    padding=15,
                    content=ft.Text(
                        translate("audio.no_audio_files_found"),
                        color=theme.MUTED,
                        size=13,
                    ),
                )
            )
            return

        for audio_file in files:
            base_folder = (
                project_path
                if selected_category == "misc"
                else project_path / selected_category
            )

            relative_path = audio_file.relative_to(base_folder)

            is_selected = audio_file == selected_audio

            audio_list.controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(
                        horizontal=12,
                        vertical=10,
                    ),
                    border_radius=8,
                    bgcolor=theme.ACCENT if is_selected else theme.BUTTON,
                    ink=True,
                    on_click=lambda e, path=audio_file: select_audio(path),
                    content=ft.Column(
                        spacing=3,
                        controls=[
                            ft.Text(
                                audio_file.name,
                                color=theme.TEXT,
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                str(relative_path.parent)
                                if str(relative_path.parent) != "."
                                else " ",
                                color=theme.MUTED,
                                size=11,
                            ),
                        ],
                    ),
                )
            )

    def category_button(key, label):
        return ft.Container(
            padding=ft.Padding.symmetric(
                horizontal=15,
                vertical=10,
            ),
            border_radius=8,
            bgcolor=(
                theme.ACCENT
                if selected_category == key
                else theme.BUTTON
            ),
            ink=True,
            on_click=lambda e, k=key: render_category(k),
            content=ft.Text(
                label,
                color=theme.TEXT,
                size=13,
                weight=ft.FontWeight.BOLD,
            ),
        )


    def render_category(category):
        nonlocal selected_category, selected_audio
        nonlocal current_playback_position

        selected_category = category
        selected_audio = None

        category_navigation.controls = [
            category_button(key, label)
            for key, label in categories.items()
        ]

        audio_files = get_audio_files(category)

        if audio_files:
            audio_file = audio_files[0]
            selected_audio = audio_file
            current_playback_position = 0.0

            player_container.content = make_audio_content(
                audio_file,
                show_subtitles=(category == "voicelines"),
            )

        else:
            current_playback_position = 0.0

            player_container.content = make_audio_player()

        audio_list.controls.clear()
        render_audio_list()

        controls = []

        if category == "voicelines":
            controls.append(
                ft.Row(
                    spacing=10,
                    wrap=True,
                    controls=[
                        voiceline_type_dropdown,

                        ft.Button(
                            content=translate("audio.add_voiceline"),
                            icon=ft.Icons.ADD,
                            bgcolor=theme.BUTTON,
                            color=theme.TEXT,
                            on_click=add_voiceline,
                        ),

                        ft.Button(
                            content=translate("audio.remove_voiceline"),
                            icon=ft.Icons.DELETE_OUTLINE,
                            bgcolor=theme.DANGER,
                            color=theme.DANGER_TEXT,
                            disabled=(selected_audio is None),
                            on_click=confirm_remove_voiceline,
                        ),
                    ],
                )
            )
        audio_replace_button.content = {
            "voicelines": translate("audio.replace_voiceline"),
            "songs": translate("audio.replace_song"),
            "misc": translate("audio.replace_audio"),
        }[category]

        controls.append(
            ft.Row(
                spacing=10,
                wrap=True,
                controls=[
                    audio_replace_button,
                    audio_restore_button,
                ],
            )
        )

        audio_layout_row = ft.Row(
            spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            expand=True,
            controls=[
                ft.Container(
                    width=300,
                    bgcolor=theme.PANEL,
                    border_radius=10,
                    padding=12,
                    content=ft.Column(
                        spacing=10,
                        expand=True,
                        controls=[
                            ft.Text(
                                f"{categories[category]} ({len(audio_files)})",
                                color=theme.TEXT,
                                size=15,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Divider(color=theme.BUTTON),
                            audio_list,
                        ],
                    ),
                ),
                player_container,
            ],
        )

        controls.append(audio_layout_row)

        content_column.controls = controls

    categories = {
        "voicelines": translate("audio.voicelines"),
        "songs": translate("audio.songs"),
        "misc": translate("audio.misc"),
    }

    category_navigation = ft.Row(
        spacing=8,
        wrap=True,
        controls=[
            category_button(key, label)
            for key, label in categories.items()
        ],
    )

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            title(translate("audio.audio_editor"), 30),

            ft.Row(
                spacing=10,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.MENU_BOOK,
                        tooltip=translate("common.documentation"),
                        icon_color=theme.ACCENT,
                        on_click=lambda e: (
                            show_documentation(has_unsaved_changes)
                            if show_documentation else None
                        ),
                    ),

                    ft.IconButton(
                        icon=ft.Icons.QUEUE_MUSIC,
                        tooltip=translate("playlist.playlists"),
                        icon_color=theme.ACCENT,
                        on_click=lambda e: (
                            show_playlist(has_unsaved_changes)
                            if show_playlist else None
                        ),
                    ),

                    action_button(
                        translate("common.back_to_guard"),
                        lambda e: open_project(project_path),
                    ),
                ],
            ),
        ],
    )

    root_layout = ft.Column(
        expand=True,
        spacing=18,
        controls=[
            header,
            ft.Divider(color=theme.BUTTON),
            category_navigation,
            ft.Divider(color=theme.BUTTON),
            content_column,
        ],
    )

    render_category(selected_category)

    page.add(root_layout)
    page.update()

    update_subtitle_buttons()
    update_audio_buttons()