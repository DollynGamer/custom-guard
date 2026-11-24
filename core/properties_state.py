
import copy
import json
import os
import tempfile

from pathlib import Path
from core.localization_manager import translate


STATE_VERSION = 1
STATE_DIRECTORY = ".ultraCG"
STATE_FILENAME = "properties_state.json"
SPOILER_STATE_FILENAME = "spoiler_properties_state.json"


def get_state_path(project_path, filename=STATE_FILENAME):
    return (
        Path(project_path).resolve()
        / STATE_DIRECTORY
        / filename
    )


def make_default_state():
    return {
        "version": STATE_VERSION,
        "properties": {},
        "disabled_properties": [],
        "disabled_fld_parameters": [],
    }


def load_properties_state(project_path, filename=STATE_FILENAME):
    state_path = get_state_path(project_path, filename)

    if not state_path.is_file():
        return make_default_state()

    try:
        with state_path.open("r", encoding="utf-8") as file:
            state = json.load(file)

    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            translate("properties_state.could_not_read_properties_state_exc", exc=exc)
        ) from exc

    if not isinstance(state, dict):
        raise ValueError(translate("properties_state.invalid_properties_state_format"))

    properties = state.get("properties", {})
    disabled_properties = state.get("disabled_properties", [])
    disabled_fld = state.get("disabled_fld_parameters", [])

    if not isinstance(properties, dict):
        raise ValueError(translate("properties_state.invalid_properties_state_data"))

    if not isinstance(disabled_properties, list):
        raise ValueError(translate("properties_state.invalid_disabled_properties_list"))

    if not isinstance(disabled_fld, list):
        raise ValueError(translate("properties_state.invalid_disabled_fld_parameters_list"))

    return {
        "version": STATE_VERSION,
        "properties": copy.deepcopy(properties),
        "disabled_properties": list(disabled_properties),
        "disabled_fld_parameters": list(disabled_fld),
    }


def merge_properties_state(document, state):
    disk_data = copy.deepcopy(document.data)
    saved_data = copy.deepcopy(state["properties"])

    disabled_properties = set(state["disabled_properties"])
    disabled_fld = set(state["disabled_fld_parameters"])

    merged = {}

    for name, saved_value in saved_data.items():

        if name in disk_data:
            current_value = disk_data[name]

            disabled_properties.discard(name)

            if (
                name == "fld_parameters"
                and isinstance(saved_value, dict)
                and isinstance(current_value, dict)
            ):
                combined = copy.deepcopy(saved_value)

                for parameter, parameter_value in current_value.items():
                    combined[parameter] = copy.deepcopy(parameter_value)
                    disabled_fld.discard(parameter)

                for parameter in list(combined):
                    if (
                        parameter not in current_value
                        and parameter not in disabled_fld
                    ):
                        combined.pop(parameter)

                merged[name] = combined

            else:
                merged[name] = copy.deepcopy(current_value)

        elif name in disabled_properties:
            merged[name] = copy.deepcopy(saved_value)

        elif name == "fld_parameters" and isinstance(saved_value, dict):
            preserved = {
                parameter: copy.deepcopy(parameter_value)
                for parameter, parameter_value in saved_value.items()
                if parameter in disabled_fld
            }

            if preserved:
                merged[name] = preserved

    for name, value in disk_data.items():
        if name not in merged:
            merged[name] = copy.deepcopy(value)

    disabled_properties.intersection_update(merged)

    fld_data = merged.get("fld_parameters", {})

    if isinstance(fld_data, dict):
        disabled_fld.intersection_update(fld_data)
    else:
        disabled_fld.clear()

    document.data.clear()
    document.data.update(merged)

    state["properties"] = copy.deepcopy(merged)
    state["disabled_properties"] = sorted(disabled_properties)
    state["disabled_fld_parameters"] = sorted(disabled_fld)

    return state


def save_properties_state(
    project_path,
    document,
    disabled_properties=None,
    disabled_fld_parameters=None,
    filename=STATE_FILENAME,
):
    state_path = get_state_path(project_path, filename)
    state_directory = state_path.parent

    disabled_properties = set(disabled_properties or [])
    disabled_fld_parameters = set(disabled_fld_parameters or [])

    properties = copy.deepcopy(document.data)

    disabled_properties.intersection_update(properties)

    fld_data = properties.get("fld_parameters", {})

    if isinstance(fld_data, dict):
        disabled_fld_parameters.intersection_update(fld_data)
    else:
        disabled_fld_parameters.clear()

    state = {
        "version": STATE_VERSION,
        "properties": properties,
        "disabled_properties": sorted(disabled_properties),
        "disabled_fld_parameters": sorted(disabled_fld_parameters),
    }

    state_directory.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".properties_state_",
            suffix=".tmp",
            dir=state_directory,
        )

        temporary_path = Path(temporary_name)

        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(
                state,
                file,
                indent=4,
                ensure_ascii=False,
                allow_nan=False,
            )

            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

        with temporary_path.open("r", encoding="utf-8") as file:
            json.load(file)

        os.replace(temporary_path, state_path)
        temporary_path = None

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()