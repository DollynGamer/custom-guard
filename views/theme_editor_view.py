import re
import flet as ft
from flet_color_pickers import ColorPicker, PaletteType

from components.common import title, action_button
from core.theme_manager import COLOR_NAMES, save_custom_theme, update_custom_theme, list_custom_themes, apply_theme_file
from core.app_settings_manager import load_app_settings, update_app_setting
from core.localization_manager import translate
import theme


def show_theme_editor(page: ft.Page, show_app_settings, theme_name=None):
    page.clean()

    existing_theme = None

    if theme_name:
        for item in list_custom_themes():
            if item["name"] == theme_name:
                existing_theme = item
                break

    colors = (
        existing_theme["colors"].copy()
        if existing_theme
        else theme.COLORS.copy()
    )

    color_rows = {}

    name_field = ft.TextField(
        label=translate("theme_editor.theme_name"),
        label_style=ft.TextStyle(
            color=theme.MUTED,
        ),
        value=theme_name or "",
        width=350,
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        cursor_color=theme.ACCENT,
    )

    def update_color(name, value):
        value = str(value).upper()

        if not re.fullmatch(r"#[0-9A-F]{6}", value):
            return

        colors[name] = value

        row = color_rows[name]

        row["preview"].bgcolor = value
        row["hex"].value = value

        page.update()

    
    def open_color_picker(name):
        selected_color = colors[name]

        def handle_color_change(e):
            nonlocal selected_color

            value = str(e.data).upper()

            if re.fullmatch(r"#[0-9A-F]{8}", value):
                value = "#" + value[-6:]

            selected_color = value

        def save_color(e):
            update_color(name, selected_color)
            page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.BACKGROUND,
            title=ft.Text(translate("theme_editor.choose_name", name=name)),
            content=ft.Container(
                width=520,
                height=280,
                content=ColorPicker(
                    color=selected_color,
                    enable_alpha=False,
                    hex_input_bar=True,
                    palette_type=PaletteType.HSV_WITH_HUE,
                    color_picker_width=220,
                    picker_area_height_percent=1.0,
                    on_color_change=handle_color_change,
                ),
            ),
            actions=[
                ft.Button(
                    content=translate("common.cancel"),
                    bgcolor=theme.BUTTON,
                    color=theme.TEXT,
                    on_click=lambda e: page.pop_dialog(),
                ),
                ft.Button(
                    content=translate("common.save"),
                    bgcolor=theme.BUTTON,
                    color=theme.TEXT,
                    on_click=save_color,
                ),
            ],
        )

        page.show_dialog(dialog)

    def make_color_row(name):
        value = colors.get(
            name,
            theme.DEFAULT_COLORS[name],
        )

        preview = ft.Container(
            width=42,
            height=36,
            bgcolor=value,
            border_radius=6,
            border=ft.Border.all(1, theme.BORDER),
        )

        hex_field = ft.TextField(
            value=value,
            width=125,
            text_size=13,
            dense=True,
            on_change=lambda e: update_color(
                name,
                e.control.value,
            ),
        )

        picker_button = ft.IconButton(
            icon=ft.Icons.COLORIZE,
            tooltip=translate("theme_editor.choose_color"),
            icon_color=theme.ACCENT,
            on_click=lambda e: open_color_picker(name),
        )

        color_rows[name] = {
            "preview": preview,
            "hex": hex_field,
        }

        return ft.Container(
            padding=10,
            border=ft.Border.all(1, theme.BORDER),
            border_radius=8,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        name,
                        color=theme.TEXT,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            preview,
                            hex_field,
                            picker_button,
                        ],
                    ),
                ],
            ),
        )

    def save_theme(e):
        name = name_field.value.strip()

        try:
            if existing_theme:
                saved_path = update_custom_theme(
                    existing_theme["path"],
                    name,
                    colors,
                )
            else:
                saved_path = save_custom_theme(
                    name,
                    colors,
                )

            if existing_theme:
                current_settings = load_app_settings()

                if current_settings["theme"] == existing_theme["name"]:
                    update_app_setting("theme", name)
                    apply_theme_file(saved_path)

            print(f"Theme saved: {saved_path}")

            show_app_settings()

        except (ValueError, FileExistsError, OSError) as error:
            error_dialog = ft.AlertDialog(
                modal=True,
                bgcolor=theme.BACKGROUND,
                title=ft.Text(translate("theme_editor.unable_to_save_theme")),
                content=ft.Text(str(error)),
                actions=[
                    ft.Button(
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                        content=translate("common.close"),
                        on_click=lambda e: page.pop_dialog(),
                    ),
                ],
            )

            page.show_dialog(error_dialog)

    # header
    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            title(translate("theme_editor.theme_editor"), 28),

            action_button(
                translate("common.back"),
                lambda e: show_app_settings(),
            ),
        ],
    )

    # color list
    color_controls = [
        make_color_row(name)
        for name in COLOR_NAMES
    ]

    page.add(
        ft.Column(
            expand=True,
            spacing=18,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                header,

                ft.Text(
                    translate("theme_editor.customize_the_colors_of_your_application"),
                    color=theme.MUTED,
                ),

                ft.Row(
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        name_field,

                        action_button(
                            translate("theme_editor.save_theme"),
                            save_theme,
                        ),
                    ],
                ),

                ft.Divider(color=theme.BUTTON),

                title(translate("theme_editor.available_colors"), 20),

                *color_controls,

                ft.Divider(color=theme.BUTTON),
            ],
        )
    )

    page.update()