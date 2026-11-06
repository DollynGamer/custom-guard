from pathlib import Path
import flet as ft
import asyncio
from copy import deepcopy
import json

from core.dialogue_manager import load_project_dialogues
from core.dialogue_models import EditorBlock, EditorFunction, build_editor_document
from core.dialogue_scene import build_scene_state
from core.character_manager import get_character, get_character_icon
from core.project_info import get_guard_name, get_guard_icon_path
from core.dialogue_navigation import get_preview_dialogues
from core.dialogue_draft_manager import DialogueDraftManager
from core.dialogue_commands import (
    COMMAND_CATEGORIES,
    COMMAND_DESCRIPTIONS,
    COMMAND_DEFINITIONS,
    FUNCTION_CATEGORIES,
    FUNCTION_DEFINITIONS,
    get_function_definition,
    get_available_functions,
)
from core.dialogue_save_manager import (
    save_dialogue,
    restore_previous_dialogue,
    has_previous_dialogue,
    DialogueSaveError,
    DialogueConflictError,
    DialogueValidationError,
)
from components.dialogue_actors import make_actor_stage
from components.common import action_button
from components.dialogue_preview import make_dialogue_preview, register_dialogue_font
from theme import *

PREVIEW_WIDTH = 1320


DIALOGUE_CATEGORIES = [
    ("Opening", {"opening", "opening_legacy"}),
    ("Bar Conversations", {"bar"}),
    ("Cutscenes", {"cutscene"}),
    ("Endings", {"ending", "ending_legacy"}),
    ("Boatride", {"boatride"}),
    ("Miscellaneous", {"miscellaneous"}),
]


def command_restriction_message(block):
    # explain why a command block has no parameter editor

    name = block.command or "Unknown command"
    definition = COMMAND_DEFINITIONS.get(block.command)

    if definition is None:
        return (
            f"'{name}' is not part of the documented command set. "
            "Its parameters cannot be edited. "
            "The original values are kept when you save. "
            "You can still reorder or remove this block."
        )

    description = definition.get("description", "").strip()

    if definition.get("experimental"):
        detail = (
            f"'{name}' is recognized, but its parameters are not documented. "
            "The editor will not change them."
        )
    else:
        detail = (
            f"'{name}' has no editable parameters. "
            "The original structure is preserved."
        )

    if description:
        return f"{detail} {description}"

    return detail


def function_restriction_message(function):
    name = function.name or "Unknown function"
    definition = get_function_definition(function.name)

    if definition is None:
        return (
            f"'{name}' is not recognized by the original game's "
            "documented function set. It may have been added by an "
            "external modification. Its original call and arguments "
            "are preserved when you save. You can still remove or "
            "reorder this function."
        )

    description = definition.get("description", "").strip()

    if definition.get("experimental") or not definition.get(
        "available_in_selector",
        True,
    ):
        detail = (
            f"'{name}' is recognized, but it is not available "
            "for editing. Its original arguments are preserved."
        )
    else:
        detail = (
            f"'{name}' cannot be edited. "
            "Its original arguments are preserved."
        )

    if description:
        return f"{detail} {description}"

    if not definition.get("parameters"):
        detail = (
            f"'{name}' is recognized and does not accept arguments. "
            "There are no parameters available to edit."
        )
    elif definition.get("experimental") or not definition.get(
        "available_in_selector",
        True,
    ):
        detail = (
            f"'{name}' is recognized, but it is not available "
            "for editing. Its original arguments are preserved."
        )
    else:
        detail = (
            f"'{name}' cannot be edited. "
            "Its original arguments are preserved."
        )

    return detail


def resolve_speaker_info(speaker, project_path):
    raw_name = (speaker or "").strip()

    # narration has no character icon or nameplate
    if not raw_name or raw_name.casefold() == "narration":
        return {
            "display_name": "",
            "icon_path": None,
            "description": "Narration",
            "show_nameplate": False,
        }

    # recognize both "Self" and the current Guard name
    guard_name = get_guard_name(project_path)

    if raw_name.casefold() in (
        "self",
        guard_name.casefold(),
    ):
        guard_icon = get_guard_icon_path(project_path)

        if not guard_icon:
            guard_icon = get_character_icon("__unknown__")

        return {
            "display_name": guard_name,
            "icon_path": guard_icon,
            "description": "Your custom guard",
            "show_nameplate": True,
        }

    character = get_character(raw_name)

    # registered original or mod character
    if character:
        canonical_name = character["name"]
        origin = character["origin"].title()

        is_alias = (
            raw_name.casefold() != canonical_name.casefold()
        )

        description = f"{canonical_name} · {origin}"

        if is_alias:
            description += f" · Alias: {raw_name}"

        return {
            # keep the original name for the game preview
            "display_name": raw_name,
            "icon_path": character["icon_path"],
            "description": description,
            "show_nameplate": True,
        }

    # unknown or custom character
    return {
        "display_name": raw_name,
        "icon_path": get_character_icon(raw_name),
        "description": "Unregistered character · Default icon",
        "show_nameplate": True,
    }


