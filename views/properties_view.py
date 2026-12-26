import json
import flet as ft
import hashlib
import flet_video as ftv
import asyncio

from pathlib import Path

from components.common import action_button, title
from core.backup_manager import get_registered_backup_for_source, restore_registered_backup
from core.properties_parser import parse_properties_file
from core.properties_serializer import save_properties_file
from core.properties_definitions import PROPERTY_CATEGORIES, get_property_definition
from core.properties_state import load_properties_state, merge_properties_state, save_properties_state, SPOILER_STATE_FILENAME
from core.localization_manager import translate
from views.properties.dialogue_editors import make_dialogue_single_editor, make_dialogue_list_editor, get_speaker_icon
from views.properties.audio_editors import make_audio_editor, make_music_list_editor
from views.properties.fld_editor import make_fld_editor
from views.properties.ability_editor import make_ability_editor
import theme


def show_properties(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
    path = Path(project_path).resolve()

    properties_path = path / "properties.txt"

    spoiler_directory = path / "SPOILERS"
    spoiler_properties_path = (
        spoiler_directory / "spoiler_properties.txt"
    )

    audio_lock = asyncio.Lock()

    audio_player = ftv.Video(
        playlist=[],
        autoplay=False,
        controls=None,
        width=1,
        height=1,
        volume=100,
    )

    music_loop_cache = {}
    current_audio_path = None

    page.clean()
    page.scroll = ft.ScrollMode.AUTO

    try:
        # main properties document
        document = parse_properties_file(properties_path)

        properties_state = load_properties_state(path)

        properties_state = merge_properties_state(
            document,
            properties_state,
        )

        # spoiler properties document
        if not spoiler_properties_path.is_file():
            spoiler_directory.mkdir(parents=True, exist_ok=True)

            spoiler_properties_path.write_text(
                "{}\n",
                encoding="utf-8",
            )

        spoiler_document = parse_properties_file(
            spoiler_properties_path
        )

        spoiler_state = load_properties_state(
            path,
            filename=SPOILER_STATE_FILENAME,
        )

        spoiler_state = merge_properties_state(
            spoiler_document,
            spoiler_state,
        )

    except Exception as exc:
        notify(str(exc), error=True)
        open_project(path)
        return

    # keep both documents accessible
    documents = {
        "properties": document,
        "spoilers": spoiler_document,
    }

    document_paths = {
        "properties": properties_path,
        "spoilers": spoiler_properties_path,
    }

    document_hashes = {
        "properties": hashlib.sha256(
            properties_path.read_bytes()
        ).hexdigest(),

        "spoilers": hashlib.sha256(
            spoiler_properties_path.read_bytes()
        ).hexdigest(),
    }

    original_data = {
        key: json.loads(
            json.dumps(doc.data, ensure_ascii=False)
        )
        for key, doc in documents.items()
    }

    disabled_properties = {
        "properties": set(
            properties_state["disabled_properties"]
        ),
        "spoilers": set(
            spoiler_state["disabled_properties"]
        ),
    }

    disabled_fld_parameters = set(
        properties_state["disabled_fld_parameters"]
    )

    original_disabled_properties = {
        key: set(values)
        for key, values in disabled_properties.items()
    }

    original_disabled_fld_parameters = set(
        disabled_fld_parameters
    )

    invalid_fields = set()

    dirty_documents = set()

    dirty = False
    selected_category = "general"

    categories = dict(PROPERTY_CATEGORIES)
    dirty = bool(dirty_documents)

    # determine whether either document contains unknown properties
    if any(
        get_property_definition(name) is None
        for name in document.data
    ) or any(
        get_property_definition(name) is None
        for name in spoiler_document.data
    ):
        categories["unknown"] = translate("common.unknown")

    categories = dict(PROPERTY_CATEGORIES)

    if any(
        get_property_definition(name) is None
        for name in document.data
    ):
        categories["unknown"] = translate("common.unknown")

    content_column = ft.Column(
        spacing=14,
        expand=True,
    )

    status_text = ft.Text(
        translate("common.unsaved_changes") if dirty else translate("common.all_changes_saved"),
        color=theme.ACCENT if dirty else theme.MUTED,
        size=12,
    )

    save_button = ft.Button(
        content=translate("common.save_changes"),
        icon=ft.Icons.SAVE,
        bgcolor=theme.DISABLED_BUTTON,
        color=theme.DISABLED_TEXT,
        disabled=True,
    )

    discard_button = ft.Button(
        content=translate("common.discard_changes"),
        icon=ft.Icons.UNDO,
        bgcolor=theme.DISABLED_BUTTON,
        color=theme.DISABLED_TEXT,
        disabled=True,
    )

    restore_button = ft.Button(
        content=translate("common.restore_previous"),
        icon=ft.Icons.RESTORE,
        bgcolor=theme.DISABLED_BUTTON,
        color=theme.DISABLED_TEXT,
        disabled=True,
    )

    
    def get_document_key(category=None):
        category = category or selected_category

        return (
            "spoilers"
            if category == "spoilers"
            else "properties"
        )


    def get_document_for_property(name):
        category = get_property_category(name)
        key = get_document_key(category)

        return documents[key]


    def get_disabled_properties(category=None):
        key = get_document_key(category)

        return disabled_properties[key]


    def mark_dirty(category=None):
        nonlocal dirty

        key = get_document_key(category)

        dirty_documents.add(key)
        dirty = True

        update_save_button()


    def update_save_controls():
        has_invalid_fields = any(
            field.split(".", 1)[0]
            not in get_disabled_properties(
                get_property_category(
                    field.split(".", 1)[0]
                )
            )
            for field in invalid_fields
        )

        key = get_document_key(selected_category)
        current_path = document_paths[key]

        try:
            current_hash = hashlib.sha256(
                current_path.read_bytes()
            ).hexdigest()

            backup = get_registered_backup_for_source(
                path,
                current_path,
            )

            has_backup = bool(
                backup
                and backup.get("sha256") != current_hash
                and Path(
                    path / backup["filename"]
                ).is_file()
            )

        except (OSError, KeyError, TypeError):
            has_backup = False

        save_button.disabled = (
            not dirty or has_invalid_fields
        )

        discard_button.disabled = not dirty
        restore_button.disabled = not has_backup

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


    def update_save_button():
        update_save_controls()
    

    def has_unsaved_changes():
        if invalid_fields:
            return True

        if dirty_documents:
            return True

        # detect changes in document data
        for key, current_document in documents.items():
            if current_document.data != original_data[key]:
                return True

        # detect changes in property activation states
        for key, current_disabled in disabled_properties.items():
            if current_disabled != original_disabled_properties[key]:
                return True

        # detect changes in FLD parameter activation states
        if disabled_fld_parameters != original_disabled_fld_parameters:
            return True

        return False

    
    def reload_properties_document():
        nonlocal selected_category
        nonlocal document
        nonlocal spoiler_document
        nonlocal dirty

        document = parse_properties_file(properties_path)

        properties_state = load_properties_state(path)

        properties_state = merge_properties_state(
            document,
            properties_state,
        )

        spoiler_document = parse_properties_file(
            spoiler_properties_path
        )

        spoiler_state = load_properties_state(
            path,
            filename=SPOILER_STATE_FILENAME,
        )

        spoiler_state = merge_properties_state(
            spoiler_document,
            spoiler_state,
        )

        documents["properties"] = document
        documents["spoilers"] = spoiler_document
        dirty_documents.clear()

        document_hashes["properties"] = hashlib.sha256(
            properties_path.read_bytes()
        ).hexdigest()

        document_hashes["spoilers"] = hashlib.sha256(
            spoiler_properties_path.read_bytes()
        ).hexdigest()

        original_data["properties"] = json.loads(
            json.dumps(document.data, ensure_ascii=False)
        )

        original_data["spoilers"] = json.loads(
            json.dumps(spoiler_document.data, ensure_ascii=False)
        )

        disabled_properties["properties"].clear()
        disabled_properties["properties"].update(
            properties_state["disabled_properties"]
        )

        disabled_properties["spoilers"].clear()
        disabled_properties["spoilers"].update(
            spoiler_state["disabled_properties"]
        )

        disabled_fld_parameters.clear()
        disabled_fld_parameters.update(
            properties_state["disabled_fld_parameters"]
        )

        original_disabled_properties.clear()
        original_disabled_properties.update({
            key: set(values)
            for key, values in disabled_properties.items()
        })

        original_disabled_fld_parameters.clear()
        original_disabled_fld_parameters.update(
            disabled_fld_parameters
        )

        invalid_fields.clear()
        music_loop_cache.clear()

        dirty = bool(dirty_documents)

        status_text.value = (
            translate("common.unsaved_changes")
            if dirty
            else translate("common.all_changes_saved")
        )

        status_text.color = (
            theme.ACCENT
            if dirty
            else theme.MUTED
        )

        if any(
            get_property_definition(name) is None
            for doc in documents.values()
            for name in doc.data
        ):
            categories["unknown"] = translate("common.unknown")
        else:
            categories.pop("unknown", None)

        if selected_category not in categories:
            selected_category = "general"

        render_category(selected_category)

        update_save_controls()
        page.update()


    def discard_changes(e=None):
        reload_properties_document()
        notify(translate("common.unsaved_changes_discarded"))


    def restore_previous(e=None):
        try:
            key = get_document_key()
            current_path = document_paths[key]

            restore_registered_backup(
                path,
                current_path,
                expected_current_sha256=document_hashes[key],
            )

            reload_properties_document()

            notify(translate("properties.previous_properties_version_restored"))

        except Exception as exc:
            notify(str(exc), error=True)


    def get_property_category(name):
        definition = get_property_definition(name)

        if definition is None:
            return "unknown"

        return definition["category"]

    def get_property_description(name):
        definition = get_property_definition(name)

        if definition is None:
            return translate("properties.this_property_is_not_recognized_by")

        return definition.get("description", "")

    def get_value_type(value):
        if isinstance(value, bool):
            return "boolean"

        if isinstance(value, int):
            return "integer"

        if isinstance(value, float):
            return "number"

        if isinstance(value, str):
            return "string"

        if isinstance(value, list):
            return "array"

        if isinstance(value, dict):
            return "object"

        return "unknown"

    def update_property_value(name, value):
        category = get_property_category(name)
        key = get_document_key(category)

        target_document = documents[key]
        target_document.data[name] = value

        mark_dirty(category)
    
    
    def resolve_audio_path(filename):
        filename = filename.strip()

        if not filename:
            return None

        audio_path = path / "songs" / filename

        if not audio_path.is_file() and not audio_path.suffix:
            audio_path = audio_path.with_suffix(".ogg")

        return audio_path


    async def play_audio(filename, volume):
        nonlocal current_audio_path

        if not filename.strip():
            notify(translate("properties.enter_an_audio_filename_first"), error=True)
            return

        audio_path = resolve_audio_path(filename)

        if audio_path is None or not audio_path.is_file():
            notify(
                translate("properties.audio_file_not_found_audio_path", audio_path=audio_path),
                error=True,
            )
            return

        async with audio_lock:
            try:
                audio_player.volume = volume * 100

                if current_audio_path != audio_path:
                    # stop the previous audio
                    await audio_player.stop()

                    # replace the current media
                    audio_player.playlist = [
                        ftv.VideoMedia(str(audio_path))
                    ]

                    audio_player.update()

                    # explicitly select the new media
                    await audio_player.jump_to(0)

                    current_audio_path = audio_path

                await audio_player.play()

            except Exception as exc:
                notify(
                    translate("properties.could_not_play_audio_name_exc", name=type(exc).__name__, exc=exc),
                    error=True,
                )


    async def pause_audio():
        async with audio_lock:
            try:
                if current_audio_path is not None:
                    await audio_player.pause()

            except Exception as exc:
                notify(translate("properties.could_not_pause_audio_exc", exc=exc), error=True)


    async def stop_audio():
        nonlocal current_audio_path

        async with audio_lock:
            try:
                if current_audio_path is not None:
                    await audio_player.stop()
                    current_audio_path = None

            except Exception as exc:
                notify(translate("properties.could_not_stop_audio_exc", exc=exc), error=True)


    def update_audio_volume(filename, volume):
        if current_audio_path is None:
            return

        audio_path = resolve_audio_path(filename)

        # only change the volume if this is the audio currently loaded
        if audio_path == current_audio_path:
            audio_player.volume = volume * 100
            audio_player.update()


    async def back_to_guard(e):
        try:
            if current_audio_path is not None:
                await audio_player.stop()

        except Exception as exc:
            print(f"Audio cleanup error: {exc}")

        open_project(path)


    def make_property_editor(name, value, disabled=False):
        definition = get_property_definition(name) or {}
        editor_type = definition.get("editor")

        if editor_type == "dialogue_single":
            return make_dialogue_single_editor(
                project_path=path,
                value=value,
                disabled=disabled,
                on_change=lambda new_value: update_property_value(
                    name,
                    new_value,
                ),
            )

        if editor_type == "dialogue_list":
            return make_dialogue_list_editor(
                page=page,
                project_path=path,
                value=value,
                disabled=disabled,
                on_change=lambda new_value: update_property_value(
                    name,
                    new_value,
                ),
            )

        
        if editor_type == "audio":
            return make_audio_editor(
                value=value,
                disabled=disabled,
                on_change=lambda new_value: update_property_value(
                    name,
                    new_value,
                ),
                on_play=play_audio,
                on_pause=pause_audio,
                on_stop=stop_audio,
                on_volume_change=lambda filename, volume: update_audio_volume(
                    filename,
                    volume,
                ),
            )

        if editor_type == "music_list":
            return make_music_list_editor(
                value=value,
                disabled=disabled,
                on_change=lambda new_value: update_property_value(
                    name,
                    new_value,
                ),
                on_play=play_audio,
                on_pause=pause_audio,
                on_stop=stop_audio,
                loop_cache=music_loop_cache.setdefault(name, []),
            )

        if editor_type == "ability_selector":
            return make_ability_editor(
                value=value,
                project_path=path,
                disabled=disabled,
                on_change=lambda new_value: update_property_value(
                    name,
                    new_value,
                ),
            )

        if editor_type == "fld_parameters":
            def handle_fld_validity(parameter, invalid):
                field_name = f"{name}.{parameter}"

                if invalid:
                    invalid_fields.add(field_name)
                else:
                    invalid_fields.discard(field_name)

                update_save_button()

            def handle_fld_toggle(parameter, is_disabled):
                if is_disabled:
                    disabled_fld_parameters.add(parameter)
                else:
                    disabled_fld_parameters.discard(parameter)

                update_save_button()

            return make_fld_editor(
                value=value,
                disabled=disabled,
                disabled_parameters=disabled_fld_parameters,
                on_change=lambda new_value: update_property_value(
                    name,
                    new_value,
                ),
                on_validity_change=handle_fld_validity,
                on_toggle=handle_fld_toggle,
            )

        definition_type = definition.get("type")
        value_type = get_value_type(value)

        if definition_type == "boolean":
            if isinstance(value, bool):
                switch_value = value

            elif isinstance(value, str) and value.strip().casefold() in (
                "true",
                "false",
            ):
                switch_value = value.strip().casefold() == "true"

            else:
                switch_value = bool(definition.get("default", False))

            return ft.Switch(
                value=switch_value,
                disabled=disabled,
                active_color=theme.ACCENT,
                on_change=lambda e: update_property_value(
                    name,
                    e.control.value,
                ),
            )

        
        if definition_type in ("integer", "number", "string"):
            definition = get_property_definition(name) or {}

            minimum = definition.get("min")
            maximum = definition.get("max")

            field = ft.TextField(
                value=str(value),
                disabled=disabled,
                dense=True,
                text_size=14,
                border_color=theme.BUTTON,
                focused_border_color=theme.ACCENT,
                color=theme.TEXT,
                expand=True,
                input_filter=(
                    ft.InputFilter(
                        allow=True,
                        regex_string=r"^[0-9]*$",
                        replacement_string="",
                    )
                    if definition_type == "integer"
                    else None
                ),
            )

            def handle_change(e):
                raw = e.control.value.strip()

                try:
                    if definition_type == "integer":
                        int(raw)
                    elif definition_type == "number":
                        float(raw)

                    invalid_fields.discard(name)
                    field.error_text = None

                except ValueError:
                    invalid_fields.add(name)

                    field.error_text = (
                        translate("properties.this_field_cannot_be_empty")
                        if not raw
                        else translate("common.enter_a_valid_number")
                    )

                update_save_button()
                field.update()


            def handle_blur(e):
                raw = e.control.value.strip()

                try:
                    if definition_type == "integer":
                        new_value = int(raw)
                    elif definition_type == "number":
                        new_value = float(raw)
                    else:
                        return

                    if minimum is not None:
                        new_value = max(minimum, new_value)

                    if maximum is not None:
                        new_value = min(maximum, new_value)

                    field.value = str(new_value)
                    field.error_text = None
                    invalid_fields.discard(name)

                    update_property_value(name, new_value)

                except ValueError:
                    field.error_text = (
                        translate("properties.this_field_cannot_be_empty")
                        if not raw
                        else translate("common.enter_a_valid_number")
                    )
                    invalid_fields.add(name)

                update_save_button()
                field.update()

            field.on_change = handle_change
            field.on_blur = handle_blur

            return field

        if value_type in ("array", "object"):
            field = ft.TextField(
                value=json.dumps(
                    value,
                    ensure_ascii=False,
                    indent=2,
                ),
                disabled=disabled,
                multiline=True,
                min_lines=3,
                max_lines=10,
                text_size=13,
                border_color=theme.BUTTON,
                focused_border_color=theme.ACCENT,
                color=theme.TEXT,
                expand=True,
            )

            def handle_json_change(e):
                try:
                    new_value = json.loads(e.control.value)

                    if not isinstance(new_value, type(value)):
                        raise ValueError(
                            translate("properties.the_json_structure_must_keep_its")
                        )

                    invalid_fields.discard(name)
                    update_property_value(name, new_value)

                except (ValueError, json.JSONDecodeError):
                    invalid_fields.add(name)
                    mark_dirty()

            field.on_change = handle_json_change

            return field

        return ft.Text(
            repr(value),
            color=theme.MUTED,
            size=13,
        )

    def make_property_card(name, value):
        definition = get_property_definition(name)
        known = definition is not None

        description = get_property_description(name)

        enabled = name not in get_disabled_properties(
            get_property_category(name)
        )

        editor = make_property_editor(
            name,
            value,
            disabled=(not known or not enabled),
        )

        warning = None

        if not known:
            warning = ft.Row(
                spacing=5,
                controls=[
                    ft.Icon(
                        ft.Icons.WARNING_AMBER,
                        color=theme.ACCENT,
                        size=17,
                    ),
                    ft.Text(
                        translate("properties.unrecognized"),
                        color=theme.ACCENT,
                        size=11,
                    ),
                ],
            )

        activation = None

        if known:
            activation = ft.Switch(
                value=enabled,
                active_color=theme.ACCENT,
                on_change=lambda e, n=name: toggle_property(
                    n,
                    e.control.value,
                ),
            )

        header_controls = [
            ft.Column(
                spacing=3,
                expand=True,
                controls=[
                    ft.Row(
                        spacing=8,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            *(
                                [
                                    get_speaker_icon(
                                        definition["character_name"],
                                        path,
                                    )
                                ]
                                if definition and definition.get("character_icon")
                                else []
                            ),
                            ft.Text(
                                definition.get(
                                    "label",
                                    name.replace("_", " ").title(),
                                ) if definition else name,
                                color=theme.TEXT,
                                size=15,
                                weight=ft.FontWeight.BOLD,
                            ),
                            *(
                                [
                                    ft.Text(
                                        " · ".join(
                                            f"{label}: {definition[key]}"
                                            for key, label in (
                                                ("min", translate("properties.min")),
                                                ("max", translate("properties.max")),
                                            )
                                            if definition.get(key) is not None
                                        ),
                                        color=theme.MUTED,
                                        size=11,
                                    )
                                ]
                                if definition and (
                                    definition.get("min") is not None
                                    or definition.get("max") is not None
                                )
                                else []
                            ),
                        ],
                    ),
                    ft.Text(
                        description or definition["type"],
                        color=theme.MUTED,
                        size=12,
                    ),
                ],
            ),
        ]

        if warning is not None:
            header_controls.append(warning)

        if activation is not None:
            header_controls.append(activation)

        return ft.Container(
            padding=16,
            bgcolor=theme.PANEL,
            border_radius=10,
            border=ft.Border.all(
                1,
                theme.BUTTON,
            ),
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=header_controls,
                    ),
                    ft.Container(
                        content=editor,
                        opacity=1 if enabled or not known else 0.45,
                    ),
                ],
            ),
        )

    def toggle_property(name, enabled):
        property_category = get_property_category(name)
        disabled = get_disabled_properties(property_category)

        if enabled:
            disabled.discard(name)
        else:
            disabled.add(name)

        mark_dirty(property_category)

        render_category(selected_category)

    
    def render_category(category):
        nonlocal selected_category

        selected_category = category

        category_navigation.controls = [
            category_button(key, label)
            for key, label in categories.items()
        ]

        content_column.controls.clear()

        key = get_document_key(category)
        current_document = documents[key]

        properties = [
            (name, value)
            for name, value in current_document.data.items()
            if get_property_category(name) == category
        ]

        if (
            category == "four_layers_down"
            and "fld_parameters" not in current_document.data
        ):
            properties.append(("fld_parameters", {}))

        if not properties:
            content_column.controls.append(
                ft.Container(
                    padding=25,
                    bgcolor=theme.PANEL,
                    border_radius=10,
                    content=ft.Text(
                        translate("properties.no_properties_in_this_category"),
                        color=theme.MUTED,
                    ),
                )
            )

        else:
            for name, value in properties:
                content_column.controls.append(
                    make_property_card(name, value)
                )

        update_save_controls()
        page.update()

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

    
    def save_changes(e=None):
        nonlocal dirty

        has_invalid_fields = any(
            field.split(".", 1)[0]
            not in get_disabled_properties(
                get_property_category(
                    field.split(".", 1)[0]
                )
            )
            and not (
                field.startswith("fld_parameters.")
                and field.split(".", 1)[1] in disabled_fld_parameters
            )
            for field in invalid_fields
        )

        if has_invalid_fields:
            notify(
                translate("properties.some_fields_contain_invalid_values_please"),
                error=True,
            )
            return

        try:
            # save each modified document independently
            for key in list(dirty_documents):

                current_document = documents[key]
                current_path = document_paths[key]

                current_disabled = disabled_properties[key]

                current_disabled_fld = (
                    disabled_fld_parameters
                    if key == "properties"
                    else set()
                )

                save_properties_file(
                    document=current_document,
                    file_path=current_path,
                    disabled_properties=current_disabled,
                    disabled_fld_parameters=current_disabled_fld,
                    expected_current_sha256=document_hashes[key],
                    project_path=path,
                )

                state_arguments = {
                    "project_path": path,
                    "document": current_document,
                    "disabled_properties": current_disabled,
                    "disabled_fld_parameters": current_disabled_fld,
                }

                if key == "spoilers":
                    state_arguments["filename"] = (
                        SPOILER_STATE_FILENAME
                    )

                save_properties_state(**state_arguments)

                document_hashes[key] = hashlib.sha256(
                    current_path.read_bytes()
                ).hexdigest()

                original_data[key] = json.loads(
                    json.dumps(
                        current_document.data,
                        ensure_ascii=False,
                    )
                )

                original_disabled_properties[key] = set(
                    current_disabled
                )

                if key == "properties":
                    original_disabled_fld_parameters.clear()
                    original_disabled_fld_parameters.update(
                        current_disabled_fld
                    )

                dirty_documents.discard(key)

        except Exception as exc:
            dirty = bool(dirty_documents)
            update_save_controls()
            notify(str(exc), error=True)
            return

        dirty = bool(dirty_documents)

        status_text.value = (
            translate("common.unsaved_changes")
            if dirty
            else translate("common.all_changes_saved")
        )

        status_text.color = (
            theme.ACCENT
            if dirty
            else theme.MUTED
        )

        update_save_controls()

        if dirty:
            notify(
                translate("properties.some_properties_were_saved_but_other")
            )
        else:
            notify(translate("properties.properties_saved_successfully"))

        page.update()

    save_button.on_click = save_changes
    discard_button.on_click = discard_changes
    restore_button.on_click = restore_previous

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            title(translate("properties.properties"), 30),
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
                        back_to_guard,
                    ),
                ],
            ),
        ],
    )

    category_navigation = ft.Row(
        spacing=8,
        wrap=True,
        controls=[
            category_button(key, label)
            for key, label in categories.items()
        ],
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

    page.add(audio_player)
    page.add(
        ft.Column(
            expand=True,
            spacing=18,
            controls=[
                header,
                ft.Divider(color=theme.BUTTON),
                category_navigation,
                ft.Divider(color=theme.BUTTON),
                content_column,
                footer,
            ],
        )
    )

    render_category(selected_category)
    update_save_controls()
    page.update()