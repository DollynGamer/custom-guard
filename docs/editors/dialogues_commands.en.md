# Introduction

There are several commands in **Frickbear's**. In this document, we will go through each of them, as documented by the developer in the `README.txt`, `README_ForParameters.txt`, and `SPOILER_README.txt` files.

___
# Control

- `_skip`: Skips the user's input on the next dialogue line. Useful when you want a character's line to be interrupted by something.

- `_delay`: Used to delay the reading of the next dialogue line for a specified amount of time.

    The `frames` argument defines the duration of this delay in frames. **Frickbear's** runs at 60 frames per second, so 60 frames = one second of delay.

- `_lock`: Prevents the next dialogue line from accepting user input to proceed or speed up the line's display.

    Note that this command should only be used in conjunction with the `_skip` command!

- `_buffer`: Has no visual effect. Its sole purpose is to allow two `_func` commands to be placed one immediately after the other.

    If this is the case, place a `_buffer` command between them.

___
# Effects

- `_effect`: Applies an effect to the **previous dialogue line**.

The first and last affected letters are defined using the numbers in the `startingChar` and `endingChar` arguments.

The effect type is, of course, defined in the `type` argument, which can be either "Shake" or "Spin". However, only the Shake effect is used in the game.

___
# Special

- `_prescripted_sequence`: Allows you to play one of two pre-scripted scenes, both related to the "Ultimate" route. They are:
    - `mci`: Plays the scene in which Vanny explains the Missing Children Incident on the fourth night.
    - `talbert`: Plays the scene in which the three supporting characters discuss among themselves on the fifth night *(starting with the guard's usual final line before this happens)*.

- `_money`: Accesses the dialogue that occurs when a player simultaneously meets the requirements for the Money route and another route.

- `_option`: This value was not documented by the developer and **is not recommended for use! Simply keep the original values if they exist!** However, its behavior appears to be the following: you can define the option's name *(e.g., Michael)* and what happens when you select that option *(e.g., ChoiceConfirmUlt_Good)*.

___
# Containers

- `_func`: Perhaps the most complex command available: it accepts a list of [functions](../editors/dialogues_functions.md) to be executed when this line is reached.

Note that you should not place two or more `_func` commands in a row, as the game will only execute the last one.

If you need to execute multiple [functions](../editors/dialogues_functions.md), include them all in the same command or, if necessary, use `_buffer`.

Remember that this command **CANNOT** execute other commands! It is only meant to execute specific [functions](../editors/dialogues_functions.md). **Do not confuse the two!**

`_split`:

Perhaps the second most complex command available. In fact, it might even be the most complex one.

Unless you feel confident using this command, I recommend leaving it alone. All the story branches in the game are already included in the template scripts, so you only need to edit the text as needed.

This command allows you to create branching paths in the script based on story conditions. Branches can be placed inside other branches *(nested)*! Feel free to use them if needed.

`isGlobalScope?` defines whether the data referenced in the next argument should be treated as a global variable. Otherwise, it will look for the value in a predefined struct, explained in the following argument.

`dataName` is the name of the variable or data that will be compared with the next argument.

If the previous argument is true, this field must reference a global variable, such as "**global.Night**". Otherwise, it must reference one of the predefined data values listed below:

- `IsGood`: Is the player currently on the Good route? *(This means they have collected all masks up to the current night.)*
- `IsEvil`: Is the player currently on the Evil route? *(They have salvaged all of Vanny's animatronics up to this night.)*
- `IsUltimate`: Is the player currently on the Ultimate route? *(Refers to both the Good and Evil routes. The Money route is not considered.)*
- `WasGood`: Was the player previously on the Good route? *(They were collecting all masks, although they may no longer be doing so.)*
- `WasEvil`: Was the player previously on the Evil route? *(They were salvaging all of Vanny's animatronics, although they may no longer be doing so.)*
- `WasUltimate`: Was the player previously on the Ultimate route? *(They were on the Ultimate route but stopped collecting the required item sets.)*
- `HasTalbert`: Does the player currently have Talbert's files?

`valueToCompare` is much simpler: it is simply the value to be compared against `dataName`.

`isEqualPath` and `isDifferentPath` represent different sets of dialogue that are displayed depending on how the values of `dataName` and `valueToCompare` relate to each other *(i.e., whether they are equal or different)*.