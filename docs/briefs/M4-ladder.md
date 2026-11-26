# M4 brief: ladder (alert ladder, outcome, heat, day theft)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 13.1, 13.2, 13.8, 13.9. Contract: `docs/TDD.md` 8d.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `ladder`, `feature/M4-ladder`, base and PR target `feature/M4-escalation` |
| Tickets | M4.01 (#53) implementation, M4.07 (#59), M4.14 (#137) |
| Owns | `Scripts/Heist/HeistState.cs`, `Core/Session.cs`, `UI/Hud.cs`, `Heist/Getaway.cs`, `Heist/KeyCard.cs`, `Heist/Recon.cs`; `HeistTests` methods `Extraction_*`, `Van_*`, `Player_Is_Frozen_*`, `Restart_*`; new `LadderTests`, `OutcomeTests`, `DayTheftTests` |
| Not yours | The police clock and officers (`PoliceResponse`: police), guard states (guards), the panel (alarm). Do not remove `policeSeconds`/`PoliceTimer` (qa wave) |

## TICKETS

M4.01 Alert ladder. Acceptance: the state chart in the GDD, as code.
- `HeistState.Alert` per GDD 13.1: max of the guards (Investigate: Suspicious; Search or Respond: Search) and the
  alarm (Alarm; `LockdownEngaged`: Lockdown; `PoliceResponse.Stage` 1..3: Police1..3). From Alarm on it never falls.
- `RaiseAlarm`: the first alarm of either kind starts the night's alarm; a loud one after a silent one sets `Kind` to
  Loud and fires `AlarmRaised` again; a second alarm of the same or lower kind does nothing. `Phase` stays Stealth,
  Alarm, Ended (old tests read it).
- HUD (`Hud`): loud alarm: "ALARM" and the reason; silent alarm: nothing at all; entry delay running
  (`AlarmPanel.Instance.EntryDelayRemaining > 0`): "The keypad is beeping". Remove the police countdown from the HUD.

M4.07 Outcome. Acceptance: the outcome and heat tables in the GDD, as code.
- At run end set `Result` per GDD 13.8 from: take, any alarm, `PoliceResponse.Stage > 0`, `PoliceResponse.PlayerSeen`
  at the moment of driving off, `Arrest`. `Session.Heat += EscalationRules.HeatFor(...)`, capped at `HeatCap`.
- End screen: outcome line, take of total, heat gained and total. Any take is a win; only Arrested is a failure.
- Night start effects by heat (13.8): heat >= 1 widens the closing check in `Session.NoteDayPreparations` (no lock
  stays in `Unlatched`). The guard's vigilance and the police scale read `Session.Heat` themselves.

M4.14 Day theft. Acceptance: a missing card raises heat and changes the night.
- By day `KeyCard` in a Staff or Secure zone: prompt "Take key card"; Interact adds `Id` to `Session.DayCards` unless
  a staff member, the day guard or a camera has the player in view (`Civilian.InView`, camera meter > 0): then
  `Recon` throws him out at once (make the eject reachable) and the card stays.
- At closing (Day to Planning in `Session.Load`): each taken card with `noticedAtClosing` adds
  `HeatDayCardMissing`; then the heat-1 closing check applies. Night: the card object is inactive and its level is in
  the inventory from the start (also without a plan).

## TESTS (`Bot` for every player act; the level scene)

| Test | Mutation it must catch |
| --- | --- |
| Ladder walks Unaware, Suspicious (noise), Search (evidence), Alarm (silent), Lockdown (loud), Police1 (stage) and never falls after Alarm | Ladder falls back after an alarm |
| Silent alarm: HUD shows nothing, `Kind` Silent; a later loud one: HUD "ALARM", `Kind` Loud | HUD cue on silent |
| Clean, Hot, Pursued, Identified, Empty, Arrested each produce the GDD heat | Wrong row |
| Driving off with a partial take is a win; arrest is the only failure | Empty counted as a failure |
| Retry after a Hot night starts with heat 1 and the unlatched hatch closed again | Retry resets heat |
| Day: card taken unseen is in the pocket at night; heat +1; the hatch unlatched that visit is locked at night | Card not noticed |
| Day: taking the card in view of the jeweller throws the player out and the card stays | Theft seen ignored |
| Rewrites listed in TDD 8d for your tests | |

Full suite green. Report in the playbook format, plus: the ladder trace of one test run.
