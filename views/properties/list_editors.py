import flet as ft

from core.properties_enums import get_enum_catalog, get_enum_display_name
from core.localization_manager import translate
import theme


def make_id_list_editor(catalog_name, value, disabled=False, on_change=None, menu_height=300, dropdown_width=280, menu_width=320):
    catalog = get_enum_catalog(catalog_name)
    items = list(value) if isinstance(value, list) else []

    list_column = ft.Column(spacing=7)
    dropdown = None
    mounted = False

    def emit_change():
        if on_change:
            on_change(list(items))

    def refresh_dropdown_options():
        if dropdown is None:
            return

        dropdown.options = [
            ft.DropdownOption(
                key=str(item_id),
                text=f"{item_id}. {get_enum_display_name(catalog_name, item_id)}",
            )
            for item_id, item_name in catalog.items()
            if item_id not in items
        ]

        dropdown.value = None

        if mounted:
            dropdown.update()

    def move_item(index, direction):
        new_index = index + direction

        if new_index < 0 or new_index >= len(items):
            return

        items[index], items[new_index] = (
            items[new_index],
            items[index],
        )

        emit_change()
        render_items()

    def remove_item(index):
        if index < 0 or index >= len(items):
            return

        items.pop(index)

        emit_change()
        render_items()
        refresh_dropdown_options()

    def add_item(e):
        try:
            selected_id = int(e.control.value)
        except (TypeError, ValueError):
            return

        if selected_id not in catalog:
            return

        if selected_id in items:
            refresh_dropdown_options()
            return

        items.append(selected_id)

        emit_change()
        render_items()
        refresh_dropdown_options()

    def render_items():
        list_column.controls.clear()

        if not items:
            list_column.controls.append(
                ft.Container(
                    padding=12,
                    bgcolor=theme.PANEL,
                    border_radius=8,
                    content=ft.Text(
                        translate("properties_list_editors.no_items_added"),
                        color=theme.MUTED,
                        size=12,
                    ),
                )
            )

        for index, item_id in enumerate(items):
            item_name = get_enum_display_name(catalog_name, item_id)

            if item_name is None:
                item_name = translate(
                    "properties_list_editors.unknown_id_item_id",
                    item_id=item_id,
                )

            row = ft.Row(
                spacing=5,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        expand=True,
                        padding=ft.Padding.symmetric(
                            horizontal=12,
                            vertical=10,
                        ),
                        bgcolor=theme.PANEL,
                        border_radius=8,
                        content=ft.Text(
                            f"{item_id}. {item_name}",
                            color=theme.TEXT,
                            size=13,
                        ),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.KEYBOARD_ARROW_UP,
                        icon_color=(
                            theme.MUTED if index == 0 else theme.TEXT
                        ),
                        disabled=disabled or index == 0,
                        tooltip=translate("common.move_up"),
                        on_click=lambda e, i=index: move_item(
                            i, -1
                        ),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.KEYBOARD_ARROW_DOWN,
                        icon_color=(
                            theme.MUTED
                            if index == len(items) - 1
                            else theme.TEXT
                        ),
                        disabled=(
                            disabled
                            or index == len(items) - 1
                        ),
                        tooltip=translate("common.move_down"),
                        on_click=lambda e, i=index: move_item(
                            i, 1
                        ),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE,
                        icon_color=ft.Colors.RED_400,
                        disabled=disabled,
                        tooltip=translate("common.remove"),
                        on_click=lambda e, i=index: remove_item(i),
                    ),
                ],
            )

            list_column.controls.append(row)

        if mounted:
            list_column.update()

    dropdown = ft.Dropdown(
        hint_text=translate("properties_list_editors.select_an_item_to_add"),
        options=[],
        disabled=disabled,
        width=dropdown_width,
        menu_width=menu_width,
        menu_height=menu_height,
        dense=True,
        border_color=theme.ACCENT,
        bgcolor=theme.BACKGROUND,
        focused_border_color=theme.ACCENT,
        text_size=13,
        on_select=add_item,
    )

    render_items()
    refresh_dropdown_options()

    mounted = True

    return ft.Column(
        controls=[
            list_column,
            dropdown,
        ]
    )