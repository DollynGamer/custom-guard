import asyncio
import flet as ft
import flet_video as ftv



class AudioManager:
    def __init__(self, page: ft.Page):
        self.page = page

        self.tracks = []
        self.current_index = -1

        self.is_playing = False
        self.loop_current = False
        self.is_changing_playlist = False
        self.on_state_change = None

        self.position = 0.0
        self.duration = 0.0
        self.volume = 60.0
        self._fade_generation = 0
        self._playback_generation = 0
        self._playback_target = False

        self.on_change = None
        self.on_position_change = None

        self.video = ftv.Video(
            width=1,
            height=1,
            autoplay=False,
            controls=None,
            volume=self.volume,
            playlist=[],
            playlist_mode=ftv.PlaylistMode.NONE,
            on_track_change=self._handle_track_change,
            on_position_change=self._handle_position_change,
            on_duration_change=self._handle_duration_change,
            on_complete=self._handle_complete,
            on_error=self._handle_error,
        )

        page.overlay.append(self.video)

    def _notify_change(self):
        if self.on_change:
            self.on_change()

        if self.on_state_change:
            self.on_state_change()

    def _handle_track_change(self, e):
        self.current_index = int(e.data)
        self.position = 0.0
        self.duration = 0.0
        self._notify_change()

    def _handle_position_change(self, e):
        position = e.data.in_milliseconds / 1000

        self.position = max(0.0, position)

        if self.duration > 0:
            self.position = min(self.position, self.duration)

        if self.on_position_change:
            self.on_position_change()

    def _handle_duration_change(self, e):
        self.duration = e.data.in_milliseconds / 1000
        self._notify_change()

    def _handle_complete(self, e):
        if self.loop_current:
            return

        if self.current_index == len(self.tracks) - 1:
            self.page.run_task(self.play_track, 0)

    def _handle_error(self, e):
        self.is_playing = False
        print(f"Audio error: {e.data}")
        self._notify_change()

    async def set_playlist(self, tracks):
        await self.video.pause()

        self.is_playing = False
        self.tracks = tracks
        self.current_index = -1
        self.position = 0.0
        self.duration = 0.0
        self._playback_generation += 1
        self._playback_target = False
        self.cancel_fade()

        self.video.autoplay = False
        self.video.playlist = [
            ftv.VideoMedia(track["file"])
            for track in tracks
        ]
        self.video.playlist_mode = ftv.PlaylistMode.NONE

        await self.video.pause()

        self._notify_change()

    async def play(self, fade=True):
        if not self.tracks:
            return

        self._playback_generation += 1
        generation = self._playback_generation
        self._playback_target = True

        if not self.is_playing:
            self.cancel_fade()

            self.video.volume = 0.0 if fade else self.volume
            self.video.update()

            if self.current_index < 0:
                await self.play_track(0)
            else:
                await self.video.play()

                self.is_playing = True
                self._notify_change()

        if fade and generation == self._playback_generation:
            await self.fade_volume(self.volume)

    async def pause(self, fade=True):
        self._playback_generation += 1
        generation = self._playback_generation
        self._playback_target = False

        if not self.is_playing:
            self.cancel_fade()
            return

        if not fade:
            self.cancel_fade()

            await self.video.pause()

            self.video.volume = self.volume
            self.video.update()

            self.is_playing = False
            self._notify_change()
            return

        completed = await self.fade_volume(0.0)

        if not completed or generation != self._playback_generation:
            return

        await self.video.pause()

        self.is_playing = False
        self._notify_change()

    async def toggle_play(self, fade=True):
        if self._playback_target:
            await self.pause(fade=fade)
        else:
            await self.play(fade=fade)

    async def play_track(self, index):
        if not self.tracks:
            return

        if index < 0 or index >= len(self.tracks):
            return

        if index == self.current_index:
            await self.video.seek(ft.Duration(milliseconds=0))
            self.position = 0.0

            await self.video.play()
            self.is_playing = True
            self._notify_change()
            return

        self.current_index = index
        self.position = 0.0
        self.duration = 0.0
        self._playback_generation += 1
        self._playback_target = True
        self.cancel_fade()

        self.video.volume = self.volume
        self.video.update()

        await self.video.jump_to(index)
        await self.video.play()

        self.is_playing = True
        self._notify_change()

    async def next_track(self):
        if not self.tracks:
            return

        next_index = self.current_index + 1

        if next_index >= len(self.tracks):
            next_index = 0

        await self.play_track(next_index)

    async def previous_track(self):
        if not self.tracks:
            return

        previous_index = self.current_index - 1

        if previous_index < 0:
            previous_index = len(self.tracks) - 1

        await self.play_track(previous_index)

    def set_loop(self, enabled):
        self.loop_current = enabled

        self.video.playlist_mode = (
            ftv.PlaylistMode.SINGLE
            if enabled
            else ftv.PlaylistMode.NONE
        )

        self._notify_change()

    def set_volume(self, value):
        self.volume = max(0.0, min(100.0, float(value)))
        self.video.volume = self.volume
        self.video.update()

    async def seek(self, seconds):
        seconds = max(0.0, min(float(seconds), self.duration))

        await self.video.seek(
            ft.Duration(
                milliseconds=int(seconds * 1000)
            )
        )

        self.position = seconds
        self._notify_change()

    @property
    def current_track(self):
        if 0 <= self.current_index < len(self.tracks):
            return self.tracks[self.current_index]

        return None

    async def fade_volume(self, target_volume, duration=0.8, steps=20):
        self._fade_generation += 1
        generation = self._fade_generation

        start_volume = float(self.video.volume)
        target_volume = max(0.0, min(100.0, float(target_volume)))

        interval = duration / steps

        for step in range(1, steps + 1):
            if generation != self._fade_generation:
                return False

            progress = step / steps

            current_volume = (
                start_volume
                + (target_volume - start_volume) * progress
            )

            self.video.volume = current_volume
            self.video.update()

            await asyncio.sleep(interval)

        return True

    def cancel_fade(self):
        self._fade_generation += 1