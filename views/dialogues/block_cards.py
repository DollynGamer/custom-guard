# builders for the block cards of the dialogue editor
# every function receives the EditorContext created by the dialogue view as its first argument

from pathlib import Path
import flet as ft
import json

from core.dialogue_commands import get_command_definition, get_function_definition
from core.localization_manager import translate
from components.dialogue_preview import PREVIEW_WIDTH
from views.dialogues.restrictions import (
    command_restriction_message,
    function_restriction_message,
)
from views.dialogues.speakers import resolve_speaker_info
from views.dialogues.values import parse_numeric_value, short_value
from views.dialogues.input_filters import get_parameter_input_filter
import theme


def make_parameter_field(ctx, block, index, parameter):
    parameter_type = parameter.get("type", "string")

    while len(block.arguments) <= index:
        block.arguments.append(parameter.get("default"))

    current_value = block.arguments[index]

    if current_value is None:
        current_value = parameter.get("default")

    parameter_name = parameter.get(
        "name",
        translate("dialogues_block_cards.parameter_value", value=index + 1),
    )

    # choice parameter
    if parameter_type == "choice":
        options = parameter.get("options", [])
        default_value = parameter.get("default")

        if current_value not in options:
            current_value = default_value

        field = ft.Dropdown(
            value=current_value,
            options=[
                ft.dropdown.Option(option)
                for option in options
            ],
            on_select=lambda e, item=block, i=index:
                ctx.update_edit_argument(item, i, e.control.value),
            border_color=theme.BORDER,
            filled=True,
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            fill_color=theme.TEXTFIELD_BACKGROUND,
            menu_style=ft.MenuStyle(
                bgcolor=theme.TEXTFIELD_BACKGROUND,
            ),
        )

    # text and numeric parameters
    elif parameter_type in ("string", "integer", "number"):
        if parameter_type == "integer":
            keyboard_type = ft.KeyboardType.NUMBER
        else:
            keyboard_type = ft.KeyboardType.TEXT

        field = ft.TextField(
            value=(
                ""
                if current_value is None
                else str(current_value)
            ),
            keyboard_type=keyboard_type,
            input_filter=get_parameter_input_filter(parameter_type),
            border_color=theme.BORDER,
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            focused_border_color=theme.ACCENT,
            on_focus=lambda e: setattr(
                ctx.page,
                "_last_dialogue_textfield",
                e.control,
            ),
            on_change=lambda e, item=block, i=index, kind=parameter_type:
                ctx.update_edit_argument(
                    item,
                    i,
                    (
                        parse_numeric_value(e.control.value, kind)
                        if kind in ("integer", "number")
                        else e.control.value
                    ),
                ),
        )

    else:
        return ft.Text(
            translate("dialogues_block_cards.unsupported_parameter_type_parameter_type", parameter_type=parameter_type),
            color=theme.ERROR,
            size=11,
        )

    return ft.Column(
        spacing=4,
        controls=[
            ft.Text(
                parameter_name,
                color=theme.TEXT,
            ),
            field,
        ],
    )


def make_command_editor(ctx, block):
    definition = get_command_definition(block.command)

    if definition is None or not definition.get("editable", False):
        return []

    controls = [
        ft.Text(
            translate("dialogues_block_cards.command_parameters"),
            color=theme.ACCENT,
            size=12,
            weight=ft.FontWeight.BOLD,
        )
    ]

    parameters = definition.get("parameters", [])

    for index, parameter in enumerate(parameters):
        controls.append(
            make_parameter_field(ctx, block, index, parameter)
        )

    controls.append(
        ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.Button(
                    content=ft.Text(translate("common.cancel")),
                    on_click=lambda e: ctx.cancel_editing(),
                ),
                ft.Button(
                    content=ft.Text(translate("dialogues_block_cards.done")),
                    on_click=lambda e: ctx.save_editing(),
                ),
            ],
        )
    )

    return controls


