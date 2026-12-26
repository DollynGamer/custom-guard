import flet as ft

from components.common import title, action_button
from core.app_settings_manager import load_app_settings, update_app_setting, DEFAULT_MUSIC_SHORTCUTS
from core.localization_manager import translate, load_language
from core.theme_manager import THEME_FILES, apply_theme_file, list_custom_themes, delete_custom_theme
import theme


def show_app_settings(page: ft.Page, show_home, open_theme_editor=None, capture_shortcut=None):
    page.clean()

    settings = load_app_settings()

    # available themes
    theme_options = [
        ft.DropdownOption(
            key="Dark",
            text=translate("app_settings.theme_dark"),
        ),
        ft.DropdownOption(
            key="White",
            text=translate("app_settings.theme_white"),
        ),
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
            capture_shortcut,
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
                capture_shortcut,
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
                    capture_shortcut,
                )

            except (OSError, ValueError) as error:
                print(f"Theme deletion error: {error}")

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.BACKGROUND,
            title=ft.Text(
                translate("app_settings.delete_theme")
            ),
            content=ft.Text(
                translate(
                    "app_settings.are_you_sure_you_want_to",
                    name=custom["name"],
                )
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
                                tooltip=translate(
                                    "app_settings.edit_theme"
                                ),
                                icon_color=theme.ACCENT,
                                on_click=lambda e, name=custom["name"]: (
                                    edit_custom_theme(name)
                                ),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                tooltip=translate(
                                    "app_settings.delete_theme_2"
                                ),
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

    # music shortcuts
    shortcut_settings = settings["music_shortcuts"]

    shortcut_status = ft.Text(
        visible=False,
        size=12,
        color=theme.MUTED,
    )

    shortcut_buttons = {}

    shortcut_actions = [
        (
            "previous_track",
            "app_settings.previous_track",
        ),
        (
            "toggle_play",
            "app_settings.play_pause",
        ),
        (
            "next_track",
            "app_settings.next_track",
        ),
    ]

    def get_shortcut_label(action):
        shortcut = load_app_settings()["music_shortcuts"].get(action)

        return (
            shortcut
            if shortcut
            else translate("app_settings.shortcut_disabled")
        )

    def update_shortcut_button(action):
        button = shortcut_buttons[action]
        button.content = get_shortcut_label(action)

    def restore_shortcut(action):
        default_shortcut = DEFAULT_MUSIC_SHORTCUTS[action]

        current_settings = load_app_settings()
        shortcuts = current_settings["music_shortcuts"]

        # prevent restoring a shortcut already used by another action
        duplicate = any(
            other_action != action
            and other_shortcut == default_shortcut
            for other_action, other_shortcut in shortcuts.items()
        )

        if duplicate:
            show_shortcut_status(
                translate("app_settings.shortcut_duplicate")
            )
            return

        shortcuts[action] = default_shortcut

        update_app_setting("music_shortcuts", shortcuts)

        update_shortcut_button(action)

        show_shortcut_status(
            translate(
                "app_settings.shortcut_restored",
                shortcut=format_shortcut(default_shortcut),
            )
        )

    def show_shortcut_status(message):
        shortcut_status.value = message
        shortcut_status.visible = True
        page.update()

    def format_shortcut(shortcut):
        if not shortcut:
            return translate("app_settings.shortcut_disabled")

        parts = shortcut.split("+")

        formatted_parts = []

        for part in parts:
            if len(part) == 1 and not part.isalnum():
                # make punctuation keys visually distinguishable
                formatted_parts.append(f'"{part}"')
            else:
                formatted_parts.append(part.title())

        return " + ".join(formatted_parts)

    def handle_capture_result(action, key, status):
        update_shortcut_button(action)

        if status == "cancelled":
            show_shortcut_status(
                translate("app_settings.shortcut_cancelled")
            )

        elif status == "invalid":
            show_shortcut_status(
                translate("app_settings.shortcut_invalid")
            )

        elif status == "duplicate":
            show_shortcut_status(
                translate("app_settings.shortcut_duplicate")
            )

        else:
            shortcut_status.value = translate(
                "app_settings.shortcut_saved",
                shortcut=format_shortcut(key),
            )
            shortcut_status.visible = True
            page.update()

    def begin_shortcut_capture(action):
        if not capture_shortcut:
            return

        shortcut_status.visible = False
        shortcut_buttons[action].content = translate(
            "app_settings.press_a_key"
        )
        page.update()

        capture_shortcut(
            action,
            lambda key, status: handle_capture_result(
                action,
                key,
                status,
            ),
        )

    def restore_shortcut_defaults(e):
        update_app_setting(
            "music_shortcuts",
            DEFAULT_MUSIC_SHORTCUTS.copy(),
        )

        for action, _ in shortcut_actions:
            update_shortcut_button(action)

        show_shortcut_status(
            translate("app_settings.shortcuts_restored")
        )

    shortcut_rows = []

    for action, label_key in shortcut_actions:
        shortcut_button = ft.Button(
            content=get_shortcut_label(action),
            width=250,
            bgcolor=theme.BUTTON,
            color=theme.TEXT,
            on_click=lambda e, a=action: begin_shortcut_capture(a),
        )

        shortcut_buttons[action] = shortcut_button

        reset_button = ft.IconButton(
            icon=ft.Icons.REPLAY,
            tooltip=translate("app_settings.restore_shortcut"),
            icon_color=theme.ACCENT,
            on_click=lambda e, a=action: restore_shortcut(a),
        )

        shortcut_rows.append(
            ft.Container(
                padding=10,
                border=ft.Border.all(1, theme.BORDER),
                border_radius=8,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(
                            translate(label_key),
                            color=theme.TEXT,
                        ),
                        ft.Row(
                            spacing=4,
                            controls=[
                                shortcut_button,
                                reset_button,
                            ],
                        ),
                    ],
                ),
            )
        )

    music_shortcuts_section = ft.Column(
        spacing=8,
        controls=[
            title(
                translate("app_settings.music_shortcuts"),
                20,
            ),
            ft.Text(
                translate("app_settings.music_shortcuts_description"),
                color=theme.MUTED,
                size=12,
            ),
            *shortcut_rows,
            shortcut_status,
        ],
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

                # scrollable settings
                ft.Column(
                    expand=True,
                    scroll=ft.ScrollMode.AUTO,
                    spacing=20,
                    controls=[
                        language_dropdown,

                        theme_dropdown,

                        music_shortcuts_section,

                        action_button(
                            translate("app_settings.customize_themes"),
                            lambda e: (
                                open_theme_editor()
                                if open_theme_editor else None
                            ),
                        ),

                        ft.Divider(color=theme.BUTTON),

                        title(
                            translate("app_settings.my_custom_themes"),
                            20,
                        ),

                        (
                            ft.Column(
                                spacing=8,
                                controls=custom_theme_controls,
                            )
                            if custom_theme_controls
                            else ft.Text(
                                translate(
                                    "app_settings.no_custom_themes_created_yet"
                                ),
                                color=theme.MUTED,
                            )
                        ),

                        fullscreen_checkbox,
                    ],
                ),

                # fixed bottom button
                action_button(
                    translate("app_settings.back"),
                    lambda e: show_home(),
                ),
            ],
        )
    )

    page.update()