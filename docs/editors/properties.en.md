# Introduction

One of the most important files for custom guards! It allows you to define several customizable properties, as well as multiple dialogue lines for your guard.

Note that you can add or remove any property as you wish. All of them have default values if they are not included.

### *"How can I remove a property?"*

Each block in the editor has a toggle *(On and Off)* in the upper-right corner. If you leave a block turned off when saving, the program will not include that value in the `.json` file. If it is turned on, the program will include that value when saving.

*(While turned off, the editor will not allow you to modify that block until it is enabled again.)*

___
# General

- `player_height`: Determines the guard's height during salvage sequences. It has a minimum value of 24 and a maximum value of 80. *(Default: 48)*
- `player_sneak_height`: Same as above, but for when the guard is sneaking. It has a minimum value of 8 and a maximum value of 24. *(Default: 16)*
- `bb_quiz_answer`: Defines the answer to Balloon Boy's quiz when he asks: "Why are you working here?". *(Default: "I was modded in")*

___
# Audio

**NOTE:** Unlike the slider in the [audio editor](../editors/audio.md), this volume adjustment **affects the volume in the actual game!**

- `theme_intro`: Allows you to customize the musical theme played during your guard's introduction on the title screen.

  The string must reference an `.ogg` audio file located in the "**songs**" folder, and the number must represent the music volume *(0 = 0% volume, 0.5 = 50% volume, 1 = 100% volume)*.

  Since you probably won't be changing these values manually, just use the slider to adjust the volume *(recommendation: always keep it at 100%)*.
- `theme_game_over`: Same as above, but for the theme played when dying to an animatronic.
- `theme_victory`: Same as above, but for the theme played when completing a night. Keep in mind that this replaces the "6:00 AM" track, **NOT** the alarm clock sound.
- `theme_victory_night5`: Same as above, but for the theme played when completing the fifth night. As with the previous one, this replaces the "6:00 AM (Night 5)" track, but not the bells.
- `theme_victory_night6`: Same as above, but for the theme played when completing the sixth night.

___
# Music Player

- `music_player`: Allows you to add any track from the "**songs**" folder to the **Music Player**.

  Each track can include the following values:
  - Display name.
  - File name.
  - Tempo in beats per minute (BPM).
  - Original name.
  - Original source.

  Additionally, a sixth value can be included if you want your track to loop. It must contain the loop's start and end points.

___
# Dialogues

- `maze_rules_poster`: Guard dialogue after reading the rules poster at **Freddy Fazbear's Pizza**.
- `maze_newspaper_1`: Guard dialogue after reading the newspaper clipping at **Freddy Fazbear's Pizza**.
- `maze_newspaper_2`: Same as above, but after reading the newspaper clipping at **The New & Improved Freddy Fazbear's Pizza**.
- `maze_newspaper_3`: Same as above, but after reading the newspaper clipping at **Fazbear's Frights**.
- `upgrade_cadet_story`: Dialogue for when the player interrupts **Upgrade Cadet** while he is telling the story of "Jack and the Beanstalk".
- `withered_bonnie`: Insult for when **Withered Bonnie** speaks to the guard in Spanish. *(Default: "gordo")*
- `helpy`: Dialogue for when **Helpy** offers to be a "bear friend" and the guard tries to correct him, saying he already has one.
- `psy_friend_fredbear_house`: Dialogue for when the guard arrives at the salvage location in **William's Woods** and questions the need to salvage there.
- `dreadbear`: Dialogue for when **Dreadbear** addresses the guard by saying "**YOU! NIGHT GUARD!**" before asking for a tasty snack.

___
# Spoilers

- `new_cassidy_dialogue`: If set to true, the game will look for the `cutscene_Cassidy.txt` file in the "**dialogue**" folder and use it for the dialogue that takes place when the guard starts talking to **Cassidy** during the "Ultimate" ending.

  If set to false, the game will use the `ending_dialogue.txt` file instead.

  You can use this property if you want your guard to have more dialogue options compared to the old system, or if you want **Cassidy** to talk to the guard. *(Default: false, Recommended: true)*
- `molten_freddy`: Dialogue for the moment after **Molten Freddy** reveals himself from inside the locked box.
- `circus_baby`: Dialogue regarding the guard's reaction to **Circus Baby** casually and falsely claiming that they were going to recover her.
- `animdude`: Dialogue for the awkward conversation between the guard and **Animdude**.
- `popgoes`: "If I did that, would you become my POPGOES?"
- `rodney`: Dialogue regarding the guard's disbelief in **Rodney's** supposed fame.

___
# Custom Ability