def make_split_editor(ctx, block):
    arguments = block.arguments

    is_global = (
        arguments[0]
        if len(arguments) > 0
        else False
    )

    data_name = (
        arguments[1]
        if len(arguments) > 1
        else "IsGood"
    )

    compare_value = (
        arguments[2]
        if len(arguments) > 2
        else True
    )

    global_field = ft.Dropdown(
        value=str(is_global).lower(),
        options=[
            ft.dropdown.Option("true"),
            ft.dropdown.Option("false"),
        ],
        on_select=lambda e, item=block:
            ctx.update_edit_argument(
                item,
                0,
                e.control.value == "true",
            ),
        border_color=theme.BORDER,
        filled=True,
        bgcolor=theme.TEXTFIELD_BACKGROUND,
        fill_color=theme.TEXTFIELD_BACKGROUND,
        menu_style=ft.MenuStyle(
            bgcolor=theme.TEXTFIELD_BACKGROUND,
        ),
    )

    name_field = ft.TextField(
        value=str(data_name),
        border_color=theme.BORDER,
        bgcolor=theme.TEXTFIELD_BACKGROUND,
        focused_border_color=theme.ACCENT,
        on_focus=lambda e: setattr(
            ctx.page,
            "_last_dialogue_textfield",
            e.control,
        ),
        on_change=lambda e, item=block:
            ctx.update_edit_argument(
                item,
                1,
                e.control.value,
            ),
    )

    value_field = ft.TextField(
        value=json.dumps(
            compare_value,
            ensure_ascii=False,
        ),
        multiline=True,
        min_lines=1,
        max_lines=4,
        border_color=theme.BORDER,
        bgcolor=theme.TEXTFIELD_BACKGROUND,
        focused_border_color=theme.ACCENT,
        on_focus=lambda e: setattr(
            ctx.page,
            "_last_dialogue_textfield",
            e.control,
        ),
        on_change=lambda e, item=block:
            ctx.update_split_value_argument(
                item,
                e.control.value,
                e.control,
            ),
    )

    return [
        ft.Divider(color=theme.BORDER),

        ft.Text(
            translate("dialogues_block_cards.split_condition"),
            color=theme.ACCENT,
            size=12,
            weight=ft.FontWeight.BOLD,
        ),

        ft.Text(
            translate("dialogues_block_cards.global_scope"),
            color=theme.TEXT,
            size=12,
        ),
        global_field,

        ft.Text(
            translate("dialogues_block_cards.data_name"),
            color=theme.TEXT,
            size=12,
        ),
        name_field,

        ft.Text(
            translate("dialogues_block_cards.value_to_compare_json"),
            color=theme.TEXT,
            size=12,
        ),
        value_field,

        ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.Button(
                    content=translate("common.cancel"),
                    on_click=lambda e: ctx.cancel_editing(),
                ),
                ft.Button(
                    content=translate("dialogues_block_cards.done"),
                    on_click=lambda e: ctx.save_editing(),
                ),
            ],
        ),
    ]


def make_function_parameter_field(ctx, function, index, parameter):
    parameter_type = parameter.get("type", "string")

    current_value = (
        function.arguments[index]
        if index < len(function.arguments)
        else parameter.get("default")
    )

    parameter_name = parameter.get(
        "name",
        translate("dialogues_block_cards.parameter_value", value=index + 1),
    )

    if parameter_type == "list":
        items = parameter.get("items", [])

        if not isinstance(current_value, list):
            current_value = []

        list_controls = []

        for item_index, item in enumerate(items):
            item_name = item.get(
                "name",
                translate("dialogues_block_cards.item_value", value=item_index + 1),
            )

            item_type = item.get("type", "string")

            item_default = item.get("default")

            item_value = (
                current_value[item_index]
                if item_index < len(current_value)
                else item_default
            )

            if item_type == "choice":
                options = item.get("options", [])

                if item_value not in options:
                    item_value = item_default

                field = ft.Dropdown(
                    value=(
                        str(item_value)
                        if item_value is not None
                        else None
                    ),
                    options=[
                        ft.dropdown.Option(str(option))
                        for option in options
                    ],
                    on_select=lambda e, item=function,
                        parameter_i=index, item_i=item_index,
                        kind=item_type:
                        ctx.update_function_list_item(
                            item,
                            parameter_i,
                            item_i,
                            (
                                int(e.control.value)
                                if kind == "choice"
                                and e.control.value.isdigit()
                                else e.control.value
                            ),
                        ),
                    border_color=theme.BORDER,
                    filled=True,
                    bgcolor=theme.TEXTFIELD_BACKGROUND,
                    fill_color=theme.TEXTFIELD_BACKGROUND,
                    menu_style=ft.MenuStyle(
                        bgcolor=theme.TEXTFIELD_BACKGROUND,
                    ),
                )

            elif item_type in ("integer", "number", "string"):
                field = ft.TextField(
                    value=(
                        ""
                        if item_value is None
                        else str(item_value)
                    ),
                    keyboard_type=(
                        ft.KeyboardType.NUMBER
                        if item_type in ("integer", "number")
                        else ft.KeyboardType.TEXT
                    ),
                    input_filter=get_parameter_input_filter(item_type),
                    border_color=theme.BORDER,
                    bgcolor=theme.TEXTFIELD_BACKGROUND,
                    focused_border_color=theme.ACCENT,
                    on_focus=lambda e: setattr(
                        ctx.page,
                        "_last_dialogue_textfield",
                        e.control,
                    ),
                    on_change=lambda e, item=function,
                        parameter_i=index, item_i=item_index,
                        kind=item_type:
                        ctx.update_function_list_item(
                            item,
                            parameter_i,
                            item_i,
                            (
                                parse_numeric_value(
                                    e.control.value,
                                    kind,
                                )
                                if kind in ("integer", "number")
                                else e.control.value
                            ),
                        ),
                )

            else:
                list_controls.append(
                    ft.Text(
                        translate("dialogues_block_cards.unsupported_list_item_type_item_type", item_type=item_type),
                        color=theme.ERROR,
                        size=11,
                    )
                )
                continue

            list_controls.append(
                ft.Column(
                    spacing=4,
                    controls=[
                        ft.Text(
                            item_name,
                            color=theme.TEXT,
                            size=12,
                        ),
                        field,
                    ],
                )
            )

        return ft.Column(
            spacing=6,
            controls=[
                ft.Text(
                    parameter_name,
                    color=theme.TEXT,
                ),
                *list_controls,
            ],
        )

    if parameter_type == "choice":
        options = parameter.get("options", [])
        default_value = parameter.get("default")

        if current_value not in options:
            current_value = default_value

        field = ft.Dropdown(
            value=current_value,
            options=[
                ft.dropdown.Option(option)
                for option in options
            ],
            on_select=lambda e, item=function, i=index:
                ctx.update_function_argument(
                    item,
                    i,
                    e.control.value,
                ),
            border_color=theme.BORDER,
            filled=True,
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            fill_color=theme.TEXTFIELD_BACKGROUND,
            menu_style=ft.MenuStyle(
                bgcolor=theme.TEXTFIELD_BACKGROUND,
            ),
        )

    elif parameter_type == "boolean":
        current_value = bool(current_value)

        field = ft.Dropdown(
            value=str(current_value).lower(),
            options=[
                ft.dropdown.Option("true"),
                ft.dropdown.Option("false"),
            ],
            on_select=lambda e, item=function, i=index:
                ctx.update_function_argument(
                    item,
                    i,
                    e.control.value == "true",
                ),
            border_color=theme.BORDER,
            filled=True,
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            fill_color=theme.TEXTFIELD_BACKGROUND,
            menu_style=ft.MenuStyle(
                bgcolor=theme.TEXTFIELD_BACKGROUND,
            ),
        )

    elif parameter_type in ("string", "integer", "number"):
        if parameter_type == "integer":
            keyboard_type = ft.KeyboardType.NUMBER
        else:
            keyboard_type = ft.KeyboardType.TEXT

        field = ft.TextField(
            value=(
                ""
                if current_value is None
                else str(current_value)
            ),
            keyboard_type=keyboard_type,
            input_filter=get_parameter_input_filter(parameter_type),
            border_color=theme.BORDER,
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            focused_border_color=theme.ACCENT,
            on_focus=lambda e: setattr(
                ctx.page,
                "_last_dialogue_textfield",
                e.control,
            ),
            on_change=lambda e, item=function, i=index, kind=parameter_type:
                ctx.update_function_argument(
                    item,
                    i,
                    (
                        parse_numeric_value(e.control.value, kind)
                        if kind in ("integer", "number")
                        else e.control.value
                    ),
                ),
        )

    else:
        return ft.Text(
            translate("dialogues_block_cards.unsupported_parameter_type_parameter_type", parameter_type=parameter_type),
            color=theme.ERROR,
            size=11,
        )

    return ft.Column(
        spacing=4,
        controls=[
            ft.Text(
                parameter_name,
                color=theme.TEXT,
            ),
            field,
        ],
    )


