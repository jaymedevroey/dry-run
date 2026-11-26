# M4 brief: guards

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 13.2, 13.6, 13.7. Contract: `docs/TDD.md` 8d.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `guards`, `feature/M4-guards`, base and PR target `feature/M4-escalation` |
| Tickets | M4.02 (#54), M4.06 (#58), M4.15 (#138) |
| Owns | `Scripts/Heist/Guard.cs`, `Sight.cs`, `WorldState.cs`, `SecurityCamera.cs`, `HidingSpot.cs`, `Noise.cs`; `GuardTests`, `AwarenessTests`, the `Camera_*` methods of `HeistTests`; new `SearchTests`, `HidingTests`, `GlassSightTests` |
| Not yours | The ladder and outcome (ladder), officers (police: they use your `Sight` and `HidingSpot.Check`), alarm devices (alarm), placement of hiding spots (level). `RoomGraph`, `Door.HeldShut`, `AgentWalker` are complete: use them |

## TICKETS

M4.02 Search. Acceptance: returns to patrol; no omniscience.
- States and numbers exactly as GDD 13.6 (Patrol, Investigate, Search, Respond, Chase, RestorePower, Post).
- LKP changes only on perception (`Sight` true or a `Noise` heard). Chase steers to the LKP, never to
  `player.transform.position` while unseen (today's chase does that: fix it). 2 s unseen: Search from the LKP.
- Search: LKP, 4 s look, then `RoomGraph.Instance.Nearest(room of LKP, 1 + SearchRooms)` anchors, 4 s each; give up
  after the list or 60 s (90 vigilant): Patrol, or Post (`EscalationRules.L1GuardPost`) when `heist.Current` is Alarm.
- Evidence (forced lock, missing loot, smashed pane, open safe) noticed: Search plus
  `RaiseAlarm(Silent, "The guard found signs of a break-in.", spot)`. Three weak signs (open doors): same report.
- Sight with meter 1.0: `RaiseAlarm(Loud, "The guard saw you.", player position)` and Chase. Catch: `heist.Arrest("The guard")`.
- Loud alarm with a source (`HeistState.AlarmRaised`, `AlarmSource`): Respond at 3.2 m/s; without a source: Search
  from where he is. Silent alarms: no reaction. Vigilant after any Search and from `Session.Heat >= 2`: detection
  time x 0.75.

M4.06 Hiding spots. Acceptance: a search passes a hidden player.
- Implement `HidingSpot.Conceals`, `Check` and the concealment rule in `Sight.CanSee` (GDD 13.7): only an eye within
  `HideExposure` of `opening`, or the searcher running `Check` on that spot, sees a concealed player.
- The guard checks a spot only when his LKP is within `HideCheckReach` of its opening.

M4.15 Glass. Acceptance: seen through the shop window from the street.
- Guards, cameras (and through `Sight`, officers) look through the glass layer: `Sight.Mask` becomes the through-glass
  mask for watchers; walls, doors and grilles still block. Cameras: meter 1.0 raises `RaiseAlarm(Silent, "A camera saw
  you.", head position)`; keep the reason text.

## TESTS (level scene where the layout matters, own worlds otherwise; `Bot` for every player move)

| Test | Mutation it must catch |
| --- | --- |
| Player teleported out of sight after contact: the guard goes to the old LKP, not to the player | Chase reads the player position |
| Search sweeps LKP room plus 2 nearest rooms, then Patrol within 60 s; with an alarm, Post at the front door | No give-up timer |
| Hidden player in the office desk: the guard searches the office and passes; LKP at the desk: he checks and finds | Concealment ignored, or always found |
| Evidence: Search and a silent alarm; three open doors: same; one open door: Investigate only | Weak sign reports at once |
| Loud alarm source in the corridor: Respond there at 3.2 m/s; silent alarm: patrol unchanged | Guard told of silent alarms |
| Seen through the east shop window from the street by the showroom camera (silent) and by the guard (loud) | Glass still a wall |
| Grille down or a shut door still blocks sight | Glass mask also drops walls |
| Rewrites listed in TDD 8d for your tests | |

Full suite green. Report in the playbook format, plus: guard states measured against GDD 13.6 numbers.
