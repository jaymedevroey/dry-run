# Game Design Document

Living spec. Values tagged `draft` are implemented and covered by PlayMode tests but not yet tuned by play; `proposal` values are targets for the named milestone.

## 1. Overview

| | |
| --- | --- |
| Logline | Recon a building, author your own plan, execute it against a consistent simulation |
| Fantasy | The planner: you win in the preparation, you survive in the improvisation |
| References | Rob Run (tone), Teardown (plan authorship), Thief and Hitman (systemic stealth), Monaco (readable security) |
| Session | Recon 5-10 min, plan 5 min, heist 10-20 min |
| Non-goals | Combat, takedowns, co-op, open world, procedural levels |

## 2. Player verbs

| Verb | Input | Rule | Milestone |
| --- | --- | --- | --- |
| Move, sprint, crouch | WASD, Shift, Ctrl/C | Speed and noise by stance | M0 |
| Interact | E | Camera raycast, 2.5 m reach | M0 |
| Traverse | E on link | Ladder, hatch, window as authored links | M0 |
| Take | E | Adds value; later adds load | M1, M2 |
| Sabotage | E on fuse box | Grid off; AI repair task | M1 |
| Pick, force, drill, cut | Hold E with tool | Time and noise per tool per tier | M2 |
| Observe | Look, dwell | Entity enters intel on sustained LOS | M3 |
| Plan | Plan board | Entry, loadout, getaway, markers | M3 |
| Hide | Stance and volume | Breaks LOS, drops from search | M4 |
| Buy, hire | Hideout UI | Economy and crew | M5 |

## 3. Metrics

| Metric | Value | Metric | Value |
| --- | --- | --- | --- |
| Capsule | 1.8 x 0.3 m | Crouch capsule | 1.1 m |
| Eye height | 1.65 / 0.95 m | Step, slope | 0.3 m, 46 deg |
| Walk, sprint, crouch | 3.2 / 5.5 / 1.6 m/s | Interact reach | 2.5 m |
| Door clear opening | 1.1 x 2.1 m | Corridor min | 1.8 m |
| Storey height | 3.0 m clear | Wall thickness | 0.2 m |
| Stair pitch | 40 deg (ramp collider) | Full cover, crouched | >= 1.2 m |
| NavMesh agent | r 0.35, h 1.8 | Door leaf | Trigger when open |
| Cover check | Crouched chest 0.55 / eye 0.95 m | Cover per room | >= 2 pieces hiding >= 6 cells (0.4 m2) |

## 4. Perception (draft, M1)

| Parameter | Guard | Camera |
| --- | --- | --- |
| FOV, range | 90 deg, 11 m | 55 deg, 9 m |
| Sample points | Chest, head | Chest, head |
| Occlusion | LOS linecast, triggers ignored | Same |
| Time to detect | 0.4 s at <= 2 m, linear to 2.5 s at range | Same |
| Crouch modifier | x 1.6 time | Same |
| Decay | 0.5 /s | Same |
| Thresholds | 0.4 investigate, 1.0 alarm | 1.0 alarm |
| Motion | Agent heading; look-around at waypoints | Sine sweep, 9 s period |
| Tell | Torch cone equals view cone | Beam equals view cone; red on LOS |

## 5. Noise (draft, M1)

| Source | Radius | Cadence |
| --- | --- | --- |
| Walk | 3.5 m | Per 1.6 m stride |
| Sprint | 9 m | Per 1.6 m stride |
| Crouch | 0 | |
| Door (player) | 3 m | On use |
| Occluded path | x 0.6 radius | |
| Tools | See section 8 | Continuous while active |

## 6. Guard FSM (draft, M1)

| State | Enter | Behaviour | Exit |
| --- | --- | --- | --- |
| Patrol | Default, resume | Waypoint loop at 1.4 m/s, 3 s dwell | Stimulus |
| Investigate | Suspicion >= 0.4 with LOS, or noise | Move to stimulus at 2.2 m/s, 5 s search | Timeout |
| RestorePower | Grid off | Path to fuse box, 4 s repair | Grid on |
| Chase | Alarm phase | Pursue at 4.3 m/s, repath 0.25 s | Catch at 1.3 m with LOS |

Doors: agent opens on approach, waits for the leaf, closes after 1.6 m. Doors are excluded from the NavMesh bake.

