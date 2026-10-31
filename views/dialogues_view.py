from pathlib import Path
import flet as ft

from core.dialogue_manager import load_project_dialogues
from core.dialogue_models import build_editor_document
from core.dialogue_scene import build_scene_state
from core.character_manager import get_character
from components.dialogue_actors import make_actor_stage
from components.common import action_button
from components.dialogue_preview import make_dialogue_preview, register_dialogue_font
from theme import (ACCENT, BACKGROUND, BORDER, BUTTON, ERROR, MUTED, PANEL, TEXT)

PREVIEW_WIDTH = 1320


DIALOGUE_CATEGORIES = [
    ("Opening", {"opening", "opening_legacy"}),
    ("Bar Conversations", {"bar"}),
    ("Cutscenes", {"cutscene"}),
    ("Endings", {"ending", "ending_legacy"}),
    ("Boatride", {"boatride"}),
    ("Miscellaneous", {"miscellaneous"}),
]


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

    def first_dialogue(blocks):
        # find a previewable line, including nested split branches

        for block in blocks:
            if block.kind in ("dialogue", "legacy_dialogue"):
                return block

            if block.kind == "split":
                result = first_dialogue(block.equal_branch)

                if result is not None:
                    return result

                result = first_dialogue(block.different_branch)

                if result is not None:
                    return result

        return None

    def get_active_conversation():
        if selected_model is None:
            return None

        for conversation in selected_model.conversations:
            if conversation.name == selected_conversation:
                return conversation

        return None


    def render_preview():
        conversation = get_active_conversation()

        preview_content.controls.clear()

        if conversation is None:
            preview_content.controls.append(
                ft.Text(
                    "Select a conversation to preview its dialogue.",
                    color=MUTED,
                    size=13,
                )
            )
            return

        block = selected_block

        if block is None:
            block = first_dialogue(conversation.blocks)

        actors = get_scene_actors(
            conversation,
            block,
        )

        speaker_label = ""
        dialogue_text = "This conversation has no dialogue lines."

        if block is not None:

            if block.kind == "dialogue":
                dialogue_text = block.text

                # only registered characters receive a nameplate
                if block.speaker:
                    normalized_speaker = block.speaker.strip().casefold()

                    if normalized_speaker and normalized_speaker != "narration":
                        speaker_label = block.speaker.strip()

            elif block.kind == "legacy_dialogue":
                dialogue_text = block.text

            elif block.kind == "split":
                dialogue_text = (
                    f"_split {short_value(block.arguments)}"
                )

            elif block.command == "_func":
                dialogue_text = short_value(
                    block.functions,
                    300,
                )

            elif block.kind == "command":
                dialogue_text = (
                    f"{block.command} "
                    f"{short_value(block.arguments)}"
                )

            else:
                dialogue_text = short_value(
                    block.source,
                    300,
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
                # actor layer positioned above the dialogue box
                ft.Container(
                    left=0,
                    top=0,
                    width=preview_width,
                    height=ACTOR_BOTTOM,
                    alignment=ft.Alignment.BOTTOM_CENTER,
                    content=make_actor_stage(actors),
                ),

                # dialogue box
                make_dialogue_preview(
                    speaker=speaker_label,
                    dialogue_text=dialogue_text,
                    project_path=project_path,
                    width=preview_width,
                ),
            ],
        )

        preview_content.controls.append(preview_stack)


    def handle_resize(e):
        render_preview()
        page.update()

    page.on_resize = handle_resize


    def select_block(block):
        nonlocal selected_block

        selected_block = block

        render_blocks()
        render_preview()
        page.update()

    def make_block_card(block, index, depth=0):
        is_selected = selected_block is block

        if block.kind == "dialogue":
            heading = f"{index}. Dialogue"
            speaker = block.speaker or "Narration"

            description = f"{speaker}: {block.text}"

        elif block.kind == "legacy_dialogue":
            heading = f"{index}. Legacy Dialogue"
            description = block.text

        elif block.kind == "split":
            heading = f"{index}. _split"
            description = (
                f"Conditions: {short_value(block.arguments)}"
            )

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
            ft.Text(
                description,
                color=TEXT,
                size=12,
                selectable=True,
            ),
        ]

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
        nonlocal selected_conversation, selected_block

        selected_conversation = name
        selected_block = None

        render_conversations()
        render_blocks()
        render_preview()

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

        selected_document = document
        selected_model = None
        selected_conversation = None
        selected_block = None

        document_label.value = str(
            document.path.resolve().relative_to(root)
        )

        if document.valid:
            selected_model = build_editor_document(document)

            if selected_model.conversations:
                selected_conversation = (
                    selected_model.conversations[0].name
                )

            status_label.value = "Read-only layout"
            status_label.color = MUTED

        else:
            status_label.value = "Parsing errors"
            status_label.color = ERROR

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

        selected_document = None
        selected_model = None
        selected_conversation = None
        selected_block = None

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

                # preview remains above the editor
                ft.Container(
                    height=400,
                    bgcolor=BACKGROUND,
                    border=ft.Border.all(1, BORDER),
                    border_radius=12,
                    content=preview_content,
                ),

                ft.Divider(color=BORDER),

                # block editor area (read-only for now)
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        blocks_title,
                        ft.Text(
                            "Select a block to update the preview",
                            color=MUTED,
                            size=11,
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