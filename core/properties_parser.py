import json

from dataclasses import dataclass, field
from pathlib import Path

from core.properties_definitions import (
    PROPERTY_DEFINITIONS,
    FLD_PARAMETER_DEFINITIONS,
)
from core.localization_manager import translate


@dataclass
class PropertyIssue:
    name: str
    message: str
    severity: str = "warning"
    location: str = "property"


@dataclass
class PropertiesDocument:
    data: dict = field(default_factory=dict)
    issues: list = field(default_factory=list)
    raw_text: str = ""

    @property
    def unknown_properties(self):
        return [
            name
            for name in self.data
            if name not in PROPERTY_DEFINITIONS
        ]

    @property
    def unknown_fld_parameters(self):
        fld = self.data.get("fld_parameters")

        if not isinstance(fld, dict):
            return []

        return [
            name
            for name in fld
            if name not in FLD_PARAMETER_DEFINITIONS
        ]

    @property
    def has_errors(self):
        return any(
            issue.severity == "error"
            for issue in self.issues
        )


class PropertiesParseError(Exception):
    pass


def remove_trailing_commas(text):
    # remove trailing commas outside JSON strings

    result = []

    in_string = False
    escaped = False

    for index, char in enumerate(text):

        if in_string:
            result.append(char)

            if escaped:
                escaped = False

            elif char == "\\":
                escaped = True

            elif char == '"':
                in_string = False

            continue

        if char == '"':
            in_string = True
            result.append(char)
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
                continue

        result.append(char)

    return "".join(result)


def reject_duplicate_keys(pairs):
    # prevent duplicate JSON keys from silently overwriting previously parsed values

    result = {}

    for key, value in pairs:
        if key in result:
            raise PropertiesParseError(
                translate("properties_parser.duplicate_property_found_key", key=key)
            )

        result[key] = value

    return result


def is_integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    )


def validate_value(value, expected_type):
    # validate basic property types without modifying values

    if expected_type == "integer":
        return is_integer(value)

    if expected_type == "number":
        return is_number(value)

    if expected_type == "string":
        return isinstance(value, str)

    if expected_type == "boolean":
        return isinstance(value, bool)

    if expected_type in ("array", "id_list"):
        return isinstance(value, list)

    if expected_type == "object":
        return isinstance(value, dict)

    if expected_type == "challenge_selector":
        return is_integer(value)

    if expected_type == "regimen_selector":
        return is_integer(value)

    return True


def validate_audio(value):
    # audio configuration


    if not isinstance(value, list):
        return False

    if len(value) != 2:
        return False

    filename, volume = value

    return (
        isinstance(filename, str)
        and is_number(volume)
    )


def validate_dialogue_list(value):
    # dialogue configuration

    if not isinstance(value, list):
        return False

    return all(
        isinstance(line, list)
        and len(line) == 2
        and isinstance(line[0], str)
        and isinstance(line[1], str)
        for line in value
    )


def validate_music_list(value):
    # music player configuration

    if not isinstance(value, list):
        return False

    for song in value:

        if not isinstance(song, list):
            return False

        if len(song) not in (5, 6):
            return False

        if not all(
            isinstance(song[index], str)
            for index in (0, 1, 3, 4)
        ):
            return False

        if not is_number(song[2]):
            return False

        if len(song) == 6:
            loop = song[5]

            if (
                not isinstance(loop, list)
                or len(loop) != 2
                or not all(is_number(value) for value in loop)
            ):
                return False

    return True


def validate_special_editor(value, editor):
    validators = {
        "audio": validate_audio,
        "dialogue_list": validate_dialogue_list,
        "music_list": validate_music_list,
    }

    validator = validators.get(editor)

    if validator is None:
        return True

    return validator(value)


def validate_document(document):
    issues = []

    for name, value in document.items():

        definition = PROPERTY_DEFINITIONS.get(name)

        # unknown properties are preserved
        if definition is None:
            issues.append(
                PropertyIssue(
                    name=name,
                    message=translate("properties_parser.unrecognized_property"),
                    location="property",
                )
            )
            continue

        expected_type = definition["type"]
        editor = definition["editor"]

        if not validate_value(value, expected_type):
            issues.append(
                PropertyIssue(
                    name=name,
                    message=(
                        translate("properties_parser.expected_expected_type_received_name", expected_type=expected_type, name=type(value).__name__)
                    ),
                    severity="error",
                )
            )
            continue

        if not validate_special_editor(value, editor):
            issues.append(
                PropertyIssue(
                    name=name,
                    message=(
                        translate("properties_parser.invalid_structure_for_editor", editor=editor)
                    ),
                    severity="error",
                )
            )

        # validate nested FLD parameters
        if name == "fld_parameters":
            issues.extend(
                validate_fld_parameters(value)
            )

    return issues


def validate_fld_parameters(parameters):
    issues = []

    for name, value in parameters.items():

        expected_type = FLD_PARAMETER_DEFINITIONS.get(name)

        # unknown nested properties are preserved
        if expected_type is None:
            issues.append(
                PropertyIssue(
                    name=name,
                    message=translate("properties_parser.unrecognized_fld_parameter"),
                    location="fld_parameters",
                )
            )
            continue

        if not validate_value(value, expected_type):
            issues.append(
                PropertyIssue(
                    name=name,
                    message=(
                        translate("properties_parser.expected_expected_type_received_name", expected_type=expected_type, name=type(value).__name__)
                    ),
                    severity="error",
                    location="fld_parameters",
                )
            )

    return issues


def parse_properties_text(text):
    # parse properties.txt content

    # preserves:
    #     - original property order
    #     - unknown properties
    #     - unknown FLD parameters
    #     - original values, including invalid ones

    # does not:
    #     - apply defaults
    #     - convert values automatically
    #     - remove unknown properties

    if not isinstance(text, str):
        raise PropertiesParseError(
            translate("properties_parser.properties_content_must_be_a_string")
        )

    cleaned_text = remove_trailing_commas(text)

    try:
        data = json.loads(
            cleaned_text,
            object_pairs_hook=reject_duplicate_keys,
        )

    except PropertiesParseError:
        raise

    except json.JSONDecodeError as error:
        raise PropertiesParseError(
            translate("properties_parser.invalid_properties_json_error", error=error)
        ) from error

    if not isinstance(data, dict):
        raise PropertiesParseError(
            translate("properties_parser.the_properties_file_must_contain_a")
        )

    document = PropertiesDocument(
        data=data,
        raw_text=text,
    )

    document.issues = validate_document(data)

    return document


def parse_properties_file(file_path):
    # read and parse a properties.txt file

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            translate("properties_parser.properties_file_not_found_path", path=path)
        )

    text = path.read_text(encoding="utf-8-sig")

    return parse_properties_text(text)