import flet as ft

import theme


def project_card(name: str, image, callback):
    # create a clickable project card

    return ft.Container(
        width=190,
        height=230,
        padding=12,
        bgcolor=theme.PANEL,
        border_radius=12,
        ink=True,
        on_click=callback,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=12,
            controls=[
                ft.Container(
                    width=150,
                    height=155,
                    alignment=ft.Alignment(0, 0),
                    bgcolor=theme.BACKGROUND,
                    border_radius=8,
                    content=image,
                ),
                ft.Text(
                    name,
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=theme.TEXT,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
        ),
    )
