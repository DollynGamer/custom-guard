# Introduction

This is a fairly simple editor. Everything you need to know is already explained in the menus themselves, but I'll leave a few extra details in this documentation, just in case.

Since there are 3 categories, I'll separate them to make things easier.

___
# Guard Images

- `icon.png` *Guard Icon*: A 48x48 image that serves as the guard's general icon. Usually, this is a front-facing image of their face.
- `portrait.png` *Guard Portrait*: The guard's portrait in the Extras Gallery. It can have whatever resolution you want! Think of it as the guard's main key art.
- `outside.png` *Outside Portrait*: A 640x256 image that appears during the opening scene. It should depict the guard looking up toward the pizzeria.
- `silhouette.png` *Silhouette*: A 96x128 image depicting the guard's silhouette, standing in front of the pizzeria after getting out of the taxi.
- `reflection.png` *Monitor Reflection*: A 1280x360 image showing the guard looking at the monitor as they open it. The image should be divided into two halves: the left half shows the guard in a normal situation, while the right half shows them in a dangerous situation.
- `minigame.png` *Minigame Sprites*: A 64x16 image depicting four frames of the guard, as they appear during the intervals preceding the salvage sequences.

  Make sure to use only the four colors present in the example; otherwise, they won't be recolored properly when switching between different locations.
- `selection.png` *Selection*: A 960x360 image of your guard, shown from the front, usually looking toward the player, and divided into two halves: the left half shows the guard in full color, while the right half features the same design completely darkened, with only the eyes visible.
- `mask.png` *Mask Interior*: A 1280x480 image depicting the inside of the mask worn by your guard. Like `reflection.png`, it should be divided into two halves: the left half corresponds to your guard's default mask, while the right half refers to the version displayed when the "Cool Glasses" upgrade is active. The top and bottom 60 pixels are hidden while the mask is being worn; the bottom section only becomes visible when the guard puts the mask on.

___
# Endings

All images must be 640x360.

There is a preview option; if you have the **Image Bases (NOT USED INGAME)** folder, you can preview your custom images with their respective backgrounds.

- `evil.png` *Evil Ending*: Should appear in a corner as one of the fire's victims, with their name mentioned in the obituaries. Use **Times New Roman** or find a creative way to hide the space where the name should be!
- `good.png` *Good Ending*: The image should show them looking at the sunrise and, more specifically, at the balloons drifting away.
- `money.png` *Money Ending*: Should depict them sitting uncomfortably at the dinner table, with the boss's hand resting on their shoulder or back.
- `slacker.png` *Slacker Ending*: Should depict them relaxing at home, with the soft glow of the TV illuminating them as they spend their free time.

Of course, feel free to break these conventions however you like! These are just what *usually* happens. Feel free to be bold!

___
# Cutscenes

As mentioned earlier, there is a preview option for some images.

*(Version 2.1.4 or higher)* You can now include custom **Michael** and **Vanny** `talksprites` in parking lot cutscenes involving custom guards!

- Cutscenes
    - `conversation.png` *Conversation*: An 800x232 image of your guard, shown from the side and looking down toward the right. The image is divided into two halves: the left half shows the guard standing, watching **Cassidy**, while the right half shows the guard crouching, approaching **Cassidy**, and speaking, usually with their mouth open.
    - `endphoto.png` *Ending Photo*: A 280x360 image depicting a Polaroid photo of your guard after the events of the "Ultimate" route. Where are they now? That's up to you!
    - `files.png` *Files*: A 480x232 image of the guard, viewed from a low angle, looking at Talbert's files.
    - `gameover.png` *Game Over*: A 240x232 image consisting of a grayscale drawing of the guard's corpse, with their bloodied face covered by a cartoon-style skull.
    - `heldfiles.png` *Held Files*: A 585x232 image consisting of a three-frame loop showing the guard holding Talbert's files. It can be removed if your guard's hand looks visually similar to a regular hand.
    - `springtrap.png` *Springtrap*: A 480x232 image of the guard at a straight-on, low angle, symmetrical shot. The space above them should remain clear, and if the figure's outline is white, part of it should be cropped out to allow for better integration.
- Extra
    - `extramichael_.png`: These are additional Michael `talksprites`, sized 640x256, intended for custom dialogue scenes. Although there is only one here, you can add as many as you want, just make sure to number them correctly (02, 03, 04, etc.). You can make them appear in-game using the [function](../editors/dialogues_functions.md) `setActor` and setting the numeric value to something higher than the number of sprites available in the original game. Michael's custom sprites start at 7, so if you want `extramichael_01` to appear in-game, use `"setActor", 7` *(8, 9, 10, 11, etc.)*.
    - `extravanny_.png`: The same applies to Vanny. Her custom sprites start at index 9, so to make `extravanny_01` appear in-game, enter `"setActor", 9` *(10, 11, 12, 13, etc.)*.
    - These dialogue sprites don't necessarily have to belong to Vanny or Michael. You can use this feature to include additional characters in dialogue scenes who otherwise wouldn't appear!