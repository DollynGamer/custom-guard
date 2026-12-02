from dataclasses import dataclass, field
from pathlib import Path
from core.localization_manager import translate


POSES_DIRECTORY = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "characters"
    / "original"
    / "poses"
)

ACTOR_SPRITES = {
    "sTalksprites_Michael": {
        "name": "Michael",
        "max_pose": 5,
    },
    "sTalksprites_Vanny": {
        "name": "Vanny",
        "max_pose": 8,
    },
}

EXTRA_POSES = {
    "sTalksprites_Michael": 7,
    "sTalksprites_Vanny": 9,
}


@dataclass
class SceneActor:
    sprite: str
    pose: int
    project_path: Path | None = None

    @property
    def name(self):
        return ACTOR_SPRITES[self.sprite]["name"]

    @property
    def image_path(self):
        return get_actor_image_path(
            self.sprite,
            self.pose,
            self.project_path,
        )


@dataclass
class SceneState:
    actors: dict = field(default_factory=dict)
    focused_actor: int = 0
    issues: list = field(default_factory=list)
    project_path: Path | None = None

    @property
    def visible_actors(self):
        return [
            (slot, actor)
            for slot, actor in sorted(self.actors.items())
        ]


def get_actor_image_path(sprite, pose, project_path=None):
    if sprite not in ACTOR_SPRITES:
        return None

    if not isinstance(pose, int) or isinstance(pose, bool) or pose < 0:
        return None

    actor_info = ACTOR_SPRITES[sprite]
    max_pose = actor_info["max_pose"]

    # original talksprites
    if pose <= max_pose:
        return POSES_DIRECTORY / f"{sprite}_{pose}.png"

    # extra cutscene sprites
    extra_start = EXTRA_POSES[sprite]

    if pose < extra_start or project_path is None:
        return None

    extra_index = pose - extra_start + 1
    character_name = actor_info["name"].lower()

    return (
        Path(project_path)
        / "SPOILERS"
        / "cutscenes"
        / f"extra{character_name}_{extra_index:02d}.png"
    )


def validate_actor(sprite, pose, project_path=None):
    path = get_actor_image_path(
        sprite,
        pose,
        project_path,
    )

    return path is not None and path.is_file()


def add_actor(state, pose, sprite):
    if not validate_actor(sprite, pose, state.project_path):
        state.issues.append(
            translate("dialogue_scene.invalid_actor_or_pose_sprite_pose", sprite=sprite, pose=pose)
        )
        return

    state.actors[0] = SceneActor(
        sprite=sprite,
        pose=pose,
        project_path=state.project_path,
    )

    state.focused_actor = 0


def set_actor(state, pose):
    # change the pose of the currently focused actor

    actor = state.actors.get(state.focused_actor)

    if actor is None:
        state.issues.append(
            translate("dialogue_scene.setactor_called_without_an_active_actor")
        )
        return

    if not validate_actor(actor.sprite, pose, state.project_path):
        state.issues.append(
            translate("dialogue_scene.invalid_pose_for_name_pose", name=actor.name, pose=pose)
        )
        return

    actor.pose = pose


def switch_actor(state, pose, focus, sprite=None):
    # switch focus and optionally initialize the secondary actor

    if focus not in (0, 1):
        state.issues.append(
            translate("dialogue_scene.invalid_actor_focus_focus", focus=focus)
        )
        return

    actor = state.actors.get(focus)

    if actor is None:
        if sprite is None:
            state.issues.append(
                translate("dialogue_scene.actor_focus_does_not_exist_and", focus=focus)
            )
            return

        if not validate_actor(sprite, pose, state.project_path):
            state.issues.append(
                translate("dialogue_scene.invalid_actor_initialization_sprite_pose", sprite=sprite, pose=pose)
            )
            return

        state.actors[focus] = SceneActor(
            sprite=sprite,
            pose=pose,
            project_path=state.project_path,
        )

    else:
        if sprite is not None and sprite not in ACTOR_SPRITES:
            state.issues.append(
                translate("dialogue_scene.invalid_actor_sprite_sprite", sprite=sprite)
            )
            return

        target_sprite = sprite or actor.sprite

        if not validate_actor(target_sprite, pose, state.project_path):
            state.issues.append(
                translate("dialogue_scene.invalid_pose_for_actor_focus_pose", focus=focus, pose=pose)
            )
            return

        actor.sprite = target_sprite
        actor.pose = pose
        actor.project_path = state.project_path

    state.focused_actor = focus


def remove_actor(state):
    # remove the currently focused actor

    if state.focused_actor not in state.actors:
        state.issues.append(
            translate("dialogue_scene.removeactor_called_without_an_active_actor")
        )
        return

    del state.actors[state.focused_actor]

    # if the focused actor was removed, focus the remaining actor
    if state.actors:
        state.focused_actor = next(iter(sorted(state.actors)))
    else:
        state.focused_actor = 0


def execute_function(state, function):
    # execute one recognized actor-related function

    if not isinstance(function, (list, tuple)) or not function:
        return

    name = function[0]
    args = list(function[1:])

    if name == "addActor":
        if len(args) != 2:
            state.issues.append(
                translate("dialogue_scene.addactor_expects_pose_and_sprite")
            )
            return

        pose, sprite = args
        add_actor(state, pose, sprite)

    elif name == "setActor":
        if len(args) != 1:
            state.issues.append(
                translate("dialogue_scene.setactor_expects_one_pose")
            )
            return

        set_actor(state, args[0])

    elif name == "switchActor":
        if not args or not isinstance(args[0], (list, tuple)):
            state.issues.append(
                translate("dialogue_scene.switchactor_expects_pose_focus")
            )
            return

        if len(args[0]) != 2:
            state.issues.append(
                translate("dialogue_scene.switchactor_expects_pose_focus")
            )
            return

        pose, focus = args[0]
        sprite = args[1] if len(args) > 1 else None

        switch_actor(
            state,
            pose,
            focus,
            sprite,
        )

    elif name == "removeActor":
        if args:
            state.issues.append(
                translate("dialogue_scene.removeactor_does_not_expect_arguments")
            )
            return

        remove_actor(state)


def execute_block(state, block):
    # process actor functions contained in an editor block

    if block.command != "_func":
        return

    for editor_function in block.functions:
        function = editor_function.source
        execute_function(state, function)


def build_scene_state(blocks, selected_block=None, project_path=None):
    state = SceneState(
        project_path=(
            Path(project_path).resolve()
            if project_path is not None
            else None
        )
    )

    def process_until_target(current_blocks, target):
        for block in current_blocks:

            if block is target:
                return True

            if block.kind == "function":
                execute_block(state, block)

            elif block.kind == "split":
                if process_until_target(block.equal_branch, target):
                    return True

                if process_until_target(block.different_branch, target):
                    return True

        return False

    if selected_block is None:
        for block in blocks:
            if block.kind == "function":
                execute_block(state, block)

        return state

    process_until_target(blocks, selected_block)

    return state