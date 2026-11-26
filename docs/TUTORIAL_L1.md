# L1 tutorial: the guided first heist

M6.12 (#146), design. Proposal for sign-off (GDD 14.9). Built by the tutorial package (`docs/briefs/M6-tutorial.md`).
Acceptance of #146: "a first-time player completes the loop on L1 without outside help". Measured here as: a bot that
acts only on what the guidance shows completes the loop (section 7).

Places that depend on the result of #148 (a prepared route played live, running in the `prepared` worktree) are
marked **[#148]**. The design teaches route A (code) and falls back to route C (power) if #148 shows route A cannot be
played clean with the guard and cameras live. Route B (hatch ajar) is not taught: it needs the card lift from the
walking guard, which #148 names as the likely hardest step.

## 1. Principles

| # | Principle | Consequence |
| --- | --- | --- |
| 1 | Guidance is a system, not a script (rule 2) | Every line is a rule over world state and intel: when it applies, when it is done, how long the player may stall first. Nothing moves the player, opens a door or spawns anything |
| 2 | It never knows more than the fiction allows | A line may name only what is in `Session.Intel`, what the speaker can see (section 2) or general trade knowledge. Checked by a test (T3) |
| 3 | It falls silent for a player ahead of it | Lines wait for a stall (no progress for N seconds); a goal already met silences its line and every earlier line of the phase; at most one opener per phase for a player who never stalls (T2) |
| 4 | It never gates input (lesson 15) | No line freezes the player, opens a screen or waits for a key. The layer is display only |
| 5 | It respects silence | A silent alarm changes no line (GDD 13.2): the speaker is not told either |
| 6 | It is optional | `GameOptions.Guidance` (pause menu). On by default on the first L1 run; off gives zero lines (T4) |

## 2. Who speaks

**Oskar**, the fence who set up the job and will buy the stones. He waits in a parked car across the street, in an
earpiece call with the player: by day a customer on the phone is unremarkable, at night it is a radio earpiece.

| He knows | He does not know |
| --- | --- |
| What a jeweller usually has: cameras, an alarm with a code someone writes down, a safe, a night guard, a rota | Anything about this shop the player has not learned (only `Session.Intel`) |
| The outside: street, side passage, alley, the bays (he drove past) | Where the guard is inside, a camera's phase, a code, a lock state |
| What he sees from the car: the street, the shop front, the showroom through the two shop windows (by day the staff door, the manager and the day guard; at night the police arriving) | Anything behind the staff door |
| What the player perceives (the player tells him) | A silent alarm (the ARC does not tip off the site, GDD 13.2) |

He never gives the M5 lookout crew's benefit (guard positions on a timer, GDD 10). Lines are on-screen text in the
guidance layer (UI_STYLE_GUIDE 6.8) until voice exists (outside files; no CC0 voice source in the proposed list).

Rejected: a narrator or tutorial voice outside the fiction; on-screen tutorial cards; the player's notebook (needs
the FP arms, parked).

## 3. The guidance system

### 3.1 Parts

| Part | Type (tutorial package) | Does |
| --- | --- | --- |
| World view | `WorldView` (readonly struct) | One snapshot per evaluation of everything a rule may read: phase, Intel, Recon state, alert, alarm kind if loud, power, panel entry delay, player room, zone, position, loadout, take, plan draft, and what Oskar sees (section 2). The only place that reads the scene; reviewed as the knowledge boundary (same idea as the #148 perception helper; reuse it when #148 merges) **[#148]** |
| Rule | `HintRule` (class, data) | Id, phase, beat, route (A, C, Any), `When(view)`, `Done(view)`, stall seconds, priority, danger flag, line template, `Requires` (intel ids the line names), `Focus(view)`, `Action` (machine-readable verb plus target, for the bot and for the board highlight), max repeats |
| Table | `HintTable.L1` (static) | The rules of sections 4 to 6 |
| Director | `Guidance` (`[PlayerPart]`, TDD 8e.5) | Evaluates every 0.25 s, keeps the stall clock, picks at most one line, publishes `Guidance.Current`, writes `GuidanceFocus.BoardIntelId` in the Planning phase |
| Layer | `GuidanceLayer` (UI Toolkit, `UiLayer.Guidance`) | Shows `Guidance.Current`: speaker and line |

### 3.2 Director rules

| Rule | Value |
| --- | --- |
| Tick | 0.25 s of game time; no randomness (TDD 5) |
| Progress (resets the stall clock) | An intel record learned or changed (`Intel.Learned`), a room change, a lock opened, a door opened, an item taken, a plan field changed, the panel unset, a phase change |
| Candidate | `When` holds, `Done` does not, stall clock >= the rule's stall, repeats left, and no danger state unless the rule is a danger rule |
| Choice | Danger rules first, then the lowest beat number, then table order |
| Display | At least 6 s per line, then fades; a newer candidate waits for the 6 s unless it is a danger rule |
| Cooldown | 15 s between two non-danger lines |
| Repeats | A rule fires at most twice; the second time only after twice its stall |
| Done is sticky | Once `Done` held, the rule never fires again this run, even if `Done` later stops holding |
| Skipping | When a beat's goal is met, every earlier beat of the same phase is marked done |
| State across phases | Kept for the run, keyed on the `Session.Intel` instance (the `PlanBoardModel` draft pattern); `Session.Begin` starts a fresh store and so a fresh tutorial. `Session.cs` is not edited |
| Danger states | Day: `Recon.Current == Warned`. Night: `HeistState.Alert >= Suspicious` |

### 3.3 Machine-readable action

`Guidance.Current.action` is what a line asks for, so the acceptance bot (section 7) can act on the guidance alone.

| Verb | Target | Meaning |
| --- | --- | --- |
| `LookAround` | none | Turn on the spot and study |
| `Go` | world point (public knowledge or a known record) | Walk there |
| `Study` | intel id | Look at it from where you stand, or from 2.5 m when its facts are close-only |
| `Tailgate` | staff door intel id | Follow the person going through it, now |
| `Leave` | none | End the visit (the van) |
| `Choose` | entry or getaway intel id | Plan board choice |
| `Toggle` | tool id | Plan board loadout |
| `Start` | none | Start the heist |
| `Hold` | intel id plus tool | Work a lock with the tool |
| `Use` | intel id | Interact (keypad, fuse box, safe, loot) |
| `WaitClear` | none | Wait until no watcher is perceived |
| `Hide` | none | Crouch out of the line of sight |
| `Run` | getaway | Get to the van |

## 4. Day beats

Speaker positions: the player spawns on the street (`JewellerBuilder.Spawn` 5, 0, -3). Stall in seconds.

| Beat | Teaches | When | Done | Stall | Line | Focus, action | Route |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| D0 | The call, the premise | Day start | First display | 3 | "I'm across the street. Take your time out front. Whatever you study, you'll have on the board tonight." | none | Any |
| D1 | Observing (0.6 s dwell, GDD 12) | after D0 | `Intel.Count >= 4` | 12 | "Stand still and look. A door, a window, a camera: give each a second." | `LookAround` | Any |
| D2 | Entries | D1 done | 2 entries known | 20 | "Every shop has a back door. The side passage runs to the alley." | `Go` Side Passage anchor (public) | Any |
| D3 | Reading a lock (2.5 m) | An entry known without facts, player within 8 m of it | An entry record has facts | 10 | "Get within arm's length of that door. A lock tells you its make and how it opens." | `Study` the entry | Any |
| D4 | Getaway spots | D2 done | 1 getaway known | 15 | "Find where a van can wait. Look at the bays." | `Go` Alley anchor | Any |
| D5 | Going in as a customer, cameras | D3 and D4 done | Player was in the Showroom and 1 camera known | 20 | "Go in like a customer. Count the cameras before you count the stock." | `Go` Showroom anchor | Any |
| D6 | Zones, the warning rule | Player in the Showroom >= 30 s, no staff room visited | Player was in a Staff zone | 25 | "What we need is behind the staff door. Walk in behind someone, never in front. If they see you back there you get one warning: walk out." | `Study` the staff door | Any |
| D6n | Tailgating, timed | A staff member within 2 m of the staff door walking into the staff zone, the day guard facing away from the door (his facing more than 50 deg off it), player within 4 m of the door. Oskar sees all of it through the window | Player was in a Staff zone | 0 | "Manager's heading back. Go when he opens the door." | `Tailgate` the staff door | Any |
| D7r | The rota | Player in a Staff zone, guard record unknown | Night guard record known (the rota reveals it) | 15 | "Staff rooms have a board. Rotas, notes. Read it from close." | `Go` then `Study` the notice board, if known; else `Go` Staff Room anchor once the room is known | Any |
| D7a | The alarm code | Rota known, code unknown | Checklist record known with its code | 10 | "Somebody sets the alarm at closing. Closers write the code down. Check that board again." | `Study` the closing checklist | A |
| D7c1 | Battery fault | Route C chosen by the director (section 4.1), keypad known without facts | Keypad facts known (BATTERY FAULT) | 10 | "That keypad by the back door. Read what it says." | `Study` the keypad | C |
| D7c2 | The fuse box | Keypad facts known, fuse box unknown | Fuse box known | 20 | "Fuse boards are always downstairs. If the alarm has no battery, that's our way." | `Go` Basement Stairs anchor once known | C |
| D7s | The safe code | Office known, safe code unknown | Safe code note learned | 15 | "Managers keep the safe code close to the desk." | `Study` the safe code note **[#148: how the note is read by day: the office door takes a level 2 card]** | Any |
| D8 | Leaving clean | The route's facts known (A: rota, code, safe code; C: rota, BATTERY FAULT, fuse box, safe code) | `Recon.Current == Left` | 5 | "That's what we need. Walk out the front, no hurry." | `Leave` | Any |
| DX1 | Warning (danger) | `Recon.Current == Warned` | Back to Visiting | 0 | "Back out to the shop floor. Now." | `Go` Showroom anchor | Any |
| DX2 | Thrown out | `Recon.Current == Ejected` | Planning phase | 0 | "You're out. What you saw, you keep. Heat's up: they'll lock up tighter tonight." | none | Any |

### 4.1 Route choice

| Rule | Value |
| --- | --- |
| Default | Route A |
| Switch to C | The player knows the keypad BATTERY FAULT and the fuse box but not the code when D8 would otherwise wait |
| Fallback by #148 | If #148 reports route A unplayable live, `HintTable.L1` sets the default to C (one constant) and D7a is dropped **[#148]** |
| The player picks his own | If the player learns facts for another valid route, the plan beats follow what he knows, never what the table preferred |

## 5. Plan beats

| Beat | Teaches | When | Done | Stall | Line | Focus, action |
| --- | --- | --- | --- | ---: | --- | --- |
| P0 | The board shows only what was seen | Planning start | First display | 2 | "Everything you saw is on that board. Nothing you didn't." | none |
| P1 | Choosing an entry by what you know | No entry chosen | Entry chosen | 10 | A: "You have the code. The back door gives you thirty seconds to use it." C: "Back door, then the fuse box inside thirty seconds." | board focus and `Choose` the back door |
| P2 | Getaway near the exit | Entry chosen, no getaway | Getaway chosen | 10 | "Park where you come out. The alley bay is closest to the back door." (if the alley is known; else the nearest known spot by name) | `Choose` the nearest known getaway to the entry |
| P3 | Loadout by lock facts | Entry and getaway chosen, no lock pick | Lock pick in the loadout | 10 | "The back door is tier two. A pick does it quietly." (names only lock facts already read) | `Toggle` LockPick |
| P3d | No drill with the code | Safe code known and drill in the loadout | Drill out | 5 | "You have the safe code. Leave the drill, it's loud and heavy." | `Toggle` Drill |
| P3b | Budget | `PlanBoardModel.Left < 0` | Left >= 0 | 0 | "That's over budget. Drop something." | none |
| P4 | Starting | Plan valid | Night phase | 15 | "Plan's good. When you're ready." | `Start` |

## 6. Night beats

| Beat | Teaches | When | Done | Stall | Line | Focus, action | Route |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| N0 | Entry and the delay | Night start at the back door | Back door unlocked | 3 | "In position. Pick the back door. The second it opens, the keypad starts counting." | `Hold` back door, LockPick | A, C |
| N1a | The keypad | `AlarmPanel.EntryDelayRemaining > 0`, code known | Panel unset | 0 | "Keypad, left of the door. Code." | `Use` the keypad | A |
| N1c | The power cut | Entry delay running, route C | Power off | 0 | "Fuse box, downstairs. You have thirty seconds." | `Use` the fuse box | C |
| N2 | The guard's loop | Guard record known (rota), player in the corridor or workshop, panel unset or power off | Player in the Stockroom | 10 | "He walks a loop. Let him go past before you move. Watch for his torch." | `WaitClear` | A, C |
| N3 | Secure doors | Player in the Workshop, stockroom door locked | Stockroom and strong room doors unlocked | 8 | A: "Stock room, then the strong room. Fourteen seconds each with the pick. Do it when he's on the far side." C: "He'll go down to fix the power. The doors are yours till he does. Shut them behind you." | `Hold` the door, LockPick **[#148: or the guard's card; secure door timing]** | A, C |
| N4 | The camera over the safe | Strong room camera known, player in the Strong Room | Safe open | 6 | "That camera sweeps the safe. Work when it's turned away." | `WaitClear` then `Use` the safe **[#148: strong-room camera coverage over the safe]** | A, C |
| N5 | Safe by code | Safe code known, player at the safe | Safe open | 4 | "You have the code. Dial it. No drill." | `Use` the safe | A, C |
| N6 | Load and leaving | Take >= the targets known, or police stage 1 | Run ended | 10 | "Bags slow you. Walk to the van, don't run." | `Go` then `Use` the van | A, C |
| NX1 | Suspicion (danger) | `Alert == Suspicious` | Unaware | 0 | "Stop. Get low." | `Hide` | Any |
| NX2 | Search (danger) | `Alert == Search` | below Search | 0 | "He's looking for you. Break his line, find somewhere low." | `Hide` | Any |
| NX3 | Chase (danger) | A guard in Chase | No chase | 0 | "Run. The van." | `Run` | Any |
| NX4 | Loud alarm (danger) | `Kind == Loud` | Run ended | 0 | "That's the alarm. Police in about a minute. Take what you have and go." | `Run` | Any |
| NX5 | Police on scene | `PoliceResponse.Stage >= 1` (Oskar sees the car) | Run ended | 0 | "Car's pulled up out front. Not that way." | `Run` | Any |

A silent alarm has no rule and changes nothing (principle 5).

## 7. Acceptance and its tests

Every row is a PlayMode test in `TutorialTests` that can fail. `GuidedBot` (tutorial package, wraps `Bot`) knows
nothing about the level except generic locomotion (walk to a point on the NavMesh, look, crouch, interact, hold) and
reads only `Guidance.Current` (line, focus, action); when there is no line it waits. Its world knowledge is the action
target, resolved through `Session.Intel` or public knowledge, never from scene objects it was not pointed at.

| # | Test | Passes when | Mutation it must catch |
| --- | --- | --- | --- |
| T1 | `Guided_Bot_Completes_The_Loop_On_Route_A` | From `Session.Begin(Day)`: day visit, plan, night, drive-off; `Result == Clean`; take 55,000 **[#148: or the take #148 measured as reachable clean]** | Remove D7a: the bot never learns the code and the night is not clean |
| T1c | `Guided_Bot_Completes_The_Loop_On_Route_C` | Same with the route default set to C | Give the panel a standby battery: the power route is not silent and the run is not clean |
| T2 | `Guidance_Falls_Silent_For_A_Player_Ahead_Of_It` | An expert bot that plays route A without waiting (scripted from what it learns, like `LoopTests`) sees at most 3 lines in the whole loop (one opener per phase) | Stall gating off (all stalls 0): more than 3 lines |
| T3 | `No_Line_Names_Anything_Unknown` | During T1 every shown line's `Requires` is a subset of `Session.Intel` at that moment | A fixture rule naming the safe code before it is learned fails the check |
| T4 | `Guidance_Off_Shows_Nothing` | `GameOptions.Guidance = false`: 120 s of day visit and the plan phase, zero lines | Option ignored |
| T5 | `Guidance_Never_Gates_Input` | With a line on screen, scripted input moves the player 2 m in 1 s; `Frozen` stays false | A line that freezes the player |
| T6 | `Silent_Alarm_Changes_No_Line` | A silent camera alarm at night: `Guidance.Current` unchanged for 5 s | A rule reacting to a silent alarm |
| T7 | `Tailgate_Now_Line_Follows_The_World` | Over two manager cycles the D6n line shows only while its three conditions hold | Day guard turned to face the door: no D6n line may show |
| T8 | `Guidance_Is_Deterministic` | Two T1 runs produce the same line id sequence | Any use of `Random` or `Time.time` phase |

The plan phase is driven through `PlanBoardModel` (`ChooseEntry`, `ChooseGetaway`, `ToggleTool`, `Start`) until the UI
package merges; the QA wave then switches `GuidedBot` to `Bot.Click` on the UI names (UI_STYLE_GUIDE 6.4), so the
acceptance also covers the real screen.

## 8. Not decided here

| Item | Why | Who |
| --- | --- | --- |
| Whether route A is playable clean live | #148 is measuring it | #148, then the tutorial package sets the default route |
| How the safe code note is read by day (office door, card level 2) | Same | #148 |
| Voice for Oskar | No voice source; synthesised speech would cheapen the tone | Owner, with the outside-files answer |
| Whether L2 and L3 get guidance | Out of M6 | M7, M8 |
