from __future__ import annotations
import flet as ft

from core.dialogue_scene import SceneActor
from core.localization_manager import translate
import theme

ACTOR_WIDTH = 320
ACTOR_HEIGHT = 250


def make_actor_image(actor: SceneActor, is_focused: bool = True) -> ft.Control:
    # creates a preview image for a dialogue scene actor with focus opacity support

    actor_opacity = 1.0 if is_focused else 0.4
    image_path = actor.image_path

    if not image_path.is_file():
        return ft.Container(
            width=ACTOR_WIDTH,
            height=ACTOR_HEIGHT,
            alignment=ft.Alignment.CENTER,
            opacity=actor_opacity,
            content=ft.Text(
                translate("dialogue_actors.missing_pose_name", name=image_path.name),
                text_align=ft.TextAlign.CENTER,
                color=theme.MISSING,
            ),
        )

    is_extra = actor.pose > {
        "sTalksprites_Michael": 5,
        "sTalksprites_Vanny": 8,
    }.get(actor.sprite, 0)

    return ft.Container(
        width=ACTOR_WIDTH,
        height=ACTOR_HEIGHT,
        alignment=ft.Alignment.BOTTOM_CENTER,
        opacity=actor_opacity,
        content=ft.Image(
            src=image_path.read_bytes(),
            width=ACTOR_WIDTH,
            height=ACTOR_HEIGHT,
            fit=(
                ft.BoxFit.COVER
                if is_extra
                else ft.BoxFit.CONTAIN
            ),
            gapless_playback=True,
        ),
    )


def make_actor_stage(actors, focused_index: int | None = None):
    primary = actors.get(0)
    secondary = actors.get(1)

    def create_slot(actor, actor_index):
        if actor is None:
            return ft.Container(width=ACTOR_WIDTH, height=ACTOR_HEIGHT)

        is_focused = True
        if focused_index is not None:
            is_focused = (actor_index == focused_index)

        return ft.Container(
            width=ACTOR_WIDTH,
            height=ACTOR_HEIGHT,
            alignment=ft.Alignment.BOTTOM_CENTER,
            content=make_actor_image(actor, is_focused=is_focused),
        )

    return ft.Container(
        width=ACTOR_WIDTH * 2 + 40,
        height=ACTOR_HEIGHT,
        alignment=ft.Alignment.BOTTOM_CENTER,
        content=ft.Row(
            controls=[
                create_slot(secondary, 1),
                create_slot(primary, 0),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.END,
            spacing=40,
        ),
    )