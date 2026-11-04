from dataclasses import dataclass, field
from typing import Any

from core.dialogue_serializer import serialize_document
from core.dialogue_commands import (
    COMMAND_DEFINITIONS,
    FUNCTION_DEFINITIONS,
    KNOWN_COMMANDS,
    KNOWN_FUNCTIONS,
)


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
        return not any(issue.level == "error" for issue in self.issues)

    @property
    def errors(self):
        return [issue for issue in self.issues if issue.level == "error"]

    @property
    def warnings(self):
        return [issue for issue in self.issues if issue.level == "warning"]

    @property
    def infos(self):
        return [issue for issue in self.issues if issue.level == "info"]

    def add(self, level, location, message):
        self.issues.append(ValidationIssue(level, location, message))


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_integer(value):
    return type(value) is int


def validate_parameter_value(value, parameter, result, location):
    # validate one known parameter, compatibility problems are warnings

    name = parameter.get("name", "parameter")
    parameter_type = parameter.get("type", "any")
    valid_type = True

    if parameter_type == "any":
        return
    elif parameter_type == "string":
        valid_type = isinstance(value, str)
    elif parameter_type == "integer":
        valid_type = is_integer(value)
    elif parameter_type == "number":
        valid_type = is_number(value)
    elif parameter_type == "boolean":
        valid_type = type(value) is bool
    elif parameter_type == "choice":
        valid_type = isinstance(value, str)
        if valid_type and value not in parameter.get("options", []):
            result.add(
                "warning",
                location,
                f"Parameter '{name}' has an unrecognized value: {value!r}.",
            )
            return
    elif parameter_type == "list":
        valid_type = isinstance(value, list)

    if not valid_type:
        result.add(
            "warning",
            location,
            f"Parameter '{name}' should be {parameter_type}; "
            f"received {type(value).__name__}. Its original value will be preserved.",
        )
        return

    if parameter_type in {"integer", "number"}:
        minimum = parameter.get("minimum")
        maximum = parameter.get("maximum")

        if minimum is not None and value < minimum:
            result.add(
                "warning",
                location,
                f"Parameter '{name}' is below the documented minimum ({minimum}).",
            )
        if maximum is not None and value > maximum:
            result.add(
                "warning",
                location,
                f"Parameter '{name}' is above the documented maximum ({maximum}).",
            )


def validate_parameters(arguments, definition, result, location):
    # compare positional arguments with a documented definition

    parameters = definition.get("parameters", [])

    for index, parameter in enumerate(parameters):
        parameter_location = f"{location}.{parameter.get('name', f'parameter[{index}]')}"

        if index >= len(arguments):
            if not parameter.get("optional", False):
                result.add(
                    "warning",
                    parameter_location,
                    f"Missing parameter '{parameter.get('name', index)}'. "
                    "The editor will leave it absent and preserve the original structure.",
                )
            continue

        validate_parameter_value(
            arguments[index],
            parameter,
            result,
            parameter_location,
        )

    if len(arguments) > len(parameters):
        extra_count = len(arguments) - len(parameters)
        result.add(
            "warning",
            location,
            f"Found {extra_count} additional parameter(s) not defined by the original game. "
            "They will be preserved without editable fields.",
        )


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
            "Function must be a non-empty array starting with its name.",
        )
        return

    name = function[0]
    arguments = function[1:]

    if name not in KNOWN_FUNCTIONS:
        result.add(
            "warning",
            location,
            f"Unknown function: {name}. It cannot be edited, but its original data will be preserved.",
        )
        return

    definition = FUNCTION_DEFINITIONS.get(name)

    # some legacy/experimental functions are recognized by name but have no
    # documented signature, do not invent parameter rules for them
    if not definition or definition.get("experimental"):
        result.add(
            "warning",
            location,
            f"Function '{name}' has no confirmed parameter definition. Its arguments will be preserved.",
        )
        return

    validate_parameters(arguments, definition, result, location)

    # the official reference documents switchActor.pose_focus as [pose, focus],
    # with focus selecting actor 0 or 1, preserve malformed values, but warn
    if name == "switchActor" and arguments and isinstance(arguments[0], list):
        pose_focus = arguments[0]
        if len(pose_focus) != 2:
            result.add(
                "warning",
                f"{location}.pose_focus",
                "switchActor expects [pose, focus]. The original list will be preserved.",
            )
        else:
            if not is_integer(pose_focus[0]):
                result.add(
                    "warning",
                    f"{location}.pose_focus.pose",
                    "The pose value should be an integer. The original value will be preserved.",
                )
            if not is_integer(pose_focus[1]) or pose_focus[1] not in (0, 1):
                result.add(
                    "warning",
                    f"{location}.pose_focus.focus",
                    "The focus value should be 0 or 1. The original value will be preserved.",
                )


