# Dig a Fossil, Grow a Dino

A Roblox game for up to 8 players. Dig up fossils and amber in 17 zones, carry the loot home without being robbed, feed it to your egg, and hatch dinos that earn cash. Then buy better tools, mounts and trails, and rebirth for permanent multipliers.

- Loot comes in 3 sizes and 9 mutations. A mutation can pass to your egg and then to your dino.
- Past the Safe Line, other players can knock your loot loose with a bone club or a bear trap. Tar traps slow you down.
- A Meteor Fossil boss lands in zone 1 five minutes after a server starts, then every hour. You have 4 minutes to smash it. Eligible contributors have a 15% chance to get Meteor Rex if they have room in their pen.
- Dinos earn at half rate while you are offline, for up to 8 hours.

## Which version am I testing?

Use `map-rebuild` as the base for map work while [PR #2](https://github.com/r5ibrahim/dig-a-fossil-grow-a-dino/pull/2) is open. Fetch before starting and before pushing. Work on your own branch.

The rebuilt map was played in Studio and published to the private experience on 26 December 2026 as place version 8. The UI redesign came later. Check the published version and join a fresh server before assuming the new menus are live. Building locally does not publish anything.

## Controls

| Action | Keyboard and mouse | Gamepad | Touch |
| --- | --- | --- | --- |
| Dig, train, swing club, place trap | Left mouse button (hold to repeat) | R2 | Big button above Jump |
| Choose tool / club / trap | 1 / 2 / 3 | D-pad left / up / right | Tap the slot |
| Switch between Bear and Tar trap | Button beside the hotbar | Same button | Same button |
| Grab loot, open incubator, upgrade training | E | X | Tap the prompt |
| Close a menu | Red X, or click outside it | B | Red X, or tap outside it |

Pressing the trap slot again while it is selected also places a trap. Traps only work just outside the Safe Line.

## Build and open it

1. Install [Rokit](https://github.com/rojo-rbx/rokit). In this folder, run `rokit install` to get the project's tools.
2. Create a folder named `build` if there isn't one.
3. Build the place and open the file in Roblox Studio:

   ```
   rojo build default.project.json -o build/game.rbxlx
   ```

4. Press Play.

To see code edits live, run `rojo plugin install` once, restart Studio, run `rojo serve`, and press Connect in the Rojo plugin.

## Check your changes

Run these from the project root after building. Use Git Bash on Windows.

```sh
bash tools/check.sh src
stylua --check src
lune run tools/checks/world/layout_test.luau real 50
lune run tools/checks/world/smoke.luau full
lune run tools/checks/effects/test_logic.luau
lune run tools/checks/effects/smoke.luau
lune run tools/checks/ui/meteor_labels.luau
```

See [map notes](docs/map-rebuild/WHATS-LEFT.md) for the joined map renders and the known stage 9 grid warning. These checks do not run Roblox Studio.

## Manual playtest checklist

### Saving

1. Use a test account in the published private experience. Studio without API access keeps data in memory only. For Studio save tests, enable [API access](https://create.roblox.com/docs/cloud-services/data-stores#enable-studio-access) only in a separate published test experience. Places in one experience share data stores.
2. Train, stash loot, hatch a dino and leave one item in the stash. Record your strength, cash, stash and pen.
3. Leave for two minutes and rejoin. Verify the same strength, loot and dino. Check for offline earnings at half the pen rate. Cash can also rise while you are online.

### Live server

1. Join a fresh server in the private experience through the Roblox app. Keep the server limit at eight so everyone gets a base.
2. Check the hub, bases, walls, meteor shapes, tools, eggs and dinos. If meshes or textures are missing, check the group experience's asset permissions in Creator Dashboard. Do not re-upload the models.
3. Check INDEX and REBIRTH each have one name. Approach a stage banner and confirm nearby meteor labels leave it readable.

### Phone and tablet

1. Use a build with the new UI. Open the Field Guide, visit the menus and close them. Check the edges for clipping and make sure you can still move, jump and dig after closing.
2. In Daily Rewards, claim once and reopen it. Check the claimed state and make sure a second tap pays nothing. The day resets at midnight UTC.
3. In Codes, try an invalid code, then an unused code such as `FOSSIL`. Repeat the valid code. Wait a second between tries. Only the first valid use should pay. Check the keyboard leaves the field usable.
4. Break a meteor. Check the carry bar shows the loot and its value, the distance falls as you run home and the next meteor stays unmarked. Try **Drop**, then pick up loot and cross the Safe Line. Check the normal HUD returns after both actions.
5. Turn on Low Graphics and try a busy stage. Check that movement stays responsive and effects leave the route home visible.

### Two players

1. In [Studio testing modes](https://create.roblox.com/docs/studio/testing-modes), select **Server & Clients**, choose **2** and press **F7**.
2. Have A carry loot in Amber Meadow. B hits A with the club and picks up the drop. Have B cross the Safe Line and confirm the item appears only in B's stash. Try hitting A inside the hub and confirm the loot already in the stash stays safe.
3. B stands 10 studs outside the Safe Line (allowed range 4–60) and taps Trap to equip, then again to place a bear trap. A walks onto it with fresh loot and should stop and drop it. Use Switch and repeat with a tar trap after 8 seconds. A should slow down and keep the loot.
4. Five minutes after server start, both players attack the boss in Amber Meadow. Have each deal at least 40 damage and finish within four minutes. Compare the health bars and check both players receive cash and loot. A full stash causes an automatic sale. Meteor Rex is random.

## Project layout

| Path | What is in it |
| --- | --- |
| `src/shared/GameConfig.luau` | All balance numbers and codes |
| `src/shared/Remotes.luau` | Every message between client and server |
| `src/shared/assets/` | Models built from parts, and the loader for imported ones |
| `src/server/services/` | Game rules: digging, carrying, pens, saving, boss and more |
| `src/server/world/` | Builds the map when the server starts |
| `src/client/ui/` | HUD and menus |
| `src/client/controllers/` | Input, sounds, animation and effects |
| `assets/rebuild/` | Rebuilt map and model packs, textures and upload records |
| `assets/imported/Assets.rbxm` | Models included in Rojo builds |
| `docs/map-rebuild/` | Map specs, style reference, asset contract and test notes |
| `assets/ui/` | Icons, textures and sounds for the UI |
| `docs/architecture.md` | How the systems fit together |
| `docs/ui-redesign/` | UI style guide and research |

## Change balance and codes

Edit `src/shared/GameConfig.luau`. Zones, tools, dinos, eggs, prices, traps and the boss each have their own section. Codes are in `GameConfig.Codes`; write them in capitals:

```lua
FOSSIL = { cash = 500, strength = 25 },
```

## Rebuilt models

The 376 approved models are already in `assets/imported/Assets.rbxm`. Rojo includes them under `ReplicatedStorage.Assets`. **Never upload the assets listed in `assets/rebuild/uploads.json` again.** No Studio import step is needed to play the build.

For new art, follow the [style guide](docs/map-rebuild/STYLE.md), [reference image](docs/map-rebuild/test-piece.jpg) and [asset contract](docs/map-rebuild/CONTRACT.md). Keep the names and pivots used by animation and world placement. See the [map workflow](docs/map-rebuild/WHATS-LEFT.md) for regenerating layout data and checking changes.

## UI assets

The icons, textures and sounds in `assets/ui/` still need Roblox IDs. Until then, expect emoji, plain surfaces and built-in sounds. See the [UI style guide](docs/ui-redesign/STYLE.md) for the artwork and sound workflow. Image IDs belong in `src/client/ui/Skin.luau`.

## Rarity effects

`src/shared/RarityLook.luau` sets how strong the effects are, from rank 1 (Common) to 8 (Celestial), for dinos, eggs, tools, mounts, loot, training and rebirths. To make something flashier, raise its rank there.

| What you see | File in `src/client/controllers/` |
| --- | --- |
| Auras: sparkles, rings, orbiting lights, sky beams | `RarityVfx` |
| Effects for each species, such as frost breath and lava drips | `SpeciesVfx`, `SpeciesThemes` |
| Dino and mount animation | `DinoAnimator`, `DinoMoves` |
| Egg animation and hatch scenes | `EggAnimator`, `HatchScene` |
| Celebrations for rare finds and purchases | `RareMoments` |

## Add sounds and music

Open `src/client/controllers/AudioController.luau`:

- **Sounds:** in `CUSTOM_SOUNDS`, replace the first value of a line with your own id, such as `"rbxassetid://123456"`.
- **Music:** put a track id in `MUSIC_ASSET`.

Your experience needs permission to use the audio you pick.

## Known limitations

- The map was tested in Studio on a PC. Saving, group asset permissions in a live server, physical phones, multiplayer and the latest UI still need playtests.
- Old R6 avatars do not get the digging, carrying or riding poses.
- Test a full server with busy pens to check network traffic and frame rate.
- The music slot is empty, so the Music setting has no audible effect yet.
- If a server crashes, players may have to wait up to 10 minutes for their saves to unlock.
