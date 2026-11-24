import flet as ft

from core.properties_enums import get_enum_catalog
from core.localization_manager import translate
from views.properties.dialogue_editors import get_speaker_icon
import theme


def make_ability_editor(value, project_path, disabled=False, on_change=None):
    catalog = get_enum_catalog("guard_abilities")

    try:
        current_value = str(int(value))
    except (TypeError, ValueError):
        current_value = None

    def resolve_guard_name(ability_id):
        if ability_id is None:
            return None

        try:
            return catalog.get(int(ability_id))
        except (TypeError, ValueError):
            return None

    selected_guard = resolve_guard_name(current_value)

    icon_container = ft.Container(
        content=get_speaker_icon(
            selected_guard or translate("common.unknown"),
            project_path,
        ),
    )

    options = [
        ft.DropdownOption(
            key=str(ability_id),
            text=f"{ability_id}. {ability_name}",
        )
        for ability_id, ability_name in catalog.items()
    ]

    if current_value is not None and current_value not in {
        option.key for option in options
    }:
        options.append(
            ft.DropdownOption(
                key=current_value,
                text=translate("properties_ability_editor.current_value_unknown_ability", current_value=current_value),
            )
        )

    def handle_selection(e):
        selected_id = e.control.value

        if selected_id is None:
            return

        guard_name = resolve_guard_name(selected_id)

        icon_container.content = get_speaker_icon(
            guard_name or translate("common.unknown"),
            project_path,
        )
        icon_container.update()

        if on_change:
            on_change(int(selected_id))

    dropdown = ft.Dropdown(
        value=current_value,
        options=options,
        hint_text=translate("properties_ability_editor.select_an_ability"),
        expand=True,
        dense=True,
        width=280,
        menu_width=320,
        menu_height=300,
        text_size=13,
        border_color=theme.BORDER,
        bgcolor=theme.BACKGROUND,
        focused_border_color=theme.ACCENT,
        disabled=disabled,
        on_select=handle_selection,
    )

    return ft.Row(
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            icon_container,
            dropdown,
        ],
    )