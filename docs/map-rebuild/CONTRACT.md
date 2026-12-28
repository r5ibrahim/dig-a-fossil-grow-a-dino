# Map rebuild: rules every agent follows

Read this, `SPEC.md` (sizes) and `STYLE.md` (the look) before you start.

## Working rules
- Edit only the files your prompt gives you. If you need something changed elsewhere, say so in your report.
- Do not commit, push, switch branches, start other agents, use Roblox Studio, upload or publish anything. The lead does that.
- Do not touch `assets/models/` or `assets/imported/`, or the old scripts directly in `tools/blender/`.
- Model and paint everything yourself. Never copy another game's files, logo, name or characters. No snow-holiday decorations.
- Temporary files and test renders go in the scratch folder from your prompt.
- Be exact in your report: what is done, what you saw in your renders, what is not finished or not tested.

## Blender agents
- Shared code, read only: `tools/blender/style/` `kit.py`, `area.py`, `rocks.py`, `stagekit.py`. `test_piece.py` is the approved look: copy and adapt its functions into your own file.
- Run only through `bash tools/blender/style/run.sh <your script> [args]`. It allows 4 Blenders at once and may wait. A run stops after 7 minutes, so let your script build or render part of the work through arguments.
- 1 unit = 1 stud, Z up, **front is +Y**. Blender X = game x, Y = -game z, Z = game y.
- One `Group` per agent, one 2048 sheet, at most 85 materials including the common ones (`use=[...]` drops common ones you do not need). Material: `(pattern, hex)`, or `(pattern, hex, "glow")`. Patterns: grass, path, stud, leaf, rock, tile, wood, bone, metal, crystal, cloth, glow, plain.
- Glow meshes become Neon in one flat colour in the game, so keep glowing areas small.
- `Group.export(name, mesh, solids=..., **info)` for every model, `area.place(...)` for every copy, `area.solid(...)` for collision that belongs to the area, then `Group.save()`. Output goes to `assets/rebuild/<Group>/`.
- Limits: 20,000 triangles per mesh (checked). A whole stage without its meteors: at most 45,000 and about 12 models. The hub: 90,000. Use `place` for repeats instead of building copies into a mesh.
- Meshes never collide. Solids are simple upright boxes, only where a player would expect to be stopped.
- Lettering made with `text()` is for previews only. The game writes signs itself.

## Areas and names
| Area | Origin (game) | Built by | Model names |
| --- | --- | --- | --- |
| `Hub` | world origin, hub at Blender Y < 0 | Hub | `Hub_<Thing>` |
| `Base` | centre of a base, front +Y | Bases | `Base_<Thing>` |
| `Stage01` to `Stage17` | centre of the stage, entrance at Y -60 | Stages A, B, C | `Stage01_<Thing>` |

Meteors: `Meteor_01_A`, `_B`, `_C` (and `_D`) for each stage, plus `Meteor_01_Rubble`. Boss: `Boss_MeteorFossil`. They are not placed by Blender; the game spawns them.
Dinos: `Dino_<SpeciesId>`, `Dino_Mount_<MountId>`. Items keep today's names: `Tool_<id>`, `BoneClub`, `BearTrap`, `TarTrap`, `Egg_<tier>`, `Loot_<Kind>`, `Loot_<Kind>_<Mutation>`.

## Fixed positions (Blender numbers, in the area's own space)
**Hub**
- Bases: (-92, -48), (-92, -104), (-92, -160) facing +X; (92, -48), (92, -104), (92, -160) facing -X; (-28, -212), (28, -212) facing +Y. Each is 54 x 72. Keep the hub floor out of them (`in_base` in test_piece).
- Centrepiece at (0, -96), radius 19. Player spawn at (0, -44), facing +Y. Timber gate at (0, -24), opening x -27 to 27.
- Stalls: Tools (-49, -76) and Trails (-49, -132) facing +X; Mounts (49, -76) and Traps (49, -132) facing -X. Stone frames with pads: Index (-47, -12), Rebirth (47, -12). The pad is 9 x 9, centred 4 in front of the frame's origin.
- Cliffs outside x ±128 and behind y -248, 24 deep.

**Base**
- Arch at (0, 35), opening 14. Fence on the footprint's edge. Yard y 9 to 35, pen y -35 to 9, pen gate at (0, 9), 10 wide.
- Egg pad centre (-16, 22): pedestal top at height 3. Training pad centre (16, 22). The game puts the egg and the dinos there itself.
- Sign face: (0, 37.2, 15), 17 wide, 3 high. The game writes the owner's name on it.

**Stage**
- Lane x -60 to 60. Wall feet at x ±60, walls 24 deep, at least 16 high. The gap y -68 to -60 belongs to the stage.
- Trail: starts at (0, -68), ends at (0, 60), winds between, never past x ±24. Saved as the area's `trail`.
- Banner at y -48, poles at x ±34. The game writes the name around (5.5, -49.9, 24.3), 42 wide, 7 high.
- Wire poles at x ±57, y -38, -10, 18, 46.
- **Nothing solid between x -52 and 52** except the banner poles: that space is for meteors. Flat or tiny decoration there is fine (tufts, puddles, cracks, bones under 1 high).
- Stage 17 also closes the far end with a wall at y 60 to 84.

**Meteors**
- Origin at the ground centre. Pass `radius=` and `height=` to `export`: the upright cylinder a player bumps into (the rock itself, not crystals or thrown earth). Radius 7.5 to 11, height 12 to 22, so 15 to 22 studs wide.
- Every meteor has at least one glowing material, because rarity effects recolour the glow. At most 6,000 triangles.
- `Meteor_<nn>_Rubble`: three to five small rocks within 6 studs, under 2 high, not solid.
- Boss: radius up to 15, height up to 30.

## Game code
- `docs/architecture.md` still applies. `--!strict`, stylua and `bash tools/check.sh <files>` clean.
- `src/server/world/MapData.luau` (placements, solids, trails) and `src/shared/MeteorShapes.luau` (meteor sizes) are generated by `tools/blender/style/manifest.py`. They are nearly empty until the Blender agents finish. Code must work with them empty and with models missing.
- The lead prepares imported models: `ReplicatedStorage.Assets.<name>` is a Model that faces -Z, has an attachment named `Pivot` at the authored origin, textures and Neon already set, everything anchored and not collidable. Parts named `*_Glow_*` are the glowing ones.
- **A meteor is a `DigNode` model** with attributes `NodeId, ZoneId, Kind, Mutation, Size, Hp, MaxHp` as today, plus new `Variant` (string), `Radius` and `Height` (numbers, in studs, after size scaling). World code sets them; Effects code reads them.
- `AssetLibrary.node(kind, mutation, zoneId, variant)` returns the meteor.
- Internal ids stay: `Fossil`, `Amber`, mutation ids, dino ids, tool ids. On screen, players read "meteor".
