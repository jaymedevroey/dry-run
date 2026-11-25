# Dry Run

A serious first-person heist game where the plan is entirely yours. Working title.

You case a building, decide how to get in, what to take with you and how to get out, then execute.
The game never tells you the solution: the building runs on consistent systems, and any plan that
respects them works.

**Status:** phase P0 is built and tested. One greybox building (a small jeweller) with four ways in.
No guards, cameras or loot yet, so there is nothing to play. Next is P1, the first full heist.

<!-- roadmap:start -->
## Roadmap

The whole game in one place. Every phase ends in a **test gate**: something you can play and judge.

**How to use it:** tell Claude a phase id. `build P2` starts a phase, `I tested P1: ...` reports a gate,
`change P7: ...` edits the plan. Claude does not move to the next phase until its gate is passed.

![Roadmap](docs/roadmap/roadmap.svg)

## The loop

![The loop](docs/roadmap/loop.svg)

## Systems

![Systems](docs/roadmap/systems.svg)

## Phases

| Phase | Title | Status | Build days | Issue |
| --- | --- | --- | --- | --- |
| P0 | [Foundation](#p0-foundation) | Done |  | #1 |
| P1 | [First heist](#p1-first-heist) | Next | 2 | #2 |
| P2 | [Locks and tools](#p2-locks-and-tools) | Planned | 3 | #3 |
| P3 | [Casing and planning](#p3-casing-and-planning) | Planned | 4 | #4 |
| P4 | [When it goes wrong](#p4-when-it-goes-wrong) | Planned | 3 | #5 |
| P5 | [Hideout: money, tools, crew](#p5-hideout-money-tools-crew) | Planned | 4 | #6 |
| P6 | [The look and sound](#p6-the-look-and-sound) | Planned | 7 | #7 |
| P7 | [Heist 2: private bank](#p7-heist-2-private-bank) | Planned | 5 | #8 |
| P8 | [Heist 3: auction house](#p8-heist-3-auction-house) | Planned | 6 | #9 |
| P9 | [Game shell](#p9-game-shell) | Planned | 3 | #10 |
| P10 | [Playtests and polish](#p10-playtests-and-polish) | Planned | 5 | #11 |
| P11 | [Release the free demo](#p11-release-the-free-demo) | Planned | 2 | #12 |

About 44 build days in total. Build days assume Claude does the building. Your time is the
test gate of each phase (15 to 60 minutes) plus the decisions listed under **Yours**. Store review and
playtester availability are real waiting time on top of that.

### P0 Foundation

**Build**

- Unity 6 URP project, English-only repo
- First-person controller behind an input layer
- Doors, ladder, roof hatch, basement window
- Greybox jeweller: 12 rooms, 4 ways in
- Test bot that plays through real input

**You test:** Nothing to play yet. You can walk the empty building.

**Done when:** 12 of 12 automated tests pass and every room is reachable through every entrance.

### P1 First heist

**Build**

- Night guard: sight cone, hearing, patrol, doors
- Three sweeping cameras with visible beams
- Loot, fuse box, alarm with police countdown
- Getaway van, win and lose screens, restart
- HUD: how close you are to being seen

**You test:** Rob the jeweller and drive off. Is getting spotted fair and readable? Is sneaking tense or just slow?

**Done when:** You finish it in at least two different ways and every failure feels like your own mistake.

**Yours**

- Play it 3 to 5 times and say what felt unfair or boring

### P2 Locks and tools

**Build**

- Locked doors in security tiers
- Lock pick (slow, quiet), crowbar (fast, loud)
- Key cards to find or steal; safe: drill or code
- Loadout slots, loot bags that slow you down
- Guards notice open doors and missing things

**You test:** Same building, three different loadouts. Does each loadout force a different plan?

**Done when:** Every locked thing has at least two ways through and no single tool wins everything.

**Yours**

- Try to break it: find the one tool that makes the rest pointless

### P3 Casing and planning

**Build**

- Daytime visit: shop open, staff, off-limit zones
- Your map only shows what you actually saw
- Blueprint board with your own markers and route
- Choose entry, loadout and getaway within a budget
- The night run starts from your plan

**You test:** Case it by day, plan, then execute at night without ever getting the layout for free.

**Done when:** What you noted by day is true at night, and better casing visibly produces a better heist.

**Yours**

- Do one sloppy casing and one careful one and compare

### P4 When it goes wrong

**Build**

- Silent alarm versus loud alarm
- Lockdown: shutters and magnetic locks
- Police response in stages, then a perimeter
- Hiding spots, dropping loot, alternative exits
- Partial payout and heat for messy jobs

**You test:** Trip the alarm on purpose in five different places. Can you still get out with something?

**Done when:** A blown plan turns into a scramble, not an instant restart.

**Yours**

- Fail on purpose and report where failing felt cheap

### P5 Hideout: money, tools, crew

**Build**

- Hideout screen between heists, save game
- Fence the loot, buy tools and intel
- Crew as paid abilities that take a cut:
- driver, hacker, lookout, inside man
- Prices and cuts tuned so nothing is a must-buy

**You test:** Play the jeweller three times in a row with growing money. Do purchases and crew change your plan?

**Done when:** There is no obviously best purchase and a crew cut feels like a real trade-off.

**Yours**

- Three runs in a row; note what you never bought

### P6 The look and sound

**Decision gate.** Nothing after this phase starts until you say go.

**Build**

- Art direction: grim, grounded, night-time
- Real asset kit, materials, day and night lighting
- Guard model and animation, first-person hands
- Sound: footsteps, doors, alarm, guard voice
- Designed HUD and menus replace the placeholder

**You test:** Play the jeweller start to finish. Does it look and sound like a game you would download?

**Done when:** You say go or no-go on the look. Two more buildings get built with it, so this is the moment to change it.

**Yours**

- Decide the look
- Approve any paid asset packs before purchase

### P7 Heist 2: private bank

**Build**

- Larger building on two floors
- Two or three guards with radio check-ins
- Security room: a guard watching the monitors
- Motion sensors and lasers, vents to crawl
- Vault with a time lock

**You test:** Case, plan and rob it. Is it clearly harder than the jeweller and still plannable?

**Done when:** At least three substantially different plans succeed.

**Yours**

- Confirm the building choice before it is laid out

### P8 Heist 3: auction house

**Build**

- Biggest building, every system together
- Multi-stage goal: one lot plus optional extras
- An evening schedule that moves the guards
- Several escape routes
- Needs the tools and crew you earned earlier

**You test:** One full run: hideout, casing, plan, heist, escape.

**Done when:** It takes real planning and what you bought earlier matters.

**Yours**

- Confirm the building choice before it is laid out

### P9 Game shell

**Build**

- Main menu, save slots, difficulty
- Settings: mouse, audio, graphics, key rebinding
- Tutorial woven into the first heist
- End-of-heist rating: unseen, time, take
- Replay variation: patrols, loot, safe position

**You test:** Hand it to someone who has never seen it. Can they start, learn and finish heist 1 without you?

**Done when:** A new player needs zero explanation.

**Yours**

- Find one first-time player and watch without helping

### P10 Playtests and polish

**Build**

- Fixes from 5 to 10 outside playtesters
- Balance: detection, prices, crew cuts
- Stable 60 fps on a mid-range PC
- Bug bash and crash logging
- Accessibility basics: subtitles, hold or toggle

**You test:** Watch people play. Where do they get stuck, bored or confused?

**Done when:** No blocker bugs, and most testers finish heist 1 and want heist 2.

**Yours**

- Recruit the playtesters
- Watch the sessions

### P11 Release the free demo

**Build**

- Store page text, screenshots, trailer
- AI content disclosure where the store asks
- Release build and upload pipeline
- Release, then collect feedback
- Decide here: itch.io (free) or Steam (fee)

**You test:** Download it from the store on a clean PC and play.

**Done when:** Strangers can download and play it.

**Yours**

- Create the store account and pay any fee
- Approve the page
- Press the release button

## Decisions made

| Topic | Decision |
| --- | --- |
| Tone | Serious and grounded, inspired by Rob Run. Not goofy. |
| Players | Single player. Co-op is not planned. |
| Camera | First person. |
| Structure | Contained missions, one building each. Systemic, never scripted. No open world. |
| Size | Three buildings, each with several real solutions. |
| Between heists | Money, tools and crew. |
| Goal | A free demo on Steam or itch.io. |
| Language | Everything in the repository is English. |

## Open decisions

- **Buildings 2 and 3.** Private bank and auction house are proposals. Confirm or swap them before P7 and P8.
- **Store.** itch.io is free and has no review. Steam costs a 100 USD fee per app, needs a public
  Coming Soon page for at least two weeks before release, and reviews the page and the build first
  (Valve says 1 to 5 days each). Decide in P11; the game does not change.
- **Paid assets.** P6 may need bought asset packs. Nothing is purchased without your approval.

## Risks

- **The look is the biggest unknown.** Systems are quick to build in grey boxes; a grounded, grim look
  that holds up is not. That is why P6 is a decision gate on one building before two more are built.
- **Crew adds scope.** Crew members are paid abilities, not characters who walk around, to keep it buildable.
- **Fun is not testable by a bot.** Automated tests prove the rules work. Only your test gates prove it is a game.

## Changing the roadmap

Edit `Tools/roadmap/phases.py`, then run `python Tools/roadmap/build.py`. Do not edit the figures or the
text between the roadmap markers in this file by hand.
<!-- roadmap:end -->

## Play it

1. Install Unity Hub with Unity `6000.4.8f1`.
2. Open this folder in Unity Hub (**Add > Add project from disk**).
3. In the menu bar choose **Dry Run > Play Jeweller**.

| Action | Key |
| --- | --- |
| Move | WASD (ZQSD on AZERTY) |
| Look | Mouse |
| Sprint | Left Shift |
| Crouch | Left Ctrl or C (hold) |
| Interact | E |
| Free the cursor | Esc |

## The first building

A single-storey jeweller with a basement, between two neighbouring buildings.

- **Front door** from the street into the showroom
- **Back door** from the alley into the staff corridor
- **Roof hatch** via the maintenance ladder in the alley, down into the staff room
- **Basement window** under the grate in the alley, into the utility room

A side passage east of the shop connects the street to the alley. Layout and references are in
`docs/LEVEL_JEWELLER.md`.

## Working on it

Read `CLAUDE.md` first. The level is generated from data in `JewellerBuilder`; do not edit the scene by hand.
