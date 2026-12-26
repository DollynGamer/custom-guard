from core.localization_manager import translate

# Command categories

COMMAND_CATEGORIES = {
    "control": [
        "_skip",
        "_delay",
        "_lock",
        "_buffer",
    ],
    "effects": [
        "_effect",
    ],
    "special": [
        "_prescripted_sequence",
        "_money",
        "_option",
    ],
    "containers": [
        "_split",
        "_func",
    ],
}

# Command descriptions

COMMAND_DESCRIPTIONS = {
    "_skip": "dialogue_commands.commands.descriptions.skip",
    "_delay": "dialogue_commands.commands.descriptions.delay",
    "_lock": "dialogue_commands.commands.descriptions.lock",
    "_buffer": "dialogue_commands.commands.descriptions.buffer",
    "_effect": "dialogue_commands.commands.descriptions.effect",
    "_prescripted_sequence": "dialogue_commands.commands.descriptions.prescripted_sequence",
    "_money": "dialogue_commands.commands.descriptions.money",
    "_option": "dialogue_commands.commands.descriptions.option",
    "_split": "dialogue_commands.commands.descriptions.split",
    "_func": "dialogue_commands.commands.descriptions.func",
    "setObject": "dialogue_commands.commands.descriptions.set_object",
}

# Command definitions

COMMAND_DEFINITIONS = {
    "_skip": {
        "description": COMMAND_DESCRIPTIONS["_skip"],
        "parameters": [],
        "editable": False,
    },

    "_delay": {
        "description": COMMAND_DESCRIPTIONS["_delay"],
        "parameters": [
            {
                "name": "frames",
                "type": "integer",
                "default": 60,
                "minimum": 0,
            },
        ],
        "editable": True,
    },

    "_lock": {
        "description": COMMAND_DESCRIPTIONS["_lock"],
        "parameters": [],
        "editable": False,
        "requires": ["_skip"],
    },

    "_buffer": {
        "description": COMMAND_DESCRIPTIONS["_buffer"],
        "parameters": [],
        "editable": False,
    },

    "_effect": {
        "description": COMMAND_DESCRIPTIONS["_effect"],
        "parameters": [
            {
                "name": "startingChar",
                "type": "integer",
                "default": 0,
                "minimum": 0,
            },
            {
                "name": "endingChar",
                "type": "integer",
                "default": 0,
                "minimum": 0,
            },
            {
                "name": "type",
                "type": "choice",
                "options": ["Shake", "Spin"],
                "default": "Shake",
            },
        ],
        "editable": True,
    },

    "_prescripted_sequence": {
        "description": COMMAND_DESCRIPTIONS["_prescripted_sequence"],
        "parameters": [
            {
                "name": "scene",
                "type": "choice",
                "options": ["mci", "talbert"],
                "default": "mci",
            },
        ],
        "editable": True,
    },

    "_money": {
        "description": COMMAND_DESCRIPTIONS["_money"],
        "parameters": [],
        "editable": False,
    },

    "_option": {
        "description": COMMAND_DESCRIPTIONS["_option"],
        "parameters": [
            {
                "name": "label",
                "type": "string",
                "default": "",
            },
            {
                "name": "choice_identifier",
                "type": "string",
                "default": "",
            },
        ],
        "editable": True,
    },

    "_split": {
        "description": COMMAND_DESCRIPTIONS["_split"],
        "parameters": [
            {
                "name": "isGlobalScope",
                "type": "boolean",
                "default": False,
            },
            {
                "name": "dataName",
                "type": "string",
                "default": "IsGood",
            },
            {
                "name": "valueToCompare",
                "type": "any",
                "default": True,
            },
        ],
        "editable": True,
        "container": True,
        "branches": ["Equal", "Different"],
    },

    "_func": {
        "description": COMMAND_DESCRIPTIONS["_func"],
        "parameters": [],
        "editable": False,
        "container": True,
        "allowed_children": "functions_only",
    },

    "setObject": {
        "description": COMMAND_DESCRIPTIONS["setObject"],
        "parameters": [],
        "editable": False,
        "experimental": True,
        "fixed_arguments": [
            "oTalksprite",
            "sprite_index",
            [True, "sNOTHING"],
        ],
    },
}

# Function definitions

