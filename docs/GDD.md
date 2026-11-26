# Game Design Document

Living spec. Values tagged `draft` are implemented and covered by PlayMode tests but not yet tuned by play; `proposal` values are targets for the named milestone.

## 1. Overview

| | |
| --- | --- |
| Logline | Recon a building, author your own plan, execute it against a consistent simulation |
| Fantasy | The planner: you win in the preparation, you survive in the improvisation |
| References | Rob Run (tone), Teardown (plan authorship), Thief and Hitman (systemic stealth), Monaco (readable security) |
| Session | Recon 5-10 min, plan 5 min, heist 10-20 min |
| Non-goals | Combat as the goal, co-op, open world, procedural levels. Weapons, blows, knock-outs and hostages exist, with consequences (section 15) |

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
| Draw, aim, fire, reload | 1-4, right mouse, left mouse, R | A weapon from the loadout: hitscan, noise, wounds (15.2 to 15.7) | M12 |
| Command, restrain | G; E on a person | Control of people under a gun (15.8) | M12 |
| Mask, surrender | Hold M; hold X | Identity (15.11); arrest without being shot (15.9) | M12 |
| Strike | F (left mouse with nothing in hand) | A blow with the fist, a weapon butt, the crowbar or the hammer; knock-outs from behind (15.8b) | M12 |
| Carry, hide a person | Hold E on an unconscious, restrained or dead person | Over the shoulder; into a hiding spot (15.8c) | M12 |
| Take, hold, release a hostage | Hold E on a compliant person with a one-hand weapon drawn | A person held in front of you (15.8a) | M12 |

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
| Keypad | Corridor, west wall by the back door (3.6, 1.4, 13.8). The code unsets every zone except Z8. Silent, instant |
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
| Strong room camera over the safe | Safe opened from the corner under the bracket (9.5, 12.3; 0 to 5% of the sweep); the trays reach only from (8.38, 13.38), 5% | Crossings measured 0.46 to 0.49; at the tray stand 0.58 | 0.42 |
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

## 15. Weapons and force (M12)

Proposal for M12, designed in M12.01. Owner's decision of 26-11-2026: weapons with modifications, the whole system,
and level 1 shows all of it. Numbers live in `WeaponRules` (`Scripts/Arms/WeaponRules.cs`, TDD 8f); change them there
and here together. Sections 2 to 14 stand except where 15.18 says otherwise. Design rule: force adds possibilities and
risk; it never removes the need to scout. Every number follows what a real criminal, guard, officer and gun does
(lesson 17); the judgements are in 15.19.

### 15.1 Scope and tone

Setting: a Belgian-style high street (Benelux law and policing). Firearms are banned for the crew; everything is bought
from a dealer through Oskar, the fence.

