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
| Hide | Crouch or stand in a hiding spot | Concealed from everyone not checking that spot (13.7) | M4 |
| Smash | Hold E with crowbar on a shop window | Opens the pane for reach; glass-break alarm (13.3) | M4 |
| Disarm | E at the keypad, code known | Unsets the alarm panel (13.3) | M4 |
| Release | E on a break-glass | Frees a maglocked door from its egress side (13.4) | M4 |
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
| Thresholds | 0.4 investigate, 1.0 loud alarm (M4: 13.6) | 1.0 alarm; silent from M4 (13.2) |
| Glass | Sees through it from M4 (M4.15) | Same |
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

## 6. Guard FSM (draft, M1; replaced by 13.6 in M4)

| State | Enter | Behaviour | Exit |
| --- | --- | --- | --- |
| Patrol | Default, resume | Waypoint loop at 1.4 m/s, 3 s dwell | Stimulus |
| Investigate | Suspicion >= 0.4 with LOS, or noise | Move to stimulus at 2.2 m/s, 5 s search | Timeout |
| RestorePower | Grid off | Path to fuse box, 4 s repair | Grid on |
| Chase | Alarm phase | Pursue at 4.3 m/s, repath 0.25 s | Catch at 1.3 m with LOS |

Doors: agent opens on approach, waits for the leaf, closes after 1.6 m. Doors are excluded from the NavMesh bake.

## 7. Heist state (M1, revised for M4)

| Phase | Enter | Rule | Exit |
| --- | --- | --- | --- |
| Stealth | Mission start | Watchers accumulate suspicion; the alert ladder below Alarm (13.1) | Any alarm, silent or loud |
| Alarm | First alarm signal | Police stages at 60, 150, 240 s (13.5); no timer ends the run | Drive off, arrest |
| Ended | Drive off or arrest | Outcome and heat by 13.8: any take is a win, arrest the only failure | Retry (keeps heat), plan board |

M1 to M3 had a 45 s police timer whose expiry failed the run; M4 removes it.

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

## 9. Alert ladder

Designed in M4.01: section 13.1.

## 10. Crew (proposal, M5)

| Role | Modifies | Effect | Cost |
| --- | --- | --- | --- |
| Driver | Extraction | Choice of getaway position, shorter exposure | Cut of take |
| Hacker | Cameras | Loop feeds for a fixed window, once | Cut of take |
| Lookout | Intel | Guard positions pinged on a timer | Cut of take |
| Inside man | Locks | One chosen door left unlocked | Flat fee |

## 11. Levels

