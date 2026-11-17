import base64
import io
import flet as ft

from pathlib import Path
from PIL import Image

from components.common import action_button, get_image, title
from core.cutscene_manager import (
    get_cutscene_assets,
    get_cutscene_backup,
    import_cutscene,
    restore_default_cutscene,
    restore_previous_cutscene,
    get_extra_cutscene_assets,
    get_extra_cutscene_backup,
    add_extra_cutscene,
    import_extra_cutscene,
    restore_previous_extra_cutscene,
    remove_extra_cutscene,
)
from core.project_manager import TEMPLATE_PATH
import theme


def show_cutscene_images(page: ft.Page, project_path, open_project, notify, show_documentation=None):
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
        show_cutscene_images(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=show_documentation,
        )

    def show_error(message):
        notify(message, error=True)

    def get_background_path(asset):
        if not asset.get("background"):
            return None

        return (
            project_path
            / "SPOILERS"
            / "Image Bases (NOT USED INGAME)"
            / asset["background"]
        )

    
    def preview_cutscene(asset):
        image_path = asset["path"]
        background_path = get_background_path(asset)

        if not image_path.is_file():
            show_error("The Cutscene image does not exist.")
            return

        if background_path is None:
            show_error("This image does not have a preview background.")
            return

        is_conversation = asset["filename"] == "conversation.png"
        current_frame = 0

        def render_preview(frame_index=0):
            with Image.open(image_path) as image_file:
                overlay = image_file.convert("RGBA")

            if not background_path.is_file():
                raise FileNotFoundError(
                    f"Background image not found: {background_path.name}"
                )

            with Image.open(background_path) as background_file:
                background = background_file.convert("RGBA")

            filename = asset["filename"]

            if filename == "conversation.png":
                left = frame_index * 400
                overlay = overlay.crop(
                    (left, 0, left + 400, 232)
                )

                if background.size != overlay.size:
                    raise ValueError(
                        "Conversation preview has an unexpected resolution.\n\n"
                        f"Background: {background.width} x {background.height}\n"
                        f"Frame: {overlay.width} x {overlay.height}"
                    )

                background.alpha_composite(overlay)

            elif filename == "gameover.png":
                if background.size != (640, 360):
                    raise ValueError(
                        "Game Over background must be 640 x 360px.\n\n"
                        f"Got: {background.width} x {background.height}"
                    )

                if overlay.size != (240, 232):
                    raise ValueError(
                        "Game Over image must be 240 x 232px.\n\n"
                        f"Got: {overlay.width} x {overlay.height}"
                    )

                background.alpha_composite(
                    overlay,
                    dest=(48, 128),
                )

            else:
                if background.size != overlay.size:
                    raise ValueError(
                        "The Cutscene image and its background have "
                        "different resolutions.\n\n"
                        f"Background: {background.width} x {background.height}\n"
                        f"Cutscene: {overlay.width} x {overlay.height}"
                    )

                background.alpha_composite(overlay)

            buffer = io.BytesIO()
            background.save(buffer, format="PNG")

            return base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")

        try:
            preview_base64 = render_preview(current_frame)

        except Exception as exc:
            show_error(str(exc))
            return

        
        
        preview_image = ft.Image(
            src=f"data:image/png;base64,{preview_base64}",
            fit=ft.BoxFit.CONTAIN,
            width=850,
            height=478,
        )

        left_button = None
        right_button = None

        if is_conversation:
            left_button = ft.IconButton(
                icon=ft.Icons.CHEVRON_LEFT,
                icon_size=36,
                icon_color=theme.TEXT,
                bgcolor=theme.PANEL,
                tooltip="Previous pose",
                on_click=lambda e: change_frame(-1),
            )

            right_button = ft.IconButton(
                icon=ft.Icons.CHEVRON_RIGHT,
                icon_size=36,
                icon_color=theme.TEXT,
                bgcolor=theme.PANEL,
                tooltip="Next pose",
                on_click=lambda e: change_frame(1),
            )

        def change_frame(direction):
            nonlocal current_frame

            new_frame = (current_frame + direction) % 2

            try:
                preview_base64 = render_preview(new_frame)

                preview_image.src = (
                    f"data:image/png;base64,{preview_base64}"
                )

                current_frame = new_frame

                page.update()

            except Exception as exc:
                show_error(str(exc))

        if is_conversation:
            left_button.on_click = lambda e: change_frame(-1)
            right_button.on_click = lambda e: change_frame(1)

        preview_controls = [
            preview_image,
        ]

        if is_conversation:
            preview_controls.append(
                ft.Container(
                    width=850,
                    height=478,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            left_button,
                            right_button,
                        ],
                    ),
                )
            )

        def close_preview(e):
            page.pop_dialog()
            page.update()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                f"{asset['label']} - Preview",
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
                    "Close",
                    on_click=close_preview,
                ),
            ],
        )

        page.show_dialog(dialog)


    def open_import_dialog(asset):
        selected_path = None
        file_picker = ft.FilePicker()

        selected_file = ft.Text(
            "No image selected.",
            color=theme.MUTED,
            size=13,
            selectable=True,
        )

        def update_import_button(enabled):
            import_button.disabled = not enabled
            import_button.bgcolor = (
                theme.BUTTON if enabled else theme.DISABLED_BUTTON
            )
            import_button.color = (
                theme.TEXT if enabled else theme.DISABLED_TEXT
            )

            if isinstance(import_button.content, ft.Text):
                import_button.content.color = (
                    theme.TEXT if enabled else theme.DISABLED_TEXT
                )

            page.update()

        async def browse_image(e):
            nonlocal selected_path

            try:
                files = await file_picker.pick_files(
                    dialog_title=f"Select {asset['label']}",
                    allow_multiple=False,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png"],
                )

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

                update_import_button(True)

            except Exception as exc:
                show_error(str(exc))

        def confirm(e):
            if selected_path is None:
                show_error("Please select a PNG image first.")
                return

            try:
                import_cutscene(
                    project_path,
                    asset["filename"],
                    selected_path,
                )

            except Exception as exc:
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify("Cutscene imported successfully.")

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
                f"Import {asset['label']}",
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        f"Select a PNG image to replace "
                        f"the current image.\n\n"
                        f"Required resolution: "
                        f"{asset['width']} x {asset['height']}px.",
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

    def restore_previous_asset(asset):
        try:
            restore_previous_cutscene(
                project_path,
                asset["filename"],
            )

            refresh()
            notify("Previous Cutscene restored successfully.")

        except Exception as exc:
            show_error(str(exc))

    def restore_asset(asset):
        def cancel(e):
            page.pop_dialog()
            page.update()

        def confirm(e):
            try:
                restore_default_cutscene(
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
            notify("Default Cutscene restored successfully.")

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Restore Default Cutscene?",
                color=theme.TEXT,
            ),
            content=ft.Text(
                f"This will replace {asset['label']} with "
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

    def open_add_extra_dialog(extra_type):
        selected_path = None
        file_picker = ft.FilePicker()

        label = (
            "Extra Michael"
            if extra_type == "extramichael"
            else "Extra Vanny"
        )

        selected_file = ft.Text(
            "No image selected.",
            color=theme.MUTED,
            size=13,
            selectable=True,
        )

        def update_add_button(enabled):
            add_button.disabled = not enabled
            add_button.bgcolor = (
                theme.BUTTON if enabled else theme.DISABLED_BUTTON
            )
            add_button.color = (
                theme.TEXT if enabled else theme.DISABLED_TEXT
            )

            if isinstance(add_button.content, ft.Text):
                add_button.content.color = (
                    theme.TEXT if enabled else theme.DISABLED_TEXT
                )

            page.update()

        async def browse_image(e):
            nonlocal selected_path

            try:
                files = await file_picker.pick_files(
                    dialog_title=f"Select {label}",
                    allow_multiple=False,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png"],
                )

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

                update_add_button(True)

            except Exception as exc:
                show_error(str(exc))

        def confirm(e):
            if selected_path is None:
                show_error("Please select a PNG image first.")
                return

            try:
                add_extra_cutscene(
                    project_path,
                    extra_type,
                    selected_path,
                )

            except Exception as exc:
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify(f"{label} added successfully.")

        def cancel(e):
            page.pop_dialog()
            page.update()

        add_button = ft.Button(
            content=ft.Text(
                "Add Image",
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
                f"Add {label}",
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        "Select a PNG image to add to your project.\n\n"
                        "Required resolution: 640 x 256px.",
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
                add_button,
            ],
        )

        page.show_dialog(dialog)

    def open_import_extra_dialog(asset):
        selected_path = None
        file_picker = ft.FilePicker()

        selected_file = ft.Text(
            "No image selected.",
            color=theme.MUTED,
            size=13,
            selectable=True,
        )

        def update_import_button(enabled):
            import_button.disabled = not enabled
            import_button.bgcolor = (
                theme.BUTTON if enabled else theme.DISABLED_BUTTON
            )
            import_button.color = (
                theme.TEXT if enabled else theme.DISABLED_TEXT
            )

            if isinstance(import_button.content, ft.Text):
                import_button.content.color = (
                    theme.TEXT if enabled else theme.DISABLED_TEXT
                )

            page.update()

        async def browse_image(e):
            nonlocal selected_path

            try:
                files = await file_picker.pick_files(
                    dialog_title=f"Replace {asset['label']}",
                    allow_multiple=False,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png"],
                )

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

                update_import_button(True)

            except Exception as exc:
                show_error(str(exc))

        def confirm(e):
            if selected_path is None:
                show_error("Please select a PNG image first.")
                return

            try:
                import_extra_cutscene(
                    project_path,
                    asset["filename"],
                    selected_path,
                )

            except Exception as exc:
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify("Extra replaced successfully.")

        def cancel(e):
            page.pop_dialog()
            page.update()

        import_button = ft.Button(
            content=ft.Text(
                "Replace Image",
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
                f"Replace {asset['label']}",
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        "Select a new PNG image.\n\n"
                        "Required resolution: 640 x 256px.\n"
                        "The current image will be saved as "
                        "the previous version.",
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

    def restore_previous_extra(asset):
        try:
            restore_previous_extra_cutscene(
                project_path,
                asset["filename"],
            )

            refresh()
            notify("Previous Extra restored successfully.")

        except Exception as exc:
            show_error(str(exc))

    def remove_extra(asset):
        def cancel(e):
            page.pop_dialog()
            page.update()

        def confirm(e):
            try:
                remove_extra_cutscene(
                    project_path,
                    asset["filename"],
                )

            except Exception as exc:
                page.pop_dialog()
                show_error(str(exc))
                return

            page.pop_dialog()
            refresh()
            notify("Extra removed successfully.")

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Remove Extra?",
                color=theme.TEXT,
            ),
            content=ft.Text(
                f"Are you sure you want to remove "
                f"{asset['filename']}?\n\n"
                "This will permanently remove the image "
                "and its previous-version backup.",
                color=theme.TEXT,
            ),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=cancel,
                ),
                ft.Button(
                    content="Remove Image",
                    bgcolor=theme.DANGER,
                    color=theme.DANGER_TEXT,
                    on_click=confirm,
                ),
            ],
        )

        page.show_dialog(dialog)

    def create_cutscene_card(asset):
        exists = asset["exists"]

        previous_backup = get_cutscene_backup(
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

        background_text = (
            f"Background: {asset['background']}"
            if asset["background"]
            else "No background"
        )

        return ft.Container(
            bgcolor=theme.PANEL,
            border_radius=12,
            padding=16,
            content=ft.Column(
                expand=True,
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
                        "Available" if exists else "Missing",
                        color=theme.AVAILABLE if exists else theme.MISSING,
                        size=12,
                    ),

                    ft.Text(
                        f"Resolution: {asset['width']} x "
                        f"{asset['height']}px",
                        color=theme.MUTED,
                        size=12,
                    ),

                    ft.Text(
                        background_text,
                        color=theme.MUTED,
                        size=11,
                    ),

                    ft.Container(
                        expand=asset["filename"] in ("endphoto.png", "heldfiles.png"),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Column(
                            tight=True,
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                *(
                                    [
                                        ft.Button(
                                            content="Preview",
                                            on_click=lambda e, a=asset: preview_cutscene(a),
                                            disabled=not exists,
                                            bgcolor=theme.BUTTON if exists else theme.DISABLED_BUTTON,
                                            color=theme.TEXT if exists else theme.DISABLED_TEXT,
                                            width=float("inf"),
                                        )
                                    ]
                                    if asset["filename"] not in ("endphoto.png", "heldfiles.png")
                                    else []
                                ),

                                ft.Button(
                                    content="Import Image",
                                    on_click=lambda e, a=asset: open_import_dialog(a),
                                    bgcolor=theme.BUTTON,
                                    color=theme.TEXT,
                                    width=(
                                        250
                                        if asset["filename"] in ("endphoto.png", "heldfiles.png")
                                        else float("inf")
                                    ),
                                ),

                                ft.Button(
                                    content=ft.Text(
                                        "Restore Previous",
                                        color=theme.TEXT if has_backup else theme.DISABLED_TEXT,
                                        weight=ft.FontWeight.W_500,
                                    ),
                                    on_click=lambda e, a=asset: restore_previous_asset(a),
                                    disabled=not has_backup,
                                    bgcolor=theme.BUTTON if has_backup else theme.DISABLED_BUTTON,
                                    color=theme.TEXT if has_backup else theme.DISABLED_TEXT,
                                    width=(
                                        250
                                        if asset["filename"] in ("endphoto.png", "heldfiles.png")
                                        else float("inf")
                                    ),
                                ),

                                ft.Button(
                                    content="Restore Default",
                                    on_click=lambda e, a=asset: restore_asset(a),
                                    bgcolor=theme.DANGER,
                                    color=theme.DANGER_TEXT,
                                    width=(
                                        250
                                        if asset["filename"] in ("endphoto.png", "heldfiles.png")
                                        else float("inf")
                                    ),
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )

    
    def create_extra_card(asset):
        previous_backup = get_extra_cutscene_backup(
            project_path,
            asset["filename"],
        )

        has_backup = previous_backup is not None

        preview = get_image(
            asset["path"],
            150,
            150,
        )

        return ft.Container(
            bgcolor=theme.PANEL,
            border_radius=12,
            padding=16,
            content=ft.Column(
                expand=True,
                spacing=12,
                controls=[
                    # image preview
                    ft.Container(
                        height=165,
                        alignment=ft.Alignment(0, 0),
                        bgcolor=theme.BACKGROUND,
                        border_radius=8,
                        content=preview,
                    ),

                    # filename
                    ft.Text(
                        asset["filename"],
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=theme.TEXT,
                    ),

                    # extra type
                    ft.Text(
                        asset["label"],
                        color=theme.ACCENT,
                        size=12,
                    ),

                    # resolution
                    ft.Text(
                        "Resolution: 640 x 256px",
                        color=theme.MUTED,
                        size=12,
                    ),

                    # centered buttons
                    ft.Container(
                        expand=True,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Column(
                            tight=True,
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Button(
                                    content="Replace Image",
                                    on_click=lambda e, a=asset:
                                        open_import_extra_dialog(a),
                                    bgcolor=theme.BUTTON,
                                    color=theme.TEXT,
                                    width=250,
                                ),

                                ft.Button(
                                    content=ft.Text(
                                        "Restore Previous",
                                        color=(
                                            theme.TEXT if has_backup
                                            else theme.DISABLED_TEXT
                                        ),
                                        weight=ft.FontWeight.W_500,
                                    ),
                                    on_click=lambda e, a=asset:
                                        restore_previous_extra(a),
                                    disabled=not has_backup,
                                    bgcolor=(
                                        theme.BUTTON if has_backup
                                        else theme.DISABLED_BUTTON
                                    ),
                                    color=(
                                        theme.TEXT if has_backup
                                        else theme.DISABLED_TEXT
                                    ),
                                    width=250,
                                ),

                                ft.Button(
                                    content="Remove Image",
                                    on_click=lambda e, a=asset:
                                        remove_extra(a),
                                    bgcolor=theme.DANGER,
                                    color=theme.DANGER_TEXT,
                                    width=250,
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )

    standard_grid = ft.GridView(
        expand=False,
        max_extent=350,
        child_aspect_ratio=0.62,
        spacing=16,
        run_spacing=16,
    )

    for asset in get_cutscene_assets(project_path):
        standard_grid.controls.append(
            create_cutscene_card(asset)
        )

    extra_assets = get_extra_cutscene_assets(project_path)

    extra_grid = ft.GridView(
        expand=False,
        max_extent=350,
        child_aspect_ratio=0.62,
        spacing=16,
        run_spacing=16,
    )

    for asset in extra_assets:
        extra_grid.controls.append(
            create_extra_card(asset)
        )

    extra_section = ft.Column(
        spacing=16,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        "Extra",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=theme.TEXT,
                    ),
                ],
            ),

            ft.Text(
                "Manage custom Michael and Vanny images. "
                "You can add as many as you want.",
                color=theme.MUTED,
                size=14,
            ),

            ft.Row(
                spacing=10,
                wrap=True,
                controls=[
                    ft.Button(
                        content="Add Extra Michael",
                        icon=ft.Icons.ADD,
                        on_click=lambda e:
                            open_add_extra_dialog("extramichael"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),

                    ft.Button(
                        content="Add Extra Vanny",
                        icon=ft.Icons.ADD,
                        on_click=lambda e:
                            open_add_extra_dialog("extravanny"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ],
            ),
        ],
    )

    if extra_assets:
        extra_section.controls.append(extra_grid)
    else:
        extra_section.controls.append(
            ft.Container(
                bgcolor=theme.PANEL,
                border_radius=12,
                padding=24,
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    controls=[
                        ft.Icon(
                            ft.Icons.IMAGE_NOT_SUPPORTED,
                            size=40,
                            color=theme.MUTED,
                        ),
                        ft.Text(
                            "No extra images yet.",
                            color=theme.MUTED,
                            size=14,
                        ),
                    ],
                ),
            )
        )

    page.add(
        ft.Column(
            expand=True,
            spacing=20,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        title("Cutscenes", 30),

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
                    "Manage your guard's cutscene images.",
                    color=theme.MUTED,
                    size=14,
                ),

                ft.Divider(color=theme.BUTTON),

                ft.Text(
                    "Cutscenes",
                    size=22,
                    weight=ft.FontWeight.BOLD,
                    color=theme.TEXT,
                ),

                standard_grid,

                ft.Divider(color=theme.BUTTON),

                extra_section,
            ],
        )
    )

    page.update()