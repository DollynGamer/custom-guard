import json
import re
from pathlib import Path
from core.localization_manager import translate


ASSETS_ROOT = Path(__file__).resolve().parent.parent / "assets"

CHARACTERS_ROOT = ASSETS_ROOT / "characters"

ORIGINAL_REGISTRY = CHARACTERS_ROOT / "original" / "characters.json"
MODS_REGISTRY = CHARACTERS_ROOT / "mods" / "characters.json"

ORIGINAL_ICONS = CHARACTERS_ROOT / "original" / "icons"
MODS_ICONS = CHARACTERS_ROOT / "mods" / "icons"

UNKNOWN_ICON = CHARACTERS_ROOT / "defaults" / "unknown.png"


class CharacterRegistryError(Exception):
    pass


def normalize_character_name(name: str) -> str:
    # normalize names for case-insensitive matching

    return re.sub(r"\s+", " ", name.strip()).casefold()


def _get_icon_path(icon, icon_directory):
    # resolve a character icon, falling back to the generic icon

    filename = Path(icon).name

    if not Path(filename).suffix:
        filename += ".png"

    icon_path = icon_directory / filename

    if icon_path.is_file():
        return icon_path

    return UNKNOWN_ICON


def _load_registry(registry_path, origin, icon_directory):
    # load and validate one character registry

    try:
        data = json.loads(
            registry_path.read_text(encoding="utf-8")
        )

    except (OSError, json.JSONDecodeError) as exc:
        raise CharacterRegistryError(
            translate("character_manager.could_not_load_origin_character_registry", origin=origin, exc=exc)
        ) from exc

    if not isinstance(data, dict):
        raise CharacterRegistryError(
            translate("character_manager.the_origin_character_registry_must_be", origin=origin)
        )

    characters = []

    for character_id, character in data.items():

        if not isinstance(character, dict):
            raise CharacterRegistryError(
                translate("character_manager.invalid_character_entry_character_id", character_id=character_id)
            )

        name = character.get("name")
        icon = character.get("icon")
        aliases = character.get("aliases", [])

        if not isinstance(name, str) or not name.strip():
            raise CharacterRegistryError(
                translate("character_manager.character_character_id_has_an_invalid", character_id=character_id)
            )

        if not isinstance(icon, str) or not icon.strip():
            raise CharacterRegistryError(
                translate("character_manager.character_character_id_has_an_invalid_icon", character_id=character_id)
            )

        if not isinstance(aliases, list) or not all(
            isinstance(alias, str) for alias in aliases
        ):
            raise CharacterRegistryError(
                translate("character_manager.character_character_id_has_invalid_aliases", character_id=character_id)
            )

        entry = {
            "id": character_id,
            "name": name.strip(),
            "icon": icon.strip(),
            "aliases": [
                alias.strip()
                for alias in aliases
                if alias.strip()
            ],
            "origin": origin,
            "icon_path": _get_icon_path(icon, icon_directory),
        }

        characters.append(entry)

    return characters


def load_characters(path=None):
    # load characters and build a lookup table
    # by default, loads both original and mod characters
    # an optional path can be provided to load a single registry

    lookup = {}

    if path is not None:
        registry_path = Path(path)

        icon_directory = registry_path.parent / "icons"
        origin = registry_path.parent.name

        registries = [
            (registry_path, origin, icon_directory)
        ]

    else:
        registries = [
            (ORIGINAL_REGISTRY, "original", ORIGINAL_ICONS),
            (MODS_REGISTRY, "mods", MODS_ICONS),
        ]

    for registry_path, origin, icon_directory in registries:

        characters = _load_registry(
            registry_path,
            origin,
            icon_directory,
        )

        for entry in characters:

            names_to_register = [
                entry["name"],
                *entry["aliases"],
            ]

            for candidate in names_to_register:

                normalized = normalize_character_name(candidate)

                if not normalized:
                    continue

                existing = lookup.get(normalized)

                if existing and existing["id"] != entry["id"]:
                    raise CharacterRegistryError(
                        translate("character_manager.name_or_alias_candidate_is_assigned", candidate=candidate, origin=existing['origin'], origin_2=origin)
                    )

                lookup[normalized] = entry

    return lookup


def get_character(name, path=None):
    # find a character by canonical name or alias

    if not isinstance(name, str) or not name.strip():
        return None

    lookup = load_characters(path)

    return lookup.get(normalize_character_name(name))


def get_character_icon(name, path=None):
    # get a character icon, using the generic icon when necessary

    character = get_character(name, path)

    if character:
        return character["icon_path"]

    return UNKNOWN_ICON