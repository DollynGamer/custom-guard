from copy import deepcopy

from core.dialogue_commands import COMMAND_DEFINITIONS
from core.dialogue_models import EditorBlock
from core.dialogue_scene import build_scene_state


def create_command_block(command):
    definition = COMMAND_DEFINITIONS.get(command)

    if definition is None:
        return None

    if command == "_split":
        arguments = [
            False,
            "IsGood",
            True,
        ]

        return EditorBlock(
            kind="split",
            source=[
                "_split",
                *deepcopy(arguments),
                [],
                [],
            ],
            arguments=arguments,
            equal_branch=[],
            different_branch=[],
            editable=True,
        )

    if command == "_func":
        return EditorBlock(
            kind="function",
            source=["_func", []],
            functions=[],
            editable=False,
        )

    arguments = []

    for parameter in definition.get("parameters", []):
        if parameter.get("optional", False):
            continue

        arguments.append(
            deepcopy(parameter.get("default"))
        )

    return EditorBlock(
        kind="command",
        source=[command, *deepcopy(arguments)],
        command=command,
        arguments=arguments,
        editable=definition.get("editable", False),
    )


def get_scene_actors(conversation, target_block, project_path=None):
    if conversation is None:
        return {}, None

    selected_index = None

    if target_block is not None:
        for index, block in enumerate(conversation.blocks):
            if block is target_block:
                selected_index = index
                break

    scene = build_scene_state(
        conversation.blocks,
        selected_index=selected_index,
        project_path=project_path,
    )

    return scene.actors, getattr(scene, "focused_actor", None)