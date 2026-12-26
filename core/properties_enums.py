from core.localization_manager import translate

# Four Layers Down ID catalogs

ANIMATRONICS = {
    0: "Freddy",
    1: "Bonnie",
    2: "Chica",
    3: "Foxy",
    4: "Golden Freddy",
    5: "Endoskeleton",
    6: "Toy Freddy",
    7: "Toy Bonnie",
    8: "Toy Chica",
    9: "Mangle",
    10: "Withered Freddy",
    11: "Withered Bonnie",
    12: "Withered Chica",
    13: "Withered Foxy",
    14: "BB",
    15: "JJ",
    16: "Marionette",
    17: "ShadowFreddy",
    18: "RWQFSFASXC",
    19: "Phantoms",
    20: "Springtrap",
    21: "Plushtrap",
    22: "Nightmare Fredbear",
    23: "Nightmare BB",
    24: "Nightmarionne",
    25: "Lolbit",
    26: "Baby",
    27: "Funtime Freddy",
    28: "Funtime Foxy",
    29: "Ballora",
    30: "Helpy",
    31: "MusicMan",
    32: "MrHippo",
    33: "Lefty",
    34: "Molten Freddy",
    35: "Scrap Baby",
    36: "Wolf",
    37: "Malhare",
    38: "Dreadbear",
    39: "LolzHax",
    40: "Coffee",
    41: "Animdude",
    42: "Chipper",
    43: "Sparky",
    44: "Candy",
    45: "Popgoes",
    46: "Rodney",
    47: "Jack-O-Bonnie",
    48: "Jack-O-Chica",
    49: "Nightmare Mangle",
    50: "Security",
    51: "Deedee",
    52: "Chicas Magic Rainbow",
    53: "Ennard",
    54: "Yenndo",
    55: "Bonnet",
    56: "Electrobab",
    57: "Trash Gang",
    58: "Mr Hugs",
    59: "Happy Frog",
    60: "Pigpatch",
    61: "NeddBear",
    62: "Orville",
    63: "Scraptrap",
    64: "Grimm Foxy",
    65: "Freddy Frostbear",
    66: "Glamrock Freddy",
    67: "Roxy",
    68: "Monty",
    69: "Glamrock Chica",
    70: "Sun Moon",
    71: "MXES",
    72: "Very Informative Pig",
    73: "Mimic",
    74: "Jackie",
    75: "BigTop",
    76: "Captain Cobalt",
    77: "White Tiger",
    78: "Sleepy Moon",
    79: "Doofas",
    80: "Blank",
    81: "Archie",
    82: "Bon",
    83: "Vlad Clara",
    84: "Reagent",
    85: "Ignited Freddy",
    86: "SpringBonnie",
    87: "DJ Music Man",
    88: "Ralph",
    89: "Foxy.EXE",
    90: "Endoplush",
}

GUARD_ABILITIES = {
    0: "Jeremy",
    1: "Mike",
    2: "Vanessa",
    3: "Fritz",
    4: "Michael",
    5: "Vannabelle",
    6: "Clark",
    7: "Frank",
    8: "The Boss",
    9: "Billy",
    10: "Henry",
    11: "William",
    12: "Edwin",
    13: "Fiona",
    14: "Elizabeth",
    15: "Cassie",
    16: "Hudson",
    17: "Mary",
    18: "Strings",
    19: "Sally",
    20: "Old Man Consequences",
}

UPGRADES = {
    0: "Overcharge",
    1: "OverchargeP",
    2: "Power Hour",
    3: "Mini Multiplier",
    4: "Mini MultiplierP",
    5: "Mini MultiplierPP",
    6: "Employee Discount",
    7: "Employee DiscountP",
    8: "Backdoor Trading",
    9: "Backdoor TradingP",
    10: "Backdoor TradingPP",
    11: "Cam Radar",
    12: "Cam RadarP",
    13: "Super fan",
    14: "Super fanP",
    15: "Head Start",
    16: "Head StartP",
    17: "Late Start",
    18: "Overstock",
    19: "OverstockP",
    20: "Early Investment",
    21: "Early InvestmentP",
    22: "Early InvestmentPP",
    23: "Tasty Investment",
    24: "Felixs Loan",
    25: "Felixs LoanP",
    26: "Felixs LoanPP",
    27: "Mangle Cartridge",
    28: "Cupcake Cartridge",
    29: "Animdude Cartridge",
    30: "Fuzzy Dice",
    31: "Upgrade Commander",
    32: "Power AC",
    33: "Power ACP",
    34: "Bear Change",
    35: "Bear ChangeP",
    36: "All Ears",
    37: "Cool Glasses",
    38: "Retina Burner",
    39: "Retina BurnerP",
    40: "Spawnkiller",
    41: "Talberts Files",
    42: "Crud2Cash",
    43: "Crud2CashP",
    44: "New Bulbs",
    45: "Elongator",
    46: "ElongatorP",
    47: "Childrens Drawings",
    48: "Midas Touch",
    49: "Supply Closet",
    50: "Supply ClosetP",
    51: "Block1",
    52: "FredTV",
    53: "FredTVP",
    54: "Improved Insulation",
    55: "Improved InsulationP",
    56: "Flashcart",
    57: "Lockdown Protocol",
    58: "Lockdown ProtocolP",
    59: "Lockdown ProtocolPP",
    60: "DeadRinger",
    61: "Surround Sound",
    62: "Surround SoundP",
    63: "RASC",
    64: "Mini Reaper",
    65: "Mini ReaperP",
}

