import copy
import json
import os
import tempfile

from pathlib import Path


STATE_VERSION = 1
STATE_DIRECTORY = ".ultraCG"
STATE_FILENAME = "properties_state.json"


def get_state_path(project_path):
    return (
        Path(project_path).resolve()
        / STATE_DIRECTORY
        / STATE_FILENAME
    )


def make_default_state():
    return {
        "version": STATE_VERSION,
        "properties": {},
        "disabled_properties": [],
        "disabled_fld_parameters": [],
    }


def load_properties_state(project_path):
    state_path = get_state_path(project_path)

    if not state_path.is_file():
        return make_default_state()

    try:
        with state_path.open("r", encoding="utf-8") as file:
            state = json.load(file)

    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"Could not read properties state: {exc}"
        ) from exc

    if not isinstance(state, dict):
        raise ValueError("Invalid properties state format.")

    properties = state.get("properties", {})
    disabled_properties = state.get("disabled_properties", [])
    disabled_fld = state.get("disabled_fld_parameters", [])

    if not isinstance(properties, dict):
        raise ValueError("Invalid properties state data.")

    if not isinstance(disabled_properties, list):
        raise ValueError("Invalid disabled properties list.")

    if not isinstance(disabled_fld, list):
        raise ValueError("Invalid disabled FLD parameters list.")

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

        # property exists in both files
        if name in disk_data:
            current_value = disk_data[name]

            # the properties.txt version takes priority
            disabled_properties.discard(name)

            # special handling for Four Layers Down
            if (
                name == "fld_parameters"
                and isinstance(saved_value, dict)
                and isinstance(current_value, dict)
            ):
                combined = copy.deepcopy(saved_value)

                # values found in properties.txt are authoritative
                for parameter, parameter_value in current_value.items():
                    combined[parameter] = copy.deepcopy(parameter_value)
                    disabled_fld.discard(parameter)

                # keep only nested parameters explicitly disabled
                for parameter in list(combined):
                    if (
                        parameter not in current_value
                        and parameter not in disabled_fld
                    ):
                        combined.pop(parameter)

                merged[name] = combined

            else:
                merged[name] = copy.deepcopy(current_value)

        # property is absent from properties.txt but was disabled
        elif name in disabled_properties:
            merged[name] = copy.deepcopy(saved_value)

        # recover only disabled nested FLD parameters
        elif name == "fld_parameters" and isinstance(saved_value, dict):
            preserved = {
                parameter: copy.deepcopy(parameter_value)
                for parameter, parameter_value in saved_value.items()
                if parameter in disabled_fld
            }

            if preserved:
                merged[name] = preserved

    # include properties that were newly added to properties.txt
    for name, value in disk_data.items():
        if name not in merged:
            merged[name] = copy.deepcopy(value)

    # remove stale disabled references
    disabled_properties.intersection_update(merged)

    fld_data = merged.get("fld_parameters", {})

    if isinstance(fld_data, dict):
        disabled_fld.intersection_update(fld_data)
    else:
        disabled_fld.clear()

    document.data.clear()
    document.data.update(merged)

    # keep the normalized state available to the caller
    state["properties"] = copy.deepcopy(merged)
    state["disabled_properties"] = sorted(disabled_properties)
    state["disabled_fld_parameters"] = sorted(disabled_fld)

    return state


def save_properties_state(
    project_path,
    document,
    disabled_properties=None,
    disabled_fld_parameters=None,
):
    state_path = get_state_path(project_path)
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

        # verify the temporary file before replacing the state
        with temporary_path.open("r", encoding="utf-8") as file:
            json.load(file)

        os.replace(temporary_path, state_path)
        temporary_path = None

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()