def calculate_function_editor_extra_height(function):
    definition = get_function_definition(function.name)

    if definition is None:
        return 0

    parameters = definition.get("parameters", [])
    height = 18 + 40

    for parameter in parameters:
        parameter_type = parameter.get("type", "string")

        if parameter_type == "list":
            items = parameter.get("items", [])

            parameter_height = 18

            for item in items:
                item_type = item.get("type", "string")

                if item_type in (
                    "choice",
                    "integer",
                    "number",
                    "string",
                ):
                    parameter_height += 18 + 4 + 40
                else:
                    parameter_height += 18

            parameter_height += len(items) * 6

        elif parameter_type in (
            "choice",
            "boolean",
            "string",
            "integer",
            "number",
        ):
            parameter_height = 18 + 4 + 40

        else:
            parameter_height = 18

        height += parameter_height

    height += (len(parameters) + 1) * 4

    height += 4

    return height


def make_function_editor(ctx, function):
    definition = get_function_definition(function.name)

    if definition is None:
        return []

    parameters = definition.get("parameters", [])

    if not parameters:
        return []

    controls = [
        ft.Text(
            translate("dialogues_block_cards.function_parameters"),
            color=theme.ACCENT,
            size=12,
            weight=ft.FontWeight.BOLD,
        )
    ]

    for index, parameter in enumerate(parameters):
        controls.append(
            make_function_parameter_field(
                ctx,
                function,
                index,
                parameter,
            )
        )

    controls.append(
        ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.Button(
                    content=translate("common.cancel"),
                    on_click=lambda e: ctx.cancel_function_editing(),
                ),
                ft.Button(
                    content=translate("dialogues_block_cards.done"),
                    on_click=lambda e: ctx.save_function_editing(),
                ),
            ],
        )
    )

    return controls


