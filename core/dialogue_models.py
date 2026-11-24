from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from core.dialogue_manager import DialogueDocument
from core.dialogue_commands import get_available_functions
from core.localization_manager import translate


@dataclass
class EditorBlock:
    kind: str
    source: Any

    text: str = ""
    speaker: str = ""
    command: str = ""

    arguments: list = field(default_factory=list)
    functions: list = field(default_factory=list)

    equal_branch: list = field(default_factory=list)
    different_branch: list = field(default_factory=list)

    editable: bool = False

@dataclass
class EditorFunction:
    source: Any

    name: str = ""
    arguments: list = field(default_factory=list)

    editable: bool = False
    known: bool = False


@dataclass
class EditorConversation:
    name: str
    blocks: list = field(default_factory=list)


@dataclass
class EditorDocument:
    category: str
    path: Any
    conversations: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    issues: list = field(default_factory=list)

    # a complete, independent copy of the parsed source
    original_data: Any = None


def build_editor_function(entry):
    original = deepcopy(entry)

    if (
        not isinstance(entry, list)
        or not entry
        or not isinstance(entry[0], str)
    ):
        return EditorFunction(
            source=original,
        )

    function_name = entry[0]
    available_functions = get_available_functions()

    known = function_name in available_functions

    return EditorFunction(
        source=original,
        name=function_name,
        arguments=deepcopy(entry[1:]),
        editable=known,
        known=known,
    )


def build_editor_functions(entries):
    if not isinstance(entries, list):
        return []

    return [
        build_editor_function(entry)
        for entry in entries
    ]


def build_editor_block(entry):
    # convert one source entry into an editor-friendly block
    # this function never modifies the source entry

    original = deepcopy(entry)

    if not isinstance(entry, list) or not entry:
        return EditorBlock(
            kind="unknown",
            source=original,
        )

    identifier = entry[0]

    if not isinstance(identifier, str):
        return EditorBlock(
            kind="unknown",
            source=original,
        )

    # regular dialogue line
    if not identifier.startswith("_"):
        if (
            len(entry) >= 2
            and isinstance(entry[1], str)
        ):
            return EditorBlock(
                kind="dialogue",
                source=original,
                text=identifier,
                speaker=entry[1],
                editable=True,
            )

        return EditorBlock(
            kind="unknown",
            source=original,
        )

    # conditional branch
    if identifier == "_split":
        block = EditorBlock(
            kind="split",
            source=original,
            command=identifier,
            arguments=deepcopy(entry[1:4]),
        )

        if (
            len(entry) >= 6
            and isinstance(entry[4], list)
            and isinstance(entry[5], list)
        ):
            block.equal_branch = build_editor_blocks(entry[4])
            block.different_branch = build_editor_blocks(entry[5])

        return block

    # function collection
    if identifier == "_func":
        functions = []

        if len(entry) >= 2 and isinstance(entry[1], list):
            functions = build_editor_functions(entry[1])

        return EditorBlock(
            kind="function",
            source=original,
            command=identifier,
            functions=functions,
        )

    # special handling for _option
    if identifier == "_option":
        arguments = (
            deepcopy(entry[1])
            if len(entry) == 2 and isinstance(entry[1], list)
            else deepcopy(entry[1:])
        )

        return EditorBlock(
            kind="command",
            source=original,
            command=identifier,
            arguments=arguments,
        )

    # keep every other command intact, including unknown ones
    return EditorBlock(
        kind="command",
        source=original,
        command=identifier,
        arguments=deepcopy(entry[1:]),
    )


def build_editor_blocks(entries):
    if not isinstance(entries, list):
        return []

    return [
        build_editor_block(entry)
        for entry in entries
    ]


def build_editor_document(document: DialogueDocument):
    # build a visual-editor representation of a parsed document
    # Invalid documents are rejected instead of being partially converted into an editable structure

    if not document.valid:
        raise ValueError(
            translate("dialogue_models.cannot_build_an_editor_model_from", path=document.path)
        )

    if not isinstance(document.data, dict):
        raise ValueError(
            translate("dialogue_models.dialogue_document_must_contain_a_root")
        )

    model = EditorDocument(
        category=document.category,
        path=document.path,
        issues=deepcopy(document.issues),
        original_data=deepcopy(document.data),
    )

    # bar files contain separate conversations per character
    if document.category == "bar":
        for character, entries in document.data.items():
            model.conversations.append(
                EditorConversation(
                    name=character,
                    blocks=build_editor_blocks(entries),
                )
            )

        return model

    # legacy files use a different dialogue representation
    if document.category in {
        "opening_legacy",
        "ending_legacy",
    }:
        entries = document.data.get("DIALOGUE", [])

        blocks = []

        for entry in entries:
            if isinstance(entry, str):
                blocks.append(
                    EditorBlock(
                        kind="legacy_dialogue",
                        source=entry,
                        text=entry,
                        editable=True,
                    )
                )
            else:
                blocks.append(
                    EditorBlock(
                        kind="unknown",
                        source=deepcopy(entry),
                    )
                )

        model.conversations.append(
            EditorConversation(
                name="DIALOGUE",
                blocks=blocks,
            )
        )

    else:
        model.conversations.append(
            EditorConversation(
                name="DIALOGUE",
                blocks=build_editor_blocks(
                    document.data.get("DIALOGUE", [])
                ),
            )
        )

    # preserve other root fields such as FIRST_PERSON
    # and PHOTO_CAPTION without interpreting them yet
    model.metadata = {
        key: deepcopy(value)
        for key, value in document.data.items()
        if key != "DIALOGUE"
    }

    return model


def count_blocks(blocks):
    # count blocks recursively, including nested _split branches

    total = 0

    for block in blocks:
        total += 1

        if block.kind == "split":
            total += count_blocks(block.equal_branch)
            total += count_blocks(block.different_branch)

    return total


def get_document_statistics(model):
    # return basic information for testing and future UI summaries

    statistics = {
        "conversations": len(model.conversations),
        "blocks": 0,
        "dialogue": 0,
        "legacy_dialogue": 0,
        "commands": 0,
        "functions": 0,
        "splits": 0,
        "unknown": 0,
    }

    def inspect(blocks):
        for block in blocks:
            statistics["blocks"] += 1

            if block.kind == "dialogue":
                statistics["dialogue"] += 1

            elif block.kind == "legacy_dialogue":
                statistics["legacy_dialogue"] += 1

            elif block.kind == "command":
                statistics["commands"] += 1

            elif block.kind == "function":
                statistics["functions"] += 1

            elif block.kind == "split":
                statistics["splits"] += 1
                inspect(block.equal_branch)
                inspect(block.different_branch)

            else:
                statistics["unknown"] += 1

    for conversation in model.conversations:
        inspect(conversation.blocks)

    return statistics