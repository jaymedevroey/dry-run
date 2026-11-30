# Dry Run roadmap

Generated from `Tools/roadmap/plan.py` by `python Tools/roadmap/build.py`. Do not edit by hand.

![Status](roadmap/status.svg)

**Latest build:** [v0.4.1](https://github.com/jaymedevroey/dry-run/releases/tag/v0.4.1) M4 Escalation and Failure gate build, prepared run verified · [all releases](https://github.com/jaymedevroey/dry-run/releases)

**[Roadmap](#roadmap)** · **[Milestones](#milestones)** · **[Tickets](#tickets)** · **[Reference](#reference)** · **[GDD](GDD.md)** · **[TDD](TDD.md)** · **[README](../README.md)**

## Roadmap

Click a milestone.

<p><a href="#m0"><img src="roadmap/tile-M0.svg" width="25%" alt="M0 Tech Prototype"></a><a href="#m1"><img src="roadmap/tile-M1.svg" width="25%" alt="M1 First Playable"></a><a href="#m2"><img src="roadmap/tile-M2.svg" width="25%" alt="M2 Infiltration Toolkit"></a><a href="#m3"><img src="roadmap/tile-M3.svg" width="25%" alt="M3 Recon and Planning"></a></p>
<p><a href="#m4"><img src="roadmap/tile-M4.svg" width="25%" alt="M4 Escalation and Failure"></a><a href="#m6"><img src="roadmap/tile-M6.svg" width="25%" alt="M6 Vertical Slice"></a><a href="#m12"><img src="roadmap/tile-M12.svg" width="25%" alt="M12 Weapons and Force"></a><a href="#m5"><img src="roadmap/tile-M5.svg" width="25%" alt="M5 Meta Loop"></a></p>
<p><a href="#m7"><img src="roadmap/tile-M7.svg" width="25%" alt="M7 L2 Private Bank"></a><a href="#m8"><img src="roadmap/tile-M8.svg" width="25%" alt="M8 L3 Auction House"></a><a href="#m9"><img src="roadmap/tile-M9.svg" width="25%" alt="M9 Alpha"></a><a href="#m10"><img src="roadmap/tile-M10.svg" width="25%" alt="M10 Beta"></a></p>
<p><a href="#m11"><img src="roadmap/tile-M11.svg" width="25%" alt="M11 Release"></a></p>

Steer by id: `build M1`, `M2.03: <change>`, `gate M1: <findings>`. A milestone closes on a signed-off gate build.

## Milestones

<a name="m0"></a>
<details>
<summary><b>M0 Tech Prototype</b> · Done · 3.75 d · 7 features</summary>

**Exit:** 12/12 PlayMode green; every room reachable through all 4 entrances  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M0+Tech+Prototype%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M0+Tech+Prototype%22) · gate [#1](https://github.com/jaymedevroey/dry-run/issues/1)

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M0.01 | ENG | Project scaffold: Unity 6000.4 URP, asmdefs, Git LFS | 0.5 | Clean batch-mode import | [#13](https://github.com/jaymedevroey/dry-run/issues/13) |
| M0.02 | ENG | First-person controller: CharacterController, crouch, input abstraction | 0.5 | Speed, crouch-clearance, look-clamp tests | [#14](https://github.com/jaymedevroey/dry-run/issues/14) |
| M0.03 | ENG | Interaction: camera raycast interactor, IInteractable | 0.25 | Prompt and use through InputFrame | [#15](https://github.com/jaymedevroey/dry-run/issues/15) |
| M0.04 | ENG | Doors and traversal links: ladder, hatch, window | 0.5 | Both directions; no close on occupant | [#16](https://github.com/jaymedevroey/dry-run/issues/16) |
| M0.05 | LD | L1 Jeweller blockout: data-driven builder, NavMesh bake, layout audit | 1 | Audit empty; 12 rooms on mesh | [#17](https://github.com/jaymedevroey/dry-run/issues/17) |
| M0.06 | QA | PlayMode harness: input-driven bot, reachability suite | 0.75 | 4 entrance tours assert door state | [#18](https://github.com/jaymedevroey/dry-run/issues/18) |
| M0.07 | OPS | Batch commands: build level, run tests, capture snapshots | 0.25 | Headless, exit code 0 | [#19](https://github.com/jaymedevroey/dry-run/issues/19) |

</details>

<a name="m1"></a>
<details open>
<summary><b>M1 First Playable</b> · At gate · 4.25 d · 12 features · gate: First Playable</summary>

**Exit:** Core loop completable 2+ ways on L1; every failure attributable to player error  
**Note:** Gate deferred by Jayme on 25-11-2026; reviewed together with the M2 gate.  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M1+First+Playable%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M1+First+Playable%22) · gate [#2](https://github.com/jaymedevroey/dry-run/issues/2)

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

</details>

<a name="m2"></a>
<details>
<summary><b>M2 Infiltration Toolkit</b> · At gate · 5.5 d · 12 features</summary>

**Exit:** Every locked target solvable 2+ ways; no dominant tool  
**Note:** Gate build v0.2.0: 85 of 85 PlayMode, route solver clean, three solver routes played end to end. Open: M2.12 CI needs the Unity licence as repository secrets. Gate review pending.  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M2+Infiltration+Toolkit%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M2+Infiltration+Toolkit%22) · gate [#3](https://github.com/jaymedevroey/dry-run/issues/3)

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M2.01 | DES | Lock tiers and tool matrix: time, noise, slot cost per tool per tier | 0.25 | Table in GDD; no strictly dominated row | [#32](https://github.com/jaymedevroey/dry-run/issues/32) |
| M2.02 | ENG | Lock component: tier, state, keyed access | 0.5 | Blocks the player by lock type: mechanical from outside, card from both sides; guards carry keys | [#33](https://github.com/jaymedevroey/dry-run/issues/33) |
| M2.03 | ENG | Tools: lock pick, crowbar, drill, glass cutter as timed interactions | 1 | Each emits its noise profile | [#34](https://github.com/jaymedevroey/dry-run/issues/34) |
| M2.04 | ENG | Inventory and loadout: slot budget, equip, use input | 0.5 | Over-budget loadout rejected | [#35](https://github.com/jaymedevroey/dry-run/issues/35) |
| M2.05 | ENG | Carryables: loot bags, encumbrance to speed and noise | 0.5 | Speed curve matches GDD | [#36](https://github.com/jaymedevroey/dry-run/issues/36) |
| M2.06 | ENG | Keys and key cards: placed, carried by NPC, access levels | 0.25 | Card opens tier <= its level | [#37](https://github.com/jaymedevroey/dry-run/issues/37) |
| M2.07 | ENG | Safe: drill progress or code entry; code discoverable in level | 0.5 | Both paths open it | [#38](https://github.com/jaymedevroey/dry-run/issues/38) |
| M2.08 | AI | World-state awareness: open doors, missing items, forced locks | 0.5 | Triggers Investigate | [#39](https://github.com/jaymedevroey/dry-run/issues/39) |
| M2.09 | LD | L1 lock pass: tier per door, key placement, alternate routes | 0.25 | Solver finds 2+ routes per target | [#40](https://github.com/jaymedevroey/dry-run/issues/40) |
| M2.10 | UI | Interaction progress, loadout HUD | 0.25 | Cancelable; shows how far the tool is heard | [#41](https://github.com/jaymedevroey/dry-run/issues/41) |
| M2.11 | QA | Route solver: enumerates entry x tool sets against lock graph | 0.5 | CI fails on single-solution target | [#42](https://github.com/jaymedevroey/dry-run/issues/42) |
| M2.12 | OPS | CI: GameCI build and PlayMode tests on pull request | 0.5 | Red PR cannot merge | [#43](https://github.com/jaymedevroey/dry-run/issues/43) |

</details>

<a name="m3"></a>
<details>
<summary><b>M3 Recon and Planning</b> · At gate · 6.25 d · 10 features</summary>

**Exit:** Day intel matches night state; plan parameters drive the mission  
**Note:** Gate build v0.3.0: 181 of 181 PlayMode; one test plays day scouting, the plan board and the night start from the plan end to end. Not verified: the plan board under a real mouse, balance by play. Gate review pending.  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M3+Recon+and+Planning%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M3+Recon+and+Planning%22) · gate [#4](https://github.com/jaymedevroey/dry-run/issues/4)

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
| M3.10 | ENG | Day preparations carry into the night: unlatched hatch and window, read code | 0.5 | A lock unlatched by day is open at night unless checked at closing | [#127](https://github.com/jaymedevroey/dry-run/issues/127) |

</details>

<a name="m4"></a>
<details>
<summary><b>M4 Escalation and Failure</b> · At gate · 7.75 d · 16 features</summary>

**Exit:** Every alarm probe is escapable and what is in the bag gets out; no blind run takes over 25%; a prepared run takes it all  
**Note:** Gate build v0.4.1: 298 of 298 PlayMode. Measured live: best blind run 2.7% of the take (cap 25%); all five alarm probes get away; prepared route A played from the day visit to a clean getaway with the full take, guard, cameras, panel and police live (#148). Two rule changes from that run wait for sign-off (GDD 13.13 #16 and #17). Routes B and C not played live. Gate review pending.  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M4+Escalation+and+Failure%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M4+Escalation+and+Failure%22) · gate [#5](https://github.com/jaymedevroey/dry-run/issues/5)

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
| M4.10 | ENG | Perimeter alarm: door contacts and glass-break sensors on a panel; code or power cut disarms | 0.75 | Forcing an armed entry raises the alarm; a disarmed one does not | [#128](https://github.com/jaymedevroey/dry-run/issues/128) |
| M4.11 | LD | L1 security pass: armed entries, panel, smash-and-grab loot, sensor intel by day | 0.25 | No silent entry without a scouted fact | [#129](https://github.com/jaymedevroey/dry-run/issues/129) |
| M4.12 | QA | Blind-run suite: naive runs without intel on every affordable loadout | 0.5 | Best blind run under 25% of the take; prepared routes take it all | [#130](https://github.com/jaymedevroey/dry-run/issues/130) |
| M4.13 | QA | Route solver: approach classes (force, finesse, access, preparation, bypass) | 0.5 | 3+ classes per target; no quiet full take without scouted knowledge | [#131](https://github.com/jaymedevroey/dry-run/issues/131) |
| M4.14 | DES | Day theft: key cards taken by day, noticed at closing, heat | 0.25 | A missing card raises heat and changes the night | [#137](https://github.com/jaymedevroey/dry-run/issues/137) |
| M4.15 | AI | Guards and cameras see through glass | 0.25 | Seen through the shop window from the street | [#138](https://github.com/jaymedevroey/dry-run/issues/138) |
| M4.16 | QA | Prepared run, everything live: a bot using only scouted intel takes it all clean | 0.75 | One route from the day visit to a clean getaway with guard and cameras on | [#148](https://github.com/jaymedevroey/dry-run/issues/148) |

</details>

<a name="m6"></a>
<details>
<summary><b>M6 Vertical Slice</b> · In progress · 13.5 d · 13 features · gate: Greenlight</summary>

**Exit:** L1, the tutorial heist, at ship quality (art, audio, UI) at 60 fps on min spec; production approved  
**Note:** L1, the jeweller, is the tutorial level (Jayme, 26-11-2026). On feature/M6-slice: design and contract (art bible, UI style guide, tutorial design, GDD 14, TDD 8e, briefs; PR #150) and the shared hooks (PR #152). Wave 1 is merged: UI Toolkit screens (PR #155), procedural materials (#156), lighting and post (#158), synthesised audio (#153), feedback (#154) and tutorial guidance (#157), with the lights re-keyed on the art materials (#159), a reproducible level rebuild (#160) and one integration fix (guidance log). The integration branch is green on the rebuilt level: 393 of 394 PlayMode, 0 failed, 1 explicit capture test skipped. Jayme said no to downloaded assets (26-11-2026): the game's own assets are made in Blender by script, in batches, each judged by a separate reviewer agent before he sees the pictures and the verdict; animation and audio assets later. Batch 01, the showroom fit-out (12 models), is approved and in the level (PR #161 merged, 399 of 400 PlayMode, gameplay unchanged). Batch 02, the doors, is approved and in the level (PR #163 merged, 406 of 407 PlayMode, 0 failed, 1 explicit skip, 27-11-2026); the front door becomes glazed (Jayme). Batch 08, tools and gear, is imported into Unity with a wear shader (PR #164 merged, 410 of 411 PlayMode, 0 failed, 1 explicit skip); the loot bag is rebuilt as batch 08b by cloth simulation, and the tools are visible in use (PR #165 merged, 417 of 418 PlayMode, 0 failed, 1 explicit skip: the drill on the safe, the cutter on the pane, the bag where loot is taken). Batch 05 (safe and loot) is built and in review; batch 04 (security and fittings) and batch 06 (architecture with the glazed front door) are being built. Script-built firearms stayed blockouts after two rounds and a pistol from an AI-generated base mesh failed its review; Jayme decided (27-11-2026) that the weapons are made in Blender by script, copying the real weapons as closely as possible: a new method (scripted high poly, baked low poly) is being proven on the pistol before the other weapons follow. More batches follow for the rest of the building, vehicles and characters. Weapons with modifications (Jayme, 26-11-2026) are milestone M12; because the tutorial heist shows everything the player has, the slice shows M12's steps 1 to 5 on L1 (M6.13: weapons, blows, knock-outs, bodies and blood) and its gate waits for them. Performance (M6.10) waits until the models are in the level, then QA (M6.11). State 28-11: the batch 08 tools, the drill, cutter and bag at work (PR #164, #165) and the batch 08b loot bag (PR #166) are in the level; 419 of 420 PlayMode, 0 failed, 1 explicit skip. In review or rework: safe and loot (batch 05), security and fittings (04), architecture with the glazed front door (06), the pistol that proves the firearms method. In flight: tools held in first person. Order corrected on 28-11 (Jayme): the first-person arms come before anything else that is held. The arms batch (gloved hands, skeleton, a grip per tool) is in flight; the held tools merge without hands and get the arms bound next; no further firearm is built until the arms exist, so every weapon is fitted and judged in the hand. 28-11, later: the held tools are in the level without hands (PR #167; 427 of 429 PlayMode, 0 failed, 2 explicit skips). Art approved and waiting for or in their import: security and fittings (batch 04), safe and loot (05), architecture with fascia and basement window (06). 29-11: batches 04 and 05 and the bake chain fix are on the slice (443 PlayMode, 0 failed, 2 explicit skips). Focus since 29-11 (Jayme): the player only, the first-person arms and their poses; every other package is paused. The arms are a viewmodel judged in the first-person frame at the held view's 55 degrees: a hand-shape library (relaxed, power, hook, pen, cup, flat, press), a reworked hand model with a darker glove, rests that read, and work poses built in camera space with the tool's working end on a screen target the game aims the world at. Arms round 3 is being finished (crowbar and lock pick work pass; drill and cutter in work); the arms are in the game on round 2 as a stand-in (PR #172, open, not merged) and the game side is being moved to the camera-space work poses. The moving clips follow on approved poses. 29-11 and 30-11 (Jayme): the old jeweller level is dropped as the tutorial map; the tutorial level is rebuilt as the whole block around the jeweller, exactly as the concept image (docs/reference/tutorial-surroundings), with surroundings closed off by natural barriers (canal, railway viaduct, roadworks). Its plan is docs/level/L1_block.json and docs/LEVEL_L1.md; a walkable grey-box stands in L1.unity (feature/M6-L1-greybox, not merged into the slice). 30-11: every zone of the block is built in Blender by script, one agent per zone (kit, quay and canal, streets, roadworks, street furniture, vehicles, both far banks, backdrop town with church and railway, jeweller exterior with window display, cafe and lock-up shop, terrace row, yard with fire escape, cottages, viaduct, a tree and plant library), assembled in one scene, and imported into Unity (feature/M6-L1-art-import: 590 instances, 793 trees, 30 baked tileable texture sets, wet ground with puddles, reflection probes, an overcast day and a night lighting state; 458 PlayMode on a fresh worktree, 417 passed, 39 failed as on its baseline before the import, 2 skipped). Not merged into the slice yet. Open: the security hook-up of the new level (smashed glass, the two-leaf front door, the shutter), the playable jeweller interior, a second round on the weakest zones, performance. The arms and every other package stay parked meanwhile.  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M6+Vertical+Slice%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M6+Vertical+Slice%22) · gate [#7](https://github.com/jaymedevroey/dry-run/issues/7)

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M6.01 | ART | Art bible: references, palette, material and lighting keys, metrics | 0.5 | Signed off before asset work | [#69](https://github.com/jaymedevroey/dry-run/issues/69) |
| M6.02 | ART | Environment kit: modular architecture, props, trim sheets | 2 | Snaps to 0.1 m grid; LODs | [#70](https://github.com/jaymedevroey/dry-run/issues/70) |
| M6.03 | ART | L1 art pass: set dressing, materials, decals | 1.5 | No greybox material in shot | [#71](https://github.com/jaymedevroey/dry-run/issues/71) |
| M6.04 | ART | Lighting: night and day, APV, volumetrics, post stack | 1 | No light leaks; exposure keyed | [#72](https://github.com/jaymedevroey/dry-run/issues/72) |
| M6.05 | ART | Characters: guard and civilian, rig, locomotion blend tree | 1.5 | No foot slide at patrol speed | [#73](https://github.com/jaymedevroey/dry-run/issues/73) |
| M6.06 | ART | First-person arms and tool animation set | 1 | Gloved hands grip every tool; every tool has in, loop, out | [#74](https://github.com/jaymedevroey/dry-run/issues/74) |
| M6.07 | AUD | Audio: mixer, surface footsteps, foley, alarm, ambience, barks | 1.5 | Noise events audible 1:1 | [#75](https://github.com/jaymedevroey/dry-run/issues/75) |
| M6.08 | UI | UI: style guide, HUD, plan board, day and end screens final | 1.5 | No IMGUI left | [#76](https://github.com/jaymedevroey/dry-run/issues/76) |
| M6.09 | ENG | VFX and feedback: detection indicators, interaction feedback | 0.5 | Readable without HUD text | [#77](https://github.com/jaymedevroey/dry-run/issues/77) |
| M6.10 | ENG | Performance pass to budget | 0.5 | 16.6 ms on min spec | [#78](https://github.com/jaymedevroey/dry-run/issues/78) |
| M6.11 | QA | Slice regression; capture footage | 0.5 | All suites green | [#79](https://github.com/jaymedevroey/dry-run/issues/79) |
| M6.12 | DES | L1 as the tutorial heist: guided first visit, plan and night | 0.75 | A first-time player completes the loop on L1 without outside help | [#146](https://github.com/jaymedevroey/dry-run/issues/146) |
| M6.13 | DES | Weapons in the tutorial heist: every weapon and modification on L1 with its own model, carried, fired and judged; blows, knock-outs, bodies and blood | 0.75 | Every M12 catalogue item buyable, fitted, drawn and fired on L1; the guard can be knocked out, carried and hidden; tutorial T1 unchanged |  |

</details>

<a name="m12"></a>
<details>
<summary><b>M12 Weapons and Force</b> · Next · 28.25 d · 22 features</summary>

**Exit:** GDD 15.17 gates W1 to W17 pass with everything live: an unplanned armed, knock-out or hostage run takes at most 25% and ends worse than the quiet plan; a planned armed robbery or knock-out works and costs heat and 40% of the take; one shot at night and one missed check change the response as designed  
**Note:** Decided by Jayme on 26-11-2026: weapons with modifications, the whole system; on his answers the same day also hostages, blows and knock-outs, blood, and guards on a check net. Nine weapons and 25 modifications share the 4 loadout slots with the tools. A shot is heard across the street and brings armed police in 45 s; a seen weapon makes the guard run and call it in; staff press hold-up buttons; police never shoot an unarmed player, nor through a bystander, which is what makes a hostage a shield. A knock-out works only from behind on someone unaware, lasts 30 to 120 s by what you hit with, and is found: a person lying is seen at once, and the guard's lone-worker device is checked every 2 minutes, so a missed check raises the alarm. Hostages buy time, never a way out: the police contain, negotiate and close the roads. Blood is a physical consequence and evidence. Armed guards exist from L2 (the cash-in-transit crew), not in L1. Every violent or armed act costs heat and 40% of the take; a death fails the night. Design on feature/M7-weapons-design (PR #162): GDD 15, TDD 8f, nine briefs, seven art batches. Playable in steps: 1 carry and fire, 2 people react and the checks, 3 armed police, 4 HUD, bench, viewmodel, 5 blows, knock-outs, bodies and blood (the slice shows 1 to 5), 6 hostages, 7 the day robbery, 8 tutorial lines and the pillar gates. Waits for the characters and animation Jayme placed later: takedown and fall animations, carrying a body, a hostage walking in front, first-person arms (capsules moved by code until then).  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M12+Weapons+and+Force%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M12+Weapons+and+Force%22) · gate 

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M12.01 | DES | Weapons and force design: GDD 15, TDD 8f, briefs, art batches | 0.5 | Tone lines decided by Jayme; the rest built on unless he objects |  |
| M12.02 | ENG | Contract step: weapon, modification, wound, knock-out, incident, barricade and ledger types | 0.75 | Contract tests green; every existing test unchanged |  |
| M12.03 | ENG | Weapon handling: carry rule, draw, aim, fire, reload, modes, deterministic spread, modification stats | 1.5 | Every legal build fires and reloads at the GDD 15.2 times |  |
| M12.04 | ENG | Ballistics: hitscan, penetration by surface, laminated glass holes and sight, wounds, evidence | 1.25 | Every GDD 15.6 surface row holds on a test wall |  |
| M12.05 | AI | People under a gun: recognition, cover, command, flight, hold-up buttons, restraints and gag, less-lethal, a person lying seen at once, the pendant and the check net | 2.5 | Every cell of the GDD 15.8 role table and 15.8d; nothing changes without a weapon or a blow |  |
| M12.06 | AI | Armed police: incident class, stage table, contain, challenge, engage, entry team, surrender, no shot through a bystander | 2.5 | Never shoots an unarmed or surrendered player or through a bystander; answers a threat within 0.6 s |  |
| M12.07 | LD | L1 weapons pass: surfaces, hold-up buttons, lone-worker card, shop phone, cover points, day stock | 0.75 | Every collider classified; the night's fingerprint unchanged |  |
| M12.08 | DES | Daytime armed robbery: day approach, day run, staff under a gun, mask and identity | 1.5 | A day run plays from the plan board to a drive-off or an arrest |  |
| M12.09 | UI | Weapon HUD, modification bench, plan board armed approach and risk panel, prompts for blows, carrying and hostages | 1.5 | Every element of UI_STYLE_GUIDE 6.10 to 6.12, driven through scripted input |  |
| M12.10 | ENG | Procedural viewmodel, synthesised gunfire, wound feedback | 0.75 | Every weapon drawn and fired on its model; audible 1:1 |  |
| M12.11 | ART | Weapon art in Blender: weapons, modifications on real mount points, ammunition, evidence and the blood set, restraints, carry kit, police gear (batches W1 to W6) | 3.5 | Every model approved by the reviewer; modifications seat within 0.5 mm |  |
| M12.12 | ART | First-person arms and animation for weapons, blows, carrying and hostages (on the M6 arms; before weapon handling code) | 3 | Every weapon has draw, aim, fire, reload, holster; every blow, carry and hold has its set |  |
| M12.13 | DES | Tutorial: weapon, knock-out and hostage lines in the L1 guidance | 0.5 | Tutorial T9 to T12 green; T1 unchanged |  |
| M12.14 | QA | Pillar gates: blind armed runs, unplanned day robbery, one shot at night, rules of engagement | 1 | GDD 15.17 W1, W2 and W5 to W10 pass, measured live |  |
| M12.15 | QA | Planned runs played end to end: the day robbery, the restrained guard, the planned knock-out | 1 | W3, W4 and W14 possible, with heat gained and the take paid at 0.6 |  |
| M12.16 | DES | Economy hooks before M5: weapon prices in the plan budget, hot weapons, armed payout | 0.25 | The plan budget buys builds; an armed take pays 0.6 |  |
| M12.17 | AI | Melee and knock-outs: blows, the unaware test, the waking clock, injuries and death by blows | 1.25 | Every GDD 15.8b row; never a knock-out face to face |  |
| M12.18 | AI | Hostages: take, hold, secure, release; the shield by the line-of-fire rule; barricade, negotiator, roadblocks | 1.75 | Every GDD 15.8a row; harm ends the waiting within 10 s |  |
| M12.19 | ENG | Bodies: lift, carry, put down and hide a person; found on sight or by a check | 0.75 | Hidden only by the 13.7 rule; the entry team finds every one |  |
| M12.20 | ENG | Blood: spatter, pools, trails, smears, footprints, the bloodied player, DNA | 0.75 | Every GDD 15.8c row noticed at its distance |  |
| M12.21 | DES | Armed guards as a level property: none in L1, cash-in-transit crew in L2, close protection in L3 | 0.25 | GDD 15.9a; the engage code shared with the police |  |
| M12.22 | QA | Hostage, knock-out and check gates | 0.75 | GDD 15.17 W11 to W13 and W15 to W17 pass, measured live |  |

</details>

<a name="m5"></a>
<details>
<summary><b>M5 Meta Loop</b> · Planned · 5.25 d · 8 features</summary>

**Exit:** 20-run economy sim shows no dominant purchase; save and load round-trip  
**Note:** Moved behind M6 on 26-11-2026: the slice comes first, so the hub, shop and crew screens are built in the slice style. After M12: the shop sells weapons and modifications, the stash keeps them, the bench moves to the hideout, the fence pays less for armed goods (GDD 15.12).  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M5+Meta+Loop%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M5+Meta+Loop%22) · gate [#6](https://github.com/jaymedevroey/dry-run/issues/6)

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M5.01 | DES | Economy model: loot values, fence rate, prices, crew cuts | 0.5 | Tuning table in GDD | [#62](https://github.com/jaymedevroey/dry-run/issues/62) |
| M5.02 | ENG | Persistence: versioned JSON profile, save and load | 0.5 | Round-trip equality; migration test | [#63](https://github.com/jaymedevroey/dry-run/issues/63) |
| M5.03 | UI | Hideout hub: mission select, shop, crew, stash (UI Toolkit, slice style) | 1.5 | Controller-free mouse flow | [#64](https://github.com/jaymedevroey/dry-run/issues/64) |
| M5.04 | ENG | Shop and unlocks: tools, bought intel | 0.5 | Purchases persist | [#65](https://github.com/jaymedevroey/dry-run/issues/65) |
| M5.05 | ENG | Crew abilities: Driver, Hacker, Lookout, Inside Man | 1 | Each modifies exactly one system | [#66](https://github.com/jaymedevroey/dry-run/issues/66) |
| M5.06 | DES | Heat: outcome-driven modifiers on later missions | 0.25 | Spec in GDD | [#67](https://github.com/jaymedevroey/dry-run/issues/67) |
| M5.07 | QA | Economy simulation: scripted 20-run progressions | 0.5 | No purchase in >80% of optimal paths | [#68](https://github.com/jaymedevroey/dry-run/issues/68) |
| M5.08 | ENG | Weapons in the meta loop: dealer shop, stash and bench in the hideout, hot weapons, fence on armed and killing goods | 0.5 | A bought build persists; the dealer refuses a hot weapon; an armed take fences at 0.6 of the rate |  |

</details>

<a name="m7"></a>
<details>
<summary><b>M7 L2 Private Bank</b> · Planned · 9 d · 10 features</summary>

**Exit:** L2 solvable 3+ ways; regression green  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M7+L2+Private+Bank%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M7+L2+Private+Bank%22) · gate [#8](https://github.com/jaymedevroey/dry-run/issues/8)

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
| M7.10 | AI | Armed cash-in-transit crew in the delivery window (GDD 15.9a), on the M12 check net and engage code | 0.75 | Fires only when threatened; never at a fleeing player |  |

</details>

<a name="m8"></a>
<details>
<summary><b>M8 L3 Auction House</b> · Planned · 8.5 d · 9 features</summary>

**Exit:** Full run hideout to debrief on L3; regression green  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M8+L3+Auction+House%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M8+L3+Auction+House%22) · gate [#9](https://github.com/jaymedevroey/dry-run/issues/9)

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
| M8.09 | AI | Armed close protection for the top lot (GDD 15.9a) | 0.5 | Stays with the lot; fires only when threatened |  |

</details>

<a name="m9"></a>
<details>
<summary><b>M9 Alpha</b> · Planned · 6.25 d · 9 features · gate: Alpha</summary>

**Exit:** Feature complete: every flow reachable from the front end; no placeholder UI  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M9+Alpha%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M9+Alpha%22) · gate [#10](https://github.com/jaymedevroey/dry-run/issues/10)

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

</details>

<a name="m10"></a>
<details>
<summary><b>M10 Beta</b> · Planned · 6 d · 6 features · gate: Beta</summary>

**Exit:** Content complete: zero S1/S2; 60 fps on min spec; FTUE passes unaided  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M10+Beta%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M10+Beta%22) · gate [#11](https://github.com/jaymedevroey/dry-run/issues/11)

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M10.01 | QA | External playtests: 5 to 10 players, observation protocol, survey | 1 | Report per session | [#106](https://github.com/jaymedevroey/dry-run/issues/106) |
| M10.02 | QA | Bug triage and burn-down | 2 | Zero S1/S2 | [#107](https://github.com/jaymedevroey/dry-run/issues/107) |
| M10.03 | DES | Balance: detection curves, economy, crew | 1 | Sim and playtest agree | [#108](https://github.com/jaymedevroey/dry-run/issues/108) |
| M10.04 | ENG | Performance and memory: frame time, load time, leaks | 1 | Budget met on min spec | [#109](https://github.com/jaymedevroey/dry-run/issues/109) |
| M10.05 | ENG | String table, localisation-ready (EN shipped) | 0.5 | No hard-coded player text | [#110](https://github.com/jaymedevroey/dry-run/issues/110) |
| M10.06 | OPS | Release hardening: IL2CPP, stripping, logs | 0.5 | Release config build green | [#111](https://github.com/jaymedevroey/dry-run/issues/111) |

</details>

<a name="m11"></a>
<details>
<summary><b>M11 Release</b> · Planned · 3 d · 6 features · gate: Gold</summary>

**Exit:** Gold build live on the store; RC smoke passed on a clean machine  
**Tickets:** [open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+milestone%3A%22M11+Release%22) · [all](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+milestone%3A%22M11+Release%22) · gate [#12](https://github.com/jaymedevroey/dry-run/issues/12)

| ID | Disc | Feature | Days | Acceptance | Ticket |
| --- | --- | --- | ---: | --- | --- |
| M11.01 | OPS | Store presence: page, capsule art, screenshots | 0.5 | Store checklist complete | [#112](https://github.com/jaymedevroey/dry-run/issues/112) |
| M11.02 | ART | Trailer, 60 to 90 s | 1 | Gameplay capture only | [#113](https://github.com/jaymedevroey/dry-run/issues/113) |
| M11.03 | OPS | Compliance: AI disclosure, rating questionnaire, licences, credits | 0.5 | Asset licence audit clean | [#114](https://github.com/jaymedevroey/dry-run/issues/114) |
| M11.04 | OPS | Release candidate, gold build, upload | 0.5 | Depot matches tag | [#115](https://github.com/jaymedevroey/dry-run/issues/115) |
| M11.05 | QA | RC smoke on a clean machine | 0.25 | Install, play L1, quit | [#116](https://github.com/jaymedevroey/dry-run/issues/116) |
| M11.06 | OPS | Launch, feedback channel, day-one patch window | 0.25 | Patch pipeline rehearsed | [#117](https://github.com/jaymedevroey/dry-run/issues/117) |

</details>

## Tickets

| View | Filter |
| --- | --- |
| State | [Open](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen) · [Closed](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aclosed) · [Gates](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+label%3Agate) |
| Discipline | [Design](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3ADES) · [Engineering](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3AENG) · [AI](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3AAI) · [Level design](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3ALD) · [Art](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3AART) · [Audio](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3AAUD) · [UI](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3AUI) · [QA](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3AQA) · [Build and release](https://github.com/jaymedevroey/dry-run/issues?q=is%3Aissue+is%3Aopen+label%3AOPS) |
| Milestones | [Progress per milestone](https://github.com/jaymedevroey/dry-run/milestones) |

## Reference

<details>
<summary><b>Pillars and scope</b></summary>

| Pillar | Rule |
| --- | --- |
| **Your plan, not ours** | No scripted solutions. A plan is valid if the simulation allows it. |
| **Information is the resource** | You only know what you observed or paid for. |
| **Failure is a state, not a screen** | A blown plan escalates; it does not reset. |
| **Many ways in, like the real thing** | Every obstacle yields to several kinds of approach: force, finesse, access, timing, preparation. |
| **Unprepared means outmatched** | Without scouting and a plan the building wins; a blind run gets a fraction of the take at best. |

| Scope | |
| --- | --- |
| **In** | Stealth, locks and tools, recon, planning, escalation, weapons, blows, knock-outs and hostages with consequences, economy, crew abilities, 3 levels |
| **Out** | Combat as the goal, co-op, open world, procedural levels, controller support, localisation beyond EN |
| **Cut line** | L3 Auction House, then crew abilities, then daytime NPC routines |

| Genre | Camera | Players | Engine | Platform | Scope | Release |
| --- | --- | --- | --- | --- | --- | --- |
| Systemic stealth heist | First person | 1 | Unity 6000.4 URP | Windows x64 | 3 levels: the jeweller as tutorial, a bank, an auction house; meta loop | Free demo, itch.io or Steam |

</details>

<details>
<summary><b>Effort by discipline</b></summary>

![Effort by discipline](roadmap/effort.svg)

</details>

<details>
<summary><b>Core loop</b></summary>

![Core loop](roadmap/loop.svg)

</details>

<details>
<summary><b>Systems and dependencies</b></summary>

| Player | World | Ai | Mission | Meta |
| --- | --- | --- | --- | --- |
| Locomotion, crouch `M0` | Doors, traversal links `M0` | Perception, hearing `M1` | Heist state, objectives `M1` | Economy `M5` |
| Noise emission `M1` | Power grid `M1` | Guard FSM `M1` | Day and night states `M3` | Persistence `M5` |
| Inventory, loadout `M2` | Locks, keys `M2` | World-state awareness `M2` | Intel model `M3` | Shop, unlocks `M5` |
| Carryables, encumbrance `M2` | Safe, vault `M2` | Civilians, staff `M3` | Plan board `M3` | Crew abilities `M5` |
| Hiding, LOS break `M4` | Lockdown `M4` | Search, police `M4` | Alert ladder `M4` | Scoring, seeds `M9` |
| Weapons, ballistics `M12` | Sensors, vents `M7` | Operator, radio `M7` | Event schedule `M8` | Front end, FTUE `M9` |
|  |  | Compliance, armed police `M12` |  |  |

| From | To | Contract |
| --- | --- | --- |
| Noise | AI | Emitters publish events; hearing attenuates by occlusion |
| Perception | Alert | Suspicion accumulator drives the alert ladder |
| Power | Security | Cameras, sensors and maglocks read the grid |
| Tools | Locks | Time and noise per tool per tier |
| Intel | Plan | Plan board renders observed entities only |
| Alert | Police | Staged response on timers |
| Crew | Systems | One system modifier each, paid by cut |
| Load | Player | Encumbrance scales speed and noise |
| Weapons | Alert | A shot is heard level-wide and reported; a recognised weapon makes the incident armed |

</details>

<details>
<summary><b>Definition of done</b></summary>

| Level | Done means |
| --- | --- |
| Feature | Acceptance criterion met; PlayMode test; no new warnings; merged by pull request with CI green |
| Level | Paper design, blockout audit empty, route solver 2+ (L1) or 3+ (L2, L3), encounter pass, art pass |
| Milestone | All features done; exit criterion met; tagged build released; gate signed off by Jayme |
| Bug severity | S1 crash or blocker, S2 major, S3 minor, S4 polish. Alpha: zero S1. Beta: zero S1 and S2 |

</details>

<details>
<summary><b>Risk register</b></summary>

| Risk | Likelihood | Impact | Mitigation |
| --- | :---: | :---: | --- |
| Art quality bar vs. team size | H | H | Greenlight gate at M6 on one level before L2 and L3 |
| Systemic stealth is not fun | M | H | First Playable gate at M1 before any further system |
| AI reads as unfair | M | H | Single perception model; cone equals visible beam; telemetry on detections |
| Scope: 3 levels plus meta | M | M | Cut line: L3, then crew, then day recon NPCs |
| Planning UI cost | M | M | Greybox in M3, final only in M6 |
| Asset licences and AI disclosure | L | M | Licence audit per asset; credits file from M6 |
| Unity licence and CI | L | L | Local batch pipeline remains the fallback |
| Weapons, knock-outs or hostages become the easy way round planning | M | H | Pillar gates in M12: blind armed and knock-out runs capped at 25%, a hostage never a way out, guards seen lying and checked every 2 minutes, violent take paid at 0.6 |
| Combat AI and animation cost | H | M | Playable in eight steps; animation and characters parked; capsules and viewmodel moved by code until then |

</details>