def make_observed_drag_handle(size=20):
    return ft.GestureDetector(
        content=ft.ReorderableDragHandle(
            content=ft.Icon(
                ft.Icons.DRAG_INDICATOR,
                color=theme.MUTED,
                size=size,
            ),
            mouse_cursor=ft.MouseCursor.GRAB,
        ),
        on_pan_update=lambda e: print(
            "DRAG PAN:",
            e.global_position,
        ),
    )


def make_block_card(ctx, block, index, depth=0):
    page = ctx.page
    project_path = ctx.project_path
    state = ctx.state
    is_selected = state.selected_block is block
    is_editing = state.editing_block is block

    card_width = max(
        300,
        int((page.width or PREVIEW_WIDTH) * 0.94) - (depth * 18),
    )

    dialogue_field_width = card_width - 24
    speaker_field_width = dialogue_field_width - 58

    if block.kind == "dialogue":
        heading = translate("dialogues_block_cards.index_dialogue", index=index)
        speaker = block.speaker or translate("common.narration")
        description = f"{speaker}: {block.text}"

    elif block.kind == "legacy_dialogue":
        heading = translate("dialogues_block_cards.index_legacy_dialogue", index=index)
        description = block.text

    elif block.kind == "split":
        heading = translate("dialogues_block_cards.index_split", index=index)
        description = translate("dialogues_block_cards.conditions_short_value", short_value=short_value(block.arguments))

    elif block.kind == "function":
        heading = translate("dialogues_block_cards.index_func", index=index)
        description = short_value([
            function.source
            for function in block.functions
        ])

    elif block.kind == "command":
        heading = f"{index}. {block.command}"
        description = short_value(block.arguments)

    else:
        heading = translate("dialogues_block_cards.index_unknown_block", index=index)
        description = short_value(block.source)


    header_controls = [
        ft.ReorderableDragHandle(
            content=ft.Icon(
                ft.Icons.DRAG_INDICATOR,
                color=theme.MUTED,
                size=20,
            ),
            mouse_cursor=ft.MouseCursor.GRAB,
        )
    ]

    header_controls.append(
        ft.Text(
            heading,
            color=theme.ACCENT,
            weight=ft.FontWeight.BOLD,
            size=13,
        )
    )

    children = [
        ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=header_controls,
        ),
    ]


    if is_editing:
        if block.kind == "dialogue":
            info = resolve_speaker_info(
                block.speaker,
                project_path,
            )

            icon_path = info["icon_path"]

            if icon_path and Path(icon_path).is_file():
                icon_content = ft.Image(
                    src=Path(icon_path).read_bytes(),
                    width=48,
                    height=48,
                    fit="contain",
                )
            else:
                icon_content = ft.Container(
                    width=48,
                    height=48,
                    alignment=ft.Alignment.CENTER,
                    bgcolor=theme.BUTTON,
                    content=ft.Text("?", color=theme.MUTED, size=20),
                )

            icon_container = ft.Container(
                width=48,
                height=48,
                alignment=ft.Alignment.CENTER,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[icon_content],
                ),
            )

            info_label = ft.Text(
                info["description"],
                color=theme.MUTED,
                size=11,
            )

            children.extend([
                ft.Text(
                    translate("dialogues_block_cards.speaker"),
                    color=theme.TEXT,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        icon_container,
                        ft.Column(
                            expand=True,
                            spacing=3,
                            controls=[
                                ft.TextField(
                                    width=speaker_field_width,
                                    value=block.speaker,
                                    on_focus=lambda e: setattr(
                                        ctx.page,
                                        "_last_dialogue_textfield",
                                        e.control,
                                    ),
                                    on_change=lambda e, item=block, icon=icon_container, label=info_label:
                                        ctx.update_edit_speaker(
                                            item,
                                            e.control.value,
                                            icon,
                                            label,
                                        ),
                                    border_color=theme.BORDER,
                                    bgcolor=theme.TEXTFIELD_BACKGROUND,
                                    focused_border_color=theme.ACCENT,
                                ),
                                info_label,
                            ],
                        ),
                    ],
                ),
            ])

        elif block.kind == "command":
            children.extend(make_command_editor(ctx, block))

        elif block.kind == "split":
            children.extend(make_split_editor(ctx, block))

        if block.kind in ("dialogue", "legacy_dialogue"):
            children.extend([
                ft.Text(
                    translate("dialogues_block_cards.dialogue_text"),
                    color=theme.TEXT,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.TextField(
                    width=dialogue_field_width,
                    value=block.text,
                    multiline=True,
                    min_lines=3,
                    max_lines=8,
                    on_focus=lambda e: setattr(
                        ctx.page,
                        "_last_dialogue_textfield",
                        e.control,
                    ),
                    on_change=lambda e, item=block:
                        ctx.update_edit_text(item, e.control.value),
                    border_color=theme.BORDER,
                    bgcolor=theme.TEXTFIELD_BACKGROUND,
                    focused_border_color=theme.ACCENT,
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[
                        ft.Button(
                            content=ft.Text(translate("common.cancel")),
                            on_click=lambda e: ctx.cancel_editing(),
                        ),
                        ft.Button(
                            content=ft.Text(translate("dialogues_block_cards.done")),
                            on_click=lambda e: ctx.save_editing(),
                        ),
                    ],
                ),
            ])

    elif block.kind != "function":
        children.append(
            ft.Text(
                description,
                color=theme.TEXT,
                size=12,
                selectable=True,
            )
        )

            # Dialogue block actions
    if block.kind in ("dialogue", "legacy_dialogue"):
        buttons = [
            ft.Button(
                content=ft.Row(
                    spacing=5,
                    controls=[
                        ft.Icon(
                            ft.Icons.EDIT,
                            size=14,
                        ),
                        ft.Text(translate("dialogues_block_cards.editing") if is_editing else translate("dialogues_block_cards.edit")),
                    ],
                ),
                disabled=is_editing or state.editing_block is not None,
                on_click=lambda e, item=block:
                    ctx.start_editing(item),
            ),
        ]

        if block.kind == "split":
            actions = []

            if not is_editing:
                actions.append(
                    ft.Button(
                        content=ft.Row(
                            spacing=5,
                            controls=[
                                ft.Icon(
                                    ft.Icons.EDIT,
                                    size=14,
                                ),
                                ft.Text(translate("dialogues_block_cards.edit")),
                            ],
                        ),
                        disabled=state.editing_block is not None,
                        on_click=lambda e, item=block:
                            ctx.start_editing(item),
                    )
                )

            actions.append(
                ft.Button(
                    content=ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.DELETE_OUTLINE,
                                size=14,
                            ),
                            ft.Text(translate("common.remove")),
                        ],
                    ),
                    bgcolor=theme.DANGER,
                    color=theme.DANGER_TEXT,
                    disabled=state.editing_block is not None,
                    on_click=lambda e, item=block:
                        ctx.remove_block(
                            item,
                            translate("dialogues_block_cards.remove_split"),
                            translate("dialogues_block_cards.are_you_sure_you_want_to"),
                            translate("dialogues_block_cards.split_removed_from_draft"),
                        ),
                )
            )

            children.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=actions,
                )
            )

        if block.kind in ("dialogue", "legacy_dialogue"):
            buttons.append(
                ft.Button(
                    content=ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.DELETE_OUTLINE,
                                size=14,
                            ),
                            ft.Text(translate("common.remove")),
                        ],
                    ),
                    bgcolor=theme.DANGER,
                    color=theme.DANGER_TEXT,
                    on_click=lambda e, item=block:
                        ctx.remove_dialogue(item),
                )
            )

        children.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=buttons,
            )
        )

        
    
    if block.kind == "function":
        block_id = id(block)
        is_expanded = block_id in state.expanded_functions

        function_count = len(block.functions)

        # expand / collapse function
        children.append(
            ft.Container(
                padding=ft.Padding.symmetric(
                    horizontal=8,
                    vertical=6,
                ),
                border_radius=6,
                bgcolor=theme.BUTTON,
                on_click=lambda e, item=block:
                    ctx.toggle_function(item),
                content=ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(
                            ft.Icons.EXPAND_LESS
                            if is_expanded
                            else ft.Icons.EXPAND_MORE,
                            color=theme.ACCENT,
                            size=20,
                        ),
                        ft.Text(
                            translate("dialogues_block_cards.collapse_function")
                            if is_expanded
                            else translate("dialogues_block_cards.expand_function"),
                            color=theme.ACCENT,
                            weight=ft.FontWeight.BOLD,
                            size=12,
                        ),
                        ft.Container(expand=True),
                        ft.Text(
                            translate("dialogues_block_cards.functions_function_count", function_count=function_count),
                            color=theme.MUTED,
                            size=11,
                        ),
                    ],
                ),
            )
        )

        # expanded content
        if is_expanded:
            function_controls = []

            for function_index, function in enumerate(
                block.functions,
                start=1,
            ):
                function_definition = get_function_definition(
                    function.name
                )

                function_has_parameters = bool(
                    function_definition
                    and function_definition.get("parameters")
                )

                function_can_be_edited = (
                    function.known
                    and function.editable
                    and function_has_parameters
                )

                if function.known:
                    function_title = function.name
                    function_description = short_value(
                        function.arguments
                    )
                    function_color = theme.TEXT
                    warning_color = theme.AVAILABLE
                else:
                    function_title = (
                        function.name or translate("dialogues_block_cards.unknown_function")
                    )
                    function_description = short_value(
                        function.source
                    )
                    function_color = theme.ERROR
                    warning_color = theme.ERROR

                function_info = ft.Column(
                    spacing=2,
                    expand=True,
                    controls=[
                        ft.Text(
                            function_title,
                            color=function_color,
                            weight=ft.FontWeight.BOLD,
                            size=12,
                        ),
                        ft.Text(
                            function_description,
                            color=theme.MUTED,
                            size=11,
                            selectable=True,
                        ),
                    ],
                )

                if function_can_be_edited:
                    function_action = ft.IconButton(
                        icon=ft.Icons.EDIT,
                        icon_color=theme.ACCENT,
                        icon_size=18,
                        tooltip=translate("dialogues_block_cards.edit_function"),
                        disabled=(
                            state.editing_block is not None
                            or state.editing_function is not None
                        ),
                        on_click=lambda e, item=function:
                            ctx.start_editing_function(item),
                    )
                else:
                    warning_tooltip = (
                        translate("dialogues_block_cards.known_function_no_parameters")
                        if function.known and not function_has_parameters
                        else (
                            translate("dialogues_block_cards.function_cannot_be_edited")
                            if function.known
                            else translate("dialogues_block_cards.unknown_function")
                        )
                    )

                    function_action = ft.IconButton(
                        icon=ft.Icons.WARNING_AMBER_ROUNDED,
                        icon_color=warning_color,
                        icon_size=18,
                        tooltip=warning_tooltip,
                        on_click=lambda e, item=function:
                            ctx.show_restriction_notice(
                                (
                                    translate("dialogues_block_cards.function_cannot_be_edited")
                                    if item.known
                                    else translate("dialogues_block_cards.unknown_function")
                                ),
                                function_restriction_message(item),
                            ),
                    )

                remove_function_button = ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_color=theme.DANGER,
                    icon_size=18,
                    tooltip=translate("common.remove_function"),
                    disabled=(
                        state.editing_block is not None
                        or state.editing_function is not None
                    ),
                    on_click=lambda e, parent=block, item=function:
                        ctx.remove_function_from_block(
                            parent,
                            item,
                        ),
                )

                function_row = ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.ReorderableDragHandle(
                            content=ft.Icon(
                                ft.Icons.DRAG_INDICATOR,
                                color=theme.MUTED,
                                size=18,
                            ),
                            mouse_cursor=ft.MouseCursor.GRAB,
                        ),
                        ft.Text(
                            f"{function_index}.",
                            color=theme.MUTED,
                            size=11,
                        ),
                        function_info,
                        function_action,
                        remove_function_button,
                    ],
                )

                function_item_controls = [function_row]

                if state.editing_function is function:
                    function_item_controls.extend(
                        make_function_editor(ctx, function)
                    )

                function_controls.append(
                    ft.Container(
                        padding=10,
                        bgcolor=theme.BACKGROUND,
                        border=ft.Border.all(1, theme.BORDER),
                        border_radius=7,
                        content=ft.Column(
                            spacing=4,
                            controls=function_item_controls,
                        ),
                    )
                )

            children.append(
                ft.Divider(color=theme.BORDER)
            )

            children.append(
                ft.Text(
                    translate("dialogues_block_cards.functions"),
                    color=theme.ACCENT,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                )
            )

            if function_controls:
                function_list_height = (
                    len(function_controls) * 80
                    + max(0, len(function_controls) - 1) * 8
                )

                if state.editing_function in block.functions:
                    function_list_height += (
                        calculate_function_editor_extra_height(
                            state.editing_function
                        )
                    )

                children.append(
                    ft.ReorderableListView(
                        spacing=8,
                        padding=0,
                        height=function_list_height,
                        show_default_drag_handles=False,
                        auto_scroller_velocity_scalar=80,
                        on_reorder=lambda e, target=block:
                            ctx.handle_function_reorder(e, target),
                        controls=function_controls,
                    )
                )
            else:
                children.append(
                    ft.Text(
                        translate("dialogues_block_cards.no_functions_added_yet"),
                        color=theme.MUTED,
                        size=11,
                    )
                )

        # block actions: always visible, expanded or collapsed
        children.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.Button(
                        content=ft.Row(
                            spacing=5,
                            controls=[
                                ft.Icon(
                                    ft.Icons.ADD,
                                    size=14,
                                ),
                                ft.Text(translate("common.add_function")),
                            ],
                        ),
                        disabled=(
                            state.editing_block is not None
                            or state.editing_function is not None
                        ),
                        on_click=lambda e, item=block:
                            ctx.show_function_selector(item),
                    ),
                    ft.Button(
                        content=ft.Row(
                            spacing=5,
                            controls=[
                                ft.Icon(
                                    ft.Icons.DELETE_OUTLINE,
                                    size=14,
                                ),
                                ft.Text(translate("common.remove")),
                            ],
                        ),
                        bgcolor=theme.DANGER,
                        color=theme.DANGER_TEXT,
                        disabled=(
                            state.editing_block is not None
                            or state.editing_function is not None
                        ),
                        on_click=lambda e, item=block:
                            ctx.remove_block(
                                item,
                                translate("dialogues_block_cards.remove_func"),
                                translate("dialogues_block_cards.are_you_sure_you_want_to_remove"),
                                translate("dialogues_block_cards.func_removed_from_draft"),
                            ),
                    ),
                ],
            )
        )

    if block.kind == "split":
        block_id = id(block)
        is_expanded = block_id in state.expanded_splits

        equal_count = len(block.equal_branch)
        different_count = len(block.different_branch)

        children.append(
            ft.Container(
                padding=ft.Padding.symmetric(
                    horizontal=8,
                    vertical=6,
                ),
                border_radius=6,
                bgcolor=theme.BUTTON,
                on_click=lambda e, item=block: ctx.toggle_split(item),
                content=ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(
                            ft.Icons.EXPAND_LESS
                            if is_expanded
                            else ft.Icons.EXPAND_MORE,
                            color=theme.ACCENT,
                            size=20,
                        ),
                        ft.Text(
                            translate("dialogues_block_cards.collapse_split") if is_expanded else translate("dialogues_block_cards.expand_split"),
                            color=theme.ACCENT,
                            weight=ft.FontWeight.BOLD,
                            size=12,
                        ),
                        ft.Container(expand=True),
                        ft.Text(
                            translate("dialogues_block_cards.equal_equal_count_different_different_count", equal_count=equal_count, different_count=different_count),
                            color=theme.MUTED,
                            size=11,
                        ),
                    ],
                ),
            )
        )

        if is_expanded:
            for branch_name, branch in (
                (translate("common.equal_branch"), block.equal_branch),
                (translate("common.different_branch"), block.different_branch),
            ):
                children.append(
                    ft.Text(
                        branch_name,
                        color=theme.MUTED,
                        weight=ft.FontWeight.BOLD,
                        size=12,
                    )
                )

                if branch:
                    branch_controls = [
                        make_block_card(
                            ctx,
                            child,
                            child_index,
                            depth + 1,
                        )
                        for child_index, child in enumerate(
                            branch,
                            start=1,
                        )
                    ]
                    branch_height = calculate_blocks_height(
                        ctx,
                        branch,
                        depth + 1,
                    )

                    children.append(
                        ft.ReorderableListView(
                            spacing=8,
                            padding=ft.Padding.only(left=12),
                            height=branch_height + 40,
                            show_default_drag_handles=False,
                            auto_scroller_velocity_scalar=80,
                            on_reorder=lambda e, target=branch:
                                ctx.handle_nested_block_reorder(e, target),
                            controls=branch_controls,
                        )
                    )

                else:
                    children.append(
                        ft.Container(
                            padding=ft.Padding.only(left=12),
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Text(
                                        translate("dialogues_block_cards.empty_branch"),
                                        color=theme.MUTED,
                                        size=11,
                                    ),
                                    ft.Button(
                                        content=ft.Row(
                                            spacing=5,
                                            controls=[
                                                ft.Icon(
                                                    ft.Icons.ADD,
                                                    size=14,
                                                ),
                                                ft.Text(translate("common.add_dialogue")),
                                            ],
                                        ),
                                        on_click=lambda e, target=branch:
                                            ctx.add_dialogue_to_branch(target),
                                    ),
                                ],
                            ),
                        )
                    )
    if block.kind == "split":
        actions = [
            ft.Button(
                content=ft.Row(
                    spacing=5,
                    controls=[
                        ft.Icon(
                            ft.Icons.EDIT,
                            size=14,
                        ),
                        ft.Text(
                            translate("dialogues_block_cards.editing") if is_editing else translate("dialogues_block_cards.edit")
                        ),
                    ],
                ),
                disabled=(
                    state.editing_block is not None
                    and not is_editing
                ),
                on_click=lambda e, item=block:
                    ctx.start_editing(item),
            ),
            ft.Button(
                content=ft.Row(
                    spacing=5,
                    controls=[
                        ft.Icon(
                            ft.Icons.DELETE_OUTLINE,
                            size=14,
                        ),
                        ft.Text(translate("common.remove")),
                    ],
                ),
                bgcolor=theme.DANGER,
                color=theme.DANGER_TEXT,
                disabled=state.editing_block is not None,
                on_click=lambda e, item=block:
                    ctx.remove_block(
                        item,
                        translate("dialogues_block_cards.remove_split"),
                        translate("dialogues_block_cards.are_you_sure_you_want_to"),
                        translate("dialogues_block_cards.split_removed_from_draft"),
                    ),
            ),
        ]

        children.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=actions,
            )
        )

    if block.kind in ("command", "unknown"):
        definition = get_command_definition(block.command)

        command_is_known = (
            block.kind == "command"
            and definition is not None
        )

        command_has_parameters = bool(
            definition and definition.get("parameters")
        )

        is_editable = (
            command_is_known
            and definition.get("editable", False)
            and command_has_parameters
        )
        actions = []

        if not is_editable:
            notice_title = (
                translate("dialogues_block_cards.command_cannot_be_edited")
                if block.kind == "command"
                else translate("dialogues_block_cards.block_cannot_be_edited")
            )
            notice_message = (
                command_restriction_message(block)
                if block.kind == "command"
                else (
                    translate("dialogues_block_cards.this_block_is_not_a_documented")
                )
            )
            warning_color = (
                theme.AVAILABLE
                if command_is_known and not command_has_parameters
                else theme.ERROR
            )

            warning_tooltip = (
                translate("dialogues_block_cards.known_command_no_parameters")
                if command_is_known and not command_has_parameters
                else translate("dialogues_block_cards.why_this_block_cannot_be_edited")
            )

            actions.append(
                ft.IconButton(
                    icon=ft.Icons.WARNING_AMBER_ROUNDED,
                    icon_color=warning_color,
                    icon_size=18,
                    tooltip=warning_tooltip,
                    on_click=lambda e, title=notice_title, message=notice_message:
                        ctx.show_restriction_notice(title, message),
                )
            )

        if is_editable:
            actions.append(
                ft.Button(
                    content=ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.EDIT,
                                size=14,
                            ),
                            ft.Text(
                                translate("dialogues_block_cards.editing") if is_editing else translate("dialogues_block_cards.edit")
                            ),
                        ],
                    ),
                    disabled=state.editing_block is not None and not is_editing,
                    on_click=lambda e, item=block:
                        ctx.start_editing(item),
                )
            )

        if block.kind == "unknown":
            remove_action = lambda e, item=block: ctx.remove_block(
                item,
                translate("dialogues_block_cards.remove_block"),
                translate("dialogues_block_cards.are_you_sure_you_want_to_remove_this"),
                translate("dialogues_block_cards.block_removed_from_draft"),
            )
        else:
            remove_action = lambda e, item=block: ctx.remove_command(item)

        actions.append(
            ft.Button(
                content=ft.Row(
                    spacing=5,
                    controls=[
                        ft.Icon(
                            ft.Icons.DELETE_OUTLINE,
                            size=14,
                        ),
                        ft.Text(translate("common.remove")),
                    ],
                ),
                bgcolor=theme.DANGER,
                color=theme.DANGER_TEXT,
                on_click=remove_action,
            )
        )

        children.append(
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=actions,
            )
        )

    return ft.Container(
        key=ft.ScrollKey(f"dialogue_block_{id(block)}"),
        width=max(
            300,
            int((page.width or PREVIEW_WIDTH) * 0.94) - (depth * 18),
        ),
        bgcolor=theme.BUTTON if is_selected else theme.PANEL,
        border=ft.Border.all(
            1,
            theme.ACCENT if is_selected else theme.BORDER,
        ),
        border_radius=9,
        padding=12,
        on_click=lambda e, item=block: ctx.select_block(item),
        content=ft.Column(
            spacing=7,
            controls=children,
        ),
    )


