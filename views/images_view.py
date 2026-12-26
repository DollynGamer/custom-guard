from pathlib import Path
import flet as ft

from components.common import action_button, get_image, title
from views.images.images_guard_view import show_guard_images
from views.images.images_endscreen_view import show_endscreen_images
from views.images.images_cutscenes_view import show_cutscene_images
from core.localization_manager import translate
import theme


def show_images(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
    project_path = Path(project_path)

    page.clean()

    def open_guard(e):
        show_guard_images(
            page,
            project_path,
            open_project,
            notify,
            show_documentation=show_documentation,
            show_playlist=show_playlist,
        )


    def open_endscreens(e):
        show_endscreen_images(
            page,
            project_path,
            open_project,
            notify,
            show_documentation=show_documentation,
            show_playlist=show_playlist,
        )


    def open_cutscenes(e):
        show_cutscene_images(
            page,
            project_path,
            open_project,
            notify,
            show_documentation=show_documentation,
            show_playlist=show_playlist,
        )

    def create_category(image_path, name, description, on_click, image_size=48, image_fit=ft.BoxFit.CONTAIN,):
        if image_path.is_file():
            category_image = ft.Image(
                src=str(image_path),
                width=image_size,
                height=image_size,
                fit=image_fit,
            )
        else:
            category_image = ft.Icon(
                ft.Icons.IMAGE_NOT_SUPPORTED,
                size=28,
                color=theme.MUTED,
            )

        return ft.Container(
            bgcolor=theme.PANEL,
            border_radius=12,
            padding=20,
            ink=True,
            on_click=on_click,
            content=ft.Row(
                spacing=18,
                controls=[
                    ft.Container(
                        width=52,
                        height=52,
                        alignment=ft.Alignment.CENTER,
                        border_radius=10,
                        bgcolor=theme.BACKGROUND,
                        content=category_image,
                    ),
                    ft.Column(
                        expand=True,
                        spacing=4,
                        controls=[
                            ft.Text(
                                name,
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=theme.TEXT,
                            ),
                            ft.Text(
                                description,
                                size=13,
                                color=theme.MUTED,
                            ),
                        ],
                    ),
                    ft.Icon(
                        ft.Icons.CHEVRON_RIGHT,
                        color=theme.MUTED,
                        size=24,
                    ),
                ],
            ),
        )

    page.add(
        ft.Column(
            expand=True,
            spacing=20,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        title(translate("images.images"), 30),
                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.MENU_BOOK,
                                    tooltip=translate("common.documentation"),
                                    icon_color=theme.ACCENT,
                                    on_click=lambda e: (
                                        show_documentation(lambda: False)
                                        if show_documentation else None
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.QUEUE_MUSIC,
                                    tooltip=translate("playlist.playlists"),
                                    icon_color=theme.ACCENT,
                                    on_click=lambda e: (
                                        show_playlist(lambda: False)
                                        if show_playlist else None
                                    ),
                                ),
                                action_button(
                                    translate("common.back_to_guard"),
                                    lambda e: open_project(project_path),
                                ),
                            ],
                        ),
                    ],
                ),

                ft.Text(
                    translate("images.select_an_image_category_to_manage"),
                    color=theme.MUTED,
                    size=14,
                ),

                ft.Divider(color=theme.BUTTON),

                ft.Column(
                    spacing=12,
                    controls=[
                        create_category(
                            project_path / "icon.png",
                            translate("images.guard"),
                            translate("common.manage_your_guard_s_visual_assets"),
                            open_guard,
                            image_size=48
                        ),

                        create_category(
                            project_path / "SPOILERS" / "Image Bases (NOT USED INGAME)" / "EndscreenBase_Good.png",
                            translate("common.end_screens"),
                            translate("common.manage_your_guard_s_ending_images"),
                            open_endscreens,
                            image_size=48
                        ),

                        create_category(
                            project_path / "SPOILERS" / "cutscenes" / "files.png",
                            translate("common.cutscenes"),
                            translate("common.manage_your_guard_s_cutscene_images"),
                            open_cutscenes,
                            image_size=48
                        ),
                    ],
                ),
            ],
        )
    )

    page.update()