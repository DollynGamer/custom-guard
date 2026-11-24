import flet as ft

from core.localization_manager import translate
import theme


def show_spoiler_warning(page, on_continue):
    page.clean()

    warning_content = ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=24,
        controls=[
            ft.Icon(
                ft.Icons.WARNING_AMBER_ROUNDED,
                size=72,
                color=theme.ACCENT,
            ),

            ft.Text(
                translate("spoiler_warning.title"),
                size=30,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.WHITE,
                text_align=ft.TextAlign.CENTER,
            ),

            ft.Container(
                width=700,
                content=ft.Text(
                    translate("spoiler_warning.message"),
                    size=16,
                    color=ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                ),
            ),

            ft.Button(
                content=translate("spoiler_warning.continue_anyway"),
                on_click=lambda e: on_continue(),
                bgcolor=theme.ACCENT,
                color=ft.Colors.WHITE,
                style=ft.ButtonStyle(
                    padding=ft.Padding.symmetric(
                        horizontal=32,
                        vertical=16,
                    ),
                ),
            ),
        ],
    )

    page.add(
        ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=warning_content,
        )
    )