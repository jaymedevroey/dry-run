# M4 brief: alarm

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 13.2 to 13.4. Contract: `docs/TDD.md` 8d.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `alarm`, `feature/M4-alarm`, base and PR target `feature/M4-escalation` |
| Tickets | M4.03 (#55), M4.04 (#56), M4.10 (#128) |
| Owns | `Scripts/Heist/AlarmPanel.cs`, `Sensor.cs`, `Keypad.cs`, `AlarmCodeNote.cs`, `PanicButton.cs`, `Maglock.cs`, `Shutter.cs`, `BreakGlass.cs`, `GlassPane.cs`, `FuseBox.cs`; new `Tests/PlayMode/AlarmTests.cs`, `LockdownTests.cs` |
| Not yours | Placement in L1 (level: `SecurityPass`), the HUD beep line (ladder), guard reaction (guards), police (police), `HeistState` (ladder; call its contract API only). Complete contract pieces (`Door.HeldShut`, `Lock.UnlockedBy`, `Safe.Worked`, `HeistState` events): use, do not rewrite |

## TICKETS

M4.10 Perimeter alarm. Acceptance: forcing an armed entry raises the alarm; a disarmed one does not.
- `AlarmPanel`: set at night start (`Session.Phase == Night`); unset by day and planning. Each `Sensor` registers on enable.
- At set, a zone whose `door` is a lock listed in `Session.Unlatched` (left ajar by day) is `Omitted`.
- Contact: trips on `Door.Changed(door, true)`. GlassBreak: on `GlassPane.Smashed`. ForcedDoor: on open while
  `door.Lock.UnlockedBy == Tool`. Seismic: after `EscalationRules.SeismicSeconds` of `Safe.Worked` in total.
- Trip: `HeistState.RaiseAlarm(sensor.alarm, "<zone> tripped", sensor.transform.position)`. Entry route: start
  `EntryDelayRemaining` at 30 s instead; it trips when it reaches 0 unless the panel is unset first.
- `Keypad.Interact` with `Inventory.KnowsAlarmCode` or the `AlarmCodeNote`'s intel id known: `Disarm(code)`; silent.
  `AlarmCodeNote.Interact` at night sets `KnowsAlarmCode` (copy `SafeCodeNote`). Prompts per GDD 13.3.
- Power (`HeistState.PowerChanged`): without power and `standbyBattery` false every zone is dead and the entry delay
  pauses. Power back: still set; each zone whose `IsOpen` is true trips after `ResumeTripSeconds`; the entry route
  restarts its delay.
- `GlassPane`: crowbar only (its glazing seconds, 12 m burst at completion), then `Broken`, collider off, `Smashed`.
  The hole is visible damage: the guards package's `WorldState` reads `GlassPane.Broken`; nothing to add here.

M4.03 Alarm system. Acceptance: a silent alarm has no player cue.
- `PanicButton.Press(reason)`: `RaiseAlarm(Silent, reason, position)` even when the panel is unset or unpowered.
- A silent trip: no siren, no `SetLockdown`, nothing on the player or the HUD from this package.

M4.04 Lockdown. Acceptance: an unpowered maglock fails open.
- On a loud alarm (`AlarmRaised` with Loud) while `Powered`: `HeistState.SetLockdown(true)`. Unpowered: on power return.
- `Maglock` registers with its door (`AddRestraint`). `Holding` = lockdown and power and not `Released` and door shut.
- `BreakGlass.Interact` (prompt only while holding): `Release()`. `Shutter` drops over 3 s from lockdown with power;
  stops where it is without power; down, its collider blocks reach.

## TESTS (own worlds via `TestWorld.Empty()`; player actions through `Bot`; each with the mutation named)

| Test | Mutation it must catch |
| --- | --- |
| Opening an armed contact door raises a loud alarm with the zone's position; an unset panel does not | Contact ignores `IsSet` |
| Entry route: 30 s delay, code at the keypad by input inside it: no alarm; without: alarm at 30 s | Delay skipped or code ignored |
| An omitted (ajar at closing) zone stays silent; a closed neighbour trips | Omission ignored |
| A Z6 door opened by card or locked-by-keyholder: nothing; picked: loud | Opener ignored |
| Drilling a seismic safe: silent alarm after 3 s, not at 2.5 s | Wrong kind or threshold |
| Silent alarm: `LockdownEngaged` false, panel emits nothing the HUD reads | Silent commands lockdown |
| Power cut with no battery: forcing a contact door raises nothing; power back with it open: alarm after 1 s | Resume check missing |
| Lockdown: a shut maglocked door refuses hand, card and tool; power cut opens it; power back holds it again | Fail-secure maglock |
| Break-glass from the egress side frees the door; no break-glass on the far side | Release from both sides |
| Grille drops in 3 s and blocks the interact ray; frozen without power | Grille ignores power |
| Smashing a pane with the crowbar fires the glass-break zone; the cutter cannot | Cutter allowed |

Full suite green (181 plus yours). Report in the playbook format, plus: every place you needed `WorldState`, `Guard`
or `HeistState` behaviour that is not yet there.