def calculate_blocks_height(ctx, blocks, depth=0):
    page = ctx.page
    state = ctx.state
    total_height = 0

    for block in blocks:
        card_width = max(
            300,
            int((page.width or PREVIEW_WIDTH) * 0.94)
            - (depth * 18),
        )

        # approximate how many lines the description needs
        text_width = max(20, card_width - 48)
        chars_per_line = max(20, int(text_width / 5.5))

        if block.kind == "dialogue":
            description = (
                f"{block.speaker or translate("common.narration")}: {block.text}"
            )
        elif block.kind == "legacy_dialogue":
            description = block.text
        elif block.kind == "split":
            description = translate("dialogues_block_cards.conditions_short_value", short_value=short_value(block.arguments))
        elif block.kind == "function":
            description = ""
        elif block.kind == "command":
            description = short_value(block.arguments)
        else:
            description = short_value(block.source)

        lines = sum(
            max(1, (len(line) + chars_per_line - 1) // chars_per_line)
            for line in str(description).splitlines()
        )

        # card base: padding, header, description and spacing
        block_height = 24 + 20 + (lines * 17) + 7

        if block.kind in ("dialogue", "legacy_dialogue"):
            if state.editing_block is block:
                # speaker fields, text field and action buttons
                text_lines = max(
                    3,
                    min(8, (len(block.text) // chars_per_line) + 1),
                )
                block_height += 48 + (text_lines * 24) + 55
            else:
                block_height += 40

        elif block.kind in ("command", "unknown"):
            # warning, edit and remove actions
            block_height += 40

        elif block.kind == "function":
            if id(block) in state.expanded_functions:
                function_list_height = (
                    len(block.functions) * 80
                    + max(0, len(block.functions) - 1) * 8
                )

                if state.editing_function in block.functions:
                    function_list_height += (
                        calculate_function_editor_extra_height(
                            state.editing_function
                        )
                    )

                block_height += 100 + function_list_height
            else:
                block_height += 80

        elif block.kind == "split":
            # expand/collapse control
            block_height += 72

            if id(block) in state.expanded_splits:
                for branch in (
                    block.equal_branch,
                    block.different_branch,
                ):
                    # branch title
                    block_height += 20

                    if branch:
                        branch_height = calculate_blocks_height(
                            ctx,
                            branch,
                            depth + 1,
                        )

                        # Include the full branch content height
                        block_height += branch_height + 40
                    else:
                        # empty branch label
                        block_height += 18

        total_height += block_height + 8

    return total_height
