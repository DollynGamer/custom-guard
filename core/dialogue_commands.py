# Command categories

COMMAND_CATEGORIES = {
    "Control": [
        "_skip",
        "_delay",
        "_lock",
        "_buffer",
    ],
    "Effects": [
        "_effect",
    ],
    "Special": [
        "_prescripted_sequence",
        "_money",
        "_option",
    ],
    "Containers": [
        "_split",
        "_func",
    ],
    "Experimental": [
        "setObject",
    ],
}

# Command descriptions

COMMAND_DESCRIPTIONS = {
    "_skip": "Skips user input for the next dialogue line.",
    "_delay": "Delays the next dialogue line by a number of frames.",
    "_lock": "Locks the next dialogue line. Should only be used with _skip.",
    "_buffer": "Separates consecutive _func commands.",
    "_effect": "Applies a visual effect to the previous dialogue line.",
    "_prescripted_sequence": "Starts a predefined game sequence.",
    "_money": "Handles the Money route dialogue condition.",
    "_option": "Creates a player choice with a label and choice identifier.",
    "_split": "Creates a conditional branch with Equal and Different paths.",
    "_func": "Creates a container for function calls only.",
    "setObject": (
        "WARNING: This command is undocumented and rarely used. "
        "We do not recommend using it. Use at your own risk."
    ),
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
        "description": "Fades the screen to black.",
        "parameters": [
            {"name": "seconds", "type": "integer", "default": 1},
        ],
    },

    "fadeIn": {
        "description": "Fades the screen from black.",
        "parameters": [
            {"name": "seconds", "type": "integer", "default": 1},
        ],
    },

    "playSound": {
        "description": "Plays a sound effect.",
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
        "description": "Stops a sound effect by its name.",
        "parameters": [
            {"name": "sound", "type": "string", "default": ""},
        ],
    },

    "playMusic": {
        "description": "Plays a music track.",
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
        "description": "Changes a sound's volume over time.",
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
        "description": "Starts the next salvage sequence.",
        "parameters": [],
    },

    "credits": {
        "description": "Starts the credits sequence.",
        "parameters": [],
    },

    "addActor": {
        "description": "Adds an actor to the current cutscene.",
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
        "description": "Changes the focused actor's pose.",
        "parameters": [
            {"name": "pose", "type": "integer", "default": 0},
        ],
    },

    "switchActor": {
        "description": "Switches focus between cutscene actors.",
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
        "description": "Removes the focused actor.",
        "parameters": [],
    },

    "night6": {
        "description": "Starts Night 6 with the selected route.",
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
        "description": "Reveals the Talbert files scene.",
        "parameters": [],
    },

    "talbertPuppet": {
        "description": "Shows the Marionette looming over the player.",
        "parameters": [],
    },

    "talbert": {
        "description": "Starts the Talbert files reading scene.",
        "parameters": [],
    },
        "setObject": {
        "description": (
            "Legacy function recognized by the parser. "
            "Its usage is undocumented."
        ),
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
    "Audio": [
        "playSound",
        "stopSound",
        "playMusic",
        "fadeMusic",
    ],
    "Screen": [
        "fadeOut",
        "fadeIn",
    ],
    "Actors": [
        "addActor",
        "setActor",
        "switchActor",
        "removeActor",
    ],
    "Progression": [
        "salvage",
        "credits",
        "night6",
    ],
    "Story": [
        "talbertReveal",
        "talbertPuppet",
        "talbert",
    ],
}

# Function selector helpers

def get_function_definition(function_name):
    return FUNCTION_DEFINITIONS.get(function_name)


def get_available_functions():
    return {
        name: definition
        for name, definition in FUNCTION_DEFINITIONS.items()
        if definition.get("available_in_selector", True)
    }