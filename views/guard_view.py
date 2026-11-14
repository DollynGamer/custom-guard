from pathlib import Path
import flet as ft

from components.common import action_button, get_image, title
from theme import ACCENT, BUTTON, MUTED, PANEL, TEXT


def show_guard(page: ft.Page, project_path, show_home, show_images, show_audio, show_settings, show_dialogues, show_properties, show_project_info, notify):
    # render the selected night guard profile

    path = Path(project_path)

    if not path.is_dir():
        notify("The project folder does not exist.", error=True)
        show_home()
        return

    page.clean()

    # guard portrait
    portrait = ft.Container(
        bgcolor=PANEL,
        border_radius=12,
        width=390,
        height=390,
        alignment=ft.Alignment(0, 0),
        content=get_image(
            path / "portrait.png",
            370,
            370,
        ),
    )

    # available editor categories
    categories = [
        ("Dialogs", ft.Icons.CHAT_BUBBLE_OUTLINE),
        ("Properties", ft.Icons.SETTINGS),
        ("Images", ft.Icons.IMAGE),
        ("Audio", ft.Icons.MUSIC_NOTE),
        ("Project Informations", ft.Icons.INFO_OUTLINE),
        ("Project Settings", ft.Icons.TUNE),
    ]

    def category_button(name, icon):
        # create a category navigation buton

        def handle_click(e):
            if name == "Dialogs":
                show_dialogues(path)

            elif name == "Properties":
                show_properties(path)

            elif name == "Images":
                show_images(path)

            elif name == "Audio":
                show_audio(path)

            elif name == "Project Settings":
                show_settings(path)

            elif name == "Project Informations":
                show_project_info(path)

            else:
                notify(f"{name}: editor under development.")

        return ft.Container(
            bgcolor=BUTTON,
            border_radius=12,
            padding=15,
            width=270,
            on_click=handle_click,
            content=ft.Row(
                spacing=12,
                controls=[
                    ft.Icon(
                        icon,
                        color=ACCENT,
                    ),
                    ft.Text(
                        name,
                        color=TEXT,
                        size=16,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
        )

    # category sidebar
    sidebar = ft.Column(
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        controls=[
            category_button(name, icon)
            for name, icon in categories
        ],
    )

    # guard name and icon
    header = ft.Row(
        spacing=15,
        controls=[
            get_image(path / "icon.png", 48, 48),
            title(path.name, 30),
        ],
    )

    # render the guard profile
    page.add(
        ft.Column(
            expand=True,
            spacing=25,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        header,
                        action_button(
                            "Back to Projects",
                            lambda e: show_home(),
                        ),
                    ],
                ),

                ft.Divider(color=BUTTON),

                ft.Row(
                    expand=True,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Column(
                            spacing=12,
                            controls=[
                                portrait,
                                ft.Text(
                                    str(path),
                                    color=MUTED,
                                    size=12,
                                    selectable=True,
                                ),
                            ],
                        ),

                        ft.Container(
                            width=290,
                            content=sidebar,
                        ),
                    ],
                ),
            ],
        )
    )

    page.update()
