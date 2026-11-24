# Introduction

There are several functions in **Frickbear's**. In this document, we will go through each of them, as documented by the developer in the `README.txt`, `README_ForParameters.txt`, and `SPOILER_README.txt` files.

___
# Audio

- `playSound`: Plays a sound effect.
    - `sound`: Refers to a sound asset in the game.
    - `priority`: A number that defines the priority of the sound channel *(all instances of this are set to 10 in the game, so you can leave it as is if you don't understand it!)*.
    - `loop`: Determines whether the sound will loop or not. Usually set to false.
    - `volume`: A number that determines the sound's volume/gain *(0 = 0% volume, 0.5 = 50% volume, and 1 = 100% volume)*.
- `stopSound`: Stops a currently playing sound effect.
    - `sound`: Has the same meaning as mentioned above.
- `playMusic`: Plays a music track.
    - `track`: Refers to a sound asset within the game. Music tracks usually have the "mus_" prefix.
    - `volume`: Has the same meaning as mentioned above.
- `fadeMusic`: Gradually changes a sound's volume to a new level over a specified period of time. Usually used for music tracks, but it works with any type of sound!
    - `sound`: Refers to the sound asset whose volume will be changed.
    - `newVolume`: A number that defines the new volume level of the sound. Uses the same scale mentioned above.
    - `ms`: A number representing the time, **in milliseconds**, required for the volume change to take place. 1000ms = 1 second.

___
# Screen

- `fadeOut`: Fades the screen to black.
    - `seconds`: A number that determines how long it takes to complete.
- `fadeIn`: Same as above, but fades the screen in from black.

___
# Actors

- `addActor`: Adds a character to the current scene.
    - `pose`: A number that defines the character's initial pose.
    - `sprite`: Text indicating the sprite asset to be used by the character *(must be either "sTalksprites_Vanny" or "sTalksprites_Michael")*.
- `setActor`: Sets the pose of the current actor.
    - `pose`: A number that determines the pose the currently focused actor will switch to.
- `switchActor`: Switches focus to the other actor in the scene.
    - `pose`: A number that determines the pose the actor will assume.
    - `focus`: A number that defines which actor should be focused on *(must be 0 for the main actor and 1 for the secondary actor)*.
    - `sprite`: An optional variable, a string that determines which sprite the actor will use. It should only be used when initializing the secondary actor *(i.e., the first time this function is called)*.
- `removeActor`: Removes the current actor from the scene.

___
# Progression

- `salvage`: Advances to the next salvage sequence.
- `credits`: Goes to the game's credits screen.
- `night6`: Goes to the sixth night.
    - `route`: Refers to the route used to access the sixth night. Must be either "vanny" or "michael".

___
# Story

- `talbertReveal`: Reveals the player holding Talbert's files as part of the Ultimate night five scene.
- `talbertPuppet`: Same as above, but for when switching to the shot of the Marionette looming over them.
- `talbert`: Goes to the scene in which the player reads Talbert's files.