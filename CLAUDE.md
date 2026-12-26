# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

A Roblox game (Luau, synced with Rojo) for up to 8 players: dig loot in 17 zones, carry it past the Safe Line, feed it to an egg, hatch dinos that earn cash, rebirth.

## Commands

Tools are pinned in `rokit.toml`; run `rokit install` once ([Rokit](https://github.com/rojo-rbx/rokit) itself must be installed first).

```
mkdir -p build                                        # gitignored, must exist before building
rojo build default.project.json -o build/game.rbxlx   # then open in Roblox Studio and press Play
rojo serve                                            # live sync, needs the Rojo Studio plugin
bash tools/check.sh src                               # type-check (luau-lsp) + lint (selene)
bash tools/check.sh src/server/services/PenService.luau   # same, for given paths only
stylua --check src                                    # formatting; drop --check to apply
```

On Windows, run `check.sh` in Git Bash. Its paths are relative to the repo root.

There are no automated tests. Behaviour is checked by playing in Studio; stealing and traps need a local server with 2 players (Studio's Test tab).

## Work in progress

The `origin/map-rebuild` branch (not merged as of 2026-12-26) rewrites the world builders, digging, the boss and parts of `GameConfig`. Before changing those on `main`, run `git fetch` and read that branch's plan: `git show origin/map-rebuild:docs/map-rebuild/WHATS-LEFT.md`. Remove this section once it is merged.

## Architecture

`docs/architecture.md` is the contract between systems: service APIs, Workspace layout, CollectionService tags, attributes, model and part names, UIKit API. Read it before changing anything that crosses modules, and update it when you change one of those. `src/shared/Types.luau` holds the data shapes and `src/shared/Remotes.luau` lists every remote with its arguments.

**Server.** `ServerInit` builds the world, then runs optional hooks on each service in `SERVICE_ORDER`: `init()` (connect remotes, no yielding), `start()` (loops), and per player `onPlayerReady` / `onPlayerLeaving`. A service may only require services earlier in that list. A new service must be added to the list.

On join, the save loads and `PlotService` assigns a plot before any other service's `onPlayerReady`. On leave, the plot is released after every other `onPlayerLeaving`, just before the final save.

**State flow.** `DataService.get(player)` returns the live `PlayerData` table. Mutate it, then call `DataService.changed(player, "key")`, which batches the changes and sends the client whole top-level keys through `StateUpdate`. Clients read them with `ClientState.get` / `ClientState.observe` and never write. Without the `changed` call the UI stays stale. `get` returns nil until the save has loaded. On the server, `DataService.observe(key, callback)` lets a service react to `changed` calls for a key, at most once per frame.

**Saves.** Saves are session-locked. `normalize` in `DataService` fills missing or wrongly typed fields from `defaults()`, so a new `PlayerData` field needs an entry in `Types.PlayerData` and in `defaults()`. Changing the meaning of an existing field needs a `SCHEMA_VERSION` bump and a `MIGRATIONS` entry. Without API access, Studio keeps saves in memory only. Once the place is published and API access is on, Studio reads and writes the same saves as the live game.

**Client.** `ClientInit` starts every module in `ui/` and `controllers/` that exports `start()`; there is no list to register in. Server models are replicated plain. Clients find them by CollectionService tag and attributes and do all animation and effects locally.

**Rarity effects.** The server calls `RarityLook.mark(instance, kind, look)`, and client controllers draw auras, species effects, hatch scenes and celebrations from those marks. Ranks (1 to 8) are set in `src/shared/RarityLook.luau`. New effects must respect the Low Graphics setting.

**World axes.** The hub is at z > 0, the Safe Line is z = 0, and zones run towards -z. Floors are at y = 0. Use `GameConfig.zoneAt` and `GameConfig.zoneCenterZ`.

**Balance.** All tuning numbers, content lists (zones, dinos, eggs, tools, mounts, trails) and promo codes are in `src/shared/GameConfig.luau`. Species-specific looks are keyed by dino id elsewhere: `SpeciesParts*` (part-built shape), `SpeciesThemes` and `DinoMoves`.

## Models

All models come from `AssetLibrary`, which uses an imported model from `ReplicatedStorage.Assets` if the name matches and otherwise a version built from parts (`src/shared/assets/*Fallback.luau`, `SpeciesParts*`).

- `assets/imported/Assets.rbxm` is committed with 137 imported models and is included by `rojo build`. While a model is imported, editing its part-built version changes nothing visible. The zone, hub and plot builders also skip part-built scenery when `Map_*` is imported.
- Models face -Z with the pivot at ground centre (hand tools: at the grip). Animation and recolouring depend on part names such as `Body`, `Head_accent` and `LegL`.
- The pipeline is `tools/blender/*.py` -> `assets/models/*.{glb,fbx}` -> import in Studio -> `ReplicatedStorage.Assets` -> save the place -> `lune run tools/extract_assets.luau build/game.rbxlx` -> `Assets.rbxm`. Changing a script or an `.fbx`/`.glb` does not change the game until the later steps are done. Each script's docstring has its command and options, for example:

  ```
  blender --background --factory-startup --python tools/blender/species_a.py -- --only PebbleRaptor
  ```

- `species_a.py` and `species_b.py` reuse code from `dinos_eggs.py`, so changes there affect them too.
- `docs/HANDOFF.md` and `README.md` predate the import: the first still says no models have been uploaded, the second calls them optional and untested in the game, and its part count may be out of date. Uploads to Roblox cannot be deleted, so ask before uploading or publishing.

## Code rules

- `--!strict`, tabs, `task.*` only, no deprecated APIs, no `_G`. Aim for modules under about 250 lines.
- The server decides everything; clients send intent only. Validate every remote argument (type, NaN, range, ownership, distance, cooldown).
- Never yield between checking and spending a balance. Use `EconomyService.trySpend` and `addCash` for cash.
- `StatService` is the only writer of `WalkSpeed`; use `setSpeedModifier`.
- R15 joints may be `AnimationConstraint` instead of `Motor6D`: pose with `.Transform`, never C0/C1. Weld held props with `WeldConstraint`.
- Input goes through `InputAction`/`InputContext`. Choose layouts with `UserInputService.PreferredInput`, not `TouchEnabled`.
- Clean up per-player state on leave, and create no connections per frame.
