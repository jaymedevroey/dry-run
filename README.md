# Dry Run

A serious first-person heist game where the plan is entirely yours. Working title.

You case a building, decide how to get in, what to take with you and how to get out, then execute.
The game never tells you the solution: the building runs on consistent systems, and any plan that
respects them works.

## Status

Early greybox. One level (a small jeweller) with four ways in, walkable and covered by tests. No guards, cameras or loot yet.
The full plan, phase by phase, is in [ROADMAP.md](ROADMAP.md).

## Play it

1. Install Unity Hub with Unity `6000.4.8f1`.
2. Open this folder in Unity Hub (**Add > Add project from disk**).
3. Open `Assets/_Project/Scenes/Jeweller.unity` and press Play.

| Action | Key |
| --- | --- |
| Move | WASD (ZQSD on AZERTY) |
| Look | Mouse |
| Sprint | Left Shift |
| Crouch | Left Ctrl or C (hold) |
| Interact | E |
| Free the cursor | Esc |

## The level

A single-storey jeweller with a basement, between two neighbouring buildings.

- **Front door** from the street into the showroom
- **Back door** from the alley into the staff corridor
- **Roof hatch** via the maintenance ladder in the alley, down into the staff room
- **Basement window** under the grate in the alley, into the utility room

A side passage east of the shop connects the street to the alley.

## Working on it

Read `CLAUDE.md` first. The level is generated from data in `JewellerBuilder`; do not edit the scene by hand.