## 7. Heist state (draft, M1)

| Phase | Enter | Rule | Exit |
| --- | --- | --- | --- |
| Stealth | Mission start | Watchers accumulate suspicion | Any watcher at 1.0 |
| Alarm | Detection | Police timer 45 s; guards chase | Extraction, catch, timer |
| Ended | Extraction, catch, timer | Win if take > 0 at extraction | Restart |

## 8. Locks and tools (proposal, M2)

| Tool | Slots | Tier 1 | Tier 2 | Tier 3 | Noise | Visible damage |
| --- | ---: | --- | --- | --- | --- | --- |
| Lock pick | 1 | 6 s | 14 s | n/a | 1 m | no |
| Crowbar | 2 | 2 s | 5 s | n/a | 12 m burst | yes |
| Key card | 0 | instant | instant | level-gated | 0 | no |
| Drill | 3 | n/a | n/a | 45 s (safe) | 10 m continuous | yes |
| Glass cutter | 1 | 8 s (glazing) | n/a | n/a | 2 m | yes: a hole in the pane |
| Safe code | 0 | n/a | n/a | instant | 0 | no |

Visible damage is an anomaly security notices on sight (section 6), whatever made it.

| Lock type | Opens with | Blocks |
| --- | --- | --- |
| Mechanical (keyLevel 0) | Tool from outside; by hand from inside (thumb turn, window handle), no time, no damage | Outside only |
| Card (keyLevel 1 or 2) | Card of that level or higher, or a tool | Both sides |
| Code (safe) | Code or drill | n/a |

Key cards: level 1 opens keyLevel 1 locks, level 2 opens keyLevel 1 and 2. A lock with keyLevel 0 never opens with a card. Safe: tier 3, drill or code; contents appear when it opens. L1 lock table: `docs/LEVEL_JEWELLER.md`.

Loadout budget: 4 slots. Encumbrance: speed x (1 - 0.12 per bag), stride noise + 1.5 m per bag.

## 9. Alert ladder (proposal, M4)

| State | Trigger | Response |
| --- | --- | --- |
| Unaware | | Patrol |
| Suspicious | Partial suspicion, noise, world-state change | Investigate |
| Search | Lost LOS after confirm | Sweep last known position and adjacent rooms |
| Alarm, silent | Panic button, sensor | Police timer, no cue |
| Alarm, loud | Confirmed detection | Lockdown, chase |
| Police 1-3 | Timer stages | Patrol car, units, perimeter |

## 10. Crew (proposal, M5)

| Role | Modifies | Effect | Cost |
| --- | --- | --- | --- |
| Driver | Extraction | Choice of getaway position, shorter exposure | Cut of take |
| Hacker | Cameras | Loop feeds for a fixed window, once | Cut of take |
| Lookout | Intel | Guard positions pinged on a timer | Cut of take |
| Inside man | Locks | One chosen door left unlocked | Flat fee |

## 11. Levels

| ID | Target | Size | Security | Status |
| --- | --- | --- | --- | --- |
| L1 | Jeweller | 140 m2 + part basement, 12 rooms, 4 entries | 1 guard, 3 cameras, fuse box, locks, safe | Blockout done, encounter audited, lock pass and route solver (`docs/LEVEL_JEWELLER.md`) |
| L2 | Private bank | 2 storeys | 2-3 guards, operator, sensors, time lock | Proposal |
| L3 | Auction house | Largest | Event schedule, multi-stage objective | Proposal |

L1 take: 3 x 12,000 (in the strong-room safe), 1 x 8,000 (strong room), 2 x 4,000 (stockroom), 1 x 1,500 (office). Total 53,500.

## 12. Open questions

| # | Question | Decide by |
| --- | --- | --- |
| 1 | Guards see through glazing? | M1 |
| 2 | Player light source (torch) and its visibility to AI | M1 |
| 3 | Silent failure (no HUD meter) on higher difficulty | M9 |
| 4 | L2 and L3 targets | M7, M8 |
| 5 | Fence rate, prices, cuts | M5 |
| 6 | Does a power cut affect guard perception (dark rooms, torch only)? | M2 |
| 7 | Strong-room loot sits in its camera arc: timing only, or power cut required? | M1 gate |
