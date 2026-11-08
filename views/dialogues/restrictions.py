from core.dialogue_commands import COMMAND_DEFINITIONS, get_function_definition


def command_restriction_message(block):
    # explain why a command block has no parameter editor

    name = block.command or "Unknown command"
    definition = COMMAND_DEFINITIONS.get(block.command)

    if definition is None:
        return (
            f"'{name}' is not part of the documented command set. "
            "Its parameters cannot be edited. "
            "The original values are kept when you save. "
            "You can still reorder or remove this block."
        )

    description = definition.get("description", "").strip()

    if definition.get("experimental"):
        detail = (
            f"'{name}' is recognized, but its parameters are not documented. "
            "The editor will not change them."
        )
    else:
        detail = (
            f"'{name}' has no editable parameters. "
            "The original structure is preserved."
        )

    if description:
        return f"{detail} {description}"

    return detail


def function_restriction_message(function):
    name = function.name or "Unknown function"
    definition = get_function_definition(function.name)

    if definition is None:
        return (
            f"'{name}' is not recognized by the original game's "
            "documented function set. It may have been added by an "
            "external modification. Its original call and arguments "
            "are preserved when you save. You can still remove or "
            "reorder this function."
        )

    description = definition.get("description", "").strip()

    if definition.get("experimental") or not definition.get(
        "available_in_selector",
        True,
    ):
        detail = (
            f"'{name}' is recognized, but it is not available "
            "for editing. Its original arguments are preserved."
        )
    else:
        detail = (
            f"'{name}' cannot be edited. "
            "Its original arguments are preserved."
        )

    if description:
        return f"{detail} {description}"

    if not definition.get("parameters"):
        detail = (
            f"'{name}' is recognized and does not accept arguments. "
            "There are no parameters available to edit."
        )
    elif definition.get("experimental") or not definition.get(
        "available_in_selector",
        True,
    ):
        detail = (
            f"'{name}' is recognized, but it is not available "
            "for editing. Its original arguments are preserved."
        )
    else:
        detail = (
            f"'{name}' cannot be edited. "
            "Its original arguments are preserved."
        )

    return detail