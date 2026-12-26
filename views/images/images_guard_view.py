from pathlib import Path
import flet as ft

from components.common import (
    action_button,
    get_image,
    title,
)

from core.asset_manager import (
    get_image_assets,
    import_image,
    restore_default,
    restore_previous,
)

from core.project_manager import TEMPLATE_PATH
from core.backup_manager import get_asset_backup
from core.localization_manager import translate
import theme

def show_guard_images(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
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
        # rebuild the editor after an asset operation
        show_guard_images(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=show_documentation,
            show_playlist=show_playlist,
        )


    def show_error(message):
        notify(message, error=True)


    def open_import_dialog(definition):
        # open the native PNG import dialog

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
                    dialog_title=translate("common.select_label", label=definition.label),
                    allow_multiple=False,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png"],
                )

                # keep the previous selection if browsing is cancelled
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
                import_image(
                    project_path,
                    definition.filename,
                    selected_path,
                )

            except Exception as exc:
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify(translate("images_images_guard.image_imported_successfully"))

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
                translate("common.import_label", label=definition.label),
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        translate("images_images_guard.select_a_png_image_to_replace"),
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

    
    def restore_previous_asset(definition):
        # restore the previous image version

        try:
            restore_previous(
                project_path,
                definition.filename,
            )

            refresh()
            notify(translate("images_images_guard.previous_image_restored_successfully"))

        except Exception as exc:
            show_error(str(exc))

    def restore_asset(definition):
        # ask for confirmation before restoring the template image

        def cancel(e):
            page.pop_dialog()
            page.update()

        def confirm(e):
            try:
                restore_default(
                    project_path,
                    definition.filename,
                    TEMPLATE_PATH,
                )

            except Exception as exc:
                page.pop_dialog()
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify(translate("images_images_guard.default_image_restored_successfully"))

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("images_images_guard.restore_default_image"),
                color=theme.TEXT,
            ),
            content=ft.Text(
                translate("common.this_will_replace_label_with_the", label=definition.label),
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
        # build a card for an individual image asset

        definition = asset["definition"]
        exists = asset["exists"]
        previous_backup = get_asset_backup(
            project_path,
            definition.filename,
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

        if definition.width is None:
            resolution = translate("images_images_guard.any_resolution")
        else:
            resolution = (
                translate("images_images_guard.width_x_height_px", width=definition.width, height=definition.height)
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
                        definition.label,
                        size=17,
                        weight=ft.FontWeight.BOLD,
                        color=theme.TEXT,
                    ),

                    ft.Text(
                        translate("images_images_guard.required")
                        if definition.required
                        else translate("common.optional"),
                        color=theme.ACCENT
                        if definition.required
                        else theme.MUTED,
                        size=12,
                    ),

                    ft.Text(
                        translate("common.available") if exists else translate("common.missing"),
                        color=theme.AVAILABLE if exists else theme.MISSING,
                        size=12,
                    ),

                    ft.Text(
                        resolution,
                        color=theme.MUTED,
                        size=12,
                    ),

                    
                    ft.Column(
                        spacing=8,
                        controls=[
                            ft.Button(
                                content=translate("common.import_image"),
                                on_click=lambda e, d=definition:
                                    open_import_dialog(d),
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
                                on_click=lambda e, d=definition:
                                    restore_previous_asset(d),
                                disabled=not has_backup,
                                bgcolor=theme.BUTTON if has_backup else theme.DISABLED_BUTTON,
                                color=theme.TEXT if has_backup else theme.DISABLED_TEXT,
                                width=float("inf"),
                            ),

                            ft.Button(
                                content=translate("common.restore_default"),
                                on_click=lambda e, d=definition:
                                    restore_asset(d),
                                bgcolor=theme.DANGER,
                                color=theme.DANGER_TEXT,
                                width=float("inf"),
                            ),
                        ],
                    ),
                ],
            ),
        )

    # build the asset grid
    grid = ft.GridView(
        expand=True,
        runs_count=3,
        max_extent=350,
        child_aspect_ratio=0.62,
        spacing=16,
        run_spacing=16,
    )

    for asset in get_image_assets(project_path):
        grid.controls.append(
            create_asset_card(asset)
        )

    # render the editor
    page.add(
        ft.Column(
            expand=True,
            spacing=20,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        title(translate("images_images_guard.guard_images"), 30),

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
                    translate("common.manage_your_guard_s_visual_assets"),
                    color=theme.MUTED,
                    size=14,
                ),

                ft.Divider(color=theme.BUTTON),

                grid,
            ],
        )
    )


def show_images(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
    from views.images_view import show_images as render_images

    render_images(
        page=page,
        project_path=project_path,
        open_project=open_project,
        notify=notify,
        show_documentation=show_documentation,
        show_playlist=show_playlist,
    )