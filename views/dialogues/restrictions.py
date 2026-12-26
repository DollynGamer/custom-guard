from core.dialogue_commands import get_command_definition, get_function_definition
from core.localization_manager import translate


def command_restriction_message(block):
    # explain why a command block has no parameter editor

    name = block.command or translate("dialogues_restrictions.unknown_command")
    definition = get_command_definition(block.command)

    if definition is None:
        return (
            translate("dialogues_restrictions.name_is_not_part_of_the", name=name)
        )

    description = definition.get("description", "").strip()

    if definition.get("experimental"):
        detail = (
            translate("dialogues_restrictions.name_is_recognized_but_its_parameters", name=name)
        )
    else:
        detail = (
            translate("dialogues_restrictions.name_has_no_editable_parameters_the", name=name)
        )

    if description:
        return f"{detail} {description}"

    return detail


def function_restriction_message(function):
    name = function.name or translate("dialogues_restrictions.unknown_function")
    definition = get_function_definition(function.name)

    if definition is None:
        return (
            translate("dialogues_restrictions.name_is_not_recognized_by_the", name=name)
        )

    description = definition.get("description", "").strip()

    if definition.get("experimental") or not definition.get(
        "available_in_selector",
        True,
    ):
        detail = (
            translate("dialogues_restrictions.name_is_recognized_but_it_is", name=name)
        )
    else:
        detail = (
            translate("dialogues_restrictions.name_cannot_be_edited_its_original", name=name)
        )

    if description:
        return f"{detail} {description}"

    if not definition.get("parameters"):
        detail = (
            translate("dialogues_restrictions.name_is_recognized_and_does_not", name=name)
        )
    elif definition.get("experimental") or not definition.get(
        "available_in_selector",
        True,
    ):
        detail = (
            translate("dialogues_restrictions.name_is_recognized_but_it_is", name=name)
        )
    else:
        detail = (
            translate("dialogues_restrictions.name_cannot_be_edited_its_original", name=name)
        )

    return detail