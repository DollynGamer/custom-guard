import flet as ft

from core.localization_manager import translate
import theme


def make_audio_editor(value, disabled=False, on_change=None, on_play=None, on_pause=None, on_stop=None, on_volume_change=None):
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not isinstance(value[0], str)
        or isinstance(value[1], bool)
        or not isinstance(value[1], (int, float))
        or not 0 <= value[1] <= 1
    ):
        return ft.Text(
            translate("properties_audio_editors.invalid_audio_configuration"),
            color=ft.Colors.RED,
            size=12,
        )

    filename, volume = value

    filename_field = ft.TextField(
        value=filename,
        label=translate("properties_audio_editors.audio_filename"),
        hint_text=translate("properties_audio_editors.example_ogg"),
        disabled=disabled,
        dense=True,
        text_size=14,
        border_color=theme.BUTTON,
        focused_border_color=theme.ACCENT,
        color=theme.TEXT,
        expand=True,
        label_style=ft.TextStyle(
            color=theme.MUTED,
        ),
    )

    volume_label = ft.Text(
        f"{volume * 100:g}%",
        color=theme.ACCENT,
        size=13,
        weight=ft.FontWeight.BOLD,
    )

    def notify_change(new_filename=None, new_volume=None):
        nonlocal filename, volume

        if new_filename is not None:
            filename = new_filename

        if new_volume is not None:
            volume = new_volume

        if on_change:
            on_change([filename, volume])

    def handle_filename_change(e):
        notify_change(new_filename=e.control.value)

    def handle_volume_change(e):
        nonlocal volume

        volume = round(e.control.value, 2)

        volume_label.value = f"{volume * 100:g}%"

        notify_change(new_volume=volume)

        if on_volume_change:
            on_volume_change(filename, volume)

        volume_label.update()

    async def handle_play(e):
        if on_play:
            await on_play(filename, volume)

    async def handle_pause(e):
        if on_pause:
            await on_pause()

    async def handle_stop(e):
        if on_stop:
            await on_stop()

    filename_field.on_change = handle_filename_change

    volume_slider = ft.Slider(
        min=0,
        max=1,
        divisions=100,
        value=volume,
        active_color=theme.ACCENT,
        inactive_color=theme.BUTTON,
        disabled=disabled,
        on_change=handle_volume_change,
    )

    playback_buttons = ft.Row(
        spacing=8,
        alignment=ft.MainAxisAlignment.CENTER,
        controls=[
            ft.Button(
                content=translate("common.play"),
                icon=ft.Icons.PLAY_ARROW,
                disabled=disabled,
                on_click=handle_play,
            ),
            ft.Button(
                content=translate("common.pause"),
                icon=ft.Icons.PAUSE,
                disabled=disabled,
                on_click=handle_pause,
            ),
            ft.Button(
                content=translate("common.stop"),
                icon=ft.Icons.STOP,
                disabled=disabled,
                on_click=handle_stop,
            ),
        ],
    )

    return ft.Column(
        spacing=10,
        controls=[
            filename_field,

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
            playback_buttons,
        ],
    )


