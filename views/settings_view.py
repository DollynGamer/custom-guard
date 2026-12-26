from pathlib import Path
import flet as ft

from components.common import action_button, title
from core.backup_manager import get_backup_summary, clean_backups
from core.export_manager import export_as_folder, export_as_zip, get_custom_readme, save_custom_readme
from core.localization_manager import translate
import theme


def show_settings(page: ft.Page, project_path, open_project, notify, show_documentation=None, show_playlist=None):
    project_path = Path(project_path)

    page.clean()

    
    # read the current backup information
    backup_summary = get_backup_summary(project_path)

    backup_count = backup_summary["count"]
    backup_bytes = backup_summary["total_bytes"]

    def format_size(size):
        # convert a byte count into a readable file size

        units = ("B", "KB", "MB", "GB", "TB")

        value = float(size)

        for unit in units:
            if value < 1024 or unit == units[-1]:
                if unit == "B":
                    return f"{int(value)} {unit}"

                return f"{value:.2f} {unit}"

            value /= 1024

    def refresh():
        # rebuild Project Settings with updated backup information

        show_settings(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=show_documentation,
            show_playlist=show_playlist,
        )

    
    def rename_project(e):
        new_name = project_name_field.value.strip()

        if not new_name:
            notify(translate("settings.please_enter_a_project_name"), error=True)
            return

        if new_name in (".", ".."):
            notify(translate("settings.please_enter_a_valid_project_name"), error=True)
            return

        if any(char in new_name for char in '<>:"/\\|?*'):
            notify(
                translate("settings.the_project_name_contains_invalid_characters"),
                error=True,
            )
            return

        if new_name.endswith((" ", ".")):
            notify(
                translate("settings.the_project_name_cannot_end_with"),
                error=True,
            )
            return

        new_path = project_path.with_name(new_name)

        if new_path == project_path:
            notify(translate("settings.the_project_already_has_this_name"))
            return

        if new_path.exists():
            notify(
                translate("settings.a_folder_with_this_project_name"),
                error=True,
            )
            return

        def cancel(e):
            page.pop_dialog()
            page.update()

        def confirm(e):
            page.pop_dialog()

            try:
                project_path.rename(new_path)

            except Exception as exc:
                notify(str(exc), error=True)
                return

            notify(translate("settings.project_renamed_successfully"))

            # open the project using its new location
            open_project(new_path)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                translate("settings.rename_project"),
                color=theme.TEXT,
            ),
            content=ft.Text(
                translate("settings.are_you_sure_you_want_to"),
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
                    content=translate("settings.rename_project_2"),
                    bgcolor=theme.DANGER,
                    color=theme.DANGER_TEXT,
                    on_click=confirm,
                ),
            ],
        )

        page.show_dialog(dialog)

    def confirm_clean_backups(e):
        # open a confirmation dialog before deleting backups
        # recheck the registry when the button is clicked

        try:
            current_summary = get_backup_summary(project_path)

        except Exception as exc:
            notify(str(exc), error=True)
            return

        count = current_summary["count"]
        total_size = format_size(current_summary["total_bytes"])

        if count == 0:
            refresh()
            notify(translate("settings.no_managed_backups_are_available"))
            return

        def cancel(e):
            page.pop_dialog()
            page.update()

        def confirm(e):
            page.pop_dialog()

            try:
                removed = clean_backups(project_path)

            except Exception as exc:
                refresh()
                notify(str(exc), error=True)
                return

            refresh()

            if removed == count:
                notify(
                    translate("settings.successfully_removed_removed_backup_s", removed=removed)
                )
            else:
                notify(
                    translate("settings.removed_removed_of_count_backup_s", removed=removed, count=count)
                )

        dialog = ft.AlertDialog(
            bgcolor=theme.PANEL,
            modal=True,
            title=ft.Text(
                translate("settings.clean_project_backups"),
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        translate("settings.count_managed_backup_s_will_be", count=count),
                        color=theme.TEXT,
                    ),
                    ft.Text(
                        translate("settings.total_size_total_size", total_size=total_size),
                        color=theme.MUTED,
                    ),
                    ft.Text(
                        translate("settings.you_will_no_longer_be_able"),
                        color=theme.TEXT,
                    ),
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
                ft.Button(
                    content=translate("settings.clean_backups"),
                    bgcolor=theme.DANGER,
                    color=theme.DANGER_TEXT,
                    on_click=confirm,
                ),
            ],
        )

        page.show_dialog(dialog)


    def settings_section(section_title, description, icon, controls):
        # create a reusable settings section

        return ft.Container(
            bgcolor=theme.PANEL,
            border_radius=12,
            padding=20,
            content=ft.Column(
                spacing=14,
                controls=[
                    ft.Row(
                        spacing=12,
                        controls=[
                            ft.Icon(
                                icon,
                                color=theme.ACCENT,
                                size=24,
                            ),
                            ft.Column(
                                expand=True,
                                spacing=4,
                                controls=[
                                    ft.Text(
                                        section_title,
                                        color=theme.TEXT,
                                        size=18,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.Text(
                                        description,
                                        color=theme.MUTED,
                                        size=13,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Divider(color=theme.BUTTON),
                    *controls,
                ],
            ),
        )

    
    def open_export_dialog(export_format):
        # open the project export dialog

        is_zip = export_format == "zip"

        clean_export_checkbox = ft.Checkbox(
            label=translate("settings.clean_export"),
            value=False,
            active_color=theme.ACCENT,
        )

        remove_extra_sprites_checkbox = ft.Checkbox(
            label=translate("settings.remove_extra_sprites"),
            value=False,
            active_color=theme.ACCENT,
        )

        include_custom_readme_checkbox = ft.Checkbox(
            label=translate("settings.include_custom_readme"),
            value=False,
            active_color=theme.ACCENT,
        )

        remove_voicelines_checkbox = ft.Checkbox(
            label=translate("settings.remove_voicelines"),
            value=False,
            active_color=theme.ACCENT,
        )

        remove_songs_checkbox = ft.Checkbox(
            label=translate("settings.remove_songs"),
            value=False,
            active_color=theme.ACCENT,
        )

        file_picker = ft.FilePicker()

        selected_zip_path = None
        export_completed = False
        zip_existed_before_selection = False

        def cleanup_empty_zip():
            nonlocal selected_zip_path

            if (
                not is_zip
                or export_completed
                or not selected_zip_path
                or zip_existed_before_selection
            ):
                return

            zip_path = Path(selected_zip_path)

            try:
                if zip_path.exists() and zip_path.is_file() and zip_path.stat().st_size == 0:
                    zip_path.unlink()

            except Exception as exc:
                print(f"Could not remove temporary ZIP: {exc}")

            selected_zip_path = None

        default_name = (
            f"{project_path.name}.zip"
            if is_zip
            else f"{project_path.name}_export"
        )

        # folder exports use an existing parent directory
        # ZIP exports use a complete destination file path
        destination_field = ft.TextField(
            label=(
                translate("settings.destination_zip_path")
                if is_zip
                else translate("settings.parent_directory")
            ),
            hint_text=(
                translate("settings.select_where_to_save_the_zip")
                if is_zip
                else translate("settings.select_where_to_create_the_exported")
            ),
            value=(
                ""
                if is_zip
                else str(Path.home() / "Documents")
            ),
            border_color=theme.BORDER,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            expand=True,
            read_only=is_zip,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
        )

        folder_name_field = ft.TextField(
            label=translate("settings.export_folder_name"),
            value=default_name,
            border_color=theme.BORDER,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            visible=not is_zip,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
        )

        async def browse_destination(e):
            nonlocal selected_zip_path, zip_existed_before_selection

            try:
                if is_zip:
                    selected_path = await file_picker.save_file(
                        dialog_title=translate("settings.export_guard_as_zip"),
                        file_name=default_name,
                        file_type=ft.FilePickerFileType.CUSTOM,
                        allowed_extensions=["zip"],
                    )

                else:
                    selected_path = (
                        await file_picker.get_directory_path(
                            dialog_title=translate("settings.select_export_directory"),
                            initial_directory=(
                                destination_field.value or None
                            ),
                        )
                    )

                # cancelling must not change the current selection
                if not selected_path:
                    return

                if is_zip:
                    selected_zip_path = selected_path
                    zip_existed_before_selection = False

                destination_field.value = selected_path

                update_export_button()
                page.update()

            except Exception as exc:
                notify(str(exc), error=True)

        def get_destination():
            # build the final export destination

            selected_path = destination_field.value.strip().strip('"')

            if not selected_path:
                raise ValueError(
                    translate("settings.please_select_an_export_destination")
                )

            if is_zip:
                destination = Path(selected_path)

                if destination.suffix.lower() != ".zip":
                    destination = Path(
                        f"{destination}.zip"
                    )

                return destination

            folder_name = folder_name_field.value.strip()

            if not folder_name:
                raise ValueError(
                    translate("settings.please_enter_an_export_folder_name")
                )

            if folder_name in (".", ".."):
                raise ValueError(
                    translate("settings.please_enter_a_valid_export_folder")
                )

            if (
                "/" in folder_name
                or "\\" in folder_name
                or ":" in folder_name
            ):
                raise ValueError(
                    translate("settings.the_export_folder_name_cannot_contain")
                )

            return Path(selected_path) / folder_name

        def update_export_button(e=None):
            # update the export button visual state

            has_destination = bool(
                destination_field.value.strip()
            )

            has_name = (
                True
                if is_zip
                else bool(folder_name_field.value.strip())
            )

            enabled = has_destination and has_name

            export_button.disabled = not enabled

            export_button.bgcolor = (
                theme.BUTTON if enabled else theme.DISABLED_BUTTON
            )

            export_button.color = (
                theme.TEXT if enabled else theme.DISABLED_TEXT
            )

            export_button.content.color = (
                theme.TEXT if enabled else theme.DISABLED_TEXT
            )

            page.update()

        def cancel(e):
            cleanup_empty_zip()
            page.pop_dialog()
            page.update()

        def confirm(e):
            nonlocal export_completed
            try:
                destination = get_destination()

                if is_zip:
                    exported_path = export_as_zip(
                        project_path,
                        destination,
                        clean=clean_export_checkbox.value,
                        remove_extra_sprites=remove_extra_sprites_checkbox.value,
                        include_custom_readme=include_custom_readme_checkbox.value,
                        remove_voicelines=remove_voicelines_checkbox.value,
                        remove_songs=remove_songs_checkbox.value,
                    ) or destination

                else:
                    exported_path = export_as_folder(
                        project_path,
                        destination,
                        clean=clean_export_checkbox.value,
                        remove_extra_sprites=remove_extra_sprites_checkbox.value,
                        include_custom_readme=include_custom_readme_checkbox.value,
                        remove_voicelines=remove_voicelines_checkbox.value,
                        remove_songs=remove_songs_checkbox.value,
                    )

            except Exception as exc:
                notify(str(exc), error=True)
                return

            export_completed = True

            page.pop_dialog()

            notify(
                translate("settings.project_exported_successfully_exported_path", exported_path=exported_path)
            )

        # update the folder export button when the name changes
        folder_name_field.on_change = update_export_button

        export_button = ft.Button(
            content=ft.Text(
                translate("settings.export"),
                color=(
                    theme.DISABLED_TEXT if is_zip else theme.TEXT
                ),
                weight=ft.FontWeight.W_500,
            ),
            on_click=confirm,
            disabled=is_zip,
            bgcolor=(
                theme.DISABLED_BUTTON if is_zip else theme.BUTTON
            ),
            color=(
                theme.DISABLED_TEXT if is_zip else theme.TEXT
            ),
        )

        destination_field.on_change = update_export_button

        dialog = ft.AlertDialog(
            bgcolor=theme.PANEL,
            modal=True,
            on_dismiss=lambda e: cleanup_empty_zip(),
            title=ft.Text(
                translate("settings.export_as_zip")
                if is_zip
                else translate("settings.export_as_folder"),
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        translate("settings.create_a_clean_copy_of_your"),
                        color=theme.TEXT,
                    ),

                    ft.Row(
                        spacing=10,
                        controls=[
                            destination_field,

                            ft.Button(
                                content=translate("common.browse"),
                                icon=ft.Icons.FOLDER_OPEN,
                                on_click=browse_destination,
                                bgcolor=theme.BUTTON,
                                color=theme.TEXT,
                            ),
                        ],
                    ),

                    folder_name_field,

                    ft.Divider(color=theme.BUTTON),

                    include_custom_readme_checkbox,

                    ft.Text(
                        translate("settings.includes_your_customized_readme_txt_in"),
                        color=theme.MUTED,
                        size=12,
                    ),

                    clean_export_checkbox,

                    ft.Text(
                        translate("settings.removes_internal_editor_documentation_and_unused"),
                        color=theme.MUTED,
                        size=12,
                    ),

                    remove_voicelines_checkbox,

                    ft.Text(
                        translate("settings.removes_the_voicelines_folder_from_the"),
                        color=theme.MUTED,
                        size=12,
                    ),

                    remove_songs_checkbox,

                    ft.Text(
                        translate("settings.removes_the_songs_folder_from_the"),
                        color=theme.MUTED,
                        size=12,
                    ),

                    remove_extra_sprites_checkbox,

                    ft.Text(
                        translate("settings.warning_do_not_enable_this_if"),
                        color=theme.MISSING,
                        size=12,
                    ),

                    ft.Text(
                        translate("settings.an_existing_destination_will_not_be"),
                        color=theme.MUTED,
                        size=12,
                    ),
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

                export_button,
            ],
        )

        page.show_dialog(dialog)

    
    project_name_field = ft.TextField(
        label=translate("settings.project_name"),
        value=project_path.name,
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        cursor_color=theme.ACCENT,
        expand=True,
        label_style=ft.TextStyle(
            color=theme.MUTED,
        ),
    )

    project_section = settings_section(
        translate("settings.project_information"),
        translate("settings.information_about_the_currently_selected_guard"),
        ft.Icons.FOLDER_OUTLINED,
        [
            ft.Row(
                spacing=10,
                controls=[
                    project_name_field,
                    ft.Button(
                        content=translate("settings.rename"),
                        on_click=rename_project,
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ],
            ),

            ft.Text(
                translate("settings.project_location"),
                color=theme.MUTED,
                size=12,
            ),

            ft.Text(
                str(project_path),
                color=theme.TEXT,
                size=13,
                selectable=True,
            ),
        ],
    )

    backup_section = settings_section(
        translate("settings.project_backups"),
        translate("settings.manage_backup_files_created_while_editing"),
        ft.Icons.BACKUP_OUTLINED,
        [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text(
                                translate("settings.managed_backups"),
                                color=theme.MUTED,
                                size=12,
                            ),
                            ft.Text(
                                str(backup_count),
                                color=theme.TEXT,
                                size=22,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                    ),

                    ft.Column(
                        spacing=4,
                        horizontal_alignment=(
                            ft.CrossAxisAlignment.END
                        ),
                        controls=[
                            ft.Text(
                                translate("settings.total_size"),
                                color=theme.MUTED,
                                size=12,
                            ),
                            ft.Text(
                                format_size(backup_bytes),
                                color=theme.TEXT,
                                size=22,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                    ),
                ],
            ),

            ft.Text(
                translate("settings.only_backups_registered_and_verified_by"),
                color=theme.MUTED,
                size=12,
            ),

            ft.Button(
                content=ft.Text(
                    translate("settings.clean_backups"),
                    color=(
                        theme.DANGER_TEXT
                        if backup_count > 0
                        else theme.DISABLED_TEXT
                    ),
                    weight=ft.FontWeight.W_500,
                ),
                on_click=confirm_clean_backups,
                disabled=backup_count == 0,
                bgcolor=(
                    theme.DANGER
                    if backup_count > 0
                    else theme.DISABLED_BUTTON
                ),
                color=(
                    theme.DANGER_TEXT
                    if backup_count > 0
                    else theme.DISABLED_TEXT
                ),
                width=float("inf"),
            ),
        ],
    )



    readme_field = ft.TextField(
        label=translate("settings.readme_content"),
        value=get_custom_readme(project_path),
        multiline=True,
        min_lines=8,
        max_lines=16,
        text_size=14,
        width=float("inf"),
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        cursor_color=theme.ACCENT,
        label_style=ft.TextStyle(
            color=theme.MUTED,
        ),
    )

    original_readme = readme_field.value or ""

    def has_unsaved_changes():
        return (
            project_name_field.value.strip() != project_path.name
            or (readme_field.value or "") != original_readme
        )

    def save_readme(e):
        nonlocal original_readme

        try:
            content = readme_field.value or ""

            save_custom_readme(
                project_path,
                content,
            )

            original_readme = content

            notify(translate("settings.custom_readme_saved_successfully"))

        except Exception as exc:
            notify(str(exc), error=True)


    readme_section = settings_section(
        translate("settings.custom_readme"),
        translate("settings.customize_the_readme_included_with_exported"),
        ft.Icons.DESCRIPTION_OUTLINED,
        [
            ft.Text(
                translate("settings.this_text_will_be_included_as"),
                color=theme.MUTED,
                size=12,
            ),

            readme_field,

            ft.Button(
                content=translate("settings.save_readme"),
                on_click=save_readme,
                bgcolor=theme.BUTTON,
                color=theme.TEXT,
                width=float("inf"),
            ),
        ],
    )

    
    export_section = settings_section(
        translate("settings.export_project"),
        translate("settings.create_a_distributable_copy_of_your"),
        ft.Icons.FILE_UPLOAD_OUTLINED,
        [
            ft.Row(
                wrap=True,
                spacing=12,
                controls=[
                    ft.Button(
                        content=translate("settings.export_as_folder"),
                        on_click=lambda e:
                            open_export_dialog("folder"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                    ft.Button(
                        content=translate("settings.export_as_zip"),
                        on_click=lambda e:
                            open_export_dialog("zip"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ],
            ),

            ft.Text(
                translate("settings.internal_editor_metadata_and_managed_backups"),
                color=theme.MUTED,
                size=12,
            ),
        ],
    )

    page.add(
        ft.Column(
            expand=True,
            spacing=20,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        title(translate("settings.project_settings"), 30),

                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.MENU_BOOK,
                                    tooltip=translate("common.documentation"),
                                    icon_color=theme.ACCENT,
                                    on_click=lambda e: (
                                        show_documentation(has_unsaved_changes)
                                        if show_documentation else None
                                    ),
                                ),

                                ft.IconButton(
                                    icon=ft.Icons.QUEUE_MUSIC,
                                    tooltip=translate("playlist.playlists"),
                                    icon_color=theme.ACCENT,
                                    on_click=lambda e: (
                                        show_playlist(has_unsaved_changes)
                                        if show_playlist else None
                                    ),
                                ),

                                action_button(
                                    translate("common.back_to_guard"),
                                    lambda e: open_project(project_path),
                                ),
                            ],
                        ),
                    ],
                ),
                ft.Divider(color=theme.BUTTON),
                ft.Column(
                    expand=True,
                    scroll=ft.ScrollMode.AUTO,
                    spacing=16,
                    controls=[
                        project_section,
                        backup_section,
                        readme_section,
                        export_section,
                    ],
                ),
            ],
        )
    )

    page.update()
