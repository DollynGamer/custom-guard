from dataclasses import dataclass, field
from typing import Any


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


def get_first_argument(block):
    if not block.arguments:
        return None

    return block.arguments[0]


def get_preview_dialogues(conversation):
    # build a navigation list containing only dialogue lines
    # commands are kept out of the dialogue count but can configure the next dialogue line
    # conditional branches are intentionally not traversed

    dialogues = []

    pending_skip = False
    pending_delay = 0
    pending_lock = False

    for source_index, block in enumerate(conversation.blocks):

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

        # a conditional branch cannot be predicted safely
        # do not allow pending commands to leak past it
        if block.kind == "split":
            pending_skip = False
            pending_delay = 0
            pending_lock = False

    return dialogues