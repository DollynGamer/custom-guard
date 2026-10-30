import flet as ft

from core.project_manager import import_project
from components.common import action_button, title

from theme import (ACCENT, MUTED)


def show_import(
    page: ft.Page,
    show_home,
    open_project,
    notify,
):
    # render the project import screen

    page.clean()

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

    def confirm(e):
        try:
            path = import_project(path_field.value)
            open_project(path)

        except Exception as exc:
            notify(str(exc), error=True)

    page.add(
        ft.Column(
            spacing=20,
            controls=[
                action_button(
                    "Back",
                    lambda e: show_home(),
                ),
                title("Import Night Guard"),
                ft.Text(
                    "Importing a project does not modify or copy "
                    "its original files.",
                    color=MUTED,
                ),
                path_field,
                action_button(
                    "Import Project",
                    confirm,
                ),
            ],
        )
    )

    page.update()
