from pathlib import Path
import flet as ft

from core.project_manager import get_recent_projects
from components.common import get_image, title
from components.project_card import project_card

from theme import (ACCENT, BUTTON, MUTED)


def show_home(page: ft.Page, show_create, show_import, open_project, show_documentation=None,):
    # render the application home screen

    page.clean()

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    title("Ultra Custom Guard", 32),
                    ft.Text(
                        "Your Custom Night Guards",
                        color=MUTED,
                        size=14,
                    ),
                ],
            ),
            ft.Icon(
                ft.Icons.SHIELD,
                size=35,
                color=ACCENT,
            ),
        ],
    )

    grid = ft.GridView(
        expand=True,
        runs_count=4,
        max_extent=220,
        child_aspect_ratio=0.85,
        spacing=16,
        run_spacing=16,
    )

    # main actions
    grid.controls.append(
        project_card(
            "Create New",
            ft.Icon(
                ft.Icons.ADD,
                size=60,
                color=ACCENT,
            ),
            lambda e: show_create(),
        )
    )

    grid.controls.append(
        project_card(
            "Import",
            ft.Icon(
                ft.Icons.FOLDER_OPEN,
                size=60,
                color=ACCENT,
            ),
            lambda e: show_import(),
        )
    )

    if show_documentation:
        grid.controls.append(
            project_card(
                "Documentation",
                ft.Icon(
                    ft.Icons.MENU_BOOK,
                    size=60,
                    color=ACCENT,
                ),
                lambda e: show_documentation(),
            )
        )

    # recently opened projects
    for project in get_recent_projects():
        path = Path(project["path"])

        grid.controls.append(
            project_card(
                project["name"],
                get_image(path / "icon.png", 145, 145),
                lambda e, p=path: open_project(p),
            )
        )

    page.add(
        ft.Column(
            expand=True,
            spacing=25,
            controls=[
                header,
                ft.Divider(color=BUTTON),
                title("Projects", 21),
                grid,
            ],
        )
    )

    page.update()