FUNCTION_DEFINITIONS = {
    "fadeOut": {
        "description": "dialogue_commands.functions.descriptions.fade_out",
        "parameters": [
            {"name": "seconds", "type": "integer", "default": 1},
        ],
    },

    "fadeIn": {
        "description": "dialogue_commands.functions.descriptions.fade_in",
        "parameters": [
            {"name": "seconds", "type": "integer", "default": 1},
        ],
    },

    "playSound": {
        "description": "dialogue_commands.functions.descriptions.play_sound",
        "parameters": [
            {"name": "sound", "type": "string", "default": ""},
            {"name": "priority", "type": "number", "default": 10},
            {"name": "loop", "type": "boolean", "default": False},
            {
                "name": "volume",
                "type": "number",
                "default": 1,
                "optional": True,
                "minimum": 0,
                "maximum": 1,
            },
        ],
    },

    "stopSound": {
        "description": "dialogue_commands.functions.descriptions.stop_sound",
        "parameters": [
            {"name": "sound", "type": "string", "default": ""},
        ],
    },

    "playMusic": {
        "description": "dialogue_commands.functions.descriptions.play_music",
        "parameters": [
            {"name": "track", "type": "string", "default": ""},
            {
                "name": "volume",
                "type": "number",
                "default": 1,
                "minimum": 0,
                "maximum": 1,
            },
        ],
    },

    "fadeMusic": {
        "description": "dialogue_commands.functions.descriptions.fade_music",
        "parameters": [
            {"name": "sound", "type": "string", "default": ""},
            {
                "name": "newVolume",
                "type": "number",
                "default": 1,
                "minimum": 0,
                "maximum": 1,
            },
            {"name": "ms", "type": "number", "default": 1000},
        ],
    },

    "salvage": {
        "description": "dialogue_commands.functions.descriptions.salvage",
        "parameters": [],
    },

    "credits": {
        "description": "dialogue_commands.functions.descriptions.credits",
        "parameters": [],
    },

    "addActor": {
        "description": "dialogue_commands.functions.descriptions.add_actor",
        "parameters": [
            {"name": "pose", "type": "integer", "default": 0},
            {
                "name": "sprite",
                "type": "choice",
                "options": [
                    "sTalksprites_Vanny",
                    "sTalksprites_Michael",
                ],
                "default": "sTalksprites_Michael",
            },
        ],
    },

    "setActor": {
        "description": "dialogue_commands.functions.descriptions.set_actor",
        "parameters": [
            {"name": "pose", "type": "integer", "default": 0},
        ],
    },

    "switchActor": {
        "description": "dialogue_commands.functions.descriptions.switch_actor",
        "parameters": [
            {
                "name": "pose_focus",
                "type": "list",
                "default": [0, 0],
                "items": [
                    {
                        "name": "pose",
                        "type": "integer",
                        "default": 0,
                    },
                    {
                        "name": "focus",
                        "type": "choice",
                        "options": [0, 1],
                        "default": 0,
                    },
                ],
            },
            {
                "name": "sprite",
                "type": "string",
                "default": "",
                "optional": True,
            },
        ],
    },

    "removeActor": {
        "description": "dialogue_commands.functions.descriptions.remove_actor",
        "parameters": [],
    },

    "night6": {
        "description": "dialogue_commands.functions.descriptions.night6",
        "parameters": [
            {
                "name": "route",
                "type": "choice",
                "options": ["vanny", "michael"],
                "default": "michael",
            },
        ],
    },

    "talbertReveal": {
        "description": "dialogue_commands.functions.descriptions.talbert_reveal",
        "parameters": [],
    },

    "talbertPuppet": {
        "description": "dialogue_commands.functions.descriptions.talbert_puppet",
        "parameters": [],
    },

    "talbert": {
        "description": "dialogue_commands.functions.descriptions.talbert",
        "parameters": [],
    },

    "setObject": {
        "description": "dialogue_commands.functions.descriptions.set_object",
        "parameters": [],
        "editable": False,
        "available_in_selector": False,
        "experimental": True,
    },
}

# Known commands

KNOWN_COMMANDS = {
    "_skip",
    "_delay",
    "_effect",
    "_lock",
    "_buffer",
    "_func",
    "_split",
    "_prescripted_sequence",
    "_money",
    "_option",
}

# Known functions

KNOWN_FUNCTIONS = {
    "fadeOut",
    "fadeIn",
    "playSound",
    "stopSound",
    "playMusic",
    "fadeMusic",
    "salvage",
    "credits",
    "addActor",
    "setActor",
    "switchActor",
    "removeActor",
    "setObject",
    "night6",
    "talbertReveal",
    "talbertPuppet",
    "talbert",
}

# Special commands

SPECIAL_COMMANDS = {
    "setObject",
}

# Function categories

FUNCTION_CATEGORIES = {
    "audio": [
        "playSound",
        "stopSound",
        "playMusic",
        "fadeMusic",
    ],
    "screen": [
        "fadeOut",
        "fadeIn",
    ],
    "actors": [
        "addActor",
        "setActor",
        "switchActor",
        "removeActor",
    ],
    "progression": [
        "salvage",
        "credits",
        "night6",
    ],
    "story": [
        "talbertReveal",
        "talbertPuppet",
        "talbert",
    ],
}

# Function selector helpers

def get_command_definition(command_name):
    definition = COMMAND_DEFINITIONS.get(command_name)

    if definition is None:
        return None

    result = definition.copy()

    if result.get("description"):
        result["description"] = translate(result["description"])

    return result


def get_function_definition(function_name):
    definition = FUNCTION_DEFINITIONS.get(function_name)

    if definition is None:
        return None

    result = definition.copy()

    if result.get("description"):
        result["description"] = translate(result["description"])

    return result


def get_available_functions():
    return {
        name: get_function_definition(name)
        for name, definition in FUNCTION_DEFINITIONS.items()
        if definition.get("available_in_selector", True)
    }


def get_command_categories():
    return {
        translate(f"dialogue_commands.commands.categories.{category}"): commands
        for category, commands in COMMAND_CATEGORIES.items()
    }


def get_function_categories():
    return {
        translate(f"dialogue_commands.functions.categories.{category}"): functions
        for category, functions in FUNCTION_CATEGORIES.items()
    }