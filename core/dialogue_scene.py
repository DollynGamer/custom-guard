from dataclasses import dataclass, field
from pathlib import Path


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
            f"Invalid actor or pose: {sprite}, {pose}"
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
            "setActor called without an active actor."
        )
        return

    if not validate_actor(actor.sprite, pose, state.project_path):
        state.issues.append(
            f"Invalid pose for {actor.name}: {pose}"
        )
        return

    actor.pose = pose


def switch_actor(state, pose, focus, sprite=None):
    # switch focus and optionally initialize the secondary actor

    if focus not in (0, 1):
        state.issues.append(
            f"Invalid actor focus: {focus}"
        )
        return

    actor = state.actors.get(focus)

    if actor is None:
        if sprite is None:
            state.issues.append(
                f"Actor {focus} does not exist and no sprite was supplied."
            )
            return

        if not validate_actor(sprite, pose, state.project_path):
            state.issues.append(
                f"Invalid actor initialization: {sprite}, {pose}"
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
                f"Invalid actor sprite: {sprite}"
            )
            return

        target_sprite = sprite or actor.sprite

        if not validate_actor(target_sprite, pose, state.project_path):
            state.issues.append(
                f"Invalid pose for actor {focus}: {pose}"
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
            "removeActor called without an active actor."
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
                "addActor expects pose and sprite."
            )
            return

        pose, sprite = args
        add_actor(state, pose, sprite)

    elif name == "setActor":
        if len(args) != 1:
            state.issues.append(
                "setActor expects one pose."
            )
            return

        set_actor(state, args[0])

    elif name == "switchActor":
        if not args or not isinstance(args[0], (list, tuple)):
            state.issues.append(
                "switchActor expects [pose, focus]."
            )
            return

        if len(args[0]) != 2:
            state.issues.append(
                "switchActor expects [pose, focus]."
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
                "removeActor does not expect arguments."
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


def build_scene_state(blocks, selected_index=None, project_path=None):
    # reconstruct the scene from the beginning up to selected_index
    # if selected_index is None, process every top-level block
    # conditional split branches are intentionally not executed,
    # because their runtime conditions are not available here

    state = SceneState(
        project_path=(
            Path(project_path).resolve()
            if project_path is not None
            else None
        )
    )

    if selected_index is None:
        selected_index = len(blocks) - 1

    selected_index = max(
        -1,
        min(selected_index, len(blocks) - 1),
    )

    for index, block in enumerate(blocks):
        if index > selected_index:
            break

        if block.kind == "split":
            # do not guess which conditional branch executes
            continue

        execute_block(state, block)

    return state