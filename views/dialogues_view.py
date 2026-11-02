from pathlib import Path
import flet as ft
import asyncio

from core.dialogue_manager import load_project_dialogues
from core.dialogue_models import EditorBlock, build_editor_document
from core.dialogue_scene import build_scene_state
from core.character_manager import get_character, get_character_icon
from core.project_info import get_guard_name, get_guard_icon_path
from core.dialogue_navigation import get_preview_dialogues
from core.dialogue_draft_manager import DialogueDraftManager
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
from theme import (ACCENT, BACKGROUND, BORDER, BUTTON, ERROR, MUTED, PANEL, TEXT, TEXTFIELD_BACKGROUND, DIALOG_TEXT, DANGER, DANGER_TEXT)

PREVIEW_WIDTH = 1320


DIALOGUE_CATEGORIES = [
    ("Opening", {"opening", "opening_legacy"}),
    ("Bar Conversations", {"bar"}),
    ("Cutscenes", {"cutscene"}),
    ("Endings", {"ending", "ending_legacy"}),
    ("Boatride", {"boatride"}),
    ("Miscellaneous", {"miscellaneous"}),
]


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
    selected_dialogue_index = 0
    preview_text_control = None
    preview_character_controls = []
    playback_token = 0
    effects_active_token = None
    draft_manager = DialogueDraftManager()

    page.clean()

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

    blocks_column = ft.Column(
        spacing=8,
        expand=False,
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

    add_dialogue_button = ft.Button(
        content="Add Dialogue",
        on_click=lambda e: add_dialogue(),
    )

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

    def save_changes():
        nonlocal selected_document
        nonlocal selected_model

        if selected_document is None or selected_model is None:
            return

        if editing_block is not None:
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

            page.update()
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
            "text": block.text,
            "speaker": getattr(block, "speaker", None),
        }

        render_blocks()
        render_preview()
        update_save_controls()
        page.update()

    def save_editing():
        nonlocal editing_block
        nonlocal edit_original_values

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

        editing_block.text = edit_original_values["text"]

        if hasattr(editing_block, "speaker"):
            editing_block.speaker = edit_original_values["speaker"]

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

        conversation.blocks.append(new_block)

        selected_block = new_block

        # find the new block in the preview navigation
        entries = get_preview_entries()

        for index, entry in enumerate(entries):
            if entry.block is new_block:
                selected_dialogue_index = index
                break

        # open the new block immediately for editing
        start_editing(new_block)

        update_save_controls()
        render_conversations()

        page.update()
        page.run_task(scroll_to_new_dialogue, new_block)


    def remove_dialogue(block):
        conversation = get_active_conversation()

        if conversation is None:
            return

        if editing_block is block:
            notify(
                "Finish editing the dialogue before removing it.",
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

            notify("Dialogue removed from draft.")

        def cancel_remove(e):
            page.pop_dialog()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Remove Dialogue"),
                content=ft.Text(
                    "Are you sure you want to remove this dialogue?"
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

        elif block.command == "_func":
            heading = f"{index}. _func"
            description = short_value(block.functions)

        elif block.kind == "command":
            heading = f"{index}. {block.command}"
            description = short_value(block.arguments)

        else:
            heading = f"{index}. Unknown Block"
            description = short_value(block.source)

        children = [
            ft.Text(
                heading,
                color=ACCENT,
                weight=ft.FontWeight.BOLD,
                size=13,
            ),
        ]

        if is_editing and block.kind in ("dialogue", "legacy_dialogue"):

            if block.kind == "dialogue":
                info = resolve_speaker_info(block.speaker, project_path)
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
                    content=icon_content,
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
                            ft.Text("Edit"),
                        ],
                    ),
                    on_click=lambda e, item=block:
                        start_editing(item),
                ),
            ]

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

        if block.kind == "split":
            children.append(
                ft.Text(
                    "Equal Branch",
                    color=MUTED,
                    weight=ft.FontWeight.BOLD,
                    size=12,
                )
            )

            if block.equal_branch:
                for child_index, child in enumerate(
                    block.equal_branch,
                    start=1,
                ):
                    children.append(
                        make_block_card(
                            child,
                            child_index,
                            depth + 1,
                        )
                    )
            else:
                children.append(
                    ft.Text(
                        "Empty branch",
                        color=MUTED,
                        size=11,
                    )
                )

            children.append(
                ft.Text(
                    "Different Branch",
                    color=MUTED,
                    weight=ft.FontWeight.BOLD,
                    size=12,
                )
            )

            if block.different_branch:
                for child_index, child in enumerate(
                    block.different_branch,
                    start=1,
                ):
                    children.append(
                        make_block_card(
                            child,
                            child_index,
                            depth + 1,
                        )
                    )
            else:
                children.append(
                    ft.Text(
                        "Empty branch",
                        color=MUTED,
                        size=11,
                    )
                )

        return ft.Container(
            key=ft.ScrollKey(f"dialogue_block_{id(block)}"),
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
                                add_dialogue_button,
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