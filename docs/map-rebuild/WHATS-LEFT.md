# Map rebuild: what's left

Work started again on 26 December 2026. All work is on the `map-rebuild` branch. `main` still has the old map.

**Nothing from the rebuild is in Roblox yet.** No model has been uploaded, and nothing has been tested in Studio. Everything so far was checked in Blender pictures and in simulated tests on the PC.

## Done

- 376 models: hub, bases, 17 stages, meteors, boss, 18 dinos, 4 mounts, tools, traps, eggs and loot (`assets/rebuild`).
- World code: narrow lane, 16 meteors per stage, a clear path home at least 12 studs wide, digging range measured from the surface, boss, traps, stall prompts.
- Effects code: meteor rarity effects, cracks and shaking, and swing, hit and break effects for each tool.
- Import tools: `tools/blender/style/pack.py` joins the models into 9 files, `tools/import/Assemble.luau` splits them again in Studio.
- Two reviews of the whole map, with every must-fix item done.

## 1. Fixes from the review (all done)

A second review found nothing that must still be fixed. Stage 5 was also changed from white caps to pale blue ice, so nothing looks like snow.

The layout test can report a 1-cell "enclosed pocket" in stage 9 beside the skull. It is a gap about 4 studs wide that the 1 stud grid rounds shut, so players can walk through it.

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
