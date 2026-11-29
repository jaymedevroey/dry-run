# M6-start-capture: findings

STATUS: WORK IN PROGRESS, parked 29-11-2026 on the integrator's request (focus on the new level). No PR yet.
Last full PlayMode run in the worktree (after a level rebuild, NavMesh hash 507DBC47C7B06C16 unchanged): 480 total,
477 passed, 1 failed, 2 skipped. The failure, `SecurityArtTests.Wear_Ruling_Opts_In_Only_The_Batch_04_Classes`
("No art material M_Fabric_Ballistic"), fails the same with the base scripts (13e79e7) checked out: an art-material
state of this worktree, not these changes. Guard lap in that run (DeterminismTests): 45.58 s, dwell 3.36 s, unchanged.
To pick up: rerun the full suite once Unity time is free, open the PR into `feature/M6-slice`, put F2's wording to
Jayme for sign-off, and hand sections 5 and 6 to the L1 builder.

Work package `docs/briefs/M6-start-capture.md`. Complaint (Jayme, 29-11-2026): "you get captured straight away".
Base `feature/M6-slice` at 13e79e7, the jeweller level as built (`Jeweller.unity`, not rebuilt by this package).

Everything below was measured by `NaiveStartTests` (PlayMode, `Bot` and `ScriptedInput`, 50 fps capture) unless it is
marked as an estimate. `NaiveRecorder` reads the game's own state every frame: every watcher's meter (`IWatcher`), the
guard's state machine, `HeistState.AlarmRaised` and `RunEnded`, `Recon.Changed`. Times are seconds from the scene load,
which is the spawn. In every run with a plan the player has control from the first frame (0.02 s).

## 1. How the game starts

There is no title screen in the build: entering play mode (or `Dry Run > Play Jeweller`) runs `Session.FreshGame`, which
is `Session.Begin(Day)`, and the Jeweller scene loads in the day phase. The day ends at the van (`Recon.Leave`) or by
being thrown out; the plan board follows; `PlanBoardModel.Start` stores the plan and loads the night. Every night a
player can reach therefore has a plan: entry spawn and loadout from the board, no loadout screen. A night without a plan
(the level default spawn and the loadout screen) is reached only by tests.

A short first day (12 s looking at the shop from the street, then the van) knows one entry, the front door, and the
street bay. The board then offers only the front door. Measured in `Fresh_Game_Through_The_Board_To_The_Night`.

## 2. Naive runs

Columns: first time any watcher's meter rose, reached 0.4, reached 1.0; the first alarm; the capture. "-": never within
the run (130 s at night, 120 s by day, unless stated).

