import copy
import flet as ft

from core.properties_definitions import FLD_PARAMETER_DEFINITIONS
from core.properties_enums import get_enum_catalog
from core.localization_manager import translate
from views.properties.list_editors import make_id_list_editor
import theme


# initial values used when enabling absent parameters
FLD_DEFAULTS = {
    "animatronics": [],
    "unkillable_animatronics": [],
    "upgrades": [],
    "minigames": [],
    "consumables": [],
    "boosted_animatronics": [],
    "boosted_shops": [],
    "disabled_shops": [],

    "perma_challenge": -1,
    "natural_regimen": -1,

    "extra_money": 0,
    "starting_power": 100,
    "starting_tokens": 0,
    "minigame_power_gain": 0,
    "starting_quota_increase": 0,
    "nightly_quota_increase": 0,
    "point_goal_base": 50,
    "point_goal_nightly": 0,

    "minigame_token_multiplier": 1,
    "blocked_token_multiplier": 1,
    "power_bonus_multiplier": 1,
    "token_bonus_multiplier": 1,
    "salvage_bonus_multiplier": 1,
    "shop_discount": 1,
    "power_rate": 1,
    "temperature_rate": 1,
    "aggro_multiplier": 1,

    "upgrades_purchasable": True,
    "cartridges_purchasable": True,
    "consumables_purchasable": True,
    "randomize_minigames": False,
}


# user-friendly labels
FLD_LABELS = {
    "animatronics": "Starting Animatronics",
    "unkillable_animatronics": "Unkillable Animatronics",
    "upgrades": "Starting Upgrades",
    "minigames": "Starting Minigames",
    "consumables": "Starting Consumables",
    "perma_challenge": "Permanent Challenge",
    "extra_money": "Extra Money",
    "boosted_animatronics": "Boosted Animatronics",
    "boosted_shops": "Boosted Shops",
    "disabled_shops": "Disabled Shops",
    "natural_regimen": "Natural Regimen",
    "upgrades_purchasable": "Upgrades Purchasable",
    "cartridges_purchasable": "Cartridges Purchasable",
    "consumables_purchasable": "Consumables Purchasable",
    "starting_power": "Starting Power",
    "starting_tokens": "Starting Tokens",
    "minigame_token_multiplier": "Minigame Token Multiplier",
    "blocked_token_multiplier": "Blocked Token Multiplier",
    "minigame_power_gain": "Minigame Power Gain",
    "power_bonus_multiplier": "Power Bonus Multiplier",
    "token_bonus_multiplier": "Token Bonus Multiplier",
    "salvage_bonus_multiplier": "Salvage Bonus Multiplier",
    "shop_discount": "Shop Discount",
    "power_rate": "Power Rate",
    "temperature_rate": "Temperature Rate",
    "aggro_multiplier": "Aggro Multiplier",
    "starting_quota_increase": "Starting Quota Increase",
    "nightly_quota_increase": "Nightly Quota Increase",
    "point_goal_base": "Base Point Goal",
    "point_goal_nightly": "Nightly Point Goal Increase",
    "randomize_minigames": "Randomize Minigames",
}


# descriptions from the game documentation
FLD_DESCRIPTIONS = {
    "animatronics": "Your starting roster of animatronics.",
    "unkillable_animatronics": "Animatronics that cannot be removed through any means.",
    "upgrades": "The upgrades you start out with.",
    "minigames": "The minigames you start out with. An empty list means no starting minigames.",
    "consumables": "The consumables you start out with.",
    "perma_challenge": "Applies a permanent Eleanor challenge. Can stack with challenges obtained in-game.",
    "extra_money": "Extra money on top of the starting $30 ($50 in party mode). Can be negative.",
    "boosted_animatronics": "Animatronics that have a boosted appearance rate during selection.",
    "boosted_shops": "Shops guaranteed to appear between rounds whenever possible.",
    "disabled_shops": "Shops made inaccessible through selection and the Ultra Doorway menu.",
    "natural_regimen": "Provides the effect of a Bobbiedot regimen. Can stack with other abilities and regimens.",
    "upgrades_purchasable": "If disabled, upgrades cannot be acquired and Rockstar Freddy's shop is disabled.",
    "cartridges_purchasable": "If disabled, minigame cartridges cannot be acquired and Rockstar Bonnie and Carnie's shops are disabled.",
    "consumables_purchasable": "If disabled, consumables cannot be acquired and Rockstar Chica's shop is disabled.",
    "starting_power": "Amount of power available at the start of each night.",
    "starting_tokens": "Amount of tokens available at the start of each night. Can be negative.",
    "minigame_token_multiplier": "Multiplier applied to token earnings from minigames.",
    "blocked_token_multiplier": "Multiplier applied to token earnings from blocking animatronics.",
    "minigame_power_gain": "Amount of power gained for each token earned from minigames.",
    "power_bonus_multiplier": "Multiplier applied to the end-of-night bonus for leftover power.",
    "token_bonus_multiplier": "Multiplier applied to the end-of-night bonus for leftover tokens.",
    "salvage_bonus_multiplier": "Multiplier applied to animatronic salvage values.",
    "shop_discount": "Multiplier applied to shop prices.",
    "power_rate": "Rate at which power decreases during nights.",
    "temperature_rate": "Rate at which temperature increases during nights.",
    "aggro_multiplier": "Multiplier applied to animatronic AI levels.",
    "starting_quota_increase": "Amount added to the starting quota. Can be negative.",
    "nightly_quota_increase": "Amount added to the nightly quota after Round 1. Can be negative.",
    "point_goal_base": "Base point quota. Only used by The Boss and Sally.",
    "point_goal_nightly": "Amount added to the point quota each round. Only used by The Boss and Sally.",
    "randomize_minigames": "Determines whether minigames are randomized each round.",
}


