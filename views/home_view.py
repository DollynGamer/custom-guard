from pathlib import Path
import flet as ft

from core.project_manager import get_recent_projects
from core.localization_manager import translate
from core.paths import ASSETS_DIR
from components.common import get_image, title
from components.project_card import project_card

import theme


def show_home(
    page: ft.Page,
    show_create,
    show_import,
    open_project,
    show_documentation=None,
    show_app_settings=None,
    show_playlist=None,
):
    # render the application home screen

    page.clean()

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    title(translate("home.title"), 32),
                    ft.Text(
                        translate("home.subtitle"),
                        color=theme.MUTED,
                        size=14,
                    ),
                ],
            ),

            ft.Row(
                spacing=15,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.SETTINGS_OUTLINED,
                        tooltip=translate("home.settings"),
                        icon_color=theme.ACCENT,
                        icon_size=25,
                        on_click=lambda e: (
                            show_app_settings()
                            if show_app_settings else None
                        ),
                    ),

                    ft.Image(
                        src=str(ASSETS_DIR / "icon" / "ucg_icon.png"),
                        width=35,
                        height=35,
                        fit=ft.BoxFit.CONTAIN,
                    ),
                ],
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
            translate("home.create"),
            ft.Icon(
                ft.Icons.ADD,
                size=60,
                color=theme.ACCENT,
            ),
            lambda e: show_create(),
        )
    )

    grid.controls.append(
        project_card(
            translate("home.import"),
            ft.Icon(
                ft.Icons.FOLDER_OPEN,
                size=60,
                color=theme.ACCENT,
            ),
            lambda e: show_import(),
        )
    )

    if show_playlist:
        grid.controls.append(
            project_card(
                translate("common.playlist"),
                ft.Icon(
                    ft.Icons.MUSIC_NOTE,
                    size=60,
                    color=theme.ACCENT,
                ),
                lambda e: show_playlist(),
            )
        )

    if show_documentation:
        grid.controls.append(
            project_card(
                translate("home.documentation"),
                ft.Icon(
                    ft.Icons.MENU_BOOK,
                    size=60,
                    color=theme.ACCENT,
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
                ft.Divider(color=theme.BUTTON),
                title(translate("home.projects"), 21),
                grid,
            ],
        )
    )

    page.update()