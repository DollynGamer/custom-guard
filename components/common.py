from pathlib import Path

import flet as ft

from theme import (ACCENT, BORDER, BUTTON, ERROR, MUTED, PANEL, TEXT, DISABLED_BUTTON, DISABLED_TEXT)


def notify(page: ft.Page, message: str, error: bool = False):
    # display notification

    page.show_dialog(
        ft.SnackBar(
            content=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(
                        ft.Icons.ERROR_OUTLINE
                        if error else ft.Icons.INFO_OUTLINE,
                        color=TEXT,
                        size=20,
                    ),
                    ft.Text(
                        message,
                        color=TEXT,
                        size=14,
                        weight=ft.FontWeight.W_500,
                        expand=True,
                    ),
                ],
            ),
            bgcolor=ERROR if error else PANEL,
            duration=4000,
        )
    )


def get_image(path, width=100, height=100):
    # load a local image or return a placeholder

    path = Path(path)

    if path.is_file():
        return ft.Image(
            src=path.read_bytes(),
            width=width,
            height=height,
            fit=ft.BoxFit.CONTAIN,
        )

    return ft.Icon(
        ft.Icons.PERSON,
        size=50,
        color=MUTED,
    )


def title(text: str, size: int = 28):
    # create a standardized screen title

    return ft.Text(
        text,
        size=size,
        weight=ft.FontWeight.BOLD,
        color=TEXT,
    )


def action_button(text: str, callback, disabled: bool = False):
    return ft.Button(
        content=text,
        on_click=callback,
        bgcolor=DISABLED_BUTTON if disabled else BUTTON,
        color=DISABLED_TEXT if disabled else TEXT,
        height=48,
        disabled=disabled,
    )


def make_tab(label, selected, callback, subtitle=None):
    controls = [
        ft.Text(
            label,
            color=ACCENT if selected else TEXT,
            size=13,
            weight=ft.FontWeight.BOLD,
            no_wrap=True,
        )
    ]

    if subtitle:
        controls.append(
            ft.Text(
                subtitle,
                color=MUTED,
                size=11,
                no_wrap=True,
            )
        )

    return ft.Container(
        bgcolor=PANEL if selected else BUTTON,
        border=ft.Border.all(
            1,
            ACCENT if selected else BORDER,
        ),
        border_radius=9,
        padding=10,
        on_click=callback,
        content=ft.Column(
            spacing=3,
            controls=controls,
        ),
    )