from core.localization_manager import translate

# Known property definitions and their editor metadata

PROPERTY_CATEGORIES = {
    "general": "General",
    "audio": "Audio",
    "music_player": "Music Player",
    "dialogues": "Dialogues",
    "spoilers": "Spoilers",
    "ability": "Custom Ability",
    "four_layers_down": "Four Layers Down",
}


def define(
    data_type,
    category,
    editor=None,
    description="",
    default=None,
):
    result = {
        "type": data_type,
        "category": category,
        "editor": editor or data_type,
        "description": description,
    }

    if default is not None:
        result["default"] = default

    return result


PROPERTY_DEFINITIONS = {
    # General
    "player_height": {
        **define(
            "integer", 
            "general", 
            default=48,
            description=translate("properties_definitions.player_height.description"),
        ),
        "label": translate("properties_definitions.player_height.label"),
        "min": 24,
        "max": 80,
    },

    "player_sneak_height": {
        **define(
            "integer", 
            "general", 
            default=16,
            description=translate("properties_definitions.player_sneak_height.description"),
        ),
        "label": translate("properties_definitions.player_sneak_height.label"),
        "min": 8,
        "max": 24,
    },

    "withered_bonnie": {
        **define(
            "string",
            "dialogues",
            editor="dialogue_single",
            description=translate("properties_definitions.withered_bonnie.description"),
        ),
        "label": translate("properties_definitions.withered_bonnie.label"),
        "character_icon": "withered_bonnie.png",
        "character_name": "Withered Bonnie",
    },

    "bb_quiz_answer": {
        **define(
            "string",
            "general",
            editor="dialogue_single",
            description=translate("properties_definitions.bb_quiz_answer.description"),
        ),
        "label": translate("properties_definitions.bb_quiz_answer.label"),
        "character_icon": "balloon_boy.png",
        "character_name": "Balloon Boy",
    },

    "ability": { 
        **define(
            "integer",
            "ability",
            editor="ability_selector",
            description=translate("properties_definitions.ability.description")
        ),
        "label": translate("properties_definitions.ability.label"),
    },

    # Audio Themes
    "theme_intro": {
        **define(
            "array",
            "audio",
            editor="audio",
            description=translate("properties_definitions.theme_intro.description"),
            default=["musGuardOpening", 1],
        ),
        "label": translate("properties_definitions.theme_intro.label"),
    },

    "theme_game_over": {
        **define(
            "array",
            "audio",
            editor="audio",
            description=translate("properties_definitions.theme_game_over.description"),
            default=["sfxWarioLose", 1],
        ),
        "label": translate("properties_definitions.theme_game_over.label"),
    },

    "theme_victory": {
        **define(
            "array",
            "audio",
            editor="audio",
            description=translate("properties_definitions.theme_victory.description"),
            default=["sfxWarioWin", 0.75],
        ),
        "label": translate("properties_definitions.theme_victory.label"),
    },

    "theme_victory_night5": {
        **define(
            "array",
            "audio",
            editor="audio",
            description=translate("properties_definitions.theme_victory_night5.description"),
            default=["sfxWarioWinDeluxe", 0.5],
        ),
        "label": translate("properties_definitions.theme_victory_night5.label"),
    },

    # Music Player
    "music_player": {
        **define(
            "array",
            "music_player",
            editor="music_list",
            default=[],
            description=translate("properties_definitions.music_player.description"),
        ),
        "label": translate("properties_definitions.music_player.label"),
    },

    # Dialogues
    "new_opening_dialogue": define(
        "array",
        "dialogues",
        editor="dialogue_list",
    ),

    "upgrade_cadet_story": define(
        "array",
        "dialogues",
        editor="dialogue_list",
    ),

    "upgrade_cadet_story": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.upgrade_cadet_story.description"),
        ),
        "label": translate("properties_definitions.upgrade_cadet_story.label"),
        "character_icon": "cadet.png",
        "character_name": "Upgrade Cadet",
    },

    "helpy": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.helpy.description"),
        ),
        "label": translate("properties_definitions.helpy.label"),
        "character_icon": "helpy.png",
        "character_name": "Helpy",
    },

    "psy_friend_fredbear_house": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.psy_friend_fredbear_house.description"),
        ),
        "label": translate("properties_definitions.psy_friend_fredbear_house.label"),
        "character_icon": "psy.png",
        "character_name": "Psy Friend Fredbear",
    },

    "dreadbear": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.dreadbear.description"),
        ),
        "label": translate("properties_definitions.dreadbear.label"),
        "character_icon": "dreadbear.png",
        "character_name": "Dreadbear",
    },

    "maze_rules_poster": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.maze_rules_poster.description"),
        ),
        "label": translate("properties_definitions.maze_rules_poster.label"),
    },
    "maze_newspaper_1": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.maze_newspaper_1.description"),
        ),
        "label": translate("properties_definitions.maze_newspaper_1.label"),
    },
    "maze_newspaper_2": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.maze_newspaper_2.description"),
        ),
        "label": translate("properties_definitions.maze_newspaper_2.label"),
    },
    "maze_newspaper_3": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description=translate("properties_definitions.maze_newspaper_3.description"),
        ),
        "label": translate("properties_definitions.maze_newspaper_3.label"),
    },

    # Four Layers Down
    "fld_parameters": {
        **define(
            "object",
            "four_layers_down",
            editor="fld_parameters",
            description=translate("properties_definitions.fld_parameters.description"),
        ),
        "label": translate("properties_definitions.fld_parameters.label"),
    },

    # Spoilers
    "theme_victory_night6": {
        **define(
            "array",
            "audio",
            editor="audio",
            description=translate("properties_definitions.theme_victory_night6.description"),
            default=["sfxWarioWinUltimate", 0.5],
        ),
        "label": translate("properties_definitions.theme_victory_night6.label"),
    },

    "new_cassidy_dialogue": {
        **define(
            "boolean",
            "spoilers",
            description=translate("properties_definitions.new_cassidy_dialogue.description"),
            default=False,
        ),
        "label": translate("properties_definitions.new_cassidy_dialogue.label"),
        "character_icon": "cassidy.png",
        "character_name": "Cassidy",
    },

    "molten_freddy": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description=translate("properties_definitions.molten_freddy.description"),
        ),
        "label": translate("properties_definitions.molten_freddy.label"),
        "character_icon": "molten_freddy.png",
        "character_name": "Molten Freddy",
    },

    "circus_baby": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description=translate("properties_definitions.circus_baby.description"),
        ),
        "label": translate("properties_definitions.circus_baby.label"),
        "character_icon": "circus_baby.png",
        "character_name": "Circus Baby",
    },

    "animdude": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description=translate("properties_definitions.animdude.description"),
        ),
        "label": translate("properties_definitions.animdude.label"),
        "character_icon": "animdude.png",
        "character_name": "Animdude",
    },

    "popgoes": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description=translate("properties_definitions.popgoes.description"),
        ),
        "label": translate("properties_definitions.popgoes.label"),
        "character_icon": "popgoes.png",
        "character_name": "POPGOES",
    },

    "rodney": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description=translate("properties_definitions.rodney.description"),
        ),
        "label": translate("properties_definitions.rodney.label"),
        "character_icon": "rodney.png",
        "character_name": "Rodney",
    }
}