MINIGAMES = {
    0: "Fredsweeper",
    1: "Air Adventure",
    2: "Chicas Feeding Frenzy",
    3: "Puppet Patrol",
    4: "Hare Pairs",
    5: "Pirate Plunder",
    6: "Circus Sorter",
    7: "Golden Fredsweeper",
    8: "Mangle Tangle Mania",
    9: "Cupcake Clicker",
    10: "Scotts Slots",
    11: "Tipsy Tapper",
    12: "Midnight Motorist",
    13: "DoofPix",
    14: "Trash Stacker",
    15: "Endo Chase",
}

SHOPS = {
    0: "Rockstar Freddy",
    1: "Rockstar Bonnie",
    2: "Rockstar Chica",
    3: "Rockstar Foxy",
    4: "Dollie",
    5: "Browboy",
    6: "Bobbiedots",
    7: "Carnie",
    8: "Eleanor",
    9: "Morse",
    10: "FazEnt Representative",
    11: "Tipsy Bird",
    12: "El Chip",
}

CONSUMABLES = {
    0: "Ultra Clock",
    1: "Ultra Battery",
    2: "Ultra Snowcone",
    3: "Ultra Cupcake",
    4: "Ultra Beartrap",
    5: "Ultra Doorway",
    6: "Ultra Dice",
    7: "Ultra Giftbox",
    8: "Ultra Picker",
    9: "Ultra Deathcoin",
    10: "Ultra Mimic Ball",
    11: "Ultra Bomb",
}

CHALLENGES = {
    0: "Mendo's shop is disabled",
    1: "Start each round 15 tokens in debt",
    2: "Reduced power",
    3: "Half of your minigames are disabled",
    4: "Permanent darkness",
    5: "Disables jumpscare blockers (Any jumpscare is an instant game over)",
    6: "Animatronic selections are anonymized",
    7: "Phony Boss is active",
    8: "Retro",
    9: "Nights are longer",
    10: "Prize King activates every so often",
    11: "A random animatronic is added",
    12: "Upgrades are disabled",
    13: "Underwater",
    14: "Beat Eleanor's high score",
    15: "Upside-down",
    16: "Revive Removed Animatronics",
}

REGIMENS = {
    0: "Door",
    1: "Vent",
    2: "Mask",
    3: "Office",
    4: "Camera",
    5: "Turnaround",
    6: "Point & Click",
    7: "Token",
    8: "Flashlight",
    9: "Sticker",
    10: "Lethal",
    11: "Nonlethal",
    12: "Cheap",
    13: "Pricey",
    14: "Classic",
    15: "Modern",
    16: "Upgrade",
    17: "Consumable",
    18: "Minigame",
    19: "Challenge",
    20: "Green",
}


# Central catalog registry

PROPERTY_ENUMS = {
    "animatronics": ANIMATRONICS,
    "guard_abilities": GUARD_ABILITIES,
    "upgrades": UPGRADES,
    "minigames": MINIGAMES,
    "shops": SHOPS,
    "consumables": CONSUMABLES,
    "challenges": CHALLENGES,
    "regimens": REGIMENS,
}


# FLD parameter -> catalog mapping

FLD_ID_LIST_CATALOGS = {
    "animatronics": "animatronics",
    "unkillable_animatronics": "animatronics",
    "boosted_animatronics": "animatronics",
    "upgrades": "upgrades",
    "minigames": "minigames",
    "consumables": "consumables",
    "boosted_shops": "shops",
    "disabled_shops": "shops",
}


def get_enum_catalog(name):
    return PROPERTY_ENUMS.get(name, {})


def get_enum_name(catalog, value):
    return get_enum_catalog(catalog).get(value)


def get_enum_id(catalog, name):
    for enum_id, enum_name in get_enum_catalog(catalog).items():
        if enum_name == name:
            return enum_id

    return None


def get_fld_catalog(parameter):
    catalog_name = FLD_ID_LIST_CATALOGS.get(parameter)
    return get_enum_catalog(catalog_name) if catalog_name else {}


def get_enum_display_name(catalog, value):
    original_name = get_enum_name(catalog, value)

    if original_name is None:
        return None

    translation_key = f"properties_enums.{catalog}.{value}"
    translated_name = translate(translation_key)

    return (
        original_name
        if translated_name == translation_key
        else translated_name
    )