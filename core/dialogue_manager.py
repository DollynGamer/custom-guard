import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import hashlib

from core.dialogue_commands import KNOWN_COMMANDS, KNOWN_FUNCTIONS
from core.localization_manager import translate

LEGACY_FILES = {
    "opening_dialogue.txt": "opening_legacy",
    "SPOILERS/cutscenes/ending_dialogue.txt": "ending_legacy",
}


@dataclass
class DialogueIssue:
    level: str
    location: str
    message: str


@dataclass
class DialogueBlock:
    kind: str
    data: Any
    children: list = field(default_factory=list)


@dataclass
class DialogueDocument:
    path: Path
    category: str
    raw_text: str
    data: Any = None
    blocks: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    source_sha256: str | None = None

    @property
    def valid(self):
        return not any(
            issue.level == "error"
            for issue in self.issues
        )


def remove_trailing_commas(text: str) -> str:
    # remove trailing commas outside JSON strings, this function does not modify the original file

    result = []
    index = 0
    in_string = False
    escaped = False

    while index < len(text):
        char = text[index]

        if in_string:
            result.append(char)

            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False

            index += 1
            continue

        if char == '"':
            in_string = True
            result.append(char)
            index += 1
            continue

        if char == ",":
            next_index = index + 1

            while (
                next_index < len(text)
                and text[next_index].isspace()
            ):
                next_index += 1

            if (
                next_index < len(text)
                and text[next_index] in "}]"
            ):
                index += 1
                continue

        result.append(char)
        index += 1

    return "".join(result)


def identify_category(relative_path: Path) -> str:
    name = relative_path.name
    parts = relative_path.parts

    normalized = relative_path.as_posix()

    if normalized in LEGACY_FILES:
        return LEGACY_FILES[normalized]

    if len(parts) >= 3 and parts[-3:-1] == (
        "dialogue", "bar"
    ):
        return "bar"

    if name == "boatride.txt":
        return "boatride"

    if name.startswith("cutscene_"):
        if name == "cutscene_Opening.txt":
            return "opening"

        if name == "cutscene_Cassidy.txt":
            return "ending"

        return "cutscene"

    return "miscellaneous"


def discover_dialogues(project_path):
    # find dialogue documents inside a guard project

    root = Path(project_path)

    locations = [
        root / "opening_dialogue.txt",
        root / "dialogue",
        root / "SPOILERS" / "dialogue",
        root / "SPOILERS" / "cutscenes" / "ending_dialogue.txt",
    ]

    found = []

    for location in locations:
        if location.is_file():
            found.append(location)

        elif location.is_dir():
            found.extend(
                path
                for path in location.rglob("*.txt")
                if path.is_file()
            )

    return sorted(set(found))


def make_issue(level, location, message):
    return DialogueIssue(level, location, message)


def parse_blocks(entries, issues, location="DIALOGUE"):
    # interpret dialogue entries recursively, original entry data is preserved in every block

    blocks = []

    if not isinstance(entries, list):
        issues.append(
            make_issue(
                "error",
                location,
                translate("dialogue_manager.expected_an_array_of_dialogue_entries"),
            )
        )
        return blocks

    for index, entry in enumerate(entries):
        current = f"{location}[{index}]"

        if not isinstance(entry, list) or not entry:
            issues.append(
                make_issue(
                    "warning",
                    current,
                    translate("dialogue_manager.unrecognized_dialogue_entry_structure"),
                )
            )

            blocks.append(
                DialogueBlock("unknown", entry)
            )
            continue

        first = entry[0]

        if not isinstance(first, str):
            issues.append(
                make_issue(
                    "warning",
                    current,
                    translate("dialogue_manager.entry_does_not_start_with_a"),
                )
            )

            blocks.append(
                DialogueBlock("unknown", entry)
            )
            continue

        # regular dialogue
        if not first.startswith("_"):
            if (
                len(entry) >= 2
                and isinstance(entry[1], str)
            ):
                blocks.append(
                    DialogueBlock("dialogue", entry)
                )
            else:
                issues.append(
                    make_issue(
                        "warning",
                        current,
                        translate("dialogue_manager.dialogue_should_contain_text_and_speaker"),
                    )
                )

                blocks.append(
                    DialogueBlock("unknown", entry)
                )

            continue

        # conditional dialogue
        if first == "_split":
            children = []

            if (
                len(entry) >= 6
                and isinstance(entry[4], list)
                and isinstance(entry[5], list)
            ):
                children = [
                    parse_blocks(
                        entry[4],
                        issues,
                        f"{current}.equal",
                    ),
                    parse_blocks(
                        entry[5],
                        issues,
                        f"{current}.different",
                    ),
                ]
            else:
                issues.append(
                    make_issue(
                        "error",
                        current,
                        translate("dialogue_manager.invalid_split_structure"),
                    )
                )

            blocks.append(
                DialogueBlock(
                    "split",
                    entry,
                    children,
                )
            )
            continue

        # function collection
        if first == "_func":
            if (
                len(entry) < 2
                or not isinstance(entry[1], list)
            ):
                issues.append(
                    make_issue(
                        "error",
                        current,
                        translate("common.func_requires_an_array_of_functions"),
                    )
                )
            else:
                for function_index, function in enumerate(entry[1]):
                    function_location = (
                        f"{current}.functions[{function_index}]"
                    )

                    if (
                        not isinstance(function, list)
                        or not function
                        or not isinstance(function[0], str)
                    ):
                        issues.append(
                            make_issue(
                                "warning",
                                function_location,
                                translate("dialogue_manager.unrecognized_function_structure"),
                            )
                        )
                        continue

                    if function[0] not in KNOWN_FUNCTIONS:
                        issues.append(
                            make_issue(
                                "warning",
                                function_location,
                                translate("dialogue_manager.unknown_function_value", value=function[0]),
                            )
                        )

            blocks.append(
                DialogueBlock("function", entry)
            )
            continue

        # other commands
        if first in KNOWN_COMMANDS:
            blocks.append(
                DialogueBlock("command", entry)
            )
        else:
            issues.append(
                make_issue(
                    "warning",
                    current,
                    translate("dialogue_manager.unknown_command_first", first=first),
                )
            )

            blocks.append(
                DialogueBlock("unknown_command", entry)
            )

    return blocks


