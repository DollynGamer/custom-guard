DIALOGUE_CATEGORIES = [
    ("Opening", {"opening", "opening_legacy"}),
    ("Bar Conversations", {"bar"}),
    ("Cutscenes", {"cutscene"}),
    ("Endings", {"ending", "ending_legacy"}),
    ("Boatride", {"boatride"}),
    ("Miscellaneous", {"miscellaneous"}),
]

# legacy files are read-only in structure: no new blocks or commands
LEGACY_CATEGORIES = {"opening_legacy", "ending_legacy"}