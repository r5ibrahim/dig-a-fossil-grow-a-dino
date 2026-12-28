# Architecture contract

Read this, `src/shared/Types.luau` and `src/shared/GameConfig.luau` (tuning, helpers). `src/shared/Remotes.luau` lists every remote and its arguments. Do not edit those files, and edit only files you own. If the contract blocks you, report it.

## Rules
- `--!strict`, tabs, modules under ~250 lines, `task.*` only, no deprecated APIs, no `_G`.
- Server decides everything. Validate each remote argument (type, NaN, range, ownership, distance, cooldown). Clients send intent only.
- Never put a yielding call between checking and spending a balance.
- R15 joints may be `AnimationConstraint`, not `Motor6D`: pose with `.Transform`, never C0/C1. Weld held props to hands with `WeldConstraint`.
- Client input: `InputAction`/`InputContext`; choose layouts with `UserInputService.PreferredInput`, not `TouchEnabled`.
- Clean up per-player state on leave. No connections created per frame.
- Rojo paths: `ReplicatedStorage.Shared`, `ServerScriptService.Server` (`services/`, `world/`), `StarterPlayerScripts.Client` (`ui/`, `controllers/`).

## Server lifecycle (`src/server/ServerInit.server.luau`)
1. require Remotes, 2. `WorldBuilder.build()`, 3. every service `init()` (connect remotes, no yielding), 4. every service `start()` (loops).
Player join: load data -> assign plot -> each service's `onPlayerReady(player)` in order. Leave: each `onPlayerLeaving(player)`, then PlotService release, then data save. All four hooks are optional.
Service order (a service may require only services to its left):
`DataService, StatService, EconomyService, PlotService, CodeService, RebirthService, CarryService, PenService, IncubatorService, CombatTrapService, DiggingService, TrainingService, MountTrailService, MeteorBossService`

## Server APIs (`src/server/services/`)
```
DataService.get(player): PlayerData?            -- live table; nil until loaded
DataService.changed(player, ...keys: string)    -- after mutating; coalesces and fires StateUpdate
DataService.newUid(): string
StatService.setSpeedModifier(player, key: string, mult: number?)   -- nil removes; 0 roots the player
StatService.setStrengthModifier(player, key: string, mult: number?)
StatService.cashMultiplier(player): number; StatService.strengthMultiplier(player): number  -- include rebirths
StatService.refresh(player)                     -- the only writer of WalkSpeed
EconomyService.addCash(player, base, applyMult: boolean?): number   -- returns amount added
EconomyService.addStrength(player, base): number                    -- multiplied; returns amount added
EconomyService.trySpend(player, cost): boolean
EconomyService also handles SellItem, BuyTool, EquipTool, SetSetting, ClaimDaily
PlotService.getPlot(player): Model?; PlotService.getOwner(plotIndex): Player?
PlotService handles Teleport (refused while player attribute Carrying is true)
CarryService.give(player, item: LootItem): boolean    -- false if already carrying
CarryService.getItem(player): LootItem?
CarryService.drop(player, position: Vector3?, stolenFrom: Player?): boolean  -- makes a world drop
CarryService.spawnDrop(item: LootItem, position: Vector3)
PenService.addDino(player, record: DinoRecord): boolean  -- false if pen full; saves, spawns, updates index
PenService.isFull(player): boolean; PenService.refresh(player)
DiggingService.registerTarget(nodeId: string, handler: (player: Player, damage: number, position: Vector3) -> ())
DiggingService.unregisterTarget(nodeId: string)
DiggingService.reserve(zoneId, at: Vector3, radius)  -- removes the meteors there, keeps new ones off (boss)
DiggingService.release(zoneId); DiggingService.circles(zoneId): { MeteorLayout.Circle }
```
RebirthService resets cash, strength, tools, trainingLevel, egg and stash; it keeps dinos, mounts, trails, codes, index, penSlots.
PenService pays income each second and offline earnings in `onPlayerReady`.

## Loot flow
Break meteor -> top damager gets `CarryService.give`; otherwise `spawnDrop` beside the meteor on the digger's side. Drops are moved out of meteors and banner poles and kept inside the lane. Carrying sets player attribute `Carrying=true`. Crossing to z > `World.safeLineZ` while carrying secures the item: added to `data.stash`, toast, `CarryChanged(userId, nil)`. If the stash is full, sell it automatically. Reject impossible travel times. At the incubator the player feeds stash items (`FeedEgg`) or sells them.