def show_dialogues(page: ft.Page, project_path, show_guard, notify):
    # unified dialogue editor layout (read-only stage)

    root = Path(project_path).resolve()
    register_dialogue_font(page)

    if not root.is_dir():
        notify("The project folder does not exist.", error=True)
        show_guard()
        return

    page.scroll = ft.ScrollMode.AUTO
    page.update()

    documents = load_project_dialogues(root)

    selected_category = "Opening"
    selected_document = None
    selected_model = None
    selected_conversation = None
    selected_block = None
    editing_block = None
    edit_original_values = None
    editing_function_block = None
    editing_function = None
    function_original_arguments = None
    selected_dialogue_index = 0
    preview_text_control = None
    preview_character_controls = []
    playback_token = 0
    effects_active_token = None
    draft_manager = DialogueDraftManager()
    expanded_splits = set()
    split_value_errors = set()

    page.clean()


    def parse_numeric_value(value, parameter_type):
        value = value.strip()

        if not value or value == "-":
            return None

        try:
            if parameter_type == "integer":
                return max(0, int(value))

            elif parameter_type == "number":
                return max(0.0, float(value))

        except ValueError:
            return None

        return None


    def handle_block_reorder(e):
        nonlocal selected_dialogue_index

        conversation = get_active_conversation()

        if conversation is None:
            return

        if editing_block is not None:
            notify(
                "Finish editing the current dialogue before reordering blocks.",
                error=True,
            )
            render_blocks()
            page.update()
            return

        old_index = e.old_index
        new_index = e.new_index

        if old_index == new_index:
            return

        # reorder the actual draft model
        moved_block = conversation.blocks.pop(old_index)
        conversation.blocks.insert(new_index, moved_block)

        # preserve the selected block
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is selected_block:
                selected_dialogue_index = index
                break

        render_blocks()
        render_preview()
        update_navigation()
        update_save_controls()

        page.update()

        notify("Dialogue blocks reordered.")

    def handle_nested_block_reorder(e, target_blocks):
        nonlocal selected_dialogue_index

        if editing_block is not None:
            notify(
                "Finish editing the current dialogue before reordering blocks.",
                error=True,
            )
            render_blocks()
            page.update()
            return

        old_index = e.old_index
        new_index = e.new_index

        if old_index == new_index:
            return

        if not (
            0 <= old_index < len(target_blocks)
            and 0 <= new_index < len(target_blocks)
        ):
            return

        moved_block = target_blocks.pop(old_index)
        target_blocks.insert(new_index, moved_block)

        # Preserve the selected dialogue
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is selected_block:
                selected_dialogue_index = index
                break

        render_blocks()
        render_preview()
        update_navigation()
        update_save_controls()

        page.update()

        notify("Branch blocks reordered.")

    category_row = ft.Row(
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
    )

    file_row = ft.Row(
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
    )

    conversation_row = ft.Row(
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
    )

    navigation_row = ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=16,
    )

    preview_content = ft.Column(
        spacing=8,
        expand=True,
    )

    blocks_column = ft.ReorderableListView(
        spacing=8,
        padding=0,
        height=600,
        show_default_drag_handles=False,
        auto_scroller_velocity_scalar=80,
        on_reorder=handle_block_reorder,
        controls=[],
    )

    document_label = ft.Text(
        "No file selected",
        color=MUTED,
        size=12,
        selectable=True,
    )

    status_label = ft.Text(
        "Read-only layout",
        color=MUTED,
        size=12,
    )

    blocks_title = ft.Text(
        "Dialogue Blocks",
        color=TEXT,
        size=18,
        weight=ft.FontWeight.BOLD,
    )

    add_dialogue_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD,
        tooltip="Add Dialogue",
        mini=False,
        on_click=lambda e: open_add_menu(),
    )

    page.floating_action_button = add_dialogue_button

    save_changes_button = ft.Button(
        content="Save Changes",
        disabled=True,
        on_click=lambda e: save_changes(),
    )

    restore_previous_button = ft.Button(
        content="Restore Previous",
        disabled=True,
        on_click=lambda e: confirm_restore_previous(),
    )

    discard_changes_button = ft.Button(
        content="Discard Changes",
        disabled=True,
        on_click=lambda e: confirm_discard_changes(),
    )


    def handle_function_reorder(e, target_block):
        if editing_block is not None or editing_function is not None:
            notify(
                "Finish editing before reordering functions.",
                error=True,
            )
            render_blocks()
            page.update()
            return

        old_index = e.old_index
        new_index = e.new_index

        if old_index == new_index:
            return

        functions = target_block.functions

        if not (
            0 <= old_index < len(functions)
            and 0 <= new_index < len(functions)
        ):
            return

        moved_function = functions.pop(old_index)
        functions.insert(new_index, moved_function)

        render_blocks()
        update_save_controls()
        page.update()

        notify("Functions reordered.")


    def update_save_controls():
        has_changes = (
            selected_document is not None
            and selected_model is not None
            and draft_manager.has_changes(selected_document)
        )

        has_backup = (
            selected_document is not None
            and has_previous_dialogue(
                root,
                selected_document.path,
            )
        )

        save_changes_button.disabled = not has_changes
        restore_previous_button.disabled = not has_backup
        discard_changes_button.disabled = not has_changes

        if has_changes:
            status_label.value = "Unsaved changes"
            status_label.color = ACCENT

        elif selected_document is not None:
            status_label.value = "All changes saved"
            status_label.color = MUTED

        else:
            status_label.value = "Read-only layout"
            status_label.color = MUTED
        conversation = get_active_conversation()

        is_legacy = (
            selected_document is not None
            and selected_document.category in (
                "opening_legacy",
                "ending_legacy",
            )
        )

        add_dialogue_button.disabled = (
            conversation is None
            or is_legacy
            or editing_block is not None
        )

        add_dialogue_button.bgcolor = (
            DISABLED_BUTTON
            if add_dialogue_button.disabled
            else ACCENT
        )


    def open_add_menu():
        conversation = get_active_conversation()

        if conversation is None:
            return

        if editing_block is not None or editing_function is not None:
            notify(
                "Finish editing the current block first.",
                error=True,
            )
            return

        is_legacy = selected_document.category in (
            "opening_legacy",
            "ending_legacy",
        )

        def close_dialog(e=None):
            page.pop_dialog()

        def choose_dialogue(e):
            page.pop_dialog()
            add_dialogue()

        def choose_command(e):
            page.pop_dialog()
            show_command_selector()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=PANEL,
                title=ft.Text("Add to Conversation", color=TEXT),
                content=ft.Text(
                    "What would you like to add?",
                    color=MUTED,
                ),
                actions=[
                    ft.TextButton(
                        "Cancel",
                        style=ft.ButtonStyle(color=MUTED),
                        on_click=close_dialog,
                    ),
                    ft.Button(
                        content="Add Dialogue",
                        on_click=choose_dialogue,
                        bgcolor=BUTTON,
                        color=TEXT,
                    ),
                    ft.Button(
                        content="Add Command",
                        on_click=choose_command,
                        bgcolor=BUTTON,
                        color=TEXT,
                    ),
                ],
            )
        )


    def show_command_selector():
        selected_command = {"value": None}

        command_description = ft.Text(
            "Select a command to see its description.",
            color=MUTED,
            size=12,
        )

        command_list = ft.Column(
            spacing=4,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            width=float("inf"),
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        def select_command(e):
            command = e.control.data
            selected_command["value"] = command
            select_button.disabled = False
            select_button.bgcolor = BUTTON
            select_button.color = TEXT

            command_definition = COMMAND_DEFINITIONS.get(command, {})

            command_description.value = command_definition.get(
                "description",
                "No description available.",
            )

            for control in command_list.controls:
                if getattr(control, "data", None) == command:
                    control.bgcolor = ACCENT
                    control.border = ft.Border.all(1, ACCENT)
                elif getattr(control, "data", None) is not None:
                    control.bgcolor = BUTTON
                    control.border = ft.Border.all(1, BORDER)

            page.update()

        for category, commands in COMMAND_CATEGORIES.items():
            command_list.controls.append(
                ft.Text(
                    category,
                    color=ACCENT,
                    weight=ft.FontWeight.BOLD,
                    size=13,
                )
            )

            for command in commands:
                command_list.controls.append(
                    ft.Container(
                        data=command,
                        padding=10,
                        bgcolor=BUTTON,
                        border=ft.Border.all(1, BORDER),
                        border_radius=8,
                        on_click=select_command,
                        content=ft.Text(command, color=TEXT),
                    )
                )

        def close_dialog(e=None):
            page.pop_dialog()

        def confirm_selection(e):
            command = selected_command["value"]

            if command is None:
                notify("Select a command first.", error=True)
                return

            page.pop_dialog()
            add_command(command)

        select_button = ft.Button(
            content="Select",
            disabled=True,
            bgcolor=DISABLED_BUTTON,
            color=DISABLED_TEXT,
            on_click=confirm_selection,
        )

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=PANEL,
                title=ft.Text(
                    "Select Command",
                    color=TEXT,
                    weight=ft.FontWeight.BOLD,
                ),
                content=ft.Container(
                    width=min(420, (page.width or 1280) * 0.85),
                    height=min(520, (page.height or 720) * 0.65),
                    content=ft.Column(
                        spacing=10,
                        expand=True,
                        width=float("inf"),
                        controls=[
                            command_list,
                            ft.Divider(color=BORDER),
                            command_description,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton(
                        "Cancel",
                        style=ft.ButtonStyle(color=MUTED),
                        on_click=lambda e: page.pop_dialog(),
                    ),
                    select_button,
                ],
            )
        )

    
    def make_parameter_field(block, index, parameter):
        parameter_type = parameter.get("type", "string")

        while len(block.arguments) <= index:
            block.arguments.append(parameter.get("default"))

        current_value = block.arguments[index]

        if current_value is None:
            current_value = parameter.get("default")

        parameter_name = parameter.get(
            "name",
            f"Parameter {index + 1}",
        )

        # choice parameter
        if parameter_type == "choice":
            options = parameter.get("options", [])
            default_value = parameter.get("default")

            if current_value not in options:
                current_value = default_value

            field = ft.Dropdown(
                value=current_value,
                options=[
                    ft.dropdown.Option(option)
                    for option in options
                ],
                on_select=lambda e, item=block, i=index:
                    update_edit_argument(item, i, e.control.value),
                border_color=BORDER,
                filled=True,
                bgcolor=TEXTFIELD_BACKGROUND,
                fill_color=TEXTFIELD_BACKGROUND,
                menu_style=ft.MenuStyle(
                    bgcolor=TEXTFIELD_BACKGROUND,
                ),
            )

        # text and numeric parameters
        elif parameter_type in ("string", "integer", "number"):
            if parameter_type == "integer":
                keyboard_type = ft.KeyboardType.NUMBER
            else:
                keyboard_type = ft.KeyboardType.TEXT

            field = ft.TextField(
                value=(
                    ""
                    if current_value is None
                    else str(current_value)
                ),
                keyboard_type=keyboard_type,
                border_color=BORDER,
                bgcolor=TEXTFIELD_BACKGROUND,
                focused_border_color=ACCENT,
                on_change=lambda e, item=block, i=index, kind=parameter_type:
                    update_edit_argument(
                        item,
                        i,
                        (
                            parse_numeric_value(e.control.value, kind)
                            if kind in ("integer", "number")
                            else e.control.value
                        ),
                    ),
            )

        else:
            return ft.Text(
                f"Unsupported parameter type: {parameter_type}",
                color=ERROR,
                size=11,
            )

        return ft.Column(
            spacing=4,
            controls=[
                ft.Text(
                    parameter_name,
                    color=TEXT,
                ),
                field,
            ],
        )


    def make_command_editor(block):
        definition = COMMAND_DEFINITIONS.get(block.command)

        if definition is None or not definition.get("editable", False):
            return []

        controls = [
            ft.Text(
                "Command Parameters",
                color=ACCENT,
                size=12,
                weight=ft.FontWeight.BOLD,
            )
        ]

        parameters = definition.get("parameters", [])

        for index, parameter in enumerate(parameters):
            controls.append(
                make_parameter_field(block, index, parameter)
            )

        controls.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.Button(
                        content=ft.Text("Cancel"),
                        on_click=lambda e: cancel_editing(),
                    ),
                    ft.Button(
                        content=ft.Text("Done"),
                        on_click=lambda e: save_editing(),
                    ),
                ],
            )
        )

        return controls


    def add_function_to_block(block, function_name):
        if editing_block is not None or editing_function is not None:
            notify(
                "Finish editing the current block first.",
                error=True,
            )
            return

        definition = get_function_definition(function_name)

        if definition is None:
            notify(
                "Function definition not found.",
                error=True,
            )
            return

        if not definition.get("available_in_selector", True):
            notify(
                "This function is not available in the selector.",
                error=True,
            )
            return

        arguments = []

        for parameter in definition.get("parameters", []):
            if parameter.get("optional", False):
                continue

            arguments.append(parameter.get("default"))

        new_function = EditorFunction(
            source=[function_name, *arguments],
            name=function_name,
            arguments=arguments,
            editable=True,
            known=True,
        )

        block.functions.append(new_function)

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()

        notify(f"{function_name} added successfully.")


    def remove_function_from_block(block, function):
        if editing_block is not None or editing_function is not None:
            notify(
                "Finish editing the current block first.",
                error=True,
            )
            return

        def confirm_remove(e):
            page.pop_dialog()

            if function not in block.functions:
                return

            block.functions.remove(function)

            render_blocks()
            render_preview()
            update_save_controls()
            page.update()

            notify(f"{function.name} removed successfully.")

        def cancel_remove(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=PANEL,
                title=ft.Text(
                    "Remove Function",
                    color=TEXT,
                ),
                content=ft.Text(
                    f"Are you sure you want to remove '{function.name}'?",
                    color=MUTED,
                ),
                actions=[
                    ft.TextButton(
                        "Cancel",
                        on_click=cancel_remove,
                    ),
                    ft.Button(
                        content="Remove",
                        bgcolor=DANGER,
                        color=DANGER_TEXT,
                        on_click=confirm_remove,
                    ),
                ],
            )
        )


    def show_function_selector(block):
        selected_function = {"value": None}

        function_description = ft.Text(
            "Select a function to see its description.",
            color=MUTED,
            size=12,
        )

        function_list = ft.Column(
            spacing=4,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            width=float("inf"),
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        select_button = ft.Button(
            content="Add Function",
            disabled=True,
            bgcolor=DISABLED_BUTTON,
            color=DISABLED_TEXT,
        )

        def select_function(e):
            function_name = e.control.data

            selected_function["value"] = function_name

            definition = get_function_definition(function_name) or {}

            function_description.value = definition.get(
                "description",
                "No description available.",
            )

            select_button.disabled = False
            select_button.bgcolor = BUTTON
            select_button.color = TEXT

            for control in function_list.controls:
                if getattr(control, "data", None) == function_name:
                    control.bgcolor = ACCENT
                    control.border = ft.Border.all(1, ACCENT)

                elif getattr(control, "data", None) is not None:
                    control.bgcolor = BUTTON
                    control.border = ft.Border.all(1, BORDER)

            page.update()

        for category, functions in FUNCTION_CATEGORIES.items():
            available_functions = [
                name
                for name in functions
                if name in get_available_functions()
            ]

            if not available_functions:
                continue

            function_list.controls.append(
                ft.Text(
                    category,
                    color=ACCENT,
                    weight=ft.FontWeight.BOLD,
                    size=13,
                )
            )

            for function_name in available_functions:
                function_list.controls.append(
                    ft.Container(
                        data=function_name,
                        padding=10,
                        bgcolor=BUTTON,
                        border=ft.Border.all(1, BORDER),
                        border_radius=8,
                        on_click=select_function,
                        content=ft.Text(
                            function_name,
                            color=TEXT,
                        ),
                    )
                )

        def confirm_selection(e):
            function_name = selected_function["value"]

            if function_name is None:
                return

            page.pop_dialog()

            add_function_to_block(
                block,
                function_name,
            )

        select_button.on_click = confirm_selection

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=PANEL,
                title=ft.Text(
                    "Select Function",
                    color=TEXT,
                    weight=ft.FontWeight.BOLD,
                ),
                content=ft.Container(
                    width=min(420, (page.width or 1280) * 0.85),
                    height=min(520, (page.height or 720) * 0.65),
                    content=ft.Column(
                        spacing=10,
                        expand=True,
                        width=float("inf"),
                        controls=[
                            function_list,
                            ft.Divider(color=BORDER),
                            function_description,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton(
                        "Cancel",
                        style=ft.ButtonStyle(color=MUTED),
                        on_click=lambda e: page.pop_dialog(),
                    ),
                    select_button,
                ],
            )
        )


    def save_changes():
        nonlocal selected_document
        nonlocal selected_model

        if selected_document is None or selected_model is None:
            return

        if editing_block is not None or editing_function is not None:
            notify(
                "Finish editing the current dialogue before saving.",
                error=True,
            )
            return

        if not draft_manager.has_changes(selected_document):
            update_save_controls()
            page.update()
            return

        try:
            result = save_dialogue(
                root,
                selected_document,
                selected_model,
            )

            # replace the old parsed document with the saved version
            for index, document in enumerate(documents):
                if document.path.resolve() == selected_document.path.resolve():
                    documents[index] = result.document
                    break

            selected_document = result.document

            # rebuild the draft using the newly saved document
            draft_manager.remove_draft(selected_document)
            selected_model = draft_manager.get_model(selected_document)

            status_label.value = "All changes saved"
            status_label.color = MUTED

            render_files()
            render_conversations()
            render_blocks()
            render_preview()
            update_save_controls()

            if result.status == "unchanged":
                notify("No changes needed to be saved.")
            else:
                notify("Dialogue changes saved successfully.")

        except DialogueConflictError as error:
            notify(
                f"Save conflict: {error}",
                error=True,
            )

        except DialogueValidationError as error:
            notify(
                f"Dialogue validation failed: {error}",
                error=True,
            )

        except DialogueSaveError as error:
            notify(
                f"Could not save dialogue: {error}",
                error=True,
            )

        except Exception as error:
            notify(
                f"Unexpected save error: {error}",
                error=True,
            )

        page.update()

    def discard_changes():
        nonlocal selected_model
        nonlocal selected_conversation
        nonlocal selected_block
        nonlocal selected_dialogue_index
        nonlocal editing_block
        nonlocal edit_original_values

        if selected_document is None:
            return

        # rebuild the draft from the current disk version
        selected_model = draft_manager.restore_previous(
            selected_document
        )

        selected_conversation = (
            selected_model.conversations[0].name
            if selected_model.conversations
            else None
        )

        selected_block = None
        selected_dialogue_index = 0
        editing_block = None
        edit_original_values = None
        editing_function_block = None
        editing_function = None
        function_original_arguments = None

        render_files()
        render_conversations()
        render_blocks()
        render_preview()
        update_save_controls()

        page.update()

        notify("Unsaved changes discarded.")

    def restore_previous():
        nonlocal selected_document
        nonlocal selected_model
        nonlocal selected_conversation
        nonlocal selected_block
        nonlocal selected_dialogue_index
        nonlocal editing_block
        nonlocal edit_original_values

        if selected_document is None:
            return

        try:
            old_document = selected_document

            result = restore_previous_dialogue(
                root,
                old_document,
            )

            restored_document = result.document

            for index, document in enumerate(documents):
                if document.path.resolve() == old_document.path.resolve():
                    documents[index] = restored_document
                    break

            draft_manager.remove_draft(old_document)

            selected_document = restored_document
            selected_model = draft_manager.get_model(
                restored_document
            )

            selected_conversation = (
                selected_model.conversations[0].name
                if selected_model.conversations
                else None
            )

            selected_block = None
            selected_dialogue_index = 0
            editing_block = None
            edit_original_values = None
            editing_function_block = None
            editing_function = None
            function_original_arguments = None

            render_files()
            render_conversations()
            render_blocks()
            render_preview()
            update_save_controls()

            page.update()

            notify("Previous dialogue version restored successfully.")

        except DialogueConflictError as error:
            notify(f"Restore conflict: {error}", error=True)

        except DialogueValidationError as error:
            notify(f"Restored dialogue validation failed: {error}", error=True)

        except DialogueSaveError as error:
            notify(f"Could not restore dialogue: {error}", error=True)

        except Exception as error:
            notify(f"Unexpected restore error: {error}", error=True)

        page.update()

    def confirm_discard_changes():
        if selected_document is None:
            return

        if not draft_manager.has_changes(selected_document):
            return

        def confirm(e):
            page.pop_dialog()
            discard_changes()

        def cancel(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Discard Changes"),
                content=ft.Text(
                    "Discard all unsaved changes to this dialogue? "
                    "The current saved version will remain untouched."
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=cancel),
                    ft.TextButton("Discard", on_click=confirm),
                ],
            )
        )

    def confirm_restore_previous():
        if selected_document is None:
            return

        if not has_previous_dialogue(
            root,
            selected_document.path,
        ):
            notify(
                "No previous version is available.",
                error=True,
            )
            return

        def confirm(e):
            page.pop_dialog()
            restore_previous()

        def cancel(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Restore Previous"),
                content=ft.Text(
                    "Restore the previous saved version of this dialogue? "
                    "Any unsaved changes will be discarded."
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=cancel),
                    ft.TextButton("Restore", on_click=confirm),
                ],
            )
        )
    
    def get_scene_actors(conversation, target_block):
        if conversation is None:
            return {}

        selected_index = None

        if target_block is not None:
            for index, block in enumerate(conversation.blocks):
                if block is target_block:
                    selected_index = index
                    break

        scene = build_scene_state(
            conversation.blocks,
            selected_index=selected_index,
        )

        return scene.actors


    def get_category_documents(name):
        accepted = next(
            values
            for label, values in DIALOGUE_CATEGORIES
            if label == name
        )

        return [
            document
            for document in documents
            if document.category in accepted
        ]

    def make_tab(label, selected, callback, subtitle=None):
        controls = [
            ft.Text(
                label,
                color=ACCENT if selected else TEXT,
                size=13,
                weight=ft.FontWeight.BOLD,
                no_wrap=True,
            )
        ]

        if subtitle:
            controls.append(
                ft.Text(
                    subtitle,
                    color=MUTED,
                    size=11,
                    no_wrap=True,
                )
            )

        return ft.Container(
            bgcolor=PANEL if selected else BUTTON,
            border=ft.Border.all(
                1,
                ACCENT if selected else BORDER,
            ),
            border_radius=9,
            padding=10,
            on_click=callback,
            content=ft.Column(
                spacing=3,
                controls=controls,
            ),
        )

    def short_value(value, limit=180):
        result = repr(value)

        if len(result) > limit:
            return result[:limit - 3] + "..."

        return result

    def get_active_conversation():
        if selected_model is None:
            return None

        for conversation in selected_model.conversations:
            if conversation.name == selected_conversation:
                return conversation

        return None

    def get_preview_entries():
        conversation = get_active_conversation()

        if conversation is None:
            return []

        return get_preview_dialogues(conversation)

    
    async def run_effects(token, shake_ranges, spin_ranges):
        import math

        shake_patterns = [
            [(0.06, 0), (-0.06, 0), (0, 0.04), (0, -0.04)],
            [(0, -0.05), (0, 0.05), (0.04, 0), (-0.04, 0)],
            [(0.04, -0.03), (-0.04, 0.03), (0.03, 0.04), (-0.03, -0.04)],
            [(-0.05, 0), (0.05, 0), (0, -0.04), (0, 0.04)],
        ]

        character_steps = {}
        phase = 0

        try:
            while (
                token == playback_token
                and effects_active_token == token
            ):
                if preview_text_control is None:
                    return

                visible_count = len(preview_text_control.controls)

                # calculate Shake movement
                shake_offsets = {}

                for start, end in shake_ranges:
                    for index in range(start, min(end, visible_count)):
                        pattern = shake_patterns[index % len(shake_patterns)]
                        step = character_steps.get(index, 0)

                        shake_offsets[index] = pattern[step % len(pattern)]
                        character_steps[index] = step + 1

                # calculate Spin movement
                spin_offsets = {}

                for start, end in spin_ranges:
                    for index in range(start, min(end, visible_count)):
                        character_phase = phase + (index * 0.35)

                        offset_x = math.sin(character_phase) * 0.045
                        offset_y = math.cos(character_phase) * 0.045

                        spin_offsets[index] = (offset_x, offset_y)

                # combine both effects without overwriting either one
                affected_indices = set(shake_offsets) | set(spin_offsets)

                for index in affected_indices:
                    shake_x, shake_y = shake_offsets.get(index, (0, 0))
                    spin_x, spin_y = spin_offsets.get(index, (0, 0))

                    control = preview_character_controls[index]

                    control.offset = ft.Offset(
                        shake_x + spin_x,
                        shake_y + spin_y
                    )

                page.update()
                phase += 0.18

                await asyncio.sleep(0.035)

        except RuntimeError:
            # the Flet session may already have been destroyed
            return

        finally:
            # reset only the controls belonging to this playback
            if token == playback_token:
                for control in preview_character_controls:
                    control.offset = ft.Offset(0, 0)

                if effects_active_token == token:
                    try:
                        page.update()
                    except RuntimeError:
                        pass


    async def run_typewriter(token, full_text, delay_seconds=0, auto_skip=False, effects=None):
        nonlocal effects_active_token

        # wait for the configured dialogue delay
        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)

        if token != playback_token:
            return

        text = str(full_text or "")
        effects = effects or []

        # prepare shake and spin character ranges
        shake_ranges = []
        spin_ranges = []

        
        for effect in effects:
            if len(effect) < 3:
                continue

            start_char, end_char, effect_type = effect[:3]

            if not (
                isinstance(start_char, int)
                and not isinstance(start_char, bool)
                and isinstance(end_char, int)
                and not isinstance(end_char, bool)
            ):
                continue

            start = max(0, start_char)
            end = min(end_char, len(text))

            if start >= end:
                continue

            if effect_type == "Shake":
                shake_ranges.append((start, end))

            elif effect_type == "Spin":
                spin_ranges.append((start, end))


        # start shake and spin independently from the Typewriter
        if shake_ranges or spin_ranges:
            effects_active_token = token
            page.run_task(
                run_effects,
                token,
                shake_ranges,
                spin_ranges
            )

        index = 0

        while index < len(text):
            if token != playback_token:
                return

            # treat three consecutive dots as one ellipsis
            if text[index:index + 3] == "...":
                characters_to_show = "..."
                pause = 0.40
            else:
                character = text[index]
                characters_to_show = character

                if character == ",":
                    pause = 0.10
                elif character in ".!?":
                    pause = 0.18
                elif character in ";:":
                    pause = 0.12
                else:
                    pause = 0.015

            for character in characters_to_show:
                if index >= len(preview_character_controls):
                    break

                control = preview_character_controls[index]
                control.content.value = character

                preview_text_control.controls.append(control)

                index += 1

            try:
                page.update()
            except RuntimeError as error:
                if "destroyed session" in str(error):
                    return
                raise
            await asyncio.sleep(pause)

        if token != playback_token:
            return

        # automatically advance after the line finishes
        if auto_skip:
            await asyncio.sleep(0.03)

            if token == playback_token:
                navigate_dialogue(1, automatic=True)

    def select_dialogue(block):
        nonlocal selected_dialogue_index
        nonlocal selected_block

        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is block:
                selected_dialogue_index = index
                selected_block = block
                return

        selected_block = block


    def navigate_dialogue(direction, automatic=False):
        nonlocal selected_dialogue_index
        nonlocal selected_block

        entries = get_preview_entries()

        if not entries:
            return

        new_index = selected_dialogue_index + direction

        if not 0 <= new_index < len(entries):
            return

        # do not allow manual advancement through a locked line
        if direction > 0 and not automatic:
            current_entry = entries[selected_dialogue_index]

            if current_entry.locked:
                return

        selected_dialogue_index = new_index
        selected_block = entries[new_index].block

        render_blocks()
        render_preview()
        update_navigation()
        page.update()


    def update_navigation():
        entries = get_preview_entries()
        navigation_row.controls.clear()

        if not entries:
            navigation_row.controls.append(
                ft.Text(
                    "No dialogue lines",
                    color=MUTED,
                    size=12,
                )
            )
            return

        index = max(
            0,
            min(selected_dialogue_index, len(entries) - 1),
        )

        current_entry = entries[index]

        navigation_row.controls.extend([
            action_button(
                "Previous",
                lambda e: navigate_dialogue(-1),
                disabled=index == 0,
            ),
            ft.Text(
                f"Dialogue {index + 1} / {len(entries)}",
                color=TEXT,
                size=13,
                weight=ft.FontWeight.BOLD,
            ),
            action_button(
                "Next",
                lambda e: navigate_dialogue(1),
                disabled=(
                    index >= len(entries) - 1
                    or current_entry.locked
                ),
            ),
        ])


    def render_preview():
        nonlocal preview_text_control
        nonlocal preview_character_controls
        nonlocal playback_token
        nonlocal effects_active_token

        conversation = get_active_conversation()

        # invalidate any previous animation
        playback_token += 1
        current_token = playback_token
        effects_active_token = None

        preview_content.controls.clear()
        preview_text_control = None
        preview_character_controls = []

        if conversation is None:
            preview_content.controls.append(
                ft.Text(
                    "Select a conversation to preview its dialogue.",
                    color=MUTED,
                    size=13,
                )
            )
            update_navigation()
            return

        entries = get_preview_entries()

        entry = None

        if entries:
            index = max(
                0,
                min(selected_dialogue_index, len(entries) - 1),
            )
            entry = entries[index]

        block = entry.block if entry else None

        actors = get_scene_actors(
            conversation,
            block,
        )

        speaker_label = ""
        dialogue_text = "This conversation has no dialogue lines."

        if block:
            if block.kind == "dialogue":
                dialogue_text = block.text

                speaker_info = resolve_speaker_info(
                    block.speaker,
                    project_path,
                )

                if speaker_info["show_nameplate"]:
                    speaker_label = speaker_info["display_name"]

            elif block.kind == "legacy_dialogue":
                dialogue_text = block.text

        # create the text control separately so it can be animated
        preview_character_controls = [
            ft.Container(
                content=ft.Text(
                    "",
                    font_family="Frickbears",
                    color=DIALOG_TEXT,
                    size=18,
                    no_wrap=True,
                ),
                offset=ft.Offset(0, 0),
                animate_offset=ft.Animation(
                    70,
                    ft.AnimationCurve.EASE_IN_OUT,
                ),
            )
            for _ in dialogue_text
        ]

        preview_text_control = ft.Row(
            controls=[],
            spacing=0,
            wrap=True,
            run_spacing=0,
        )

        STACK_HEIGHT = 380
        ACTOR_BOTTOM = STACK_HEIGHT - (218 - 104)

        preview_width = max(
            300,
            int((page.width or PREVIEW_WIDTH) * 0.94),
        )

        preview_stack = ft.Stack(
            width=preview_width,
            height=STACK_HEIGHT,
            alignment=ft.Alignment.BOTTOM_CENTER,
            controls=[
                ft.Container(
                    left=0,
                    top=0,
                    width=preview_width,
                    height=ACTOR_BOTTOM,
                    alignment=ft.Alignment.BOTTOM_CENTER,
                    content=make_actor_stage(actors),
                ),

                make_dialogue_preview(
                    speaker=speaker_label,
                    dialogue_text=dialogue_text,
                    project_path=project_path,
                    width=preview_width,
                    text_control=preview_text_control,
                ),
            ],
        )

        preview_content.controls.append(preview_stack)
        update_navigation()

        # while editing, show the complete text without animation
        if editing_block is block:
            preview_text_control.value = dialogue_text
            return

        if block is None:
            preview_text_control.value = dialogue_text
            return

        delay_seconds = 0
        auto_skip = False
        effects = []

        if entry:
            delay_seconds = entry.delay_frames / 60
            auto_skip = entry.skip
            effects = entry.effects

        page.run_task(
            run_typewriter,
            current_token,
            dialogue_text,
            delay_seconds,
            auto_skip,
            effects,
        )


    def handle_resize(e):
        render_preview()
        render_blocks()
        page.update()

    page.on_resize = handle_resize


    def update_edit_text(block, value):
        block.text = value
        render_preview()
        update_save_controls()
        page.update()

    def update_edit_speaker(block, value, icon_container, info_label):
        block.speaker = value

        info = resolve_speaker_info(value, project_path)

        icon_path = info["icon_path"]

        if icon_path and Path(icon_path).is_file():
            icon_container.content = ft.Image(
                src=Path(icon_path).read_bytes(),
                width=48,
                height=48,
                fit="contain",
            )
        else:
            icon_container.content = ft.Container(
                width=48,
                height=48,
                alignment=ft.Alignment.CENTER,
                bgcolor=BUTTON,
                content=ft.Text("?", color=MUTED, size=20),
            )

        info_label.value = info["description"]

        render_preview()
        update_save_controls()
        page.update()

    
    def start_editing(block):
        nonlocal editing_block
        nonlocal edit_original_values
        nonlocal selected_block
        nonlocal selected_dialogue_index

        if editing_block is not None:
            cancel_editing()

        selected_block = block

        if block.kind in ("dialogue", "legacy_dialogue"):
            entries = get_preview_entries()

            for index, entry in enumerate(entries):
                if entry.block is block:
                    selected_dialogue_index = index
                    break

        editing_block = block

        edit_original_values = {
            "kind": block.kind,
            "text": getattr(block, "text", None),
            "speaker": getattr(block, "speaker", None),
            "arguments": deepcopy(block.arguments),
        }

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()

    
    def update_edit_argument(block, index, value):
        if editing_block is not block:
            return

        while len(block.arguments) <= index:
            block.arguments.append(None)

        block.arguments[index] = value

        update_save_controls()
        page.update()


    def update_split_value_argument(block, value, field):
        if editing_block is not block:
            return

        try:
            parsed_value = json.loads(value)

        except json.JSONDecodeError:
            split_value_errors.add(id(block))
            field.error_text = "Enter a valid JSON value."
            return

        split_value_errors.discard(id(block))
        field.error_text = None

        update_edit_argument(
            block,
            2,
            parsed_value,
        )


    def make_split_editor(block):
        arguments = block.arguments

        is_global = (
            arguments[0]
            if len(arguments) > 0
            else False
        )

        data_name = (
            arguments[1]
            if len(arguments) > 1
            else "IsGood"
        )

        compare_value = (
            arguments[2]
            if len(arguments) > 2
            else True
        )

        global_field = ft.Dropdown(
            value=str(is_global).lower(),
            options=[
                ft.dropdown.Option("true"),
                ft.dropdown.Option("false"),
            ],
            on_select=lambda e, item=block:
                update_edit_argument(
                    item,
                    0,
                    e.control.value == "true",
                ),
            border_color=BORDER,
            filled=True,
            bgcolor=TEXTFIELD_BACKGROUND,
            fill_color=TEXTFIELD_BACKGROUND,
            menu_style=ft.MenuStyle(
                bgcolor=TEXTFIELD_BACKGROUND,
            ),
        )

        name_field = ft.TextField(
            value=str(data_name),
            border_color=BORDER,
            bgcolor=TEXTFIELD_BACKGROUND,
            focused_border_color=ACCENT,
            on_change=lambda e, item=block:
                update_edit_speaker(
                    item,
                    1,
                    e.control.value,
                ),
        )

        value_field = ft.TextField(
            value=json.dumps(
                compare_value,
                ensure_ascii=False,
            ),
            multiline=True,
            min_lines=1,
            max_lines=4,
            border_color=BORDER,
            bgcolor=TEXTFIELD_BACKGROUND,
            focused_border_color=ACCENT,
            on_change=lambda e, item=block:
                update_split_value_argument(
                    item,
                    e.control.value,
                    e.control,
                ),
        )

        return [
            ft.Divider(color=BORDER),

            ft.Text(
                "Split Condition",
                color=ACCENT,
                size=12,
                weight=ft.FontWeight.BOLD,
            ),

            ft.Text(
                "Global Scope",
                color=TEXT,
                size=12,
            ),
            global_field,

            ft.Text(
                "Data Name",
                color=TEXT,
                size=12,
            ),
            name_field,

            ft.Text(
                "Value To Compare (JSON)",
                color=TEXT,
                size=12,
            ),
            value_field,

            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.Button(
                        content="Cancel",
                        on_click=lambda e: cancel_editing(),
                    ),
                    ft.Button(
                        content="Done",
                        on_click=lambda e: save_editing(),
                    ),
                ],
            ),
        ]


    def start_editing_function(block, function):
        nonlocal editing_function_block
        nonlocal editing_function
        nonlocal function_original_arguments

        if editing_block is not None or editing_function is not None:
            notify(
                "Finish the current editing operation first.",
                error=True,
            )
            return

        if not function.known or not function.editable:
            return

        definition = get_function_definition(function.name)

        if definition is None:
            return

        if not definition.get("parameters"):
            return

        editing_function_block = block
        editing_function = function
        function_original_arguments = deepcopy(function.arguments)

        render_blocks()
        update_save_controls()
        page.update()


    def update_function_argument(function, index, value):
        if editing_function is not function:
            return

        definition = get_function_definition(function.name)
        parameters = definition.get("parameters", [])

        while len(function.arguments) <= index:
            argument_index = len(function.arguments)

            if argument_index >= len(parameters):
                break

            function.arguments.append(
                deepcopy(parameters[argument_index].get("default"))
            )

        if index < len(function.arguments):
            function.arguments[index] = value

        update_save_controls()
        page.update()


    def update_function_list_item(
        function,
        parameter_index,
        item_index,
        value,
    ):
        if editing_function is not function:
            return

        while len(function.arguments) <= parameter_index:
            function.arguments.append(None)

        current_list = function.arguments[parameter_index]

        if not isinstance(current_list, list):
            current_list = []

        current_list = deepcopy(current_list)

        while len(current_list) <= item_index:
            current_list.append(None)

        current_list[item_index] = value

        update_function_argument(
            function,
            parameter_index,
            current_list,
        )


    def save_function_editing():
        nonlocal editing_function_block
        nonlocal editing_function
        nonlocal function_original_arguments

        editing_function_block = None
        editing_function = None
        function_original_arguments = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def cancel_function_editing():
        nonlocal editing_function_block
        nonlocal editing_function
        nonlocal function_original_arguments

        if editing_function is None:
            return

        editing_function.arguments = deepcopy(
            function_original_arguments
        )

        editing_function_block = None
        editing_function = None
        function_original_arguments = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def make_function_parameter_field(function, index, parameter):
        parameter_type = parameter.get("type", "string")

        current_value = (
            function.arguments[index]
            if index < len(function.arguments)
            else parameter.get("default")
        )

        parameter_name = parameter.get(
            "name",
            f"Parameter {index + 1}",
        )

        if parameter_type == "list":
            items = parameter.get("items", [])

            if not isinstance(current_value, list):
                current_value = []

            list_controls = []

            for item_index, item in enumerate(items):
                item_name = item.get(
                    "name",
                    f"Item {item_index + 1}",
                )

                item_type = item.get("type", "string")

                item_default = item.get("default")

                item_value = (
                    current_value[item_index]
                    if item_index < len(current_value)
                    else item_default
                )

                if item_type == "choice":
                    options = item.get("options", [])

                    if item_value not in options:
                        item_value = item_default

                    field = ft.Dropdown(
                        value=(
                            str(item_value)
                            if item_value is not None
                            else None
                        ),
                        options=[
                            ft.dropdown.Option(str(option))
                            for option in options
                        ],
                        on_select=lambda e, item=function,
                            parameter_i=index, item_i=item_index,
                            kind=item_type:
                            update_function_list_item(
                                item,
                                parameter_i,
                                item_i,
                                (
                                    int(e.control.value)
                                    if kind == "choice"
                                    and e.control.value.isdigit()
                                    else e.control.value
                                ),
                            ),
                        border_color=BORDER,
                        filled=True,
                        bgcolor=TEXTFIELD_BACKGROUND,
                        fill_color=TEXTFIELD_BACKGROUND,
                        menu_style=ft.MenuStyle(
                            bgcolor=TEXTFIELD_BACKGROUND,
                        ),
                    )

                elif item_type in ("integer", "number", "string"):
                    field = ft.TextField(
                        value=(
                            ""
                            if item_value is None
                            else str(item_value)
                        ),
                        keyboard_type=(
                            ft.KeyboardType.NUMBER
                            if item_type in ("integer", "number")
                            else ft.KeyboardType.TEXT
                        ),
                        border_color=BORDER,
                        bgcolor=TEXTFIELD_BACKGROUND,
                        focused_border_color=ACCENT,
                        on_change=lambda e, item=function,
                            parameter_i=index, item_i=item_index,
                            kind=item_type:
                            update_function_list_item(
                                item,
                                parameter_i,
                                item_i,
                                (
                                    parse_numeric_value(
                                        e.control.value,
                                        kind,
                                    )
                                    if kind in ("integer", "number")
                                    else e.control.value
                                ),
                            ),
                    )

                else:
                    list_controls.append(
                        ft.Text(
                            f"Unsupported list item type: {item_type}",
                            color=ERROR,
                            size=11,
                        )
                    )
                    continue

                list_controls.append(
                    ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text(
                                item_name,
                                color=TEXT,
                                size=12,
                            ),
                            field,
                        ],
                    )
                )

            return ft.Column(
                spacing=6,
                controls=[
                    ft.Text(
                        parameter_name,
                        color=TEXT,
                    ),
                    *list_controls,
                ],
            )

        if parameter_type == "choice":
            options = parameter.get("options", [])
            default_value = parameter.get("default")

            if current_value not in options:
                current_value = default_value

            field = ft.Dropdown(
                value=current_value,
                options=[
                    ft.dropdown.Option(option)
                    for option in options
                ],
                on_select=lambda e, item=function, i=index:
                    update_function_argument(
                        item,
                        i,
                        e.control.value,
                    ),
                border_color=BORDER,
                filled=True,
                bgcolor=TEXTFIELD_BACKGROUND,
                fill_color=TEXTFIELD_BACKGROUND,
                menu_style=ft.MenuStyle(
                    bgcolor=TEXTFIELD_BACKGROUND,
                ),
            )

        elif parameter_type == "boolean":
            current_value = bool(current_value)

            field = ft.Dropdown(
                value=str(current_value).lower(),
                options=[
                    ft.dropdown.Option("true"),
                    ft.dropdown.Option("false"),
                ],
                on_select=lambda e, item=function, i=index:
                    update_function_argument(
                        item,
                        i,
                        e.control.value == "true",
                    ),
                border_color=BORDER,
                filled=True,
                bgcolor=TEXTFIELD_BACKGROUND,
                fill_color=TEXTFIELD_BACKGROUND,
                menu_style=ft.MenuStyle(
                    bgcolor=TEXTFIELD_BACKGROUND,
                ),
            )

        elif parameter_type in ("string", "integer", "number"):
            if parameter_type == "integer":
                keyboard_type = ft.KeyboardType.NUMBER
            else:
                keyboard_type = ft.KeyboardType.TEXT

            field = ft.TextField(
                value=(
                    ""
                    if current_value is None
                    else str(current_value)
                ),
                keyboard_type=keyboard_type,
                border_color=BORDER,
                bgcolor=TEXTFIELD_BACKGROUND,
                focused_border_color=ACCENT,
                on_change=lambda e, item=function, i=index, kind=parameter_type:
                    update_function_argument(
                        item,
                        i,
                        (
                            parse_numeric_value(e.control.value, kind)
                            if kind in ("integer", "number")
                            else e.control.value
                        ),
                    ),
            )

        else:
            return ft.Text(
                f"Unsupported parameter type: {parameter_type}",
                color=ERROR,
                size=11,
            )

        return ft.Column(
            spacing=4,
            controls=[
                ft.Text(
                    parameter_name,
                    color=TEXT,
                ),
                field,
            ],
        )


    def make_function_editor(function):
        definition = get_function_definition(function.name)

        if definition is None:
            return []

        parameters = definition.get("parameters", [])

        if not parameters:
            return []

        controls = [
            ft.Text(
                "Function Parameters",
                color=ACCENT,
                size=12,
                weight=ft.FontWeight.BOLD,
            )
        ]

        for index, parameter in enumerate(parameters):
            controls.append(
                make_function_parameter_field(
                    function,
                    index,
                    parameter,
                )
            )

        controls.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.Button(
                        content="Cancel",
                        on_click=lambda e: cancel_function_editing(),
                    ),
                    ft.Button(
                        content="Done",
                        on_click=lambda e: save_function_editing(),
                    ),
                ],
            )
        )

        return controls


    def save_editing():
        nonlocal editing_block
        nonlocal edit_original_values

        if (
            editing_block is not None
            and editing_block.kind == "split"
            and id(editing_block) in split_value_errors
        ):
            notify(
                "Enter a valid JSON value before saving.",
                error=True,
            )
            return

        if editing_block is not None:
            split_value_errors.discard(id(editing_block))

        editing_block = None
        edit_original_values = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def cancel_editing():
        nonlocal editing_block
        nonlocal edit_original_values

        if editing_block is None or edit_original_values is None:
            return

        if hasattr(editing_block, "text"):
            editing_block.text = edit_original_values["text"]

        if hasattr(editing_block, "speaker"):
            editing_block.speaker = edit_original_values["speaker"]

        editing_block.arguments = deepcopy(
            edit_original_values["arguments"]
        )

        split_value_errors.discard(id(editing_block))
        editing_block = None
        edit_original_values = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def select_block(block):
        nonlocal selected_block

        if block.kind in ("dialogue", "legacy_dialogue"):
            select_dialogue(block)
        else:
            selected_block = block

        render_blocks()
        render_preview()
        page.update()


    async def scroll_to_new_dialogue(block):
        await asyncio.sleep(0.1)

        await page.scroll_to(
            scroll_key=f"dialogue_block_{id(block)}",
            duration=500,
            curve=ft.AnimationCurve.EASE_IN_OUT,
        )


    def add_dialogue():
        nonlocal selected_block
        nonlocal selected_dialogue_index

        conversation = get_active_conversation()

        if conversation is None:
            return

        if editing_block is not None:
            notify(
                "Finish editing the current dialogue first.",
                error=True,
            )
            return

        if selected_document.category in (
            "opening_legacy",
            "ending_legacy",
        ):
            notify(
                "New dialogue blocks cannot be added to legacy files.",
                error=True,
            )
            return

        new_block = EditorBlock(
            kind="dialogue",
            source=["", "Self"],
            text="",
            speaker="Self",
            editable=True,
        )

        # determine where the new block should be inserted
        target_blocks = conversation.blocks
        insert_index = len(target_blocks)

        if selected_block is not None:
            container, index = find_block_container(
                conversation.blocks,
                selected_block,
            )

            if container is not None:
                target_blocks = container
                insert_index = index + 1

        # insert immediately after the selected block
        target_blocks.insert(insert_index, new_block)

        selected_block = new_block

        # find the new block in preview navigation
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is new_block:
                selected_dialogue_index = index
                break

        # open the new block for editing
        start_editing(new_block)

        update_save_controls()
        render_conversations()

        page.update()
        page.run_task(scroll_to_new_dialogue, new_block)


    def create_command_block(command):
        definition = COMMAND_DEFINITIONS.get(command)

        if definition is None:
            return None

        if command == "_split":
            arguments = [
                False,
                "IsGood",
                True,
            ]

            return EditorBlock(
                kind="split",
                source=[
                    "_split",
                    *deepcopy(arguments),
                    [],
                    [],
                ],
                arguments=arguments,
                equal_branch=[],
                different_branch=[],
                editable=True,
            )

        if command == "_func":
            return EditorBlock(
                kind="function",
                source=["_func", []],
                functions=[],
                editable=False,
            )

        arguments = []

        for parameter in definition.get("parameters", []):
            if parameter.get("optional", False):
                continue

            arguments.append(
                deepcopy(parameter.get("default"))
            )

        return EditorBlock(
            kind="command",
            source=[command, *deepcopy(arguments)],
            command=command,
            arguments=arguments,
            editable=definition.get("editable", False),
        )


    def add_command(command):
        nonlocal selected_block

        conversation = get_active_conversation()

        if conversation is None:
            return

        if editing_block is not None or editing_function is not None:
            notify(
                "Finish editing the current block first.",
                error=True,
            )
            return

        if selected_document.category in (
            "opening_legacy",
            "ending_legacy",
        ):
            notify(
                "New commands cannot be added to legacy files.",
                error=True,
            )
            return

        new_block = create_command_block(command)

        if new_block is None:
            notify(
                "This command requires a dedicated container editor.",
                error=True,
            )
            return

        target_blocks = conversation.blocks
        insert_index = len(target_blocks)

        if selected_block is not None:
            container, index = find_block_container(
                conversation.blocks,
                selected_block,
            )

            if container is not None:
                target_blocks = container
                insert_index = index + 1

        target_blocks.insert(insert_index, new_block)

        selected_block = new_block

        render_blocks()
        render_preview()
        update_save_controls()
        render_conversations()
        page.update()

        if new_block.editable:
            start_editing(new_block)

        notify(f"{command} added successfully.")


    def find_block_container(blocks, target):
        for index, block in enumerate(blocks):
            if block is target:
                return blocks, index

            if block.kind == "split":
                result = find_block_container(
                    block.equal_branch,
                    target,
                )

                if result[0] is not None:
                    return result

                result = find_block_container(
                    block.different_branch,
                    target,
                )

                if result[0] is not None:
                    return result

        return None, None


    def add_dialogue_to_branch(branch):
        nonlocal selected_block
        nonlocal selected_dialogue_index

        conversation = get_active_conversation()

        if conversation is None:
            return

        if editing_block is not None:
            notify(
                "Finish editing the current dialogue first.",
                error=True,
            )
            return

        if selected_document.category in (
            "opening_legacy",
            "ending_legacy",
        ):
            notify(
                "New dialogue blocks cannot be added to legacy files.",
                error=True,
            )
            return

        new_block = EditorBlock(
            kind="dialogue",
            source=["", "Self"],
            text="",
            speaker="Self",
            editable=True,
        )

        # insert directly into the selected branch
        branch.append(new_block)

        selected_block = new_block

        # find the new block in preview navigation
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is new_block:
                selected_dialogue_index = index
                break

        # open the new block for editing
        start_editing(new_block)

        update_save_controls()
        render_conversations()

        page.update()
        page.run_task(scroll_to_new_dialogue, new_block)


    def show_restriction_notice(title, message):
        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=PANEL,
                title=ft.Text(
                    title,
                    color=TEXT,
                ),
                content=ft.Text(
                    message,
                    color=MUTED,
                ),
                actions=[
                    ft.TextButton(
                        "Close",
                        on_click=lambda e: page.pop_dialog(),
                    ),
                ],
            )
        )


    def remove_block(block, title, question, success_message):
        conversation = get_active_conversation()

        if conversation is None:
            return

        if editing_block is block:
            notify(
                "Finish editing this block before removing it.",
                error=True,
            )
            return

        def confirm_remove(e):
            page.pop_dialog()

            def remove_from_list(blocks):
                for item in list(blocks):
                    if item is block:
                        blocks.remove(item)
                        return True

                    if item.kind == "split":
                        if remove_from_list(item.equal_branch):
                            return True

                        if remove_from_list(item.different_branch):
                            return True

                return False

            if not remove_from_list(conversation.blocks):
                return

            nonlocal selected_block, selected_dialogue_index

            selected_block = None

            entries = get_preview_entries()

            if entries:
                selected_dialogue_index = min(
                    selected_dialogue_index,
                    len(entries) - 1,
                )
                selected_block = entries[selected_dialogue_index].block
            else:
                selected_dialogue_index = 0

            update_save_controls()
            render_conversations()
            render_blocks()
            render_preview()
            page.update()

            notify(success_message)

        def cancel_remove(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=PANEL,
                title=ft.Text(
                    title,
                    color=TEXT,
                ),
                content=ft.Text(
                    question,
                    color=MUTED,
                ),
                actions=[
                    ft.TextButton(
                        "Cancel",
                        on_click=cancel_remove,
                    ),
                    ft.Button(
                        content="Remove",
                        on_click=confirm_remove,
                        bgcolor=DANGER,
                        color=DANGER_TEXT,
                    ),
                ],
            )
        )


    def remove_dialogue(block):
        remove_block(
            block,
            "Remove Dialogue",
            "Are you sure you want to remove this dialogue?",
            "Dialogue removed from draft.",
        )


    def remove_command(block):
        name = block.command or "this block"

        remove_block(
            block,
            "Remove Command",
            f"Are you sure you want to remove '{name}'?",
            "Command removed from draft.",
        )


    def toggle_split(block):
        block_id = id(block)

        if block_id in expanded_splits:
            expanded_splits.remove(block_id)
        else:
            expanded_splits.add(block_id)

        render_blocks()
        page.update()

    
    def make_block_card(block, index, depth=0):
        is_selected = selected_block is block
        is_editing = editing_block is block

        card_width = max(
            300,
            int((page.width or PREVIEW_WIDTH) * 0.94) - (depth * 18),
        )

        dialogue_field_width = card_width - 24
        speaker_field_width = dialogue_field_width - 58

        if block.kind == "dialogue":
            heading = f"{index}. Dialogue"
            speaker = block.speaker or "Narration"
            description = f"{speaker}: {block.text}"

        elif block.kind == "legacy_dialogue":
            heading = f"{index}. Legacy Dialogue"
            description = block.text

        elif block.kind == "split":
            heading = f"{index}. _split"
            description = f"Conditions: {short_value(block.arguments)}"

        elif block.kind == "function":
            heading = f"{index}. _func"
            description = short_value([
                function.source
                for function in block.functions
            ])

        elif block.kind == "command":
            heading = f"{index}. {block.command}"
            description = short_value(block.arguments)

        else:
            heading = f"{index}. Unknown Block"
            description = short_value(block.source)


        header_controls = [
            ft.ReorderableDragHandle(
                content=ft.Icon(
                    ft.Icons.DRAG_INDICATOR,
                    color=MUTED,
                    size=20,
                ),
                mouse_cursor=ft.MouseCursor.GRAB,
            )
        ]

        header_controls.append(
            ft.Text(
                heading,
                color=ACCENT,
                weight=ft.FontWeight.BOLD,
                size=13,
            )
        )

        children = [
            ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=header_controls,
            ),
        ]

        
        if is_editing:
            if block.kind == "dialogue":
                info = resolve_speaker_info(
                    block.speaker,
                    project_path,
                )

                icon_path = info["icon_path"]

                if icon_path and Path(icon_path).is_file():
                    icon_content = ft.Image(
                        src=Path(icon_path).read_bytes(),
                        width=48,
                        height=48,
                        fit="contain",
                    )
                else:
                    icon_content = ft.Container(
                        width=48,
                        height=48,
                        alignment=ft.Alignment.CENTER,
                        bgcolor=BUTTON,
                        content=ft.Text("?", color=MUTED, size=20),
                    )

                icon_container = ft.Container(
                    width=48,
                    height=48,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[icon_content],
                    ),
                )

                info_label = ft.Text(
                    info["description"],
                    color=MUTED,
                    size=11,
                )

                children.extend([
                    ft.Text(
                        "Speaker",
                        color=TEXT,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            icon_container,
                            ft.Column(
                                expand=True,
                                spacing=3,
                                controls=[
                                    ft.TextField(
                                        width=speaker_field_width,
                                        value=block.speaker,
                                        on_change=lambda e, item=block, icon=icon_container, label=info_label:
                                            update_edit_speaker(
                                                item,
                                                e.control.value,
                                                icon,
                                                label,
                                            ),
                                        border_color=BORDER,
                                        bgcolor=TEXTFIELD_BACKGROUND,
                                        focused_border_color=ACCENT,
                                    ),
                                    info_label,
                                ],
                            ),
                        ],
                    ),
                ])

            elif block.kind == "command":
                children.extend(make_command_editor(block))

            elif block.kind == "split":
                children.extend(make_split_editor(block))

            if block.kind in ("dialogue", "legacy_dialogue"):
                children.extend([
                    ft.Text(
                        "Dialogue Text",
                        color=TEXT,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.TextField(
                        width=dialogue_field_width,
                        value=block.text,
                        multiline=True,
                        min_lines=3,
                        max_lines=8,
                        on_change=lambda e, item=block:
                            update_edit_text(item, e.control.value),
                        border_color=BORDER,
                        bgcolor=TEXTFIELD_BACKGROUND,
                        focused_border_color=ACCENT,
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=[
                            ft.Button(
                                content=ft.Text("Cancel"),
                                on_click=lambda e: cancel_editing(),
                            ),
                            ft.Button(
                                content=ft.Text("Done"),
                                on_click=lambda e: save_editing(),
                            ),
                        ],
                    ),
                ])

        else:
            children.append(
                ft.Text(
                    description,
                    color=TEXT,
                    size=12,
                    selectable=True,
                )
            )

                # Dialogue block actions
        if block.kind in ("dialogue", "legacy_dialogue"):
            buttons = [
                ft.Button(
                    content=ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.EDIT,
                                size=14,
                            ),
                            ft.Text("Editing" if is_editing else "Edit"),
                        ],
                    ),
                    disabled=is_editing or editing_block is not None,
                    on_click=lambda e, item=block:
                        start_editing(item),
                ),
            ]

            if block.kind == "split":
                actions = []

                if not is_editing:
                    actions.append(
                        ft.Button(
                            content=ft.Row(
                                spacing=5,
                                controls=[
                                    ft.Icon(
                                        ft.Icons.EDIT,
                                        size=14,
                                    ),
                                    ft.Text("Edit"),
                                ],
                            ),
                            disabled=editing_block is not None,
                            on_click=lambda e, item=block:
                                start_editing(item),
                        )
                    )

                actions.append(
                    ft.Button(
                        content=ft.Row(
                            spacing=5,
                            controls=[
                                ft.Icon(
                                    ft.Icons.DELETE_OUTLINE,
                                    size=14,
                                ),
                                ft.Text("Remove"),
                            ],
                        ),
                        bgcolor=DANGER,
                        color=DANGER_TEXT,
                        disabled=editing_block is not None,
                        on_click=lambda e, item=block:
                            remove_block(
                                item,
                                "Remove Split",
                                "Are you sure you want to remove this split?",
                                "Split removed from draft.",
                            ),
                    )
                )

                children.append(
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=actions,
                    )
                )

            if block.kind == "dialogue":
                buttons.append(
                    ft.Button(
                        content=ft.Row(
                            spacing=5,
                            controls=[
                                ft.Icon(
                                    ft.Icons.DELETE_OUTLINE,
                                    size=14,
                                ),
                                ft.Text("Remove"),
                            ],
                        ),
                        bgcolor=DANGER,
                        color=DANGER_TEXT,
                        on_click=lambda e, item=block:
                            remove_dialogue(item),
                    )
                )

            children.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=buttons,
                )
            )

        if block.kind == "function":
            children.append(
                ft.Divider(color=BORDER)
            )

            children.append(
                ft.Text(
                    "Functions",
                    color=ACCENT,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                )
            )

            if block.functions:
                function_controls = []

      
                for function_index, function in enumerate(
                    block.functions,
                    start=1,
                ):
                    function_definition = get_function_definition(
                        function.name
                    )

                    function_has_parameters = bool(
                        function_definition
                        and function_definition.get("parameters")
                    )

                    function_can_be_edited = (
                        function.known
                        and function.editable
                        and function_has_parameters
                    )

                    if function.known:
                        function_title = function.name
                        function_description = short_value(
                            function.arguments
                        )
                        function_color = TEXT
                        warning_color = AVAILABLE
                    else:
                        function_title = (
                            function.name or "Unknown Function"
                        )
                        function_description = short_value(
                            function.source
                        )
                        function_color = ERROR
                        warning_color = ERROR

                    # function name and argument values
                    function_info = ft.Column(
                        spacing=2,
                        expand=True,
                        controls=[
                            ft.Text(
                                function_title,
                                color=function_color,
                                weight=ft.FontWeight.BOLD,
                                size=12,
                            ),
                            ft.Text(
                                function_description,
                                color=MUTED,
                                size=11,
                                selectable=True,
                            ),
                        ],
                    )

                    # edit or warning action
                    if function_can_be_edited:
                        function_action = ft.IconButton(
                            icon=ft.Icons.EDIT,
                            icon_color=ACCENT,
                            icon_size=18,
                            tooltip="Edit Function",
                            disabled=(
                                editing_block is not None
                                or editing_function is not None
                            ),
                            on_click=lambda e, parent=block, item=function:
                                start_editing_function(parent, item),
                        )
                    else:
                        warning_tooltip = (
                            "Known Function — No Parameters"
                            if function.known and not function_has_parameters
                            else (
                                "Function cannot be edited"
                                if function.known
                                else "Unknown Function"
                            )
                        )

                        function_action = ft.IconButton(
                            icon=ft.Icons.WARNING_AMBER_ROUNDED,
                            icon_color=warning_color,
                            icon_size=18,
                            tooltip=warning_tooltip,
                            on_click=lambda e, item=function:
                                show_restriction_notice(
                                    (
                                        "Function cannot be edited"
                                        if item.known
                                        else "Unknown Function"
                                    ),
                                    function_restriction_message(item),
                                ),
                        )

                    # remove action
                    remove_function_button = ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE,
                        icon_color=DANGER,
                        icon_size=18,
                        tooltip="Remove Function",
                        disabled=(
                            editing_block is not None
                            or editing_function is not None
                        ),
                        on_click=lambda e, parent=block, item=function:
                            remove_function_from_block(
                                parent,
                                item,
                            ),
                    )

                    function_row = ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.ReorderableDragHandle(
                                content=ft.Icon(
                                    ft.Icons.DRAG_INDICATOR,
                                    color=MUTED,
                                    size=18,
                                ),
                                mouse_cursor=ft.MouseCursor.GRAB,
                            ),
                            ft.Text(
                                f"{function_index}.",
                                color=MUTED,
                                size=11,
                            ),
                            function_info,
                            function_action,
                            remove_function_button,
                        ],
                    )

                    function_item_controls = [function_row]

                    # show the parameter editor for the selected function
                    if editing_function is function:
                        function_item_controls.extend(
                            make_function_editor(function)
                        )

                    function_controls.append(
                        ft.Container(
                            padding=10,
                            bgcolor=BACKGROUND,
                            border=ft.Border.all(1, BORDER),
                            border_radius=7,
                            content=ft.Column(
                                spacing=4,
                                controls=function_item_controls,
                            ),
                        )
                    )

                children.append(
                    ft.ReorderableListView(
                        spacing=8,
                        padding=0,
                        height=max(75, len(function_controls) * 85),
                        show_default_drag_handles=False,
                        auto_scroller_velocity_scalar=80,
                        on_reorder=lambda e, target=block:
                            handle_function_reorder(e, target),
                        controls=function_controls,
                    )
                )

            else:
                children.append(
                    ft.Text(
                        "No functions added yet.",
                        color=MUTED,
                        size=11,
                    )
                )

            children.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[
                        ft.Button(
                            content=ft.Row(
                                spacing=5,
                                controls=[
                                    ft.Icon(
                                        ft.Icons.ADD,
                                        size=14,
                                    ),
                                    ft.Text("Add Function"),
                                ],
                            ),
                            disabled=(
                                editing_block is not None
                                or editing_function is not None
                            ),
                            on_click=lambda e, item=block:
                                show_function_selector(item),
                        ),
                        ft.Button(
                            content=ft.Row(
                                spacing=5,
                                controls=[
                                    ft.Icon(
                                        ft.Icons.DELETE_OUTLINE,
                                        size=14,
                                    ),
                                    ft.Text("Remove"),
                                ],
                            ),
                            bgcolor=DANGER,
                            color=DANGER_TEXT,
                            disabled=(
                                editing_block is not None
                                or editing_function is not None
                            ),
                            on_click=lambda e, item=block:
                                remove_block(
                                    item,
                                    "Remove _func",
                                    "Are you sure you want to remove this _func and all its functions?",
                                    "_func removed from draft.",
                                ),
                        ),
                    ],
                )
            )

        if block.kind == "split":
            block_id = id(block)
            is_expanded = block_id in expanded_splits

            equal_count = len(block.equal_branch)
            different_count = len(block.different_branch)

            children.append(
                ft.Container(
                    padding=ft.Padding.symmetric(
                        horizontal=8,
                        vertical=6,
                    ),
                    border_radius=6,
                    bgcolor=BUTTON,
                    on_click=lambda e, item=block: toggle_split(item),
                    content=ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(
                                ft.Icons.EXPAND_LESS
                                if is_expanded
                                else ft.Icons.EXPAND_MORE,
                                color=ACCENT,
                                size=20,
                            ),
                            ft.Text(
                                "Collapse Split" if is_expanded else "Expand Split",
                                color=ACCENT,
                                weight=ft.FontWeight.BOLD,
                                size=12,
                            ),
                            ft.Container(expand=True),
                            ft.Text(
                                f"Equal: {equal_count} · Different: {different_count}",
                                color=MUTED,
                                size=11,
                            ),
                        ],
                    ),
                )
            )

            if is_expanded:
                for branch_name, branch in (
                    ("Equal Branch", block.equal_branch),
                    ("Different Branch", block.different_branch),
                ):
                    children.append(
                        ft.Text(
                            branch_name,
                            color=MUTED,
                            weight=ft.FontWeight.BOLD,
                            size=12,
                        )
                    )

                    if branch:
                        branch_controls = [
                            make_block_card(
                                child,
                                child_index,
                                depth + 1,
                            )
                            for child_index, child in enumerate(
                                branch,
                                start=1,
                            )
                        ]

                        children.append(
                            ft.ReorderableListView(
                                spacing=8,
                                padding=ft.Padding.only(left=12),
                                height=min(
                                    420,
                                    calculate_blocks_height(branch, depth + 1),
                                ),
                                show_default_drag_handles=False,
                                auto_scroller_velocity_scalar=80,
                                on_reorder=lambda e, target=branch:
                                    handle_nested_block_reorder(e, target),
                                controls=branch_controls,
                            )
                        )

                    else:
                        children.append(
                            ft.Container(
                                padding=ft.Padding.only(left=12),
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text(
                                            "Empty branch",
                                            color=MUTED,
                                            size=11,
                                        ),
                                        ft.Button(
                                            content=ft.Row(
                                                spacing=5,
                                                controls=[
                                                    ft.Icon(
                                                        ft.Icons.ADD,
                                                        size=14,
                                                    ),
                                                    ft.Text("Add Dialogue"),
                                                ],
                                            ),
                                            on_click=lambda e, target=branch:
                                                add_dialogue_to_branch(target),
                                        ),
                                    ],
                                ),
                            )
                        )
        if block.kind == "split":
            actions = [
                ft.Button(
                    content=ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.EDIT,
                                size=14,
                            ),
                            ft.Text(
                                "Editing" if is_editing else "Edit"
                            ),
                        ],
                    ),
                    disabled=(
                        editing_block is not None
                        and not is_editing
                    ),
                    on_click=lambda e, item=block:
                        start_editing(item),
                ),
                ft.Button(
                    content=ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.DELETE_OUTLINE,
                                size=14,
                            ),
                            ft.Text("Remove"),
                        ],
                    ),
                    bgcolor=DANGER,
                    color=DANGER_TEXT,
                    disabled=editing_block is not None,
                    on_click=lambda e, item=block:
                        remove_block(
                            item,
                            "Remove Split",
                            "Are you sure you want to remove this split?",
                            "Split removed from draft.",
                        ),
                ),
            ]

            children.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=actions,
                )
            )

        if block.kind in ("command", "unknown"):
            definition = COMMAND_DEFINITIONS.get(block.command)

            command_is_known = (
                block.kind == "command"
                and definition is not None
            )

            command_has_parameters = bool(
                definition and definition.get("parameters")
            )

            is_editable = (
                command_is_known
                and definition.get("editable", False)
                and command_has_parameters
            )
            actions = []

            if not is_editable:
                notice_title = (
                    "Command cannot be edited"
                    if block.kind == "command"
                    else "Block cannot be edited"
                )
                notice_message = (
                    command_restriction_message(block)
                    if block.kind == "command"
                    else (
                        "This block is not a documented dialogue entry. "
                        "Its original data is preserved and cannot be edited. "
                        "You can still reorder or remove it."
                    )
                )
                warning_color = (
                    AVAILABLE
                    if command_is_known and not command_has_parameters
                    else ERROR
                )

                warning_tooltip = (
                    "Known Command — No Parameters"
                    if command_is_known and not command_has_parameters
                    else "Why this block cannot be edited"
                )

                actions.append(
                    ft.IconButton(
                        icon=ft.Icons.WARNING_AMBER_ROUNDED,
                        icon_color=warning_color,
                        icon_size=18,
                        tooltip=warning_tooltip,
                        on_click=lambda e, title=notice_title, message=notice_message:
                            show_restriction_notice(title, message),
                    )
                )

            if is_editable:
                actions.append(
                    ft.Button(
                        content=ft.Row(
                            spacing=5,
                            controls=[
                                ft.Icon(
                                    ft.Icons.EDIT,
                                    size=14,
                                ),
                                ft.Text(
                                    "Editing" if is_editing else "Edit"
                                ),
                            ],
                        ),
                        disabled=editing_block is not None and not is_editing,
                        on_click=lambda e, item=block:
                            start_editing(item),
                    )
                )

            if block.kind == "unknown":
                remove_action = lambda e, item=block: remove_block(
                    item,
                    "Remove Block",
                    "Are you sure you want to remove this unrecognized block?",
                    "Block removed from draft.",
                )
            else:
                remove_action = lambda e, item=block: remove_command(item)

            actions.append(
                ft.Button(
                    content=ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.DELETE_OUTLINE,
                                size=14,
                            ),
                            ft.Text("Remove"),
                        ],
                    ),
                    bgcolor=DANGER,
                    color=DANGER_TEXT,
                    on_click=remove_action,
                )
            )

            children.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=actions,
                )
            )

        return ft.Container(
            width=max(
                300,
                int((page.width or PREVIEW_WIDTH) * 0.94) - (depth * 18),
            ),
            bgcolor=BUTTON if is_selected else PANEL,
            border=ft.Border.all(
                1,
                ACCENT if is_selected else BORDER,
            ),
            border_radius=9,
            padding=12,
            on_click=lambda e, item=block: select_block(item),
            content=ft.Column(
                spacing=7,
                controls=children,
            ),
        )


    def calculate_blocks_height(blocks, depth=0):
        total_height = 0

        for block in blocks:
            card_width = max(
                300,
                int((page.width or PREVIEW_WIDTH) * 0.94)
                - (depth * 18),
            )

            # approximate how many lines the description needs
            text_width = max(20, card_width - 48)
            chars_per_line = max(20, int(text_width / 6.5))

            if block.kind == "dialogue":
                description = (
                    f"{block.speaker or 'Narration'}: {block.text}"
                )
            elif block.kind == "legacy_dialogue":
                description = block.text
            elif block.kind == "split":
                description = f"Conditions: {short_value(block.arguments)}"
            elif block.kind == "function":
                description = short_value([
                    function.source
                    for function in block.functions
                ])
            elif block.kind == "command":
                description = short_value(block.arguments)
            else:
                description = short_value(block.source)

            lines = sum(
                max(1, (len(line) + chars_per_line - 1) // chars_per_line)
                for line in str(description).splitlines()
            )

            # card base: padding, header, description and spacing
            block_height = 24 + 20 + (lines * 17) + 7

            if block.kind in ("dialogue", "legacy_dialogue"):
                if editing_block is block:
                    # speaker fields, text field and action buttons
                    text_lines = max(
                        3,
                        min(8, (len(block.text) // chars_per_line) + 1),
                    )
                    block_height += 48 + (text_lines * 24) + 55
                else:
                    block_height += 40

            elif block.kind in ("command", "unknown"):
                # warning, edit and remove actions
                block_height += 40

            elif block.kind == "split":
                # expand/collapse control
                block_height += 32

                if id(block) in expanded_splits:
                    for branch in (
                        block.equal_branch,
                        block.different_branch,
                    ):
                        # branch title
                        block_height += 20

                        if branch:
                            branch_height = calculate_blocks_height(
                                branch,
                                depth + 1,
                            )

                            # match the actual branch ListView height
                            block_height += min(420, branch_height)
                        else:
                            # empty branch label
                            block_height += 18

            total_height += block_height + 8

        return total_height


    def render_blocks():
        blocks_column.controls.clear()

        conversation = get_active_conversation()

        if conversation is None:
            blocks_title.value = "Dialogue Blocks"

            blocks_column.controls.append(
                ft.Text(
                    "No conversation selected.",
                    color=MUTED,
                )
            )
            return

        blocks_title.value = (
            f"Dialogue Blocks — {conversation.name}"
        )

        if not conversation.blocks:
            blocks_column.controls.append(
                ft.Text(
                    "This conversation contains no blocks.",
                    color=MUTED,
                )
            )
            return

        for index, block in enumerate(
            conversation.blocks,
            start=1,
        ):
            blocks_column.controls.append(
                make_block_card(block, index)
            )

        blocks_column.height = max(
            100,
            calculate_blocks_height(conversation.blocks),
        )

    def select_conversation(name):
        nonlocal selected_conversation
        nonlocal selected_block
        nonlocal selected_dialogue_index

        selected_conversation = name
        selected_block = None
        selected_dialogue_index = 0

        render_conversations()
        render_blocks()
        render_preview()
        update_navigation()

        page.update()

    def render_conversations():
        conversation_row.controls.clear()

        if selected_model is None:
            conversation_row.controls.append(
                ft.Text(
                    "No conversations available.",
                    color=MUTED,
                    size=12,
                )
            )
            return

        for conversation in selected_model.conversations:
            conversation_row.controls.append(
                make_tab(
                    conversation.name,
                    selected_conversation == conversation.name,
                    lambda e, name=conversation.name: (
                        select_conversation(name)
                    ),
                    subtitle=(
                        f"{len(conversation.blocks)} blocks"
                    ),
                )
            )

    def select_document(document):
        nonlocal selected_document
        nonlocal selected_model
        nonlocal selected_conversation
        nonlocal selected_block
        nonlocal selected_dialogue_index

        selected_document = document
        selected_model = None
        selected_conversation = None
        selected_block = None
        selected_dialogue_index = 0

        document_label.value = str(
            document.path.resolve().relative_to(root)
        )

        if document.valid:
            selected_model = draft_manager.get_model(document)

            if selected_model.conversations:
                selected_conversation = (
                    selected_model.conversations[0].name
                )
            update_save_controls()

        else:
            status_label.value = "Parsing errors"
            status_label.color = ERROR
            save_changes_button.disabled = True
            restore_previous_button.disabled = True
            discard_changes_button.disabled = True
            add_dialogue_button.disabled = True

        render_files()
        render_conversations()
        render_blocks()
        render_preview()

        page.update()

    def render_files():
        file_row.controls.clear()

        filtered = get_category_documents(selected_category)

        if not filtered:
            file_row.controls.append(
                ft.Text(
                    "No dialogue files found.",
                    color=MUTED,
                    size=12,
                )
            )

        for document in filtered:
            file_row.controls.append(
                make_tab(
                    document.path.name,
                    selected_document is document,
                    lambda e, item=document: select_document(item),
                    subtitle=(
                        "Ready"
                        if document.valid
                        else "Parsing errors"
                    ),
                )
            )

    def select_category(name):
        nonlocal selected_category

        selected_category = name

        render_categories()

        filtered = get_category_documents(name)

        if filtered:
            select_document(filtered[0])
        else:
            select_document_empty()

        page.update()

    def select_document_empty():
        nonlocal selected_document
        nonlocal selected_model
        nonlocal selected_conversation
        nonlocal selected_block
        nonlocal selected_dialogue_index

        selected_document = None
        selected_model = None
        selected_conversation = None
        selected_block = None
        save_changes_button.disabled = True
        restore_previous_button.disabled = True
        discard_changes_button.disabled = True
        add_dialogue_button.disabled = True

        document_label.value = "No file selected"
        status_label.value = "Read-only layout"
        status_label.color = MUTED

        render_files()
        render_conversations()
        render_blocks()
        render_preview()

    def back_to_guard():
        page.floating_action_button = None
        page.scroll = None
        page.update()

        show_guard()

    def render_categories():
        category_row.controls.clear()

        for name, _ in DIALOGUE_CATEGORIES:
            count = len(get_category_documents(name))

            category_row.controls.append(
                make_tab(
                    name,
                    selected_category == name,
                    lambda e, category=name: (
                        select_category(category)
                    ),
                    subtitle=f"{count} files",
                )
            )

    page.add(
        ft.Column(
            expand=False,
            spacing=8,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(
                            "Dialogue Editor",
                            color=TEXT,
                            size=26,
                            weight=ft.FontWeight.BOLD,
                        ),
                        action_button(
                            "Back to Guard",
                            lambda e: back_to_guard(),
                        ),
                    ],
                ),

                # horizontal category tabs
                ft.Container(
                    height=52,
                    content=category_row,
                ),

                # file selector
                ft.Text(
                    "Dialogue Files",
                    color=ACCENT,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Container(
                    height=52,
                    content=file_row,
                ),

                # conversation selector
                ft.Text(
                    "Conversations",
                    color=ACCENT,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Container(
                    height=52,
                    content=conversation_row,
                ),

                # current document
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Container(
                            expand=True,
                            content=document_label,
                        ),
                        status_label,
                    ],
                ),

                # dialogue navigation
                ft.Container(
                    padding=ft.Padding.symmetric(vertical=8),
                    content=navigation_row,
                ),

                # preview remains above the editor
                ft.Container(
                    height=400,
                    bgcolor=BACKGROUND,
                    border=ft.Border.all(1, BORDER),
                    border_radius=12,
                    content=preview_content,
                ),

                ft.Divider(color=BORDER),

                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    wrap=True,
                    controls=[
                        ft.Row(
                            spacing=10,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                blocks_title,
                            ],
                        ),
                        ft.Row(
                            spacing=8,
                            controls=[
                                discard_changes_button,
                                restore_previous_button,
                                save_changes_button,
                            ],
                        ),
                    ],
                ),

                ft.Container(
                    content=blocks_column,
                ),
            ],
        )
    )

    select_category("Opening")