# UI style guide

The reasons behind these choices are in [RESEARCH.md](RESEARCH.md).

## Where things are

| File | What it holds |
| --- | --- |
| `src/client/ui/Skin.luau` | Colours, fonts, picture ids, the list of menus |
| `src/client/ui/UIKit.luau` | Buttons, menu windows, toasts, confetti, flying coins |
| `src/client/ui/Widgets.luau` | Cards, progress bars, tags, light rays |
| `src/client/controllers/PromptView.luau` | The "press E" cards |
| `src/shared/WorldLabel.luau` | Text on signs in the world |
| `tools/ui/art.cjs`, `tools/ui/sounds.cjs` | Make the pictures and sounds in `assets/ui/` |

## Look

- Theme: dirt-brown panels, bone and amber details, stud texture.
- Every piece has a thick, very dark brown outline and rounded corners.
- Each menu has its own colour, shared by its HUD tile, header and tab.
- Green means claim, buy or go. Red means close or danger. Blue means look or travel. Grey means not available.
- Item cards take their rarity colour.

| Use | Font |
| --- | --- |
| Window titles and big moments | Luckiest Guy |
| Buttons, numbers, headings | Fredoka One |
| Sentences | Nunito Heavy |

## Motion

| Moment | Motion |
| --- | --- |
| Point at a button | Grows to 1.06 |
| Press | Shrinks to 0.93 and sinks in 0.05 s |
| Let go | Springs back in 0.22 s |
| Open a menu | Slides up 130 px in 0.32 s |
| Change tab | Slides 14 px in 0.2 s |
| Close a menu | Slides down 90 px in 0.14 s |
| Refused | Shakes, with a red toast that says why |

## Keep it fast

- **Slide windows, never scale them.** Scaling text made Roblox redraw every letter: about 20 ms a frame, against about 1 ms for sliding.
- One ScreenGui per menu, turned off while it is closed.
- Keep things that move often out of large static screens.
- Avoid CanvasGroup.
- Respect Roblox's Reduced Motion setting and our own Low Graphics setting.

## Phones

- Leave the thumbstick and jump button areas free.
- Keep the main button of a menu visible without scrolling. `UIKit.contentHeight()` gives the space available.

## Pictures and sounds

`Skin.images` and `CUSTOM_SOUNDS` in `AudioController.luau` hold the uploaded ids. While an icon sheet has no id, its icons
show the emoji from `Skin.standIns`. Missing textures are simply not drawn.

To change the art, edit `tools/ui/art.cjs`, run it, upload the PNG files to the group that owns the game, and paste in the new ids.

## Field Guide

The four HUD shortcuts are Tools, Egg, Daily and Guide. Guide opens all nine menus.
Use the teal bag for the directory. Cards use the destination colour, an icon on the
left and a short action hint when space allows. The smallest phones drop the hint
and use two columns. Keep the menu name visible at every size.

During a carry the server's Carrying attribute hides travel and the shortcut grid.
The carry strip shows the distance to safety, loot value and Drop. Once the server
secures or releases the loot, the normal HUD returns.

Daily and Codes put the action above decorative art on short screens. Check them at
568 × 320 and in portrait with the keyboard open. Check the new menus with a real
player in Studio before publishing. The Figma designs use vector concepts. Roblox
still uses the stand-ins until the icon sheets have IDs.