| # | Run | First seen | 0.4 | 1.0 | Alarm | Caught | Chain |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D-a | Day, stand still at the spawn | - | - | - | - | - | Nothing watches the street |
| D-b | Day, wander showroom and consultation | 1.8 showroom camera | 2.7 | 11.5 | - | - | Base: the showroom camera's meter reached 1.0 again and again on a customer in a public zone (no report, zone public). After F1: never rises |
| D-c | Day, through the staff door the first time it opens | 125.0 corridor camera (base: 1.8 showroom camera) | 125.6 | 126.2 | - | Warned 126.2, thrown out 136.2 (corridor camera) | Base: waiting by the staff door, the showroom camera's meter cycled to 1.0 every 9 s for 120 s; the warning came 1.2 s after he crossed, from the corridor camera. Bot stays in the staff room: thrown out after the 10 s, by design |
| E2E-a | Fresh game: day 12 s, van, board rushed (front door, the only entry known; street; pick), night: stand still | - | - | - | - | - | |
| E2E-b | Same, night: pick the front door and walk in | 15.0 showroom camera | 15.7 guard | 16.2 guard | 14.2 loud, Z1 front door | 16.5 guard | Pick done 14.1, leaf opens, Z1 instant; guard Patrol to Respond at (4.4, 10.5), 11.7 m away; walks into him in the showroom; Respond to Search at meter 0.4 (15.7), Chase at 1.0 (16.2), arrest 0.3 s later |
| N-a1 | Night, plan front door, stand still | - | - | - | - | - | Guard passes his first waypoint (5, 1.4), 2.6 m behind the shut front door, every lap; never made out in 130 s |
| N-a2 | Night, plan back door, stand still | - | - | - | - | - | |
| N-a3 | Night, plan roof hatch, stand still | - | - | - | - | - | |
| N-a4 | Night, plan basement window, stand still | - | - | - | - | - | |
| N-a5 | Night, no plan, 0 / 30 / 60 s on the loadout screen, then stand still (default spawn 5, -3) | 42.9 guard, 7.8 m | - | - | - | - | The guard's meter rises at 42.9 s whether or not the player has control yet (with 60 s on the screen he is frozen then). Never reaches 0.4 |
| N-b1 | Night, plan front door, lock pick, walk in | 15.0 showroom camera | 15.7 guard | 16.2 guard | 14.2 loud, Z1 | 16.5 guard | As E2E-b |
| N-b2 | Night, plan front door, crowbar, walk in | 5.6 guard | 5.9 | 6.2 | 5.3 loud, Z1 | 6.2 guard | Forced in 5 s while the guard is 3 to 4 m inside, between his first two waypoints: chase 0.9 s after the alarm |
| N-b3 | Night, plan back door, lock pick, open the moment it gives, walk in | 14.3 guard, 4.7 m | 14.6 | 15.0 | 15.0 loud, the guard saw you | 15.2 guard (15.3 in the second run) | Pick done 14.1, leaf opens 14.2; guard at his stop (4.4, 10.5), 3.5 m up the corridor, facing the back door: Patrol to Investigate (open door) at 14.26, meter 0.4 at 14.62, Chase at 15.02, arrest 15.24 |
| N-b4 | Same, opened 10 s after the lock gives | 25.6 guard | 25.8 | 26.1 | 26.1 loud | 26.1 guard | The guard on his workshop leg back up the corridor |
| N-b5 | Night, plan back door, crowbar, open at once, walk in | 7.8 corridor camera | 8.1 | 8.4 | 8.4 silent, camera | 12.0 guard | Corridor camera (silent) 2.8 s after the door opened; guard meets him in the corridor |
| N-b6 | Night, plan back door, crowbar, open 10 s after | 15.3 guard | 15.5 | 15.7 | 10.7 silent, the guard's pendant (forced lock seen) | 15.9 guard | The forced lock is evidence: the guard reports and searches from it |
| N-c | Night, plan front door, walk round the outside (street, side passage, alley and back) | 17.5 showroom camera, through the shop window | - | - | - | - | Guard meter rises twice at the shop window (90.2, 92.0 s); never 0.4 |
| N-d | Night, plan back door, the night lines taken literally without the day's intel: pick (N0), watch from the window vantage (N2's point) 100 s, in by the back | 45.1 guard (vantage) | 148.3 | 148.8 | 148.8 loud | 149.4 guard | Went in at an untimed moment with no lap known; the guard walking up the corridor. A blind run failing, not a start capture. With the day's intel the guided bot (TutorialTests T1) completes route A clean |

The back door's exposure window, one lap measured (`Night_Back_Door_Opened_At`): the door unlocked and opened at a given
second, one step in (4.4, 13.3), watched for 10 s.

| Opened at (s) | 2 | 6 | 10 | 13 | 14 | 15 | 18 | 22 | 26 | 30 | 34 | 38 | 42 | 46 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Caught at (s) | - (0.4 at 11.6) | 12.9 | 12.9 | 14.2 | 15.1 | 16.1 | 26.8 | 26.8 | 27.2 | 31.6 | - | - | - | - |

Opened anywhere from 6 to 30 s of the night (sampled; about 24 s of the 45.58 s lap), a player who steps in is
caught, 1.1 to 8.8 s later. The lock pick, the tool the board suggests for it (P3), finishes at 14.1 s, in the middle of that window.

Where the guard is (trace every 10 s, every night, any plan): t 0 his first waypoint (5, 1.4), facing north; t 10 the
showroom stop (3.0, 6.1); t 13 to 16 the corridor stop (4.4, 10.5) facing the back door; t 20 the workshop (7.1, 8.3);
t 30 by the back door (4.4, 12.9); t 40 back down the corridor (4.1, 8.6) facing south; t 45.6 the first waypoint again.

## 3. Causes

