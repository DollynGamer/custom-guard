from io import BytesIO
from pathlib import Path
import flet as ft
from PIL import Image, ImageFont

import theme
from core.localization_manager import translate

ASSETS_ROOT = Path(__file__).resolve().parent.parent / "assets"
DIALOG_PATH = ASSETS_ROOT / "dialog"

TEXTBOX_MAIN = DIALOG_PATH / "TextBox_0.png"
TEXTBOX_NAME = DIALOG_PATH / "TextBox_1.png"
DIALOG_FONT = DIALOG_PATH / "Frickbears-Regular.ttf"

FONT_FAMILY = "Frickbears"

# original sprites are 64x64
SLICE = 8

PREVIEW_WIDTH = 1320
PREVIEW_HEIGHT = 218

MAIN_BOX_HEIGHT = 106
MAIN_BOX_TOP = 104

NAME_BOX_HEIGHT = 38
NAME_BOX_TOP = 78
NAME_MIN_WIDTH = 75
NAME_MAX_WIDTH = 320

# text positioning inside the original sprites
MAIN_TEXT_LEFT = 19
MAIN_TEXT_TOP = MAIN_BOX_TOP + 15
MAIN_TEXT_HORIZONTAL_PADDING = 38

NAME_TEXT_LEFT = 13
NAME_TEXT_TOP = NAME_BOX_TOP + 5


def register_dialogue_font(page):
    # register the original dialogue font with Flet

    if not DIALOG_FONT.is_file():
        raise FileNotFoundError(
            translate("dialogue_preview.dialogue_font_not_found_dialog_font", DIALOG_FONT=DIALOG_FONT)
        )

    fonts = dict(page.fonts or {})
    fonts[FONT_FAMILY] = str(DIALOG_FONT)

    page.fonts = fonts


def measure_name_width(name):
    # measure a speaker name using the original font

    try:
        font = ImageFont.truetype(
            str(DIALOG_FONT),
            size=18,
        )

        bounds = font.getbbox(name)
        text_width = bounds[2] - bounds[0]

    except (OSError, ValueError):
        text_width = len(name) * 11

    width = text_width + 38

    return max(
        NAME_MIN_WIDTH,
        min(NAME_MAX_WIDTH, width),
    )


def tile_region(destination, source, box):
    # repeat a source region without stretching its pixels."""

    left, top, right, bottom = box

    region_width, region_height = source.size

    if region_width <= 0 or region_height <= 0:
        return

    for y in range(top, bottom, region_height):
        for x in range(left, right, region_width):
            remaining_width = right - x
            remaining_height = bottom - y

            patch = source.crop((
                0,
                0,
                min(region_width, remaining_width),
                min(region_height, remaining_height),
            ))

            destination.paste(patch, (x, y))


def make_nine_slice(source_path, width, height):
    # create a 9slice PNG in memory

    width = int(width)
    height = int(height)

    if width < SLICE * 2 or height < SLICE * 2:
        raise ValueError(translate("dialogue_preview.nine_slice_target_is_too_small"))

    with Image.open(source_path) as original:
        source = original.convert("RGBA")

    source_width, source_height = source.size

    if source.size != (64, 64):
        raise ValueError(
            translate("dialogue_preview.expected_a_64x64_sprite_name", name=source_path.name)
        )

    s = SLICE

    x_regions = [
        (0, s),
        (s, source_width - s),
        (source_width - s, source_width),
    ]

    y_regions = [
        (0, s),
        (s, source_height - s),
        (source_height - s, source_height),
    ]

    target_x = [
        (0, s),
        (s, width - s),
        (width - s, width),
    ]

    target_y = [
        (0, s),
        (s, height - s),
        (height - s, height),
    ]

    result = Image.new(
        "RGBA",
        (width, height),
        (0, 0, 0, 0),
    )

    for row in range(3):
        for column in range(3):
            sx0, sx1 = x_regions[column]
            sy0, sy1 = y_regions[row]

            tx0, tx1 = target_x[column]
            ty0, ty1 = target_y[row]

            region = source.crop((
                sx0,
                sy0,
                sx1,
                sy1,
            ))

            tile_region(
                result,
                region,
                (tx0, ty0, tx1, ty1),
            )

    output = BytesIO()
    result.save(output, format="PNG")

    return output.getvalue()


def make_character_controls(text):
    controls = []

    for character in text:
        controls.append(
            ft.Text(
                character,
                font_family=FONT_FAMILY,
                color=theme.DIALOG_TEXT,
                size=18,
                no_wrap=True,
            )
        )

    return controls


def make_dialogue_preview(speaker, dialogue_text, project_path=None, width=PREVIEW_WIDTH, text_control=None):
    # build the frickbears dialogue preview
    # the nameplate is drawn behind the main dialogue box
    # TalkSprites will be controlled by actor commands

    speaker = str(speaker or "").strip()
    dialogue_text = str(dialogue_text or "")

    width = max(300, int(width))

    main_image = make_nine_slice(
        TEXTBOX_MAIN,
        width,
        MAIN_BOX_HEIGHT,
    )

    controls = []

    if speaker:
        name_width = measure_name_width(speaker)

        name_image = make_nine_slice(
            TEXTBOX_NAME,
            name_width,
            NAME_BOX_HEIGHT,
        )

        controls.extend([
            ft.Container(
                left=0,
                top=NAME_BOX_TOP,
                width=name_width,
                height=NAME_BOX_HEIGHT,
                content=ft.Image(
                    src=name_image,
                    width=name_width,
                    height=NAME_BOX_HEIGHT,
                    fit=ft.BoxFit.FILL,
                ),
            ),
            ft.Container(
                left=NAME_TEXT_LEFT,
                top=NAME_TEXT_TOP,
                width=name_width - 26,
                height=20,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(
                    speaker,
                    font_family=FONT_FAMILY,
                    color=theme.DIALOG_NAME,
                    size=18,
                    no_wrap=True,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    text_align=ft.TextAlign.CENTER,
                ),
            ),
        ])

    if text_control is None:
        text_control = ft.Row(
            controls=make_character_controls(dialogue_text),
            spacing=0,
            wrap=True,
            run_spacing=0,
        )

    controls.extend([
        ft.Container(
            left=0,
            top=MAIN_BOX_TOP,
            width=width,
            height=MAIN_BOX_HEIGHT,
            content=ft.Image(
                src=main_image,
                width=width,
                height=MAIN_BOX_HEIGHT,
                fit=ft.BoxFit.FILL,
            ),
        ),
        ft.Container(
            left=MAIN_TEXT_LEFT,
            top=MAIN_TEXT_TOP,
            width=width - MAIN_TEXT_HORIZONTAL_PADDING,
            height=MAIN_BOX_HEIGHT - 27,
            content=text_control,
        ),
    ])

    return ft.Container(
        width=width,
        height=PREVIEW_HEIGHT,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        content=ft.Stack(
            width=width,
            height=PREVIEW_HEIGHT,
            controls=controls,
        ),
    )