# parameter grouping
FLD_GROUPS = {
    "Starting Selection": [
        "animatronics",
        "unkillable_animatronics",
        "upgrades",
        "minigames",
        "consumables",
    ],

    "Selection Modifiers": [
        "boosted_animatronics",
        "boosted_shops",
        "disabled_shops",
    ],

    "Challenges & Regimens": [
        "perma_challenge",
        "natural_regimen",
    ],

    "Economy": [
        "extra_money",
        "starting_tokens",
        "minigame_token_multiplier",
        "blocked_token_multiplier",
        "minigame_power_gain",
        "power_bonus_multiplier",
        "token_bonus_multiplier",
        "salvage_bonus_multiplier",
        "shop_discount",
    ],

    "Power & Difficulty": [
        "starting_power",
        "power_rate",
        "temperature_rate",
        "aggro_multiplier",
    ],

    "Progression": [
        "starting_quota_increase",
        "nightly_quota_increase",
        "point_goal_base",
        "point_goal_nightly",
        "randomize_minigames",
    ],

    "Purchasing Rules": [
        "upgrades_purchasable",
        "cartridges_purchasable",
        "consumables_purchasable",
    ],
}


# special selectors
FLD_SELECTORS = {
    "perma_challenge": "challenges",
    "natural_regimen": "regimens",
}


