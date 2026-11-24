import flet as ft

from core.project_manager import import_project
from core.localization_manager import translate
from components.common import action_button, title

import theme


def show_import(page: ft.Page, show_home, open_project, notify, show_documentation=None,):
    # render the project import screen

    page.clean()

    file_picker = ft.FilePicker()

    path_field = ft.TextField(
        label=translate("import.night_guard_folder_path"),
        hint_text=translate("import.select_the_guard_s_main_folder"),
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        cursor_color=theme.ACCENT,
        expand=True,
        label_style=ft.TextStyle(
            color=theme.MUTED,
        ),
    )

    async def browse_folder(e):
        # open the native directory picker

        try:
            selected_directory = await file_picker.get_directory_path(
                dialog_title=translate("import.select_existing_guard_folder"),
                initial_directory=path_field.value or None,
            )

            # preserve the current path if the user cancels
            if not selected_directory:
                return

            path_field.value = selected_directory
            page.update()

        except Exception as exc:
            notify(str(exc), error=True)

    def confirm(e):
        # import the selected Guard project

        try:
            selected_path = path_field.value.strip().strip('"')

            if not selected_path:
                notify(
                    translate("import.please_select_a_guard_folder_first"),
                    error=True,
                )
                return

            path = import_project(selected_path)

            open_project(path)

        except Exception as exc:
            notify(str(exc), error=True)

    
    page.add(
        ft.Column(
            spacing=20,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        action_button(
                            translate("common.back"),
                            lambda e: show_home(),
                        ),

                        ft.IconButton(
                            icon=ft.Icons.MENU_BOOK,
                            tooltip=translate("common.documentation"),
                            icon_color=theme.ACCENT,
                            on_click=lambda e: (
                                show_documentation()
                                if show_documentation else None
                            ),
                        ),
                    ],
                ),

                title(translate("import.import_night_guard")),

                ft.Text(
                    translate("import.importing_a_project_does_not_modify"),
                    color=theme.MUTED,
                ),

                ft.Row(
                    spacing=10,
                    controls=[
                        path_field,

                        ft.Button(
                            content=translate("common.browse"),
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=browse_folder,
                            bgcolor=theme.BUTTON,
                            color=theme.TEXT,
                            height=48,
                        ),
                    ],
                ),

                action_button(
                    translate("import.import_project"),
                    confirm,
                ),
            ],
        )
    )

    page.update()