| # | Cause | Class | Scope | Evidence | Done |
| --- | --- | --- | --- | --- | --- |
| C1 | By day the security camera built its meter on a customer in a public zone. GDD 12: in a public zone he is seen by nothing; `Civilian` does not count there, `SecurityCamera` did. A player who browsed or waited in a camera's view crossed into a staff zone with a full meter and was warned the frame he crossed, without the time to detect (GDD 4); seen again later, thrown out at once | Defect | Systemic (every camera, every level) | D-b, D-c; F1 on the base: meter 1.00 in the public zone, warned 0.00 s after the zone turned staff | Fixed |
| C2 | Night line N0 said "Pick the back door. The second it opens, the keypad starts counting." whatever the plan. A short day gives a front-door plan (E2E): the line names a door that is not in his intel (TUTORIAL_L1 principle 2; T3 checks only `Requires`, not the text), its ring and action point at the front door, and the front door has no entry delay: Z1 alarms the moment it opens. For the back door it says what the opening does, not to wait, and the first line that holds him back (N2) waits for a 6 s stall after the lock gives; opened at once the door shows him to the guard (N-b3, caught 1.0 s after opening). N1 said "In by the back" whatever the entry | Defect (guidance tells him to do what gets him caught) | Systemic (the tutorial table; the new level's taught entry is a side door) | F2 on the base: both entries got "Pick the back door." | Fixed |
| C3 | The back door opens onto the guard's round: from 6 to 30 s of every night he has a line to its open doorway (stop at (4.4, 10.5) facing it, then his legs up and down the corridor). The night always starts with him at route[0] at t 0, so his phase at the first moment the entry can be used is fixed by the route data; the pick finishes at 14.1 s, inside the window | Defect in level data (the first possible entry lands in his sightline) | Old level only, by its route and spawn. Systemic part: no check ties the guard's phase at control to the entry times (section 5) | N-b3, N-b4, the exposure table | Not fixed (level data is not this package's) |
| C4 | The guard's round starts 2.6 m inside the front door (route[0] (5, 1.4)). Forcing it (crowbar 5 s) trips Z1 with him 3 to 4 m away: chase 0.9 s after the alarm, caught 6.2 s after spawn | Level data; the alarm itself is by design | Old level only (but the new route starts at Showroom (3.4, 3.2), the stop nearest its front door: section 5) | N-b2 | Not fixed |
| C5 | From a first glimpse to a chase takes 0.4 to 1.1 s at 3 to 9 m, and 0.2 to 0.5 s from meter 0.4 to the chase: the meter's time at 4.7 m is 1.03 s and he walks at the player at 2.2 m/s while investigating. The Suspicious cue and NX1 ("Stop. Get low.") cannot be acted on; chase to arrest took 0.2 to 0.7 s | Tuning: the values are GDD 4 and 13.6 | Systemic | N-b3 to N-b6 | Proposal P1, values unchanged |
| C6 | Front door: Z1 is an instant loud contact; blind front-door runs end in an alarm | By design (GDD 13.3, 13.12) | | N-b1, N-b2 | |
| C7 | Back door opened at a time the guard is in the corridor; going in without the lap | By design (a blind run failing) | | N-d (caught at 149.4 s, on the fourth lap, going in untimed) | |
| C8 | A night without a plan runs the guard and the cameras from the scene load while the loadout screen freezes the player (the guard's meter rose at 42.9 s with the player frozen until 60 s) | Defect (a timer starts before he has control), latent | Systemic, but no player path reaches it: every night from the board has a plan | N-a5 | Not fixed: unreachable; listed for whoever adds a path to a plan-less night |
| C9 | LEVEL_L1 10 names the cause as the spawn 1.2 m in front of the glazed front door with the first waypoint 2.6 m behind it. Measured: standing on that spawn 130 s (2.8 laps), the guard never made him out. The captures come from when and where the guard is at the moment an entry is opened, not from the spawn's sightline | Correction | | N-a1 | Reported here; LEVEL_L1 is not this package's |

Not a cause: the day spawn (never seen, D-a), the four night spawns standing still (N-a1 to N-a4), walking round the
outside (N-c), the plan board (it runs nothing of the mission), the day guard and staff in public zones.

## 4. Fixes

| Fix | Change | Test (fails on the base, passes after) | Base | After |
| --- | --- | --- | --- | --- |
| F1 (C1) | `SecurityCamera`: by day the meter advances only while the player is in a staff or secure zone (`Recon.ZoneOf`), as `Civilian` does. Night unchanged | `StartCaptureTests.Camera_By_Day_Builds_Nothing_In_A_Public_Zone_And_Takes_Its_Time_When_He_Crosses_Into_A_Staff_One`: 12 s by the till in the showroom camera's view, then his room turns staff while it sees him | Meter 1.00 in the public zone; warned 0.00 s after the switch | Meter 0.00; warned 1.04 s after |
| F2 (C2) | `HintTable` N0: the planned entry by name; for the back door "Pick the back door, then leave it shut. The second it opens, the keypad starts counting."; for an entry whose lock facts show a contact "Pick the <entry>, then leave it shut. It has a contact on it: the second it opens, the alarm goes."; otherwise "... leave it shut till you know his lap.". N1: "In by the <entry>" | `StartCaptureTests.Night_Entry_Line_Names_The_Planned_Entry_And_Says_To_Leave_It_Shut` (front door, back door) | "In position. Pick the back door. The second it opens, the keypad starts counting." for both | The lines above | 

The new wording is a tutorial copy change; TUTORIAL_L1 4 to 6 is a proposal for sign-off (GDD 14.9), so it goes to
Jayme with the rest of that table. No value in GDD 2 to 13 or `EscalationRules` was changed. The guard's lap is not
touched by either fix.

## 5. Requirements for the new level (L1)

What the starts, the guard's phase, the cameras at the entries and the first guidance beats must respect. Each is a
check the builder's audit runs on the baked level (lesson 21: proved through the player's own load path), not a
straight-line estimate.

| # | Requirement | Why (measured on the old level) |
| --- | --- | --- |
| R1 | The guard's phase at control is level data: route start index and start time, written in the level doc and the routes report. The night starts there every time (determinism stays) | His phase at the first possible entry decides C3 and C4, and nothing records it |
| R2 | Entry exposure over time. For every entry and every tool the board allows on it, let T be the earliest moment it can be open: walk from the spawn plus the fastest tool time (L1: tier 2 crowbar 5 s, pick 14 s; tier 1 crowbar 2 s, pick 6 s; glazing crowbar 1.5 s, cutter 8 s). Simulate the guard on the baked NavMesh with his dwell and look-around (yaw +-44 deg around his arrival heading, torch cone 90 deg, range 11 m) and his door use, every 0.1 s from 0 to T + 10 s. With the entry leaf open, no line from his eye to a player's chest or eye at the outside stand, in the doorway, or 1 m inside | Back door: caught for 24 s of the first lap, the pick landing at 14.1 s in the middle (C3). The old spawns pass a static check and still caught him at 15.2 s |
| R3 | Response distance. For every instant-contact entry (Z1, Z3, Z4 and the shop window), at T as in R2 the guard's NavMesh path to the inside of that entry is at least 16 m (5 s at his respond speed of 3.2 m/s) | Front door forced at 5.3 s with the guard 3 to 4 m inside: caught 0.9 s after the alarm (C4) |
| R4 | The route does not start at the stop nearest an entry. route[0] is at least 10 m of path from the inside of every entry | Old route[0] 2.6 m inside the front door (C4). The L1 route as drafted starts at Showroom (3.4, 3.2), its stop nearest the front door |
| R5 | Cameras at the entries. A player 1 m inside every entry, standing and crouched, is out of every camera's cone for at least 4 s of each 9 s sweep, or the stand under the bracket is reachable from the entry without entering the cone; for the entry-route door, the same for the keypad stand | Old back door: the corridor camera sits above it (blind under the bracket), so route A works; a crowbar entry still met the camera 2.8 s after opening (N-b5) |
| R6 | Day zones. No day spawn, customer vantage point or public stand in a staff or secure zone; a camera that sees a public stand counts nothing there (F1 makes it so; the audit lists them) | C1 |
| R7 | Guidance. The first night line at an entry names the planned entry, says to leave it shut until the lap is known, and says what opening it does on this entry (delay or instant). No line invites opening an entry before N1's condition. The line text names nothing outside `Requires` (extend T3 from `Requires` to door and room names in the text) | C2 |
| R8 | A naive gate. `NaiveStartTests` (or its successor on L1) asserts: standing still at every planned entry and at the default start, nobody's meter reaches 0.4 within one lap; the earliest opening of every entry with every allowed tool is not followed by a capture within 10 s | Measured today, not asserted: the old level fails the second part (N-b2, N-b3) |

### Is the LEVEL_L1 10 check enough

No. It is a good first filter (it caught the first basement-window spawn) and it would pass the old level: on the old
level every spawn stood unseen for 130 s (N-a1 to N-a4), and the player was still caught 6.2 s and 15.2 s after spawn.
What it misses:

| Missing | Effect |
| --- | --- |
| Time: where the guard is when the player gets control, and when the entry can first be opened | C3, C4. "Nearest guard point 9.6 m" says nothing about when he is there or which way he faces |
| The entry opened | It checks a player standing on the spawn; the entry leaf changes the lines the moment it opens, and opening it is the first thing every player does |
| Alarm response | An instant contact brings the guard to the entry at 3.2 m/s; what matters is his path distance at that moment (R3) |
| Facing | "Any facing" is conservative for the spawn but cannot tell a 3 s stop facing the entry from a walk past it; R2 needs the look-around |
| The baked route and doors | The check uses straight lines between waypoints (it says so); doors on his route change both his path and his lines |
| Cameras at the inner stand | Cone plus sweep at the spawn only; the first camera a player meets is inside the entry |

### Estimates on the L1 data as drafted (not run: the level is not built yet)

| What | Estimate | Requirement at risk |
| --- | --- | --- |
| Side door (the taught entry, spawn 7.15, -1.3) and the corridor stop (7.15, 3.9) | Straight-line legs at 1.4 m/s with 3 s stops: he arrives at the corridor stop at about 11.1 s and stands there to about 14.1 s, about 4 m up the corridor from the side door; the pick on a tier 2 lock finishes at about 14 s. The same coincidence as C3 unless his look-around keeps the door out of his cone | R2 |
| Corridor camera (7.15, 2.7, 5.8), yaw 180 +- 20, pitch 20, over the side door | A player just inside the side door (7.15, 0.6) is 5.5 m from it and about 1 deg off its axis at every sweep angle: in view 100 per cent of the cycle; time to detect there 1.45 s standing (2.3 s crouched), then a silent alarm. The keypad beside the door is in the same cone | R5 |
| Front door and route[0] Showroom (3.4, 3.2) | The round starts at the stop nearest the front door; forcing the front door (5 s) finds him a few metres away | R3, R4 |

## 6. Tuning proposals (values unchanged; for Jayme)

| # | Proposal | Now | Proposed | Effect, by the GDD 4 formula |
| --- | --- | --- | --- | --- |
| P1 | L1 is the tutorial: its night guard detects more slowly. A level-scale on detection time (the vigilant scale's mechanism, `VigilantDetectionScale`) | x 1.0 (0.4 s at 2 m to 2.5 s at 11 m) | x 1.5 on L1 only (0.6 s to 3.75 s); vigilant x 0.75 on top | At 4.7 m (C3) the meter takes 1.55 s, not 1.03; from 0.4 to chase about 0.9 s at a standing player instead of 0.4, enough for NX1 to be acted on |
| P2 | A guard who makes the player out at 0.4 stops and looks before closing in | Investigate walks to the point at 2.2 m/s at once | Hold 0.75 s at 0.4 before walking | Removes the closing speed from the meter's time (in N-b3 he halved the distance in 0.76 s) |

Neither is needed for the defects above; both make the measured capture windows survivable for a first-time player.
P1 changes nothing for a prepared run that keeps his meter at 0.02 (GDD 13.14).

## 7. Not reproduced, not verified

| Item | Status |
| --- | --- |
| What Jayme did | Not known. The two runs that match "captured straight away" are the front door forced (6.2 s, C4) and the back door picked and opened at once (15.2 s, C3); both measured, neither confirmed as his |
| A keyboard player | Every run is the bot through `ScriptedInput`; no human input, no frame rate other than the 50 fps capture |
| Roof hatch and basement window, walked in | Only stand-still runs on their spawns |
| Heat above 0 | Every run starts at heat 0. A retry after an arrest has heat 3: vigilant guard, police x 0.75 (by design, GDD 13.8) |
| Police captures | None happened inside 130 s: the guard was always first |
| The L1 estimates | Straight-line arithmetic on the LEVEL_L1 tables, not a simulation |
| N-d with the day's intel | Covered by TutorialTests T1 (in the full suite), not by a naive run |