def make_music_list_editor(value, disabled=False, on_change=None, on_play=None, on_pause=None, on_stop=None, loop_cache=None):
    if not isinstance(value, list):
        return ft.Text(
            translate("properties_audio_editors.invalid_music_list_configuration"),
            color=ft.Colors.RED,
            size=12,
        )

    music_items = []

    for item in value:
        if not isinstance(item, list) or len(item) not in (5, 6):
            return ft.Text(
                translate("properties_audio_editors.invalid_music_entry_configuration"),
                color=ft.Colors.RED,
                size=12,
            )

        if not all(isinstance(item[i], str) for i in (0, 1, 3, 4)):
            return ft.Text(
                translate("properties_audio_editors.invalid_music_entry_fields"),
                color=ft.Colors.RED,
                size=12,
            )

        if (
            isinstance(item[2], bool)
            or not isinstance(item[2], (int, float))
        ):
            return ft.Text(
                translate("properties_audio_editors.invalid_bpm_value"),
                color=ft.Colors.RED,
                size=12,
            )

        if len(item) == 6 and item[5] is not None:
            if (
                not isinstance(item[5], list)
                or len(item[5]) != 2
                or any(
                    isinstance(v, bool) or not isinstance(v, (int, float))
                    for v in item[5]
                )
            ):
                return ft.Text(
                    translate("properties_audio_editors.invalid_loop_configuration"),
                    color=ft.Colors.RED,
                    size=12,
                )

        music_items.append(list(item))

    if loop_cache is None:
        loop_cache = []

    # keep loop values in memory, even when disabled
    while len(loop_cache) < len(music_items):
        index = len(loop_cache)
        item = music_items[index]

        loop_cache.append(
            list(item[5])
            if len(item) == 6 and item[5] is not None
            else [0, 0]
        )

    del loop_cache[len(music_items):]

    def notify_change():
        if on_change:
            on_change([
                list(item)
                for item in music_items
            ])

    music_column = ft.Column(
        spacing=12,
    )

    
    def make_music_card(index):
        item = music_items[index]

        name, filename, bpm, original_name, source = item[:5]

        loop_enabled = (
            len(item) == 6
            and item[5] is not None
        )

        name_field = ft.TextField(
            value=name,
            label=translate("properties_audio_editors.display_name"),
            disabled=disabled,
            dense=True,
            text_size=14,
            expand=True,
            border_color=theme.ACCENT,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
        )

        filename_field = ft.TextField(
            value=filename,
            label=translate("properties_audio_editors.audio_filename"),
            hint_text=translate("properties_audio_editors.example_ogg"),
            disabled=disabled,
            dense=True,
            text_size=14,
            expand=True,
            border_color=theme.ACCENT,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
        )

        bpm_field = ft.TextField(
            value=str(bpm),
            label=translate("properties_audio_editors.bpm"),
            keyboard_type=ft.KeyboardType.NUMBER,
            disabled=disabled,
            dense=True,
            text_size=14,
            border_color=theme.ACCENT,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
            input_filter=ft.InputFilter(
                allow=True,
                regex_string=r"^[0-9]*\.?[0-9]*$",
                replacement_string="",
            ),
        )

        original_field = ft.TextField(
            value=original_name,
            label=translate("properties_audio_editors.original_name"),
            disabled=disabled,
            dense=True,
            text_size=14,
            expand=True,
            border_color=theme.ACCENT,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
        )

        source_field = ft.TextField(
            value=source,
            label=translate("properties_audio_editors.original_source"),
            disabled=disabled,
            dense=True,
            text_size=14,
            expand=True,
            border_color=theme.ACCENT,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
        )

        card_title = ft.Text(
            f"{name or translate("properties_audio_editors.new_music")} - {original_name or translate("properties_audio_editors.untitled")}",
            color=theme.TEXT,
            size=15,
            weight=ft.FontWeight.BOLD,
            expand=True,
        )

        def update_field(position, new_value):
            music_items[index][position] = new_value
            notify_change()

            if position in (0, 3):
                card_title.value = (
                    f"{music_items[index][0] or translate("properties_audio_editors.new_music")} - "
                    f"{music_items[index][3] or translate("properties_audio_editors.untitled")}"
                )
                card_title.update()

        name_field.on_change = lambda e: update_field(0, e.control.value)
        filename_field.on_change = lambda e: update_field(1, e.control.value)
        original_field.on_change = lambda e: update_field(3, e.control.value)
        source_field.on_change = lambda e: update_field(4, e.control.value)


        def handle_bpm_change(e):
            try:
                new_value = float(e.control.value)

                if new_value < 0:
                    new_value = 0
                    e.control.value = "0"

                if new_value.is_integer():
                    new_value = int(new_value)

                music_items[index][2] = new_value
                e.control.error_text = None
                notify_change()

            except ValueError:
                e.control.error_text = translate("properties_audio_editors.enter_a_valid_bpm")

            e.control.update()


        bpm_field.on_change = handle_bpm_change

        loop_start = ft.TextField(
            value=str(loop_cache[index][0]),
            label=translate("properties_audio_editors.loop_start"),
            disabled=disabled or not loop_enabled,
            dense=True,
            text_size=14,
            expand=True,
            border_color=theme.ACCENT,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
            input_filter=ft.InputFilter(
                allow=True,
                regex_string=r"^[0-9]*\.?[0-9]*$",
                replacement_string="",
            ),
        )

        loop_end = ft.TextField(
            value=str(loop_cache[index][1]),
            label=translate("properties_audio_editors.loop_end"),
            disabled=disabled or not loop_enabled,
            dense=True,
            text_size=14,
            expand=True,
            border_color=theme.ACCENT,
            focused_border_color=theme.ACCENT,
            cursor_color=theme.ACCENT,
            label_style=ft.TextStyle(
                color=theme.MUTED,
            ),
            input_filter=ft.InputFilter(
                allow=True,
                regex_string=r"^[0-9]*\.?[0-9]*$",
                replacement_string="",
            ),
        )

        def update_loop(position, field, e):
            try:
                new_value = max(0, float(e.control.value))

                if new_value.is_integer():
                    new_value = int(new_value)

                loop_cache[index][position] = new_value
                field.error_text = None

                if loop_enabled:
                    music_items[index][5] = list(loop_cache[index])

                notify_change()

            except ValueError:
                field.error_text = translate("common.enter_a_valid_number")

            field.update()

        loop_start.on_change = lambda e: update_loop(0, loop_start, e)
        loop_end.on_change = lambda e: update_loop(1, loop_end, e)

        loop_switch = ft.Switch(
            value=loop_enabled,
            active_color=theme.ACCENT,
            disabled=disabled,
        )

        def handle_loop_toggle(e):
            if e.control.value:
                if len(music_items[index]) == 5:
                    music_items[index].append(list(loop_cache[index]))
                else:
                    music_items[index][5] = list(loop_cache[index])
            else:
                music_items[index][5] = None

            loop_start.disabled = disabled or not e.control.value
            loop_end.disabled = disabled or not e.control.value

            loop_start.update()
            loop_end.update()

            notify_change()

        loop_switch.on_change = handle_loop_toggle

        async def handle_play(e):
            if on_play:
                await on_play(filename, 1.0)

        async def handle_pause(e):
            if on_pause:
                await on_pause()

        async def handle_stop(e):
            if on_stop:
                await on_stop()

        playback_buttons = ft.Row(
            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Button(
                    content=translate("common.play"),
                    icon=ft.Icons.PLAY_ARROW,
                    disabled=disabled,
                    on_click=handle_play,
                ),
                ft.Button(
                    content=translate("common.pause"),
                    icon=ft.Icons.PAUSE,
                    disabled=disabled,
                    on_click=handle_pause,
                ),
                ft.Button(
                    content=translate("common.stop"),
                    icon=ft.Icons.STOP,
                    disabled=disabled,
                    on_click=handle_stop,
                ),
            ],
        )

        def move_music(direction):
            new_index = index + direction

            if not 0 <= new_index < len(music_items):
                return

            music_items[index], music_items[new_index] = (
                music_items[new_index],
                music_items[index],
            )

            loop_cache[index], loop_cache[new_index] = (
                loop_cache[new_index],
                loop_cache[index],
            )

            render_music_list(update=True)
            notify_change()

        def remove_music(e):
            music_items.pop(index)
            loop_cache.pop(index)

            render_music_list(update=True)
            notify_change()

        header = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                card_title,
                ft.Row(
                    spacing=0,
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.ARROW_UPWARD,
                            icon_color=theme.MUTED,
                            disabled=disabled or index == 0,
                            on_click=lambda e: move_music(-1),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.ARROW_DOWNWARD,
                            icon_color=theme.MUTED,
                            disabled=disabled or index == len(music_items) - 1,
                            on_click=lambda e: move_music(1),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_color=ft.Colors.RED,
                            disabled=disabled,
                            on_click=remove_music,
                        ),
                    ],
                ),
            ],
        )

        fields_grid = ft.Column(
            spacing=12,
            controls=[
                ft.Row(
                    spacing=16,
                    controls=[
                        ft.Column(
                            expand=True,
                            spacing=8,
                            controls=[
                                name_field,
                                source_field,
                            ],
                        ),
                        ft.Column(
                            expand=True,
                            spacing=8,
                            controls=[
                                filename_field,
                                original_field,
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            content=bpm_field,
                            width=220,
                        ),
                    ],
                ),
            ],
        )

        loop_section = ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(
                            translate("properties_audio_editors.loop"),
                            color=theme.TEXT,
                            weight=ft.FontWeight.BOLD,
                        ),
                        loop_switch,
                    ],
                ),
                ft.Row(
                    spacing=12,
                    controls=[
                        loop_start,
                        loop_end,
                    ],
                ),
            ],
        )

        return ft.Container(
            padding=16,
            bgcolor=theme.BORDER,
            border_radius=10,
            border=ft.Border.all(1, theme.BUTTON),
            content=ft.Column(
                spacing=14,
                controls=[
                    header,
                    fields_grid,
                    ft.Divider(color=theme.BUTTON, height=1),
                    loop_section,
                    playback_buttons,
                ],
            ),
        )


    def render_music_list(update=False):
        music_column.controls = [
            make_music_card(i)
            for i in range(len(music_items))
        ]

        music_column.controls.append(
            ft.Button(
                translate("properties_audio_editors.add_music"),
                icon=ft.Icons.ADD,
                on_click=add_music,
                disabled=disabled,
            )
        )

        if update:
            music_column.update()

    def add_music(e):
        music_items.append(["", "", 120, "", "", None])
        loop_cache.append([0, 0])

        render_music_list(update=True)
        notify_change()

    render_music_list()

    return music_column