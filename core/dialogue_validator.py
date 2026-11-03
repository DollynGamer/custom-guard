from dataclasses import dataclass, field
from typing import Any
from core.dialogue_serializer import serialize_document
from core.dialogue_commands import KNOWN_COMMANDS, KNOWN_FUNCTIONS


@dataclass
class ValidationIssue:
    level: str
    location: str
    message: str


@dataclass
class ValidationResult:
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def valid(self):
        return not any(
            issue.level == "error"
            for issue in self.issues
        )

    @property
    def errors(self):
        return [
            issue for issue in self.issues
            if issue.level == "error"
        ]

    @property
    def warnings(self):
        return [
            issue for issue in self.issues
            if issue.level == "warning"
        ]

    @property
    def infos(self):
        return [
            issue for issue in self.issues
            if issue.level == "info"
        ]

    def add(self, level, location, message):
        self.issues.append(
            ValidationIssue(level, location, message)
        )


def is_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    )


def is_integer(value):
    return type(value) is int


def validate_function(function, result, location):
    if (
        not isinstance(function, list)
        or not function
        or not isinstance(function[0], str)
        or not function[0]
    ):
        result.add(
            "error",
            location,
            "Function must be a non-empty array "
            "starting with its name.",
        )
        return

    name = function[0]
    arguments = function[1:]

    if name not in KNOWN_FUNCTIONS:
        result.add(
            "warning",
            location,
            f"Unknown function: {name}. "
            "Its original parameters will be preserved.",
        )
        return

    # validate only signatures confirmed by the developer documentation
    if name == "setActor":
        if (
            len(arguments) != 1
            or not is_integer(arguments[0])
            or arguments[0] < 0
        ):
            result.add(
                "error",
                location,
                "setActor requires one non-negative integer pose ID.",
            )

    elif name == "playMusic":
        if (
            len(arguments) != 2
            or not isinstance(arguments[0], str)
            or not is_number(arguments[1])
        ):
            result.add(
                "error",
                location,
                "playMusic requires a track name and numeric volume.",
            )

    elif name == "fadeMusic":
        if (
            len(arguments) != 3
            or not isinstance(arguments[0], str)
            or not is_number(arguments[1])
            or not is_number(arguments[2])
        ):
            result.add(
                "error",
                location,
                "fadeMusic requires a sound name, "
                "numeric volume and numeric duration.",
            )

    elif name in {"fadeIn", "fadeOut"}:
        if (
            len(arguments) != 1
            or not is_number(arguments[0])
            or arguments[0] < 0
        ):
            result.add(
                "error",
                location,
                f"{name} requires one non-negative numeric duration.",
            )

    elif name == "addActor":
        if (
            len(arguments) != 2
            or not is_integer(arguments[0])
            or not isinstance(arguments[1], str)
        ):
            result.add(
                "error",
                location,
                "addActor requires an integer pose ID "
                "and a sprite name.",
            )

    elif name == "night6":
        if (
            len(arguments) != 1
            or arguments[0] not in ("vanny", "michael")
        ):
            result.add(
                "error",
                location,
                "night6 requires the route 'vanny' or 'michael'.",
            )

    # other known functions remain supported without strict parameter validation at this stag