def load_dialogue(project_path, file_path):
    # read and inspect a dialogue file without changing it

    root = Path(project_path).resolve()
    path = Path(file_path).resolve()

    if not path.is_relative_to(root):
        raise ValueError(
            translate("dialogue_manager.dialogue_file_must_be_inside_the")
        )

    relative = path.relative_to(root)
    category = identify_category(relative)

    # capture the exact source bytes for conflict detection
    source_bytes = path.read_bytes()
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()

    # preserve the existing universal newline behavior
    raw_text = source_bytes.decode("utf-8-sig")
    raw_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    document = DialogueDocument(
        path=path,
        category=category,
        raw_text=raw_text,
        source_sha256=source_sha256,
    )

    try:
        normalized = remove_trailing_commas(raw_text)
        document.data = json.loads(normalized)

    except json.JSONDecodeError as error:
        document.issues.append(
            make_issue(
                "error",
                translate("dialogue_manager.line_lineno_column_colno", lineno=error.lineno, colno=error.colno),
                error.msg,
            )
        )
        return document

    if not isinstance(document.data, dict):
        document.issues.append(
            make_issue(
                "error",
                "root",
                translate("dialogue_manager.expected_a_json_object"),
            )
        )
        return document

    # bar conversations use character names as keys
    if category == "bar":
        for character, entries in document.data.items():
            document.blocks.append(
                DialogueBlock(
                    "conversation",
                    character,
                    parse_blocks(
                        entries,
                        document.issues,
                        character,
                    ),
                )
            )

        if (
            relative.name == "receive.txt"
            and "GENERIC" not in document.data
        ):
            document.issues.append(
                make_issue(
                    "warning",
                    "GENERIC",
                    translate("dialogue_manager.receive_dialogue_should_include_a_generic"),
                )
            )

        return document

    entries = document.data.get("DIALOGUE")

    if entries is None:
        document.issues.append(
            make_issue(
                "error",
                "DIALOGUE",
                translate("common.missing_dialogue_field"),
            )
        )
        return document

    # legacy opening and ending files contain strings
    # rather than [text, speaker] dialogue entries
    if category in {"opening_legacy", "ending_legacy"}:
        if not isinstance(entries, list):
            document.issues.append(
                make_issue(
                    "error",
                    "DIALOGUE",
                    translate("common.legacy_dialogue_must_be_an_array"),
                )
            )
            return document

        for index, entry in enumerate(entries):
            if isinstance(entry, str):
                document.blocks.append(
                    DialogueBlock("legacy_dialogue", entry)
                )
            else:
                document.issues.append(
                    make_issue(
                        "warning",
                        f"DIALOGUE[{index}]",
                        translate("dialogue_manager.expected_a_legacy_dialogue_string"),
                    )
                )

                document.blocks.append(
                    DialogueBlock("unknown", entry)
                )

        return document

    document.blocks = parse_blocks(
        entries,
        document.issues,
    )

    return document


def load_project_dialogues(project_path):
    # load every discovered dialogue document

    documents = []

    for path in discover_dialogues(project_path):
        documents.append(
            load_dialogue(project_path, path)
        )

    return documents