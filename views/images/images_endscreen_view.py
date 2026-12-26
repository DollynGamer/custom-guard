import base64
import io
import flet as ft

from pathlib import Path
from PIL import Image

from components.common import action_button, get_image, title
from core.endscreen_manager import (
    get_endscreen_assets,
    get_endscreen_backup,
    import_endscreen,
    restore_default_endscreen,
    restore_previous_endscreen,
)
from core.project_manager import TEMPLATE_PATH
from core.localization_manager import translate
import theme


def show_endscreen_images(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
    project_path = Path(project_path)

    page.clean()

    def back_to_images(e):
        from views.images_view import show_images

        show_images(
            page,
            project_path,
            open_project,
            notify,
            show_documentation,
            show_playlist,
        )

    def refresh():
        show_endscreen_images(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=show_documentation,
            show_playlist=show_playlist,
        )

    def show_error(message):
        notify(message, error=True)

    def open_import_dialog(asset):
        selected_path = None
        file_picker = ft.FilePicker()

        selected_file = ft.Text(
            translate("common.no_image_selected"),
            color=theme.MUTED,
            size=13,
            selectable=True,
        )

        async def browse_image(e):
            nonlocal selected_path

            try:
                files = await file_picker.pick_files(
                    dialog_title=translate("common.select_label", label=asset['label']),
                    allow_multiple=False,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png"],
                )

                if not files:
                    return

                file = files[0]

                if not file.path:
                    show_error(
                        translate("common.the_selected_file_has_no_local")
                    )
                    return

                selected_path = Path(file.path)

                selected_file.value = (
                    translate("common.selected_name_selected_path", name=file.name, selected_path=selected_path)
                )

                import_button.disabled = False
                import_button.bgcolor = theme.BUTTON
                import_button.color = theme.TEXT
                import_button.content.color = theme.TEXT

                page.update()

            except Exception as exc:
                show_error(str(exc))

        def confirm(e):
            if selected_path is None:
                show_error(translate("common.please_select_a_png_image_first"))
                return

            try:
                import_endscreen(
                    project_path,
                    asset["filename"],
                    selected_path,
                )

            except Exception as exc:
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify(translate("images_images_endscreen.end_screen_imported_successfully"))

        def cancel(e):
            page.pop_dialog()
            page.update()

        import_button = ft.Button(
            content=ft.Text(
                translate("common.import_image"),
                color=theme.DISABLED_TEXT,
                weight=ft.FontWeight.W_500,
            ),
            on_click=confirm,
            disabled=True,
            bgcolor=theme.DISABLED_BUTTON,
            color=theme.DISABLED_TEXT,
        )

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("common.import_label", label=asset['label']),
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        translate("images_images_endscreen.select_a_png_image_to_replace"),
                        color=theme.TEXT,
                    ),
                    ft.Button(
                        content=translate("common.browse"),
                        icon=ft.Icons.FOLDER_OPEN,
                        on_click=browse_image,
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                    selected_file,
                ],
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=cancel,
                    style=ft.ButtonStyle(
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ),
                import_button,
            ],
        )

        page.show_dialog(dialog)

    
    def preview_endscreen(asset):
        # create a temporary composite without changing project files

        image_path = asset["path"]

        backgrounds_folder = (
            project_path
            / "SPOILERS"
            / "Image Bases (NOT USED INGAME)"
        )

        background_names = [asset["background"]]

        # Money and Slacker have an additional "full" background
        if asset["filename"] in ("money.png", "slacker.png"):
            full_background = asset["background"].replace(
                ".png",
                "Full.png",
            )

            full_path = backgrounds_folder / full_background

            if full_path.is_file():
                background_names.append(full_background)

        if not image_path.is_file():
            show_error(translate("images_images_endscreen.the_end_screen_image_does_not"))
            return

        background_index = 0

        def render_preview():
            background_path = (
                backgrounds_folder / background_names[background_index]
            )

            if not background_path.is_file():
                raise FileNotFoundError(
                    translate("images_images_endscreen.background_image_not_found_value", value=background_names[background_index])
                )

            with Image.open(background_path) as background_file:
                background = background_file.convert("RGBA")

            with Image.open(image_path) as overlay_file:
                overlay = overlay_file.convert("RGBA")

            if background.size != overlay.size:
                raise ValueError(
                    translate("images_images_endscreen.the_end_screen_and_its_background", width=background.width, height=background.height, width_2=overlay.width, height_2=overlay.height)
                )

            background.alpha_composite(overlay)

            buffer = io.BytesIO()
            background.save(buffer, format="PNG")

            return base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")

        try:
            preview_base64 = render_preview()

        except Exception as exc:
            show_error(str(exc))
            return

        preview_image = ft.Image(
            src=f"data:image/png;base64,{preview_base64}",
            fit=ft.BoxFit.CONTAIN,
            width=850,
            height=478,
        )

        def change_background(direction):
            nonlocal background_index

            background_index = (
                background_index + direction
            ) % len(background_names)

            try:
                preview_base64 = render_preview()

                preview_image.src = (
                    f"data:image/png;base64,{preview_base64}"
                )

                page.update()

            except Exception as exc:
                show_error(str(exc))

        preview_controls = [
            preview_image,
        ]

        # only show arrows when multiple backgrounds are available
        if len(background_names) > 1:
            preview_controls.append(
                ft.Container(
                    width=850,
                    height=478,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.CHEVRON_LEFT,
                                icon_size=36,
                                icon_color=theme.TEXT,
                                bgcolor=theme.PANEL,
                                on_click=lambda e: change_background(-1),
                                tooltip=translate("images_images_endscreen.previous_background"),
                            ),

                            ft.IconButton(
                                icon=ft.Icons.CHEVRON_RIGHT,
                                icon_size=36,
                                icon_color=theme.TEXT,
                                bgcolor=theme.PANEL,
                                on_click=lambda e: change_background(1),
                                tooltip=translate("images_images_endscreen.next_background"),
                            ),
                        ],
                    ),
                )
            )

        def close_preview(e):
            page.pop_dialog()
            page.update()

        dialog = ft.AlertDialog(
            bgcolor=theme.BACKGROUND,
            modal=True,
            title=ft.Text(
                translate("common.label_preview", label=asset['label']),
                color=theme.TEXT,
            ),
            content=ft.Container(
                width=850,
                content=ft.Stack(
                    controls=preview_controls,
                    width=850,
                    height=478,
                ),
            ),
            actions=[
                ft.TextButton(
                    translate("common.close"),
                    on_click=close_preview,
                    style=ft.ButtonStyle(
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ),
            ],
        )

        page.show_dialog(dialog)


    def restore_previous_asset(asset):
        try:
            restore_previous_endscreen(
                project_path,
                asset["filename"],
            )

            refresh()
            notify(translate("images_images_endscreen.previous_end_screen_restored_successfully"))

        except Exception as exc:
            show_error(str(exc))

    def restore_asset(asset):
        def cancel(e):
            page.pop_dialog()
            page.update()

        def confirm(e):
            try:
                restore_default_endscreen(
                    project_path,
                    asset["filename"],
                    TEMPLATE_PATH,
                )

            except Exception as exc:
                page.pop_dialog()
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify(translate("images_images_endscreen.default_end_screen_restored_successfully"))

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("images_images_endscreen.restore_default_end_screen"),
                color=theme.TEXT,
            ),
            content=ft.Text(
                translate("common.this_will_replace_label_with_the", label=asset['label']),
                color=theme.TEXT,
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=cancel,
                    style=ft.ButtonStyle(
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ),
                ft.Button(
                    content=translate("common.restore_default"),
                    bgcolor=theme.DANGER,
                    color=theme.DANGER_TEXT,
                    on_click=confirm,
                ),
            ],
        )

        page.show_dialog(dialog)

    def create_asset_card(asset):
        exists = asset["exists"]

        previous_backup = get_endscreen_backup(
            project_path,
            asset["filename"],
        )

        has_backup = previous_backup is not None

        if exists:
            preview = get_image(
                asset["path"],
                150,
                150,
            )
        else:
            preview = ft.Icon(
                ft.Icons.IMAGE_NOT_SUPPORTED,
                size=55,
                color=theme.MUTED,
            )

        return ft.Container(
            bgcolor=theme.PANEL,
            border_radius=12,
            padding=16,
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Container(
                        height=165,
                        alignment=ft.Alignment(0, 0),
                        bgcolor=theme.BACKGROUND,
                        border_radius=8,
                        content=preview,
                    ),

                    ft.Text(
                        asset["label"],
                        size=17,
                        weight=ft.FontWeight.BOLD,
                        color=theme.TEXT,
                    ),

                    ft.Text(
                        translate("common.available") if exists else translate("common.missing"),
                        color=theme.AVAILABLE if exists else theme.MISSING,
                        size=12,
                    ),

                    ft.Text(
                        translate("images_images_endscreen.resolution_640_x_360px"),
                        color=theme.MUTED,
                        size=12,
                    ),

                    ft.Text(
                        translate("common.background_background", background=asset['background']),
                        color=theme.MUTED,
                        size=11,
                    ),

                    ft.Column(
                        spacing=8,
                        controls=[
                            ft.Button(
                                content=translate("common.preview"),
                                on_click=lambda e, a=asset:
                                    preview_endscreen(a),
                                disabled=not exists,
                                bgcolor=theme.BUTTON if exists else theme.DISABLED_BUTTON,
                                color=theme.TEXT if exists else theme.DISABLED_TEXT,
                                width=float("inf"),
                            ),

                            ft.Button(
                                content=translate("common.import_image"),
                                on_click=lambda e, a=asset:
                                    open_import_dialog(a),
                                bgcolor=theme.BUTTON,
                                color=theme.TEXT,
                                width=float("inf"),
                            ),

                            ft.Button(
                                content=ft.Text(
                                    translate("common.restore_previous"),
                                    color=theme.TEXT if has_backup else theme.DISABLED_TEXT,
                                    weight=ft.FontWeight.W_500,
                                ),
                                on_click=lambda e, a=asset:
                                    restore_previous_asset(a),
                                disabled=not has_backup,
                                bgcolor=theme.BUTTON if has_backup else theme.DISABLED_BUTTON,
                                color=theme.TEXT if has_backup else theme.DISABLED_TEXT,
                                width=float("inf"),
                            ),

                            ft.Button(
                                content=translate("common.restore_default"),
                                on_click=lambda e, a=asset:
                                    restore_asset(a),
                                bgcolor=theme.DANGER,
                                color=theme.DANGER_TEXT,
                                width=float("inf"),
                            ),
                        ],
                    ),
                ],
            ),
        )

    grid = ft.GridView(
        expand=True,
        runs_count=3,
        max_extent=350,
        child_aspect_ratio=0.62,
        spacing=16,
        run_spacing=16,
    )

    for asset in get_endscreen_assets(project_path):
        grid.controls.append(
            create_asset_card(asset)
        )

    page.add(
        ft.Column(
            expand=True,
            spacing=20,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        title(translate("common.end_screens"), 30),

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
                                    translate("common.back_to_images"),
                                    back_to_images,
                                ),
                            ],
                        ),
                    ],
                ),

                ft.Text(
                    translate("common.manage_your_guard_s_ending_images"),
                    color=theme.MUTED,
                    size=14,
                ),

                ft.Divider(color=theme.BUTTON),

                grid,
            ],
        )
    )

    page.update()