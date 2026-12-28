# UI research

What we looked at before redesigning the UI, and what we took from it. The look itself is in [STYLE.md](STYLE.md).

## How far to trust this

- The Roblox documentation links below are the firmest sources.
- Developer Forum posts and the GitHub notes are other developers' experience, not official rules.
- The layouts of individual top games mostly could **not** be confirmed from a source we could open. Wikis and guides describe
  features more than screens. Treat remarks about those games as informed impressions.
- We found no source that proves which font any named top game uses.
- Nothing here proves that a given animation or colour raises retention. Only our own play data can show that.

## The six reference screenshots

| Reference | What we took | What we left out |
| --- | --- | --- |
| Spooky pass window | Thick dark outline, coloured header, big red close button | Halloween theme, paid pass |
| Bubblegum shop | Side tabs, cash pill in the header, large featured offer | Candy theme, paid items |
| Cosmic battle pass | Turning light rays, chunky progress bars | Space theme, paid tiers |
| HUD tiles | Two columns of square tiles, red badges | |
| Cartoon shop icon | Thick outlines and simple shading for our own icons | |
| Crate card | Tilted tags, light sweeping across, rarity colours | Discount and scarcity claims |

## Findings we used

| Finding | Where it is used | Source |
| --- | --- | --- |
| Show the most important action first and keep menus shallow | Shop opens on the next upgrade, "Next goal" card | [UI and UX design](https://create.roblox.com/docs/production/game-design/ui-ux-design) |
| Lead new players to one clear step at a time | "Next goal" card | [Onboarding](https://create.roblox.com/docs/production/game-design/onboarding) |
| Daily rewards grow, today's stands out, claimed days are ticked | Daily Rewards | [Engagement rewards](https://create.roblox.com/docs/resources/feature-packages/engagement-rewards) |
| Show real odds | "What can hatch" in the incubator | [Paid random items](https://create.roblox.com/docs/production/monetization/paid-random-items) (our eggs are not paid) |
| Buttons react within about a tenth of a second and spring back | Every button | [Button fluidity](https://devforum.roblox.com/t/2274415), [motion and sound notes](https://github.com/TemporaryLooker22/Stud-UI-Clean-Roblox) |
| A sweep of light draws the eye to one main button | Claim and buy buttons | [GUI shine](https://devforum.roblox.com/t/697954) |
| Repeated messages merge instead of stacking | Toasts count up, such as "x2" | [SimpleToasts](https://devforum.roblox.com/t/4751556) |
| Any change redraws the whole ScreenGui | Each menu has its own ScreenGui, off while closed | [Static UI performance](https://devforum.roblox.com/t/222557) |
| Keep clear of notches, the thumbstick and the jump button | Phone layouts | [Position and size](https://create.roblox.com/docs/ui/position-and-size), [mobile buttons](https://devforum.roblox.com/t/2494558) |

Also read: [season passes](https://create.roblox.com/docs/production/game-design/season-pass-design),
[quests](https://create.roblox.com/docs/production/game-design/introduction-to-quest-design),
[UIStroke](https://create.roblox.com/docs/reference/engine/classes/UIStroke),
[UIGradient](https://create.roblox.com/docs/reference/engine/classes/UIGradient),
[CanvasGroup](https://create.roblox.com/docs/reference/engine/classes/CanvasGroup),
[ViewportFrame](https://create.roblox.com/docs/reference/engine/classes/ViewportFrame),
[Font](https://create.roblox.com/docs/reference/engine/enums/Font),
[Community Standards](https://about.roblox.com/community-standards), and a
[Grow a Garden breakdown](https://playsurge.gg/breakdowns/grow-a-garden).

## Fonts

Fredoka One, Luckiest Guy and Nunito all ship with Roblox, so they add no download. We picked Fredoka One and Luckiest Guy
because they match the rounded, heavy lettering in the screenshots, and Nunito because it stays readable in sentences.

## What we chose not to copy

The game sells nothing for Robux, so there are no paid passes, fake discounts, false countdowns or "only 3 left" claims.
