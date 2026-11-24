import flet as ft

from components.common import title, action_button
from core.app_settings_manager import load_app_settings, update_app_setting
from core.localization_manager import translate, load_language
from core.theme_manager import THEME_FILES, apply_theme_file, list_custom_themes, delete_custom_theme
import theme

def show_app_settings(page: ft.Page, show_home, open_theme_editor=None):
    page.clean()

    settings = load_app_settings()

    # available themes
    theme_options = [
        ft.DropdownOption(key="Dark", text=translate("app_settings.theme_dark")),
        ft.DropdownOption(key="White", text=translate("app_settings.theme_white")),
    ]

    custom_themes = list_custom_themes()

    for custom in custom_themes:
        theme_options.append(
            ft.DropdownOption(
                key=custom["name"],
                text=custom["name"],
            )
        )

    # resolve selected theme
    selected_theme = settings["theme"]

    available_names = [
        option.key for option in theme_options
    ]

    if selected_theme not in available_names:
        selected_theme = "Dark"

    def change_language(e):
        language = e.control.value

        update_app_setting("language", language)
        load_language(language)

        show_app_settings(
            page,
            show_home,
            open_theme_editor,
        )

    def change_theme(e):
        selected = e.control.value

        try:
            if selected in THEME_FILES:
                apply_theme_file(THEME_FILES[selected])
            else:
                for custom in custom_themes:
                    if custom["name"] == selected:
                        apply_theme_file(custom["path"])
                        break

            update_app_setting("theme", selected)

            page.bgcolor = theme.BACKGROUND
            page.theme_mode = (
                ft.ThemeMode.LIGHT
                if selected == "White"
                else ft.ThemeMode.DARK
            )

            show_app_settings(
                page,
                show_home,
                open_theme_editor,
            )

        except (OSError, ValueError) as error:
            print(f"Theme error: {error}")

    def change_fullscreen(e):
        enabled = e.control.value

        update_app_setting("fullscreen", enabled)

    def edit_custom_theme(name):
        if open_theme_editor:
            open_theme_editor(name)


    def confirm_delete_theme(custom):
        def delete_theme(e):
            try:
                delete_custom_theme(custom["path"])

                # if the deleted theme is currently active,
                # switch back to the default Dark theme
                current_settings = load_app_settings()

                if current_settings["theme"] == custom["name"]:
                    apply_theme_file(THEME_FILES["Dark"])
                    update_app_setting("theme", "Dark")

                    page.bgcolor = theme.BACKGROUND
                    page.theme_mode = ft.ThemeMode.DARK

                page.pop_dialog()

                show_app_settings(
                    page,
                    show_home,
                    open_theme_editor,
                )

            except (OSError, ValueError) as error:
                print(f"Theme deletion error: {error}")

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.BACKGROUND,
            title=ft.Text(translate("app_settings.delete_theme")),
            content=ft.Text(
                translate("app_settings.are_you_sure_you_want_to", name=custom["name"])
            ),
            actions=[
                ft.Button(
                    content=translate("common.cancel"),
                    bgcolor=theme.BUTTON,
                    color=theme.TEXT,
                    on_click=lambda e: page.pop_dialog(),
                ),
                ft.Button(
                    content=translate("app_settings.delete"),
                    bgcolor=theme.BUTTON,
                    color=theme.TEXT,
                    on_click=delete_theme,
                ),
            ],
        )

        page.show_dialog(dialog)

    def make_custom_theme_row(custom):
        return ft.Container(
            padding=12,
            border=ft.Border.all(1, theme.BORDER),
            border_radius=8,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=3,
                        controls=[
                            ft.Text(
                                custom["name"],
                                weight=ft.FontWeight.BOLD,
                                color=theme.TEXT,
                            ),
                            ft.Text(
                                translate("app_settings.custom_theme"),
                                size=12,
                                color=theme.MUTED,
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.EDIT_OUTLINED,
                                tooltip=translate("app_settings.edit_theme"),
                                icon_color=theme.ACCENT,
                                on_click=lambda e, name=custom["name"]: (
                                    edit_custom_theme(name)
                                ),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                tooltip=translate("app_settings.delete_theme_2"),
                                icon_color=theme.ERROR,
                                on_click=lambda e, item=custom: (
                                    confirm_delete_theme(item)
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )

    custom_theme_controls = [
        make_custom_theme_row(custom)
        for custom in custom_themes
    ]

    # language selector
    language_dropdown = ft.Dropdown(
        label=translate("app_settings.language"),
        width=300,
        bgcolor=theme.BACKGROUND,
        color=theme.TEXT,
        value=settings["language"],
        options=[
            ft.DropdownOption(
                key="en",
                text=translate("app_settings.english"),
            ),
            ft.DropdownOption(
                key="pt_br",
                text=translate("app_settings.portugu_s_brasil"),
            ),
        ],
        on_select=change_language,
    )

    # theme selector
    theme_dropdown = ft.Dropdown(
        label=translate("app_settings.theme"),
        width=300,
        bgcolor=theme.BACKGROUND,
        color=theme.TEXT,
        value=selected_theme,
        options=theme_options,
        on_select=change_theme,
    )

    # fullscreen preference
    fullscreen_checkbox = ft.Checkbox(
        label=translate("app_settings.fullscreen"),
        value=settings["fullscreen"],
        on_change=change_fullscreen,
        active_color=theme.ACCENT,
        check_color=theme.BACKGROUND,
    )

    page.add(
        ft.Column(
            expand=True,
            spacing=20,
            controls=[
                title(
                    translate("app_settings.title"),
                    28,
                ),

                ft.Text(
                    translate("app_settings.subtitle"),
                    color=theme.MUTED,
                ),

                ft.Divider(color=theme.BUTTON),

                language_dropdown,

                theme_dropdown,

                action_button(
                    translate("app_settings.customize_themes"),
                    lambda e: (
                        open_theme_editor()
                        if open_theme_editor else None
                    ),
                ),

                ft.Divider(color=theme.BUTTON),

                title(translate("app_settings.my_custom_themes"), 20),

                (
                    ft.Column(
                        spacing=8,
                        controls=custom_theme_controls,
                    )
                    if custom_theme_controls
                    else ft.Text(
                        translate("app_settings.no_custom_themes_created_yet"),
                        color=theme.MUTED,
                    )
                ),

                fullscreen_checkbox,

                ft.Container(expand=True),

                action_button(
                    translate("app_settings.back"),
                    lambda e: show_home(),
                ),
            ],
        )
    )

    page.update()