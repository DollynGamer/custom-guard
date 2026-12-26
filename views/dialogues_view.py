from pathlib import Path
import flet as ft
import asyncio
from copy import deepcopy
import json

from core.dialogue_manager import load_project_dialogues
from core.dialogue_models import EditorBlock, EditorFunction
from core.dialogue_navigation import get_preview_dialogues
from core.dialogue_draft_manager import DialogueDraftManager
from core.localization_manager import translate
from core.dialogue_commands import (
    get_command_categories,
    get_command_definition,
    get_function_categories,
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
from components.common import action_button, make_tab
from components.dialogue_preview import PREVIEW_WIDTH, make_dialogue_preview, register_dialogue_font
from views.dialogues.block_cards import make_block_card
from views.dialogues.blocks import create_command_block, get_scene_actors
from views.dialogues.constants import DIALOGUE_CATEGORIES, LEGACY_CATEGORIES
from views.dialogues.context import EditorContext
from views.dialogues.speakers import resolve_speaker_info
from views.dialogues.state import EditorState
import theme

def show_dialogues(page: ft.Page, project_path, show_guard, notify, show_documentation=None, show_playlist=None):
    # unified dialogue editor layout (read-only stage)

    root = Path(project_path).resolve()
    register_dialogue_font(page)

    if not root.is_dir():
        notify(translate("common.the_project_folder_does_not_exist"), error=True)
        show_guard()
        return

    # the blocks list is the only scrollable (its header holds the rest of the screen),
    # so the native drag auto-scroll of the ReorderableListView also scrolls the page
    page.scroll = None
    page.update()

    documents = load_project_dialogues(root)

    state = EditorState()
    draft_manager = DialogueDraftManager()

    page.clean()


    def handle_block_reorder(e):
        conversation = get_active_conversation()

        if conversation is None:
            return

        if state.editing_block is not None:
            notify(
                translate("dialogues.finish_editing_the_current_dialogue_before"),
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
            if entry.block is state.selected_block:
                state.selected_dialogue_index = index
                break

        render_blocks()
        render_preview()
        update_navigation()
        update_save_controls()

        page.update()

        notify(translate("dialogues.dialogue_blocks_reordered"))

    def handle_nested_block_reorder(e, target_blocks):
        if state.editing_block is not None:
            notify(
                translate("dialogues.finish_editing_the_current_dialogue_before"),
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
            if entry.block is state.selected_block:
                state.selected_dialogue_index = index
                break

        render_blocks()
        render_preview()
        update_navigation()
        update_save_controls()

        page.update()

        notify(translate("dialogues.branch_blocks_reordered"))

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
        padding=ft.Padding.only(top=16, bottom=96),
        expand=True,
        show_default_drag_handles=False,
        auto_scroller_velocity_scalar=80,
        on_reorder=handle_block_reorder,
        controls=[],
    )

    document_label = ft.Text(
        translate("dialogues.no_file_selected"),
        color=theme.MUTED,
        size=12,
        selectable=True,
    )

    status_label = ft.Text(
        translate("dialogues.read_only_layout"),
        color=theme.MUTED,
        size=12,
    )

    blocks_title = ft.Text(
        translate("dialogues.dialogue_blocks"),
        color=theme.TEXT,
        size=18,
        weight=ft.FontWeight.BOLD,
    )

    add_dialogue_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD,
        tooltip=translate("common.add_dialogue"),
        mini=False,
        on_click=lambda e: open_add_menu(),
    )

    page.floating_action_button = add_dialogue_button

    save_changes_button = ft.Button(
        content=translate("common.save_changes"),
        icon=ft.Icons.SAVE,
        disabled=True,
        on_click=lambda e: save_changes(),
    )

    restore_previous_button = ft.Button(
        content=translate("common.restore_previous"),
        icon=ft.Icons.RESTORE,
        disabled=True,
        on_click=lambda e: confirm_restore_previous(),
    )

    discard_changes_button = ft.Button(
        content=translate("common.discard_changes"),
        icon=ft.Icons.UNDO,
        disabled=True,
        on_click=lambda e: confirm_discard_changes(),
    )


    def handle_function_reorder(e, target_block):
        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_editing_before_reordering_functions"),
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

        notify(translate("dialogues.functions_reordered"))


    def update_save_controls():
        has_changes = (
            state.selected_document is not None
            and state.selected_model is not None
            and draft_manager.has_changes(state.selected_document)
        )

        has_backup = (
            state.selected_document is not None
            and has_previous_dialogue(
                root,
                state.selected_document.path,
            )
        )

        save_changes_button.disabled = not has_changes
        restore_previous_button.disabled = not has_backup
        discard_changes_button.disabled = not has_changes

        if has_changes:
            status_label.value = translate("common.unsaved_changes")
            status_label.color = theme.ACCENT

        elif state.selected_document is not None:
            status_label.value = translate("common.all_changes_saved")
            status_label.color = theme.MUTED

        else:
            status_label.value = translate("dialogues.read_only_layout")
            status_label.color = theme.MUTED
        conversation = get_active_conversation()

        add_dialogue_button.disabled = (
            conversation is None
            or state.editing_block is not None
        )

        add_dialogue_button.bgcolor = (
            theme.DISABLED_BUTTON
            if add_dialogue_button.disabled
            else theme.ACCENT
        )

        for button in (
            save_changes_button,
            discard_changes_button,
            restore_previous_button,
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


    def has_unsaved_changes():
        # an active editing operation may contain changes that have not yet been committed to the dialogue model
        if (
            state.editing_block is not None
            or state.editing_function is not None
        ):
            return True

        if state.selected_document is None:
            return False

        return draft_manager.has_changes(state.selected_document)


    def open_add_menu():
        conversation = get_active_conversation()

        if conversation is None:
            return

        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_editing_the_current_block_first"),
                error=True,
            )
            return

        def close_dialog(e=None):
            page.pop_dialog()

        def choose_dialogue(e):
            page.pop_dialog()
            add_dialogue()

        def choose_command(e):
            page.pop_dialog()
            show_command_selector()

        actions = [
            ft.TextButton(
                translate("common.cancel"),
                style=ft.ButtonStyle(color=theme.MUTED),
                on_click=close_dialog,
            ),
            ft.Button(
                content=translate("common.add_dialogue"),
                on_click=choose_dialogue,
                bgcolor=theme.BUTTON,
                color=theme.TEXT,
            ),
        ]

        current_filename = state.selected_document.path.name.lower() if state.selected_document else ""
        is_restricted_file = (
            current_filename in ("boatride.txt", "give.txt", "receive.txt", "cutscene_cassidy.txt")
            or "cassidy" in current_filename
        )

        if state.selected_document.category not in LEGACY_CATEGORIES and not is_restricted_file:
            actions.append(
                ft.Button(
                    content=translate("dialogues.add_command"),
                    on_click=choose_command,
                    bgcolor=theme.BUTTON,
                    color=theme.TEXT,
                )
            )

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=theme.PANEL,
                title=ft.Text(translate("dialogues.add_to_conversation"), color=theme.TEXT),
                content=ft.Text(
                    translate("dialogues.what_would_you_like_to_add"),
                    color=theme.MUTED,
                ),
                actions=actions,
            )
        )


    def open_add_conversation_dialog():
        if state.selected_document is None or state.selected_model is None:
            return

        if state.selected_document.category != "bar":
            notify(translate("dialogues.new_conversations_can_only_be_added"), error=True)
            return

        name_field = ft.TextField(
            label=translate("dialogues.character_conversation_name"),
            hint_text=translate("dialogues.e_g_vannabelle_old_man"),
            autofocus=True,
            color=theme.TEXT,
            bgcolor=theme.BUTTON,
            border_color=theme.BORDER,
        )

        def close_dialog(e=None):
            page.pop_dialog()

        def confirm_add(e):
            new_name = (name_field.value or "").strip()

            if not new_name:
                notify(translate("dialogues.conversation_name_cannot_be_empty"), error=True)
                return

            # check if conversation with this name already exists
            existing_names = [conv.name for conv in state.selected_model.conversations]
            if new_name in existing_names:
                notify(translate("dialogues.a_conversation_with_this_name_already"), error=True)
                return

            page.pop_dialog()

            # create a new conversation block structure
            from core.dialogue_models import EditorConversation, EditorBlock

            # bar conversations usually start with a default dialogue block or empty
            initial_block = EditorBlock(
                kind="dialogue",
                source=["", "Self"],
                text="",
                speaker="Self",
                editable=True,
            )

            new_conversation = EditorConversation(
                name=new_name,
                blocks=[initial_block],
            )

            state.selected_model.conversations.append(new_conversation)
            state.selected_conversation = new_name
            state.selected_block = initial_block
            state.selected_dialogue_index = 0

            render_conversations()
            render_blocks()
            render_preview()
            update_navigation()
            update_save_controls()

            page.update()
            notify(translate("dialogues.conversation_new_name_added_successfully", new_name=new_name))

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=theme.PANEL,
                title=ft.Text(translate("dialogues.add_new_conversation"), color=theme.TEXT),
                content=ft.Container(
                    width=320,
                    height=90,
                    content=name_field,
                ),
                actions=[
                    ft.TextButton(
                        translate("common.cancel"),
                        style=ft.ButtonStyle(color=theme.MUTED),
                        on_click=close_dialog,
                    ),
                    ft.Button(
                        content=translate("dialogues.add"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                        on_click=confirm_add,
                    ),
                ],
            )
        )


    def remove_conversation(conversation):
        if state.selected_document is None or state.selected_model is None:
            return

        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_editing_before_removing_conversation"),
                error=True,
            )
            return

        def confirm_remove(e):
            page.pop_dialog()

            if conversation not in state.selected_model.conversations:
                return

            was_selected = (
                state.selected_conversation == conversation.name
            )

            state.selected_model.conversations.remove(conversation)

            if was_selected:
                state.selected_conversation = (
                    state.selected_model.conversations[0].name
                    if state.selected_model.conversations
                    else None
                )

                state.selected_block = None
                state.selected_dialogue_index = 0

            render_conversations()
            render_blocks()
            render_preview()
            update_navigation()
            update_save_controls()

            page.update()

            notify(
                translate(
                    "dialogues.character_conversation_removed",
                    name=conversation.name,
                )
            )

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=theme.PANEL,
                title=ft.Text(
                    translate("dialogues.remove_character_conversation"),
                    color=theme.TEXT,
                ),
                content=ft.Text(
                    translate(
                        "dialogues.confirm_remove_character_conversation",
                        name=conversation.name,
                    ),
                    color=theme.MUTED,
                ),
                actions=[
                    ft.TextButton(
                        translate("common.cancel"),
                        style=ft.ButtonStyle(color=theme.MUTED),
                        on_click=lambda e: page.pop_dialog(),
                    ),
                    ft.Button(
                        content=translate("common.remove"),
                        bgcolor=theme.DANGER,
                        color=theme.DANGER_TEXT,
                        on_click=confirm_remove,
                    ),
                ],
            )
        )


    def show_command_selector():
        selected_command = {"value": None}

        command_description = ft.Text(
            translate("dialogues.select_a_command_to_see_its"),
            color=theme.MUTED,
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
            select_button.bgcolor = theme.BUTTON
            select_button.color = theme.TEXT

            command_definition = get_command_definition(command) or {}

            command_description.value = command_definition.get(
                "description",
                translate("dialogues.no_description_available"),
            )

            for control in command_list.controls:
                if getattr(control, "data", None) == command:
                    control.bgcolor = theme.ACCENT
                    control.border = ft.Border.all(1, theme.ACCENT)
                elif getattr(control, "data", None) is not None:
                    control.bgcolor = theme.BUTTON
                    control.border = ft.Border.all(1, theme.BORDER)

            page.update()

        for category, commands in get_command_categories().items():
            command_list.controls.append(
                ft.Text(
                    category,
                    color=theme.ACCENT,
                    weight=ft.FontWeight.BOLD,
                    size=13,
                )
            )

            for command in commands:
                command_list.controls.append(
                    ft.Container(
                        data=command,
                        padding=10,
                        bgcolor=theme.BUTTON,
                        border=ft.Border.all(1, theme.BORDER),
                        border_radius=8,
                        on_click=select_command,
                        content=ft.Text(command, color=theme.TEXT),
                    )
                )

        def close_dialog(e=None):
            page.pop_dialog()

        def confirm_selection(e):
            command = selected_command["value"]

            if command is None:
                notify(translate("dialogues.select_a_command_first"), error=True)
                return

            page.pop_dialog()
            add_command(command)

        select_button = ft.Button(
            content=translate("dialogues.select"),
            disabled=True,
            bgcolor=theme.DISABLED_BUTTON,
            color=theme.DISABLED_TEXT,
            on_click=confirm_selection,
        )

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=theme.PANEL,
                title=ft.Text(
                    translate("dialogues.select_command"),
                    color=theme.TEXT,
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
                            ft.Divider(color=theme.BORDER),
                            command_description,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton(
                        translate("common.cancel"),
                        style=ft.ButtonStyle(color=theme.MUTED),
                        on_click=lambda e: page.pop_dialog(),
                    ),
                    select_button,
                ],
            )
        )

    
    def add_function_to_block(block, function_name):
        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_editing_the_current_block_first"),
                error=True,
            )
            return

        definition = get_function_definition(function_name)

        if definition is None:
            notify(
                translate("dialogues.function_definition_not_found"),
                error=True,
            )
            return

        if not definition.get("available_in_selector", True):
            notify(
                translate("dialogues.this_function_is_not_available_in"),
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

        notify(translate("dialogues.function_name_added_successfully", function_name=function_name))


    def remove_function_from_block(block, function):
        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_editing_the_current_block_first"),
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

            notify(translate("dialogues.name_removed_successfully", name=function.name))

        def cancel_remove(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=theme.PANEL,
                title=ft.Text(
                    translate("common.remove_function"),
                    color=theme.TEXT,
                ),
                content=ft.Text(
                    translate("dialogues.are_you_sure_you_want_to", name=function.name),
                    color=theme.MUTED,
                ),
                actions=[
                    ft.TextButton(
                        translate("common.cancel"),
                        on_click=cancel_remove,
                    ),
                    ft.Button(
                        content=translate("common.remove"),
                        bgcolor=theme.DANGER,
                        color=theme.DANGER_TEXT,
                        on_click=confirm_remove,
                    ),
                ],
            )
        )


    def show_function_selector(block):
        selected_function = {"value": None}

        function_description = ft.Text(
            translate("dialogues.select_a_function_to_see_its"),
            color=theme.MUTED,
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
            content=translate("common.add_function"),
            disabled=True,
            bgcolor=theme.DISABLED_BUTTON,
            color=theme.DISABLED_TEXT,
        )

        def select_function(e):
            function_name = e.control.data

            selected_function["value"] = function_name

            definition = get_function_definition(function_name) or {}

            function_description.value = definition.get(
                "description",
                translate("dialogues.no_description_available"),
            )

            select_button.disabled = False
            select_button.bgcolor = theme.BUTTON
            select_button.color = theme.TEXT

            for control in function_list.controls:
                if getattr(control, "data", None) == function_name:
                    control.bgcolor = theme.ACCENT
                    control.border = ft.Border.all(1, theme.ACCENT)

                elif getattr(control, "data", None) is not None:
                    control.bgcolor = theme.BUTTON
                    control.border = ft.Border.all(1, theme.BORDER)

            page.update()

        available_functions_dict = get_available_functions()

        for category, functions in get_function_categories().items():
            available_functions = [
                name
                for name in functions
                if name in available_functions_dict
            ]

            if not available_functions:
                continue

            function_list.controls.append(
                ft.Text(
                    category,
                    color=theme.ACCENT,
                    weight=ft.FontWeight.BOLD,
                    size=13,
                )
            )

            for function_name in available_functions:
                function_list.controls.append(
                    ft.Container(
                        data=function_name,
                        padding=10,
                        bgcolor=theme.BUTTON,
                        border=ft.Border.all(1, theme.BORDER),
                        border_radius=8,
                        on_click=select_function,
                        content=ft.Text(
                            function_name,
                            color=theme.TEXT,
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
                bgcolor=theme.PANEL,
                title=ft.Text(
                    translate("dialogues.select_function"),
                    color=theme.TEXT,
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
                            ft.Divider(color=theme.BORDER),
                            function_description,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton(
                        translate("common.cancel"),
                        style=ft.ButtonStyle(color=theme.MUTED),
                        on_click=lambda e: page.pop_dialog(),
                    ),
                    select_button,
                ],
            )
        )


    def save_changes():
        if state.selected_document is None or state.selected_model is None:
            return

        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_editing_the_current_dialogue_before_saving"),
                error=True,
            )
            return

        if not draft_manager.has_changes(state.selected_document):
            update_save_controls()
            page.update()
            return

        try:
            result = save_dialogue(
                root,
                state.selected_document,
                state.selected_model,
            )

            # replace the old parsed document with the saved version
            for index, document in enumerate(documents):
                if document.path.resolve() == state.selected_document.path.resolve():
                    documents[index] = result.document
                    break

            state.selected_document = result.document

            # rebuild the draft using the newly saved document
            draft_manager.remove_draft(state.selected_document)
            state.selected_model = draft_manager.get_model(state.selected_document)

            status_label.value = translate("common.all_changes_saved")
            status_label.color = theme.MUTED

            render_files()
            render_conversations()
            render_blocks()
            render_preview()
            update_save_controls()

            if result.status == "unchanged":
                notify(translate("dialogues.no_changes_needed_to_be_saved"))
            else:
                notify(translate("dialogues.dialogue_changes_saved_successfully"))

        except DialogueConflictError as error:
            notify(
                translate("dialogues.save_conflict_error", error=error),
                error=True,
            )

        except DialogueValidationError as error:
            notify(
                translate("dialogues.dialogue_validation_failed_error", error=error),
                error=True,
            )

        except DialogueSaveError as error:
            notify(
                translate("dialogues.could_not_save_dialogue_error", error=error),
                error=True,
            )

        except Exception as error:
            notify(
                translate("dialogues.unexpected_save_error_error", error=error),
                error=True,
            )

        page.update()

    def discard_changes():
        if state.selected_document is None:
            return

        # rebuild the draft from the current disk version
        state.selected_model = draft_manager.restore_previous(
            state.selected_document
        )

        state.selected_conversation = (
            state.selected_model.conversations[0].name
            if state.selected_model.conversations
            else None
        )

        state.selected_block = None
        state.selected_dialogue_index = 0
        state.editing_block = None
        state.edit_original_values = None
        state.editing_function = None
        state.function_original_arguments = None

        render_files()
        render_conversations()
        render_blocks()
        render_preview()
        update_save_controls()

        page.update()

        notify(translate("common.unsaved_changes_discarded"))

    def restore_previous():
        if state.selected_document is None:
            return

        try:
            old_document = state.selected_document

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

            state.selected_document = restored_document
            state.selected_model = draft_manager.get_model(
                restored_document
            )

            state.selected_conversation = (
                state.selected_model.conversations[0].name
                if state.selected_model.conversations
                else None
            )

            state.selected_block = None
            state.selected_dialogue_index = 0
            state.editing_block = None
            state.edit_original_values = None
            state.editing_function = None
            state.function_original_arguments = None

            render_files()
            render_conversations()
            render_blocks()
            render_preview()
            update_save_controls()

            page.update()

            notify(translate("dialogues.previous_dialogue_version_restored_successfully"))

        except DialogueConflictError as error:
            notify(translate("dialogues.restore_conflict_error", error=error), error=True)

        except DialogueValidationError as error:
            notify(translate("dialogues.restored_dialogue_validation_failed_error", error=error), error=True)

        except DialogueSaveError as error:
            notify(translate("dialogues.could_not_restore_dialogue_error", error=error), error=True)

        except Exception as error:
            notify(translate("dialogues.unexpected_restore_error_error", error=error), error=True)

        page.update()

    def confirm_discard_changes():
        if state.selected_document is None:
            return

        if not draft_manager.has_changes(state.selected_document):
            return

        def confirm(e):
            page.pop_dialog()
            discard_changes()

        def cancel(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=theme.PANEL,
                title=ft.Text(translate("common.discard_changes")),
                content=ft.Text(
                    translate("dialogues.discard_all_unsaved_changes_to_this")
                ),
                actions=[
                    ft.TextButton(translate("common.cancel"), on_click=cancel, style=ft.ButtonStyle(color=theme.TEXT, bgcolor=theme.BUTTON)),
                    ft.TextButton(translate("common.discard"), on_click=confirm, style=ft.ButtonStyle(color=theme.TEXT, bgcolor=theme.DANGER)),
                ],
            )
        )

    def confirm_restore_previous():
        if state.selected_document is None:
            return

        if not has_previous_dialogue(
            root,
            state.selected_document.path,
        ):
            notify(
                translate("common.no_previous_version_is_available"),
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
                bgcolor=theme.PANEL,
                title=ft.Text(translate("common.restore_previous")),
                content=ft.Text(
                    translate("dialogues.restore_the_previous_saved_version_of")
                ),
                actions=[
                    ft.TextButton(translate("common.cancel"), on_click=cancel, style=ft.ButtonStyle(color=theme.TEXT, bgcolor=theme.BUTTON)),
                    ft.TextButton(translate("dialogues.restore"), on_click=confirm, style=ft.ButtonStyle(color=theme.TEXT, bgcolor=theme.DANGER)),
                ],
            )
        )
    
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

    def get_active_conversation():
        if state.selected_model is None:
            return None

        for conversation in state.selected_model.conversations:
            if conversation.name == state.selected_conversation:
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
                token == state.playback_token
                and state.effects_active_token == token
            ):
                if state.preview_text_control is None:
                    return

                visible_count = len(state.preview_text_control.controls)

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

                    control = state.preview_character_controls[index]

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
            if token == state.playback_token:
                for control in state.preview_character_controls:
                    control.offset = ft.Offset(0, 0)

                if state.effects_active_token == token:
                    try:
                        page.update()
                    except RuntimeError:
                        pass


    async def run_typewriter(token, full_text, delay_seconds=0, auto_skip=False, effects=None):
        # wait for the configured dialogue delay
        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)

        if token != state.playback_token:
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
            state.effects_active_token = token
            page.run_task(
                run_effects,
                token,
                shake_ranges,
                spin_ranges
            )

        index = 0

        while index < len(text):
            if token != state.playback_token:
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
                if index >= len(state.preview_character_controls):
                    break

                control = state.preview_character_controls[index]
                control.content.value = character

                state.preview_text_control.controls.append(control)

                index += 1

            try:
                page.update()
            except RuntimeError as error:
                if "destroyed session" in str(error):
                    return
                raise
            await asyncio.sleep(pause)

        if token != state.playback_token:
            return

        # automatically advance after the line finishes
        if auto_skip:
            await asyncio.sleep(0.03)

            if token == state.playback_token:
                navigate_dialogue(1, automatic=True)

    def select_dialogue(block):
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is block:
                state.selected_dialogue_index = index
                state.selected_block = block
                return

        state.selected_block = block


    def navigate_dialogue(direction, automatic=False):
        entries = get_preview_entries()

        if not entries:
            return

        new_index = state.selected_dialogue_index + direction

        if not 0 <= new_index < len(entries):
            return

        # do not allow manual advancement through a locked line
        if direction > 0 and not automatic:
            current_entry = entries[state.selected_dialogue_index]

            if current_entry.locked:
                return

        state.selected_dialogue_index = new_index
        state.selected_block = entries[new_index].block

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
                    translate("dialogues.no_dialogue_lines"),
                    color=theme.MUTED,
                    size=12,
                )
            )
            return

        index = max(
            0,
            min(state.selected_dialogue_index, len(entries) - 1),
        )

        current_entry = entries[index]

        nav_elements = []

        # If the dialogue is inside a split branch, show the split info and branch type
        if current_entry.split_label:
            nav_elements.append(
                ft.Text(
                    current_entry.split_label,
                    color=theme.ACCENT,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER,
                )
            )

        if current_entry.branch_label:
            nav_elements.append(
                ft.Text(
                    current_entry.branch_label,
                    color=theme.MUTED,
                    size=11,
                    weight=ft.FontWeight.W_500,
                    text_align=ft.TextAlign.CENTER,
                )
            )

        nav_elements.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
                controls=[
                    action_button(
                        translate("dialogues.previous"),
                        lambda e: navigate_dialogue(-1),
                        disabled=index == 0,
                    ),
                    ft.Text(
                        translate("dialogues.dialogue_value_count", value=index + 1, count=len(entries)),
                        color=theme.TEXT,
                        size=13,
                        weight=ft.FontWeight.BOLD,
                    ),
                    action_button(
                        translate("dialogues.next"),
                        lambda e: navigate_dialogue(1),
                        disabled=(
                            index >= len(entries) - 1
                            or current_entry.locked
                        ),
                    ),
                ]
            )
        )

        navigation_row.controls.append(
            ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
                controls=nav_elements,
            )
        )


    def render_preview():
        conversation = get_active_conversation()

        # invalidate any previous animation
        state.playback_token += 1
        current_token = state.playback_token
        state.effects_active_token = None

        preview_content.controls.clear()
        state.preview_text_control = None
        state.preview_character_controls = []

        if conversation is None:
            preview_content.controls.append(
                ft.Text(
                    translate("dialogues.select_a_conversation_to_preview_its"),
                    color=theme.MUTED,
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
                min(state.selected_dialogue_index, len(entries) - 1),
            )
            entry = entries[index]

        block = entry.block if entry else None

        actors, focused_actor_index = get_scene_actors(
            conversation,
            block,
            project_path=project_path,
        )

        speaker_label = ""
        dialogue_text = translate("dialogues.this_conversation_has_no_dialogue_lines")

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
        state.preview_character_controls = [
            ft.Container(
                content=ft.Text(
                    "",
                    font_family="Frickbears",
                    color=theme.DIALOG_TEXT,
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

        state.preview_text_control = ft.Row(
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
                    content=make_actor_stage(actors, focused_index=focused_actor_index),
                ),

                make_dialogue_preview(
                    speaker=speaker_label,
                    dialogue_text=dialogue_text,
                    project_path=project_path,
                    width=preview_width,
                    text_control=state.preview_text_control,
                ),
            ],
        )

        preview_content.controls.append(preview_stack)
        update_navigation()

        # while editing, show the complete text without animation
        if state.editing_block is block:
            state.preview_text_control.value = dialogue_text
            return

        if block is None:
            state.preview_text_control.value = dialogue_text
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

    def update_edit_speaker(block, value, icon_container=None, info_label=None):
        block.speaker = value

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()

    
    def start_editing(block):
        if state.editing_block is not None:
            cancel_editing()

        state.selected_block = block

        if block.kind in ("dialogue", "legacy_dialogue"):
            entries = get_preview_entries()

            for index, entry in enumerate(entries):
                if entry.block is block:
                    state.selected_dialogue_index = index
                    break

        state.editing_block = block

        state.edit_original_values = {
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
        if state.editing_block is not block:
            return

        while len(block.arguments) <= index:
            block.arguments.append(None)

        block.arguments[index] = value

        update_save_controls()
        page.update()


    def update_split_value_argument(block, value, field):
        if state.editing_block is not block:
            return

        try:
            parsed_value = json.loads(value)

        except json.JSONDecodeError:
            state.split_value_errors.add(id(block))
            field.error_text = translate("dialogues.enter_a_valid_json_value")
            return

        state.split_value_errors.discard(id(block))
        field.error_text = None

        update_edit_argument(
            block,
            2,
            parsed_value,
        )


    def start_editing_function(function):
        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_the_current_editing_operation_first"),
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

        state.editing_function = function
        state.function_original_arguments = deepcopy(function.arguments)

        render_blocks()
        update_save_controls()
        page.update()


    def update_function_argument(function, index, value):
        if state.editing_function is not function:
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

        # keep the source synchronized with the edited arguments
        function.source = [
            function.name,
            *deepcopy(function.arguments),
        ]

        # rebuild the scene using the updated function
        render_preview()


    def update_function_list_item(
        function,
        parameter_index,
        item_index,
        value,
    ):
        if state.editing_function is not function:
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
        state.editing_function = None
        state.function_original_arguments = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def cancel_function_editing():
        if state.editing_function is None:
            return

        state.editing_function.arguments = deepcopy(
            state.function_original_arguments
        )

        state.editing_function = None
        state.function_original_arguments = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def save_editing():
        if (
            state.editing_block is not None
            and state.editing_block.kind == "split"
            and id(state.editing_block) in state.split_value_errors
        ):
            notify(
                translate("dialogues.enter_a_valid_json_value_before"),
                error=True,
            )
            return

        if state.editing_block is not None:
            state.split_value_errors.discard(id(state.editing_block))

        state.editing_block = None
        state.edit_original_values = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def cancel_editing():
        if state.editing_block is None or state.edit_original_values is None:
            return

        if hasattr(state.editing_block, "text"):
            state.editing_block.text = state.edit_original_values["text"]

        if hasattr(state.editing_block, "speaker"):
            state.editing_block.speaker = state.edit_original_values["speaker"]

        state.editing_block.arguments = deepcopy(
            state.edit_original_values["arguments"]
        )

        state.split_value_errors.discard(id(state.editing_block))
        state.editing_block = None
        state.edit_original_values = None

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()


    def select_block(block):
        if block.kind in ("dialogue", "legacy_dialogue"):
            select_dialogue(block)
        else:
            state.selected_block = block

        render_blocks()
        render_preview()
        page.update()


    async def scroll_to_new_dialogue(block):
        await asyncio.sleep(0.1)

        try:
            await blocks_column.scroll_to(scroll_key=f"dialogue_block_{id(block)}", duration=500, curve=ft.AnimationCurve.EASE_IN_OUT)
        except Exception as ex:
            print("scroll_to failed:", repr(ex))


    def add_dialogue():
        conversation = get_active_conversation()

        if conversation is None:
            return

        if state.editing_block is not None:
            notify(
                translate("dialogues.finish_editing_the_current_dialogue_first"),
                error=True,
            )
            return

        is_legacy = (
            state.selected_document.category in LEGACY_CATEGORIES
        )

        if is_legacy:
            new_block = EditorBlock(
                kind="legacy_dialogue",
                source="",
                text="",
                editable=True,
            )
        else:
            new_block = EditorBlock(
                kind="dialogue",
                source=["", "Self"],
                text="",
                speaker="Self",
                editable=True,
            )

        # determine insertion point
        target_blocks = conversation.blocks
        insert_index = len(target_blocks)

        if state.selected_block is not None:
            container, index = find_block_container(
                conversation.blocks,
                state.selected_block,
            )

            if container is not None:
                target_blocks = container
                insert_index = index + 1

        # insert immediately after the selected block
        target_blocks.insert(insert_index, new_block)

        state.selected_block = new_block

        # find the new block in preview navigation
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is new_block:
                state.selected_dialogue_index = index
                break

        # open the new block for editing
        start_editing(new_block)

        update_save_controls()
        render_conversations()

        page.update()
        page.run_task(scroll_to_new_dialogue, new_block)


    def add_command(command):
        conversation = get_active_conversation()

        if conversation is None:
            return

        current_filename = state.selected_document.path.name.lower() if state.selected_document else ""
        is_restricted_file = (
            current_filename in ("boatride.txt", "give.txt", "receive.txt", "cutscene_cassidy.txt")
            or "cassidy" in current_filename
        )

        if (
            state.selected_document.category in LEGACY_CATEGORIES
            or is_restricted_file
        ):
            notify(
                translate("dialogues.commands_cannot_be_added_to_this"),
                error=True,
            )
            return

        if state.editing_block is not None:
            notify(
                translate("dialogues.finish_editing_the_current_block_first"),
                error=True,
            )
            return

        new_block = create_command_block(command)

        if new_block is None:
            definition = get_function_definition(command) or {}
            arguments = [
                param.get("default")
                for param in definition.get("parameters", [])
                if not param.get("optional", False)
            ]
            new_block = EditorBlock(
                kind="command",
                command=command,
                source=[command, *arguments],
                arguments=arguments,
                editable=True,
            )

        target_blocks = conversation.blocks
        insert_index = len(target_blocks)

        if state.selected_block is not None:
            container, index = find_block_container(
                conversation.blocks,
                state.selected_block,
            )

            if container is not None:
                target_blocks = container
                insert_index = index + 1

        target_blocks.insert(insert_index, new_block)
        
        state.selected_block = new_block
        state.editing_block = None  

        update_save_controls()
        render_conversations()
        render_blocks()
        render_preview()

        page.update()
        page.run_task(scroll_to_new_dialogue, new_block)

        notify(translate("dialogues.command_command_added_successfully", command=command))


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
        conversation = get_active_conversation()

        if conversation is None:
            return

        if state.editing_block is not None:
            notify(
                translate("dialogues.finish_editing_the_current_dialogue_first"),
                error=True,
            )
            return

        if state.selected_document.category in LEGACY_CATEGORIES:
            notify(
                translate("dialogues.new_dialogue_blocks_cannot_be_added"),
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

        state.selected_block = new_block

        # find the new block in preview navigation
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is new_block:
                state.selected_dialogue_index = index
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
                bgcolor=theme.PANEL,
                title=ft.Text(
                    title,
                    color=theme.TEXT,
                ),
                content=ft.Text(
                    message,
                    color=theme.MUTED,
                ),
                actions=[
                    ft.TextButton(
                        translate("common.close"),
                        on_click=lambda e: page.pop_dialog(),
                    ),
                ],
            )
        )


    def remove_block(block, title, question, success_message):
        conversation = get_active_conversation()

        if conversation is None:
            return

        if state.editing_block is block:
            notify(
                translate("dialogues.finish_editing_this_block_before_removing"),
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


            state.selected_block = None

            entries = get_preview_entries()

            if entries:
                state.selected_dialogue_index = min(
                    state.selected_dialogue_index,
                    len(entries) - 1,
                )
                state.selected_block = entries[state.selected_dialogue_index].block
            else:
                state.selected_dialogue_index = 0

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
                bgcolor=theme.PANEL,
                title=ft.Text(
                    title,
                    color=theme.TEXT,
                ),
                content=ft.Text(
                    question,
                    color=theme.MUTED,
                ),
                actions=[
                    ft.TextButton(
                        translate("common.cancel"),
                        on_click=cancel_remove,
                    ),
                    ft.Button(
                        content=translate("common.remove"),
                        on_click=confirm_remove,
                        bgcolor=theme.DANGER,
                        color=theme.DANGER_TEXT,
                    ),
                ],
            )
        )


    def remove_dialogue(block):
        remove_block(
            block,
            translate("dialogues.remove_dialogue"),
            translate("dialogues.are_you_sure_you_want_to_remove"),
            translate("dialogues.dialogue_removed_from_draft"),
        )


    def remove_command(block):
        name = block.command or translate("dialogues.this_block")

        remove_block(
            block,
            translate("dialogues.remove_command"),
            translate("dialogues.are_you_sure_you_want_to", name=name),
            translate("dialogues.command_removed_from_draft"),
        )


    def toggle_split(block):
        block_id = id(block)

        if block_id in state.expanded_splits:
            state.expanded_splits.remove(block_id)
        else:
            state.expanded_splits.add(block_id)

        render_blocks()
        page.update()


    def toggle_function(block):
        block_id = id(block)

        if block_id in state.expanded_functions:
            state.expanded_functions.remove(block_id)
        else:
            state.expanded_functions.add(block_id)

        render_blocks()
        page.update()

    
    def render_blocks():
        blocks_column.controls.clear()

        conversation = get_active_conversation()

        if conversation is None:
            blocks_title.value = translate("dialogues.dialogue_blocks")

            blocks_column.controls.append(
                ft.Text(
                    translate("dialogues.no_conversation_selected"),
                    color=theme.MUTED,
                )
            )
            return

        blocks_title.value = (
            translate("dialogues.dialogue_blocks_name", name=conversation.name)
        )

        if not conversation.blocks:
            blocks_column.controls.append(
                ft.Text(
                    translate("dialogues.this_conversation_contains_no_blocks"),
                    color=theme.MUTED,
                )
            )
            return

        for index, block in enumerate(
            conversation.blocks,
            start=1,
        ):
            blocks_column.controls.append(
                make_block_card(ctx, block, index)
            )

    def select_conversation(name):
        state.selected_conversation = name
        state.selected_block = None
        state.selected_dialogue_index = 0

        render_conversations()
        render_blocks()
        render_preview()
        update_navigation()

        page.update()

    
    def open_photo_caption_dialog():
        if state.selected_model is None:
            return

        if state.editing_block is not None or state.editing_function is not None:
            notify(
                translate("dialogues.finish_editing_the_current_block_first"),
                error=True,
            )
            return

        metadata = state.selected_model.metadata

        caption_field = ft.TextField(
            label=translate("dialogues.photo_caption"),
            value=str(metadata.get("PHOTO_CAPTION", "")),
            multiline=True,
            min_lines=3,
            max_lines=8,
            autofocus=True,
            color=theme.TEXT,
            bgcolor=theme.BUTTON,
            border_color=theme.BORDER,
        )

        def save_caption(e):
            metadata["PHOTO_CAPTION"] = caption_field.value or ""

            page.pop_dialog()

            update_save_controls()
            page.update()

            notify(
                translate("dialogues.photo_caption_updated_save_changes_to")
            )

        def cancel_caption(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=theme.PANEL,
                title=ft.Text(
                    translate("dialogues.edit_photo_caption"),
                    color=theme.TEXT,
                ),
                content=ft.Container(
                    width=420,
                    content=caption_field,
                ),
                actions=[
                    ft.TextButton(
                        translate("common.cancel"),
                        style=ft.ButtonStyle(color=theme.MUTED),
                        on_click=cancel_caption,
                    ),
                    ft.Button(
                        content=translate("common.save"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                        on_click=save_caption,
                    ),
                ],
            )
        )


    
    def render_conversations():
        conversation_row.controls.clear()

        if state.selected_model is None:
            conversation_row.controls.append(
                ft.Text(
                    translate("dialogues.no_conversations_available"),
                    color=theme.MUTED,
                    size=12,
                )
            )
            return

        
        for conversation in state.selected_model.conversations:
            delete_button = None

            if state.selected_document.category == "bar":
                delete_button = ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_color=theme.ERROR,
                    icon_size=14,
                    width=18,
                    height=18,
                    padding=0,
                    tooltip=translate(
                        "dialogues.remove_character_conversation"
                    ),
                    on_click=lambda e, item=conversation: (
                        remove_conversation(item)
                    ),
                )

            conversation_row.controls.append(
                make_tab(
                    conversation.name,
                    state.selected_conversation == conversation.name,
                    lambda e, name=conversation.name: (
                        select_conversation(name)
                    ),
                    subtitle=translate(
                        "dialogues.count_blocks",
                        count=len(conversation.blocks),
                    ),
                    trailing=delete_button,
                )
            )

        # photo caption button for ending_dialogue.txt
        if (
            state.selected_document is not None
            and state.selected_document.path.name.lower() == "ending_dialogue.txt"
        ):
            conversation_row.controls.append(
                ft.Button(
                    content=translate("dialogues.photo_caption"),
                    bgcolor=theme.BUTTON,
                    color=theme.TEXT,
                    on_click=lambda e: open_photo_caption_dialog(),
                )
            )

        # add a conversation button for bar files
        if (
            state.selected_document
            and state.selected_document.category == "bar"
        ):
            conversation_row.controls.append(
                ft.IconButton(
                    icon=ft.Icons.ADD_ROUNDED,
                    icon_color=theme.ACCENT,
                    tooltip=translate("dialogues.add_character_conversation"),
                    bgcolor=theme.BUTTON,
                    on_click=lambda e: open_add_conversation_dialog(),
                )
            )


    def select_document(document):
        state.selected_document = document
        state.selected_model = None
        state.selected_conversation = None
        state.selected_block = None
        state.selected_dialogue_index = 0

        document_label.value = str(
            document.path.resolve().relative_to(root)
        )

        if document.valid:
            state.selected_model = draft_manager.get_model(document)

            if state.selected_model.conversations:
                state.selected_conversation = (
                    state.selected_model.conversations[0].name
                )
            update_save_controls()

        else:
            status_label.value = translate("dialogues.parsing_errors")
            status_label.color = theme.ERROR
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

        filtered = get_category_documents(state.selected_category)

        if not filtered:
            file_row.controls.append(
                ft.Text(
                    translate("dialogues.no_dialogue_files_found"),
                    color=theme.MUTED,
                    size=12,
                )
            )

        for document in filtered:
            file_row.controls.append(
                make_tab(
                    document.path.name,
                    state.selected_document is document,
                    lambda e, item=document: select_document(item),
                    subtitle=(
                        translate("dialogues.ready")
                        if document.valid
                        else translate("dialogues.parsing_errors")
                    ),
                )
            )

    def select_category(name):
        state.selected_category = name

        render_categories()

        filtered = get_category_documents(name)

        if filtered:
            select_document(filtered[0])
        else:
            select_document_empty()

        page.update()

    def select_document_empty():
        state.selected_document = None
        state.selected_model = None
        state.selected_conversation = None
        state.selected_block = None
        save_changes_button.disabled = True
        restore_previous_button.disabled = True
        discard_changes_button.disabled = True
        add_dialogue_button.disabled = True

        document_label.value = translate("dialogues.no_file_selected")
        status_label.value = translate("dialogues.read_only_layout")
        status_label.color = theme.MUTED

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
                    state.selected_category == name,
                    lambda e, category=name: (
                        select_category(category)
                    ),
                    subtitle=translate("dialogues.count_files", count=count),
                )
            )

    ctx = EditorContext(
        page=page,
        project_path=project_path,
        state=state,
        add_dialogue_to_branch=add_dialogue_to_branch,
        cancel_editing=cancel_editing,
        cancel_function_editing=cancel_function_editing,
        handle_function_reorder=handle_function_reorder,
        handle_nested_block_reorder=handle_nested_block_reorder,
        remove_block=remove_block,
        remove_command=remove_command,
        remove_dialogue=remove_dialogue,
        remove_function_from_block=remove_function_from_block,
        save_editing=save_editing,
        save_function_editing=save_function_editing,
        select_block=select_block,
        show_function_selector=show_function_selector,
        show_restriction_notice=show_restriction_notice,
        start_editing=start_editing,
        start_editing_function=start_editing_function,
        toggle_split=toggle_split,
        toggle_function=toggle_function,
        update_edit_argument=update_edit_argument,
        update_edit_speaker=update_edit_speaker,
        update_edit_text=update_edit_text,
        update_function_argument=update_function_argument,
        update_function_list_item=update_function_list_item,
        update_split_value_argument=update_split_value_argument,
    )

    blocks_column.header = ft.Column(
        expand=False,
        spacing=8,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        translate("dialogues.dialogue_editor"),
                        color=theme.TEXT,
                        size=26,
                        weight=ft.FontWeight.BOLD,
                    ),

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
                                lambda e: back_to_guard(),
                            ),
                        ],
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
                translate("dialogues.dialogue_files"),
                color=theme.ACCENT,
                size=12,
                weight=ft.FontWeight.BOLD,
            ),
            ft.Container(
                height=52,
                content=file_row,
            ),

            # conversation selector
            ft.Text(
                translate("dialogues.conversations"),
                color=theme.ACCENT,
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
                bgcolor=theme.BACKGROUND,
                border=ft.Border.all(1, theme.BORDER),
                border_radius=12,
                content=preview_content,
            ),

            ft.Divider(color=theme.BORDER),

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
            ft.Container(height=16)
        ],
    )
    page.add(blocks_column)

    select_category("Opening")