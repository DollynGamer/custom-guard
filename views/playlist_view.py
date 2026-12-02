import flet as ft
import asyncio
from pathlib import Path

from core.audio_manager import AudioManager
from core.playlist_manager import PlaylistManager
from core.localization_manager import translate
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
        while audio_manager.is_playing and audio_manager.current_track:
            disc_rotation["angle"] += 0.04

            if disc_rotation["angle"] >= 6.28319:
                disc_rotation["angle"] -= 6.28319

            disc.rotate = ft.Rotate(
                angle=disc_rotation["angle"],
            )

            page.update()
            await asyncio.sleep(0.05)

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


    creation_state = {
        "album": None,
        "disc": None,
        "tracks": [],
    }

    editing_playlist = {
        "value": None,
    }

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

    async def pick_tracks(e):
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

            title_field = ft.TextField(
                label=translate("playlist.track_title"),
                value=Path(file.name).stem,
                expand=1,
                bgcolor=theme.TEXTFIELD_BACKGROUND,
                border_color=theme.BORDER,
                focused_border_color=theme.ACCENT,
                color=theme.TEXT,
                label_style=ft.TextStyle(color=theme.MUTED),
            )

            composer_field = ft.TextField(
                label=translate("playlist.composer"),
                hint_text=translate("common.optional"),
                expand=1,
                bgcolor=theme.TEXTFIELD_BACKGROUND,
                border_color=theme.BORDER,
                focused_border_color=theme.ACCENT,
                color=theme.TEXT,
                label_style=ft.TextStyle(color=theme.MUTED),
                hint_style=ft.TextStyle(color=theme.MUTED),
            )

            creation_state["tracks"].append({
                "path": file.path,
                "title_field": title_field,
                "composer_field": composer_field,
            })

            track_item = creation_state["tracks"][-1]

            track_row = ft.Row(
                [
                    title_field,
                    composer_field,
                    ft.IconButton(
                        icon=ft.Icons.DELETE,
                        tooltip=translate("playlist.remove_track"),
                        icon_color=theme.DANGER,
                        on_click=lambda e, item=track_item, control=None: None,
                    ),
                ],
            )

            track_control = ft.Column(
                [
                    ft.Text(
                        file.name,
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

        page.update()

    async def save_new_playlist(e):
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

            for item in creation_state["tracks"]:
                title = item["title_field"].value.strip()

                if not title:
                    notify(translate("playlist.every_track_needs_a_title"), error=True)
                    return

                if item.get("path"):
                    filename = playlist_manager.import_custom_file(
                        item["path"], "musics"
                    )
                else:
                    filename = item["file"]

                tracks.append({
                    "title": title,
                    "composer": (
                        item["composer_field"].value.strip()
                        or translate("playlist.unknown_composer")
                    ),
                    "file": filename,
                })

            is_current_playlist = False
            current_file = None
            current_position = audio_manager.position
            was_playing = audio_manager.is_playing

            if original:
                def normalize_path(path):
                    if not path:
                        return ""
                    return str(Path(path).resolve()).lower()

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

            # only replace the audio queue if the edited playlist
            # is the one currently loaded in the player
            if original and is_current_playlist:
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

            playlist_manager.cleanup_unused_assets()
            editing_playlist["value"] = None
            page.pop_dialog()

            refresh_playlists()

            # update the screen without replacing the current audio queue
            await select_playlist(playlist, start_playback=True)

            notify(
                translate("playlist.playlist_updated_successfully")
                if original
                else translate("playlist.playlist_created_successfully")
            )

        except Exception as error:
            notify(translate("playlist.could_not_save_playlist_error", error=error), error=True)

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
                title_field = ft.TextField(
                    label=translate("playlist.track_title"),
                    value=track.get("title", ""),
                    expand=1,
                    bgcolor=theme.TEXTFIELD_BACKGROUND,
                    border_color=theme.BORDER,
                    focused_border_color=theme.ACCENT,
                    color=theme.TEXT,
                    label_style=ft.TextStyle(color=theme.MUTED),
                )

                composer_field = ft.TextField(
                    label=translate("playlist.composer"),
                    value=track.get("composer", ""),
                    hint_text=translate("common.optional"),
                    expand=1,
                    bgcolor=theme.TEXTFIELD_BACKGROUND,
                    border_color=theme.BORDER,
                    focused_border_color=theme.ACCENT,
                    color=theme.TEXT,
                    label_style=ft.TextStyle(color=theme.MUTED),
                    hint_style=ft.TextStyle(color=theme.MUTED),
                )

                creation_state["tracks"].append({
                    "file": track.get("file"),
                    "title_field": title_field,
                    "composer_field": composer_field,
                })

                track_item = creation_state["tracks"][-1]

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
                            track.get("file", ""),
                            size=12,
                            color=theme.MUTED,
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
                                    on_click=pick_tracks,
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
                    on_click=lambda e: (
                        editing_playlist.update({"value": None}),
                        page.pop_dialog(),
                    ),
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
        def normalize_path(path):
            if not path:
                return ""
            return str(Path(path).resolve()).lower()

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
        page.update()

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
                    str(Path(track.get("file", "")).resolve()).lower()
                    for track in audio_manager.tracks
                }

                removed_files = {
                    str(
                        playlist_manager.get_custom_music_path(track["file"]).resolve()
                    ).lower()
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

        def normalize_path(path):
            if not path:
                return ""

            try:
                return str(Path(path).resolve()).lower()
            except (OSError, TypeError, ValueError):
                return str(path).lower()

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
        await audio_manager.toggle_play()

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