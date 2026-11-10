from copy import deepcopy
from core.dialogue_models import EditorBlock, EditorDocument, EditorFunction


def serialize_function(function: EditorFunction):
    if not isinstance(function, EditorFunction):
        raise ValueError("Invalid editor function.")

    source = deepcopy(function.source)

    if not function.editable:
        return source

    if (
        not isinstance(source, list)
        or not source
        or not isinstance(function.name, str)
        or not function.name
        or not isinstance(function.arguments, list)
    ):
        raise ValueError("Invalid function data.")

    result = [function.name]
    
    for arg in function.arguments:
        if isinstance(arg, list):
            result.append(deepcopy(arg))
        else:
            result.append(deepcopy(arg))

    return result


def serialize_functions(functions):
    return [
        serialize_function(function)
        for function in functions
    ]


def serialize_block(block: EditorBlock):
    # reconstruct a source entry from an editor block
    # unknown fields and extra parameters are preserved

    source = deepcopy(block.source)

    if block.kind == "dialogue":
        if (
            not isinstance(source, list)
            or len(source) < 2
            or not isinstance(block.text, str)
            or not isinstance(block.speaker, str)
        ):
            raise ValueError("Invalid dialogue block.")

        source[0] = block.text
        source[1] = block.speaker
        return source

    if block.kind == "legacy_dialogue":
        if not isinstance(block.text, str):
            raise ValueError("Legacy dialogue must be a string.")

        return block.text

    if block.kind == "split":
        if (
            not isinstance(source, list)
            or len(source) < 6
            or source[0] != "_split"
            or not isinstance(source[4], list)
            or not isinstance(source[5], list)
            or len(block.arguments) != 3
        ):
            raise ValueError("Invalid _split block.")

        source[1:4] = deepcopy(block.arguments)
        source[4] = serialize_blocks(block.equal_branch)
        source[5] = serialize_blocks(block.different_branch)

        return source

    if block.kind == "function":
        if (
            not isinstance(source, list)
            or len(source) < 2
            or source[0] != "_func"
            or not isinstance(block.functions, list)
        ):
            raise ValueError("Invalid _func block.")

        source[1] = serialize_functions(block.functions)
        return source

    if block.kind == "command":
        if (
            not isinstance(source, list)
            or not source
            or not isinstance(block.command, str)
            or not block.command.startswith("_")
            or not isinstance(block.arguments, list)
        ):
            raise ValueError("Invalid command block.")

        return [block.command, *deepcopy(block.arguments)]

    if block.kind == "unknown":
        return source

    raise ValueError(f"Unsupported editor block kind: {block.kind}")


def serialize_blocks(blocks):
    # serialize a sequence without changing the editor model

    return [
        serialize_block(block)
        for block in blocks
    ]


def serialize_document(model: EditorDocument):
    # reconstruct the complete document as python data, this function does not write files

    if not isinstance(model.original_data, dict):
        raise ValueError("Original document must be an object.")

    result = deepcopy(model.original_data)

    if model.category == "bar":
        names = [
            conversation.name
            for conversation in model.conversations
        ]

        if (
            len(names) != len(set(names))
            or not all(
                isinstance(name, str) and name
                for name in names
            )
        ):
            raise ValueError(
                "Conversation names must be unique and non-empty."
            )

        if (
            model.path.name == "receive.txt"
            and "GENERIC" not in names
        ):
            raise ValueError(
                "Receive dialogue requires a GENERIC conversation."
            )

        return {
            conversation.name: serialize_blocks(
                conversation.blocks
            )
            for conversation in model.conversations
        }

    if (
        len(model.conversations) != 1
        or model.conversations[0].name != "DIALOGUE"
    ):
        raise ValueError(
            "Expected exactly one DIALOGUE conversation."
        )

    result["DIALOGUE"] = serialize_blocks(
        model.conversations[0].blocks
    )

    # keep the original root field order when possible
    # metadata may contain FIRST_PERSON, PHOTO_CAPTION, or other game-specific fields
    for key in list(result):
        if key != "DIALOGUE" and key not in model.metadata:
            del result[key]

    for key, value in model.metadata.items():
        if key == "DIALOGUE":
            raise ValueError(
                "DIALOGUE cannot be stored as metadata."
            )

        result[key] = deepcopy(value)

    # keep ending legacy metadata in the expected order
    if model.category == "ending_dialogue":
        ordered_keys = [
            key
            for key in result
            if key not in {"FIRST_PERSON", "PHOTO_CAPTION"}
        ]

        if "FIRST_PERSON" in result:
            ordered_keys.append("FIRST_PERSON")

        if "PHOTO_CAPTION" in result:
            ordered_keys.append("PHOTO_CAPTION")

        result = {
            key: result[key]
            for key in ordered_keys
        }

    return result


def compare_round_trip(document, model):
    # compare the reconstructed structure against parsed source data

    reconstructed = serialize_document(model)

    return {
        "equal": reconstructed == document.data,
        "original": deepcopy(document.data),
        "reconstructed": reconstructed,
    }