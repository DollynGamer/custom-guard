from pathlib import Path
import flet as ft

from core.project_manager import create_project
from components.common import action_button, title

from theme import (ACCENT, MUTED)


def show_create(page: ft.Page, show_home, open_project, notify):
    # render the project creation screen

    page.clean()

    name_field = ft.TextField(
        label="Guard Name",
        hint_text="Example: My Custom Guard",
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                color=ACCENT,
                width=1,
            ),
        ),
        autofocus=True,
    )

    destination_field = ft.TextField(
        label="Destination Folder",
        hint_text="Example: C:\\My Guards",
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                color=ACCENT,
                width=1,
            ),
        ),
        value=str(Path.home() / "Documents"),
    )

    def confirm(e):
        try:
            path = create_project(
                name_field.value,
                destination_field.value,
            )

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
                title("Create Night Guard"),
                ft.Text(
                    "A new project will be created using "
                    "the official template.",
                    color=MUTED,
                ),
                name_field,
                destination_field,
                action_button(
                    "Create Project",
                    confirm,
                ),
            ],
        )
    )

    page.update()
