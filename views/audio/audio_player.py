import flet as ft
import flet_video as ftv
import asyncio
import time

import theme
from core.localization_manager import translate


def format_time(seconds):
    seconds = max(0, float(seconds or 0))

    total_tenths = int(seconds * 10 + 0.5)

    minutes, remaining = divmod(total_tenths, 600)
    whole_seconds, tenths = divmod(remaining, 10)

    return f"{minutes:02d}:{whole_seconds:02d}.{tenths}"


def make_audio_player(audio_source=None, filename=None, volume=100, disabled=False, on_position_change=None, on_error=None, loop=False):
    current_position = 0.0
    duration = 0.0
    is_seeking = False
    is_playing = False
    loaded = False
    has_completed = False
    display_position = 0.0
    clock_position = 0.0
    clock_started_at = 0.0
    completion_pending = False

    current_time = ft.Text(
        "00:00.0",
        color=theme.ACCENT,
        size=20,
        weight=ft.FontWeight.BOLD,
    )

    duration_text = ft.Text(
        "00:00.0",
        color=theme.MUTED,
        size=13,
    )

    status_text = ft.Text(
        translate("audio_audio_player.no_audio_loaded"),
        color=theme.MUTED,
        size=12,
    )

    play_button = ft.IconButton(
        icon=ft.Icons.PLAY_ARROW,
        icon_size=30,
        icon_color=theme.ACCENT,
        tooltip=translate("common.play"),
        disabled=True,
    )

    position_slider = ft.Slider(
        min=0,
        max=1,
        value=0,
        active_color=theme.ACCENT,
        inactive_color=theme.BUTTON,
        disabled=True,
    )

    volume_label = ft.Text(
        f"{volume:g}%",
        color=theme.ACCENT,
        size=12,
        weight=ft.FontWeight.BOLD,
    )

    volume_slider = ft.Slider(
        min=0,
        max=100,
        value=volume,
        divisions=100,
        active_color=theme.ACCENT,
        inactive_color=theme.BUTTON,
        disabled=disabled,
    )

    async def update_display_clock():
        nonlocal display_position

        if loop:
            return

        while is_playing and not has_completed:
            if not is_seeking:
                elapsed = time.monotonic() - clock_started_at

                display_position = min(
                    clock_position + elapsed,
                    duration,
                )

                current_time.value = format_time(display_position)
                position_slider.value = display_position

                current_time.update()
                position_slider.update()

            await asyncio.sleep(0.05)

    async def handle_play(e=None):
        nonlocal is_playing, has_completed, completion_pending
        nonlocal clock_position, clock_started_at

        completion_pending = False

        if not loaded:
            return

        has_completed = False

        await video.play()

        clock_position = current_position
        clock_started_at = time.monotonic()
        is_playing = True

        asyncio.create_task(update_display_clock())

        play_button.icon = ft.Icons.PAUSE
        play_button.tooltip = translate("common.pause")
        play_button.update()

    async def handle_pause(e=None):
        nonlocal is_playing

        if not loaded:
            return

        await video.pause()

        is_playing = False
        play_button.icon = ft.Icons.PLAY_ARROW
        play_button.tooltip = translate("common.play")
        play_button.update()

    async def handle_play_pause(e):
        if is_playing:
            await handle_pause()
        else:
            await handle_play()

    async def handle_stop(e):
        nonlocal is_playing, current_position, has_completed
        nonlocal display_position, clock_position, clock_started_at
        nonlocal completion_pending

        if not loaded:
            return

        await video.pause()
        await video.seek(ft.Duration(seconds=0))

        has_completed = False
        is_playing = False
        completion_pending = False
        current_position = 0.0
        display_position = 0.0
        clock_position = 0.0
        clock_started_at = time.monotonic()

        play_button.icon = ft.Icons.PLAY_ARROW
        play_button.tooltip = translate("common.play")

        current_time.value = format_time(0)
        position_slider.value = 0

        play_button.update()
        current_time.update()
        position_slider.update()

    def handle_position_change(e):
        nonlocal current_position, display_position

        new_position = e.data.in_milliseconds / 1000
        new_position = max(0.0, new_position)

        if duration > 0:
            new_position = min(new_position, duration)

        if has_completed:
            return

        current_position = new_position

        if loop:
            display_position = new_position

            current_time.value = format_time(new_position)
            position_slider.value = new_position

            current_time.update()
            position_slider.update()

        if on_position_change:
            on_position_change(current_position)

    def handle_duration_change(e):
        nonlocal duration, loaded

        duration = e.data.in_milliseconds / 1000
        loaded = duration > 0

        position_slider.max = max(duration, 1)
        position_slider.value = min(current_position, duration)

        duration_text.value = format_time(duration)

        status_text.value = translate("audio_audio_player.ready_to_play")
        status_text.color = theme.ACCENT

        play_button.disabled = disabled or not loaded
        position_slider.disabled = disabled or not loaded

        duration_text.update()
        position_slider.update()
        status_text.update()
        play_button.update()

        

    async def handle_seek(e):
        nonlocal current_position
        nonlocal display_position, clock_position, clock_started_at

        if not loaded:
            return

        new_position = max(
            0,
            min(float(e.control.value), duration),
        )

        await video.seek(
            ft.Duration(
                milliseconds=int(new_position * 1000)
            )
        )

        current_position = new_position

        display_position = new_position
        clock_position = new_position
        clock_started_at = time.monotonic()

        current_time.value = format_time(current_position)
        current_time.update()

    def handle_slider_change_start(e):
        nonlocal is_seeking
        is_seeking = True

    def handle_slider_change(e):
        value = float(e.control.value or 0)

        current_time.value = format_time(value)
        current_time.update()

    def handle_slider_change_end(e):
        nonlocal is_seeking

        is_seeking = False

        if video is not None:
            e.control.page.run_task(handle_seek, e)

    def handle_volume_change(e):
        value = float(e.control.value)

        video.volume = value
        video.update()

        volume_label.value = f"{value:g}%"
        volume_label.update()

    async def handle_complete(e):
        nonlocal is_playing, current_position
        nonlocal has_completed, display_position
        nonlocal completion_pending
        nonlocal clock_position, clock_started_at

        completed = await video.is_completed()

        if not completed or has_completed or completion_pending:
            return

        if loop:
            return

        completion_pending = True

        elapsed = time.monotonic() - clock_started_at

        predicted_position = min(
            clock_position + elapsed,
            duration,
        )

        remaining = max(0, duration - predicted_position)

        if remaining > 0:
            await asyncio.sleep(remaining)

        # The playback may have been stopped in the meantime.
        if not completion_pending:
            return

        completion_pending = False
        has_completed = True
        is_playing = False

        current_position = duration
        display_position = duration

        position_slider.value = duration
        current_time.value = format_time(duration)

        play_button.icon = ft.Icons.PLAY_ARROW
        play_button.tooltip = translate("common.play")

        position_slider.update()
        current_time.update()
        play_button.update()

    def handle_error(e):
        status_text.value = translate("audio_audio_player.audio_error_data", data=e.data)
        status_text.color = ft.Colors.RED

        status_text.update()

        if on_error:
            on_error(e.data)

    play_button.on_click = handle_play_pause

    position_slider.on_change_start = handle_slider_change_start
    position_slider.on_change = handle_slider_change
    position_slider.on_change_end = handle_slider_change_end

    volume_slider.on_change = handle_volume_change

    video = ftv.Video(
        width=1,
        height=1,
        autoplay=False,
        volume=volume,
        controls=None,
        playlist=[
            ftv.VideoMedia(audio_source)
        ] if audio_source else [],
        playlist_mode=(
            ftv.PlaylistMode.SINGLE
            if loop
            else ftv.PlaylistMode.NONE
        ),
        on_position_change=handle_position_change,
        on_duration_change=handle_duration_change,
        on_complete=handle_complete,
        on_error=handle_error,
    )

    if not audio_source:
        status_text.value = translate("audio_audio_player.select_an_audio_file_to_begin")
    else:
        status_text.value = translate("audio_audio_player.loading_audio")

    playback_buttons = ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=18,
        controls=[
            ft.IconButton(
                icon=ft.Icons.STOP,
                icon_color=theme.MUTED,
                tooltip=translate("common.stop"),
                disabled=disabled or not audio_source,
                on_click=handle_stop,
            ),
            play_button,
        ],
    )

    return ft.Column(
        spacing=12,
        controls=[
            video,

            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(
                        filename or translate("audio_audio_player.no_audio_selected"),
                        color=theme.TEXT,
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        expand=True,
                    ),

                    ft.Row(
                        spacing=8,
                        controls=[
                            current_time,
                            ft.Text("/", color=theme.MUTED, size=13),
                            duration_text,
                        ],
                    ),
                ],
            ),

            position_slider,

            playback_buttons,

            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        translate("common.volume"),
                        color=theme.MUTED,
                        size=12,
                    ),
                    volume_label,
                ],
            ),

            volume_slider,

            ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[status_text],
            ),
        ],
    )