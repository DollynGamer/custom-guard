from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import flet as ft

    from core.dialogue_manager import DialogueDocument
    from core.dialogue_models import EditorBlock, EditorDocument, EditorFunction


@dataclass
class EditorState:
    # a new instance is created every time the dialogue view is opened

    # navigation
    selected_category: str = "Opening"
    selected_document: DialogueDocument | None = None
    selected_model: EditorDocument | None = None
    selected_conversation: str | None = None  # conversation name
    selected_block: EditorBlock | None = None
    selected_dialogue_index: int = 0

    # editing a dialogue or command block
    editing_block: EditorBlock | None = None
    edit_original_values: dict | None = None

    # editing a function inside a _func block
    editing_function: EditorFunction | None = None
    function_original_arguments: list | None = None

    # preview playback / focus
    preview_text_control: ft.Control | None = None
    preview_character_controls: list[ft.Control] = field(default_factory=list)
    playback_token: int = 0
    effects_active_token: int | None = None
    focused_actor_index: int | None = None

    # ids of blocks (id(block)) with a visible split editor or an invalid value
    expanded_splits: set[int] = field(default_factory=set)
    split_value_errors: set[int] = field(default_factory=set)

    # ids of blocks (id(block)) with expanded functions
    expanded_functions: set[int] = field(default_factory=set)