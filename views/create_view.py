from pathlib import Path
import flet as ft

from core.project_manager import create_project
from components.common import action_button, title
import theme


def show_create(page: ft.Page, show_home, open_project, notify, show_documentation=None,):
    # render the create project screen

    page.clean()

    file_picker = ft.FilePicker()

    name_field = ft.TextField(
        label="Guard Name",
        hint_text="Example: Grike",
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                color=theme.ACCENT,
                width=1,
            ),
        ),
        autofocus=True,
    )

    destination_field = ft.TextField(
        label="Destination Folder",
        hint_text="Select where your Guard will be created",
        value=str(Path.home() / "Documents"),
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                color=theme.ACCENT,
                width=1,
            ),
        ),
        expand=True,
    )

    async def browse_destination(e):
        # open the native directory picker

        try:
            selected_directory = await file_picker.get_directory_path(
                dialog_title="Select Project Destination",
                initial_directory=destination_field.value,
            )

            # preserve the current path when the dialog is cancelled
            if not selected_directory:
                return

            destination_field.value = selected_directory
            page.update()

        except Exception as exc:
            notify(str(exc), error=True)

    def confirm(e):
        # create the project in the selected destination

        try:
            path = create_project(
                name_field.value,
                destination_field.value.strip().strip('"'),
            )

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
                            icon_color=theme.ACCENT,
                            on_click=lambda e: (
                                show_documentation()
                                if show_documentation else None
                            ),
                        ),
                    ],
                ),

                title("Create Night Guard"),

                ft.Text(
                    "A new project will be created using "
                    "the official template.",
                    color=theme.MUTED,
                ),

                name_field,

                ft.Row(
                    spacing=10,
                    controls=[
                        destination_field,

                        ft.Button(
                            content="Browse...",
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=browse_destination,
                            bgcolor=theme.BUTTON,
                            color=theme.TEXT,
                            height=48,
                        ),
                    ],
                ),

                action_button(
                    "Create Project",
                    confirm,
                ),
            ],
        )
    )

    page.update()