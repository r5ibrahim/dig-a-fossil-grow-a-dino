# Map rebuild: what's left

The rebuilt map is finished, uploaded, played in Studio and published (26 December 2026) as version 8 of the existing private experience, with a server size of 8. The code is on the `map-rebuild` branch. `main` still has the old map until the owner merges the pull request.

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

## 2. Upload to Roblox (done)

All 9 model files and 9 texture sheets are uploaded and approved. Their ids are in `assets/rebuild/uploads.json`. **Do not upload them again.** The finished models are in `assets/imported/Assets.rbxm`, so `rojo build` includes them.

To change a model later: upload only the changed pack, build `tools/import/import.project.json`, insert the models, run `tools/import/Assemble.luau`, and save the result with `tools/extract_assets.luau`.

## 3. Tested in Studio

Played from start to finish without script errors:

- Dig, break, carry home (also all the way from stage 13), feed, hatch (common and Secret), pen income
- Training and its upgrade, bear trap, every hub stall and frame, buying tools, riding a mount
- Boss: fight, break and rewards (twice)
- A path was found through all 17 stages, and through the narrow gap in stage 9
- The largest dino (Colossal Celestial Titan) fits in the pen, and the hatch camera stays clear of the fences
- 60 frames per second on the PC in the hub and stages 1, 5, 9, 13 and 17

Fixed while playing: lights and rarity glows that bleached colours, a break flash that swallowed the camera, and old dino pictures in the Index, Mounts and Shop menus.

## 4. Still to check

- **Saving.** Leave and rejoin the published game once. Studio cannot test it, because Studio access to API services is off for this experience.
- **Models in the live game.** They belong to the owner's account and the game belongs to the group. They load in Studio, but nobody has joined a live server yet. If meteors or walls are invisible there, give the experience permission to use the assets in the Creator Dashboard.
- **A real phone**, for speed and for the buttons.
- **More than one player**: stealing with the bone club, trapping another player, and sharing the boss.
- The six reference pictures never arrived, so the look follows the written brief and the approved `test-piece.jpg`.

Small things that could be nicer: name plates of meteors can overlap a stage banner, the INDEX and REBIRTH frames show their name twice, and the next meteor is still outlined while you carry loot.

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
