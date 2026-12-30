import flet as ft
import asyncio
from pathlib import Path

from core.audio_manager import AudioManager
from core.playlist_manager import PlaylistManager
from core.localization_manager import translate
from core.youtube_importer import get_video_info, download_audio, YouTubeImportError
from core.browser_manager import get_installed_browsers
import theme


def format_time(seconds):
    seconds = max(0, int(seconds))

    minutes = seconds // 60
    remaining_seconds = seconds % 60

    return f"{minutes:02}:{remaining_seconds:02}"


def render_playlist(
    page: ft.Page,
    audio_manager: AudioManager,
    playlist_manager: PlaylistManager,
    cover_picker: ft.FilePicker,
    disc_picker: ft.FilePicker,
    tracks_picker: ft.FilePicker,
    notify,
    on_back=None,
):
    page.clean()
    page.scroll = None

    default_playlists = [
        {**playlist, "_is_default": True}
        for playlist in playlist_manager.load_default_playlists()
    ]

    custom_playlists = [
        {**playlist, "_is_default": False}
        for playlist in playlist_manager.load_custom_playlists()
    ]

    def get_music_path(playlist, filename):
        return playlist_manager.get_playlist_asset_path(
            playlist,
            "musics",
            filename,
        )

    def normalize_path(path):
        if not path:
            return ""

        try:
            return str(Path(path).resolve()).lower()
        except (OSError, TypeError, ValueError):
            return str(path).lower()

    selected_playlist = None
    playlist_tracks = []

    track_title = ft.Text(
        translate("playlist.no_track_selected"),
        size=20,
        weight=ft.FontWeight.BOLD,
        color=theme.TEXT
    )

    track_composer = ft.Text(
        translate("playlist.select_a_track_to_start_listening"),
        size=13,
        color=theme.MUTED,
    )

    current_time = ft.Text("00:00", size=12)
    total_time = ft.Text("00:00", size=12)

    progress_slider = ft.Slider(
        min=0,
        max=1,
        value=0,
        active_color=theme.ACCENT,
        inactive_color=theme.BUTTON,
        thumb_color=theme.ACCENT,
        on_change=lambda e: page.run_task(
            audio_manager.seek,
            float(e.control.value),
        ),
    )

    volume_slider = ft.Slider(
        min=0,
        max=100,
        divisions=100,
        value=audio_manager.volume,
        active_color=theme.ACCENT,
        inactive_color=theme.BUTTON,
        thumb_color=theme.ACCENT,
        expand=True,
        on_change=lambda e: audio_manager.set_volume(e.control.value),
    )

    album_cover = ft.Container(
        width=210,
        height=210,
        bgcolor=theme.PANEL,
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            [
                ft.Icon(
                    ft.Icons.ALBUM,
                    size=64,
                    color=ft.Colors.GREY_500,
                ),
                ft.Text(
                    translate("playlist.album_cover"),
                    color=ft.Colors.GREY_400,
                    size=12,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
        ),
    )

    disc = ft.Container(
        width=190,
        height=190,
        bgcolor=theme.BACKGROUND,
        border=ft.Border.all(2, theme.BORDER),
        border_radius=95,
        alignment=ft.Alignment.CENTER,
        content=ft.Container(
            width=48,
            height=48,
            bgcolor=theme.BUTTON,
            border_radius=24,
            alignment=ft.Alignment.CENTER,
            content=ft.Icon(
                ft.Icons.MUSIC_NOTE,
                color=ft.Colors.WHITE,
                size=22,
            ),
        ),
    )

    album_placeholder = album_cover.content
    disc_placeholder = disc.content

    disc_rotation = {
        "angle": 0.0,
        "running": False,
    }

    async def rotate_disc():
        try:
            while audio_manager.is_playing and audio_manager.current_track:
                disc_rotation["angle"] += 0.04

                if disc_rotation["angle"] >= 6.28319:
                    disc_rotation["angle"] -= 6.28319

                disc.rotate = ft.Rotate(
                    angle=disc_rotation["angle"],
                )

                try:
                    page.update()
                except RuntimeError as error:
                    if "destroyed session" in str(error).lower():
                        return
                    raise

                await asyncio.sleep(0.05)

        finally:
            disc_rotation["running"] = False

    def start_disc_rotation():
        if (
            audio_manager.is_playing
            and audio_manager.current_track
            and not disc_rotation["running"]
        ):
            disc_rotation["running"] = True
            page.run_task(rotate_disc)

    artwork_area = ft.Row(
        [
            album_cover,
            disc,
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=20,
    )

    playlist_name = ft.Text(
        translate("playlist.select_a_playlist"),
        size=18,
        weight=ft.FontWeight.BOLD,
        color=theme.TEXT,
    )

    tracks_column = ft.Column(
        spacing=4,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    playlists_column = ft.Column(
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
        height=160,
    )


    saving_playlist = False
    creation_state = {
        "album": None,
        "disc": None,
        "tracks": [],
    }

    editing_playlist = {
        "value": None,
        "dialog": None,
    }

    def close_playlist_dialog():
        dialog = editing_playlist["dialog"]

        if dialog:
            dialog.open = False
            page.update()

            editing_playlist["dialog"] = None
            editing_playlist["value"] = None

            playlist_manager.cleanup_unused_assets()

    playlist_name_field = ft.TextField(
        label=translate("playlist.playlist_name"),
        autofocus=True,
        bgcolor=theme.TEXTFIELD_BACKGROUND,
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        color=theme.TEXT,
        label_style=ft.TextStyle(color=theme.MUTED),
    )

    album_file_label = ft.Text(translate("playlist.no_album_cover_selected"))
    disc_file_label = ft.Text(translate("playlist.no_disc_image_selected"))

    tracks_editor = ft.Column(
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    async def pick_image(picker, category):
        try:
            files = await picker.pick_files(
                dialog_title=translate("playlist.select_image"),
                allow_multiple=False,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["png", "jpg", "jpeg", "webp"],
            )

            if not files:
                return

            if not files[0].path:
                notify(translate("playlist.could_not_access_the_selected_file"), error=True)
                return

            if category == "album":
                creation_state["album"] = files[0].path
                album_file_label.value = files[0].name

            elif category == "disc":
                creation_state["disc"] = files[0].path
                disc_file_label.value = files[0].name

            page.update()

        except Exception as error:
            notify(translate("playlist.could_not_select_image_error", error=error), error=True)


    async def pick_album(e):
        await pick_image(cover_picker, "album")


    async def pick_disc(e):
        await pick_image(disc_picker, "disc")

    def remove_track(track_item, track_control):
        creation_state["tracks"].remove(track_item)
        tracks_editor.controls.remove(track_control)
        page.update()

    def add_track_to_editor(title, artist="", path=None, filename=None, update=True,):
        title_field = ft.TextField(
            label=translate("playlist.track_title"),
            value=title,
            expand=1,
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            border_color=theme.BORDER,
            focused_border_color=theme.ACCENT,
            color=theme.TEXT,
            label_style=ft.TextStyle(color=theme.MUTED),
        )

        composer_field = ft.TextField(
            label=translate("playlist.composer"),
            value=artist,
            hint_text=translate("common.optional"),
            expand=1,
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            border_color=theme.BORDER,
            focused_border_color=theme.ACCENT,
            color=theme.TEXT,
            label_style=ft.TextStyle(color=theme.MUTED),
            hint_style=ft.TextStyle(color=theme.MUTED),
        )

        track_item = {
            "title_field": title_field,
            "composer_field": composer_field,
        }

        if path:
            track_item["path"] = str(path)

        if filename:
            track_item["file"] = filename

        creation_state["tracks"].append(track_item)

        track_row = ft.Row(
            [
                title_field,
                composer_field,
                ft.IconButton(
                    icon=ft.Icons.DELETE,
                    tooltip=translate("playlist.remove_track"),
                    icon_color=theme.DANGER,
                ),
            ],
        )

        track_control = ft.Column(
            [
                ft.Text(
                    Path(path).name if path else filename,
                    size=12,
                    color=ft.Colors.GREY_400,
                ),
                track_row,
            ],
            spacing=4,
        )

        track_row.controls[2].on_click = (
            lambda e, item=track_item, control=track_control:
            remove_track(item, control)
        )

        tracks_editor.controls.append(track_control)

        if update:
            page.update()

    async def pick_tracks(e):
        try:
            files = await tracks_picker.pick_files(
                allow_multiple=True,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=[
                    "mp3", "wav", "ogg", "m4a", "flac",
                ],
            )

            if not files:
                return

            for file in files:
                if not file.path:
                    continue

                add_track_to_editor(
                    title=Path(file.name).stem,
                    path=file.path,
                )

        except Exception as error:
            notify(
                translate(
                    "playlist.could_not_select_music_files_error",
                    error=error,
                ),
                error=True,
            )

    def open_youtube_import(e):
        browsers = get_installed_browsers()

        cookie_file_state = {
            "path": None,
        }

        cookie_file_label = ft.Text(
            translate("playlist.youtube_no_cookie_file"),
            size=12,
            color=theme.MUTED,
        )

        cookie_file_button = ft.Button(
            content=translate("playlist.youtube_choose_cookie_file"),
            icon=ft.Icons.FILE_OPEN,
            visible=False,
            style=ft.ButtonStyle(
                bgcolor=theme.BUTTON,
                color=theme.TEXT,
            ),
        )

        browser_options = [
            ft.DropdownOption(
                key="none",
                text=translate("playlist.youtube_no_cookies"),
            )
        ]

        browser_options.append(
            ft.DropdownOption(
                key="cookies_file",
                text=translate("playlist.youtube_cookie_file"),
            )
        )

        for browser in browsers:
            browser_options.append(
                ft.DropdownOption(
                    key=browser["id"],
                    text=browser["name"],
                )
            )

        browser_dropdown = ft.Dropdown(
            label=translate("playlist.youtube_browser"),
            hint_text=translate("playlist.youtube_select_browser"),
            options=browser_options,
            value="none",
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            color=theme.TEXT,
            border_color=theme.BORDER,
            focused_border_color=theme.ACCENT,
            label_style=ft.TextStyle(color=theme.MUTED),
        )

        browser_information = ft.Text(
            translate("playlist.youtube_browser_information"),
            size=11,
            color=theme.MUTED,
        )

        cookie_file_information = ft.Text(
            translate("playlist.youtube_cookie_file_information"),
            size=11,
            color=theme.MUTED,
        )

        url_field = ft.TextField(
            label=translate("playlist.youtube_url"),
            hint_text="https://www.youtube.com/watch?v=...",
            bgcolor=theme.TEXTFIELD_BACKGROUND,
            border_color=theme.BORDER,
            focused_border_color=theme.ACCENT,
            color=theme.TEXT,
            label_style=ft.TextStyle(color=theme.MUTED),
            hint_style=ft.TextStyle(color=theme.MUTED),
        )

        status_text = ft.Text(
            "",
            size=12,
            color=theme.MUTED,
        )

        metadata = {
            "value": None,
        }

        import_state = {
            "cancelled": False,
        }

        verification_id = {
            "value": 0,
        }

        verify_button = ft.Button(
            content=translate("playlist.verify"),
            icon=ft.Icons.SEARCH,
            style=ft.ButtonStyle(
                bgcolor={
                    ft.ControlState.DEFAULT: theme.BUTTON,
                    ft.ControlState.DISABLED: theme.PANEL,
                },
                color={
                    ft.ControlState.DEFAULT: theme.TEXT,
                    ft.ControlState.DISABLED: theme.MUTED,
                },
            ),
        )

        import_button = ft.Button(
            content=translate("playlist.import"),
            icon=ft.Icons.DOWNLOAD,
            disabled=True,
            style=ft.ButtonStyle(
                bgcolor={
                    ft.ControlState.DEFAULT: theme.BUTTON,
                    ft.ControlState.DISABLED: theme.PANEL,
                },
                color={
                    ft.ControlState.DEFAULT: theme.TEXT,
                    ft.ControlState.DISABLED: theme.MUTED,
                },
            ),
        )

        def get_youtube_error_message(error):
            if not isinstance(error, YouTubeImportError):
                return str(error)

            error_messages = {
                "browser_dpapi": "youtube_error_browser_dpapi",
                "browser_cookie_access": "youtube_error_browser_cookie_access",
                "authentication_required": "youtube_error_authentication",
                "cookie_file_not_found": "youtube_error_cookie_file_not_found",
                "cookie_file_access": "youtube_error_cookie_file_access",
                "cookie_file_invalid": "youtube_error_cookie_file_invalid",
            }

            translation_key = error_messages.get(error.code)

            if translation_key:
                return translate(f"playlist.{translation_key}")

            return str(error)

        async def pick_cookie_file(e):
            try:
                files = await tracks_picker.pick_files(
                    dialog_title=translate(
                        "playlist.youtube_select_cookie_file"
                    ),
                    allow_multiple=False,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["txt"],
                )

                if not files:
                    return

                if not files[0].path:
                    notify(
                        translate(
                            "playlist.youtube_cookie_file_access_error"
                        ),
                        error=True,
                    )
                    return

                cookie_file_state["path"] = files[0].path
                cookie_file_label.value = files[0].name

                invalidate_metadata(None)
                page.update()

            except Exception as error:
                notify(
                    translate(
                        "playlist.youtube_cookie_file_error",
                        error=error,
                    ),
                    error=True,
                )

        cookie_file_button.on_click = pick_cookie_file

        def get_selected_authentication():
            selected_id = browser_dropdown.value

            if selected_id == "cookies_file":
                return None, None, cookie_file_state["path"]

            if selected_id == "none":
                return None, None, None

            selected = next(
                (
                    browser
                    for browser in browsers
                    if browser["id"] == selected_id
                ),
                None,
            )

            if selected is None:
                return None, None, None

            return (
                selected["id"],
                selected.get("profile"),
                None,
            )

        def invalidate_metadata(e):
            verification_id["value"] += 1
            metadata["value"] = None

            import_button.disabled = True
            status_text.value = ""

            page.update()

        url_field.on_change = invalidate_metadata

        def on_browser_selection_changed(e):
            is_cookie_file = (
                browser_dropdown.value == "cookies_file"
            )

            cookie_file_button.visible = is_cookie_file
            cookie_file_label.visible = is_cookie_file
            cookie_file_information.visible = is_cookie_file
            browser_information.visible = not is_cookie_file

            invalidate_metadata(e)

        browser_dropdown.on_select = on_browser_selection_changed

        async def verify_video(e):
            url = (url_field.value or "").strip()
            current_verification = verification_id["value"]

            if not url:
                notify(
                    translate("playlist.youtube_invalid_url"),
                    error=True,
                )
                return

            browser, browser_profile, cookiefile = (
                get_selected_authentication()
            )

            if (
                browser_dropdown.value == "cookies_file"
                and not cookiefile
            ):
                notify(
                    translate(
                        "playlist.youtube_cookie_file_not_selected"
                    ),
                    error=True,
                )
                return

            verify_button.disabled = True
            import_button.disabled = True
            url_field.disabled = True
            browser_dropdown.disabled = True
            cookie_file_button.disabled = True

            metadata["value"] = None

            status_text.value = translate(
                "playlist.retrieving_information"
            )
            page.update()

            try:
                result = await asyncio.to_thread(
                    get_video_info,
                    url,
                    browser=browser,
                    browser_profile=browser_profile,
                    cookiefile=cookiefile,
                )

                if current_verification != verification_id["value"]:
                    return

                if url.strip() != (url_field.value or "").strip():
                    return

                if import_state["cancelled"]:
                    return

                metadata["value"] = {
                    "url": url,
                    "browser": browser,
                    "browser_profile": browser_profile,
                    "cookiefile": cookiefile,
                    **result,
                }

                status_text.value = (
                    f"{translate('playlist.youtube_import_video_title')}: "
                    f"{result['title']}\n"
                    f"{translate('playlist.youtube_import_artist')}: "
                    f"{result['artist'] or translate('playlist.unknown_composer')}"
                )

                import_button.disabled = False

            except Exception as error:
                if current_verification == verification_id["value"] and not import_state["cancelled"]:
                    status_text.value = ""
                    notify(
                        f"{translate('playlist.youtube_metadata_error')} "
                        f"{get_youtube_error_message(error)}",
                        error=True,
                    )

            finally:
                if (
                    current_verification == verification_id["value"]
                    and not import_state["cancelled"]
                ):
                    url_field.disabled = False
                    browser_dropdown.disabled = False
                    verify_button.disabled = False
                    cookie_file_button.disabled = False
                    import_button.disabled = metadata["value"] is None

                    page.update()

        async def import_video(e):
            if not metadata["value"]:
                return

            import_button.disabled = True
            verify_button.disabled = True
            url_field.disabled = True
            browser_dropdown.disabled = True
            cookie_file_button.disabled = True

            status_text.value = translate(
                "playlist.downloading_audio"
            )
            page.update()

            progress_state = {
                "status": "downloading",
                "percentage": None,
            }

            try:
                result = metadata["value"]

                def on_download_progress(status, percentage):
                    progress_state["status"] = status
                    progress_state["percentage"] = round(percentage)

                download_task = asyncio.create_task(
                    asyncio.to_thread(
                        download_audio,
                        result["url"],
                        progress_callback=on_download_progress,
                        browser=result["browser"],
                        browser_profile=result["browser_profile"],
                        cookiefile=result["cookiefile"],
                    )
                )

                dots = 0

                while not download_task.done():
                    if import_state["cancelled"]:
                        break

                    if progress_state["status"] == "converting":
                        status_text.value = (
                            translate("playlist.converting_audio")
                            + "." * dots
                        )
                    else:
                        percentage = progress_state["percentage"]

                        progress_label = (
                            f" {percentage}%"
                            if percentage is not None
                            else ""
                        )

                        status_text.value = (
                            translate("playlist.downloading_audio")
                            + "." * dots
                            + progress_label
                        )

                    page.update()

                    dots = (dots + 1) % 4
                    await asyncio.sleep(0.5)

                audio_path = await download_task

                # The dialog may have been cancelled while downloading.
                if import_state["cancelled"]:
                    audio_path.unlink(missing_ok=True)
                    return

                add_track_to_editor(
                    title=result["title"],
                    artist=result["artist"],
                    filename=audio_path.name,
                )

                close_youtube_import_dialog()

                notify(
                    translate("playlist.youtube_import_success")
                )

            except Exception as error:
                if import_state["cancelled"]:
                    return

                notify(
                    f"{translate('playlist.youtube_import_error')} "
                    f"{get_youtube_error_message(error)}",
                    error=True,
                )

                url_field.disabled = False
                browser_dropdown.disabled = False
                verify_button.disabled = False
                cookie_file_button.disabled = False
                import_button.disabled = metadata["value"] is not None
                status_text.value = ""

                page.update()

        def cancel_youtube_import(e):
            import_state["cancelled"] = True

            close_youtube_import_dialog()

        verify_button.on_click = verify_video
        import_button.on_click = import_video

        cookie_file_button.visible = False
        cookie_file_label.visible = False
        cookie_file_information.visible = False

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("playlist.youtube_import_title"),
                color=theme.TEXT,
            ),
            content=ft.Container(
                width=450,
                content=ft.Column(
                    [
                        url_field,
                        browser_dropdown,
                        browser_information,
                        cookie_file_button,
                        cookie_file_label,
                        cookie_file_information,
                        verify_button,
                        ft.Divider(color=theme.BORDER),
                        status_text,
                    ],
                    tight=True,
                    spacing=12,
                ),
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=cancel_youtube_import,
                    style=ft.ButtonStyle(color=theme.MUTED),
                ),
                import_button,
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        def close_youtube_import_dialog():
            dialog.open = False
            page.update()

        page.show_dialog(dialog)

    def open_add_tracks(e):
        async def select_local_files(e):
            page.pop_dialog()
            await pick_tracks(e)

        def select_youtube(e):
            page.pop_dialog()
            open_youtube_import(e)

        def cancel_add_tracks(e):
            page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("playlist.add_tracks"),
                color=theme.TEXT,
            ),
            content=ft.Row(
                [
                    ft.Button(
                        content=translate("playlist.local_files"),
                        icon=ft.Icons.FOLDER_OPEN,
                        on_click=select_local_files,
                        style=ft.ButtonStyle(
                            bgcolor=theme.BUTTON,
                            color=theme.TEXT,
                        ),
                        expand=True,
                    ),
                    ft.Button(
                        content=translate("playlist.youtube"),
                        icon=ft.Icons.LINK,
                        on_click=select_youtube,
                        style=ft.ButtonStyle(
                            bgcolor=theme.BUTTON,
                            color=theme.TEXT,
                        ),
                        expand=True,
                    ),
                ],
                spacing=10,
                tight=True,
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=cancel_add_tracks,
                    style=ft.ButtonStyle(color=theme.MUTED),
                ),
            ],
        )

        page.show_dialog(dialog)

    async def save_new_playlist(e):
        nonlocal saving_playlist

        if saving_playlist:
            return

        saving_playlist = True

        try:
            name = (playlist_name_field.value or "").strip()

            if not name:
                notify(translate("playlist.enter_a_playlist_name"), error=True)
                return

            original = editing_playlist["value"]

            if not original and not creation_state["album"]:
                notify(translate("playlist.select_an_album_cover"), error=True)
                return

            if not original and not creation_state["disc"]:
                notify(translate("playlist.select_a_disc_image"), error=True)
                return

            if not creation_state["tracks"]:
                notify(translate("playlist.add_at_least_one_music_track"), error=True)
                return

            try:
                # validate all tracks before copying any files
                prepared_tracks = []

                for item in creation_state["tracks"]:
                    title = (item["title_field"].value or "").strip()

                    if not title:
                        notify(
                            translate("playlist.every_track_needs_a_title"),
                            error=True,
                        )
                        return

                    if not item.get("file") and not item.get("path"):
                        continue

                    if item.get("path") and not Path(item["path"]).is_file():
                        notify(
                            translate("playlist.selected_music_file_no_longer_exists"),
                            error=True,
                        )
                        return

                    if item.get("file"):
                        music_path = playlist_manager.get_custom_music_path(item["file"])

                        if not music_path.is_file():
                            notify(
                                translate("playlist.selected_music_file_no_longer_exists"),
                                error=True,
                            )
                            return

                    composer = (
                        (item["composer_field"].value or "").strip()
                        or translate("playlist.unknown_composer")
                    )

                    prepared_tracks.append({
                        "title": title,
                        "composer": composer,
                        "file": item.get("file"),
                        "path": item.get("path"),
                    })

                if not prepared_tracks:
                    notify(
                        translate("playlist.add_at_least_one_music_track"),
                        error=True,
                    )
                    return

                # all validation passed, files can now be copied
                album = (
                    playlist_manager.import_custom_file(
                        creation_state["album"], "albums"
                    )
                    if creation_state["album"]
                    else original.get("album")
                )

                disc_filename = (
                    playlist_manager.import_custom_file(
                        creation_state["disc"], "discs"
                    )
                    if creation_state["disc"]
                    else original.get("disc")
                )

                tracks = []

                for item in prepared_tracks:
                    if item["file"]:
                        filename = item["file"]

                    else:
                        filename = playlist_manager.import_custom_file(
                            item["path"], "musics"
                        )

                    tracks.append({
                        "title": item["title"],
                        "composer": item["composer"],
                        "file": filename,
                    })

                is_current_playlist = False
                current_file = None
                current_position = audio_manager.position
                was_playing = audio_manager.is_playing

                if original:
                    current_files = [
                        normalize_path(track.get("file"))
                        for track in audio_manager.tracks
                    ]

                    original_files = []

                    for track in original.get("tracks", []):
                        filename = track.get("file")
                        if filename:
                            path = playlist_manager.get_custom_music_path(filename)
                            if path.is_file():
                                original_files.append(normalize_path(path))

                    is_current_playlist = (
                        bool(original_files)
                        and current_files == original_files
                    )

                    current_track = audio_manager.current_track

                    if current_track and current_track.get("file"):
                        current_file = normalize_path(current_track["file"])

                    playlist = playlist_manager.update_custom_playlist(
                        original["id"],
                        {
                            "name": name,
                            "album": album,
                            "disc": disc_filename,
                            "tracks": tracks,
                        },
                    )

                else:
                    playlist = playlist_manager.create_custom_playlist(
                        name=name,
                        album=album,
                        disc=disc_filename,
                        tracks=tracks,
                    )

                # build the updated queue from the saved playlist data
                updated_audio_tracks = []

                for track in playlist.get("tracks", []):
                    filename = track.get("file")
                    if not filename:
                        continue

                    music_path = get_music_path(playlist, filename)

                    if music_path.is_file():
                        updated_audio_tracks.append({
                            **track,
                            "file": str(music_path),
                        })

                # new playlists must always become the active audio queue
                if not original:
                    await audio_manager.set_playlist(updated_audio_tracks)

                # preserve playback when editing the currently loaded playlist
                elif is_current_playlist:
                    await audio_manager.set_playlist(updated_audio_tracks)

                    new_index = next(
                        (
                            index
                            for index, track in enumerate(updated_audio_tracks)
                            if normalize_path(track["file"]) == current_file
                        ),
                        -1,
                    )

                    if new_index >= 0:
                        await audio_manager.play_track(new_index)
                        await audio_manager.seek(current_position)

                        if not was_playing:
                            await audio_manager.pause()

                close_playlist_dialog()

                refresh_playlists()

                # update the screen without replacing the current audio queue
                await select_playlist(playlist, start_playback=False)

                notify(
                    translate("playlist.playlist_updated_successfully")
                    if original
                    else translate("playlist.playlist_created_successfully")
                )

            except Exception as error:
                notify(translate("playlist.could_not_save_playlist_error", error=error), error=True)

        finally:
            saving_playlist = False

    def open_create_playlist(e, playlist=None):
        editing_playlist["value"] = playlist

        playlist_name_field.value = (
            playlist.get("name", "")
            if playlist else ""
        )

        creation_state["album"] = None
        creation_state["disc"] = None
        creation_state["tracks"].clear()
        tracks_editor.controls.clear()

        if playlist:
            album_file_label.value = (
                playlist.get("album") or translate("playlist.no_album_cover_selected")
            )
            disc_file_label.value = (
                playlist.get("disc") or translate("playlist.no_disc_image_selected")
            )

            for track in playlist.get("tracks", []):
                add_track_to_editor(
                    title=track.get("title", ""),
                    artist=track.get("composer", ""),
                    filename=track.get("file"),
                    update=False,
                )

        else:
            album_file_label.value = translate("playlist.no_album_cover_selected")
            disc_file_label.value = translate("playlist.no_disc_image_selected")

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("playlist.edit_playlist") if playlist else translate("playlist.create_playlist"),
                color=theme.TEXT,
            ),
            content=ft.Container(
                width=600,
                height=700,
                content=ft.Column(
                    [
                        playlist_name_field,
                        ft.Divider(color=theme.BORDER),

                        ft.Text(translate("playlist.album_cover_2"), color=theme.TEXT),
                        ft.Row([
                            ft.Button(
                                content=translate("playlist.choose_cover"),
                                icon=ft.Icons.IMAGE,
                                on_click=pick_album,
                                style=ft.ButtonStyle(
                                    bgcolor=theme.BUTTON,
                                    color=theme.TEXT,
                                ),
                            ),
                            album_file_label,
                        ]),

                        ft.Text(translate("playlist.disc_image"), color=theme.TEXT),
                        ft.Row([
                            ft.Button(
                                content=translate("playlist.choose_disc"),
                                icon=ft.Icons.ALBUM,
                                on_click=pick_disc,
                                style=ft.ButtonStyle(
                                    bgcolor=theme.BUTTON,
                                    color=theme.TEXT,
                                ),
                            ),
                            disc_file_label,
                        ]),

                        ft.Divider(color=theme.BORDER),

                        ft.Row(
                            [
                                ft.Text(
                                    translate("playlist.music_tracks"),
                                    weight=ft.FontWeight.BOLD,
                                    color=theme.TEXT,
                                ),
                                ft.Button(
                                    content=translate("playlist.add_tracks"),
                                    icon=ft.Icons.ADD,
                                    on_click=open_add_tracks,
                                    style=ft.ButtonStyle(
                                        bgcolor=theme.BUTTON,
                                        color=theme.TEXT,
                                    ),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),

                        tracks_editor,
                    ],
                    spacing=12,
                    expand=True,
                ),
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=lambda e: close_playlist_dialog(),
                    style=ft.ButtonStyle(color=theme.MUTED),
                ),
                ft.Button(
                    content=translate("common.save_changes") if playlist else translate("playlist.create"),
                    icon=ft.Icons.CHECK,
                    on_click=lambda e: page.run_task(save_new_playlist, e),
                    style=ft.ButtonStyle(
                        bgcolor=theme.BUTTON,
                        color=theme.TEXT,
                    ),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        editing_playlist["dialog"] = dialog

        page.show_dialog(dialog)

    play_button = ft.IconButton(
        icon=ft.Icons.PLAY_ARROW,
        icon_size=42,
        tooltip=translate("common.play"),
        icon_color=theme.ACCENT,
    )

    previous_button = ft.IconButton(
        icon=ft.Icons.SKIP_PREVIOUS,
        icon_size=30,
        tooltip=translate("playlist.previous_track"),
        icon_color=theme.ACCENT,
    )

    next_button = ft.IconButton(
        icon=ft.Icons.SKIP_NEXT,
        icon_size=30,
        tooltip=translate("playlist.next_track"),
        icon_color=theme.ACCENT,
    )

    repeat_button = ft.IconButton(
        icon=ft.Icons.REPEAT_ONE,
        icon_size=24,
        tooltip=translate("playlist.repeat_current_track"),
        icon_color=theme.MUTED,
    )

    async def select_playlist(playlist, start_playback=True):
        nonlocal selected_playlist, playlist_tracks

        selected_playlist = playlist
        album_filename = playlist.get("album")

        if album_filename:
            album_path = playlist_manager.get_playlist_asset_path(
                playlist,
                "albums",
                album_filename,
            )

            album_cover.content = ft.Image(
                src=str(album_path),
                width=210,
                height=210,
                fit=ft.BoxFit.COVER,
                border_radius=12,
                error_content=ft.Icon(
                    ft.Icons.BROKEN_IMAGE,
                    size=64,
                ),
            )
        else:
            album_cover.content = album_placeholder

        disc_filename = playlist.get("disc")

        if disc_filename:
            disc_path = playlist_manager.get_playlist_asset_path(
                playlist,
                "discs",
                disc_filename,
            )

            disc.content = ft.Image(
                src=str(disc_path),
                width=190,
                height=190,
                fit=ft.BoxFit.COVER,
                border_radius=95,
                error_content=ft.Icon(
                    ft.Icons.ALBUM,
                    size=64,
                ),
            )
        else:
            disc.content = disc_placeholder

        playlist_tracks = []

        for track in playlist.get("tracks", []):
            filename = track.get("file")

            if not filename:
                continue

            music_path = get_music_path(playlist, filename)

            if not music_path.is_file():
                continue

            playlist_tracks.append({
                **track,
                "file": str(music_path),
            })

        # the queue only changes when the user selects a different playlist
        # when restoring the screen, we preserve the current queue and position

        current_files = [
            normalize_path(track.get("file"))
            for track in audio_manager.tracks
        ]

        selected_files = [
            normalize_path(track.get("file"))
            for track in playlist_tracks
        ]

        if start_playback and current_files != selected_files:
            await audio_manager.set_playlist(playlist_tracks)

        playlist_name.value = playlist.get("name", translate("playlist.unknown_playlist"))
        is_default = playlist.get("_is_default", False)

        edit_playlist_button.visible = not is_default
        remove_playlist_button.visible = not is_default

        edit_playlist_button.disabled = is_default
        remove_playlist_button.disabled = is_default

        tracks_column.controls.clear()

        if not playlist_tracks:
            tracks_column.controls.append(
                ft.Text(
                    translate("playlist.no_available_tracks_in_this_playlist"),
                    color=theme.MUTED,
                )
            )
        else:
            for index, track in enumerate(playlist_tracks):
                async def play_selected(e, i=index):
                    await audio_manager.play_track(i)

                tracks_column.controls.append(
                    ft.ListTile(
                        leading=ft.Icon(
                            ft.Icons.MUSIC_NOTE,
                            color=theme.ACCENT,
                        ),
                        title=ft.Text(
                            track.get("title", translate("playlist.unknown_track")),
                            color=theme.TEXT,
                        ),
                        subtitle=ft.Text(
                            track.get("composer", translate("playlist.unknown_composer")),
                            color=theme.MUTED,
                        ),
                        on_click=play_selected,
                        bgcolor=theme.PANEL,
                    )
                )

        update_player()

    def refresh_playlists():
        nonlocal default_playlists, custom_playlists

        playlists_column.controls.clear()

        playlists_column.controls.append(
            ft.Button(
                content=translate("playlist.add_playlist"),
                icon=ft.Icons.ADD,
                on_click=open_create_playlist,
                style=ft.ButtonStyle(
                    bgcolor=theme.BUTTON,
                    color=theme.TEXT,
                ),
            )
        )

        default_playlists = [
            {**playlist, "_is_default": True}
            for playlist in playlist_manager.load_default_playlists()
        ]

        custom_playlists = [
            {**playlist, "_is_default": False}
            for playlist in playlist_manager.load_custom_playlists()
        ]

        all_playlists = default_playlists + custom_playlists

        if not all_playlists:
            playlists_column.controls.append(
                ft.Text(
                    translate("playlist.no_playlists_available"),
                    color=ft.Colors.GREY_500,
                )
            )
            return

        for playlist in all_playlists:
            playlists_column.controls.append(
                ft.ListTile(
                    leading=ft.Icon(
                        ft.Icons.ALBUM,
                        color=theme.ACCENT,
                    ),
                    title=ft.Text(
                        playlist.get("name", translate("playlist.unnamed_playlist")),
                        color=theme.TEXT,
                    ),
                    subtitle=ft.Text(
                        translate("playlist.default") if playlist["_is_default"] else translate("playlist.custom"),
                        color=theme.MUTED,
                        size=11,
                    ),
                    on_click=lambda e, p=playlist: page.run_task(
                        select_playlist, p
                    ),
                    bgcolor=theme.PANEL,
                )
            )

    def open_edit_playlist(e):
        if selected_playlist and not selected_playlist.get("_is_default", False):
            open_create_playlist(e, selected_playlist)

    def remove_selected_playlist(e):
        if not selected_playlist:
            return

        if selected_playlist.get("_is_default", False):
            return

        playlist_to_remove = selected_playlist

        async def confirm_remove(e):
            nonlocal selected_playlist, playlist_tracks

            try:
                current_files = {
                    normalize_path(track.get("file"))
                    for track in audio_manager.tracks
                }

                removed_files = {
                    normalize_path(
                        playlist_manager.get_custom_music_path(track["file"])
                    )
                    for track in playlist_to_remove.get("tracks", [])
                    if track.get("file")
                }

                is_removed_playlist_loaded = (
                    bool(removed_files)
                    and current_files == removed_files
                )

                playlist_manager.delete_custom_playlist(
                    playlist_to_remove["id"]
                )

                playlist_manager.cleanup_unused_assets()

                selected_playlist = None
                playlist_tracks = []

                playlist_name.value = translate("playlist.select_a_playlist")
                album_cover.content = album_placeholder
                disc.content = disc_placeholder
                tracks_column.controls.clear()

                # clear the audio queue if the removed playlist was loaded
                if is_removed_playlist_loaded:
                    await audio_manager.set_playlist([])

                edit_playlist_button.disabled = True
                remove_playlist_button.disabled = True

                page.pop_dialog()

                refresh_playlists()
                update_player()

                notify(translate("playlist.playlist_removed_successfully"))

            except Exception as error:
                notify(translate("playlist.could_not_remove_playlist_error", error=error), error=True)

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("playlist.remove_playlist"),
                color=theme.TEXT,
            ),
            content=ft.Text(
                translate("playlist.are_you_sure_you_want_to", get=playlist_to_remove.get("name", translate("playlist.this_playlist"))),
                color=theme.MUTED,
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=lambda e: page.pop_dialog(),
                    style=ft.ButtonStyle(color=theme.MUTED),
                ),
                ft.Button(
                    content=translate("common.remove"),
                    icon=ft.Icons.DELETE,
                    on_click=lambda e: page.run_task(confirm_remove, e),
                    style=ft.ButtonStyle(
                        bgcolor=theme.DANGER,
                        color=theme.DANGER_TEXT,
                    ),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        page.show_dialog(dialog)

    edit_playlist_button = ft.IconButton(
        icon=ft.Icons.EDIT,
        tooltip=translate("playlist.edit_playlist"),
        icon_color=theme.ACCENT,
        disabled=True,
        on_click=open_edit_playlist,
    )

    remove_playlist_button = ft.IconButton(
        icon=ft.Icons.DELETE,
        tooltip=translate("playlist.remove_playlist"),
        icon_color=theme.DANGER,
        disabled=True,
        on_click=remove_selected_playlist,
    )

    playlist_action_buttons = ft.Row(
        [
            edit_playlist_button,
            remove_playlist_button,
        ],
        alignment=ft.MainAxisAlignment.END,
    )

    refresh_playlists()

    async def restore_current_playlist():
        current_tracks = audio_manager.tracks

        if not current_tracks:
            return

        current_files = [
            normalize_path(track.get("file"))
            for track in current_tracks
        ]

        for playlist in default_playlists + custom_playlists:
            playlist_files = []

            for track in playlist.get("tracks", []):
                filename = track.get("file")

                if not filename:
                    continue

                music_path = get_music_path(playlist, filename)

                if music_path.is_file():
                    playlist_files.append(normalize_path(music_path))

            if playlist_files and playlist_files == current_files:
                await select_playlist(playlist, start_playback=False)
                return

    async def toggle_play(e):
        await audio_manager.toggle_play(fade=False)

    async def previous_track(e):
        await audio_manager.previous_track()

    async def next_track(e):
        await audio_manager.next_track()

    def toggle_repeat(e):
        enabled = not audio_manager.loop_current
        audio_manager.set_loop(enabled)

    play_button.on_click = toggle_play
    previous_button.on_click = previous_track
    next_button.on_click = next_track
    repeat_button.on_click = toggle_repeat

    controls = ft.Row(
        [
            previous_button,
            play_button,
            next_button,
            repeat_button,
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=12,
    )
    
    volume_controls = ft.Row(
        [
            ft.Icon(
                ft.Icons.VOLUME_DOWN,
                color=theme.MUTED,
                size=18,
            ),
            volume_slider,
            ft.Icon(
                ft.Icons.VOLUME_UP,
                color=theme.MUTED,
                size=18,
            ),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=5,
    )

    def update_player():
        track = audio_manager.current_track

        if track:
            track_title.value = track.get("title", translate("playlist.unknown_track"))
            track_composer.value = track.get("composer", translate("playlist.unknown_composer"))
        else:
            track_title.value = translate("playlist.no_track_selected")
            track_composer.value = translate("playlist.select_a_track_to_start_listening")

        play_button.icon = (
            ft.Icons.PAUSE
            if audio_manager.is_playing
            else ft.Icons.PLAY_ARROW
        )

        play_button.tooltip = (
            translate("common.pause")
            if audio_manager.is_playing
            else translate("common.play")
        )

        repeat_button.icon_color = (
            theme.ACCENT
            if audio_manager.loop_current
            else theme.MUTED
        )

        update_progress()
        start_disc_rotation()

        page.update()

    def update_progress():
        duration = max(0.0, float(audio_manager.duration))
        position = max(0.0, float(audio_manager.position))

        position = min(position, duration) if duration > 0 else 0.0

        current_time.value = format_time(position)
        total_time.value = format_time(duration)

        progress_slider.max = max(duration, 1.0)
        progress_slider.value = position

    def update_position():
        update_progress()
        page.update()

    audio_manager.on_change = update_player
    audio_manager.on_position_change = update_position

    back_button = ft.IconButton(
        icon=ft.Icons.ARROW_BACK,
        tooltip=translate("common.back"),
        on_click=lambda e: on_back() if on_back else None,
    )

    header = ft.Row(
        [
            back_button,
            ft.Text(
                translate("common.playlist"),
                size=24,
                weight=ft.FontWeight.BOLD,
                color=theme.TEXT,
            ),
        ],
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    player_information = ft.Column(
        [
            track_title,
            track_composer,
            ft.Container(height=12),
            ft.Row(
                [
                    current_time,
                    ft.Container(expand=True),
                    total_time,
                ],
            ),
            progress_slider,
            controls,
            volume_controls,
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=8,
        expand=True,
    )

    player_area = ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=artwork_area,
                    expand=1,
                ),
                ft.Container(
                    content=ft.Column(
                        [
                            playlist_name,
                            player_information,
                        ],
                        expand=True,
                        spacing=12,
                    ),
                    expand=1,
                    padding=20,
                ),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(
                                translate("playlist.playlists"),
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color=theme.TEXT,
                            ),
                            playlists_column,
                            playlist_action_buttons,
                            ft.Divider(color=theme.BORDER),
                            ft.Text(
                                translate("playlist.tracks"),
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color=theme.TEXT,
                            ),
                            tracks_column,
                        ],
                        expand=True,
                        spacing=8,
                    ),
                    width=260,
                    padding=12,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
        ),
        expand=True,
        padding=24,
        border_radius=16,
        bgcolor=theme.PANEL,
    )

    page.add(
        ft.Column(
            [
                header,
                player_area,
            ],
            expand=True,
            spacing=20,
        )
    )

    page.run_task(restore_current_playlist)
    update_player()