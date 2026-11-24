from dataclasses import dataclass, field
from typing import Any
from core.localization_manager import translate


@dataclass
class PreviewDialogue:
    # original editor block
    block: Any

    # position in the original conversation
    source_index: int

    # position in the preview dialogue list
    dialogue_index: int

    # commands that affect this dialogue
    skip: bool = False
    delay_frames: int = 0
    locked: bool = False

    # effects declared for this dialogue
    effects: list = field(default_factory=list)

    # split context label if inside a branch
    split_label: str | None = None
    branch_label: str | None = None


def get_first_argument(block):
    if not block.arguments:
        return None

    return block.arguments[0]


def get_preview_dialogues(conversation):
    # build a navigation list containing only dialogue lines
    # commands are kept out of the dialogue count but can configure the next dialogue line
    # conditional branches are traversed to collect all possible preview lines

    dialogues = []

    pending_skip = False
    pending_delay = 0
    pending_lock = False

    def process_blocks(blocks, current_split_label=None, current_branch_label=None):
        nonlocal pending_skip, pending_delay, pending_lock

        for source_index, block in enumerate(blocks):

            # regular dialogue
            if block.kind in {"dialogue", "legacy_dialogue"}:

                dialogues.append(
                    PreviewDialogue(
                        block=block,
                        source_index=source_index,
                        dialogue_index=len(dialogues),
                        skip=pending_skip,
                        delay_frames=pending_delay,
                        locked=pending_lock,
                        split_label=current_split_label,
                        branch_label=current_branch_label,
                    )
                )

                # reset one-line commands after applying them
                pending_skip = False
                pending_delay = 0
                pending_lock = False

                continue

            # commands do not count as dialogue lines
            if block.kind == "command":

                if block.command == "_skip":
                    value = get_first_argument(block)

                    if value is None:
                        pending_skip = True

                    elif isinstance(value, bool):
                        pending_skip = value
                        
                elif block.command == "_delay":
                    value = get_first_argument(block)

                    if (
                        isinstance(value, (int, float))
                        and not isinstance(value, bool)
                        and value >= 0
                    ):
                        pending_delay = int(value)

                elif block.command == "_lock":
                    pending_lock = True

                elif block.command == "_effect":
                    # according to the game documentation
                    # effects are declared for the previous line
                    if dialogues:
                        dialogues[-1].effects.append(
                            list(block.arguments)
                        )

                continue

            # traverse conditional branch blocks recursively
            if block.kind == "split":
                args_repr = ", ".join(str(arg) for arg in getattr(block, "arguments", []))
                split_text = translate("dialogue_navigation.split_args_repr", args_repr=args_repr) if args_repr else translate("dialogue_navigation.split")

                if hasattr(block, "equal_branch") and block.equal_branch:
                    process_blocks(
                        block.equal_branch,
                        current_split_label=split_text,
                        current_branch_label=translate("common.equal_branch"),
                    )

                if hasattr(block, "different_branch") and block.different_branch:
                    process_blocks(
                        block.different_branch,
                        current_split_label=split_text,
                        current_branch_label=translate("common.different_branch"),
                    )

                # reset pending commands after split branches
                pending_skip = False
                pending_delay = 0
                pending_lock = False

    if conversation and hasattr(conversation, "blocks"):
        process_blocks(conversation.blocks)

    return dialogues