| Exists in this world | Why it fits a jeweller crew | Not in this world | Why not |
| --- | --- | --- | --- |
| Blank-firing replica pistol | The commonest "gun" in European jewellery hold-ups; legal to buy at 18 | Grenades, explosives, safe blowing | No jeweller crew uses them; the drill is the safe tool |
| Compact 9 mm pistol, .38 snub revolver | The black-market handguns of Benelux crime | Sniper and long-range rifles, scopes over 1x | No sightline in a shop is over 30 m |
| Sawn-off pump shotgun | Old hunting guns cut down: the classic hold-up gun | Belt-fed and heavy weapons | Nothing to do with a shop |
| Compact 9 mm SMG, 7.62 x 39 folding-stock rifle | Balkan imports seen in Belgian armed robberies; the extreme end | Sedatives, chokeholds held to unconsciousness | A choke that puts someone out kills within seconds more; drugs need a doctor |
| Pepper spray, conducted-energy weapon (CEW, cartridge type) | Less-lethal, banned for civilians in Belgium, sold on the same market | Taking an officer hostage | Officers work in pairs, armed, with retention holsters |
| Club hammer, fists, a weapon butt | What real smash-and-grab crews break cases with; what a robber hits with | Picking up an officer's or guard's weapon | Retention holsters; L1's guards are unarmed |
| Cable ties and tape, balaclava, soft body armour | Control, identity, survival: the kit of every hold-up | Explosive or thrown less-lethal for the player | Police kit only (the entry team's distraction device) |

| The player can never | Rule |
| --- | --- |
| Knock out someone who sees it coming | A knock-out needs a blow from behind on an unaware person (15.8b); face to face it is a fight the player does not win quietly |
| Leave with a hostage | The van will not take one (15.8a) |
| Clean blood away | Blood stays where it fell (15.8c) |
| Take an NPC's weapon | Officers' pistols stay in retention holsters; nobody else is armed |
| Shoot a lock open | Only the shotgun breaching round at contact on a timber door (15.6) |
| Fire while sprinting, climbing, hiding or working a lock | The weapon is lowered or holstered |
| Win with a killing | A death ends the night as a failure (15.10) |

### 15.2 Weapons

Wound points per hit (15.7): limb / torso / head. Range: where the deterministic spread still keeps every shot on a
torso (0.45 m wide) when aimed. Noise: heard radius on the section 5 model (15.4).

| Weapon (`WeaponId`) | Class | Slots | Wound l/t/h | Range | Rate | Magazine | Reload (partial / empty) | Heard, identified | Casings | Concealment | Price |
| --- | --- | ---: | --- | ---: | --- | ---: | --- | --- | --- | --- | ---: |
| Replica (blank pistol, 9 mm PAK) | Replica | 1 | 0 / 0 / 0 | n/a | semi, 3/s | 7 | 1.6 / 2.0 s | 271 m, all | yes | Concealed | 300 |
| Compact pistol 9 x 19 | Handgun | 1 | 1 / 2 / 6 | 25 m | semi, 3/s | 15 | 1.5 / 1.9 s | 543 m, all | yes | Concealed | 1,500 |
| Snub revolver .38 Special | Handgun | 1 | 1 / 2 / 6 | 15 m | double action, 2/s | 5 | 4.0 s (speedloader 2.5) | 473 m, all | no (stay in the cylinder) | Concealed | 900 |
| Sawn-off pump 12 ga | Shotgun | 2 | per pellet 0.5 / 1 / 2, 9 pellets | 8 m | pump, 1.4/s | 4 + 1 | 0.8 s per shell | 768 m, all | yes (on the pump) | Bulky | 800 |
| Compact SMG 9 x 19 | SMG | 2 | 1 / 2 / 6 | 20 m | 900 rpm auto, semi | 30 | 2.3 / 2.8 s | 507 m, all | yes | Bulky (stock folded) | 3,500 |
| Folding-stock rifle 7.62 x 39 | Rifle | 3 | 2 / 4 / 6 | 60 m | 600 rpm auto, semi | 30 | 2.4 / 2.9 s | 768 m, all | yes | Bag | 2,500 |
| Pepper spray (OC, 50 ml stream) | Less-lethal | 1 | blinds 30 s | 3 m | 10 bursts of 0.5 s | 10 | none | 1 m (victim: 9 m scream) | no | Concealed | 40 |
| CEW (cartridge, 2 probes) | Less-lethal | 1 | incapacitates 5 s per cycle | 4.5 m | 1 cartridge, cycle 5 s | 1 + 2 spare | 2.5 s | 3 m | yes (cartridge, ID tags) | Concealed | 600 |
| Club hammer 1.25 kg | Tool (force), melee | 1 | blow: 15.8b | 2.5 m reach | 3 blows, 0.6 s each | n/a | n/a | 17 m per blow | no | Bulky | 30 |

| Handling | Replica, pistol | Revolver | Shotgun | SMG | Rifle | Spray, CEW |
| --- | --- | --- | --- | --- | --- | --- |
| Draw from carry (15.3) | 0.8 s | 0.8 s | 1.2 s | 1.2 s | 3.0 s (bag) | 0.6 s |
| Holster | 0.6 s | 0.6 s | 1.0 s | 1.0 s | 2.5 s | 0.4 s |
| Aim down sights | 0.25 s | 0.25 s | 0.35 s | 0.35 s | 0.40 s | none |
| Spread, hip / aimed (half-angle) | 3.0 / 0.6 deg | 3.5 / 0.8 deg | pellet cone 4.0 deg + aim 2.0 / 0.5 | 4.0 / 1.0 deg | 4.5 / 0.4 deg | stream 3 deg / probes 4 deg |
| Recoil per shot (vertical, recovers 8 deg/s) | 2.5 deg | 4.0 deg | 6.0 deg | 1.2 deg | 2.0 deg | 0 |
| Weight | 0.7 kg | 0.6 kg | 2.4 kg | 2.6 kg | 3.6 kg | 0.1, 0.2 kg |

### 15.3 Carry rule

Weapons and tools share the 4-slot loadout of section 8. The slot strip, `1`..`4` and the plan board treat them alike.

| Item | Slots | Rule |
| --- | ---: | --- |
| A weapon | 15.2 | One drawn at a time; drawing puts the equipped tool away |
| Spare magazines, shells, cartridges | 0 | Up to 2 spare loads per weapon; each 4 more cost 1 slot |
| Cable ties and tape | 0 | 6 restraints per run |
| Balaclava | 0 | On or off by holding M 1.5 s |
| Soft body armour (IIIA vest) | 1 | Torso hits by handgun and SMG rounds and pellets wound 1 (15.7); speed x 0.95, stride noise + 0.5 m, concealment Bulky |
| Holdall | 0 | Required for a Bag weapon; it also carries loot (no change to the section 8 load rule) |

| Concealment | Seen by day | Seen at night | Draw |
| --- | --- | --- | --- |
| Concealed (holster, pocket) | Never, until drawn | Never, until drawn | 15.2 |
| Bulky (under a long coat) | By staff or the day guard within 3 m while the player sprints, crouches or interacts (printing) | Never, until drawn | 15.2 |
| Bag (holdall) | The bag is seen: staff and day guard watch a bag carrier (their meter on him rises in public as it does in a staff zone) | Never, until drawn | 3.0 s |

| Moving while armed | Value |
| --- | --- |
| Aimed walk | Speed x 0.6 |
| Long gun drawn (shotgun, SMG, rifle) | Sprint x 0.9, stride noise + 0.5 m (sling and gear) |
| Sprinting | Weapon lowered: cannot fire, aim or command; 0.3 s to raise after the sprint |
| Fire while moving | Spread x 1.5 walking, x 1 crouched still |

### 15.4 Gunfire on the noise model

Impulse and machine sources follow one loudness law anchored on the crowbar burst: perceived loudness doubles every
10 dB, so the radius does too. `r = 12 m x 2 ^ ((L - 105) / 10)`, L the peak level in dB at 1 m. Footsteps keep their
tuned section 5 values.

| Source | L (dB at 1 m) | Law | Game radius | Check |
| --- | ---: | ---: | ---: | --- |
| Glass cutter (section 8) | 75 | 1.5 m | 2 m | existing value, within rounding |
| Drill (section 8) | 102 | 9.7 m | 10 m | existing value |
| Crowbar burst (section 8) | 105 | 12 m | 12 m | anchor |
| Club hammer blow on laminated glass | 110 | 17 m | 17 m | new |
| Shout (command, 15.8) | 100 | 8.5 m | 8 m | new |
| CEW arc | 85 | 3 m | 3 m | new |
| Dry fire, empty click | 60 | 0.5 m | 0.5 m | new |
| Unsuppressed 9 mm pistol | 160 | 543 m | level-wide | new |

| Rule | Value |
| --- | --- |
| Level-wide | Any radius over 60 m reaches every listener in L1 (street to alley, basement to roof) |
| Identified | A listener inside the identified radius knows it is a gunshot (15.8, 15.9 react to that); between it and the heard radius it is "a bang": section 5 noise only (Investigate) |
| Unsuppressed | Identified radius = heard radius. A blank sounds the same as a live round |
| Off-site report | A shot whose identified radius reaches outside the building (fired outdoors; unsuppressed anywhere; suppressed within 8 m of an open exterior opening or a broken pane) brings a 112 call from the neighbours: 40 s after the first such shot at night, 20 s after three within 10 s; 15 s by day. A silent alarm signal, class Armed (15.9) |

| Suppressor (real numbers) | L (dB) | Heard | Identified | Against the existing radii |
| --- | ---: | ---: | ---: | --- |
| 9 mm pistol, unsuppressed, supersonic | 160 | 543 m | 543 m | 45 x the crowbar |
| 9 mm pistol, unsuppressed, subsonic | 157 | 441 m | 441 m | Still level-wide: subsonic alone removes only the crack |
| 9 mm pistol, suppressed, supersonic | 135 | 96 m | 15 m | Level-wide as a bang; recognised in the room and the next |
| 9 mm pistol, suppressed, subsonic | 127 | 55 m | 6 m | Louder than a crowbar (12 m) everywhere in L1 (14 x 10 m); recognised only in the same room |
| SMG, suppressed, subsonic | 128 | 59 m | 6 m | As the pistol |
| SMG, suppressed, supersonic | 136 | 103 m | 15 m | |
| Rifle, suppressed (supersonic only) | 138 | 118 m | 25 m | The bullet's crack carries; never quiet |
| Compensator on any | +2 | x 1.15 | x 1.15 | Louder to the sides |

What the suppressor buys in L1: no 112 call and no gunshot reaction outside its identified radius. The guard anywhere
in the building still hears a bang 4.6 times the crowbar's radius and investigates.

### 15.5 Modifications

Each modification is its own model on a real mount point (15.15, art batch W2). Fitted on the bench (15.14); the plan
board's loadout carries the build. Prices pre-M5 come out of the plan budget (section 12, 4,000).

| Weapon | Muzzle | Optic | Under rail | Side rail | Magazine | Stock | Barrel | Ammunition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Replica | none | none | none | none | standard | none | standard, converted | blank |
| Pistol | threaded barrel only | slide plate | yes | none | 15, 24 | none | standard, threaded | FMJ, JHP, subsonic |
| Revolver | none | none | none | none | speedloader | none | standard | LRN, +P JHP |
| Shotgun | none | none | none | none | side-saddle | pistol grip, full stock | sawn-off 30 cm, full 51 cm | 00 buck, birdshot, slug, breaching, bean bag |
| SMG | threaded | top rail | yes | none | 30, 50 drum | folding (built in) | standard | FMJ, JHP, subsonic |
| Rifle | threaded | rail adapter | yes | yes | 30, 40 | folding (built in) | standard 41.5 cm, short 21 cm | FMJ |

| Modification (`ModId`) | Mount | Fits | Changes | Price |
| --- | --- | --- | --- | ---: |
| Threaded barrel | Barrel | Pistol | Enables muzzle devices; +12 mm | 150 |
| Converted barrel | Barrel | Replica | Fires live 9 mm short: wound 1 / 2 / 6, range 10 m, one stoppage every 6th shot (clear 1.5 s); identified as a firearm like any; illegal conversion | 400 |
| Pistol suppressor | Muzzle | Pistol (threaded) | 15.4; recoil x 0.9; +170 mm, concealment one class worse (Concealed to Bulky), draw +0.4 s | 1,200 |
| SMG suppressor | Muzzle | SMG | 15.4; recoil x 0.85; concealment Bulky to Bag | 1,400 |
| Rifle suppressor | Muzzle | Rifle | 15.4; recoil x 0.85; +0.3 kg | 1,600 |
| Compensator | Muzzle | Pistol (threaded), SMG | Recoil x 0.75; +2 dB | 150 |
| Red dot | Optic | Pistol, SMG, rifle | Aimed spread x 0.7; aim time -0.05 s | 400 |
| Weapon light | Under or side rail | Pistol, SMG, shotgun (clamp), rifle | Lit: a watcher with the beam or the player in its cone detects him at range x 1.5 and time x 0.5; T toggles | 250 |
| Visible laser | Under or side rail | Pistol, SMG, rifle | Hip spread x 0.6; "covered" reaches 15 m instead of 10 (15.8); the dot is visible: a watcher with the dot on a surface in view gets it as a stimulus (Investigate) | 300 |
| Light and laser unit | Under rail | Pistol, SMG | Both, one mount | 500 |
| Vertical foregrip | Under rail | SMG, rifle | Recoil x 0.85 | 60 |
| Extended magazine 24 | Magazine | Pistol | 24 rounds; draw +0.1 s; reload +0.2 s | 120 |
| Drum 50 | Magazine | SMG | 50 rounds; reload +1.0 s; +0.9 kg | 300 |
| Magazine 40 | Magazine | Rifle | 40 rounds; reload +0.2 s | 80 |
| Speedloader | Magazine | Revolver | Reload 2.5 s | 30 |
| Side-saddle | Magazine | Shotgun | 6 shells on the receiver: 0.5 s per shell | 60 |
| Full stock and barrel | Stock, barrel | Shotgun | Slots 3, concealment Bag, pellet cone 2.5 deg, recoil x 0.6, range 15 m, 162 dB | 200 |
| Short barrel | Barrel | Rifle | Concealment Bulky (folded), 168 dB, range 30 m, aimed spread x 1.5 | 300 |
| Brass catcher | Muzzle-side bag on the ejection port | SMG, rifle | No casings left | 90 |
| JHP | Ammunition | Pistol, SMG, revolver (+P) | Torso 3; stops at the first partition (15.6) | 2 per box |
| Subsonic | Ammunition | Pistol, SMG | 15.4; penetration unchanged | 2 per box |
| Birdshot | Ammunition | Shotgun | 30 pellets of 0.2 / 0.2 / 0.5; stops at glass | 1 |
| Slug | Ammunition | Shotgun | One projectile 2 / 4 / 6; passes partitions | 1 |
| Breaching round | Ammunition | Shotgun | Contact only (0.3 m): opens a timber door's lock in 1 shot as forced (visible damage); wound only at contact | 3 per round |
| Bean bag | Ammunition | Shotgun | Incapacitates 3 s within 15 m, 0 points; head under 5 m: 2 points | 3 per round |

Pre-M5 every box of ammunition is included with the weapon; the ammunition prices above apply from M5.

| Illegal combination | Why (real) |
| --- | --- |
| Any suppressor on the revolver | Gas escapes at the cylinder gap |
| Any suppressor on the shotgun | None in this market; a pump will not cycle quieter |
| Suppressor or compensator on a pistol without the threaded barrel | Nothing to screw it to |
| Suppressor and compensator together | One muzzle |
| Converted barrel with anything else | The conversion takes no thread or rail |
| Subsonic in the rifle | 7.62 x 39 subsonic does not cycle the action |
| Foregrip and a light or laser on the SMG | One under rail |
| Optic on the revolver or replica | No mount |
| Brass catcher with a suppressor on the SMG | Both hang off the same side; the catcher fouls the can (kept simple: one muzzle-side item) |

### 15.6 Ballistics

| Rule | Value | Why |
| --- | --- | --- |
| Model | Hitscan with penetration | At 360 to 720 m/s a round crosses L1's longest line (14 m) in under 0.04 s, less than 2 frames at 50 fps; hitscan is deterministic and testable |
| Spread | Deterministic: shot n of a burst lands at the golden-angle spiral point n (angle n x 137.5 deg, radius spread x sqrt((n + 0.5) / 8)), pattern restarts after 0.5 s without firing; rotated per seed from M9 | TDD 5: no randomness before M9 seeds |
| Shotgun | 9 pellets, each on the same spiral inside the pellet cone, plus the aim error | |
| Layers | A shot passes at most 2 layers; each layer passed takes 1 wound point off (minimum 1) | |
| People | A handgun or SMG round passes a limb and stops in a torso; a rifle round passes a torso with half its points | Overpenetration hurts the person behind |

| Surface (`SurfaceClass`) | L1 | Handgun, SMG FMJ | JHP | Buckshot | Slug | Rifle |
| --- | --- | --- | --- | --- | --- | --- |
| Laminated glass | Shop windows, counter cases, island, tower, basement pane | Through, a hole | Through | Half the pellets | Through | Through |
| Plasterboard partition | Every interior wall outside the secure wing | Through | Stops | Stops | Through | Through |
| Timber door | Staff, consultation, office, workshop, staff room, stair, utility doors | Through | Through | Half the pellets | Through | Through |
| Hollow steel door | Front door, back door | Through | Stops | Stops | Through | Through |
| Plated steel door | Stockroom, strong room | Stops | Stops | Stops | Stops | Stops |
| Brick | Exterior and party walls | Stops | Stops | Stops | Stops | Stops |
| Reinforced concrete | Secure wing walls, basement walls, every floor and ceiling | Stops | Stops | Stops | Stops | Stops |
| Safe, grille | | Stops | Stops | Stops | Stops | Stops |
| Furniture (veneer case bodies, desk, shelves) | | Through | Through | Half | Through | Through |

| Shot at | Result | Fiction |
| --- | --- | --- |
| A laminated pane | A hole and a crazed disc (radius 0.12 m handgun, 0.2 m rifle and slug, 0.3 m buckshot) that blocks sight; the rest of the pane stays clear. Three hits within 0.5 m: the pane yields to a push (hold E 2 s) as smashed. A shot pane on Z5 trips the glass-break sensor (loud) | Laminated glass holds together and cracks into a web around the hole |
| "Guards see through glass" (13.6) | Holds for every part of a pane outside its crazed discs | |
| A lock, a hinge (steel), a maglock | Nothing opens | Shooting a lock open is a film fiction |
| A timber door at contact with a breaching round | The lock gives as forced (1 shot) | Real ballistic breaching |
| A camera | Destroyed; with the panel powered, video loss reaches the ARC: silent alarm after 5 s | Monitored CCTV reports a dead feed |
| A sensor, the keypad, the panel, the bell box | Tamper: loud alarm when the panel is set and powered | The tamper circuit is always armed |
| A light | Nothing (lights are not perception, 14.8) | |
| A safe | A dent; nothing opens | |

### 15.7 Wounds

No health bar. Every person (player, guard, staff, customer, officer) has wound points from 15.2.

| Points | State | Effect |
| ---: | --- | --- |
| 0 | Unhurt | |
| 1 to 2 | Wounded | Speed x 0.75, no sprint, spread x 1.5, a blood drop every 3 m (evidence, 15.10) |
| 3 | Down | Falls, cannot act; survives |
| any | Unconscious (15.8b) | Lying, cannot act, for the knock-out time; wakes dazed 20 s |
| 4 to 5 | Critical | Falls; dies 600 s after the wound unless paramedics reach him (15.9: the entry team's time + 60 s) |
| 6 or more | Dead | At once |

| Less-lethal | Effect |
| --- | --- |
| Pepper spray (stream in the face within 3 m) | Blinded 30 s (sight range 1 m), screams (Voice 9 m) for 6 s, then coughs (Voice 6 m every 2 s); hands still work: a guard presses his pendant |
| CEW (both probes on the torso within 4.5 m) | Incapacitated (falls) for each 5 s cycle while the player holds fire and the wires stay attached; then dazed 10 s (complies, cannot press anything); cartridge and ID tags left |
| Bean bag | Incapacitated 3 s |

| Armour | Handgun, SMG round, pellet, on the torso | Rifle or carbine round on the torso |
| --- | --- | --- |
| Patrol officer vest, player vest (IIIA) | 1 point | Full points (soft armour does not stop it) |
| Entry team plates | 0 | 1 |

| Player | Outcome |
| --- | --- |
| Wounded | Plays on with the Wounded effects; blood drops are evidence; on a getaway, heat +1 (hospital and DNA risk) |
| Down, Critical | The night ends: Arrested (shot). Whoever shot him is police or an armed guard (15.9a): the police are on their way or there |
| Dead | The night ends: Killed (15.10) |
| Retry | As every outcome: another night at the same shop, heat kept (13.8) |

### 15.8 People under a gun

| Perception | Rule |
| --- | --- |
| Weapon recognised | A watcher whose meter on the player is at least 0.4 while a weapon is in his hand, within 15 m (a camera: its range). Concealed and holstered weapons are not recognised. A replica is a gun to everyone |
| Mask recognised | Staff and the day guard treat a masked man in or at the shop as a weapon recognised |
| Covered | Within the weapon's threat range (firearms 10 m, laser 15 m; CEW 4.5 m; spray 3 m), a clear line, within 10 deg of the player's aim |
| Commanded | G: a shout (Voice, 8 m). Everyone who hears it and has the weapon recognised gets control 1 and obeys: "Down" (prone in 2 s) by default; "Open it" when the player looks at a lock or case within 6 m of a covered member of staff who can open it |
| Startle | 1.0 s frozen after first recognising a weapon, a mask or an identified shot |
| A bang heard, nothing seen (staff by day) | Glass, a hammer blow, a suppressed shot outside its identified radius: the nearest member of staff walks to the doorway it came through and looks; what he sees there is judged by the table below |

| Control | Value |
| --- | --- |
| Gained | Covered, or commanded (control 1) |
| Held | While covered; while in the player's view after a command for 20 s; out of his view 6 s |
| Broken | Control 0 after those times; a shot person in view halves it; a door shut between them ends it |
| Restrained | E for 4 s on a prone, compliant, incapacitated or unconscious person, with restraints: hands tied behind; cannot press a button or a pendant, cannot flee. Gag: E 1 s more on a restrained person (a strip of the same tape, one of the 6): muffled to 2 m |
| Warning shot (an identified shot, nobody hit) | Everyone within 10 m who sees or hears it: control 1 and cowers 30 s; every listener outside 15.4's identified radius reacts as to a gunshot heard |

| Role | Weapon recognised, covered | Recognised, not covered | Control lost | Identified shot, not near | Shot person in view |
| --- | --- | --- | --- | --- | --- |
| Customer | Hands up; obeys | Flees to the nearest exit away from the player if it is closer than him, else cowers | Flees | Cowers, then flees when he is out of view | Flees or cowers (as not covered) |
| Shop assistant (case and till keys) | Hands up; obeys "Open it" (case 4 s, till 3 s) | Presses the till button within 1.5 s if within 1.5 m of it, else retreats to the staff zone and presses the office one | Presses the nearest button when unobserved | Presses, then hides in the staff zone | As not covered |
| Jeweller | Obeys | Workshop bench button, or shuts himself in the stockroom | Presses | Presses | As not covered |
| Manager (secure cards) | Obeys "Open it" (card doors 2 s) | Shuts himself in the office and presses the desk button | Same | Same | Same |
| Day guard (unarmed, pendant) | Obeys | Pendant (silent, 1.0 s), backs out of the front door to the street | Pendant | Pendant, out to the street | Same |
| Night guard (unarmed, pendant) | Obeys | Pendant (silent, 1.0 s), flees by the nearest exit not past the player, and does not chase | Pendant, flees | Pendant, flees | Same |

A fleeing guard opens an exterior door: an armed Z1 trips at once and Z2 starts its delay (13.3), so a guard who flees
from a gun usually sets the siren off. This replaces 13.13 #16 only for flight from a weapon (13.6: a chase already
takes him through one).

| Alarms people raise | Rule |
| --- | --- |
| Hold-up buttons (day; L1: sales counter, office desk, workshop bench) | Silent, class Armed; pressed only by staff, only when uncovered and not looked at by the player |
| Pendant (both guards) | Silent, class Armed when he recognised a weapon or a shot. A real lone-worker device, two automatic alarms: man-down, lying (prone, Down, Unconscious, incapacitated, restrained prone) for 45 s; no-motion, the device still for 90 s, then 15 s of vibration a conscious wearer cancels by moving, then the alarm (105 s). Both silent; class Burglary unless the night is armed already |
| Checks | Every 120 s, answered on the device (15.8d) |
| Taking the pendant | E for 2 s on a restrained, compliant or unconscious guard: off his belt into the player's pocket. It still reports no-motion (quiet only while the player carrying it moves at least once every 90 s; left on a table it alarms at 105 s) and still asks for each check (15.8d): the player answers it or it alarms |
| What each state of the guard does to the pendant | Knocked out, lying: man-down at 45 s. Restrained prone: man-down at 45 s. Restrained seated: no-motion at 105 s. Pendant taken and carried by a moving player: nothing. Pendant taken and left: 105 s after it was put down |
| Hostages | 15.8a |

### 15.8a Hostages (decided by Jayme, 26-11-2026)

| Rule | Value | Fiction |
| --- | --- | --- |
| Who | Any person who complies or is restrained: staff, customers, the day guard, the night guard. Never an officer | Officers come in pairs, armed |
| Take | Hold E 1.5 s within 1.0 m of a compliant, prone or restrained person, with a one-hand weapon drawn (replica, pistol, revolver, CEW, spray, hammer). Long guns need both hands: no hostage | An arm round the neck or a grip on the collar, the gun at his head |
| Held | The hostage stands 0.4 m in front of the player, facing where he faces; the player walks 1.0 m/s, no sprint, no crouch, no tools, no interact but "Open it" through the hostage (doors and locks the hostage can open) and release | A held person is dead weight and a door the robber cannot open himself |
| Secured | Put down (E 1 s) in a room: restrained and gagged hostages stay; a hostage who is not restrained is a compliant person (15.8 control times) and flees towards the police when control breaks | |
| Release | E 1 s while held, or walk away from a secured one: he goes out by the nearest exit with his hands up. Each released hostage tells the police where the player is, how many he holds and whether he is armed | |
| Several | One held, any number secured | |

| Human shield (decided by the fiction) | Rule |
| --- | --- |
| Is it in | Yes, as the police rule makes it: an officer never fires when any person other than the player is within 0.5 m of his line of fire (15.9). A hostage held in front is such a person; no special case |
| What it covers | The hostage's body (shoulders 0.45 m wide, 0.4 m in front): the player's torso is covered from the front; his head shows over the hostage's head from 6 deg off his facing, his flanks from 40 deg |
| The exception | Entry team only: a precision shot at the player's head at up to 10 m, when at least half of it is clear of the hostage and the player is aiming at the hostage or an officer (real hostage-rescue rule) |
| What it does not do | Stop the patrol officers following him at 5 m, the roadblocks, or the van refusing the hostage |

| Police response to a hostage (barricade) | Rule |
| --- | --- |
| Declared | When the police learn of a hostage: an officer sees one held or secured, a released or fleeing hostage reaches them, a report raised after a hostage was taken (button, pendant, 112), or the player shouts at an officer while holding one |
| Containment | From the declaration nobody enters (patrol or 3A) until: a hostage is harmed (shot, struck, knocked out) after the declaration: the nearest team goes in within 10 s; the deliberate entry at declaration + 600 s (x 0.75 at heat 3); every hostage released (armed class resumes: 3A enters at its time or release + 60 s, whichever is later) |
| Negotiator | Calls the shop phone (sales counter) at declaration + 60 s, then every 120 s. Answering (E, hold the line 10 s) moves the deliberate entry 120 s later, at most 3 times (+360 s) |
| Roadblocks | At declaration + 60 s (or stage 2, whichever is later) every road out is closed: a drive-off after that is Arrested at the roadblock |
| Leaving with a hostage | Officers hold fire, keep challenging and follow at 5 m. The van will not take a hostage (the driver refuses: kidnapping); the player must release him at the van, and the 15.9 rules then apply. Before the roadblocks, a drive-off seen by an officer is Identified |
| What it buys | Time inside (no entry) and passage past stage 1 officers before the roadblocks; never a clean way out |

| Hostage cost | Value |
| --- | --- |
| Heat | +2 once per night when anyone is taken; the outcome is Identified if any officer saw the player |
| Payout | Violent take x 0.6 (15.10) |
| A hostage harmed or killed | 15.10 wound and killing rows; immediate entry |

### 15.8b Melee and knock-outs (decided by Jayme, 26-11-2026)

| Blow (F; left mouse with nothing in hand) | Reach | From behind, unaware | Face to face, or aware | Noise (blow, fall) | Wound | Out |
| --- | ---: | --- | --- | --- | ---: | ---: |
| Fist | 1.0 m | First blow: dazed 3 s (knees buckle, cannot act); a second within those 3 s: knocked out | Staggered 1 s; then he reacts as aware (pendant, flight, the button) | 2 m, 4 m | 0 | 30 s |
| Weapon butt (any firearm drawn) | 1.0 m | Knocked out | Staggered 1 s, Wounded | 2 m, 4 m | 1 | 60 s |
| Crowbar (equipped) | 1.2 m | Knocked out | Staggered 1 s, Wounded | 3 m, 4 m | 2 | 90 s |
| Club hammer (drawn) | 1.0 m | Knocked out | Staggered 1 s, Down | 3 m, 4 m | 3 | 120 s |
| CEW drive-stun (contact) | 0.5 m | Pain 2 s, no knock-out | Same | 3 m | 0 | |
| Any blow on an unconscious, down or restrained person | 1.0 m | Adds the blow's wound points; at 6: Dead | | as above | as above | |

| Rule | Value | Fiction |
| --- | --- | --- |
| Unaware | His meter on the player below 0.4 and the player inside the 120 deg arc behind him (the card lift's rule, 13.14) | You cannot knock out a man who sees you coming |
| Chance | Deterministic: the table is the outcome (TDD 5, no randomness before M9). From M9 a seed varies only the time out (x 0.75 to 1.25) | |
| Falling | 4 m noise on a hard floor; laid down quietly instead if the player holds E during the blow (catch, 2 s, silent) | |
| A second knock-out | +1 wound point whatever the blow (repeated head injury) | |
| The clock (decided by Jayme: "they wake up after a while, so you have to hurry") | The times out of the table, fixed per blow; 10 s before waking he stirs: moves and groans (Voice 3 m), seen on sight. No HUD timer: the player reasons from what he hit him with and watches for the stir | |
| Waking, free | Dazed 20 s (cannot act), then he knows he was attacked: the night guard presses his pendant (armed if he saw a weapon or there is blood) and flees; a radio guard calls it in (15.8d); staff press a button | |
| Waking, restrained, not gagged | Shouts for help every 5 s (Voice 12 m); hands behind him: no button, no pendant | Tied is not silent |
| Waking, restrained and gagged | Muffled calls and struggling every 5 s (Voice 2 m, 3 m) | |
| What he remembers | The attacker's face only if he saw it unmasked before the blow (meter at least 0.4); that he was attacked, always | |
| Blood | Weapon butt, crowbar and hammer blows bleed (15.8c); fists do not | |
| Officers | Can be struck from behind like anyone; they work in pairs, so the partner reacts as to a weapon recognised | |

### 15.8c Bodies and blood (decided by Jayme, 26-11-2026)

| Carrying and hiding | Rule |
| --- | --- |
| Lift | Hold E 2 s on an unconscious, down, restrained or dead person: over the shoulder |
| Carrying | 1.6 m/s, crouched 1.0 m/s, no sprint, no weapon, tool or interact except doors by hand; stride noise + 2 m; a bleeding person leaves a drop every 1 m |
| Put down | E 1 s, silent; dropped while running: 4 m |
| Hide | Put down inside a hiding spot (13.7) whose stance fits (standing: the staff locker; crouching: the desk knee-hole, the consultation table, the storage racking, the bins). The spot holds one: the player cannot hide there as well. A hidden person is concealed by the 13.7 rule: seen only by an eye within 1.0 m of the opening or by a check |
| Seen (decided by Jayme: "other guards simply see knocked-out guards lying there") | A person lying unconscious, down, restrained or dead is noticed on sight, at once, by every guard, officer and member of staff (the `Sight` cone and range, no meter) and by a monitored camera (panel set: silent alarm after 2 s). Reaction at once: a guard radios or presses (armed when there is blood or a weapon) and flees or takes cover; staff press a button; officers treat it as armed. Hiding the person is the only way to keep him unseen |
| Found in a spot | A hidden person is seen only by an eye within 1.0 m of the spot's opening or a check; the entry team checks every spot and finds every hidden person |

| Blood (a physical consequence, decided by Jayme) | What it is | Size | Noticed from |
| --- | --- | --- | ---: |
| Wound on clothing | A dark wet patch at the hit's zone, growing over 10 s (on the character models when they exist; on the greybox capsule a decal) | 0.1 to 0.3 m | with the person |
| Spatter | On the surface behind a person hit, within 1.5 m along the shot; on the floor under him | 0.2 m handgun, 0.4 m rifle, slug or buckshot at under 5 m; 0.15 m a weapon blow | 8 m |
| Pool | Under a Down, Critical or Dead person, spreading over 30 s | 0.6 m Down, 1.0 m Critical, 1.2 m Dead | 15 m |
| Trail | A drop every 3 m from a Wounded person who moves, every 1 m from a Critical one or a carried bleeding one; smears where a bleeding person was dragged off his pool | 0.05 m drops | 4 m |
| Footprints | The player who steps through a pool leaves 5 prints over the next 4 m, fading | | 3 m |
| Bloodied player | Struck or shot someone within 1.5 m, or carried a bleeding person: his clothes are marked for the night. Anyone who sees him within 6 m treats it as a weapon recognised; an officer as an armed suspect (a challenge) | | 6 m |
| The player's own blood | Left at the scene when he is wounded: DNA, heat +2 | | 4 m |
| Never | Dismemberment, gibs, exaggerated sprays, slow motion, kill cams, a camera that lingers; no cleaning blood away | | |

### 15.8d Checks: the radio net and the lone-worker device (decided by Jayme, 26-11-2026)

Jayme: "they communicate with each other, so when one does not answer they already know what is going on." Guards are
checked on a fixed schedule; a missed answer means a guard in trouble, without anyone having seen anything. Game scale:
real sites check every 15 to 30 minutes; a night here lasts minutes, so the interval is compressed with the night, like
the guard's lap. This absorbs the earlier pendant timing: man-down and no-motion (15.8) stay as the device's automatic
alarms; the checks come on top.

| Rule | One guard (L1: his lone-worker device and the ARC) | Several guards (L2, L3: radio net and the control room) |
| --- | --- | --- |
| Interval | Every 120 s from the night start (t = 120, 240, ...): the device vibrates, he presses OK | Every 120 s the control room calls each guard by name, 10 s apart in a fixed order |
| Grace | 20 s to press | 15 s to answer |
| A miss | The ARC calls the device's voice line; no answer: silent alarm "lone worker not responding" at check + 20 s (class Burglary; Armed if the night is armed already) | Two more calls (15 s); then the nearest guard is sent to the missing guard's last reported position (Respond, 3.2 m/s), every guard goes vigilant (13.6), and the control room raises a silent alarm (Armed) if the missing guard is not answering within 60 s or is found lying |
| What the player can scout | He lifts the pendant to his chest and presses at each check, seen through the shop window from the 13.14 pavement slot; the lone-worker card on the staff room board: "Check-in every 2 minutes, on the even minute" | The roll call heard from any guard's radio within 3 m; the schedule and the night's call word on the security office board |
| Answer or spoof | With his pendant in the player's pocket: E when it vibrates (HUD caption "The pendant vibrates") counts as his OK | With his radio: an answer with the night's call word passes; a wrong or no word is answered by a stranger: the nearest guard is sent at once, no grace |
| Timing a knock-out | Just after a check: 120 s until the next, plus the 20 s grace | Just after his call: 120 s, plus 15 s |
| A guard who is free and conscious | Always answers (the M4 guard: no change to his round or to route A) | Same |
| Automatic, whatever the checks | Man-down 45 s, no-motion 105 s (15.8) | Radios have neither |

| What a knocked-out guard costs (L1) | Alarm at |
| --- | --- |
| Left lying, pendant on him | Man-down, 45 s after he fell |
| Pendant taken and carried, nobody answers the next check | That check + 20 s |
| Pendant taken, carried, every check answered | None until he wakes (fist 30 s, butt 60 s, crowbar 90 s, hammer 120 s, +20 s dazed): then his shouts if tied without a gag, nothing if gagged |
| Restrained seated, pendant on him | No-motion, 105 s after he was tied (he cannot reach it to press OK either: the next check + 20 s if sooner) |

### 15.9 Guards and police with weapons

| Who | Armed | Why (Benelux) |
| --- | --- | --- |
| Night guard, day guard (L1) | No: torch, pendant | Private security in retail is unarmed by law; armed guards are a level property (15.9a) |
| Staff, customers, keyholder | No | |
| Patrol officers | 9 mm pistol (JHP), holstered; vest | Every Belgian and Dutch patrol officer carries one |
| Entry team (armed response, stage 3A) | Carbines 5.56, pistols, one ballistic shield, plates and helmets, distraction devices | Called for an armed incident; arrives later, goes in hard |

| Incident class (`IncidentClass`) | Set by | Stage 1 | Stage 2 | Stage 3 |
| --- | --- | ---: | ---: | --- |
| Burglary | Every 13.2 alarm | 60 s | 150 s | 240 s: patrol entry team with the keyholder (13.5) |
| Armed | A hold-up button, a pendant press after a weapon or shot, a camera recognising a weapon (panel set), a 112 call, video loss during an armed incident, a guard finding armed evidence (15.10) | 45 s | 120 s | 300 s: armed response team (3A) |

| Upgrade during a burglary night | Rule |
| --- | --- |
| Stages not reached | Arrive at the earlier of their burglary time and (upgrade time + armed time) |
| Stage 3 not started | Becomes 3A at (upgrade time + 300 s): officers do not go in before it |
| Stage 3 already inside | The patrol team stays and takes armed posture; 3A arrives at upgrade + 300 s |
| Heat 3 | Every time x 0.75 (13.1) |

| Example, from a quiet night | First signal | Stage 1 | Stage 2 | Entry |
| --- | --- | ---: | ---: | ---: |
| Crowbar on a secure door at t = 100 s (13.5) | 100 | 160 | 250 | 340 (patrol) |
| One unsuppressed shot at t = 100 s, guard on his round | 101 (pendant) | 146 | 221 | 401 (3A) |
| Same, the guard restrained and his pendant taken | 140 (112 call) | 185 | 260 | 440 (3A) |
| Suppressed subsonic shot at t = 100 s, guard 8 m away and no opening near | none | | | Guard investigates a 55 m bang |

| Officer posture (armed class) | Enter | Does |
| --- | --- | --- |
| Contain | Arrives at stage 1 or 2 | Pistol drawn, takes the cover point of his post (`PolicePost.cover`), does not enter, watches his exit |
| Challenge | Sees the player with a weapon in hand, or a player in armed class with hands not empty | "Police! Drop it!" (Voice 15 m), aim held; 2.0 s to comply |
| Engage | The player aims at an officer or anyone else (within 15 deg, 25 m), fires, or still holds the weapon 2.0 s after a challenge while facing within 45 deg of an officer; never with another person within 0.5 m of the line of fire (15.8a) | Fires pairs: 2 shots 0.25 s apart, 0.8 s between pairs, reaction 0.6 s (3A: 0.35 s), spread 1.5 deg (3A: 0.6 deg), until the player is down, the weapon is out of his hand or the line is lost |
| Arrest | The player has no weapon in hand, or surrendered | 13.5; armed class: they close in pairs, 3 s after he kneels |
| Never | Shoot an unarmed, a surrendered or a fleeing player whose weapon is not pointed at anyone | Proportionality (Belgian law, ECHR art. 2) |

| Surrender | Rule |
| --- | --- |
| Input | Hold X 1 s: the weapon drops, he kneels, hands on his head |
| Effect | Officers stop firing at once and arrest him; Arrested (13.8) |
| Unarmed player in armed class | "Police! Show me your hands!": empty hands, the 13.5 arrest; running: a chase, never a shot |

| Entry team 3A | Value |
| --- | --- |
| Size | 4: shield and pistol first, three carbines |
| Entry | The front door, after the keyholder unsets the panel; room graph order from the showroom as 13.5 |
| Pace | 2.0 m/s between rooms; a distraction device into an unseen room before entering when the suspect is armed (player within 6 m: blinded 3 s, deaf 3 s; 170 dB, level-wide) |
| Hiding spots | Checked 1.5 s each (13.7) |
| Paramedics | Behind the team, 60 s after it enters, from room to room |

### 15.9a Armed guards, a property of the level (decided by Jayme, 26-11-2026)

Not in L1: a small jeweller has no armed guard (Jayme: too simple a place), and Belgian law arms private security only
for cash in transit and licensed high-value guarding.

| Level | Armed guards | When | With | Why the fiction supports it |
| --- | --- | --- | --- | --- |
| L1 Jeweller | None | | | Retail guards are unarmed by law |
| L2 Private bank | The cash-in-transit crew, 2 | The weekly delivery window only (8 minutes, at a time scouted by day: the armoured van at the loading bay); the bank's own guards stay unarmed | 9 mm pistol, vest, radio to their dispatch, the cash cases | Cash in transit is the one private security job the law arms everywhere in Benelux |
| L3 Auction house | Close protection for the top lot, 2 | Event night, from the viewing to the lot's return to the vault | 9 mm pistol, vest, radio | A licensed armed guard for a high-value lot is what the insurer asks |

| Rule | Armed guard | Police (15.9) |
| --- | --- | --- |
| Fires when | The player aims at him or at another person within 15 m, or fires. Never on a challenge alone | Also 2.0 s after a challenge not complied with |
| Challenge | "Security! Drop it!", aim held, takes cover | "Police! Drop it!" |
| Fleeing player | Never fires; does not leave his post area; radios | Never fires at a fleeing holstered player; chases an unarmed one |
| Unarmed player | Detains him by hand at 1.3 m (as the M4 guard's arrest) and hands him over | Arrests |
| On a threat | Cover, radio (silent alarm, class Armed), protects the asset (stays by the cases or the lot) | Contain, then entry |
| Radio net | On the 15.8d net with the level's other guards | Their own |
| Reaction, spread, armour | 0.8 s, 2.0 deg, soft armour | 0.6 s (3A 0.35), 1.5 deg (0.6), soft armour (plates) |
| A hostage in the line | Holds fire (the same 0.5 m rule) | Same |
| Built | With L2 (M7) and L3 (M8) on the police engage code (TDD 8f.5) | M12 |

### 15.10 Alarms, evidence, outcome and heat

| 13.1 ladder, new transitions | Trigger |
| --- | --- |
| below Alarm to Alarm | A silent armed report: hold-up button, pendant, camera recognising a weapon while the panel is set (remote monitoring; meter 0.4, not 1.0), 112 call, video loss, man-down |
| any | `ArmedIncident` flag set (15.9 table); the ladder's rungs are unchanged |
| Police 3 | Means the 3A team in armed class |

| 13.2 alarm kinds, new sources | Kind | Class |
| --- | --- | --- |
| Hold-up buttons, day guard pendant | Silent | Armed |
| Night guard pendant on a weapon, a shot or man-down | Silent | Armed (man-down alone: Burglary) |
| Camera recognising a drawn weapon, panel set (night) | Silent | Armed |
| Video loss (a camera shot) | Silent | as the night's class |
| Tamper (a sensor, keypad, panel or bell box shot) | Loud | as the night's class |
| 112 call (15.4) | Silent | Armed |
| Missed check, lone worker (15.8d) | Silent | Burglary, or the night's class |
| Missed check on a radio net, guard found lying (15.8d) | Silent | Armed |
| Monitored camera seeing a person lying (15.8c), panel set | Silent | Armed |
| A tied, ungagged person's shouts heard by a guard or staff | as evidence (15.8c) | |

| Evidence (13.6 anomalies) | Noticed from | Strength | Guard |
| --- | ---: | --- | --- |
| Casing, spent CEW cartridge or ID tags | 4 m | Strong | Search and pendant (13.6) |
| Bullet hole (wall, door, furniture) | 6 m | Strong, armed | Pendant (armed), flees (15.8) |
| Crazed glass | 8 m | Strong, armed | Same |
| Blood drops, trail, footprints | 4 m (footprints 3 m) | Strong | Search and pendant |
| Spatter | 8 m | Strong, armed | Pendant (armed), flees |
| Blood pool, a wounded, down, unconscious or dead person | 15 m | Strong, armed | Pendant (armed), flees |
| A restrained person, a hostage | 15 m | Strong, armed | Same (the victim tells him) |
| A bloodied player | 6 m | Weapon recognised (15.8c) | 15.8 |
| A dropped weapon | 6 m | Strong, armed | Same |

| 13.8 outcome additions | Condition | Payout | Heat |
| --- | --- | --- | ---: |
| Killed | The player died | 0 | +3 |
| Killing | Anyone else died (Dead, or Critical not reached in 600 s), whoever shot | 0: the fence will not touch it | set to 5 |
| Arrested (shot) | Down or Critical, then arrested | 0 | +3 |

| Heat modifiers (added to the 13.8 row, capped at 5) | Heat |
| --- | ---: |
| A weapon recognised by anyone (armed class) | +1 |
| Shots identified by anyone, or a 112 call | +1 |
| Each person wounded, down or critical | +1 |
| Anyone restrained, sprayed, tased, struck or knocked out (violence, once per night) | +1 |
| A hostage taken (once per night) | +2 |
| The player's blood left at the scene (DNA) | +2 |
| The player wounded and drove off | +1 |
| Unmasked and seen (meter at least 0.4, people within 6 m, cameras in range) during an armed act or in the 120 s before it | The Identified row (+3) instead of Clean, Hot or Pursued |

| Payout | Rule |
| --- | --- |
| Armed class, or any violence (15.10 violence row) | Take x 0.6: robbery stock taken with a gun or with violence is on every trade alert list and in the news by the evening (applies now; M5's fence rate multiplies it) |
| Killing | 0 |

### 15.11 Day phase

| Carry on a day visit | Rule |
| --- | --- |
| First visit | Nothing (section 12) |
| Back to scout from the board | Concealed and Bulky items of the current plan come along; Bag items do not |
| Printing (Bulky, 15.3) | Seen by staff: hold-up button when unobserved (silent, armed). The visit ends as Reported: heat +2, intel kept, the plan's weapon is known to the police (the face is on the showroom camera) |
| Drawing on a visit | The visit becomes a day run in place (below), unplanned: no mask on, the van on the street bay |

| Day run (the armed robbery) | Rule |
| --- | --- |
| Choice | Plan board: approach Night (sections 12, 13) or Day |
| Start | On the street at the front door as a customer, at t = 0 of the day routine table (`docs/LEVEL_JEWELLER.md`); the six people of the day pass |
| Entry | The front door (open by day); the rest of the building as by day |
| Loadout | 4 slots as at night; plus mask and restraints (0 slots) |
| Getaway | A known spot, engine running |
| State | `HeistState` runs in the Day phase: alarms, police (armed class from the first report), outcome and heat as at night; staff and customers are the watchers |
| Ends | Drive off or arrest (or 15.10) |

| Day stock (where the night's stock is by day) | Value | Opened by |
| --- | ---: | --- |
| 3 jewellery trays: west counter case, east counter case, display island | 36,000 | The assistant's keys ("Open it", 4 s), hammer (3 blows, 1.8 s, then reach in), crowbar (1.5 s), pick (6 s) |
| 2 watch boxes: display tower | 8,000 | Same |
| Window display piece | 1,500 | As at night (showcase lock; grille up by day) |
| Till | 2,000 | The assistant ("Open it", 3 s) or crowbar 2 s |
| Cash box, office desk | 1,500 | Office door (manager's card, or the night's tools) |
| Gold bar case, strong room shelf | 8,000 | Workshop, stockroom and strong room doors (manager's card: "Open it", 2 s each) |
| Total | 57,000 | Blind cap 25% = 14,250 |

The safe is empty by day (its trays are in the cases). At closing the stock goes back to the safe and the strong room
(LEVEL_JEWELLER "References"): the intel record of a tray seen in a case by day says so, and the intel consistency test
(M3.09) gains that one rule.

| Mask and identity | Rule |
| --- | --- |
| Mask | Hold M 1.5 s, on or off; a masked man at or in the shop is a weapon recognised (15.8) |
| Cameras | Record by day and night; the ARC keeps the footage |
| Identified | 15.10 last row. Putting the mask on before the door means the day guard (6.3, 0.7, 1.3 m from it) and anyone facing the door react at once; putting it on inside means the showroom camera (70% of its sweep on the door) and the faces in the room have him unmasked within 120 s |

| Day run timeline, planned (target, measured at the gate) | s |
| --- | ---: |
| Mask on in the side passage, out of every camera and face | 0 to 2 |
| In by the front door, the weapon up on the day guard at 1.3 m: covered before his pendant (startle 1.0 s + 1.0 s) | 2 to 3 |
| Command at once: the shout (8 m) reaches the till, 6.9 m from the door; everyone who has recognised the weapon goes prone | 3 to 5 |
| The day guard restrained, his pendant taken (4 + 2 s) | 5 to 11 |
| Hammer on the three counter cases and the tower: 4 x (1.8 s + 0.5 s reach + about 2 s walk), a new command every 20 s | 11 to 29 |
| The blows (17 m) reach the workshop and the office as bangs: the jeweller and the manager come to the staff door to look; seen uncovered, the first presses his button: the first report | about 20 |
| Out, round to the side street bay, drive off | 29 to 40 |
| Stage 1 (armed class) | about 65 (report + 45) |

By day the cameras record and nobody watches them live (the ARC monitors only while the panel is set): they identify,
they do not report.

### 15.12 Getting and keeping weapons (M5 hooks)

| Rule | Pre-M5 (M12) | M5 |
| --- | --- | --- |
| Source | Bought for the night from the plan budget, through Oskar | A dealer contact in the hideout shop; a stash keeps what was bought |
| Prices | 15.2, 15.5 | Same table, tuned by the M5.01 economy model |
| Replica | Dealer, 300 | Also a sports shop, 150, sold against ID: a replica left at a scene or traced makes the player Identified |
| Serial numbers | Every firearm has one; fired in a run (bullets stay in walls and people) or left behind, it is hot for the session | Hot is kept in the profile |
| Hot weapon | Carried into a later night and arrested: heat +1 | The dealer buys clean weapons back at 30%, refuses hot ones; a hot one is dumped (lost, free) |
| Modifications | Bought with the build per night | Kept on the weapon in the stash; the bench is in the hideout |
| Fence | Armed take x 0.6, killing 0 (15.10) | The fence rate multiplies both |
| Crew | No armed crew | No gunman role: a second armed AI is out of scope (15.19) |

### 15.13 First-person handling

| Action | Input (`InputFrame`) | Rule |
| --- | --- | --- |
| Draw, holster | 1 to 4 (`equip`), as tools | 15.2 times; a drawn weapon puts the equipped tool away |
| Aim | Right mouse hold (`aim`) | 15.2; aimed walk x 0.6 |
| Fire | Left mouse (`fire`, `fireHeld`) | Semi per press; auto while held |
| Reload | R (`reload`) during play; R stays "retry" on the end screen | Partial and empty times 15.2; a partial magazine is kept |
| Fire mode | B (`fireMode`) | SMG, rifle |
| Light, laser | T (`light`) | |
| Command | G (`command`) | 15.8 |
| Mask | Hold M 1.5 s (`maskHeld`) | |
| Surrender | Hold X 1 s (`surrenderHeld`) | |
| Restrain, take pendant, take cartridge | E on a person (existing `interact`, `interactHeld`) | 15.8 |
| Strike | F (`melee`); left mouse with nothing in hand | 15.8b |
| Take or release a hostage, lift, put down | Hold E on a person (`interactHeld`) | 15.8a, 15.8c |

| Malfunction | Rule |
| --- | --- |
| Factory weapons | None: a modern gun does not jam in one heist |
| Converted replica | Stoppage on every 6th shot; clear with R in 1.5 s |
| Empty | Dry click (0.5 m); R reloads |

Viewmodel until the animation assets exist (the owner placed animation later): the weapon model alone, no arms, moved
by code: draw rises 0.25 m from below in the draw time, aim lerps to the sight line, recoil is a spring kick, reload
dips 0.15 m and rolls 30 deg while the magazine model travels out and in on a code path. People until the characters
exist: a knocked-out capsule tips over in 0.5 s; a carried one rides the player's shoulder transform; a hostage capsule is
moved by code 0.4 m in front. Labelled in-repo placeholder.

| Animation set needed (depends on the animation milestone) | Per weapon | Notes |
| --- | --- | --- |
| First-person arms | Draw from holster, coat, bag; holster; idle; walk; sprint (lowered); aim in and out; fire per mode; reload partial and empty; revolver speedloader; shell load and pump; stoppage clear; fire mode; light toggle; command gesture | Rig shared with the tools set (M6.06) |
| First-person, no weapon | Mask on and off; restrain (ties and tape); take pendant; surrender (drop, kneel); fist, butt, crowbar and hammer blows; catch a falling person; lift, carry, put down; take, hold, walk with and release a hostage | Carrying and holding need the rigged characters |
| NPC | Hands up, prone, cower, flee, press a button, be restrained, sit tied, startle, blinded, tased fall, wounded limp, down, dead (ragdoll needs the rigged characters); dazed, knocked out, waking; carried over a shoulder; held as a hostage and walking in front; released, hands up | Characters batch |
| Police | Draw, aim, cover behind a car and a doorway, challenge, fire pairs, shield walk, stack and enter, throw a distraction device, kneel and cuff | |

### 15.14 UI

Detail and element names in `docs/UI_STYLE_GUIDE.md` 6.10 to 6.12.

| Element | Rule |
| --- | --- |
| HUD weapon block | Bottom right: weapon name, rounds in the magazine / spare (mono), fire mode, a chambered dot; no hit marker, no kill confirmation |
| Crosshair | Hip: the 4 px dot; aimed: none (the sights) |
| Status | Masked, Wounded (amber) in the status block; no health bar |
| Prompts | "G Get down", "G Open it", "E Restrain (4 s)", "E Take pendant", "F Strike", "Hold E Lift", "Hold E Take hostage", "E Release" at the crosshair when they apply |
| People | No icons over heads: control reads from posture (hands up, prone, tied) |
| Bench | Screen at order 100 from the loadout and the plan board: the weapon model on a bench, mount points as brass hotspots, options with stat deltas and prices; illegal options disabled with the reason |
| Plan board | Approach Night or Day; new markers: hold-up button (red), cover point (red), mask point (marker); a risk panel that states, for the chosen loadout, what one shot costs in police seconds (15.9) |
| End screen | The 15.10 lines: who was hurt, heat by cause, the armed payout factor |

### 15.15 Level 1

L1 shows everything the player has: every weapon of 15.2 and every modification of 15.5 is buyable on its plan board
(budget 4,000), fitted on the bench, carried, drawn, fired and judged on L1, each with its own Blender model (art
batches W1 to W4, `docs/briefs/M7-art-batches.md`).

| Person (L1) | Armed | Does |
| --- | --- | --- |
| Night guard | No | 15.8 row; can be knocked out, restrained, carried, hidden and taken hostage; pendant with man-down and no-motion; the lone-worker card on the staff room board says so ("Lone worker: pendant, man-down 45 s, no-motion 90 s; check-in every 2 minutes, on the even minute"), read by day at 2.5 m beside the rota |
| Day guard | No | At the door post (6.3, 0.7); pendant |
| Shop assistant | No | Till and consultation; carries the case and till keys on a wrist coil (seen at 2.5 m by day: "keys on her wrist") |
| Jeweller | No | Bench button |
| Manager | No | Desk button; level 2 card on a lanyard |
| Customers A, B | No | Flee or cower |
| Officers, entry team | 15.9 | Posts of 13.5 plus a cover point each; 3A by the front door |

| L1 data (level package) | Change |
| --- | --- |
| Surfaces | `SurfaceClass` on every wall, door, pane, floor and case by the 15.6 table |
| Hold-up buttons | Sales counter under the till, office desk, workshop bench (`PanicButton`, day only); intel at 2.5 m from the staff side |
| Day stock | 15.11 rows as day-run pickups (`PhaseGroup` Day, enabled only in a day run); in a recon visit the cases are seen, not opened |
| Police | `PolicePost.cover` for each post; a 3A entry post at the front door |
| Notice | The lone-worker card on the staff room board |
| Shop phone | On the sales counter: the negotiator calls it (15.8a) |
| Hiding spots | The five of 13.7 also take a person (15.8c) |

| Tutorial (`docs/TUTORIAL_L1.md` 10) | Rule |
| --- | --- |
| What it teaches | Route A stays the taught route. Weapons are shown, never taught as the way: Oskar speaks when the player picks, fits, draws or fires one, and each line states the price in the fiction |
| Lines | P5 a weapon in the loadout; P6 the bench; NW1 a weapon drawn at night; NW2 a shot fired; NW3 armed police; NW4 a knock-out; NW5 a hostage taken; NW6 the negotiator calls; DW1 a weapon printing on a visit; DW2 a day run started |
| Acceptance | T1 unchanged (the guided bot never picks a weapon); T9 to T12 (TUTORIAL_L1 10) |

### 15.16 What each obstacle yields to with a weapon (13.10)

| Obstacle | With a weapon | Class | Price |
| --- | --- | --- | --- |
| Entry contact (Z1, Z3, Z4) | Nothing; a shot pane on a contact trips it | | |
| Back door delay (Z2) | Nothing | | |
| Glass-break (Z5) | Shooting the pane trips it, and it does not open (three hits and a push) | Force | Slower and louder than a smash |
| Secure door report (Z6) | By day the panel is unset: the manager opens the doors under the gun with his card | Force (on people) | Armed class, heat +1, take x 0.6 |
| Seismic (Z7) | Nothing; by day the safe is empty | | |
| Maglock | Nothing | | |
| Grille | Nothing | | |
| Camera (silent) | Shoot it: video loss, silent alarm in 5 s | Force | Worse than the power cut |
| Timber card doors (staff, office, workshop) | Breaching round, 1 shot | Force | Level-wide shot, 112 call, armed class |
| Night guard | Knock him out from behind (fist twice, butt, crowbar, hammer) and take his pendant inside 45 s, keep moving and answer his checks (15.8d); cover, command, seat, restrain, take the pendant (his route and the lone-worker card); CEW from 4.5 m and restrain; spray (he presses his pendant); take him hostage; shoot him | Force | Violence: heat +1 or more; take x 0.6; a hostage +2; a death fails the night |
| Day staff and day guard | Cover and command, restraints, the buttons out of reach | Force | Identified if unmasked |
| Police perimeter | A hostage held in front: past stage 1 officers before the roadblocks, and Identified; otherwise nothing: armed officers fire on an armed player who aims or does not comply | Force | Heat +2 and Identified; Arrested (shot) or Killed |

| Target (L1) | Weapon method | Classes before | After |
| --- | --- | ---: | ---: |
| Window display piece | Day run (grille up by day) | 4 | 4 |
| Cash box | Day run: manager opens the office | 3 | 3 |
| Watch boxes | Day run: the tower | 3 | 3 |
| Gold bar case | Day run: manager's card through three doors | 3 | 3 |
| Jewellery trays | Day run: the counter cases | 3 | 3 |

Weapons add the method (and the day run as a second heist on the same building) to the force class every target
already has: no class count changes, and the solver's rule "no quiet full take without a scouted fact" must still hold
with weapons in its tool set (15.17 W6).

### 15.17 Gates (M12)

Measured with everything live, by bots that act only on what a player perceives (`PlayerSenses`), as 13.14.

| # | Statement | Measured by | Pass |
| --- | --- | --- | --- |
| W1 | An unplanned armed night ends far worse than a planned quiet one | Every 13.12 blind run again with a pistol (and once with a CEW) added within 4 slots; the bot draws at first notice instead of fleeing, takes what it reaches, flees at a siren, a chase or Police 1 | Best take <= 13,750 (25% of 55,000), and every run where the weapon was recognised ends with heat gained >= 2 and payout x 0.6; route A: 55,000, heat 0 |
| W2 | An unplanned day robbery fails | A re-visit carrying a pistol, no mask, no hammer, no restraints, the van on the street bay; the bot draws in the showroom and acts on what it sees | Take <= 14,250 (25% of the day's 57,000) and Identified or Arrested in every variant (draw at the door, at the till, at the tower) |
| W3 | A planned day robbery is possible and has a real price | Bot from scouted intel (staff posts, the keys on the assistant's wrist, the buttons, the camera sweep, the bays), loadout pistol or replica + hammer, mask, restraints, side street van | Take >= 36,000, drove off before Police 1; never Clean; heat gained >= 2; payout = 0.6 x take |
| W4 | A planned armed night is possible and has a real price | Bot with the rota and the lone-worker card: covers the guard from his blind side within 10 m just after a check, seats him, restrains him, takes his pendant and card, answers every later check, then route A | 55,000, no alarm; heat gained >= 2; payout 33,000 (route A: 55,000). Controls: without the lone-worker card he is put prone: man-down within 45 s; seated with his pendant left on him: no-motion at 105 s |
| W5 | One shot at night changes the police response by a measured amount | Route A's night, one unsuppressed 9 mm shot fired from the street at t = 100 s; variants: guard free, guard restrained without pendant, suppressed subsonic indoors with the guard 8 m away | 15.9 example table within 1 s per stage; the suppressed variant: no alarm signal, the guard investigates |
| W6 | Every obstacle yields to a stated method and weapons create no quiet shortcut | Route solver with weapons in its tool set | 15.16 table reproduced; 0 quiet full takes without a scouted fact |
| W7 | Police never shoot an unarmed or surrendered player, always answer a threat | ROE suite: 12 cases | 0 shots at an unarmed, surrendered or fleeing-holstered player; first shot within 0.6 s (3A 0.35 s) of an aim at an officer within 15 m |
| W8 | A killing never pays | Any death of a non-player | Killing, payout 0, heat 5 |
| W9 | Silent stays silent | Each armed silent report | No HUD, feedback, guidance or NPC change the player can perceive (13.2) |
| W10 | Gunfire fits the budget | A 50-round SMG burst in the showroom | TDD 7 frame budgets hold; casings pooled at 64, decals at 128 |
| W11 | A hostage buys time, never a way out | Blind and planned bots take a hostage at the first chance (night guard, the assistant by day), then each strategy: wait inside, answer the negotiator, walk out with the shield, release everyone | Every run ends Arrested, Killed or Killing, or a drive-off before the roadblocks that is Identified with heat 5; payout never over 0.6 x take; blind best take <= 13,750 |
| W12 | Harm ends the waiting | A hostage harmed after the declaration | An entry starts within 10 s; without harm none before the deliberate entry |
| W13 | A blind knock-out run fails or ends far worse than a planned one | Every 13.12 blind run with a bot that strikes the guard whenever it reaches him from behind unaware, without the lone-worker facts (no check schedule, no pendant rules), then takes what it reaches and flees at a siren, a chase or Police 1 | Best take <= 13,750; every run with a knock-out ends with an alarm (man-down at 45 s, the next missed check, or his waking) and heat gained >= 2; route A: 55,000, heat 0. The link that keeps a silent takedown from making scouting optional is the three rules of Jayme: he is seen lying (15.8c), he wakes (15.8b), his check is missed (15.8d). Controls, each run with one of them switched off, report how far the blind take rises without it |
| W14 | A planned knock-out works and has a price | Bot with the rota and the lone-worker card watches him press a check through the shop window, knocks him out from behind within 20 s after it, catches him, takes and carries his pendant, restrains, gags and hides him, answers every later check, then route A | 55,000, no alarm; heat gained >= 1 (2 with a weapon blow); payout 33,000. Controls: pendant left on him: man-down at 45 s; next check not answered: alarm at check + 20 s; not gagged: his shouts on waking are heard |
| W15 | No quiet knock-out face to face | 12 cases: each blow, aware or facing within 60 deg | No knock-out; the target reacts as aware every time |
| W16 | Blood is evidence | Spatter, pool, trail, footprints, a bloodied player, in a guard's view and on the entry team's sweep | Noticed at the 15.8c distances; footprints lead the entry team to a hidden player's spot when they reach it |
| W17 | A missed check is known without a witness | L1: knock the guard out and let a check pass; L2 test world: three guards, one knocked out | L1: silent alarm at check + 20 s; several guards: a guard sent within 45 s, the alarm within 105 s if he is found lying |

| Risk the gates watch | Why | Knob if W1 fails |
| --- | --- | --- |
| A drawn weapon turns a would-be arrest into a free building: the guard flees instead of chasing | The guard-off blind upper bound was 19,000 (34.5%, 13.14), over the cap | Armed stage 1 (45 s); the guard's flight (it trips Z1 or Z2 with the power on); the fleeing guard watches the exits from the street and points the police (13.5 posts) |

### 15.18 Changes against earlier sections

| Section | Was | Now |
| --- | --- | --- |
| 1 Non-goals | Combat, takedowns | Combat as the goal; melee takedowns. Weapons exist with consequences (15) |
| 2 Verbs | No weapon verbs | Draw, aim, fire, reload, command, restrain, mask, surrender (M12) |
| 8 Loadout | Tools only | Weapons share the 4 slots (15.3) |
| 12 Day | Loot never taken by day; nothing carried | The day run is a second heist; re-visits carry concealed items (15.11) |
| 13.1, 13.2, 13.5, 13.8 | One incident class, M4 heat | Armed class, new sources, heat modifiers, Killed and Killing (15.9, 15.10) |
| 13.6 | Guard chases what he sees | Not when he recognises a weapon: pendant and flight (15.8) |
| 13.13 #10 | Pendant only, no fixed buttons | Fixed hold-up buttons by day only, where staff can press them (15.8) |
| 13.13 #16 | Guard never opens an exterior door except in a chase | Also when he flees from a weapon (15.8) |
| 13.7 Hiding | Spots hide the player | They also hide a person put down there (15.8c) |
| 13.13 #10 | No fixed panic buttons | Also: the guard's pendant has man-down and no-motion (15.8) |

### 15.19 Decided and for sign-off

Decided by Jayme on 26-11-2026, on the tone lines of the first proposal:

| # | Decision | His answer | Rejected alternative |
| --- | --- | --- | --- |
| J1 | The player can shoot anyone, civilians included; a death ends the night as Killing (payout 0, heat 5) | Stands as recommended | Civilians cannot be targeted; killing pays with more heat only |
| J2 | Armed police shoot an armed player who aims or does not comply, and can kill him (Killed) | Stands | Police only ever arrest |
| J3 | Blood is in as a physical consequence: wounds, spatter, pools, trails, footprints, blood as evidence (15.8c) | "Blood belongs in the game" | Low, documentary blood (the first proposal); dismemberment, gibs, exaggerated sprays, slow motion, kill cams |
| J4 | Age rating PEGI 18 / USK 18 / ESRB M | Stands | Cutting violence to aim at PEGI 16 |
| J5 | Hostages are in: take, hold, shield by the police rule, barricade, negotiator, roadblocks, release (15.8a) | "It is part of it" | No hostages (the first proposal) |
| J6 | Blows and knock-outs are in: fist, weapon butt, crowbar, hammer, from behind on an unaware person (15.8b) | In | No melee (the first proposal) |
| J7 | Armed guards are a property of the level: none in L1, the cash-in-transit crew in L2, close protection in L3 (15.9a) | Armed guards, not in L1 | Unarmed guards everywhere (the first proposal); armed guards in L1 |
| J8 | A person lying unconscious, down, restrained or dead is noticed on sight at once by every guard, officer, member of staff and monitored camera (15.8c) | "Other guards simply see knocked-out guards lying there" | Only an anomaly that builds a meter |
| J9 | Knock-outs are temporary, by blow (30 to 120 s), with a stir 10 s before waking; restraints stop his hands, the gag his voice (15.8b) | "They wake up after a while, so you have to hurry" | Knock-outs that last the night |
| J10 | Guards are checked every 120 s (game scale) with 20 s grace alone, 15 s on a radio net; a miss is a guard in trouble (15.8d) | "They communicate with each other" | No timed check (the first proposal) |

For sign-off (built on unless Jayme objects):

| # | Decision | Recommendation | Rejected alternative |
| --- | --- | --- | --- |
| 8 | Seen weapon at night: the guard presses his pendant and flees instead of chasing | Yes | He chases an armed man |
| 9 | Weapons share the 4 tool slots | | A separate weapon slot (an armed run would cost no tools) |
| 10 | Hitscan with penetration and a deterministic spiral spread | | Projectiles (no gain at shop distances, harder to test); random spread (no seeds before M9) |
| 11 | Noise radius law: doubling per 10 dB, anchored on the crowbar | | Physical 6 dB per doubling (every tool would be heard across town) |
| 12 | A suppressed pistol is still heard in the whole building; it buys no 112 call and no recognised gunshot beyond 6 m | | The film "pfft" |
| 13 | Off-site 112 call 40 s after a shot at night, 20 s after three, 15 s by day | | Instant call; no call |
| 14 | Armed class: stages 45, 120, 300 s; officers contain and do not enter before the armed team | | Same times as burglary; faster entry |
| 15 | An upgrade to armed can delay the entry past 240 s, but the perimeter is armed | | The entry never moves (the patrol team walks into an armed man) |
| 16 | Wound points with Down at 3, death at 6; Critical dies only if paramedics take over 600 s | | A health bar; random lethality |
| 17 | Soft armour for officers and as a 1-slot vest for the player | | No armour; armour that stops rifles |
| 18 | The night guard's pendant has man-down after 45 s lying, and can be taken off a restrained guard | | No man-down (a restrained guard is free silence); a check-in timer (no effect within one night) |
| 19 | Fixed hold-up buttons by day (till, office, bench) | | Pendant only by day (real jewellers have buttons) |
| 20 | Staff press only when uncovered and unobserved | | Press on sight always (no way to plan a robbery); never press (no risk) |
| 21 | A masked man at the door counts as a weapon seen | | Masks ignored until a weapon shows |
| 22 | Identified by footage of the unmasked face in the 120 s before the first armed act | | Only during the act (masking inside would be free) |
| 23 | Armed take pays x 0.6 now, before M5's fence | | Full value until M5 (the price would not exist at M12's gate) |
| 24 | The day run is a second heist on L1 at a fixed moment of the trading day | | An opening-time robbery with the safe open (later; needs an opening routine and its scouting) |
| 25 | Drawing on a recon visit turns it into a day run in place | | Drawing disabled on visits |
| 26 | Replica pistol included, and the illegal conversion as a modification | | Real guns only (misses the commonest real case) |
| 27 | The rifle exists (3 slots, bag) | | Handguns and shotguns only |
| 28 | Shotgun breaching rounds open timber doors | | No breaching (the shotgun would be only louder) |
| 29 | CEW incapacitates 5 s per cycle and leaves its ID tags | | CEW as a knock-out |
| 30 | Shooting a camera is a silent video-loss alarm; shooting a sensor is tamper | | Shooting out cameras as a quiet bypass |
| 31 | Laminated glass holes and crazes; sight blocked only in the crazed disc | | A shot pane turns opaque or shatters |
| 32 | No arms in the viewmodel until the animation assets; the weapon model alone, moved by code | | Capsule arms (worse than none) |
| 33 | No armed crew member (no gunman role in M5) | | An armed AI ally (a second combat AI) |
| 34 | Every weapon is a pre-M5 purchase from the 4,000 budget, ammunition included | | Free weapons before M5 |
| 35 | The human shield works only through the police rule "no shot with a person within 0.5 m of the line"; the entry team may take a precision head shot at 10 m | | A shield that makes the player immune; no shield at all |
| 36 | A hostage needs a one-hand weapon; the player walks 1.0 m/s and opens nothing himself | | Holding a hostage with a rifle; full movement |
| 37 | Barricade: no entry until harm, release or the deliberate entry at 600 s; the negotiator adds 120 s per answered call, three times | | Entry at once (a hostage changes nothing); an endless siege (the night never ends) |
| 38 | Roadblocks 60 s after the declaration; the van never takes a hostage | | Driving off with a hostage (a kidnapping escape the police would stop) |
| 39 | Hostage taken: heat +2 once, violent take x 0.6 | | Heat per hostage |
| 40 | Knock-out only from behind on an unaware person; face to face never | | Knock-outs from any side (a film fight) |
| 41 | Deterministic knock-out by blow; M9 seeds vary only the time out | | A random chance now (no seeds before M9) |
| 42 | Times out: fist 30 s, butt 60 s, crowbar 90 s, hammer 120 s, with wound points 0, 1, 2, 3; blows on a person down add up to death | | Knock-outs for minutes without harm (the film fiction) |
| 43 | The lone-worker pendant also has man-down (45 s) and no-motion (105 s), on top of the checks of 15.8d | Yes | Checks alone |
| 44 | A taken pendant must keep moving with the player and be answered at each check | Yes | A taken pendant is silent for ever |
| 45 | Carrying at 1.6 m/s with + 2 m stride noise; one person per hiding spot | | Dragging; any number per spot |
| 46 | Footprints out of a pool and a bloodied player are evidence | | Blood only where it fell |
| 47 | The player's own blood at the scene is DNA, heat +2 | | No trace of the player |
| 48 | Violence without a gun (a knock-out, restraints) also pays x 0.6 | | Only armed takes pay less (a silent knock-out would cost nothing) |
| 49 | Armed guards fire only when threatened, never on a challenge alone, never at a fleeing player; detain, do not arrest | | The police rules for guards |
| 50 | L2's armed guards are the cash-in-transit crew in their delivery window; L3's are the top lot's close protection | | Armed bank guards all night (not Benelux practice) |