L1, the jeweller, is the tutorial level (Jayme, 26-11-2026): small on purpose. M6 ships it at slice quality with the
guided first heist (#146). L2 and L3 are the full-size levels.

| ID | Target | Size | Security | Status |
| --- | --- | --- | --- | --- |
| L1 | Jeweller | 140 m2 + part basement, 12 rooms, 4 entries | 1 guard, 3 cameras, fuse box, locks, safe | Blockout done, encounter audited, lock pass and route solver (`docs/LEVEL_JEWELLER.md`) |
| L2 | Private bank | 2 storeys | 2-3 guards, operator, sensors, time lock | Proposal |
| L3 | Auction house | Largest | Event schedule, multi-stage objective | Proposal |

L1 take: 3 x 12,000 (in the strong-room safe), 1 x 8,000 (strong room), 2 x 4,000 (stockroom), 1 x 1,500 (office). Total 53,500.
From M4.11 plus 1 x 1,500 (display watch in the east shop window): total 55,000.

## 12. Open questions

| # | Question | Decide by |
| --- | --- | --- |
| 1 | Guards see through glazing? Decided: yes, guards, cameras and police (M4.15, 13.6) | M4 |
| 2 | Player light source (torch) and its visibility to AI | M1 |
| 3 | Silent failure (no HUD meter) on higher difficulty | M9 |
| 4 | L2 and L3 targets | M7, M8 |
| 5 | Fence rate, prices, cuts | M5 |
| 6 | Does a power cut affect guard perception (dark rooms, torch only)? | M2 |
| 7 | Strong-room loot sits in its camera arc: timing only, or power cut required? | M1 gate |

## 12. Recon and planning (M3)

Loop: day visit, plan board, night run. Retry returns to the night with the same plan; the board can send you back to scout.

| Phase | Building | Player | Ends when |
| --- | --- | --- | --- |
| Day | Open: front door unlocked, lights on, staff at their posts, customers, cameras live, day guard at the door | Customer: no tools, nothing to carry out | He leaves by the street, or is thrown out |
| Planning | Not simulated | Plan board | He starts the heist or goes back to scout |
| Night | Closed: M2 lock table, night guard on patrol | Spawns at the planned entry with the planned loadout | Heist outcome |

| Zone | Rooms (L1) | Seen there by staff, the day guard or a camera |
| --- | --- | --- |
| Public | Street, side passage, alley, showroom, consultation | Nothing |
| Staff | Corridor, staff room, office, workshop, stairwell, basement, roof | First time: a warning and 10 s to get back to a public zone. Too slow, or seen again later: thrown out |
| Secure | Stockroom, strong room | Thrown out at once |

Thrown out: the visit ends, intel gathered so far is kept, heat +1 (its night cost: 13.8). Customers never report.
Doors keep their locks by day except the front door, so staff zones are reached by tailgating staff through a door or
by an unlocked side (the back door and roof hatch open by hand from inside only).

| Intel | Learned by | What the board then shows |
| --- | --- | --- |
| Room | Standing in it, or seeing its centre | Its outline |
| Door, entry | Seeing it; lock tier and card level from 2.5 m | Position; lock facts once read |
| Camera | Seeing it | Position and the two ends of its sweep |
| Night guard | Reading the rota on the staff room board | His patrol route |
| Loot, safe, key card, fuse box | Seeing it | Position; value for loot |
| Getaway spot | Seeing it | Position and price |
| Safe code note | Reading it from 2.5 m (the office is a staff zone) | The code is known at night: the safe opens without the note |

A subject counts as seen after 0.6 s unbroken in view (60 degree cone, clear line, within its range). Nothing unobserved
is drawn or selectable. What the day shows is what the night has: same cameras, locks, loot and route (M3.09).

The player scouting sees through glass (shop windows, the basement pane). From M4 guards, cameras and police do too.

| Day preparation | Rule |
| --- | --- |
| Unlatch | A mechanical lock opened by hand from inside by day stays open at night, unless staff check it at closing |
| Checked at closing | Doors (front, back). Not checked: the roof hatch, the basement window. From heat 1 every opening is checked (13.8) |
| Alarm at closing | An opening left unlatched is ajar when the panel is set: its zone is omitted for the night (13.3) |
| Safe code | Read by day, known at night |
| Taking things | Key cards only, from M4 (13.9). Loot and tools stay untouched by day |

| Timing and reach | Value |
| --- | --- |
| Customer stroll, staff and day guard walk | 1.0 m/s, 1.4 m/s |
| Staff and day guard sight | 100 degree cone, 9 m |
| Intel range | Room 15, door and entry 12, camera 12, guard 15, loot 8, safe 10, key card 6, fuse box 8, getaway spot 30 m; lock facts and notes 2.5 m |
| Visit outcome on screen, "Learned" line | 4 s, 3 s |

| Plan | Rule |
| --- | --- |
| Entry | One known entry; the night run starts outside it |
| Getaway | One known spot; the van waits there. Closer or better hidden costs more |
| Loadout | 4 slots (section 8) |
| Route | Free drawing on the board; a note to self, not enforced |
| Budget | 4,000: lock pick 400, crowbar 300, glass cutter 600, drill 2,200, plus the getaway spot (L1: street 0, side street 800, alley 1,500) |

## 13. Escalation and failure (M4)

Proposal for M4, designed in M4.01, M4.07 and M4.14 (tickets #53, #59, #137). Numbers live in `EscalationRules`
(`Scripts/Heist/Escalation.cs`); change them there and here together. Supersedes the M1 police timer (section 7),
the M1 guard table (section 6) and the alert sketch (section 9). Design rule: every choice follows what a real
jeweller, guard, alarm installer and police force do (lesson 17); the ones that needed a judgement are in 13.13.

### 13.1 Alert ladder

One building-level value, `HeistState.Alert`, the highest of what the guards and the alarm say. Below Alarm it follows
the guards and falls back when they do; from Alarm on it only rises (police are not recalled). Lockdown is a flag
(`LockdownEngaged`) as well as a rung, so a silent alarm can go Alarm to Police 1 without it.

| Level | Means | Player can tell |
| --- | --- | --- |
| Unaware | Every guard on patrol or a task, no alarm | Patrol pace, torch sweep |
| Suspicious | A guard investigates a stimulus | He walks off his route to a point |
| Search | A guard searches: evidence found, contact lost or an alarm zone reached | Room-by-room sweep, faster walk |
| Alarm | An alarm signal reached the alarm receiving centre (ARC); the police clock runs | Loud: siren. Silent: nothing |
| Lockdown | A loud alarm with power: maglocks hold, grilles drop | Siren, doors that will not open |
| Police 1 | First patrol car on scene | Blue light through the shop windows |
| Police 2 | Perimeter: every exit in an officer's view | Officers at the exits |
| Police 3 | Entry team inside, sweeping room by room | Torches inside |

| From | To | Trigger |
| --- | --- | --- |
| Unaware | Suspicious | A guard enters Investigate (13.6) |
| Suspicious | Unaware | No guard investigates or searches any more |
| Unaware, Suspicious | Search | A guard enters Search or Respond |
| Search | Suspicious, Unaware | Every searching guard gave up (13.6) |
| below Alarm | Alarm | Any alarm signal, silent or loud (13.2) |
| below Lockdown | Lockdown | Loud alarm with the panel powered, or power back during a loud alarm |
| Alarm | Lockdown | A loud alarm after a silent one (the silent clock keeps running) |
| Alarm, Lockdown | Police 1 | 60 s after the first alarm signal |
| Police 1 | Police 2 | 150 s after it |
| Police 2 | Police 3 | 240 s after it |
| any | run over | The player drives off (13.8) or is arrested |

Heat 3 or more scales the three police times by 0.75 (45, 112.5, 180 s). There is no timer that ends the night:
the police end it by arresting the player, and nothing else does.

### 13.2 Alarm kinds

| Kind | Signals | At the building | Guard | Sources (L1) |
| --- | --- | --- | --- | --- |
| Loud | ARC and police | Siren; lockdown while powered | Responds to the source (13.6) | Entry contacts, glass-break, forced secure door, the guard seeing the player |
| Silent | ARC and police | Nothing | Not told (the ARC does not tip off the site) | Safe seismic sensor, camera (remotely monitored CCTV), guard's pendant on evidence |

Silent means no player cue: no HUD line, no sound, no light, no change in any NPC. The camera beam still turns red when
it has a line to the player (M1 readability tell): it says "seen", not "reported". The first alarm starts the police
clock; a later alarm of either kind does not restart it. A loud alarm after a silent one adds the siren and lockdown.

### 13.3 Alarm panel and zones

A real intruder alarm: a panel with zones, set at closing by the manager, a keypad inside the entry route, a code.
With the night guard inside, the panel is set in perimeter mode: openings and the secure wing, no interior motion
sensors (those are M7).

| Zone | Device | Mode | Kind | Trips when (panel set, powered, zone not omitted) |
| --- | --- | --- | --- | --- |
| Z1 Front door | Door contact | Instant | Loud | The leaf opens, by any means |
| Z2 Back door | Door contact | Entry route, 30 s delay | Loud | The leaf opens, then no code within 30 s |
| Z3 Roof hatch | Lid contact | Instant | Loud | The lid opens |
| Z4 Basement window | Window contact | Instant | Loud | The pane opens |
| Z5 Shop windows | Acoustic glass-break | Instant | Loud | A pane is smashed |
| Z6 Secure doors | Access contact on stockroom and strong room doors | Instant | Loud | The door opens while its lock was last opened by a tool (picked or forced) |
| Z7 Safe | Seismic | Instant after 3 s of drilling | Silent | The drill works on the safe for 3 s in total |
| Z8 Pendant | Guard's panic pendant | Always active, by radio | Silent | The guard finds evidence (13.6) |

| Rule | Value |
| --- | --- |
| Valid opening of a Z6 door | A card of its level, or a keyholder (the guard opens it locked). A pick is not a credential |
| Set at closing | Every zone is set. A zone that is open at that moment is omitted for the night (the panel force-sets, a common installer setting). Doors are closed by staff; an opening left unlatched by day is ajar (the hatch on its gas struts, the window off its seal) and is omitted |
| Entry delay | 30 s from the back door opening; the keypad beeps the whole time (audible cue; HUD line "The keypad is beeping") |
| Keypad | Corridor, north wall, east of the back door, on its latch side (5.08, 1.4, 13.88; the built position). The hinge (west) side is where the leaf, opened into the corridor, stands. The code unsets every zone except Z8. Silent, instant |
| Code | 2481. Written on the closing checklist on the staff room board (staff open and close the shop). Read by day from 2.5 m. Day only: the closer takes the checklist with him at closing, so it is not in the building at night (13.13 #13) |
| Panel power | Mains only on L1: the standby battery is dead and the keypad shows BATTERY FAULT (read from 2.5 m by day). Power off: every zone dead, no siren, no lockdown. L2 has a working battery |
| Power back | The panel resumes set. Any zone that is open at that moment (door or lid standing open, pane smashed, Z6 door standing open after a tool) trips after 1 s; the back door restarts its 30 s delay instead |
| Not on the panel | The interior card doors (staff, workshop, office): a small shop does not alarm them |

### 13.4 Lockdown

The panel's lockdown output, on a loud alarm while powered. Every exit stays usable by hand from inside (fire code), so
lockdown never traps the player in the building; it seals the stock.

| Device | Where (L1) | On lockdown | Without power | Override |
| --- | --- | --- | --- | --- |
| Maglock | Stockroom door, strong room door | Holds a shut door at once; an open door when it next shuts | Fails open at once; holds again when power returns while lockdown lasts | Green break-glass on the egress side (stockroom side, strong room side) releases it for the run. Cards and tools do nothing on a held door |
| Grille | Inside each shop window, between glass and display bed | Drops in 3 s | Stays where it is | None |

A door already open when lockdown starts stays passable until something shuts it (the guard shuts doors behind him).

### 13.5 Police response

Times from the first alarm signal of the night (13.1). Officers use the one sight rule (fov 100, range 15 with torches,
through glass), walk 1.4 m/s, run 5.0 m/s (a sprinting player is 5.5, one bag 4.8, two bags 4.2), arrest at 1.3 m with a
clear line, and give up a chase after 4 s without sight, back to their post. They hold every key; a held door stops them.

| Stage | Time | Arrives | Officers | Does |
| --- | ---: | --- | ---: | --- |
| 1 | 60 s | Patrol car on the street | 2 | One posts at the front door watching the showroom and the street; one walks the side passage to the alley and posts opposite the back door. Look around +-45 deg |
| 2 | 150 s | Second car, side street | +2 | Posts at the side passage's street mouth and the alley's east end (light-well grate). Every exit is in some officer's view |
| 3 | 240 s | Van with the keyholder | +3 | Keyholder unsets the panel; entry team goes in by the front door, sweeps rooms in room-graph order from the showroom, checks every hiding spot in each room (1.5 s each), arrests on sight. Perimeter stays |

| Exit (L1) | Stage 1 view | Stage 2 view |
| --- | --- | --- |
| Front door, shop windows | Front post | Front post |
| Back door | Alley post | Alley post |
| Roof ladder foot | Alley post (in its sweep) | Alley post |
| Light-well grate | Not covered | Alley east post |
| Side passage | Walked once by the alley officer | Street-mouth post |

A parked vehicle on a post's stand (L1: the van planned on the alley bay) moves the officer to the nearest free point
beside it; he keeps the post's yaw and sweep (M4 qa).

Driving off while an officer sees the player is not an arrest (the van is gone) but the outcome is Identified (13.8).
Exact posts, sweeps and the "every exit in view at stage 2" check are the level package's (`PolicePost`, ESCAPE audit).

### 13.6 Guards (replaces section 6 from M4)

No omniscience: a guard knows the player's position only through `Sight` or `Noise`, and his last known position (LKP)
changes only when he perceives the player. Guards, cameras and officers see through glass (shop windows, basement pane).

| State | Enter | Behaviour | Exit |
| --- | --- | --- | --- |
| Patrol | Start; give-up without alarm | Route at 1.4 m/s, 3 s look-around per waypoint | Any stimulus below |
| Investigate | Meter >= 0.4 in sight; noise heard; an open door noticed | To the point at 2.2 m/s, look around 5 s, close the door | Timeout: Patrol. Evidence: Search. Meter 1.0: Chase. The player made out (meter >= 0.4) and lost for 2 s: Search, no alarm |
| Search | Evidence noticed; chase lost for 2 s; Respond arrived with nothing seen; a partial sighting (meter >= 0.4) lost for 2 s, with no alarm (13.13 #14) | LKP at 2.2 m/s (3.2 in an alarm), look 4 s, then up to 3 rooms nearest by room graph, 4 s look-around at each anchor; a hiding spot only if the LKP is within 2 m of its opening | Sweep done or 60 s (90 vigilant): Patrol, or Post during an alarm. Sight: Chase |
| Respond | Loud alarm from a sensor | To the sensor at 3.2 m/s | Arrived: Search. Sight: Chase |
| Chase | Meter 1.0 (raises a loud alarm: his pendant to the panel) | Pursue the LKP at 4.3 m/s, repath 0.25 s; LKP follows the player only while seen | Arrest at 1.3 m with a clear line. 2 s unseen: Search |
| RestorePower | Power cut, not chasing | Fuse box at 2.2 m/s (3.2 in an alarm), repair 4 s | Power on: previous task |
| Post | Search gave up during an alarm | Waits inside the front door (5, 0, 1.3) facing the street, to let the police in | Sight: Chase |

| Evidence (a strong sign) | Weak sign |
| --- | --- |
| Forced lock, missing loot, smashed pane, open safe | Open door |

| Rule | Value |
| --- | --- |
| Report | First evidence: Search and his pendant (silent alarm). Three weak signs in one night count as evidence |
| Vigilant | After any Search, and from heat 2: detection time x 0.75, give-up 90 s |
| Silent alarm | He is not told and does not change behaviour |

### 13.7 Hiding

| Rule | Value |
| --- | --- |
| Hidden | Feet inside the spot's volume; crouching for a crouch spot |
| Hide pose | A spot lower than the crouch (desk knee-hole, table: 0.72 m) holds the player in its own posture: crouch at the opening, interact, crawl in (1 m/s); no movement until interact crawls him out to the opening (M4 qa) |
| Found | The occupant is within reach from the opening: the one who found him there can arrest him (M4 qa) |
| Concealment | No watcher sees a hidden player unless its eye is within 1.0 m of the spot's opening, or it is checking that spot |
| Check | Stand at the opening 1.5 s; finds the occupant |
| Who checks | A guard: only the spot whose opening is within 2 m of his LKP (he saw or heard you go in). Police entry team: every spot in each room it sweeps |
| Line-of-sight break | Ordinary cover keeps working as before: 1.2 m pieces hide a crouched player (section 3) |

| Spot (L1, level package places) | Room | Stance |
| --- | --- | --- |
| Office desk knee-hole | Office | Crouch |
| Staff locker | Staff room | Stand |
| Consultation table, cloth to the floor | Consultation | Crouch |
| Storage racking, bottom shelf | Storage | Crouch |
| Bins | Alley | Crouch |

None in the showroom (open sales floor), corridor, stairwell or the secure wing: the stock is not where you hide.

### 13.8 Outcome and heat

| Outcome | Condition | Payout (M4) | Heat |
| --- | --- | --- | ---: |
| Clean | Drove off with a take, no alarm all night | Take | 0 |
| Hot | Drove off with a take after an alarm, before Police 1 | Take | +1 |
| Pursued | Drove off with a take after Police 1, unseen by police | Take | +2 |
| Identified | Drove off while an officer saw the player | Take | +3 |
| Empty | Drove off with nothing | 0 | As the row it would be with a take |
| Arrested | Caught by the guard or an officer | 0 | +3 |

Win is any take greater than 0 (a partial win below the level total); Arrested is the only failure. Payout is the loot
value until the fence rate exists (M5.01). Heat also rises by day: thrown out +1, a key card missing at closing +1.
Heat is capped at 5 and carries over a retry: a retry is another night at the same shop.

| Heat at night start | Effect on the night (L1; cross-mission modifiers are M5.06) |
| ---: | --- |
| 1 | The closing check covers every opening: nothing unlatched by day survives |
| 2 | Plus: the night guard starts vigilant (13.6) |
| 3 | Plus: police stages x 0.75 |

### 13.9 Day theft

| Rule | Value |
| --- | --- |
| What | Key cards only. Loot, the code notes and tools stay untouched by day |
| How | Interact on the card in a staff or secure zone while nobody who reports (staff, day guard, camera) has the player in view |
| Seen taking it | Thrown out at once (heat +1), the card is put back |
| At night | The card is in his pocket from the start (`Session.DayCards`); the object is gone |
| Noticed at closing | A spare card (L1: the staff room counter card) is missed when the manager collects the spares: heat +1, so the closing check covers every opening (13.8) |
| The card | Stays valid: a card is revoked in the access system by its administrator, the next morning |

The trade: the L1 card saves the staff and workshop doors and the showcase lock from a front or back entry, and costs
the day preparations of the same visit (an unlatched hatch or window is closed again at closing).

### 13.10 What each obstacle yields to

Classes (`ApproachClass`): force (a forcing tool, accept the damage or the alarm), finesse (pick, timing, avoidance),
access (a credential got at night: card, code, note), preparation (anything carried over from the day), bypass (go
around it: another way, the power, the break-glass).

| Obstacle | Force | Finesse | Access | Preparation | Bypass |
| --- | --- | --- | --- | --- | --- |
| Entry contact (Z1, Z3, Z4) | Open it and take the alarm | | | Leave it ajar by day (omitted) | Another entry; power cut (from inside) |
| Back door delay (Z2) | Open it and work 30 s | Reach the keypad in time | | Code read by day | Cut the power inside 30 s |
| Glass-break (Z5) | Smash and grab inside 3 s | | | | Reach the display from inside |
| Secure door report (Z6) | Crowbar and take the alarm | Pick while unset or unpowered, shut it before power returns | Guard's card | Code by day | Power cut |
| Seismic (Z7) | Drill and race the silent clock | | Safe code at night | Safe code by day; alarm code | Power cut |
| Maglock | | | Break-glass from inside | Prevent the loud alarm | Power cut |
| Grille | Grab inside 3 s | | | | Power cut before lockdown |
| Camera (silent) | | Time the sweep | | Sweep known from the day | Power cut |
| Guard | | Avoid, hide | | Route from the rota | Lure with noise; the power cut sends him to the basement |
| Police perimeter | | Time a sweep, hide | | Getaway spot out of the posts' view, stage times known | Leave before Police 1 |

| Target (L1) | Value | Force | Finesse | Access | Preparation | Classes |
| --- | ---: | --- | --- | --- | --- | ---: |
| Window display piece | 1,500 | Smash from the street; crowbar the showcase | Pick the showcase | Kitchen card on the showcase | Card taken by day | 4 |
| Cash box (office) | 1,500 | Crowbar the office door | Pick it | Guard's card | | 3 |
| Watch boxes (stockroom) | 8,000 | Crowbar | Pick | Guard's card | | 3 |
| Gold bar case (strong room) | 8,000 | Crowbar | Pick | Guard's card | | 3 |
| Jewellery trays (safe) | 36,000 | Drill | | Code note at night | Code by day | 3 |

A target's class is the class of the method that defeats its innermost barrier (its room door or its container).
The alarm layer adds preparation and bypass around every one of them; the solver counts only the barrier (M4.13).

### 13.11 L1 security pass (M4.11)

| Item | Decision |
| --- | --- |
| Armed entries | All four: front door, back door (entry route), roof hatch, basement window. None is silent without a scouted fact |
| Silent ways in | Back door plus the code (checklist); back door plus a power cut inside 30 s (fuse box, BATTERY FAULT); hatch or window left ajar by day (omitted) |
| Panel | Box in the utility beside the fuse box; keypad in the corridor by the back door |
| Smash-and-grab | One display watch, 1,500, left in the east shop window bed behind laminated glass, a grille and a showcase lock (tier 1, card level 1) |
| Take | 53,500 + 1,500 = 55,000 |
| Intel by day | Contacts and readers: from 2.5 m on the frame (lock facts gain "contact" / "card reader, alarmed"). Glass-break sensors and grilles: from the showroom. Keypad: zone list and BATTERY FAULT from 2.5 m. Checklist: code and "checked at closing: front door, back door" from 2.5 m. Seismic sensor: on the safe, secure zone |
| Front door, glazed (batch 06, owner 26-11-2026) | An aluminium shop door with two P6B laminated panes. Sight: the panes let a guard's, a camera's, the police's and the scouting player's eye through (`Sight.ThroughGlassMask`); the stiles and rails do not; nothing passes for a body, a hand or a sound. Glass: the laminated rule of the shop windows. The cutter is refused (it scores one ply of several); the crowbar cracks the upper pane past half its 1.5 s hold and smashes it at the end (12 m, Z5: the west window's acoustic detector hears it), and the hole gives no reach to the thumb turn: the door stays locked. Cracked and smashed are evidence to a guard. The lock is unchanged (tier 2, pick 14 s, crowbar 5 s, Z1 on the leaf) |
| Glass kinds | Laminated (the shop windows, the front door): crowbar only. Annealed float (the basement window): the cutter (8 s, a round hole) or the crowbar (1.5 s, broken). Rule in `GlassPane.Cuts`, shared by panes and glazing locks |
| Basement window and light-well grate (batch 06) | The grate is a walkable galvanised grating flush in the alley, no padlock in L1, lifted by hand (3 m noise) before anything else: the pane below can be worked, and the link used from the alley, only with the grate up. A cut or broken pane is evidence, seen at the pane (from the well and from the utility), not at the grate |
| Roof hatch (batch 06) | On a 330 mm upstand, solid on the roof; tier 1 euro cylinder on a two-point latch. Unlatched (by day from inside, or a lock picked at night) the lid rests ajar on its gas struts: the visible tell of route B's preparation; the contact does not move (an omitted Z3 stays omitted) |
| Door sign | OPEN to the street by day, CLOSED by night: the shop's hours, not the lock |

### 13.12 Gates (M4.12, M4.13)

Blind: no intel, no plan, the level default start on the street, any loadout within budget. Estimates the QA wave
measures; the cap is 25% of 55,000 = 13,750.

| Blind run | Alarm | What lockdown leaves | Best take | Share |
| --- | --- | --- | ---: | ---: |
| Smash-and-grab from the street | Smash (Z5) | The piece, inside 3 s | 1,500 | 3% |
| Front door, any tool | Door opens (Z1) | Showroom piece and the office cash box | 3,000 | 5% |
| Hatch or window, any tool | Lid or pane opens | Same | 3,000 | 5% |
| Back door, crowbar | First secure door forced, or 30 s | Piece, cash box, watch boxes; the strong room is held | 11,000 | 20% |
| Back door, crowbar, finds the fuse box blind inside 30 s | Power back (guard repair) with a secure door open | Watch boxes before the repair, then held | about 9,500 | 17% |

Margin 2,750: the cap holds while the stockroom shelf is under 10,250 and the stockroom and strong room are behind
separate maglocked doors.

| Prepared route | Day | Night | Take |
| --- | --- | --- | ---: |
| A Code | Checklist (code), safe code note, rota | Pick the back door, code at the keypad, lift the guard's card or pick the secure doors, safe by code | 55,000 |
| B Hatch ajar | Unlatch the hatch, safe code note, rota | Hatch in silent, lift the guard's card, card through the secure doors, safe by code | 55,000 |
| C Power | Fuse box, BATTERY FAULT, safe code note | Back door, fuse box inside 30 s, pick the secure doors and shut them before the guard's repair, safe by code | 55,000 |

### 13.13 For sign-off

| # | Decision | Rejected alternative |
| --- | --- | --- |
| 1 | Every L1 entry is armed; the silent ways in all need a scouted fact | One entry left unarmed by the installer (a blind player finds it by luck) |
| 2 | Power cut disarms the panel because L1's standby battery is dead, a fact on the keypad | Power cut always disarms (real panels run on battery) |
| 3 | An opening left ajar at closing is omitted from the set (force-set) | Panel refuses to set, staff find the open hatch |
| 4 | Lockdown seals only the secure wing (maglocks) and the windows (grilles); exits stay openable from inside | Maglocks on the exits (illegal under fire code) |
| 5 | Camera detection is a silent alarm (remote video monitoring) | Loud (M1) |
| 6 | Guard: evidence is a silent report, sight is a loud alarm | Three anomalies raise a loud alarm (M2) |
| 7 | No time-out failure; police stages at 60, 150, 240 s; arrest is the only failure | 45 s timer that fails the run |
| 8 | Retry keeps heat (another night) | Retry resets heat |
| 9 | A stolen card is noticed at closing but stays valid | Card revoked at closing |
| 10 | Panic buttons: the guard's pendant only | Fixed buttons at the till and office (nobody presses them at night) |
| 11 | Smash-and-grab piece left in the window at night | Windows emptied at closing (real practice), no smash-and-grab loot |
| 12 | Secure-wing forced door is loud | Silent (catch him in the act); kept loud so lockdown seals the strong room |
| 13 | The closing checklist is day only: the closer takes it at closing (decided by the integrator in the M4 qa wave, pending the owner). Measured cause: read at night inside the entry delay it gave a blind player a quiet full take | Readable at night by interact |
| 14 | A player made out partly (meter at least 0.4) and then lost for 2 s starts a search without an alarm, which gives up to Patrol (decided by the integrator in the M4 qa wave, pending the owner). Without it every search came with an alarm and "returns to patrol" was unreachable | Every search ends at Post |
| 15 | The blind cap (13.12) is measured with the building fully live (guard, cameras, panel, police) and a bot that flees what a player perceives; guard-off runs are reported as the upper bound only (decided by the integrator in the M4 qa wave, pending the owner) | Cap measured on the alarm layer alone |
| 16 | The night guard never opens an exterior door (an entry) on his round, an investigation or a search; only a chase, already loud, takes him through one (decided in #148, pending the owner). Measured cause: his wp4 (4.4, 13.0) is 1.0 m from the back door; his door probe opened it every lap (t=28.5 s) and the Z2 entry delay he started ended in a loud alarm at t=58.5 s with nobody in the building, so no night with the panel set (routes B and C, every blind run) stayed quiet past its first minute | He keeps opening it and sets off his own alarm (as built); he carries the code and unsets the panel |
| 17 | Load counts bags (GDD 8): every L1 piece (tray, watch box, gold bar case, cash box, display watch) is a small valuable, an eighth of a bag, so the full take of 55,000 is one bag: speed x 0.88, stride noise + 1.5 m (decided in #148, pending the owner). Measured cause: at one bag a piece the prepared run left the strong room carrying six bags (speed x 0.4, crouched stride 9 m); the best expected strong-room camera meter on the way back to the door was 0.92 crouched and 1.00 on foot (alarm at 1.0) | Every piece a bag (load 1, the code default): the full take is eight bags |
| 18 | The front door is glazed with laminated glass; watchers see through it; the cutter is refused and a smashed pane gives no reach to the thumb turn (owner 26-11-2026; integrator after the batch 06 review) | A solid leaf (as built before); a cuttable door pane (an 8 s quiet street-side hole next to the pick, blurs "each tool has its own door") |
| 19 | The light-well grate is lifted before the basement pane is worked; L1 ships it unpadlocked (integrator after the batch 06 review) | Cutting through the bars (no walkable grating has a hand-sized gap); a padlocked grate (a new lock and a GDD change) |
| 20 | A cracked laminated pane is evidence to a guard, like a smashed one (batch 06 import, the fiction: a white star in a shop window is seen by anyone who passes) | Only the smashed state counts |
| 21 | The cut hole is noticed where it is, at the pane (batch 06 import; Jayme's rule that a cut hole must be noticed) | At the grate in the alley, where no guard goes |

### 13.14 Measured at the M4 gate (QA wave, 26-11-2026)

Everything live (guard, cameras, panel, police). The test bot flees at first notice of the guard, a chase or a siren.

| Blind run | Take, live | Take, guard off duty (upper bound) |
| --- | ---: | ---: |
| Smash and grab | 1,500 (2.7%) | 1,500 |
| Front door, crowbar or pick | 0 | 3,000 |
| Back door, crowbar | 0 | 11,000 |
| Back door, crowbar, fuse box found blind | 0 | 19,000 (34.5%) |
| Back door, safe code note read at night | 0 | 11,000 |

Best blind run live: 1,500, under the cap of 13,750. Quiet full takes without a day resource in the solver: 0.

| Recovery probe | Outcome | Take |
| --- | --- | ---: |
| 1 Front door forced | Got away empty | 0 |
| 2 Seen by the showroom camera | Got away hot | 1,500 |
| 3 Stockroom forced, out by break-glass | Got away hot | 4,000 |
| 4 Drilling the safe | Got away hot | 8,000 |
| 5 Chased from the far end of the corridor | Got away hot | 4,000 |

No probe ends in an arrest. What is in the bag when the alarm comes gets out; where the alarm comes first (1), a player
who runs at first notice leaves with nothing. Probe 3 measured again after 13.13 #16 and #17 (#148): 4,000, was 0.

| Not measured | Why it matters |
| --- | --- |
| Routes B (hatch ajar) and C (power) played from the day visit with everything live | Only route A is (below); B and C are proven in the solver and with staged tests |
| A bolder blind player who hides instead of fleeing | The live cap holds for a timid bot only |
| Every affordable loadout | Representative ones were run |

Prepared route A, played from the day visit to the drive-off with guard, cameras, panel and police live (#148,
`PreparedRunTests`, after 13.13 #16 and #17). Outcome Clean, take 55,000, no alarm of either kind, the guard's meter
0.00 all night. The bot decides only from its own intel and what a player perceives (`PlayerSenses`); it times the
guard by watching him through the shop window and each camera by its beam.

| Day (s from opening) | What | Result |
| --- | --- | --- |
| 0 to 15 | Showroom; the showroom camera's sweep watched from the floor | Period 9.0 s |
| 15 to 125 | Waits by the staff door; through behind the manager on his way out | 1.96 s after the door opened for him |
| 125 to 131 | Corridor to the staff room: the rota and the closing checklist | Warned by the corridor camera; read both |
| 131 to 144 | Out by the back door (by hand from inside) to the alley inside the 10 s; the van | Heat 0 |
| Plan | Back door, lock pick, van on the street | 400 of 4,000 |

| Night leg | s from night start | Seconds |
| --- | --- | ---: |
| Pick the back door from the alley | 0 to 14 | 14.3 |
| Round to the street, pick the front door (the window piece goes out that way) | 14 to 37 | 23.0 |
| Time the guard through the shop window: two departures from rota point 1 | 37 to 102 | 64.5 |
| In by the back door, the code, read the corridor camera under its bracket, into the stairwell | 102 to 146 | 43.6 |
| Wait in the stairwell; out to the lift spot under the corridor camera's bracket | 146 to 175 | 29.2 |
| Lift the guard's card as he walks away from his office stop | 175 to 177 | 2.3 |
| Office (safe code note, read at night), workshop and stockroom by card | 177 to 191 | 13.9 |
| Stockroom shelf | 191 | 0.3 |
| Strong room: its camera read through the open door, safe by code, trays, gold bar case | 191 to 220 | 28.3 |
| Stockroom to the workshop door while he walks down to the shop floor | 220 to 227 | 7.5 |
| Cash box, out by the back door | 227 to 239 | 12.4 |
| Round to the front door, the window piece through it | 239 to 256 | 16.6 |
| To the van, drive off | 256 to 259 | 2.5 |

| Window | Length | Used | Margin |
| --- | --- | --- | --- |
| Guard's lap, measured from the street | 45.94 s (dwell 3.38 s within 0.35 m of a point) | Two laps watched from a 0.25 m slot at x 4.0, z -3.25 to -1.5 | |
| Shop floor: staff door south to staff door north | 15.9 s | In 2.5 s after he passed; code in 1.9 s of the 30 s delay | In the stairwell 3.65 s before he came back up |
| Office stop, his door shut | 5.5 s | Out of the stairwell 1.2 s after he went in | At the lift spot 2.3 s before he came out |
| Card lift behind the walking guard | About 1 s while he is within reach (2.5 m) and walking away | Lifted 0.94 s after he came into sight, from 2.21 m | |
| Corridor camera, six crossings | Sweep 9 s; every point south of z 12 m is in it 50 to 60% of the time | Expected meter 0.27 to 0.47, measured 0.32 to 0.49 | 0.51 to the alarm at worst |
| Strong room camera over the safe | Safe opened from the corner under the bracket (9.5, 12.3; 0 to 5% of the sweep). Since batch 05 the trays lie on the safe's middle shelf and are reached only through its opening, crouched at (8.68, 13.12), 0.9 m from the bracket and below the cone (was the tray stand, from (8.38, 13.38), 5%) | Crossings measured 0.42 to 0.47; at the trays 0.00 (was 0.58 at the tray stand) | 0.53 (was 0.42) |
| Secure doors | Opened by the lifted card; the panel unset by the code, so Z6 never armed | No pick time | |
| Cash box to the drive-off | He misses the cash box at his next office stop | Taken at 234.3 s, drove off at 258.5 s | 4.41 s |
| Showroom camera, the window piece | Expected 0.42 | Measured 0.40 (0.44 at the doorway while reading it) | 0.56 |

What a player needs to know to do the same: the rota (his round) and the checklist (the code); that the guard can be
timed from one pavement slot; that both corridor and strong-room cameras are blind under their own brackets; that the
card comes off his belt as he walks away from the office; that the cash box and the window piece are on his round and
go last, in one lap; that the safe code note is read at night (by day it is behind the manager's card door).

Controls (each a test of its own): the same night without the day visit cannot start, and played anyway ends in a loud
alarm; with the rota's records taken out of the intel the run aborts before it goes in; with the guard's dwell cut from
3 s to 2 s (day and night) the run aborts when the corridor window before the back door closes.

Measured again on the level with one-way doors (M6 doors, 26-11-2026, `PreparedRunTests`): outcome Clean, take 55,000, no
alarm of either kind, guard's meter 0.02 at most, cameras 0.51 at most (corridor 0.51, strong room 0.49, showroom 0.51).
Every blind run is as in the first table (best live 1,500, 2.7%; guard off duty 19,000 at most). The doors moved the
route as follows; the guard and the cameras did not move it.

| What | M4 gate (doors swing away) | One-way doors | Cause |
| --- | --- | --- | --- |
| Guard's lap, dwell | 45.76 s, 3.38 s | 45.58 s, 3.38 s | The staff door, pulled on his way up, +0.10 s; the workshop door, pulled on his way out, +0.02 s; the office door, pulled from the edge of its sweep as he walks up and not at 1.1 m, -0.24 s; his stop at the north end of the corridor -0.06 s |
| Stay on the shop floor | 14.30 s | 14.25 s | The lap |
| Cameras | 9.00 s, 55 deg, 9 m | The same | Open leaves never block sight, shut ones always do |
| Cash box and back door, without a wait | 10.72 s | 11.68 s as first refitted; 11.16 s re-planned | The workshop door is pulled from inside the workshop (stand 0.4 m further back), the office door from the corridor (0.4 m past it and back; now from across the corridor), the back door from the corridor (+0.2 s) |
| Front door: open, camera read, beside the doorway | 2.64 s | 3.60 s as first refitted; 2.58 s re-planned | It opens into the street: he walked into its sweep and stepped back out. Now he walks up to its pull stand and waits in the shadow of the pier (5.55, -0.6) |
| Time left for the window piece when he stands beside the doorway | 8.94 s | 6.33 s as first refitted | The sum of the above (2.0 s) and a cash box hop that set off 0.5 s later; the showroom camera has no gap that short at every phase, and the lap was picked without it |
| Strong room door | 0.9 s to the first sight of its camera | 5.1 s as first refitted; 1.6 s re-planned | Pulled from the stockroom: the pull stand beside its latch is 5 cm off the walkable floor and he pushed at the wall for 4 s |
| Day: out by the back door | 12.68 s | 13.70 s as first refitted; 13.06 s re-planned | Pulled from the corridor: he walked into its sweep and stepped back out, and the warning's clock ran to its last 2.5 s |

Measured again with batch 05 in the level (28-11-2026, `feature/M6-b05-import`, `PreparedRunTests`): the safe at its real
size (750 x 1600 x 630 mm), no tray stand, the trays on the safe's middle shelf, the open leaf a body. Outcome Clean, take
55,000, no alarm of either kind, guard's meter 0.02 at most, cameras 0.51 at most (corridor 0.51, strong room 0.47,
showroom 0.51). The strong room leg (camera, safe by code, trays, gold bar case) took 29.68 s, from 188.5 to 218.2 s; the
stockroom wait for lap 0 3.14 s (2.27 s to spare); drove off at 256.5 s, 4.37 s before the cash box is missed. Guard's lap
45.58 s, dwell 3.38 s (the 2 s dwell mutation: 39.58 s, 2.38 s, aborts as before), unchanged. NavMesh vertices 702,
triangles 332, area 795.175 m2 (was 794.942), hash 507DBC47C7B06C16: the safe's box cut to the model and the stand gone.

How route A is planned now (the bot, not the level, changed). He reads the showroom camera's phase through the shop
window while he times the guard (the sweep is known from the day). In the stockroom he picks the lap in which all three
camera crossings of the last lap fit: the cash box, the back door, and the window piece before the cash box is missed,
with the walk round the side as he timed it on the way in. A door he will have opened counts as open in the plan (planned
with the front door shut, the window piece had a gap that was gone once the door stood open). He walks up to the pull stand
of a door that opens towards him, the one that makes the shorter walk, and lets the leaf move him when he stops a step short.

| Run (guard's dwell) | Lap picked, spare by the plan | Cash box taken | Front door | Drove off | Before the cash box is missed |
| --- | --- | --- | --- | --- | --- |
| Route A (3.00 s) | Lap 0, 2.27 s | 229.8 s | 243.1 s | 256.5 s | 4.37 s |
| 2.97 s (lap 45.34 s) | Lap 2 after 91 s in the stockroom, 1.55 s | 319.5 s | 333.9 s | 346.5 s | 3.65 s |
| 3.03 s (lap 45.70 s) | Lap 2 after 94 s, 0.83 s (the best of six, under the 1 s he wants) | 324.6 s | 339.0 s | 348.5 s | 4.51 s |
| Dwell 2 s (control) | No lap in six | | | Aborts in the stockroom with 52,000 on him and no alarm | |

Recovery probe 3 (stockroom forced, out by the break-glass) now ends "got away empty, 0" (was hot, 4,000): the guard is
making him out before he has the watch box. Cause not measured. The other four probes are as in the table above.

Measured again with batch 06 in the level (29-11-2026, `feature/M6-b06-import`): the glazed front door (13.11, 13.13 #18),
the grate before the basement pane (#19), the hatch upstand. Route A is not played clean: it fails, and the cause is the
glazed door.

| What | Before (batch 05) | Batch 06 | Cause |
| --- | --- | --- | --- |
| Route A (`PreparedRunTests`, three runs) | Clean, 55,000, drove off 4.37 s before the cash box is missed | Loud alarm "The guard saw you", take 0, at t = 46.0 to 46.8 s of the night | The guard's first rota point is (5.0, 1.4), 1.4 m inside the front door, facing it. Through the door's glass he makes out the bot at its timing slot (4.0, -2.75): the slot was the shadow of the pier between the west window and the door, and the door is no longer a shadow. Investigate at 46.0 s, chase at 46.5 s |
| Dwell mutation (2 s) | Aborts in the stockroom, no alarm | Loud alarm at 36.1 s while he picks the front door at (5.03, -0.85): seen from (4.25, 7.10), 8 m, through the glass | The pick is made before the guard is timed |
| Guided tutorial bot (route A) | Clean | Loud alarm, "The guard saw you" | The same street leg |
| Blind runs, live | Best 1,500 (2.7 %) | Best 1,500 (2.7 %): smash and grab; front door crowbar or pick 0; back door runs 0 | Unchanged |
| Blind runs, guard off duty | 19,000 at most | 19,000 at most; front door 3,000 | Unchanged |
| Recovery probes 1 to 5 | Empty 0; Hot 1,500; Empty 0; Hot 8,000; Hot 4,000 | The same | Probe 1 now forces the lock at the lock stile (a crowbar at the glass smashes it, Z5) |
| Guard's lap | 45.58 s, dwell 3.38 s (2 s mutation 39.58 s, 2.38 s) | 45.58 s, dwell 3.36 s by `DeterminismTests` (player in the alley); the 2 s mutation was not measured (the run fails earlier) | The round is unchanged; the dwell figure is the determinism test's own measure |
| NavMesh | vertices 702, triangles 332, area 795.175 m2, hash 507DBC47C7B06C16 | The same | The upstand, the flush grate and the stair model add no walkable area to the agents' mesh |
| A player standing at the level's street spawn (5, -3) | Not in the guard's view | Made out at 44.8 s (investigate 41.3 s) from his walk down the shop floor | The door's glass |

Proposed, smallest change, not made: the bot, not the level. Route A keeps every rule; the bot times the guard from a
place the glazed door leaves dark from all his stops (or from inside the stairwell), and picks the front door inside a
measured absence from the shop floor (his stay there is 14.25 s of 45.58 s; the pick 14 s). The street spawn needs the
same thought for the blind player (13.13 #15): either moved out of the door's view or left as a lesson.

## 14. Vertical slice (M6)

Proposal for M6, designed in M6.01 (#69) and the design halves of M6.04, M6.08, M6.09, M6.10 and M6.12 (#72, #76, #77,
#78, #146). Detail lives in `docs/ART_BIBLE.md`, `docs/UI_STYLE_GUIDE.md` and `docs/TUTORIAL_L1.md`; the technical
contract in TDD 8e. M6 changes no gameplay rule of sections 2 to 13: every number there stands. Decisions that needed
a judgement are in 14.9.

### 14.1 Goal and quality bar

| | |
| --- | --- |
| Exit (gate #7) | L1 at ship quality (art, audio, UI) at 60 fps on min spec; production approved |
| Why now | The owner saw M4 as "a few figures and some text" (lesson 20) and the plan board as placeholder slop (lesson 19). The slice makes one level look, sound and read like the game |
| Reachable in the repository | Lighting, post, UI, feedback, the tutorial, performance; coherent procedural materials and synthesised audio |
| Waits for outside files (owner's yes, HANDOFF 5) | Photographic textures, organic props, characters and animation, first-person arms, natural audio and voice (ART_BIBLE 10) |
| Quality labels | Every asset is tagged `final`, `in-repo placeholder` or `greybox` in the slice report; nothing in-repo is presented as final art (rule 5) |

### 14.2 Look

| Topic | Decision (ART_BIBLE section) |
| --- | --- |
| Pillars | A real building; the light is the security; quiet before it goes wrong; day sells the night; honest placeholders (1) |
| Night | Dark shop lit by practicals that a real closed jeweller has: one security downlight over the display island, exit signs, standby LEDs, the keypad LED; street lamps and an alley flood outside; torch and camera beams are the key lights (5.2) |
| Day | Overcast street, warm showroom downlights, cool fluorescent back of house; stockroom, strong room and basement dark (5.3) |
| Exposure | Fixed per phase; night +1.5 stops over a physical ratio (day for night) so a dark room still shows its walls (5.1) |
| Grade | ACES, cool shadows and warm practicals at night, low saturation, no motion blur, no depth of field (6) |
| Materials | One URP Lit material per surface class and zone, procedural textures on world-scaled UVs in the repository (4, 9) |

### 14.3 UI

| Topic | Decision (UI_STYLE_GUIDE section) |
| --- | --- |
| Technology | UI Toolkit only; no IMGUI left (1) |
| Type | Inter and Roboto Mono, the fonts shipped with the Unity editor (2) |
| Colour | Dark ink panels, paper text, brass for action and selection, red only for the loud alarm and danger, amber for warnings (3) |
| HUD | Corners and the centre only: room, status, prompt and hold bar, banners, toasts, slot strip. The awareness bar leaves the HUD (14.4) (6.1, 6.2) |
| Plan board | An architect's floor plan print in four inks on drafting paper: structure in ink, security in red, access in blue, value in ochre, the player's route in marker (6.4) |
| New screens | Pause with three options (guidance, volume, mouse sensitivity); the end screen gains buttons for retry and plan board (6.6, 6.7) |
| Signals | Never colour alone: shape, word or position as well; contrast >= 4.5:1 for text (8) |

### 14.4 Feedback: readable without HUD text (M6.09)

Acceptance of #77. Every state the player must react to has a non-text signal; silence stays silent.

| State | Diegetic signal | Overlay signal (feedback layer) | Text (HUD) |
| --- | --- | --- | --- |
| A watcher's meter rising | Camera beam red on line of sight (M1); guard turns his torch | Chevron at the watcher's bearing, filling with the meter | none |
| Guard Investigate | Walks off his route at 2.2 m/s | Chevron outlined amber | none |
| Guard Search | Faster walk, room-by-room | Chevron filled amber | none |
| Chase or meter 1.0 | Running guard | Chevron filled red, pulsing 2 Hz | none |
| Noise the player made | The sound itself (audio) | Ring under the crosshair, size by radius | Hold line "Heard within N m" (existing) |
| Focused interactable | none | Corner brackets on its screen bounds | Prompt |
| Entry delay | Keypad beep, LED blink | none | "The keypad is beeping" |
| Loud alarm | Siren, bell box strobe | Edge pulse | ALARM banner |
| Silent alarm | none | none | none |
| Police on scene | Blue light, engine, officers | none | none |

No icons over heads (tone), no outline shader on interactables (it would need a renderer feature on the shared URP
asset and per-material changes).

### 14.5 Audio in the repository (part of M6.07)

| Rule | Value |
| --- | --- |
| Audible 1:1 | Every `Noise` event plays exactly one sound at its position, audible to the player out to the event's radius and silent beyond it (linear roll-off to zero at the radius). What the player hears is what a guard could hear |
| Sources | Footsteps by floor surface and stance, doors, every tool, glass, the keypad beep, the siren, NPC footsteps (the guard is located by ear), street and building ambience per phase |
| Placeholders | Synthesised in the editor, deterministic, labelled `in-repo placeholder`; replaced by outside files when allowed |
| Mixing | Code-side buses (master, SFX, ambience, UI) with the master on `GameOptions.MasterVolume`; an `AudioMixer` asset with snapshots comes with the outside files |
| Music | None at night (Rififi rule); none in M6 at all |

### 14.6 Tutorial (M6.12)

L1 is the guided first heist. Oskar, the fence, in a car across the street on an earpiece call, gives short lines that
come from a rule table over world state and intel: each waits for the player to stall, falls silent once its goal is
met and may name only what the player has learned or what Oskar can see from the car. Route A (code) is taught, route C
(power) is the fallback, both subject to #148. Acceptance: a bot that acts only on what the guidance shows completes
the loop clean; an expert player sees at most one line per phase. Full design: `docs/TUTORIAL_L1.md`.

### 14.7 Performance (M6.10)

Budgets in TDD 7. Measured in a capture mode of the built player at fixed stand points per room, both phases, on this
PC, with a weaker-than-min-spec GPU proxy (the PC's integrated GPU) for the GPU side (TDD 8e.8). The Planning phase
does not render the world behind the opaque board.

### 14.8 Changes against earlier sections

| Section | Was | Now |
| --- | --- | --- |
| 4 Perception, "Tell" | Torch cone equals view cone; beam red on LOS | Same, plus the feedback layer's indicators (14.4) |
| 12, HUD lines | "Learned" line 3 s, visit outcome 4 s | Unchanged; drawn by UI Toolkit |
| 13.2 Silent | No player cue | Unchanged, now also checked on the feedback and guidance layers |
| HUD awareness bar ("SEEN") | Centre-top meter | Removed; replaced by directional indicators |
| L1 night ambient | Flat 0.30, 0.32, 0.40 | Flat `#1A2030` plus practical lights; visual only, perception unchanged (`Sight` does not read light) |

### 14.9 For sign-off

| # | Decision | Rejected alternative |
| --- | --- | --- |
| 1 | ACES tonemapping | Neutral (flatter highlights, weaker practicals) |
| 2 | Fixed exposure per phase, night +1.5 stops over the physical ratio | Physically scaled night (unplayably dark); automatic exposure (URP has none; a custom one pumps under a torch) |
| 3 | Adaptive probe volumes with Day and Night scenarios, no lightmaps | Lightmaps (generated scene, UV risk); realtime only (flat bounce) |
| 4 | SMAA High | TAA (ghosting on grilles and beams); MSAA 4x (cost with Forward+ and transparency on min spec) |
| 5 | Motion blur, depth of field, chromatic aberration, lens distortion off | Cinematic defaults (hurt reading and comfort) |
| 6 | One security downlight left on in the showroom at night | Fully dark shop (real jewellers leave one on for patrols; it also makes the window read) |
| 7 | Night ambient lowered to `#1A2030`, practical lights added | The current flat bright night ambient |
| 8 | Door frames with 30 mm stops overlapping the leaf (light seal), built with the lighting pass | Leaf gaps left (TDD 10 debt) |
| 9 | Procedural textures on world-scaled box meshes now | Waiting for outside textures; a triplanar Shader Graph (text-authored graph risk, three samples per map) |
| 10 | Inter and Roboto Mono from the Unity install | Unity's legacy runtime font; downloading a display face |
| 11 | Plan board as an architect's print in four inks on paper | The glowing blue blueprint (rejected by the owner); a corkboard with string (cliche) |
| 12 | Brass as the action and selection colour; no green carries meaning | Green for entries and OK (unreadable next to red under deuteranopia) |
| 13 | HUD awareness bar removed; directional chevrons on a feedback layer | Keeping the centre meter (no direction); icons over NPC heads (tone) |
| 14 | Corner brackets on the focused interactable | Outline shader (renderer feature on the shared URP asset) |
| 15 | Each package draws its own UI layer with shared tokens and panel settings | One HUD document owned by the UI package (serialises the packages) |
| 16 | Code-side audio buses in M6; an AudioMixer asset with the outside audio | Creating the mixer through internal editor API by reflection |
| 17 | Synthesised placeholder audio now | Silence until outside files arrive |
| 18 | "Audible 1:1": linear roll-off to zero at the noise radius | Realistic logarithmic roll-off (audible beyond the radius a guard hears, misleading) |
| 19 | NPC footsteps are audible | Silent NPCs (no way to locate the guard by ear) |
| 20 | Oskar, the fence in a car across the street, speaks the guidance | A narrator outside the fiction; tutorial cards; the player's notebook (needs FP arms) |
| 21 | Teach route A, fall back to route C, do not teach route B | Teach all three (B needs the card lift, the hardest act) |
| 22 | Guidance waits for a stall and goes silent once a goal is met | An always-on objective list (a scripted solution in all but name) |
| 23 | Pause with `Time.timeScale = 0` and three options | No pause (simulation purity); a full options menu (later milestone) |
| 24 | The Planning phase disables the world camera | Rendering the night scene behind an opaque board |
| 25 | GPU budget checked on the PC's integrated GPU as a weaker-than-min-spec proxy, CPU budget scaled from the measured main thread | Measuring only on the RTX 4090 (says nothing about min spec) |
| 26 | A contract-stubs step lands the shared hooks before the packages start | Packages editing the hot files in parallel |
| 27 | A "Staff only" sign on the staff door | Unsigned staff door (real shops sign it; it teaches the zone) |
| 28 | Doors open one way, against their stops: pushed from the stop side, pulled from the other; whoever pulls stands clear of the leaf (NPCs step back, the player is moved back by the leaf) | Doors that swing away from whoever opens them (no real door with stops does; the leaf runs through its own frame) |
| 29 | The staff room door opens into the staff room, hinged at its north end | Into the corridor (it met the open back door, batch 02 review); hinged at the south end into the staff room (the leaf sweeps the kitchen counter) |
| 30 | Alarm contacts, maglocks and the keypad sit where the installed hardware is: contacts on the frame beside their magnets, the magnet under the head on the secure (push) side; the maglock is read from its approach side at the armature's bolt caps | Boxes where the old level put them (on the wall face 75 to 105 mm from the leaf, beyond a reed switch's reach; a magnet on the approach side, where no armature can reach) |
| 31 | The office door keeps opening into the corridor and the front door into the street, as the door schedule and the frame stops hang them; route A is planned round them (13.14) | Rehanging the office door into the office to give route A its old corridor stops back (real practice for a door on an escape corridor, and worth a ticket of its own: it needs the frame, the reader and the sign refitted on the art side) |
| 32 | A prepared player picks the lap for the last two pieces with the showroom camera in it, read through the shop window from the pavement where he times the guard; waiting for that lap in the stockroom took 2 to 184 s in the measured runs | Picking the lap on the corridor alone and finding out at the front door (the cash box is already gone from the office by then); a longer margin by moving the cash box off his round |
| 33 | Finding, not decided: pulling costs the player a step and the reach of an open leaf. A door that opens towards him moves him back out of its sweep; to shut it behind him from the far side he has to aim at a leaf standing open in the room he came from. Recovery probe 3 lost its 4,000 on the refitted level (13.14) | Leaves that close on a key press from anywhere in the doorway; self-closing secure doors (real practice for a maglocked door, and it would shut the stockroom behind him) |
