from pathlib import Path
import flet as ft

from components.common import action_button, get_image, title
from core.localization_manager import translate
import theme


def show_guard(
    page: ft.Page,
    project_path,
    show_home,
    show_images,
    show_audio,
    show_settings,
    show_dialogues,
    show_properties,
    show_project_info,
    notify,
    show_documentation=None,
):
    # render the selected night guard profile

    path = Path(project_path)

    if not path.is_dir():
        notify(translate("common.the_project_folder_does_not_exist"), error=True)
        show_home()
        return

    page.clean()

    def get_responsive_sizes():
        window_width = page.width or 1280
        window_height = page.height or 900

        portrait_size = int(min(
            window_height * 0.62,
            window_width * 0.48,
        ))

        portrait_size = max(360, portrait_size)

        sidebar_width = int(window_width * 0.30)
        sidebar_width = max(300, sidebar_width)

        return portrait_size, sidebar_width

    portrait_size, sidebar_width = get_responsive_sizes()

    # guard portrait
    portrait = ft.Container(
        border_radius=16,
        width=portrait_size,
        height=portrait_size,
        alignment=ft.Alignment(0, 0),
        content=get_image(
            path / "portrait.png",
            portrait_size - 24,
            portrait_size - 24,
        ),
    )

    # available editor categories
    # (id used by the navigation logic, text shown on screen, icon)
    categories = [
        ("Dialogs", translate("guard.dialogs"), ft.Icons.CHAT_BUBBLE_OUTLINE),
        ("Properties", translate("guard.properties"), ft.Icons.SETTINGS),
        ("Images", translate("guard.images"), ft.Icons.IMAGE),
        ("Audio", translate("guard.audio"), ft.Icons.MUSIC_NOTE),
        ("Project Informations", translate("guard.project_informations"), ft.Icons.INFO_OUTLINE),
        ("Project Settings", translate("guard.project_settings"), ft.Icons.TUNE),
    ]

    category_buttons = []

    def category_button(name, label, icon):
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
                notify(translate("guard.name_editor_under_development", name=label))

        button = ft.Container(
            bgcolor=theme.BUTTON,
            border_radius=14,
            padding=20,
            width=sidebar_width,
            on_click=handle_click,
            content=ft.Row(
                spacing=16,
                controls=[
                    ft.Icon(icon, color=theme.ACCENT, size=24),
                    ft.Text(
                        label,
                        color=theme.TEXT,
                        size=18,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
        )

        category_buttons.append(button)

        return button

    # category sidebar
    sidebar = ft.Column(
        spacing=16,
        scroll=ft.ScrollMode.AUTO,
        controls=[
            category_button(name, label, icon)
            for name, label, icon in categories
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

    sidebar_container = ft.Container(
        width=sidebar_width,
        content=sidebar,
    )

    def handle_resize(e):
        nonlocal portrait_size, sidebar_width

        portrait_size, sidebar_width = get_responsive_sizes()

        # resize portrait
        portrait.width = portrait_size
        portrait.height = portrait_size

        portrait.content = get_image(
            path / "portrait.png",
            portrait_size - 24,
            portrait_size - 24,
        )

        # resize sidebar and buttons
        sidebar_container.width = sidebar_width

        for button in category_buttons:
            button.width = sidebar_width

        page.update()

    page.on_resize = handle_resize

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

                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.MENU_BOOK,
                                    tooltip=translate("common.documentation"),
                                    icon_color=theme.ACCENT,
                                    on_click=lambda e: (
                                        show_documentation()
                                        if show_documentation else None
                                    ),
                                ),

                                action_button(
                                    translate("guard.back_to_projects"),
                                    lambda e: show_home(),
                                ),
                            ],
                        ),
                    ],
                ),

                ft.Divider(color=theme.BUTTON),

                ft.Row(
                    expand=True,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Container(
                            content=portrait,
                        ),

                        ft.Container(
                            sidebar_container,
                        ),
                    ],
                ),
            ],
        )
    )

    page.update()
