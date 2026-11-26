# L1 tutorial: the guided first heist

M6.12 (#146), design, as built by the tutorial package (`docs/briefs/M6-tutorial.md`). Proposal for sign-off
(GDD 14.9). Acceptance of #146: "a first-time player completes the loop on L1 without outside help". Measured here as:
a bot that acts only on what the guidance shows completes the loop (section 7).

The design waited on #148 (a prepared route played live). That result is in (GDD 13.13 #16 and #17, 13.14): route A
(code) was played from the day visit to a clean getaway with the full 55,000 and the guard, cameras, panel and police
live. So the guidance teaches route A; route C (power) stays the fallback the director switches to (4.1). Route B (hatch
ajar) is not taught. The places this document marked [#148] are settled below; section 9 lists the decisions for
sign-off.

## 1. Principles

| # | Principle | Consequence |
| --- | --- | --- |
| 1 | Guidance is a system, not a script (rule 2) | Every line is a rule over world state and intel: when it applies, when it is done, how long the player may stall first. Nothing moves the player, opens a door or spawns anything. Lines teach principles (watch the lap, read the sweep, wait under the bracket), never coordinates |
| 2 | It never knows more than the fiction allows | A line may name only what is in `Session.Intel`, what the speaker can see (section 2) or general trade knowledge. Checked by a test (T3) |
| 3 | It falls silent for a player ahead of it | Lines wait for a stall (no progress for N seconds); a goal already met silences its line and the earlier lines of the phase; a rule whose goal a player is visibly working on (waiting by the staff door, watching from the shop window, standing under a camera's bracket, walking with purpose) does not fire. Measured: the #148 expert hears one line in the whole loop (T2) |
| 4 | It never gates input (lesson 15) | No line freezes the player, opens a screen or waits for a key. The layer is display only (T5) |
| 5 | It respects silence | A silent alarm changes no line (GDD 13.2): the speaker is not told either (T6) |
| 6 | It is optional | `GameOptions.Guidance` (pause menu). On by default; off gives zero lines and runs nothing (T4) |

## 2. Who speaks

**Oskar**, the fence who set up the job and will buy the stones. He waits in a parked car across the street, in an
earpiece call with the player: by day a customer on the phone is unremarkable, at night it is a radio earpiece.

| He knows | He does not know |
| --- | --- |
| What a jeweller usually has: cameras, an alarm with a code someone writes down, a safe, a night guard who carries a card, a rota, a staff room at the back, a safe code kept by the manager's desk | Anything about this shop the player has not learned (only `Session.Intel`) |
| The outside: street, side passage, alley, the bays (he drove past) | Where the guard is inside, a camera's phase, a code, a lock state |
| What he sees from the car: the street, the shop front, the showroom through the two shop windows (by day the staff door, the manager and the day guard; at night the police arriving) | Anything behind the staff door |
| What the player perceives (the player tells him): where he is, whether he is working a lock, the guard when he has him in sight | A silent alarm (the ARC does not tip off the site, GDD 13.2) |

He never gives the M5 lookout crew's benefit (guard positions on a timer, GDD 10). Lines are on-screen text in the
guidance layer (UI_STYLE_GUIDE 6.8) until voice exists (outside files; no CC0 voice source in the proposed list).

Rejected: a narrator or tutorial voice outside the fiction; on-screen tutorial cards; the player's notebook (needs
the FP arms, parked).
## 3. The guidance system

### 3.1 Parts

| Part | Type (tutorial package) | Does |
| --- | --- | --- |
| World view | `WorldView` (readonly struct, `Scripts/Tutorial/WorldView.cs`) | One snapshot per evaluation of everything a rule may read: phase, Intel, plan board draft, Recon state and warning timer, the guard alert as `HeistState.GuardAlert` says it, loud alarm, power, panel set and entry delay, police stage, player position, room, zone, speed, working a lock, key card level, safe code known, take, the guard when the player has him in a clear line of sight, the lock and open state of doors he knows of, whether a safe stands open, and Oskar's view (staff and day guard in the showroom by day, the staff door open). The only place that reads the scene; the knowledge boundary. #148 merged no runtime perception helper (its `PlayerSenses` is test-side), so this is its own boundary |
| Run store | `RunStore` (keyed on the `Session.Intel` instance) | What the tutorial keeps for the run: lines shown, goals met, fires, the route, seconds in the showroom, seconds spent watching from the street at night |
| Rule | `HintRule` (class, data) | Id, phase, beat, route (A, C, Any), `When(view)`, `Done(view)`, stall seconds, danger flag, `DoneOnShow` (openers), `Transient` (a timed cue, withdrawn once `When` fails), `Settles` (its goal met marks the earlier beats done), line, `Requires` (intel ids the line names), `Focus(view)`, `Action(view)`, max repeats |
| Table | `HintTable.L1()` (a fresh list per call) | The rules of sections 4 to 6; `HintTable.DefaultRoute = A` |
| Director | `Guidance` (`[PlayerPart(400)]`, TDD 8e.5) | Evaluates every 0.25 s, keeps the stall clock, picks at most one line, publishes `Current`, `Shown`, `LineShown` (and a static `AnyLineShown` for tests), writes `GuidanceFocus.BoardIntelId` in the Planning phase |
| Layer | `GuidanceLayer` (UI Toolkit, `UiLayer.Guidance`, `Tutorial/Resources/Tutorial/Guidance.uss`) | Shows `Current`: speaker and line |

### 3.2 Director rules

| Rule | Value |
| --- | --- |
| Tick | 0.25 s of game time (its own clock, summed from `Time.deltaTime`); no randomness (TDD 5). Two loops give the same line sequence (T8) |
| Progress (resets the stall clock) | An intel record learned or changed, a room change, a known lock opened, an item taken, a key card, the safe code, the panel unset, the keypad's entry delay starting, the power, a plan field changed, a phase change. A door opening by someone else is not the player's progress |
| Candidate | `When` holds, goal not met, stall clock >= the rule's stall, repeats left, no danger rule holding, the player not working a lock or the safe |
| Choice | Danger rules first, then the lowest beat, then table order |
| Display | At least 6 s per line, then it fades; a line whose goal is met fades at once (not the openers); a timed cue fades as soon as its conditions fail; a newer candidate waits unless it is a danger rule |
| Cooldown | 15 s between two ordinary lines, unless the player did what the last one asked (its goal is met): the night's urgent chain would otherwise lose its windows |
| Repeats | A rule fires at most twice; the second time only after twice its stall. A danger rule fires again only after its condition has cleared |
| Done is sticky | Once `Done` held, the rule never fires again this run |
| Skipping | A met goal marks every earlier beat of the phase done, except for D4, P3b and P3d, whose goals say nothing about the beats before them |
| State across phases | Kept for the run in `RunStore`, keyed on the `Session.Intel` instance (the `PlanBoardModel` draft pattern); `Session.Begin` starts a fresh store and so a fresh tutorial. `Session.cs` is not edited |
| Danger states | Day: DX1 holding (warned, and the timer under 2.5 s or what he came for read and him standing still), DX2. Night: the guard alert Suspicious or higher, a loud alarm, the police on scene |
| Off | `GameOptions.Guidance` false: no evaluation, no line, no focus |

### 3.3 Machine-readable action

`Guidance.Current.Action` is what a line asks for, so the acceptance bot (section 7) can act on the guidance alone.
Targets are records the player knows, points derived from them (under a camera's bracket: 0.4 m or 1.25 m out from
its wall along the middle of the sweep the day read), or public places outside.

| Verb | Target | Meaning |
| --- | --- | --- |
| `LookAround` | none | Turn on the spot and study |
| `Go` | world point, or a known record | Walk there |
| `Study` | intel id (plus a point for the guard: where to watch from) | Look at it from where you stand, or from 2.5 m when its facts are close-only; the guard: time his lap |
| `Tailgate` | staff door intel id | Follow the person going through it, now |
| `Leave` | none | End the visit (the van) |
| `Choose` | entry or getaway intel id | Plan board choice |
| `Toggle` | tool id | Plan board loadout |
| `Start` | none | Start the heist |
| `Hold` | intel id plus tool | Work a lock with the tool |
| `Use` | intel id (plus a point) | Interact (keypad, the guard's card, the strong room, loot) |
| `WaitClear` | none | Wait until no watcher is perceived (not used by L1's table) |
| `Hide` | none, or the guard record plus a point | Crouch out of the line of sight; with the guard: under the bracket, then a room off his round |
| `Run` | none | Get to the van |
## 4. Day beats

Speaker positions: the player spawns on the street (`JewellerBuilder.Spawn` 5, 0, -3). Stall in seconds.

| Beat | Teaches | When | Done | Stall | Line | Focus, action | Route |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| D0 | The call, the premise | Day start (visiting) | First display | 3 | "I'm across the street. Take your time out front. Whatever you study, you'll have on the board tonight." | none | Any |
| D1 | Observing (0.6 s dwell, GDD 12) | after D0, outside | `Intel.Count >= 4` | 12 | "Stand still and look. A door, a window, a camera: give each a second." | `LookAround` | Any |
| D2 | Entries | D1 done, outside | 2 entries known | 20 | "Every shop has a back door. The side passage runs to the alley." | `Go` Alley anchor (public; by the side passage, not through the shop) | Any |
| D3 | Reading a lock (2.5 m) | An entry other than the front door known without facts, player within 8 m | Such an entry has facts | 10 | "Get within arm's length of that door. A lock tells you its make and how it opens." | `Study` the entry | Any |
| D4 | Getaway spots | D2 done, outside | 1 getaway known (does not settle earlier beats) | 15 | "Find where a van can wait. Look at the bays." | `Go` Alley anchor | Any |
| D5 | Going in as a customer, cameras | D3 and D4 done | Player was in the Showroom and 1 camera known | 20 | "Go in like a customer. Count the cameras before you count the stock." | `Go` Showroom anchor | Any |
| D6 | Zones, the warning rule | In the Showroom >= 30 s, never in a staff zone, staff door known, player more than 3 m from it (a player waiting by it has the idea) | Player was in a staff zone | 25 | "What we need is behind the staff door. Walk in behind someone, never in front. If they see you back there you get one warning: walk out." | `Study` the staff door | Any |
| D6n | Tailgating, timed (#148: behind the manager on his way out, 2 s after the door opened for him) | Staff door open, a member of staff within 2.5 m of it on the shop floor, the day guard (when on the floor) facing more than 50 deg off the door, player within 4 m in the showroom. Oskar sees all of it through the window | Player was in a staff zone | 0 | "Door's open. Once he's past you, in behind him. Nobody's looking your way." | `Tailgate` the staff door | Any |
| D7d | Where the staff room is | In a staff zone, standing, rota unknown, staff room unknown, back door known | Staff room known (or the rota) | 0.5 | "Staff rooms are at the back, by the back door. Find it, quick." | `Go` 1.4 m in from the back door (a record from the alley) | Any |
| D7r | The rota | In a staff zone, standing, guard record unknown | Night guard record known (the rota reveals it) | 0.5 | "Staff rooms have a board. Rotas, notes. Read it from close." | `Study` the rota if known; else `Go` into the staff room once it is known; else `LookAround` | Any |
| D7a | The alarm code | In a staff zone, rota known, code unknown | Checklist record known with its code | 0.5 | "Somebody sets the alarm at closing. Closers write the code down. Check that board again." | `Study` the rota (the checklist hangs 0.3 m from it) | A |
| D7c1 | Battery fault | Route C, in the corridor, keypad unknown | Keypad known (its facts show BATTERY FAULT) | 10 | "That keypad by the back door. Read what it says." | `LookAround` | C |
| D7c2 | The fuse box | BATTERY FAULT known, fuse box unknown | Fuse box known | 20 | "Fuse boards are always downstairs. If the alarm has no battery, that's our way." | `Go` Basement Stairs once known | C |
| D8 | Leaving clean | The route's facts known (A: rota and code; C: rota, BATTERY FAULT, fuse box) | `Recon.Current == Left` | 5 | "That's what we need. Out the nearest way and back to the van, no hurry." | `Leave` | Any |
| DX1 | The warning (danger) | Warned, and either under 2.5 s left or the route's facts read with the player standing 1.5 s | Back to Visiting | 0 | "They've seen you. Out to a public place, now: the nearest door out." | `Go` past the nearest known way out (the back door opens by hand from inside) | Any |
| DX2 | Thrown out (danger) | `Recon.Current == Ejected` | Planning phase | 0 | "You're out. What you saw, you keep. Heat's up: they'll lock up tighter tonight." (published; hidden under the visit outcome) | none | Any |

Removed by #148: D7s (the safe code note by day). The note cannot be read by day without being locked in the office with
the manager for 120 s; route A reads it at night (N5).

The #148 day as the guided bot played it (T1, the timeline in the package report): warned by the corridor camera on the
way to the staff room, the rota and the checklist read in one look 0.3 m apart, out by the back door inside the 10 s.

### 4.1 Route choice

| Rule | Value |
| --- | --- |
| Default | Route A (`HintTable.DefaultRoute`), because #148 played it live clean |
| Switch to C | By day, the player knows BATTERY FAULT and the fuse box but not the code |
| The player picks his own | The plan and night rules follow what he knows (a picked stockroom door counts like the card, 9 #2) |

## 5. Plan beats

| Beat | Teaches | When | Done | Stall | Line | Focus, action |
| --- | --- | --- | --- | ---: | --- | --- |
| P0 | The board shows only what was seen | Board open | First display | 2 | "Everything you saw is on that board. Nothing you didn't." | none |
| P1 | Choosing an entry by what you know | No entry chosen, back door known | Entry chosen | 10 | A: "You have the code. The back door gives you thirty seconds to use it." C: "Back door, then the fuse box inside thirty seconds." | board focus and `Choose` the back door |
| P2 | Getaway near the last exit | Entry chosen, no getaway | Getaway chosen | 10 | "Park where you come out last. The window piece goes out the front: the street is closest." (the window piece known); else "Park where you come out. The <bay> is closest to the back door." | `Choose` the nearest free bay to the last exit (the front door when the window piece is known, else the entry), a paid bay only when no free one is known |
| P3 | Loadout by lock facts | Entry and getaway chosen, no lock pick, the entry's tier read | Lock pick in the loadout | 10 | "The back door is tier 2. A pick does it quietly." (names only lock facts already read) | `Toggle` LockPick |
| P3d | No drill with the code | Safe code known and drill in the loadout | Drill out | 5 | "You have the safe code. Leave the drill, it's loud and heavy." | `Toggle` Drill |
| P3b | Budget | `PlanBoardModel.Left < 0` | Left >= 0 | 0 | "That's over budget. Drop something." | none |
| P4 | Starting | Plan valid | Night phase | 15 | "Plan's good. When you're ready." | `Start` |
## 6. Night beats

The route #148 played (GDD 13.14), taught as principles: watch the lap from the shop window, go in while he is on the
shop floor, read the corridor camera from under its bracket, wait off his round, lift the card as he walks away from
his office, take the two pieces on his round last.

| Beat | Teaches | When | Done | Stall | Line | Focus, action | Route |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| N0 | Entry and the delay | Outside, the entry known and locked | Entry unlocked | 3 | "In position. Pick the back door. The second it opens, the keypad starts counting." | `Hold` the entry, LockPick | A, C |
| N0f | The way out for the window piece | Entry unlocked, window piece known, front door locked, outside | Front door unlocked, or inside | 6 | "The front door too, while it's quiet. The window piece goes out that way, last." | `Hold` the front door, LockPick | Any |
| N2 | The guard's lap | Guard record known (rota), entry unlocked, outside, more than 1.5 m from the shop window vantage | Inside, or 50 s watched from the street | 6 | "He walks a loop. Watch him through the shop window till you've seen him leave the same spot twice. Then you know his lap." | `Study` the guard, from the pavement at the west window (public) | Any |
| N1 | Going in on his lap | Outside, 100 s watched from the street, entry unlocked, the way in ready (A: code; C: fuse box) | Inside | 0 | "You've got his lap. In by the back when he's through the staff door to the shop floor. Code at the keypad, then under the corridor camera's bracket, then off his round before he's back up." | `Go` the entry | Any |
| N1a | The keypad | Entry delay running, code known | Panel unset | 4 | "Keypad, by the door. Code." | `Use` the keypad, or `LookAround` until it is seen | A |
| N1c | The power cut | Entry delay running, fuse box known | Power off | 0 | "Fuse box, downstairs. You have thirty seconds." | `Use` the fuse box | C |
| N3 | The corridor camera, his return | Panel unset or power off, in the corridor, the wing not open, corridor camera and rota known, more than 0.6 m from under the bracket | In a room off his round, or the wing open | 6 | "He comes back up this corridor every lap. Under the camera's bracket it can't see you: read its sweep from there, then get off his round, a room he doesn't walk through, door shut, till he's in his office." | `Hide`, under the corridor camera's bracket | Any |
| N4 | The card lift (taught first, 9 #2) | Wing not open, rota and corridor camera known, in a room off his round | Key level 2, or the stockroom door picked | 35 | "He stops in his office every lap. When he comes out and walks away, the card on his belt is yours: wait under the camera's bracket and lift it from behind." | `Use` the belt card (or the guard), at 1.25 m from the bracket | Any |
| N5 | The safe code note, the secure wing | Wing open, safe code unknown, in the corridor, stairwell or staff room, office door known and shut | Safe code known, or in the stockroom | 5 | "He's on his way down. Managers keep the safe code by the desk: his office first, then through the workshop into the stock room before he's back." | `Go` the office | Any |
| N6 | The camera over the safe | In the stockroom, safe shut, strong room door known and shut | Safe open, back in the stockroom or beyond | 3 | "Strong room. A camera sweeps the safe: read it through the door, then work from where it can't see you, under its bracket. You have the code: dial it, no drill." | `Use` the strong room | Any |
| N7 | The last two pieces on his round | Safe open, in the stockroom or workshop, cash box or window piece known | Outside with a take | 50 | "The cash box and the window piece are both on his round. They go last, in one lap: the cash box while he's down on the floor, out the back, round to the front for the window." | `Use` the cash box | Any |
| N8 | Load and leaving | Outside with a take | Run ended | 20 | "Bags slow you. Walk to the van, don't run." | `Leave` | Any |
| NX1 | Suspicion (danger) | Guard alert Suspicious | Unaware | 0 | "Stop. Get low." | `Hide` | Any |
| NX2 | Search (danger) | Guard alert Search | Below Search | 0 | "He's looking for you. Break his line, find somewhere low." | `Hide` | Any |
| NX3 | Chase (danger) | Guard alert Alarm or above, no loud alarm | Below | 0 | "Run. The van." | `Run` | Any |
| NX4 | Loud alarm (danger) | `Kind == Loud` | Run ended | 0 | "That's the alarm. Police in about a minute. Take what you have and go." | `Run` | Any |
| NX5 | Police on scene | `PoliceResponse.Stage >= 1` (Oskar sees the car) | Run ended | 0 | "Car's pulled up out front. Not that way." | `Run` | Any |

A silent alarm has no rule and changes nothing (principle 5).

Which first-time beats wait longest (measured on the guided bot, T1): the watch from the shop window (100 s before N1),
the wait off his round before the card line (35 s stall, then up to one lap for his next office stop), and the wait in
the stockroom before the last lap (50 s stall).
## 7. Acceptance and its tests

Every row is a PlayMode test in `TutorialTests` that can fail. `GuidedBot` (tutorial package, wraps `Bot`) acts only
on `Guidance.Current`: a new line runs the skill for its action to the end, then the bot waits for the next line; with
no line it does nothing; a danger line interrupts it. Its skills are a player's craft copied from the #148
`PreparedPlayer` (timing the guard from the rota and its own sightings, reading a camera's sweep from its beam, waiting
for gaps, a crouch); what to do and when comes from the line, where to stand from the action's point or target record,
except the stand points it names in `GuidedBot.HandsOnly` (its hands in the secure wing and at the doors).

| # | Test | Passes when | Mutation or control that fails it |
| --- | --- | --- | --- |
| T1 | `Guided_Bot_Completes_The_Loop_On_Route_A` | From `Session.Begin(Day)`: day visit, plan, night, drive-off; `Result == Clean`, no alarm, take 55,000; no line named anything unknown | `Control_Without_Guidance_The_Guided_Bot_Does_Nothing` (option off: acts on nothing, never moves, never leaves the day); `Control_Without_The_Staff_Room_Line_The_Loop_Does_Not_Finish` (D7d out: never finds the rota); `Control_Without_The_Card_Lift_Line_The_Loop_Does_Not_Finish` (N4 out: nothing from the secure wing) |
| T1c | `Guided_Bot_Completes_The_Loop_On_Route_C` | Not built (9 #6) | |
| T2 | `Guidance_Falls_Silent_For_A_Player_Ahead_Of_It` | The #148 expert (`PreparedPlayer`, route A without a word of guidance) hears at most 3 lines in the whole loop | `Mutation_All_Stalls_Zero_Talks_Over_The_Expert`: more than 3 in his day alone |
| T3 | `No_Line_Names_Anything_Unknown` | Checked on every line of every test (`Requires` subset of `Session.Intel` when shown); asserted in T1 and T2 | The fixture rule naming the safe code note at the start of the day is caught |
| T4 | `Guidance_Off_Shows_Nothing` | `GameOptions.Guidance = false`: 120 s of day visit and 60 s of the plan phase, zero lines, no board focus, layer hidden | |
| T5 | `Guidance_Never_Gates_Input` | With D0 on screen, scripted input moves the player 2 m in 1 s; `Frozen` stays false | |
| T6 | `Silent_Alarm_Changes_No_Line` | A silent alarm at night: `Guidance.Current` unchanged for 5 s | `Control_A_Rule_On_Silent_Alarms_Changes_The_Line` |
| T7 | `Tailgate_Now_Line_Follows_The_World` | Over two cycles of the staff door the D6n line shows, and never more than one tick after the door shut | `Control_Day_Guard_Facing_The_Door_Means_No_Tailgate_Cue` |
| T8 | `Guidance_Is_Deterministic` | Two T1 loops give the same line id sequence | |
| | `Mutation_Without_D7a_Measured` | Reports the brief's T1 mutation as measured: the look D7r asks for reads the rota and the checklist together (0.3 m apart), so removing D7a does not stop the bot; D7a stays as a fallback for a player who reads only the rota | |

The plan phase is driven through `PlanBoardModel` (`ChooseEntry`, `ChooseGetaway`, `ToggleTool`, `Start`) in one
method of `GuidedBot` (`Board`) until the UI package merges; the QA wave switches that method to `Bot.Click` on the UI
names (UI_STYLE_GUIDE 6.4), so the acceptance also covers the real screen.

## 8. Not decided here

| Item | Why | Who |
| --- | --- | --- |
| Voice for Oskar | No voice source; synthesised speech would cheapen the tone | Owner, with the outside-files answer |
| Whether L2 and L3 get guidance | Out of M6 | M7, M8 |
| Whether a person can follow the lines | No person has played the guidance; the bot reads the action, not the words | The M6 gate playtest |

## 9. Decisions for sign-off

| # | Decision | Rejected alternative |
| --- | --- | --- |
| 1 | Route A is taught and is the default (`HintTable.DefaultRoute`); C stays a fallback the director switches to when the player found the power way and not the code | Route C first (never played live with everything running) |
| 2 | The secure wing is taught by the card lift; a picked stockroom door counts the same in every later rule. Fiction: a guard carries the card that opens every secure door, one quiet act from behind; #148 played it; picking means 14 s per door twice (plus the office) within a 46 s lap that passes the workshop and the office | Picking the secure doors first (more time under his round, more doors to shut, no live play) |
| 3 | The warning by day is expected and taught: the corridor camera warns on the way to the staff room (#148); DX1 waits while the board is in reach and the timer has 2.5 s left, then sends him out of the nearest door, not back the way he came | DX1 at once (the bot never reads the board) |
| 4 | Staff rooms are at the back, by the back door (D7d): Oskar's trade knowledge, because the staff room door and the stair door carry no intel subject | Naming the staff room before the player knows it |
| 5 | The wait at night is "off his round" (a room none of the rota's points is in), not "the stairwell": the stairwell has no intel subject; the bot picks the door farthest on average from his stops | Naming the stairwell |
| 6 | The window piece is taken last through the front door, which is picked early (N0f), and the van waits on the free street bay; a paid bay is named only when no free one is known | The side street bay (its van leaves about 0.6 m between it and the shop front; the bot stuck there) |
| 7 | The phase openers count as lines but only show to a player who stalls (D0 at 3 s, P0 at 2 s, N0 at 3 s, never while working a lock) | Openers always shown |
| 8 | Cooldown and minimum display yield when the player did what the last line asked; otherwise the night chain (code, under the bracket, off his round) misses its 16 s window | 15 s cooldown always |
| 9 | Silent for a player visibly doing the right thing: waiting by the staff door (D6), watching from the shop window (N2, N1), standing under the bracket (N3), walking with purpose (D7d, D7r) | Only the stall clock (the expert heard 7 lines) |
## 10. Weapon beats (M12, GDD 15.15)

L1 shows every weapon and modification; the guidance never teaches an armed route. Each line fires on what the player
did, states the price in the fiction, and goes quiet once said. Same director rules as section 3.2 (stall, cooldown,
danger first, silent alarm changes nothing). Rule ids are added to `HintTable.L1()` by the M12 tutorial ticket.

| Beat | When | Done | Stall | Line | Focus, action | Danger |
| --- | --- | --- | ---: | --- | --- | --- |
| P5 | Plan board, a weapon in the loadout for the first time | Shown | 0 | "A gun takes a slot a tool could have. One shot and every phone on this street rings. If you bring it, bring it for leaving." | none | no |
| P6 | The bench opened for the first time | Shown | 0 | "A suppressor doesn't make it quiet. It makes it a bang instead of a shot. He'll still hear it." | none | no |
| P7 | Day approach chosen | Shown | 0 | "Daytime is a different job. Masks before the door, the till first, out inside a minute." | none | no |
| NW1 | Night, a weapon drawn, the guard not yet aware | Holstered, or the guard aware | 2 | "Put it away. If he sees that he won't chase you. He'll run and call it in, and the ones who come will be armed." | none | no |
| NW2 | Night or day run, an identified shot | Run ended | 0 | "That was heard three streets away. Armed police, under a minute. Go now." | `Run` | yes |
| NW3 | Armed class, police stage 1 or more | Run ended | 0 | "They're armed out there. Gun away, hands empty, or don't go out that door." | `Run` | yes |
| NW4 | Night, the guard knocked out | He is hidden, his pendant taken, or the run ended | 0 | "He'll wake in a minute or two, and that box on his belt calls in every two minutes. Hide him, take it, and answer it." | none | yes |
| NW5 | A hostage taken | Released, or the run ended | 0 | "Now they won't come in. They won't let you leave either. The van won't take him." | none | yes |
| NW6 | The negotiator calls the shop phone | Answered, or the run ended | 0 | "That's the police on the shop phone. Talking buys time. Nothing else does." | none | yes |
| DW1 | A re-visit, a Bulky weapon printing with staff within 3 m | Visit over | 0 | "Your coat's showing it. Walk out. Now." | `Leave` | yes |
| DW2 | A day run started (planned or drawn on a visit) | Run ended | 0 | "Everyone down, the buttons first. You have less than a minute." | none | yes |

| # | Test (`TutorialTests`) | Passes when | Control |
| --- | --- | --- | --- |
| T9 | `Weapon_Lines_Follow_What_The_Player_Did` | P5, P6, NW1 each show once when their act happens and never otherwise | `Control_No_Weapon_No_Weapon_Line` (T1's loop: none of these lines) |
| T10 | `Shot_Line_Waits_For_An_Identified_Shot` | NW2 after an unsuppressed shot; not after a suppressed subsonic shot 8 m from every listener | |
| T11 | `Weapon_Lines_Name_Nothing_Unknown` | T3's check over every weapon line | |
| T12 | `T1_Unchanged_With_Weapons_In_The_Catalogue` | T1 passes on the M12 build; the guided bot never toggles a weapon | |
