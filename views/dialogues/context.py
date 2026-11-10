# everything the block card builders need from the dialogue view

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

if TYPE_CHECKING:
    import flet as ft

    from views.dialogues.state import EditorState

Callback = Callable[..., Any]


@dataclass
class EditorContext:
    page: ft.Page
    project_path: str | Path
    state: EditorState

    # handlers implemented by the dialogue view
    add_dialogue_to_branch: Callback
    cancel_editing: Callback
    cancel_function_editing: Callback
    handle_function_reorder: Callback
    handle_nested_block_reorder: Callback
    remove_block: Callback
    remove_command: Callback
    remove_dialogue: Callback
    remove_function_from_block: Callback
    save_editing: Callback
    save_function_editing: Callback
    select_block: Callback
    show_function_selector: Callback
    show_restriction_notice: Callback
    start_editing: Callback
    start_editing_function: Callback
    toggle_split: Callback
    toggle_function: Callback
    update_edit_argument: Callback
    update_edit_speaker: Callback
    update_edit_text: Callback
    update_function_argument: Callback
    update_function_list_item: Callback
    update_split_value_argument: Callback
