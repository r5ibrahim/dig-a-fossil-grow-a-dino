# Handoff: upload the models and publish

For the Claude chat that continues this on a computer with a working monitor and Roblox Studio. Read `README.md` and `docs/architecture.md` too.

## State

- The game code is complete and plays without any imported models: everything has a part-built version.
- Since then the game was published and the whole map was rebuilt. This page is history; the current state is in [map-rebuild/WHATS-LEFT.md](map-rebuild/WHATS-LEFT.md).
- `assets/models/` holds every model as `.glb` and `.fbx`. Use one format, not both.

## What the user asked for

1. Publish the game to Roblox as a new **private** experience, with a server size of 8.
2. Upload the Blender models to the user's Roblox account and put them in the game.
3. Do one model as a trial first, check it, then do the rest. Uploads cannot be deleted afterwards.

Ask the user before anything beyond that, such as making the game public.

## Steps

1. Install Rokit, run `rokit install`, make a `build` folder, then `rojo build default.project.json -o build/game.rbxlx`. Open the file in Studio.
2. File > Publish to Roblox, as a new private experience. Set the maximum players to 8.
3. In Studio's Assistant settings, under MCP permissions, `asset:read` and `asset:write` have to be on, and local file access has to include this repo's `assets/models` folder. The user may prefer to switch these on themselves.
4. Load the Studio skills `rbx-import-asset` and `rbx-permissions` and follow them. Never re-upload a model whose moderation is still pending.
5. Trial: upload `Dino_PebbleRaptor.glb`. Insert it, then check its size (about 6 studs long), that it faces -Z, that its colours show, and that its parts are still named `Body`, `Head`, `LegL` and so on.
6. Upload the rest. Put each one in a Folder named `Assets` in ReplicatedStorage, named exactly like its file without the extension.
7. Save the place, then run `lune run tools/extract_assets.luau build/game.rbxlx`. This writes `assets/imported/Assets.rbxm`, and `rojo build` includes the models from then on. Commit that file.
8. Playtest, then publish again.

## How the game picks a model

The first one found wins:

| Thing | Names tried, in order |
| --- | --- |
| Pen dino | `Dino_<SpeciesId>`, `Dino_<Archetype>` (recoloured), part-built |
| Mount | `Dino_Mount_<MountId>`, `Dino_<Archetype>` (recoloured), part-built |
| Mutated fossil or amber | `Node_` or `Loot_<Kind>_<Mutation>`, part-built and themed |
| Zone scenery | `Map_Zone_<1 to 17>`, part-built |
| Hub and bases | `Map_Hub`, `Map_Plot`, part-built |

If upload limits are a problem, upload in this order: species dinos and mounts, eggs, tools, mutated nodes and loot, map, props. With all the species models in, the seven shared `Dino_<Archetype>` files are only used by the hub statue.

## Effects

- `src/shared/RarityLook.luau` decides the rank (1 to 8) and colours. The server marks models with it.
- `RarityVfx` draws the auras, `SpeciesVfx` the themed effects, `MutationVfx` the mutation glow, `EggAnimator` and `HatchScene` the eggs, and `RareMoments` the celebrations.