def validate_entries(entries, result, location="DIALOGUE"):
    if not isinstance(entries, list):
        result.add("error", location, "Dialogue entries must be an array.")
        return

    previous_dialogue = False
    previous_skip = False
    previous_func = False

    for index, entry in enumerate(entries):
        current = f"{location}[{index}]"

        if not isinstance(entry, list) or not entry:
            result.add("error", current, "Entry must be a non-empty array.")
            previous_dialogue = False
            previous_skip = False
            previous_func = False
            continue

        identifier = entry[0]

        if not isinstance(identifier, str):
            result.add("error", current, "Entry identifier must be a string.")
            previous_dialogue = False
            previous_skip = False
            previous_func = False
            continue

        if not identifier.startswith("_"):
            if len(entry) < 2 or not isinstance(entry[1], str):
                result.add(
                    "error",
                    current,
                    "Dialogue requires text and a string speaker. "
                    "An empty speaker is allowed for narration.",
                )
            previous_dialogue = True
            previous_skip = False
            previous_func = False
            continue

        if identifier not in KNOWN_COMMANDS:
            result.add(
                "warning",
                current,
                f"Unknown command: {identifier}. It cannot be edited, but its original data will be preserved.",
            )
            previous_dialogue = False
            previous_skip = False
            previous_func = False
            continue

        if identifier == "_skip":
            # _skip has one optional boolean argument in existing game data
            if not (
                len(entry) == 1
                or (len(entry) == 2 and type(entry[1]) is bool)
            ):
                result.add(
                    "warning",
                    current,
                    "_skip accepts no parameters or one optional boolean parameter. "
                    "The original values will be preserved.",
                )

        elif identifier == "_delay":
            validate_parameters(entry[1:], COMMAND_DEFINITIONS[identifier], result, current)

        elif identifier == "_effect":
            validate_parameters(entry[1:], COMMAND_DEFINITIONS[identifier], result, current)
            if (
                len(entry) >= 3
                and is_integer(entry[1])
                and is_integer(entry[2])
                and entry[2] < entry[1]
            ):
                result.add(
                    "warning",
                    current,
                    "_effect endingChar should not be before startingChar. The original values will be preserved.",
                )
            if not previous_dialogue:
                result.add(
                    "warning",
                    current,
                    "_effect should follow a dialogue line or another effect applied to that line.",
                )

        elif identifier == "_lock":
            if len(entry) > 1:
                result.add(
                    "warning",
                    current,
                    "_lock does not accept parameters. Additional values will be preserved.",
                )
            if not previous_skip:
                result.add("warning", current, "_lock is documented for use with _skip.")

        elif identifier == "_buffer":
            if len(entry) > 1:
                result.add(
                    "warning",
                    current,
                    "_buffer does not accept parameters. Additional values will be preserved.",
                )

        elif identifier == "_func":
            if len(entry) < 2 or not isinstance(entry[1], list):
                result.add("error", current, "_func requires an array of functions.")
            else:
                if len(entry) > 2:
                    result.add(
                        "warning",
                        current,
                        "_func contains additional values outside its function array. They will be preserved.",
                    )
                for function_index, function in enumerate(entry[1]):
                    validate_function(
                        function,
                        result,
                        f"{current}.functions[{function_index}]",
                    )
                if previous_func:
                    result.add(
                        "warning",
                        current,
                        "Consecutive _func commands should be separated by _buffer.",
                    )

        elif identifier == "_split":
            # branch arrays are structural requirements. The three values before
            # them are parameters and therefore produce warnings when incompatible
            if (
                len(entry) < 6
                or not isinstance(entry[4], list)
                or not isinstance(entry[5], list)
            ):
                result.add(
                    "error",
                    current,
                    "Invalid _split structure. Expected three parameters and two branch arrays.",
                )
            else:
                validate_parameters(entry[1:4], COMMAND_DEFINITIONS[identifier], result, current)
                if len(entry) > 6:
                    result.add(
                        "warning",
                        current,
                        "_split contains additional values beyond its documented structure. They will be preserved.",
                    )
                validate_entries(entry[4], result, f"{current}.equal")
                validate_entries(entry[5], result, f"{current}.different")

        elif identifier == "_prescripted_sequence":
            validate_parameters(entry[1:], COMMAND_DEFINITIONS[identifier], result, current)

        elif identifier in COMMAND_DEFINITIONS:
            validate_parameters(entry[1:], COMMAND_DEFINITIONS[identifier], result, current)

        if identifier == "_effect":
            # consecutive effects may target the same previous dialogue line
            pass
        else:
            previous_dialogue = False

        previous_skip = identifier == "_skip"
        if identifier == "_func":
            previous_func = True
        elif identifier == "_buffer":
            previous_func = False
        else:
            previous_func = False


def validate_document_data(data: Any, category: str, filename: str):
    result = ValidationResult()

    if not isinstance(data, dict):
        result.add("error", "root", "Document root must be an object.")
        return result

    if category == "bar":
        if filename == "receive.txt" and "GENERIC" not in data:
            result.add("error", "GENERIC", "Receive dialogue requires a GENERIC fallback.")

        for character, entries in data.items():
            if not isinstance(character, str) or not character:
                result.add("error", "root", "Conversation names must be non-empty strings.")
                continue
            validate_entries(entries, result, character)
        return result

    if "DIALOGUE" not in data:
        result.add("error", "DIALOGUE", "Missing DIALOGUE field.")
        return result

    entries = data["DIALOGUE"]

    if category in {"opening_legacy", "ending_legacy"}:
        if not isinstance(entries, list):
            result.add("error", "DIALOGUE", "Legacy dialogue must be an array.")
        else:
            for index, entry in enumerate(entries):
                if not isinstance(entry, str):
                    result.add("error", f"DIALOGUE[{index}]", "Legacy dialogue entry must be a string.")
        return result

    validate_entries(entries, result)
    return result


def validate_editor_document(model):
    result = ValidationResult()

    try:
        data = serialize_document(model)
    except (ValueError, TypeError, AttributeError) as error:
        result.add("error", "serializer", str(error))
        return result

    return validate_document_data(data, model.category, model.path.name)