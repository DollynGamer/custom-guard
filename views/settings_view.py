from pathlib import Path
import flet as ft

from components.common import action_button, title
from core.backup_manager import get_backup_summary, clean_backups
from core.export_manager import export_as_folder, export_as_zip, get_custom_readme, save_custom_readme
import theme


def show_settings(page: ft.Page, project_path, open_project, notify, show_documentation=None):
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
        )

    
    def rename_project(e):
        new_name = project_name_field.value.strip()

        if not new_name:
            notify("Please enter a project name.", error=True)
            return

        if new_name in (".", ".."):
            notify("Please enter a valid project name.", error=True)
            return

        if any(char in new_name for char in '<>:"/\\|?*'):
            notify(
                "The project name contains invalid characters.",
                error=True,
            )
            return

        if new_name.endswith((" ", ".")):
            notify(
                "The project name cannot end with a space or period.",
                error=True,
            )
            return

        new_path = project_path.with_name(new_name)

        if new_path == project_path:
            notify("The project already has this name.")
            return

        if new_path.exists():
            notify(
                "A folder with this project name already exists.",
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

            notify("Project renamed successfully.")

            # open the project using its new location
            open_project(new_path)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Rename Project?",
                color=theme.TEXT,
            ),
            content=ft.Text(
                "Are you sure you want to change the project name?\n\n"
                "Any dialogue that uses your current project name "
                "may not automatically follow this change.\n\n"
                "The project folder itself will be renamed.",
                color=theme.TEXT,
            ),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=cancel,
                ),
                ft.Button(
                    content="Rename Project",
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
            notify("No managed backups are available.")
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
                    f"Successfully removed {removed} backup(s)."
                )
            else:
                notify(
                    f"Removed {removed} of {count} backup(s). "
                    "Some files were preserved because they "
                    "could not be safely verified."
                )

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Clean Project Backups?",
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        f"{count} managed backup(s) will be removed.",
                        color=theme.TEXT,
                    ),
                    ft.Text(
                        f"Total size: {total_size}",
                        color=theme.MUTED,
                    ),
                    ft.Text(
                        "You will no longer be able to use "
                        "Restore Previous for these backups.\n\n"
                        "Current images and original template "
                        "files will not be deleted.",
                        color=theme.TEXT,
                    ),
                ],
            ),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=cancel,
                ),
                ft.Button(
                    content="Clean Backups",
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
            label="Clean export",
            value=False,
            active_color=theme.ACCENT,
        )

        remove_extra_sprites_checkbox = ft.Checkbox(
            label="Remove \"extra\" sprites",
            value=False,
            active_color=theme.ACCENT,
        )

        include_custom_readme_checkbox = ft.Checkbox(
            label="Include Custom README",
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
                "Destination ZIP Path"
                if is_zip
                else "Parent Directory"
            ),
            hint_text=(
                "Select where to save the ZIP"
                if is_zip
                else "Select where to create the exported folder"
            ),
            value=(
                ""
                if is_zip
                else str(Path.home() / "Documents")
            ),
            border=ft.OutlineInputBorder(
                side=ft.BorderSide(
                    color=theme.ACCENT,
                    width=1,
                ),
            ),
            expand=True,
            read_only=is_zip,
        )

        folder_name_field = ft.TextField(
            label="Export Folder Name",
            value=default_name,
            border=ft.OutlineInputBorder(
                side=ft.BorderSide(
                    color=theme.ACCENT,
                    width=1,
                ),
            ),
            visible=not is_zip,
        )

        async def browse_destination(e):
            nonlocal selected_zip_path, zip_existed_before_selection

            try:
                if is_zip:
                    selected_path = await file_picker.save_file(
                        dialog_title="Export Guard as ZIP",
                        file_name=default_name,
                        file_type=ft.FilePickerFileType.CUSTOM,
                        allowed_extensions=["zip"],
                    )

                else:
                    selected_path = (
                        await file_picker.get_directory_path(
                            dialog_title="Select Export Directory",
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
                    "Please select an export destination."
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
                    "Please enter an export folder name."
                )

            if folder_name in (".", ".."):
                raise ValueError(
                    "Please enter a valid export folder name."
                )

            if (
                "/" in folder_name
                or "\\" in folder_name
                or ":" in folder_name
            ):
                raise ValueError(
                    "The export folder name cannot contain "
                    "path separators or a drive prefix."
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
                    ) or destination

                else:
                    exported_path = export_as_folder(
                        project_path,
                        destination,
                        clean=clean_export_checkbox.value,
                        remove_extra_sprites=remove_extra_sprites_checkbox.value,
                        include_custom_readme=include_custom_readme_checkbox.value,
                    )

            except Exception as exc:
                notify(str(exc), error=True)
                return

            export_completed = True

            page.pop_dialog()

            notify(
                f"Project exported successfully: {exported_path}"
            )

        # update the folder export button when the name changes
        folder_name_field.on_change = update_export_button

        export_button = ft.Button(
            content=ft.Text(
                "Export",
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
            modal=True,
            on_dismiss=lambda e: cleanup_empty_zip(),
            title=ft.Text(
                "Export as ZIP"
                if is_zip
                else "Export as Folder",
                color=theme.TEXT,
            ),
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        "Create a clean copy of your Guard. "
                        "The original project will not be modified.",
                        color=theme.TEXT,
                    ),

                    ft.Row(
                        spacing=10,
                        controls=[
                            destination_field,

                            ft.Button(
                                content="Browse...",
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
                        "Includes your customized README.txt in the exported Guard.",
                        color=theme.MUTED,
                        size=12,
                    ),

                    clean_export_checkbox,

                    ft.Text(
                        "Removes internal editor documentation and unused "
                        "reference files from the exported copy.",
                        color=theme.MUTED,
                        size=12,
                    ),

                    remove_extra_sprites_checkbox,

                    ft.Text(
                        "Warning: Do not enable this if your Guard uses "
                        "custom Extra Michael or Extra Vanny sprites. "
                        "All files beginning with 'extramichael_' or "
                        "'extravanny_' will be excluded from the export.",
                        color=theme.MISSING,
                        size=12,
                    ),

                    ft.Text(
                        "An existing destination will not be overwritten.",
                        color=theme.MUTED,
                        size=12,
                    ),
                ],
            ),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=cancel,
                ),

                export_button,
            ],
        )

        page.show_dialog(dialog)

    
    project_name_field = ft.TextField(
        label="Project Name",
        value=project_path.name,
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                color=theme.ACCENT,
                width=1,
            ),
        ),
        expand=True,
    )

    project_section = settings_section(
        "Project Information",
        "Information about the currently selected Guard.",
        ft.Icons.FOLDER_OUTLINED,
        [
            ft.Row(
                spacing=10,
                controls=[
                    project_name_field,
                    ft.Button(
                        content="Rename",
                        on_click=rename_project,
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ],
            ),

            ft.Text(
                "Project Location",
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
        "Project Backups",
        "Manage backup files created while editing your Guard.",
        ft.Icons.BACKUP_OUTLINED,
        [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text(
                                "Managed Backups",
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
                                "Total Size",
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
                "Only backups registered and verified by "
                "Ultra Custom Guard can be cleaned.",
                color=theme.MUTED,
                size=12,
            ),

            ft.Button(
                content=ft.Text(
                    "Clean Backups",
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
        label="README Content",
        value=get_custom_readme(project_path),
        multiline=True,
        min_lines=8,
        max_lines=16,
        text_size=14,
        width=float("inf"),
        border=ft.OutlineInputBorder(
            side=ft.BorderSide(
                color=theme.ACCENT,
                width=1,
            ),
        ),
    )

    def save_readme(e):
        try:
            save_custom_readme(
                project_path,
                readme_field.value or "",
            )

            notify("Custom README saved successfully.")

        except Exception as exc:
            notify(str(exc), error=True)


    readme_section = settings_section(
        "Custom README",
        "Customize the README included with exported Guards.",
        ft.Icons.DESCRIPTION_OUTLINED,
        [
            ft.Text(
                "This text will be included as README.txt "
                "in your exported project.",
                color=theme.MUTED,
                size=12,
            ),

            readme_field,

            ft.Button(
                content="Save README",
                on_click=save_readme,
                bgcolor=theme.BUTTON,
                color=theme.TEXT,
                width=float("inf"),
            ),
        ],
    )

    
    export_section = settings_section(
        "Export Project",
        "Create a distributable copy of your Guard.",
        ft.Icons.FILE_UPLOAD_OUTLINED,
        [
            ft.Row(
                wrap=True,
                spacing=12,
                controls=[
                    ft.Button(
                        content="Export as Folder",
                        on_click=lambda e:
                            open_export_dialog("folder"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                    ft.Button(
                        content="Export as ZIP",
                        on_click=lambda e:
                            open_export_dialog("zip"),
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ],
            ),

            ft.Text(
                "Internal editor metadata and managed backups "
                "will not be included in the export.",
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
                        title("Project Settings", 30),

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
                                    "Back to Guard",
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
