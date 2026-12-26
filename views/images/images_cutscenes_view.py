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
from core.localization_manager import translate
import theme


def show_cutscene_images(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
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
        show_cutscene_images(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=show_documentation,
            show_playlist=show_playlist,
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
            show_error(translate("images_images_cutscenes.the_cutscene_image_does_not_exist"))
            return

        if background_path is None:
            show_error(translate("images_images_cutscenes.this_image_does_not_have_a"))
            return

        is_conversation = asset["filename"] == "conversation.png"
        current_frame = 0

        def render_preview(frame_index=0):
            with Image.open(image_path) as image_file:
                overlay = image_file.convert("RGBA")

            if not background_path.is_file():
                raise FileNotFoundError(
                    translate("images_images_cutscenes.background_image_not_found_name", name=background_path.name)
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
                        translate("images_images_cutscenes.conversation_preview_has_an_unexpected_resolution", 
                                width=background.width, 
                                height=background.height, 
                                width_2=overlay.width, 
                                height_2=overlay.height
                            )
                    )

                background.alpha_composite(overlay)

            elif filename == "gameover.png":
                if background.size != (640, 360):
                    raise ValueError(
                        translate("images_images_cutscenes.game_over_background_must_be_640", 
                                width=background.width, 
                                height=background.height
                            )
                    )

                if overlay.size != (240, 232):
                    raise ValueError(
                        translate("images_images_cutscenes.game_over_image_must_be_240", width=overlay.width, height=overlay.height)
                    )

                background.alpha_composite(
                    overlay,
                    dest=(48, 128),
                )

            else:
                if background.size != overlay.size:
                    raise ValueError(
                        translate("images_images_cutscenes.the_cutscene_image_and_its_background", 
                                width=background.width, 
                                height=background.height, 
                                width_2=overlay.width, 
                                height_2=overlay.height
                            )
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
                tooltip=translate("images_images_cutscenes.previous_pose"),
                on_click=lambda e: change_frame(-1),
            )

            right_button = ft.IconButton(
                icon=ft.Icons.CHEVRON_RIGHT,
                icon_size=36,
                icon_color=theme.TEXT,
                bgcolor=theme.PANEL,
                tooltip=translate("images_images_cutscenes.next_pose"),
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
            bgcolor=theme.BACKGROUND,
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


    def open_import_dialog(asset):
        selected_path = None
        file_picker = ft.FilePicker()

        selected_file = ft.Text(
            translate("common.no_image_selected"),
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

                update_import_button(True)

            except Exception as exc:
                show_error(str(exc))

        def confirm(e):
            if selected_path is None:
                show_error(translate("common.please_select_a_png_image_first"))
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
            notify(translate("images_images_cutscenes.cutscene_imported_successfully"))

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
                        translate("images_images_cutscenes.select_a_png_image_to_replace", width=asset['width'], height=asset['height']),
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

    def restore_previous_asset(asset):
        try:
            restore_previous_cutscene(
                project_path,
                asset["filename"],
            )

            refresh()
            notify(translate("images_images_cutscenes.previous_cutscene_restored_successfully"))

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
            notify(translate("images_images_cutscenes.default_cutscene_restored_successfully"))

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("images_images_cutscenes.restore_default_cutscene"),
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

    def open_add_extra_dialog(extra_type):
        selected_path = None
        file_picker = ft.FilePicker()

        label = (
            translate("images_images_cutscenes.extra_michael")
            if extra_type == "extramichael"
            else translate("images_images_cutscenes.extra_vanny")
        )

        selected_file = ft.Text(
            translate("common.no_image_selected"),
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
                    dialog_title=translate("common.select_label", label=label),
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

                update_add_button(True)

            except Exception as exc:
                show_error(str(exc))

        def confirm(e):
            if selected_path is None:
                show_error(translate("common.please_select_a_png_image_first"))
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
            notify(translate("images_images_cutscenes.label_added_successfully", label=label))

        def cancel(e):
            page.pop_dialog()
            page.update()

        add_button = ft.Button(
            content=ft.Text(
                translate("images_images_cutscenes.add_image"),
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
                translate("images_images_cutscenes.add_label", label=label),
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        translate("images_images_cutscenes.select_a_png_image_to_add"),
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
                add_button,
            ],
        )

        page.show_dialog(dialog)

    def open_import_extra_dialog(asset):
        selected_path = None
        file_picker = ft.FilePicker()

        selected_file = ft.Text(
            translate("common.no_image_selected"),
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
                    dialog_title=translate("images_images_cutscenes.replace_label", label=asset['label']),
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
                    translate("common.selected_name_selected_path", 
                            name=file.name, 
                            selected_path=selected_path
                        )
                )

                update_import_button(True)

            except Exception as exc:
                show_error(str(exc))

        def confirm(e):
            if selected_path is None:
                show_error(translate("common.please_select_a_png_image_first"))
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
            notify(translate("images_images_cutscenes.extra_replaced_successfully"))

        def cancel(e):
            page.pop_dialog()
            page.update()

        import_button = ft.Button(
            content=ft.Text(
                translate("images_images_cutscenes.replace_image"),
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
                translate("images_images_cutscenes.replace_label", label=asset['label']),
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=15,
                controls=[
                    ft.Text(
                        translate("images_images_cutscenes.select_a_new_png_image_required"),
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

    def restore_previous_extra(asset):
        try:
            restore_previous_extra_cutscene(
                project_path,
                asset["filename"],
            )

            refresh()
            notify(translate("images_images_cutscenes.previous_extra_restored_successfully"))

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
            notify(translate("images_images_cutscenes.extra_removed_successfully"))

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("images_images_cutscenes.remove_extra"),
                color=theme.TEXT,
            ),
            content=ft.Text(
                translate("images_images_cutscenes.are_you_sure_you_want_to", filename=asset['filename']),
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
                    content=translate("images_images_cutscenes.remove_image"),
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
            translate("common.background_background", background=asset['background'])
            if asset["background"]
            else translate("images_images_cutscenes.no_background")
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
                        translate("common.available") if exists else translate("common.missing"),
                        color=theme.AVAILABLE if exists else theme.MISSING,
                        size=12,
                    ),

                    ft.Text(
                        translate("images_images_cutscenes.resolution_width_x_height_px", 
                                width=asset['width'], 
                                height=asset['height']
                            ),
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
                                            content=translate("common.preview"),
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
                                    content=translate("common.import_image"),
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
                                        translate("common.restore_previous"),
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
                                    content=translate("common.restore_default"),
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
                        translate("images_images_cutscenes.resolution_640_x_256px"),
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
                                    content=translate("images_images_cutscenes.replace_image"),
                                    on_click=lambda e, a=asset:
                                        open_import_extra_dialog(a),
                                    bgcolor=theme.BUTTON,
                                    color=theme.TEXT,
                                    width=250,
                                ),

                                ft.Button(
                                    content=ft.Text(
                                        translate("common.restore_previous"),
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
                                    content=translate("images_images_cutscenes.remove_image"),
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
                        translate("images_images_cutscenes.extra"),
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=theme.TEXT,
                    ),
                ],
            ),

            ft.Text(
                translate("images_images_cutscenes.manage_custom_michael_and_vanny_images"),
                color=theme.MUTED,
                size=14,
            ),

            ft.Row(
                spacing=10,
                wrap=True,
                controls=[
                    ft.Button(
                        content=translate("images_images_cutscenes.add_extra_michael"),
                        icon=ft.Icons.ADD,
                        on_click=lambda e:
                            open_add_extra_dialog("extramichael"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),

                    ft.Button(
                        content=translate("images_images_cutscenes.add_extra_vanny"),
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
                            translate("images_images_cutscenes.no_extra_images_yet"),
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
                        title(translate("common.cutscenes"), 30),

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
                    translate("common.manage_your_guard_s_cutscene_images"),
                    color=theme.MUTED,
                    size=14,
                ),

                ft.Divider(color=theme.BUTTON),

                ft.Text(
                    translate("common.cutscenes"),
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