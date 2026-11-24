from pathlib import Path
import flet as ft

from core.project_manager import create_project
from core.localization_manager import translate
from components.common import action_button, title
import theme


def show_create(page: ft.Page, show_home, open_project, notify, show_documentation=None,):
    # render the create project screen

    page.clean()

    file_picker = ft.FilePicker()

    name_field = ft.TextField(
        label=translate("create.guard_name"),
        hint_text=translate("create.example_grike"),
        label_style=ft.TextStyle(
            color=theme.MUTED,
        ),
        autofocus=True,
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        cursor_color=theme.ACCENT,
    )

    destination_field = ft.TextField(
        label=translate("create.destination_folder"),
        hint_text=translate("create.select_where_your_guard_will_be"),
        value=str(Path.home() / "Documents"),
        label_style=ft.TextStyle(
            color=theme.MUTED,
        ),
        expand=True,
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        cursor_color=theme.ACCENT,
    )

    async def browse_destination(e):
        # open the native directory picker

        try:
            selected_directory = await file_picker.get_directory_path(
                dialog_title=translate("create.select_project_destination"),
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

                title(translate("create.create_night_guard")),

                ft.Text(
                    translate("create.a_new_project_will_be_created"),
                    color=theme.MUTED,
                ),

                name_field,

                ft.Row(
                    spacing=10,
                    controls=[
                        destination_field,

                        ft.Button(
                            content=translate("common.browse"),
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=browse_destination,
                            bgcolor=theme.BUTTON,
                            color=theme.TEXT,
                            height=48,
                        ),
                    ],
                ),

                action_button(
                    translate("create.create_project"),
                    confirm,
                ),
            ],
        )
    )

    page.update()