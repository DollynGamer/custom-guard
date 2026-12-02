# Introduction

This isn't an editor, but it is a necessary menu. This is where you can export your guard to **Frickbear's** quickly and easily.

___
# Project Information

Information about the currently selected guard.

- `Project Name`: The name of your folder. Changing this name is not recommended if you have already implemented all your dialogues, as you would have to change all of them again to match the new project name.

  Changing it is only recommended if you want to add some extra information in parentheses *(for example, your character's name is **Luigi**, but there is already another **Luigi**. In this case, you can name your project **Luigi (Not the template Luigi)**. This way, your project won't conflict with the other guard)*.

*(You can also manually rename the folder if you'd like.)*

___
# Project Backups

Manage the backup files created while editing your guard.

**Ultra Custom Guard** creates backup files in case you want to restore previously saved information. All of them are stored in your project's root folder.

If you no longer want to use **Ultra Custom Guard** and don't want to keep these backup files in your project either, click the **Clear Backups** button to delete them all. *(You can also delete the **.ultraCG** folder if you really don't want to use the program anymore.)*

If you're wondering whether backup files are included when exporting your project, don't worry! **Ultra Custom Guard** automatically removes all backups *(including the **.ultraCG** folder)* during export.

**Be careful when clearing backups!** The program deletes all of them. So, if you only want to delete image backups, the other backups will also be deleted.

___
# Custom README

If you'd like to include a `README.txt` to replace the original documentation with information you find interesting, you can customize it here.

You can write any message you want. The default content is a tutorial on how to import your guard into **Frickbear's**.

___
# Export Project

- `Export as Folder`: Exports your project as a folder, essentially a copy of what you currently have, but without the **Ultra Custom Guard** folders and backup files.
- `Export as Zip`: Same as above, but exports your project as a `.zip` file.

Both options have 3 additional settings: "Include Custom README", "Clean Export", and "Remove Extra Sprites".

- `"Include Custom README"`: Includes or replaces your project's README with the custom README. If you select the "Clean Export" option, this README will still be included.
- `"Clean Export"`: Removes documentation and images that are only used during editing:
    - README.txt
    - README_ForParameters.txt
    - SPOILER_README.txt
    - Image Bases (NOT USED INGAME)
- `"Remove voicelines folder"`: Removes the "**voicelines**" folder from your export, useful if you want to keep the template files without including them in the final version.
- `"Remove songs folder"`: Removes the "**songs**" folder from your export, useful if you want to keep the template files without including them in the final version.
- `"Remove Extra Sprites"`: Removes **ALL** files named `extramichael_.png` and `extravanny_.png`. **DO NOT** enable this option if you have any custom extra sprites.

When exporting, avoid having two folders or `.zip` files with the same name. Normally, **Ultra Custom Guard** refuses to export if a file with the same name already exists.