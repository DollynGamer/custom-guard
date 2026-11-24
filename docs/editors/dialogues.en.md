# Introduction

The Dialogue Editor is quite complex compared to the other editors, as there are several dialogues and commands in **Frickbear's**, and not everything is particularly beginner-friendly. For this reason, we recommend following the same structure as the template dialogues. And, if you'd like, experiment a little with the commands!

___
# Categories

There are 5 categories: **Opening**, **Bar Conversations**, **Cutscenes**, **Endings**, and **Boatride**. Each contains one or more `.txt` files.

___
# Preview

The **Next** and **Previous** buttons allow you to advance or go back one dialogue in the preview. It follows commands in a similar manner to the original game, which should help you visualize how each command works without having to open and close **Frickbear's** several times.

Above the **Dialogue** position, a warning will be displayed if you are viewing a dialogue within a **Split**: **Equal Branch** and **Different Branch**.

___
# Commands

You can only place **Commands** in dialogues belonging to the **Cutscenes** category. If your goal is to understand the commands in more detail, [click here](../editors/dialogues_commands.md).

___
# Legacy

**Legacy** dialogues do not support character names, let alone commands.

___
# Bar Conversations

Dialogues that appear in the bar in **Four Layers Down**.

You can add new characters to **Bar Conversations**, for both `give.txt` and `receive.txt`, using the "+" button next to the list of names in **Conversations**.

New characters allow you to create conversations between your guard and characters **originally from Frickbear's**, as well as characters from other mods *(such as the one already included in the template: **Luigi (Basic Guard Template)**)*.

Whenever you use a character from another mod, make sure to use the guard's **FOLDER** name. **Frickbear's** uses the folder name as the guard's internal name. And yes, you **must** include the parentheses if they are present in the folder name! **Frickbear's** automatically discards any text enclosed in parentheses, allowing compatibility between multiple custom guards that share the same first name.

| Original | In-Game |
| :---: | :---: |
| Luigi (Basic Guard Template) | Luigi |

You may have noticed that `receive.txt` is the only file that includes a **"GENERIC"** entry. This allows **YOUR** guard to have dialogue with any other character you haven't defined *(essentially, a default dialogue)*.

___
# Cutscenes

You may have noticed that there are many dialogues in this category. This is because there is a dialogue for every ending in **Frickbear's**, so this is probably where you'll spend most of your time editing.

We recommend keeping most of these dialogues as they are and only changing your character's name and lines, especially in `cutscene_Midnight_Failed.txt`, as it contains several branches and can be somewhat complex, particularly for beginners.

If your goal is to understand the commands in more detail, [click here](../editors/dialogues_commands.md).

You can reorder dialogue blocks using drag and drop. Hold the left mouse button on the six dots next to the dialogue number.

Whenever you enter a character's name in a dialogue, the current **Speaker** icon updates automatically. This icon supports [original character names from **Frickbear's**](../editors/dialogues_characters.md) as they appear in the game *(e.g., Hooded Man)*, as well as custom guard names *(which currently only include Grike and Luigi. You can add more custom guards inside the **Ultra Custom Guard** folder, but this can be a bit complicated. So, only do this if you're somewhat familiar with `.json`)*.

You can also use "**Self**" as a name. **Ultra Custom Guard** will automatically interpret this value as your **folder name** *(but only when the file is saved; while editing, it will still display Self)*. So, be a little careful with this, and we recommend entering the name manually instead.

___
# Endings

There are two files: `ending_dialogue.txt` and `cutscene_Cassidy.txt`. It may be a little confusing to have two `.txt` files for the same thing, but `ending_dialogue.txt` is a **Legacy** dialogue file kept for compatibility, although it is still used by many custom guards.

To use the updated version, `cutscene_Cassidy.txt`, you need to enable "**New Cassidy Dialogue**" in the [Properties Editor](app://properties), under the **Spoiler** category. It is the first option.

Next to **Dialogue** in `ending_dialogue.txt`, there is a **Photo Caption** button, which corresponds to the descriptive text of the guard's photograph shown in the ending credits.

___
# Boatride

Nothing special here, just the dialogues for the boat ride at the end of **Four Layers Down**.