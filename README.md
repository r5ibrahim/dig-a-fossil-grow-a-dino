# Dig a Fossil, Grow a Dino

A Roblox game for up to 8 players. Dig up fossils and amber in 17 zones, carry the loot home without being robbed, feed it to your egg, and hatch dinos that earn cash. Then buy better tools, mounts and trails, and rebirth for permanent multipliers.

- Loot comes in 3 sizes and 9 mutations. A mutation can pass to your egg and then to your dino.
- Past the Safe Line, other players can knock your loot loose with a bone club or a trap.
- A Meteor Fossil boss lands in zone 1 five minutes after a server starts, then every hour. You have 4 minutes to smash it.
- Dinos earn at half rate while you are offline, for up to 8 hours.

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

To test stealing and traps, start a local server with 2 players from Studio's Test tab.

## Turn on saving

Until you do this, progress in Studio is lost when you stop playing.

1. Publish the place: File > Publish to Roblox.
2. In the experience settings, open Security and turn on Studio access to API services.
3. Set the maximum players per server to **8**. There are only 8 bases, so a ninth player would not get one.

Studio then uses the same saves as the live game, so test carefully after launch.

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
| `assets/models/` | Blender exports (`.fbx` and `.glb`) |
| `assets/ui/` | Icons, textures and sounds for the UI |
| `docs/architecture.md` | How the systems fit together |
| `docs/ui-redesign/` | UI style guide and research |

## Change balance and codes

Edit `src/shared/GameConfig.luau`. Zones, tools, dinos, eggs, prices, traps and the boss each have their own section. Codes are in `GameConfig.Codes`; write them in capitals:

```lua
FOSSIL = { cash = 500, strength = 25 },
```

## Use the Blender models (optional)

The game works without them, because every model has a version built from parts. To swap one in:

1. In Studio (not while playing), use Import 3D on a file from `assets/models/`. Import each model once, as `.fbx` or `.glb`.
2. Move the result into `ReplicatedStorage > Assets`.
3. Name it exactly like the file, without the extension. Keep the part names inside dinos (`Body`, `Head`, `LegL` and so on), because the animations use them.
4. Press Play. Anything missing or misspelled falls back to the part-built version.

The names the game looks for:

- One for each species: `Dino_` followed by its id in `GameConfig.Dinos`, such as `Dino_FrostRex`
- Mounts: `Dino_Mount_Raptor`, `Dino_Mount_Triceratops`, `Dino_Mount_Pterodactyl`, `Dino_Mount_InfernalRex`
- Shared dinos, recoloured for any species without its own model: `Dino_Raptor`, `Dino_Trike`, `Dino_Stego`, `Dino_Spino`, `Dino_TRex`, `Dino_Ptero`, `Dino_Titan`
- Map scenery: `Map_Zone_1` to `Map_Zone_17`, `Map_Hub`, `Map_Plot`
- Mutated fossils and amber: `Node_` or `Loot_`, then `Fossil_` or `Amber_`, then the mutation, such as `Node_Fossil_Galaxy`
- `Egg_1` to `Egg_17`
- `Node_Fossil_A`, `Node_Fossil_B`, `Node_Amber_A`, `Node_Amber_B`, `Loot_Fossil`, `Loot_Amber`
- `Tool_WoodenShovel`, `Tool_StonePick`, `Tool_IronPick`, `Tool_BoneDrill`, `Tool_LaserExcavator`, `Tool_CosmicJackhammer`
- `BoneClub`, `BearTrap`, `TarTrap`, `Boss_MeteorFossil`
- `IncubatorPedestal`, `PenFence`, `PenGate`, `TrainingBoulder`
- `Prop_` followed by `AmberTree`, `BoneRibs`, `CoralFossil`, `CrystalCluster`, `DinoSkull`, `FloatingRock`, `FrozenMammothTusk`, `GiantFern`, `IceSpike`, `JungleTree`, `LavaRock`, `MeadowBush`, `MeteorShard`, `MiniVolcano`, `Mushroom`, `NebulaPlanet`, `ObsidianSpire`, `PalmTree`, `StarObelisk` or `TarBubble`

Before you start:

- **Shared dino colours:** the seven shared dinos are split into pieces such as `Body`, `Body_dark` and `Body_accent`. Keep those names, because the game uses them to recolour the dino.
- **Keep your imports when rebuilding.** Save the place in Studio, then run `lune run tools/extract_assets.luau build/game.rbxlx`. This saves the models in `assets/imported/`, and `rojo build` includes them from then on.
- If a model faces backwards, turn it 180 degrees before moving it into `Assets`.
- If a tool sits badly in the hand, add an Attachment named `Grip` where the hand should hold it.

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

## Check your changes

```
bash tools/check.sh src
stylua --check src
```

On Windows, run the first one in Git Bash.

## Known limitations

- Real saving has not been tested in play, because it needs a published place. The layout was checked on simulated phones and a tablet, not on a real phone.
- The Blender models have not been tested in the game.
- Old R6 avatars do not get the digging, carrying or riding poses.
- The map has around 7,900 parts, so test on a low-end phone. Low Graphics in Settings helps.
- Many dinos walking at once use a lot of network traffic. Test with a full server.
- The UI icons and sounds in `assets/ui/` are not uploaded yet. Until then the game shows emoji icons and plays Roblox's built-in sounds.
- There is no music, so the Music setting does nothing yet.
- If a server crashes, its players may have to wait up to 10 minutes before their save unlocks.
