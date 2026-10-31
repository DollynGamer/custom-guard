import flet as ft

from core.dialogue_scene import SceneActor
from theme import MISSING

ACTOR_WIDTH = 320
ACTOR_HEIGHT = 250


def make_actor_image(actor: SceneActor) -> ft.Control:
    # creates a preview image for a dialogue scene actor

    image_path = actor.image_path

    if not image_path.is_file():
        return ft.Container(
            width=ACTOR_WIDTH,
            height=ACTOR_HEIGHT,
            alignment=ft.Alignment.CENTER,
            content=ft.Text(
                f"Missing pose:\n{actor.sprite}_{actor.pose}.png",
                text_align=ft.TextAlign.CENTER,
                color=MISSING,
            ),
        )

    return ft.Container(
        width=ACTOR_WIDTH,
        height=ACTOR_HEIGHT,
        alignment=ft.Alignment.BOTTOM_CENTER,
        content=ft.Image(
            src=image_path.read_bytes(),
            width=ACTOR_WIDTH,
            height=ACTOR_HEIGHT,
            fit=ft.BoxFit.CONTAIN,
            gapless_playback=True,
        ),
    )


def make_actor_stage(actors):
    primary = actors.get(0)
    secondary = actors.get(1)

    def create_slot(actor):
        return ft.Container(
            width=ACTOR_WIDTH,
            height=ACTOR_HEIGHT,
            alignment=ft.Alignment.BOTTOM_CENTER,
            content=make_actor_image(actor) if actor else None,
        )

    return ft.Container(
        width=ACTOR_WIDTH * 2 + 40,
        height=ACTOR_HEIGHT,
        alignment=ft.Alignment.BOTTOM_CENTER,
        content=ft.Row(
            controls=[
                create_slot(secondary),
                create_slot(primary),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.END,
            spacing=40,
        ),
    )