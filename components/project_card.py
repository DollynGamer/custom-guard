import flet as ft

from theme import (BACKGROUND, MUTED, PANEL, TEXT)


def project_card(name: str, image, callback):
    # create a clickable project card

    return ft.Container(
        width=190,
        height=230,
        padding=12,
        bgcolor=PANEL,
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
                    bgcolor=BACKGROUND,
                    border_radius=8,
                    content=image,
                ),
                ft.Text(
                    name,
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
        ),
    )
