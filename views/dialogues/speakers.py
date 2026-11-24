from core.character_manager import get_character, get_character_icon
from core.project_info import get_guard_name, get_guard_icon_path
from core.localization_manager import translate


def resolve_speaker_info(speaker, project_path):
    raw_name = (speaker or "").strip()

    # narration has no character icon or nameplate
    if not raw_name or raw_name.casefold() == "narration":
        return {
            "display_name": "",
            "icon_path": None,
            "description": translate("common.narration"),
            "show_nameplate": False,
        }

    # recognize both "Self" and the current Guard name
    guard_name = get_guard_name(project_path)

    if raw_name.casefold() in (
        "self",
        guard_name.casefold(),
    ):
        guard_icon = get_guard_icon_path(project_path)

        if not guard_icon:
            guard_icon = get_character_icon("__unknown__")

        return {
            "display_name": guard_name,
            "icon_path": guard_icon,
            "description": translate("dialogues_speakers.your_custom_guard"),
            "show_nameplate": True,
        }

    character = get_character(raw_name)

    # registered original or mod character
    if character:
        canonical_name = character["name"]
        origin = character["origin"].title()

        is_alias = (
            raw_name.casefold() != canonical_name.casefold()
        )

        description = f"{canonical_name} · {origin}"

        if is_alias:
            description += translate("dialogues_speakers.alias_raw_name", raw_name=raw_name)

        return {
            # keep the original name for the game preview
            "display_name": raw_name,
            "icon_path": character["icon_path"],
            "description": description,
            "show_nameplate": True,
        }

    # unknown or custom character
    return {
        "display_name": raw_name,
        "icon_path": get_character_icon(raw_name),
        "description": translate("dialogues_speakers.unregistered_character_default_icon"),
        "show_nameplate": True,
    }