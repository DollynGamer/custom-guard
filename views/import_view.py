import flet as ft

from core.project_manager import import_project
from components.common import action_button, title

from theme import (ACCENT, BUTTON, MUTED, TEXT)


def show_import(page: ft.Page, show_home, open_project, notify, show_documentation=None,):
    # render the project import screen

    page.clean()

    file_picker = ft.FilePicker()

    path_field = ft.TextField(
        label="Night Guard Folder Path",
        hint_text="Select the Guard's main folder",
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                color=ACCENT,
                width=1,
            ),
        ),
        expand=True,
    )

    async def browse_folder(e):
        # open the native directory picker

        try:
            selected_directory = await file_picker.get_directory_path(
                dialog_title="Select Existing Guard Folder",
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
                    "Please select a Guard folder first.",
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
                            "Back",
                            lambda e: show_home(),
                        ),

                        ft.IconButton(
                            icon=ft.Icons.MENU_BOOK,
                            tooltip="Documentation",
                            icon_color=ACCENT,
                            on_click=lambda e: (
                                show_documentation()
                                if show_documentation else None
                            ),
                        ),
                    ],
                ),

                title("Import Night Guard"),

                ft.Text(
                    "Importing a project does not modify or copy "
                    "its original files.",
                    color=MUTED,
                ),

                ft.Row(
                    spacing=10,
                    controls=[
                        path_field,

                        ft.Button(
                            content="Browse...",
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=browse_folder,
                            bgcolor=BUTTON,
                            color=TEXT,
                            height=48,
                        ),
                    ],
                ),

                action_button(
                    "Import Project",
                    confirm,
                ),
            ],
        )
    )

    page.update()
