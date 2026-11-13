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
            description="Determines the guard's height during salvage sequences.",
        ),
        "label": "Player Height",
        "min": 24,
        "max": 80,
    },

    "player_sneak_height": {
        **define(
            "integer", 
            "general", 
            default=16,
            description="Ditto, but for when the guard is sneaking.",
        ),
        "label": "Player Sneak Height",
        "min": 8,
        "max": 24,
    },

    "withered_bonnie": {
        **define(
            "string",
            "dialogues",
            editor="dialogue_single",
            description="Insult for when Withered Bonnie is speaking to the guard in Spanish.",
        ),
        "label": "Withered Bonnie Insult",
        "character_icon": "withered_bonnie.png",
        "character_name": "Withered Bonnie",
    },

    "bb_quiz_answer": {
        **define(
            "string",
            "general",
            editor="dialogue_single",
            description="Answer for BB's quiz when he gives the question \"What's your reason for working here?\".",
        ),
        "label": "Balloon Boy Quiz Answer",
        "character_icon": "balloon_boy.png",
        "character_name": "Balloon Boy",
    },

    "ability": { 
        **define(
            "integer",
            "ability",
            editor="ability_selector",
            description="Your guard's special ability in Four Layers Down and custom night. "
        ),
        "label": "Guard ability",
    },

    # Audio Themes
    "theme_intro": {
        **define(
            "array",
            "audio",
            editor="audio",
            description="Theme that plays during your guard's title screen introduction. " \
            "The number should be the volume for the song (0 = 0% volume, 0.5 = 50% volume, 1 = 100% volume).",
            default=["musGuardOpening", 1],
        ),
        "label": "Introduction Theme",
    },

    "theme_game_over": {
        **define(
            "array",
            "audio",
            editor="audio",
            description="Theme that plays upon dying to an animatronic.",
            default=["sfxWarioLose", 1],
        ),
        "label": "Game Over Theme",
    },

    "theme_victory": {
        **define(
            "array",
            "audio",
            editor="audio",
            description="Ditto, but for clearing the night. Keep in mind this replaces the track \"6:00 AM\", and NOT the alarm bell sound.",
            default=["sfxWarioWin", 0.75],
        ),
        "label": "Victory Theme",
    },

    "theme_victory_night5": {
        **define(
            "array",
            "audio",
            editor="audio",
            description="Ditto, but for clearing night five. This replaces the track \"6:00 AM (Night 5)\", not the bells.",
            default=["sfxWarioWinDeluxe", 0.5],
        ),
        "label": "Night 5 Victory Theme",
    },

    # Music Player
    "music_player": {
        **define(
            "array",
            "music_player",
            editor="music_list",
            default=[],
            description="Allows for adding any tracks in the \"songs\" folder to the Music Player.",
        ),
        "label": "Music Player Tracks",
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
            description="Dialogue for when inturrupting the Upgrade Cadet as it is telling Jack and the Beanstalk.",
        ),
        "label": "Upgrade Cadet Story",
        "character_icon": "cadet.png",
        "character_name": "Upgrade Cadet",
    },

    "helpy": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description="Dialogue for after Helpy offers himself as a \"bear buddy\" and the guard tries to correct him on already having one.",
        ),
        "label": "Helpy Dialogue",
        "character_icon": "helpy.png",
        "character_name": "Helpy",
    },

    "psy_friend_fredbear_house": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description="Dialogue for when arriving at the Willaim's Woods salvage location, and the guard questions the need to salvage there.",
        ),
        "label": "Psy Friend Fredbear Dialogue",
        "character_icon": "psy.png",
        "character_name": "Psy Friend Fredbear",
    },

    "dreadbear": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description="Dialogue for when Dreadbear addresses the guard as \"YOU! NIGHT GUARD!\" before asking for a tasty snack.",
        ),
        "label": "Dreadbear Dialogue",
        "character_icon": "dreadbear.png",
        "character_name": "Dreadbear",
    },

    "maze_rules_poster": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description="Dialogue for the guard after reading the rules poster at Freddy Fazbear's Pizza.",
        ),
    },
    "maze_newspaper_1": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description="Ditto, after reading the newspaper clipping at Freddy Fazbear's Pizza.",
        ),
    },
    "maze_newspaper_2": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description="Ditto, after reading the newspaper clipping at The New & Improved Freddy Fazbear's Pizza.",
        ),
    },
    "maze_newspaper_3": {
        **define(
            "array",
            "dialogues",
            editor="dialogue_list",
            description="Ditto, after reading the newspaper clipping at Fazbear's Frights.",
        ),
    },

    # Four Layers Down
    "fld_parameters": {
        **define(
            "object",
            "four_layers_down",
            editor="fld_parameters",
            description="Special parameters for custom abilities.",
        ),
        "label": "Parameters for Four Layers Down",
    },

    # Spoilers
    "theme_victory_night6": {
        **define(
            "array",
            "audio",
            editor="audio",
            description="Same as the other victory themes, but for clearing night six. As before, this replaces the track \"6:00 AM (Night 6)\", not the bells.",
            default=["sfxWarioWinUltimate", 0.5],
        ),
        "label": "Night 6 Victory Theme",
    },

    "new_cassidy_dialogue": {
        **define(
            "boolean",
            "spoilers",
            description="If enabled, the game uses cutscene_Cassidy.txt instead of ending_dialogue.txt for the Ultimate ending.",
            default=False,
        ),
        "label": "New Cassidy Dialogue",
        "character_icon": "cassidy.png",
        "character_name": "Cassidy",
    },

    "molten_freddy": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description="Dialogue for after Molten Freddy reveals themself from the locked box.",
        ),
        "label": "Molten Freddy Dialogue",
        "character_icon": "molten_freddy.png",
        "character_name": "Molten Freddy",
    },

    "circus_baby": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description="Dialogue for the guard's reaction to Circus Baby nonchalantly and falsely stating that they would salvage her.",
        ),
        "label": "Circus Baby Dialogue",
        "character_icon": "circus_baby.png",
        "character_name": "Circus Baby",
    },

    "animdude": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description="Dialogue for the awkward discussion between the guard and Animdude.",
        ),
        "label": "Animdude Dialogue",
        "character_icon": "animdude.png",
        "character_name": "Animdude",
    },

    "popgoes": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description="Dialogue containing the 'If I did, would that make you myPOPGOES?' interaction.",
        ),
        "label": "POPGOES Dialogue",
        "character_icon": "popgoes.png",
        "character_name": "POPGOES",
    },

    "rodney": {
        **define(
            "array",
            "spoilers",
            editor="dialogue_list",
            description="Dialogue for the guard's disbelief of Rodney's alleged fame.",
        ),
        "label": "Rodney Dialogue",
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
    return PROPERTY_DEFINITIONS.get(name)


def get_fld_parameter_definition(name):
    return FLD_PARAMETER_DEFINITIONS.get(name)


def is_known_property(name):
    return name in PROPERTY_DEFINITIONS


def is_known_fld_parameter(name):
    return name in FLD_PARAMETER_DEFINITIONS