def make_fld_editor(value, disabled=False, on_change=None, on_validity_change=None, disabled_parameters=None, on_toggle=None):
    data = copy.deepcopy(value) if isinstance(value, dict) else {}

    disabled_parameters = set(disabled_parameters or [])

    root = ft.Column(
        spacing=16,
        expand=True,
    )

    def emit_change():
        if on_change:
            on_change(copy.deepcopy(data))

    def report_validity(parameter, invalid):
        if on_validity_change:
            on_validity_change(parameter, invalid)

    def toggle_parameter(parameter, enabled):
        if enabled:
            disabled_parameters.discard(parameter)

            if parameter not in data:
                data[parameter] = copy.deepcopy(
                    FLD_DEFAULTS[parameter]
                )

        else:
            disabled_parameters.add(parameter)
            report_validity(parameter, False)

        if on_toggle:
            on_toggle(parameter, not enabled)

        emit_change()
        render(update=True)

    def update_parameter(parameter, new_value):
        data[parameter] = new_value
        emit_change()

    def make_selector(parameter, catalog_name, current_value, disabled=False):
        catalog = get_enum_catalog(catalog_name)

        options = [
            ft.DropdownOption(
                key="-1",
                text=translate("properties_fld_editor.none_1"),
            )
        ]

        options.extend(
            ft.DropdownOption(
                key=str(item_id),
                text=f"{item_id}. {item_name}",
            )
            for item_id, item_name in catalog.items()
        )

        dropdown = ft.Dropdown(
            value=str(current_value),
            options=options,
            expand=True,
            dense=True,
            border_color=theme.ACCENT,
            bgcolor=theme.BACKGROUND,
            focused_border_color=theme.ACCENT,
            text_size=13,
            disabled=disabled,
            on_select=lambda e, p=parameter: update_parameter(
                p,
                int(e.control.value),
            ),
            width=280,
            menu_width=320,
            menu_height=300,
        )

        return dropdown

    def make_numeric_editor(parameter, value, data_type, disabled=False):
        input_regex = (
            r"^-?[0-9]*$"
            if data_type == "integer"
            else r"^-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]*)?$"
        )

        field = ft.TextField(
            value=str(value),
            dense=True,
            text_size=14,
            bgcolor=theme.PANEL,
            border_color=theme.BORDER,
            focused_border_color=theme.ACCENT,
            color=theme.TEXT,
            disabled=disabled,
            keyboard_type=ft.KeyboardType.NUMBER,
            expand=True,
            input_filter=ft.InputFilter(
                allow=True,
                regex_string=input_regex,
                replacement_string="",
            ),
        )

        def handle_change(e):
            raw = e.control.value.strip()

            try:
                if data_type == "integer":
                    int(raw)
                else:
                    float(raw)

                field.error_text = None
                report_validity(parameter, False)

            except ValueError:
                field.error_text = (
                    translate("properties_fld_editor.enter_a_valid_integer")
                    if data_type == "integer"
                    else translate("common.enter_a_valid_number")
                )
                report_validity(parameter, True)

            field.update()

        def handle_blur(e):
            raw = e.control.value.strip()

            try:
                if data_type == "integer":
                    new_value = int(raw)
                else:
                    new_value = float(raw)

                field.value = str(new_value)
                field.error_text = None

                report_validity(parameter, False)
                update_parameter(parameter, new_value)

            except ValueError:
                field.error_text = (
                    translate("properties_fld_editor.enter_a_valid_integer")
                    if data_type == "integer"
                    else translate("common.enter_a_valid_number")
                )

                report_validity(parameter, True)

            field.update()

        field.on_change = handle_change
        field.on_blur = handle_blur

        return field

    def make_boolean_editor(parameter, value, disabled=False):
        return ft.Switch(
            value=value,
            active_color=theme.ACCENT,
            disabled=disabled,
            on_change=lambda e: update_parameter(
                parameter,
                e.control.value,
            ),
        )

    def make_parameter_editor(parameter, data_type, current_value, parameter_disabled=False):
        if data_type == "id_list":
            from core.properties_enums import FLD_ID_LIST_CATALOGS

            catalog_name = FLD_ID_LIST_CATALOGS[parameter]

            return make_id_list_editor(
                catalog_name=catalog_name,
                value=current_value,
                disabled=parameter_disabled,
                on_change=lambda new_value: update_parameter(
                    parameter,
                    new_value,
                ),
                menu_height=300,
                menu_width=320,
            )

        if data_type in ("challenge_selector", "regimen_selector"):
            return make_selector(
                parameter,
                FLD_SELECTORS[parameter],
                current_value,
                disabled=parameter_disabled
            )

        if data_type == "boolean":
            return make_boolean_editor(
                parameter,
                current_value,
                disabled=parameter_disabled
            )

        if data_type in ("integer", "number"):
            return make_numeric_editor(
                parameter,
                current_value,
                data_type,
                disabled=parameter_disabled
            )

        return ft.Text(
            translate("properties_fld_editor.unsupported_parameter_type_data_type", data_type=data_type),
            color=theme.MUTED,
            size=12,
        )

    def make_parameter_card(parameter):
        data_type = FLD_PARAMETER_DEFINITIONS[parameter]

        enabled = (
            parameter in data
            and parameter not in disabled_parameters
        )

        current_value = data.get(
            parameter,
            copy.deepcopy(FLD_DEFAULTS[parameter]),
        )

        editor = make_parameter_editor(
            parameter,
            data_type,
            current_value,
            parameter_disabled=disabled or not enabled,
        )

        label = FLD_LABELS.get(
            parameter,
            parameter.replace("_", " ").title(),
        )

        description = FLD_DESCRIPTIONS.get(
            parameter,
            "",
        )

        return ft.Container(
            padding=14,
            bgcolor=theme.BORDER,
            border_radius=9,
            border=ft.Border.all(1, theme.BUTTON),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                expand=True,
                                spacing=3,
                                controls=[
                                    ft.Text(
                                        label,
                                        color=theme.TEXT,
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.Text(
                                        description,
                                        color=theme.MUTED,
                                        size=11,
                                    ),
                                ],
                            ),
                            ft.Switch(
                                value=enabled,
                                active_color=theme.ACCENT,
                                disabled=disabled,
                                on_change=lambda e, p=parameter: toggle_parameter(
                                    p,
                                    e.control.value,
                                ),
                            ),
                        ],
                    ),
                    ft.Container(
                        content=editor,
                        opacity=1 if enabled else 0.4,
                    ),
                ],
            ),
        )

    def render(update=False):
        root.controls.clear()

        for group_name, parameters in FLD_GROUPS.items():
            cards = [
                make_parameter_card(parameter)
                for parameter in parameters
            ]

            root.controls.append(
                ft.Column(
                    spacing=10,
                    controls=[
                        ft.Text(
                            group_name,
                            color=theme.ACCENT,
                            size=15,
                            weight=ft.FontWeight.BOLD,
                        ),
                        *cards,
                    ],
                )
            )

        if update:
            root.update()

    render()

    return root