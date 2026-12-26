# Map rebuild: what's left

Paused on 26 December 2026 at the owner's request. All work is on the `map-rebuild` branch. `main` still has the old map.

**Nothing from the rebuild is in Roblox yet.** No model has been uploaded, and nothing has been tested in Studio. Everything so far was checked in Blender pictures and in simulated tests on the PC.

## Done

- 376 models: hub, bases, 17 stages, meteors, boss, 18 dinos, 4 mounts, tools, traps, eggs and loot (`assets/rebuild`).
- World code: narrow lane, 16 meteors per stage, a clear path home at least 12 studs wide, digging range measured from the surface, boss, traps, stall prompts.
- Effects code: meteor rarity effects, cracks and shaking, and swing, hit and break effects for each tool.
- Import tools: `tools/blender/style/pack.py` joins the models into 9 files, `tools/import/Assemble.luau` splits them again in Studio.
- One review of the whole map. Two of its fixes are done: the tier 10 egg, and the stage 2 to 6 banner icons that showed through on the back.

## 1. Fixes from the review (not started unless noted)

| Part | Script | What to change |
|---|---|---|
| Meteors 1 | `meteors_a.py` | Glow is one flat orange blob, worst on `Meteor_01_B`. Make the amber mostly textured, with glow only as thin veins (5 to 8%). |
| Meteors 3 | `meteors_a.py` | Look like bushes on a green floor. Dark plum or charcoal rock, lime cracks, moss at most 15%. No tree top, no waterfall. |
| Meteors 5 | `meteors_a.py` | Ice on ice. Navy rock core, ice at most a third. `B` must not look like an aquarium. |
| Meteors 7 | `meteors_a.py` | Lilac on lilac. Deep indigo or dark teal core. |
| Meteors 9 | `meteors_a.py` | Tan on sand. Dark red-brown rock, bone as trim. |
| Meteors 10 A, C and 11 B, D | `meteors_b.py` | Look like mushrooms, a clam and coral. Rock must be two thirds of the shape. |
| Meteors 12 | `meteors_b.py` | Blue-grey on blue-grey. Near-black or slate-indigo rock, coils only as small trim. |
| Meteors 14 | `meteors_b.py` | Look like white temples on a white floor. Deep blue or violet rock, gold bands, no columns. |
| Meteors 15 | `meteors_b.py` | Cut the flat magenta glow to about a third. |
| Hub trees | `hub.py` | `Hub_TreeC` at game (-51, 0, 114) and (51, 0, 94) stands in front of the signs of bases 2 and 7. Move or remove both. |
| Hub gate | `hub.py` | The hanging board covers the stage 1 banner from spawn. Raise it about 8 studs or make it smaller, and update `areas.Hub.signs`. |
| Stage 15 | `stages_c.py` | Too close to stage 8. Add a strong second colour, such as cyan-white rift tears. |
| SunsetStego | `dinos.py` | Has no clear back plates. Add a double row in sunset colours. FernStego's fronds could also read more like plates. |

Rule for all meteors: a dark space rock first, the stage's theme second, and a colour that stands out from that stage's floor and walls. Glow turns into one flat colour in Roblox, so keep it to thin cracks and small cores.

After any model change:

1. `python tools/blender/style/manifest.py`, then `stylua src/server/world/MapData.luau src/shared/MeteorShapes.luau`
2. Run the checks and look at the joined pictures (see the end of this file).
3. `python tools/blender/style/pack.py`

## 2. Upload to Roblox

- **Needs the owner:** Studio only allows uploads from approved folders. In Studio: Assistant Settings, MCP Permissions, Local file access, then add `assets/rebuild` of this project.
- About 18 uploads: 9 model files and 9 texture sheets. Uploads are permanent, and the same file must never be uploaded twice while one is waiting for moderation.
- Upload `Bases` and its sheet first as the trial. Build `tools/import/import.project.json`, insert the model, run `Assemble.luau`, and check the textures, the facing (-Z), the size and the glow. Upload the rest only when that is right.
- `Assemble.luau` has never run on a real import. It stops by itself if the parts do not line up.
- Then save `ReplicatedStorage.Assets` into `assets/imported/Assets.rbxm`, so that `rojo build` includes the new models. That file still holds the old ones.

## 3. Test in Studio

- Dig, carry loot home, feed, hatch, train, traps, beat the boss, leave and rejoin. No errors, nothing blocking the way.
- Never run in Roblox so far: the changed `ActionController` and `PromptController`, and all of the new effects code.
- Look at:
  - glow strength in stages 1, 4, 8, 10, 12 and 15
  - flicker on thin floor details, and on see-through colour layers on meteors
  - missing back faces on stage walls, seen from the hub or from behind
  - whether big Giant and Colossal dinos fit in the smaller pens (32 x 28)
  - whether the hatch camera cuts through fences in the smaller bases
  - text on banners and signs, and whether loot is easy to see
- Check speed on a phone. The map places about 1,345 models plus 272 meteors.
- Take screenshots inside the game.

## 4. Finish

- Compare with the six reference pictures. They never arrived, so the look is based on the written brief and the approved `test-piece.jpg`.
- Publish to the existing place. The experience stays private, with 8 players.
- Open a pull request from `map-rebuild`. Do not merge it into `main` without the owner.

## Checks

Run from the project folder:

```
bash tools/check.sh src
stylua --check src
rojo build default.project.json -o build/game.rbxlx
lune run tools/checks/world/layout_test.luau real 50
lune run tools/checks/world/smoke.luau full
lune run tools/checks/effects/test_logic.luau
lune run tools/checks/effects/smoke.luau
```

Joined pictures of the real map, saved in `build/joint` (create that folder first):

```
lune run tools/checks/joint/dump.luau real 1
bash tools/blender/style/run.sh tools/checks/joint/joint.py tools/checks/joint/v0.json
```

`v0` shows stages 1 to 6, `v1` 7 to 12, `v2` 13 to 17 and `v3` the hub.