## World layout
Floor top is y = 0 everywhere. The hub is `hubWidth` 256 x `hubDepth` 250 studs at z > 0; the 17 stages follow each other towards -z, each a lane `stageWidth` 120 between the wall feet, `zoneDepth` 120 long with a `zoneGap` of 8 before it. Bases are 54 x 72, ids 1 to 8 round the U (left side from the gate end, the back, the right side), each facing the plaza. Players spawn at (0, 0, 44) facing the gate. The design rules are in `docs/map-rebuild/CONTRACT.md`.

## Map data (`src/server/world/`)
`MapData.luau` and `src/shared/MeteorShapes.luau` are written by `tools/blender/style/manifest.py`; do not edit them. `MapPlacer.build(parent, areaName, origin)` clones the imported models at their places (one Atomic Model each, meshes never collide) and adds invisible solids from `MapData`. Area solids exist only when the area has at least one imported model.

Every piece missing from `ReplicatedStorage.Assets` has a plain block stand-in, so the game runs with empty `MapData`. Under Blender ground the floor block is invisible with its top at y = 0.2 (paths are 0.4 high).

`HubBuilder` keeps sign, stall and pad positions as constants; `PlotBuilder` keeps the pad, pen, sign and spawn positions.

## Workspace contract (WorldBuilder makes it all)
```
Workspace.World/ Hub, Zones/Zone_<n>, Plots/Plot_<1..8>, Nodes, Drops, Traps, Dinos, Mounts, BossAnchor (Part, the boss's current or first spot in zone 1)
Hub: HubSpawn (SpawnLocation), Barriers (tall invisible walls round hub and lanes), <Menu>Prompt parts holding a ProximityPrompt with attribute Menu
Zone_<n>: Floor, SpawnArea (invisible Part, top at y=0, the ground meteors use), Entry (invisible Part, teleport target on the trail), BannerText
Plot_<n>: attributes PlotIndex, OwnerUserId (0 = free); Parts Base, Spawn, IncubatorAnchor, TrainingAnchor, PenArea (flat, invisible, top at y=0), Sign
```
Anchors are invisible, anchored Parts whose bottom sits on the ground (the two station anchors sit on their pads, 0.7 up); static visuals at them are built by WorldBuilder, the egg model by IncubatorService, dinos by PenService. `IncubatorAnchor` has `TopY`, the height an egg stands at.

CollectionService tags: `DigNode` (a meteor or the boss: Model; attributes NodeId, ZoneId, Kind, Mutation, Size, Hp, MaxHp, Radius, Height, and Variant on meteors), `LootDrop` (Model; Uid, Kind, Mutation, Size), `TrapModel` (Kind, OwnerUserId), `DinoModel` (OwnerUserId, DinoId, Mutation, Size, Moving), `EggModel` (OwnerUserId, Tier, Mutation), `MountModel` (OwnerUserId), `TrainingBoulder` (PlotIndex), `Incubator` (PlotIndex), `MutationVfx` (attribute Mutation; client adds the effects).
Player attributes: Carrying, CarryMutation, EquippedSlot, Trapped.

## Meteors
On screen they are "meteors"; the code keeps `DigNode`, NodeId and the `Nodes` folder.

- A meteor's pivot is its ground centre. Its mesh never collides; one invisible upright cylinder (`Collision`) with `Radius` and `Height` does. Fronts face +z (towards the hub), turned at most 40 degrees.
- `MeteorLayout` (ground plan), `MeteorSpots` (packing and respawn spots) and `OpenGround` (boss and loot spots) are pure and testable with lune. `MeteorWorld` supplies rolls and what is in the way; `MeteorFactory` builds the model.
- 16 per stage (`GameConfig.Meteors`), at least 5 apart, within x -52..52, off a 12 wide trail (from `MapData`, else the middle), clear of banner poles and side props. A respawn keeps off players, loot, traps and the boss, and waits if there is no room.
- Sizes change the look (Giant 1.25, Colossal 1.5) and `hpMult`. A shape wider than `Meteors.maxRadius` is drawn smaller first.
- Range is measured from the surface (`Shared.Reach`): `Dig.range`, `Boss.range`. The client picks the nearest surface in front; the server allows `Reach.SERVER_GRACE` more.

