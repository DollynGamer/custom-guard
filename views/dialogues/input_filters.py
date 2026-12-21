import flet as ft


def get_parameter_input_filter(parameter_type):
    if parameter_type == "integer":
        input_regex = r"^[0-9]*$"

    elif parameter_type == "number":
        input_regex = r"^[0-9]*\.?[0-9]*$"

    else:
        return None

    return ft.InputFilter(
        allow=True,
        regex_string=input_regex,
        replacement_string="",
    )