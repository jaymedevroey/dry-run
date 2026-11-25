# Dry Run

Systemic first-person stealth heist. Recon the target, author the plan, execute it; the simulation decides whether it works. Working title.

<!-- plan:start -->
| Genre | Camera | Players | Engine | Platform | Scope | Release |
| --- | --- | --- | --- | --- | --- | --- |
| Systemic stealth heist | First person | 1 | Unity 6000.4 URP | Windows x64 | 3 levels, meta loop | Free demo, itch.io or Steam |

**Status:** pre-production. 7 of 105 features done. Next gate: **M1 First Playable**. Remaining: 68.25 ideal build days.

**Steer by id:** `build M1`, `M2.03: <change>`, `gate M1: <findings>`. A milestone closes on a signed-off gate build, not on merged code.

## Pillars

| Pillar | Rule |
| --- | --- |
| **Your plan, not ours** | No scripted solutions. A plan is valid if the simulation allows it. |
| **Information is the resource** | You only know what you observed or paid for. |
| **Failure is a state, not a screen** | A blown plan escalates; it does not reset. |

## Production roadmap

![Production roadmap](docs/roadmap/production.svg)

| ID | Milestone | Gate | Exit criterion | Days | Status | Gate ticket |
| --- | --- | --- | --- | ---: | --- | --- |
| M0 | [Tech Prototype](#m0-tech-prototype) |  | 12/12 PlayMode green; every room reachable through all 4 entrances | 3.75 | Done | [#1](https://github.com/jaymedevroey/dry-run/issues/1) |
| M1 | [First Playable](#m1-first-playable) | First Playable | Core loop completable 2+ ways on L1; every failure attributable to player error | 4.25 | Next | [#2](https://github.com/jaymedevroey/dry-run/issues/2) |
| M2 | [Infiltration Toolkit](#m2-infiltration-toolkit) |  | Every locked target solvable 2+ ways; no dominant tool | 5.5 | Planned | [#3](https://github.com/jaymedevroey/dry-run/issues/3) |
| M3 | [Recon and Planning](#m3-recon-and-planning) |  | Day intel matches night state; plan parameters drive the mission | 5.75 | Planned | [#4](https://github.com/jaymedevroey/dry-run/issues/4) |
| M4 | [Escalation and Failure](#m4-escalation-and-failure) |  | Alarm raised at any of 5 probe points is still escapable with a partial take | 4.5 | Planned | [#5](https://github.com/jaymedevroey/dry-run/issues/5) |
| M5 | [Meta Loop](#m5-meta-loop) |  | 20-run economy sim shows no dominant purchase; save and load round-trip | 4.75 | Planned | [#6](https://github.com/jaymedevroey/dry-run/issues/6) |
| M6 | [Vertical Slice](#m6-vertical-slice) | Greenlight | L1 at ship quality (art, audio, UI) at 60 fps on min spec; production approved | 12 | Planned | [#7](https://github.com/jaymedevroey/dry-run/issues/7) |
| M7 | [L2 Private Bank](#m7-l2-private-bank) |  | L2 solvable 3+ ways; regression green | 8.25 | Planned | [#8](https://github.com/jaymedevroey/dry-run/issues/8) |
| M8 | [L3 Auction House](#m8-l3-auction-house) |  | Full run hideout to debrief on L3; regression green | 8 | Planned | [#9](https://github.com/jaymedevroey/dry-run/issues/9) |
| M9 | [Alpha](#m9-alpha) | Alpha | Feature complete: every flow reachable from the front end; no placeholder UI | 6.25 | Planned | [#10](https://github.com/jaymedevroey/dry-run/issues/10) |
| M10 | [Beta](#m10-beta) | Beta | Content complete: zero S1/S2; 60 fps on min spec; FTUE passes unaided | 6 | Planned | [#11](https://github.com/jaymedevroey/dry-run/issues/11) |
| M11 | [Release](#m11-release) | Gold | Gold build live on the store; RC smoke passed on a clean machine | 3 | Planned | [#12](https://github.com/jaymedevroey/dry-run/issues/12) |

![Effort by discipline](docs/roadmap/effort.svg)

## Feature breakdown

One ticket per row. Disciplines: DES design, ENG engineering, AI, LD level design, ART, AUD audio, UI, QA, OPS build and release.

### M0 Tech Prototype

Done · 3.75 d · exit: 12/12 PlayMode green; every room reachable through all 4 entrances

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M0.01 | ENG | Project scaffold: Unity 6000.4 URP, asmdefs, Git LFS | 0.5 | Clean batch-mode import | [#13](https://github.com/jaymedevroey/dry-run/issues/13) |
| M0.02 | ENG | First-person controller: CharacterController, crouch, input abstraction | 0.5 | Speed, crouch-clearance, look-clamp tests | [#14](https://github.com/jaymedevroey/dry-run/issues/14) |
| M0.03 | ENG | Interaction: camera raycast interactor, IInteractable | 0.25 | Prompt and use through InputFrame | [#15](https://github.com/jaymedevroey/dry-run/issues/15) |
| M0.04 | ENG | Doors and traversal links: ladder, hatch, window | 0.5 | Both directions; no close on occupant | [#16](https://github.com/jaymedevroey/dry-run/issues/16) |
| M0.05 | LD | L1 Jeweller blockout: data-driven builder, NavMesh bake, layout audit | 1 | Audit empty; 12 rooms on mesh | [#17](https://github.com/jaymedevroey/dry-run/issues/17) |
| M0.06 | QA | PlayMode harness: input-driven bot, reachability suite | 0.75 | 4 entrance tours assert door state | [#18](https://github.com/jaymedevroey/dry-run/issues/18) |
| M0.07 | OPS | Batch commands: build level, run tests, capture snapshots | 0.25 | Headless, exit code 0 | [#19](https://github.com/jaymedevroey/dry-run/issues/19) |

### M1 First Playable

Next · 4.25 d · exit: Core loop completable 2+ ways on L1; every failure attributable to player error

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M1.01 | AI | Perception: view cone, LOS raycasts, suspicion accumulator | 0.5 | Detect in cone; blocked by occluders | [#20](https://github.com/jaymedevroey/dry-run/issues/20) |
| M1.02 | AI | Hearing: noise events with occlusion attenuation | 0.25 | Sprint draws guard; crouch silent | [#21](https://github.com/jaymedevroey/dry-run/issues/21) |
| M1.03 | AI | Guard FSM: Patrol, Investigate, RestorePower, Chase on NavMeshAgent; door use | 1 | Full patrol lap; doors closed behind | [#22](https://github.com/jaymedevroey/dry-run/issues/22) |
| M1.04 | ENG | Security cameras: sweep, cone, shared perception model | 0.25 | Alarm inside cone only | [#23](https://github.com/jaymedevroey/dry-run/issues/23) |
| M1.05 | ENG | Heist state machine: Stealth, Alarm, Ended; police timer | 0.25 | Timer expiry fails the run | [#24](https://github.com/jaymedevroey/dry-run/issues/24) |
| M1.06 | DES | Objectives: loot pickups with value, extraction zone | 0.25 | Take sums; extraction ends run | [#25](https://github.com/jaymedevroey/dry-run/issues/25) |
| M1.07 | ENG | Power grid v0: fuse box disables cameras, spawns AI repair task | 0.25 | Cameras blind; guard restores | [#26](https://github.com/jaymedevroey/dry-run/issues/26) |
| M1.08 | LD | L1 encounter pass: patrol route, camera coverage, loot placement | 0.25 | Route on mesh; no unavoidable cone | [#27](https://github.com/jaymedevroey/dry-run/issues/27) |
| M1.09 | ART | Greybox night lighting: shadowed spot cones, readable silhouettes | 0.25 | Cone equals visible beam | [#28](https://github.com/jaymedevroey/dry-run/issues/28) |
| M1.10 | UI | Debug HUD: awareness meter, alarm timer, take, end screen | 0.25 | All states visible | [#29](https://github.com/jaymedevroey/dry-run/issues/29) |
| M1.11 | QA | AI and heist PlayMode suite | 0.5 | Perception, hearing, power, win, lose | [#30](https://github.com/jaymedevroey/dry-run/issues/30) |
| M1.12 | OPS | Gate build: tagged Windows player as a GitHub release | 0.25 | v0.1.0 runs on a clean machine | [#31](https://github.com/jaymedevroey/dry-run/issues/31) |

### M2 Infiltration Toolkit

Planned · 5.5 d · exit: Every locked target solvable 2+ ways; no dominant tool

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M2.01 | DES | Lock tiers and tool matrix: time, noise, slot cost per tool per tier | 0.25 | Table in GDD; no strictly dominated row | [#32](https://github.com/jaymedevroey/dry-run/issues/32) |
| M2.02 | ENG | Lock component: tier, state, keyed access | 0.5 | Blocks door and AI path costs | [#33](https://github.com/jaymedevroey/dry-run/issues/33) |
| M2.03 | ENG | Tools: lock pick, crowbar, drill, glass cutter as timed interactions | 1 | Each emits its noise profile | [#34](https://github.com/jaymedevroey/dry-run/issues/34) |
| M2.04 | ENG | Inventory and loadout: slot budget, equip, use input | 0.5 | Over-budget loadout rejected | [#35](https://github.com/jaymedevroey/dry-run/issues/35) |
| M2.05 | ENG | Carryables: loot bags, encumbrance to speed and noise | 0.5 | Speed curve matches GDD | [#36](https://github.com/jaymedevroey/dry-run/issues/36) |
| M2.06 | ENG | Keys and key cards: placed, carried by NPC, access levels | 0.25 | Card opens tier <= its level | [#37](https://github.com/jaymedevroey/dry-run/issues/37) |
| M2.07 | ENG | Safe: drill progress or code entry; code discoverable in level | 0.5 | Both paths open it | [#38](https://github.com/jaymedevroey/dry-run/issues/38) |
| M2.08 | AI | World-state awareness: open doors, missing items, forced locks | 0.5 | Triggers Investigate | [#39](https://github.com/jaymedevroey/dry-run/issues/39) |
| M2.09 | LD | L1 lock pass: tier per door, key placement, alternate routes | 0.25 | Solver finds 2+ routes per target | [#40](https://github.com/jaymedevroey/dry-run/issues/40) |
| M2.10 | UI | Interaction progress, loadout HUD | 0.25 | Cancelable; shows noise state | [#41](https://github.com/jaymedevroey/dry-run/issues/41) |
| M2.11 | QA | Route solver: enumerates entry x tool sets against lock graph | 0.5 | CI fails on single-solution target | [#42](https://github.com/jaymedevroey/dry-run/issues/42) |
| M2.12 | OPS | CI: GameCI build and PlayMode tests on pull request | 0.5 | Red PR cannot merge | [#43](https://github.com/jaymedevroey/dry-run/issues/43) |

### M3 Recon and Planning

Planned · 5.75 d · exit: Day intel matches night state; plan parameters drive the mission

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M3.01 | DES | Recon ruleset: civilian cover, restricted zones, suspicion | 0.25 | Spec in GDD | [#44](https://github.com/jaymedevroey/dry-run/issues/44) |
| M3.02 | ENG | Day and night level states: lighting, schedules, security state | 0.75 | One scene, two states, deterministic | [#45](https://github.com/jaymedevroey/dry-run/issues/45) |
| M3.03 | AI | Staff and customers: routines, restricted-zone response | 1 | Trespass escalates by tier | [#46](https://github.com/jaymedevroey/dry-run/issues/46) |
| M3.04 | ENG | Intel model: observed cameras, guards, doors, lock tiers | 0.75 | Unobserved entities absent from data | [#47](https://github.com/jaymedevroey/dry-run/issues/47) |
| M3.05 | UI | Plan board: blueprint from intel, markers, route drawing | 1.5 | Renders only known intel | [#48](https://github.com/jaymedevroey/dry-run/issues/48) |
| M3.06 | ENG | Plan to mission parameters: entry, loadout, getaway position | 0.5 | Night run spawns from plan | [#49](https://github.com/jaymedevroey/dry-run/issues/49) |
| M3.07 | DES | Planning budget (pre-economy stub) | 0.25 | Cap enforced | [#50](https://github.com/jaymedevroey/dry-run/issues/50) |
| M3.08 | LD | L1 day pass: staff posts, customer flow, recon sightlines | 0.5 | Every security asset observable legitimately or by trespass | [#51](https://github.com/jaymedevroey/dry-run/issues/51) |
| M3.09 | QA | Intel consistency: day observation equals night state | 0.25 | Zero mismatches | [#52](https://github.com/jaymedevroey/dry-run/issues/52) |

### M4 Escalation and Failure

Planned · 4.5 d · exit: Alarm raised at any of 5 probe points is still escapable with a partial take

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M4.01 | DES | Alert ladder: Unaware, Suspicious, Search, Alarm, Lockdown, Police 1-3 | 0.25 | State chart in GDD | [#53](https://github.com/jaymedevroey/dry-run/issues/53) |
| M4.02 | AI | Search: last known position, room sweep, give-up timer | 0.75 | Returns to patrol; no omniscience | [#54](https://github.com/jaymedevroey/dry-run/issues/54) |
| M4.03 | ENG | Alarm system: silent and loud, panic buttons, sensor inputs | 0.5 | Silent alarm has no player cue | [#55](https://github.com/jaymedevroey/dry-run/issues/55) |
| M4.04 | ENG | Lockdown: shutters, magnetic locks, power dependency | 0.5 | Unpowered maglock fails open | [#56](https://github.com/jaymedevroey/dry-run/issues/56) |
| M4.05 | AI | Police response: staged arrival, perimeter, arrest | 1 | Stages on schedule; exits contested | [#57](https://github.com/jaymedevroey/dry-run/issues/57) |
| M4.06 | ENG | Hiding spots and LOS break | 0.5 | Search passes a hidden player | [#58](https://github.com/jaymedevroey/dry-run/issues/58) |
| M4.07 | DES | Outcome model: partial payout, heat | 0.25 | Table in GDD | [#59](https://github.com/jaymedevroey/dry-run/issues/59) |
| M4.08 | LD | L1 escape pass: exits valid under lockdown | 0.25 | 2+ exits per lockdown state | [#60](https://github.com/jaymedevroey/dry-run/issues/60) |
| M4.09 | QA | Recovery suite: bot escapes from 5 alarm probe points | 0.5 | All escapable | [#61](https://github.com/jaymedevroey/dry-run/issues/61) |

### M5 Meta Loop

Planned · 4.75 d · exit: 20-run economy sim shows no dominant purchase; save and load round-trip

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M5.01 | DES | Economy model: loot values, fence rate, prices, crew cuts | 0.5 | Tuning table in GDD | [#62](https://github.com/jaymedevroey/dry-run/issues/62) |
| M5.02 | ENG | Persistence: versioned JSON profile, save and load | 0.5 | Round-trip equality; migration test | [#63](https://github.com/jaymedevroey/dry-run/issues/63) |
| M5.03 | UI | Hideout hub: mission select, shop, crew, stash (UI Toolkit, greybox) | 1.5 | Controller-free mouse flow | [#64](https://github.com/jaymedevroey/dry-run/issues/64) |
| M5.04 | ENG | Shop and unlocks: tools, bought intel | 0.5 | Purchases persist | [#65](https://github.com/jaymedevroey/dry-run/issues/65) |
| M5.05 | ENG | Crew abilities: Driver, Hacker, Lookout, Inside Man | 1 | Each modifies exactly one system | [#66](https://github.com/jaymedevroey/dry-run/issues/66) |
| M5.06 | DES | Heat: outcome-driven modifiers on later missions | 0.25 | Spec in GDD | [#67](https://github.com/jaymedevroey/dry-run/issues/67) |
| M5.07 | QA | Economy simulation: scripted 20-run progressions | 0.5 | No purchase in >80% of optimal paths | [#68](https://github.com/jaymedevroey/dry-run/issues/68) |

### M6 Vertical Slice

Planned · 12 d · exit: L1 at ship quality (art, audio, UI) at 60 fps on min spec; production approved

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M6.01 | ART | Art bible: references, palette, material and lighting keys, metrics | 0.5 | Signed off before asset work | [#69](https://github.com/jaymedevroey/dry-run/issues/69) |
| M6.02 | ART | Environment kit: modular architecture, props, trim sheets | 2 | Snaps to 0.1 m grid; LODs | [#70](https://github.com/jaymedevroey/dry-run/issues/70) |
| M6.03 | ART | L1 art pass: set dressing, materials, decals | 1.5 | No greybox material in shot | [#71](https://github.com/jaymedevroey/dry-run/issues/71) |
| M6.04 | ART | Lighting: night and day, APV, volumetrics, post stack | 1 | No light leaks; exposure keyed | [#72](https://github.com/jaymedevroey/dry-run/issues/72) |
| M6.05 | ART | Characters: guard and civilian, rig, locomotion blend tree | 1.5 | No foot slide at patrol speed | [#73](https://github.com/jaymedevroey/dry-run/issues/73) |
| M6.06 | ART | First-person arms and tool animation set | 1 | Every tool has in, loop, out | [#74](https://github.com/jaymedevroey/dry-run/issues/74) |
| M6.07 | AUD | Audio: mixer, surface footsteps, foley, alarm, ambience, barks | 1.5 | Noise events audible 1:1 | [#75](https://github.com/jaymedevroey/dry-run/issues/75) |
| M6.08 | UI | UI: style guide, HUD, plan board, hideout final | 1.5 | No IMGUI left | [#76](https://github.com/jaymedevroey/dry-run/issues/76) |
| M6.09 | ENG | VFX and feedback: detection indicators, interaction feedback | 0.5 | Readable without HUD text | [#77](https://github.com/jaymedevroey/dry-run/issues/77) |
| M6.10 | ENG | Performance pass to budget | 0.5 | 16.6 ms on min spec | [#78](https://github.com/jaymedevroey/dry-run/issues/78) |
| M6.11 | QA | Slice regression; capture footage | 0.5 | All suites green | [#79](https://github.com/jaymedevroey/dry-run/issues/79) |

### M7 L2 Private Bank

Planned · 8.25 d · exit: L2 solvable 3+ ways; regression green

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M7.01 | LD | Paper design: references, floor plans, security layers, beat chart | 0.5 | 3+ intended routes on paper | [#80](https://github.com/jaymedevroey/dry-run/issues/80) |
| M7.02 | LD | Blockout, metrics validation, NavMesh | 1 | Audit empty | [#81](https://github.com/jaymedevroey/dry-run/issues/81) |
| M7.03 | ENG | Motion sensors, lasers, time-lock vault, vents | 1.5 | Each wired to alarm and power | [#82](https://github.com/jaymedevroey/dry-run/issues/82) |
| M7.04 | AI | Security room operator on camera feeds | 0.5 | Blind while operator absent | [#83](https://github.com/jaymedevroey/dry-run/issues/83) |
| M7.05 | AI | Multi-guard coordination: radio check-ins | 0.75 | Missed check-in escalates | [#84](https://github.com/jaymedevroey/dry-run/issues/84) |
| M7.06 | LD | Encounter, loot and day-night pass | 1 | Solver finds 3+ routes | [#85](https://github.com/jaymedevroey/dry-run/issues/85) |
| M7.07 | ART | Art pass with slice kit plus bank set | 2 | Matches art bible | [#86](https://github.com/jaymedevroey/dry-run/issues/86) |
| M7.08 | AUD | Level audio pass | 0.5 | Zones and occlusion set | [#87](https://github.com/jaymedevroey/dry-run/issues/87) |
| M7.09 | QA | Solvability and regression | 0.5 | Green | [#88](https://github.com/jaymedevroey/dry-run/issues/88) |

### M8 L3 Auction House

Planned · 8 d · exit: Full run hideout to debrief on L3; regression green

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M8.01 | LD | Paper design: references, floor plans, event schedule, beat chart | 0.5 | 3+ intended routes on paper | [#89](https://github.com/jaymedevroey/dry-run/issues/89) |
| M8.02 | LD | Blockout, metrics validation, NavMesh | 1.25 | Audit empty | [#90](https://github.com/jaymedevroey/dry-run/issues/90) |
| M8.03 | ENG | Event schedule: timeline-driven guard and NPC states | 1 | Deterministic per seed | [#91](https://github.com/jaymedevroey/dry-run/issues/91) |
| M8.04 | DES | Multi-stage objective: primary lot plus optional | 0.5 | Partial completion pays out | [#92](https://github.com/jaymedevroey/dry-run/issues/92) |
| M8.05 | LD | Encounter, escape routes, day-night pass | 1.25 | Solver finds 3+ routes | [#93](https://github.com/jaymedevroey/dry-run/issues/93) |
| M8.06 | ART | Art pass with slice kit plus auction set | 2.5 | Matches art bible | [#94](https://github.com/jaymedevroey/dry-run/issues/94) |
| M8.07 | AUD | Level audio pass | 0.5 | Zones and occlusion set | [#95](https://github.com/jaymedevroey/dry-run/issues/95) |
| M8.08 | QA | Solvability and regression | 0.5 | Green | [#96](https://github.com/jaymedevroey/dry-run/issues/96) |

### M9 Alpha

Planned · 6.25 d · exit: Feature complete: every flow reachable from the front end; no placeholder UI

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M9.01 | UI | Front end: main menu, save slots, settings, input rebinding | 1.5 | Rebinds persist | [#97](https://github.com/jaymedevroey/dry-run/issues/97) |
| M9.02 | DES | FTUE: tutorialised L1 intro, contextual hints | 1 | First-time player finishes unaided | [#98](https://github.com/jaymedevroey/dry-run/issues/98) |
| M9.03 | ENG | Mission flow: hideout, recon, plan, heist, debrief for 3 levels | 0.75 | No dead ends | [#99](https://github.com/jaymedevroey/dry-run/issues/99) |
| M9.04 | DES | Debrief and scoring: ghost, time, take | 0.5 | Scores reproducible | [#100](https://github.com/jaymedevroey/dry-run/issues/100) |
| M9.05 | ENG | Replay variation: seeded patrol offsets, loot, safe, code positions | 0.75 | Same seed, same run | [#101](https://github.com/jaymedevroey/dry-run/issues/101) |
| M9.06 | DES | Difficulty presets | 0.25 | Tuning table in GDD | [#102](https://github.com/jaymedevroey/dry-run/issues/102) |
| M9.07 | ENG | Accessibility: subtitles, hold or toggle, FOV, colour-safe cues | 0.5 | Options persist | [#103](https://github.com/jaymedevroey/dry-run/issues/103) |
| M9.08 | OPS | Versioning, changelog, crash reporting | 0.5 | Crash produces a report | [#104](https://github.com/jaymedevroey/dry-run/issues/104) |
| M9.09 | QA | Full-playthrough regression; backlog triage | 0.5 | Zero S1 | [#105](https://github.com/jaymedevroey/dry-run/issues/105) |

### M10 Beta

Planned · 6 d · exit: Content complete: zero S1/S2; 60 fps on min spec; FTUE passes unaided

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M10.01 | QA | External playtests: 5 to 10 players, observation protocol, survey | 1 | Report per session | [#106](https://github.com/jaymedevroey/dry-run/issues/106) |
| M10.02 | QA | Bug triage and burn-down | 2 | Zero S1/S2 | [#107](https://github.com/jaymedevroey/dry-run/issues/107) |
| M10.03 | DES | Balance: detection curves, economy, crew | 1 | Sim and playtest agree | [#108](https://github.com/jaymedevroey/dry-run/issues/108) |
| M10.04 | ENG | Performance and memory: frame time, load time, leaks | 1 | Budget met on min spec | [#109](https://github.com/jaymedevroey/dry-run/issues/109) |
| M10.05 | ENG | String table, localisation-ready (EN shipped) | 0.5 | No hard-coded player text | [#110](https://github.com/jaymedevroey/dry-run/issues/110) |
| M10.06 | OPS | Release hardening: IL2CPP, stripping, logs | 0.5 | Release config build green | [#111](https://github.com/jaymedevroey/dry-run/issues/111) |

### M11 Release

Planned · 3 d · exit: Gold build live on the store; RC smoke passed on a clean machine

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M11.01 | OPS | Store presence: page, capsule art, screenshots | 0.5 | Store checklist complete | [#112](https://github.com/jaymedevroey/dry-run/issues/112) |
| M11.02 | ART | Trailer, 60 to 90 s | 1 | Gameplay capture only | [#113](https://github.com/jaymedevroey/dry-run/issues/113) |
| M11.03 | OPS | Compliance: AI disclosure, rating questionnaire, licences, credits | 0.5 | Asset licence audit clean | [#114](https://github.com/jaymedevroey/dry-run/issues/114) |
| M11.04 | OPS | Release candidate, gold build, upload | 0.5 | Depot matches tag | [#115](https://github.com/jaymedevroey/dry-run/issues/115) |
| M11.05 | QA | RC smoke on a clean machine | 0.25 | Install, play L1, quit | [#116](https://github.com/jaymedevroey/dry-run/issues/116) |
| M11.06 | OPS | Launch, feedback channel, day-one patch window | 0.25 | Patch pipeline rehearsed | [#117](https://github.com/jaymedevroey/dry-run/issues/117) |

## Core loop

![Core loop](docs/roadmap/loop.svg)

## Systems

![Systems](docs/roadmap/systems.svg)

## Definition of done

| Level | Done means |
| --- | --- |
| Feature | Acceptance criterion met; PlayMode test; no new warnings; merged by pull request with CI green |
| Level | Paper design, blockout audit empty, route solver 2+ (L1) or 3+ (L2, L3), encounter pass, art pass |
| Milestone | All features done; exit criterion met; tagged build released; gate signed off by Jayme |
| Bug severity | S1 crash or blocker, S2 major, S3 minor, S4 polish. Alpha: zero S1. Beta: zero S1 and S2 |

## Risk register

| Risk | Likelihood | Impact | Mitigation |
| --- | :---: | :---: | --- |
| Art quality bar vs. team size | H | H | Greenlight gate at M6 on one level before L2 and L3 |
| Systemic stealth is not fun | M | H | First Playable gate at M1 before any further system |
| AI reads as unfair | M | H | Single perception model; cone equals visible beam; telemetry on detections |
| Scope: 3 levels plus meta | M | M | Cut line: L3, then crew, then day recon NPCs |
| Planning UI cost | M | M | Greybox in M3, final only in M6 |
| Asset licences and AI disclosure | L | M | Licence audit per asset; credits file from M6 |
| Unity licence and CI | L | L | Local batch pipeline remains the fallback |

## Scope

| | |
| --- | --- |
| **In** | Stealth, locks and tools, recon, planning, escalation, economy, crew abilities, 3 levels |
| **Out** | Combat, takedowns, co-op, open world, procedural levels, controller support, localisation beyond EN |
| **Cut line** | L3 Auction House, then crew abilities, then daytime NPC routines |
<!-- plan:end -->

## Documents

| Document | Contents |
| --- | --- |
| [docs/GDD.md](docs/GDD.md) | Game design: verbs, systems, tuning tables, metrics |
| [docs/TDD.md](docs/TDD.md) | Technical design: architecture, AI, pipeline, budgets, test strategy |
| [docs/LEVEL_JEWELLER.md](docs/LEVEL_JEWELLER.md) | L1 references, layout, security layers |
| [CLAUDE.md](CLAUDE.md) | Working agreement and repository rules |
| [tasks/lessons.md](tasks/lessons.md) | Post-mortem rules |

## Build and run

| Task | Command (Unity `6000.4.8f1`, editor closed) |
| --- | --- |
| Play in editor | Menu **Dry Run > Play Jeweller** |
| Rebuild level | `Unity -batchmode -quit -projectPath . -executeMethod DryRun.EditorTools.JewellerBuilder.Build` |
| PlayMode tests | `Unity -batchmode -projectPath . -runTests -testPlatform PlayMode -testResults results.xml` |
| Snapshots | `Unity -batchmode -quit -projectPath . -executeMethod DryRun.EditorTools.LevelSnapshot.Capture` |
| Regenerate plan | `python Tools/roadmap/build.py` |

Input: WASD by physical key (ZQSD on AZERTY), mouse look, Shift sprint, Ctrl or C crouch, E interact, Esc release cursor.