def validate_entries(entries, result, location="DIALOGUE"):
    if not isinstance(entries, list):
        result.add(
            "error",
            location,
            "Dialogue entries must be an array.",
        )
        return

    previous_dialogue = False
    previous_skip = False

    for index, entry in enumerate(entries):
        current = f"{location}[{index}]"

        if not isinstance(entry, list) or not entry:
            result.add(
                "error",
                current,
                "Entry must be a non-empty array.",
            )
            previous_dialogue = False
            previous_skip = False
            continue

        identifier = entry[0]

        if not isinstance(identifier, str):
            result.add(
                "error",
                current,
                "Entry identifier must be a string.",
            )
            previous_dialogue = False
            previous_skip = False
            continue

        if not identifier.startswith("_"):
            if (
                len(entry) < 2
                or not isinstance(entry[1], str)
            ):
                result.add(
                    "error",
                    current,
                    "Dialogue requires text and a string speaker. "
                    "An empty speaker is allowed for narration.",
                )

            previous_dialogue = True
            previous_skip = False
            continue

        if identifier not in KNOWN_COMMANDS:
            result.add(
                "warning",
                current,
                f"Unknown command: {identifier}. "
                "Its parameters will be preserved.",
            )

        if identifier == "_skip":
            if not (
                len(entry) == 1
                or (
                    len(entry) == 2
                    and type(entry[1]) is bool
                )
            ):
                result.add(
                    "error",
                    current,
                    "_skip accepts no parameters or "
                    "one optional boolean parameter.",
                )

        elif identifier == "_delay":
            if (
                len(entry) != 2
                or not is_integer(entry[1])
                or entry[1] < 0
            ):
                result.add(
                    "error",
                    current,
                    "_delay requires a non-negative integer "
                    "number of frames.",
                )

        elif identifier == "_effect":
            if (
                len(entry) != 4
                or not is_integer(entry[1])
                or not is_integer(entry[2])
                or entry[1] < 0
                or entry[2] < entry[1]
                or entry[3] not in ("Shake", "Spin")
            ):
                result.add(
                    "error",
                    current,
                    "_effect requires start character, "
                    "end character and 'Shake' or 'Spin'.",
                )

            if not previous_dialogue:
                result.add(
                    "warning",
                    current,
                    "_effect should follow a dialogue line "
                    "or another effect applied to that line.",
                )

        elif identifier == "_lock":
            if len(entry) != 1:
                result.add(
                    "error",
                    current,
                    "_lock does not accept parameters.",
                )

            if not previous_skip:
                result.add(
                    "warning",
                    current,
                    "_lock is documented for use with _skip.",
                )

        elif identifier == "_buffer":
            if len(entry) != 1:
                result.add(
                    "error",
                    current,
                    "_buffer does not accept parameters.",
                )

        elif identifier == "_func":
            if (
                len(entry) != 2
                or not isinstance(entry[1], list)
            ):
                result.add(
                    "error",
                    current,
                    "_func requires an array of functions.",
                )
            else:
                for function_index, function in enumerate(entry[1]):
                    validate_function(
                        function,
                        result,
                        f"{current}.functions[{function_index}]",
                    )

        elif identifier == "_split":
            if (
                len(entry) < 6
                or type(entry[1]) is not bool
                or not isinstance(entry[2], str)
                or not isinstance(entry[3], (bool, int, float))
                or not isinstance(entry[4], list)
                or not isinstance(entry[5], list)
            ):
                result.add(
                    "error",
                    current,
                    "Invalid _split structure. Expected scope, "
                    "variable, comparison value and two branches.",
                )
            else:
                validate_entries(
                    entry[4],
                    result,
                    f"{current}.equal",
                )

                validate_entries(
                    entry[5],
                    result,
                    f"{current}.different",
                )

        elif identifier == "_prescripted_sequence":
            if (
                len(entry) != 2
                or entry[1] not in ("mci", "talbert")
            ):
                result.add(
                    "error",
                    current,
                    "Expected prescripted sequence "
                    "'mci' or 'talbert'.",
                )

        # _option and _money are deliberately preserved without strict parameter checks for now

        if identifier == "_effect":
            # multiple consecutive effects may target the same previous dialogue line
            pass
        else:
            previous_dialogue = False

        previous_skip = identifier == "_skip"


def validate_document_data(data: Any, category: str, filename: str):
    # validate reconstructed document data without modifying it

    result = ValidationResult()

    if not isinstance(data, dict):
        result.add(
            "error",
            "root",
            "Document root must be an object.",
        )
        return result

    if category == "bar":
        if (
            filename == "receive.txt"
            and "GENERIC" not in data
        ):
            result.add(
                "error",
                "GENERIC",
                "Receive dialogue requires a GENERIC fallback.",
            )

        for character, entries in data.items():
            if not isinstance(character, str) or not character:
                result.add(
                    "error",
                    "root",
                    "Conversation names must be non-empty strings.",
                )
                continue

            validate_entries(entries, result, character)

        return result

    if "DIALOGUE" not in data:
        result.add(
            "error",
            "DIALOGUE",
            "Missing DIALOGUE field.",
        )
        return result

    entries = data["DIALOGUE"]

    if category in {"opening_legacy", "ending_legacy"}:
        if not isinstance(entries, list):
            result.add(
                "error",
                "DIALOGUE",
                "Legacy dialogue must be an array.",
            )
        else:
            for index, entry in enumerate(entries):
                if not isinstance(entry, str):
                    result.add(
                        "error",
                        f"DIALOGUE[{index}]",
                        "Legacy dialogue entry must be a string.",
                    )

        return result

    validate_entries(entries, result)

    return result


def validate_editor_document(model):
    # validate the data that would be produced by the editor

    result = ValidationResult()

    try:
        data = serialize_document(model)

    except (ValueError, TypeError, AttributeError) as error:
        result.add(
            "error",
            "serializer",
            str(error),
        )
        return result

    return validate_document_data(
        data,
        model.category,
        model.path.name,
    )