## Models (`src/shared/assets/`)
`AssetLibrary.get(name): Model` clones `ReplicatedStorage.Assets[name]` if imported, else builds a part-based fallback. Always returns an unparented Model with PrimaryPart, pivot at ground centre (hand tools: at the grip), facing -Z, all parts Anchored, CanCollide=false.
`AssetLibrary.dino(archetype, color, accent): Model`, `AssetLibrary.egg(tier): Model`, `AssetLibrary.node(kind, mutation, zoneId, variant): Model`, `AssetLibrary.loot(kind): Model`, `AssetLibrary.tool(toolId): Model`.
`node` (see `MeteorModel`) uses `Meteor_<nn>_<variant>`, else another variant of the zone, else the `Node_` models scaled to the shape's radius. Glow parts are honey for amber and pale bone for a fossil.
Names: `Dino_<archetype>`, `Egg_<tier>`, `Meteor_<nn>_<A-D>`, `Node_<Fossil|Amber>_<A|B>`, `Loot_<kind>`, `Tool_<id>`, `BoneClub`, `BearTrap`, `TarTrap`, `Boss_MeteorFossil`, `IncubatorPedestal`, `TrainingBoulder`, `Prop_<name>`, map pieces `Hub_<Thing>`, `Base_<Thing>`, `Stage<nn>_<Thing>`.
Dino parts: Body, Head, Jaw, Tail, LegFL/FR/BL/BR or LegL/LegR + ArmL/ArmR, WingL/WingR. Server moves whole dinos with PivotTo; clients animate limbs.

## Client
`ClientInit` starts each module in `ui/` and `controllers/` that exports `start()`, after the first snapshot. `ClientState.get(key)`, `ClientState.observe(key, cb)`.
`ui/UIKit.luau`: `Theme` table; `UIKit.screen(name, displayOrder?): ScreenGui`, `UIKit.frame(props): Frame`, `UIKit.label(props): TextLabel`, `UIKit.button(props, onClick): TextButton`, `UIKit.modal(id, title): (container: Frame, content: ScrollingFrame)`, `UIKit.toggleModal(id)`, `UIKit.closeAll()`, `UIKit.toast(text, kind)`, `UIKit.invoke(remoteName, ...): ActionResult` (pcall, toasts the message). `props` are ordinary instance properties plus optional `corner`, `stroke`, `textStroke`.
Modal ids: Shop, Codes, Tools, Mounts, Index, Rebirth, Settings, Incubator, Daily, Guide. Tools, Incubator, Daily and Guide have HUD shortcuts. Guide lists all nine destinations; Incubator and Daily also from world prompts, and Tools, Mounts, Index and Rebirth from the hub's stall and frame prompts (`PromptController`; the Traps stall equips the trap slot instead).
`controllers/VfxController.luau`: `burst(position, color, count?)`, `shake(strength)`, `popup(text, color, position)`. `controllers/AudioController.luau`: `play(name, position?)`.
Low graphics: `ClientState.get("settings").lowGraphics`.

### Rarity effects and scenes
The server calls `RarityLook.mark(instance, kind, look)` on dinos, eggs, tools, mounts, loot and players. Clients draw everything from those marks, so effects cost no network traffic beyond the attributes.

- `RarityVfx`: auras by rank. `SpeciesVfx` and `SpeciesThemes`: effects for one species. `MutationVfx`: mutation glow.
- `DinoAnimator` and `DinoMoves`: walking, idles and emotes. Mounts are shown as a local animated copy (`Workspace.MountVisual`) and the server's model is hidden on the client.
- `EggAnimator` and `EggMotion`: eggs on pedestals. `HatchScene` runs a hatch, using `HatchCast` (egg and dino copies), `HatchMoves` (motion), `HatchLayers` (effects, rank n plays layers 1 to n), `HatchThemes` and `HatchCamera` (rank 5 and up).
- `RareMoments`, `MomentFx`, `RewardFx`: celebrations for finds, purchases and rebirths.
- `SceneFx` (props that clean themselves up) and `ScreenFx` (flash, cinema bars, skip) are shared by both. Low Graphics and reduced motion turn flashes, shaking and camera moves off.
