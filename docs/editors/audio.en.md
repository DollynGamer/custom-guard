# Introduction

This is a fairly simple editor focused exclusively on audio, such as music and voice lines. You can either add new audio files *(for custom voice lines)* or replace the ones already present in the files.

**NOTE:** Unlike the slider in the [properties editor](../editors/properties.md), this volume adjustment is **completely local**. This means setting it too low or too high **won't affect the volume in the actual game!**
___
# Voice Lines

All voice lines are `.ogg` files, accompanied by a corresponding `.txt` file for subtitles. They are stored in the "**voicelines**" folder.

It is worth mentioning that if you cannot find or record voice lines for your guard, you can simply leave this folder empty, and the game will continue to work perfectly fine.

**NOTE:** The file name should follow a format such as `voc_selection_01` *(02, 03, etc.)* for the voice line. You can include as many voice lines of each type as you want, just make sure to number them all!

- `voc_selection_.ogg`: Voice lines played when selecting this guard or recruiting them from the shop.
- `voc_die_.ogg`: Voice lines played when losing a life.
- `voc_gameover_.ogg`: Lines displayed on the results screen after losing a game.
- `voc_victory_.ogg`: Lines displayed on the results screen after successfully completing a game.
- `voc_salvageopening.ogg`: A voice line spoken by a specific boss, replacing the usual phrase: "Well, look who's here!"

The text fields contain the actual subtitles, while the associated numerical values indicate the moment *(timestamp)* at which each voice line is played. *(The first entry must always have a timestamp of 0.)* You can add as many lines as necessary.

___
# Music

Keep in mind that this editor is only meant for **replacing, adding, and removing music or sound effects**. If you want to modify any additional values, go to the [Properties](app://properties) menu. If you have any questions about the values, check the [Properties Editor documentation](../editors/properties.md).

- `musIntro.ogg`: Allows you to customize the musical theme played during your guard's introduction on the title screen.
- `sfxGameOver.ogg`: Same as above, but for the theme played when dying to an animatronic.
- `sfxVictory.ogg`: Same as above, but when completing a night. Keep in mind that this replaces the "6:00 AM" track, **NOT** the alarm clock sound.
- `sfxVictory5.ogg`: Same as above, but when completing the fifth night. As with the previous one, this replaces the "6:00 AM (Night 5)" track, but not the bells.
- `sfxVictory6.ogg`: Same as above, but when completing the sixth night.

___
# Miscellaneous

This category was meant for any extra sounds that didn't fit under voice lines or music, but currently there is only one sound that fits here... so... it's pretty empty.

- `textsound.ogg`: A sound effect played whenever the guard speaks. It is recommended that its duration matches the provided sample to prevent the sound from overlapping with itself and becoming much louder in-game.