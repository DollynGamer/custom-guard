from pathlib import Path

import flet as ft

import theme
from core.character_manager import get_character_icon as get_guard_icon, UNKNOWN_ICON, ASSETS_ROOT
from core.localization_manager import translate

ANIMATRONICS_ICONS = {
    "balloon boy": "balloon_boy.png",
    "withered bonnie": "withered_bonnie.png",
    "dreadbear": "dreadbear.png",
    "upgrade cadet": "cadet.png",
    "psy friend fredbear": "psy.png",
    "helpy": "helpy.png",
    "cassidy": "cassidy.png",
    "molten freddy": "molten_freddy.png",
    "circus baby": "circus_baby.png",
    "animdude": "animdude.png",
    "popgoes": "popgoes.png",
    "rodney": "rodney.png"
}


def get_speaker_icon(speaker, project_path):
    project_path = Path(project_path)
    project_name = project_path.name

    normalized = (
        " ".join(speaker.strip().casefold().split())
        if isinstance(speaker, str)
        else ""
    )

    if normalized in ("self", project_name.casefold()):
        icon_path = project_path / "icon.png"

    else:
        animatronic_icon = ANIMATRONICS_ICONS.get(normalized)

        if animatronic_icon:
            icon_path = (
                ASSETS_ROOT
                / "characters"
                / "animatronics"
                / animatronic_icon
            )
        else:
            icon_path = get_guard_icon(speaker)

    if not Path(icon_path).is_file():
        icon_path = UNKNOWN_ICON

    return ft.Image(
        src=str(icon_path),
        width=38,
        height=38,
        fit=ft.BoxFit.CONTAIN,
    )


def make_dialogue_single_editor(
    project_path,
    value,
    on_change,
    disabled=False,
):
    field = ft.TextField(
        value=value if isinstance(value, str) else str(value),
        disabled=disabled,
        dense=True,
        multiline=True,
        min_lines=2,
        max_lines=5,
        text_size=14,
        expand=True,
        on_change=lambda e: on_change(e.control.value),
        border_color=theme.BORDER,
        focused_border_color=theme.ACCENT,
        cursor_color=theme.ACCENT,
    )

    return field


def make_dialogue_list_editor(page, project_path, value, on_change, disabled=False):
    lines = [
        list(line)
        for line in value
        if isinstance(line, (list, tuple)) and len(line) >= 2
    ]
    
    project_name = Path(project_path).name


    def normalize_speaker_for_save(speaker):
        if not isinstance(speaker, str):
            return speaker

        if speaker.strip().casefold() == "self":
            return project_name

        return speaker


    editor_column = ft.Column(
        spacing=10,
    )

    def emit_change():
        on_change([
            [
                line[0],
                normalize_speaker_for_save(line[1]),
            ]
            for line in lines
        ])

    def move_line(index, direction):
        new_index = index + direction

        if not 0 <= new_index < len(lines):
            return

        lines.insert(
            new_index,
            lines.pop(index),
        )

        render_lines()
        emit_change()

    def remove_line(index):
        lines.pop(index)
        render_lines()
        emit_change()

    def add_line(e=None):
        lines.append(["", "Self"])
        render_lines()
        emit_change()

    def update_speaker(line, new_value, icon_container):
        line[1] = new_value

        icon_container.content = get_speaker_icon(
            new_value,
            project_path,
        )

        icon_container.update()

        emit_change()

    def render_lines():
        editor_column.controls.clear()

        if not lines:
            editor_column.controls.append(
                ft.Container(
                    padding=16,
                    border_radius=8,
                    bgcolor=theme.BORDER,
                    content=ft.Text(
                        translate("properties_dialogue_editors.no_dialogue_lines_yet"),
                        color=theme.TEXT,
                        size=12,
                    ),
                )
            )

        for index, line in enumerate(lines):
            text_value = line[0]
            speaker_value = line[1]

            text_field = ft.TextField(
                value=str(text_value),
                hint_text=translate("properties_dialogue_editors.dialogue_text"),
                disabled=disabled,
                multiline=True,
                min_lines=2,
                max_lines=5,
                dense=True,
                text_size=13,
                expand=True,
                on_change=lambda e, current=line: update_line(
                    current,
                    0,
                    e.control.value,
                ),
                border_color=theme.ACCENT,
                cursor_color=theme.ACCENT,
            )

            speaker_icon = ft.Container(
                width=38,
                height=38,
                alignment=ft.Alignment.CENTER,
                content=get_speaker_icon(
                    speaker_value,
                    project_path,
                ),
            )

            speaker_field = ft.TextField(
                value=str(speaker_value),
                hint_text=translate("properties_dialogue_editors.character"),
                disabled=disabled,
                dense=True,
                text_size=12,
                width=145,
                on_change=lambda e, current=line, icon=speaker_icon: update_speaker(
                    current,
                    e.control.value,
                    icon,
                ),
                border_color=theme.ACCENT,
                cursor_color=theme.ACCENT,
            )

            controls = [
                speaker_icon,
                ft.Column(
                    spacing=6,
                    expand=True,
                    controls=[
                        text_field,
                        speaker_field,
                    ],
                ),
            ]

            if not disabled:
                controls.append(
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.ARROW_UPWARD,
                                icon_size=17,
                                tooltip=translate("common.move_up"),
                                disabled=(index == 0),
                                on_click=lambda e, i=index: move_line(
                                    i,
                                    -1,
                                ),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.ARROW_DOWNWARD,
                                icon_size=17,
                                tooltip=translate("common.move_down"),
                                disabled=(index == len(lines) - 1),
                                on_click=lambda e, i=index: move_line(
                                    i,
                                    1,
                                ),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_size=17,
                                icon_color=ft.Colors.RED_400,
                                tooltip=translate("properties_dialogue_editors.remove_line"),
                                on_click=lambda e, i=index: remove_line(i),
                            ),
                        ],
                    )
                )

            editor_column.controls.append(
                ft.Container(
                    padding=10,
                    border_radius=8,
                    bgcolor=theme.BORDER,
                    content=ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=controls,
                    ),
                )
            )

        if not disabled:
            editor_column.controls.append(
                ft.Button(
                    content=ft.Row(
                        spacing=6,
                        tight=True,
                        controls=[
                            ft.Icon(
                                ft.Icons.ADD,
                                size=16,
                            ),
                            ft.Text(translate("properties_dialogue_editors.add_dialogue_line")),
                        ],
                    ),
                    on_click=add_line,
                )
            )

        page.update()

    def update_line(line, position, new_value):
        line[position] = new_value
        emit_change()

    render_lines()

    return editor_column