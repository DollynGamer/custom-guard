import json
import re
from pathlib import Path


CHARACTERS_FILE = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "characters"
    / "characters.json"
)


class CharacterRegistryError(Exception):
    pass


def normalize_character_name(name: str) -> str:
    # normalize names for case-insensitive matching
    return re.sub(r"\s+", " ", name.strip()).casefold()


def load_characters(path=None):
    # load the character registry and build a lookup table
    registry_path = Path(path) if path else CHARACTERS_FILE

    try:
        data = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CharacterRegistryError(
            f"Could not load character registry: {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise CharacterRegistryError(
            "The character registry must be a JSON object."
        )

    lookup = {}

    for character_id, character in data.items():
        if not isinstance(character, dict):
            raise CharacterRegistryError(
                f"Invalid character entry: {character_id}"
            )

        name = character.get("name")
        icon = character.get("icon")
        aliases = character.get("aliases", [])

        if not isinstance(name, str) or not name.strip():
            raise CharacterRegistryError(
                f"Character '{character_id}' has an invalid name."
            )

        if not isinstance(icon, str) or not icon.strip():
            raise CharacterRegistryError(
                f"Character '{character_id}' has an invalid icon."
            )

        if not isinstance(aliases, list) or not all(
            isinstance(alias, str) for alias in aliases
        ):
            raise CharacterRegistryError(
                f"Character '{character_id}' has invalid aliases."
            )

        entry = {
            "id": character_id,
            "name": name.strip(),
            "icon": icon.strip(),
            "aliases": aliases,
        }

        names_to_register = [name, *aliases]

        for candidate in names_to_register:
            normalized = normalize_character_name(candidate)

            if not normalized:
                continue

            existing = lookup.get(normalized)

            if existing and existing["id"] != character_id:
                raise CharacterRegistryError(
                    f"Name or alias '{candidate}' is assigned to "
                    f"more than one character."
                )

            lookup[normalized] = entry

    return lookup


def get_character(name, path=None):
    # find a character by canonical name or alias
    if not isinstance(name, str) or not name.strip():
        return None

    lookup = load_characters(path)
    return lookup.get(normalize_character_name(name))