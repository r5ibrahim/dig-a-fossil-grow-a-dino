# Map rebuild: layout spec

**Status: draft.** Sizes come from the written brief, because the reference pictures have not reached this chat. Check every number marked `?` against the pictures before the agents start.

1 unit = 1 stud. A character is 5 studs tall. The floor is y = 0. Game axes: hub at z > 0, stages towards -z, Safe Line at z = 0. In Blender, X = game x, Y = -game z, Z = game y, so the front of everything faces +Y.

## Hub

| Thing | Size | Now |
| --- | --- | --- |
| Whole hub | 256 wide, 250 deep `?` | 440 x 280 |
| Plaza (open middle) | x -56 to 56, z 14 to 176 `?` | 64 disc |
| Paths | 14 wide, main loop 16 `?` | 26 straight |
| Ground checker | 4-stud squares, 1-stud bumps `?` | none |
| Path border | 2-stud blocks, jagged, 0.4 high `?` | none |
| Market stalls (4) | 14 wide, 9 deep, 14 high, between the base entrances `?` | none |
| Stone frames with pad (2) | 17 wide, 20 high, pad 9 x 9, beside the gate `?` | none |
| Centrepiece | about 38 wide and 45 high, at z = 96 `?` | 32 x 40 |
| Cliffs | 24 deep, 20 to 40 high, 4-stud blocks | plain wall |
| Big trees | 22 to 32 wide, 28 to 40 high | small |
| Timber gate | 54 opening, 32 high, at z = 24, so it does not hide the first banner `?` | 54 arch |

## Bases (8)

Footprint 54 wide, 72 deep (now 90 x 90). Local front is -z in game, +Y in Blender. Centres, game x and z:

| Base | x | z | Front faces |
| --- | --- | --- | --- |
| 1, 2, 3 | -92 | 48, 104, 160 | +x |
| 4, 5, 6 | 92 | 48, 104, 160 | -x |
| 7, 8 | -28, 28 | 212 | -z |

- Front yard: 26 deep. Two 12 x 12 stone pads at x = -15 and 15 (egg pedestal and training boulder), 8-wide dirt path between them.
- Arch: 14 opening, 15 high, on the front edge.
- Pen: the back 44 of the base, 50 wide. Fence 4 high.

## Stages (17)

| Thing | Size | Now |
| --- | --- | --- |
| Lane between the wall feet | 120 wide `?` | 440 |
| Stage depth and gap | 120 + 8, unchanged, so save data and entry maths stay valid | same |
| Side walls | 24 deep, 24 to 44 high, in 4-stud steps | 9 to 24 |
| Banner | cloth 60 x 13, bottom edge 17 up, poles at x = -34 and 34, 20 in from the stage edge `?` | arch |
| Pole line with bunting | a pole every 28 along both walls, 20 high | none |

## Meteors

| Thing | Size |
| --- | --- |
| Main meteor | 15 to 24 wide, 13 to 24 high |
| Meteors per stage | 16 (now 12) |
| Gap between meteors | at least 5 between their collision shapes, so a player carrying loot always fits (check in play) |
| Clear trail | 12 wide, winding, from the banner to the next stage |
| Rubble | 3 to 6 wide, no collision |
| Giant and Colossal | 1.25x and 1.5x (now 1.5x and 2x), or they would block the lane |

Collision is one upright cylinder or a few boxes per meteor, never the mesh.

## Limits

- Under 20,000 triangles per mesh. Repeated things share one mesh.
- One 2048 x 2048 texture sheet per theme, 128 pixels per tile. No tiling.
- Glowing parts are separate meshes named `<Name>_Glow_<material>`, so the game can make them Neon.
