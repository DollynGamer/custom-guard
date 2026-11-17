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
import theme

def show_guard_images(page: ft.Page, project_path, open_project, notify, show_documentation=None):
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
        )


    def refresh():
        # rebuild the editor after an asset operation
        show_guard_images(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=show_documentation,
        )


    def show_error(message):
        notify(message, error=True)


    def open_import_dialog(definition):
        # open the native PNG import dialog

        selected_path = None
        file_picker = ft.FilePicker()

        selected_file = ft.Text(
            "No image selected.",
            color=theme.MUTED,
            size=13,
            selectable=True,
        )

        async def browse_image(e):
            nonlocal selected_path

            try:
                files = await file_picker.pick_files(
                    dialog_title=f"Select {definition.label}",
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
                        "The selected file has no local path. "
                        "Please use the desktop application."
                    )
                    return

                selected_path = Path(file.path)

                selected_file.value = (
                    f"Selected: {file.name}\n"
                    f"{selected_path}"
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
                show_error("Please select a PNG image first.")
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
            notify("Image imported successfully.")

        def cancel(e):
            page.pop_dialog()
            page.update()

        import_button = ft.Button(
            content=ft.Text(
                "Import Image",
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
            title=ft.Text(
                f"Import {definition.label}",
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        "Select a PNG image to replace "
                        "the current asset.",
                        color=theme.TEXT,
                    ),

                    ft.Button(
                        content="Browse...",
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
                    "Cancel",
                    on_click=cancel,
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
            notify("Previous image restored successfully.")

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
            notify("Default image restored successfully.")

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Restore Default Image?",
                color=theme.TEXT,
            ),
            content=ft.Text(
                f"This will replace {definition.label} with "
                "the original template image.\n\n"
                "The current image will be preserved as "
                "the previous version when possible.",
                color=theme.TEXT,
            ),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=cancel,
                ),
                ft.Button(
                    content="Restore Default",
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
            resolution = "Any resolution"
        else:
            resolution = (
                f"{definition.width} x {definition.height}px"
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
                        "Required"
                        if definition.required
                        else "Optional",
                        color=theme.ACCENT
                        if definition.required
                        else theme.MUTED,
                        size=12,
                    ),

                    ft.Text(
                        "Available" if exists else "Missing",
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
                                content="Import Image",
                                on_click=lambda e, d=definition:
                                    open_import_dialog(d),
                                bgcolor=theme.BUTTON,
                                color=theme.TEXT,
                                width=float("inf"),
                            ),

                            ft.Button(
                                content=ft.Text(
                                    "Restore Previous",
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
                                content="Restore Default",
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
                        title("Guard Images", 30),

                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.MENU_BOOK,
                                    tooltip="Documentation",
                                    icon_color=theme.ACCENT,
                                    on_click=lambda e: (
                                        show_documentation()
                                        if show_documentation else None
                                    ),
                                ),

                                action_button(
                                    "Back to Images",
                                    back_to_images,
                                ),
                            ],
                        ),
                    ],
                ),

                ft.Text(
                    "Manage your guard's visual assets.",
                    color=theme.MUTED,
                    size=14,
                ),

                ft.Divider(color=theme.BUTTON),

                grid,
            ],
        )
    )


def show_images(page: ft.Page, project_path, open_project, notify, show_documentation=None):
    from views.images_view import show_images as render_images

    render_images(
        page=page,
        project_path=project_path,
        open_project=open_project,
        notify=notify,
        show_documentation=show_documentation,
    )