- `ability`: Defines your guard's special ability in **Four Layers Down** and **Custom Night**.

___
# Four Layers Down Parameters

- `fld_parameters`: Defines special parameters for custom abilities.

  ### Starting Selection

  - `animatronics`: Your starting list of animatronics. The default is `16` *(Marionette)*. Each additional animatronic included will reduce your Round 1 quota by 1. Therefore, don't forget to adjust the `starting_quota_increase` parameter if you want to force the player to deal with a larger number of animatronics.
  - `unkillable_animatronics`: Makes these animatronics impossible to remove by any means *(Browboy, Ultra Deathcoin, Ultra Hook, Deathcoin, Mini-Reaper, Ultra Bomb, Prize King)*.
  - `upgrades`: Defines the upgrades you start with. They will remain in your inventory even if you switch to another guard. Be careful when granting the player multiple upgrades from the same upgrade tree *(for example, having both "Overcharge" and "Overcharge+")*, as this may cause unexpected issues!
  - `minigames`: Defines the minigames you start with. Leaving this value empty means you will not start with any minigames. The default is `1, 2, 8`.
  - `consumables`: Defines the consumable items you start with. They will remain in your inventory even if you switch to another guard.

  ### Selection Modifiers

  - `boosted_animatronics`: Animatronics whose appearance rates will be increased during selection, effectively allowing you to define a custom set of Bobbiedots for your guard.
  - `boosted_shops`: Shops that will be guaranteed to appear between rounds whenever possible.
  - `disabled_shops`: Shops that will become inaccessible through both the selection menu and the **Ultra Doorway** menu.

  ### Challenges & Regimens

  - `perma_challenge`: Applies a permanent **Eleanor** challenge. This challenge can stack with other **Eleanor** challenges obtained during the game.
  - `natural_regimen`: Provides the effect of any Bobbiedot regimen. This effect can stack with abilities and regimens obtained throughout the game.

  ### Economy

  - `extra_money`: Defines the amount of additional money you receive on top of the $30 (or $50 in Party Mode) you start with. It can be a negative value.
  - `starting_tokens`: Defines the number of tokens you start with each night. It can be a negative value.
  - `minigame_token_multiplier`: Multiplier applied to token earnings from minigames.
  - `blocked_token_multiplier`: Multiplier applied to token earnings from blocking animatronics.
  - `minigame_power_gain`: Defines the amount of power gained for each token earned in minigames. The default value is 0 for most guards, except for **Sally**, whose default is 0.25.
  - `power_bonus_multiplier`: Multiplier applied to the end-of-night bonus for excess power.
  - `token_bonus_multiplier`: Multiplier applied to the end-of-night bonus for remaining tokens.
  - `salvage_bonus_multiplier`: Multiplier applied to the values of animatronics obtained during selection or at the **FazEnt Representative's** shop.
  - `shop_discount`: Multiplier applied to shop prices.

  ### Power & Difficulty

  - `starting_power`: Defines the amount of power you start with each night.
  - `power_rate`: Defines the rate at which your power decreases throughout the night.
  - `temperature_rate`: Defines the rate at which your temperature increases throughout the night.
  - `aggro_multiplier`: Multiplier applied to the animatronics' AI levels. Active characters' AI levels cannot be set below 1 or above 20.

  ### Progression

  - `starting_quota_increase`: Value added to your starting quota. Determines the number of animatronics you need to select in Round 1. It can be a negative value.
  - `nightly_quota_increase`: Value added to your nightly quota. Determines the number of animatronics you need to select each round, starting from Round 2. It can be a negative value.
  - `point_goal_base`: Only used for abilities 8 ***(The Boss)*** and 19 ***(Sally)***. Determines your base point quota. It can be a negative value.
  - `point_goal_nightly`: Only used for abilities 8 ***(The Boss)*** and 19 ***(Sally)***. Determines how much your point quota increases each round. It can be a negative value.
  - `randomize_minigames`: Defines whether the minigame selection will be fixed or randomized *(as with **Sally**)* each round. If set to false, all minigames will remain fixed, even when using **Sally's** ability.

  ### Purchasing Rules

  - `upgrades_purchasable`: If set to false, upgrades can no longer be purchased, and **Rockstar Freddy's** shop will be disabled.
  - `cartridges_purchasable`: If set to false, minigame cartridges can no longer be obtained, and **Rockstar Bonnie's** and **Carnie's** shops will be disabled. Additionally, the "**Flashcart**" upgrade will no longer appear.
  - `consumables_purchasable`: If set to false, consumable items can no longer be obtained, and **Rockstar Chica's** shop will be disabled.