# Types of properties inside fld_parameters
FLD_PARAMETER_DEFINITIONS = {
    # ID arrays
    "animatronics": "id_list",
    "unkillable_animatronics": "id_list",
    "upgrades": "id_list",
    "minigames": "id_list",
    "consumables": "id_list",
    "boosted_animatronics": "id_list",
    "boosted_shops": "id_list",
    "disabled_shops": "id_list",

    # Special ID selectors
    "perma_challenge": "challenge_selector",
    "natural_regimen": "regimen_selector",

    # Integer values
    "extra_money": "integer",
    "starting_power": "integer",
    "starting_tokens": "integer",
    "starting_quota_increase": "integer",
    "nightly_quota_increase": "integer",
    "point_goal_base": "integer",
    "point_goal_nightly": "integer",

    # Multipliers and rates
    "minigame_power_gain": "number",
    "minigame_token_multiplier": "number",
    "blocked_token_multiplier": "number",
    "power_bonus_multiplier": "number",
    "token_bonus_multiplier": "number",
    "salvage_bonus_multiplier": "number",
    "shop_discount": "number",
    "power_rate": "number",
    "temperature_rate": "number",
    "aggro_multiplier": "number",

    # Boolean values
    "upgrades_purchasable": "boolean",
    "cartridges_purchasable": "boolean",
    "consumables_purchasable": "boolean",
    "randomize_minigames": "boolean",
}


def get_property_definition(name):
    definition = PROPERTY_DEFINITIONS.get(name)

    if definition is None:
        return None

    result = definition.copy()

    if result.get("description"):
        result["description"] = translate(result["description"])

    if result.get("label"):
        result["label"] = translate(result["label"])

    return result


def get_fld_parameter_definition(name):
    return FLD_PARAMETER_DEFINITIONS.get(name)


def is_known_property(name):
    return name in PROPERTY_DEFINITIONS


def is_known_fld_parameter(name):
    return name in FLD_PARAMETER_DEFINITIONS